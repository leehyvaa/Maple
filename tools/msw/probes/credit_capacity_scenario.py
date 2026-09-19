"""Offline worldwide capacity scenarios, not an admission controller or native load test.

Inputs are measured host cycle counters plus explicitly assumed cycle/user rates.
No phase omitted by the source workload becomes zero-cost production coverage.
The model keeps independent Get/Set/Delete budgets, one worldwide allowance, and
reports finite buffer exhaustion instead of treating a short burst as sustainable.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
GROUPS = {"Get": (100, 10), "Set": (100, 10), "Delete": (50, 2)}
MAX_INPUT = 4 * 1024 * 1024


def number(value: Any, name: str, maximum: float, *, integer: bool = False) -> float:
    if isinstance(value, bool) or not isinstance(value, (float, int)):
        raise ValueError(f"{name} must be a number")
    if not math.isfinite(value) or value < 0 or value > maximum or (integer and value != int(value)):
        raise ValueError(f"{name} is outside its bounded numeric range")
    return value


def scenario(cycle: dict, *, users: int, active_users: int, cycles_per_hour: float,
             instances: int = 1, duration_minutes: float = 30,
             initial_buffer_minutes: float = 2) -> dict:
    """Calculate a lower-bound workload scenario without synthesizing missing phases."""
    number(users, 'users', 10_000_000, integer=True)
    number(active_users, 'active_users', users, integer=True)
    number(instances, 'instances', 1_000_000, integer=True)
    if instances < 1:
        raise ValueError('instances must be positive')
    number(cycles_per_hour, 'cycles_per_hour', 10000)
    number(duration_minutes, 'duration_minutes', 100000)
    number(initial_buffer_minutes, 'initial_buffer_minutes', 2)
    if duration_minutes <= 2:
        raise ValueError('scenario duration must exceed the two-minute accumulation window')
    totals = cycle.get('totals')
    if not isinstance(totals, dict) or any(group not in totals for group in GROUPS):
        raise ValueError('all independent measured Get/Set/Delete counters are required')
    cycle_rate = active_users * cycles_per_hour / 60
    rows = {}
    for group, (base, per_user) in GROUPS.items():
        cost = number(totals[group], f'{group} cycle credits', 10**12, integer=True)
        budget = base + per_user * users
        rate = cycle_rate * cost
        excess = max(0, rate - budget)
        initial = initial_buffer_minutes * budget
        rows[group] = {
            'cycleCredits': cost, 'worldwideCreditsPerMinute': budget,
            'assumedConsumptionPerMinute': rate, 'headroomPerMinute': budget - rate,
            'continuousLowerBoundFits': rate <= budget,
            'initialCreditsAssumed': initial,
            'firstUniformDeficitAfterMinutes': initial / excess if excess > 0 else None,
            'minimumDeficitAfterDuration': max(0, excess * duration_minutes - initial),
            'maximumActiveCyclesPerHourAtThisLowerBound': budget * 60 / cost if cost > 0 else None,
        }
    created = cycle.get('checkpointKeysCreated')
    deleted = cycle.get('checkpointKeysDeleted')
    cleanup = {'coverageKnown': created is not None and deleted is not None,
               'failureCandidateDiscoveryCovered': False}
    if cleanup['coverageKnown']:
        number(created, 'checkpointKeysCreated', 10**12, integer=True)
        number(deleted, 'checkpointKeysDeleted', 10**12, integer=True)
        cleanup.update({
            'createdPerSuccessfulCycle': created, 'deletedPerSuccessfulCycle': deleted,
            'observedRemainingPerSuccessfulCycle': created - deleted,
            'assumedCreationPerMinute': created * cycle_rate,
            'assumedSuccessfulCleanupDemandPerMinute': deleted * cycle_rate,
            'minimumCleanupBacklogGrowthPerMinuteAtFullDeleteBudget': max(
                0, created * cycle_rate - rows['Delete']['worldwideCreditsPerMinute']),
            'modelNote': 'Conservative one Delete credit per key; BatchDelete native billing remains separately unverified.',
        })
    fits = all(row['continuousLowerBoundFits'] for row in rows.values())
    return {
        'scenarioOnly': True, 'nativeLoadExecuted': False, 'operationalPassClaimed': False,
        'inputMode': cycle.get('mode', 'unspecified'),
        'assumptions': {'worldwideUsers': users, 'activeUsers': active_users,
            'instances': instances, 'cyclesPerActiveUserHour': cycles_per_hour,
            'durationMinutes': duration_minutes, 'initialBufferMinutes': initial_buffer_minutes,
            'arrivalPattern': 'uniform analytical scenario; bursts can fail earlier'},
        'groups': rows, 'cleanup': cleanup,
        'modelStatus': 'LOWER_BOUND_FITS_FULL_TRACE_REQUIRED' if fits else 'LOWER_BOUND_EXCEEDS_BUDGET',
        'missingCoverage': cycle.get('excludedPhases', ['full production workflow coverage not supplied']),
        'limitations': [
            'User and cycle rates are assumptions, not actual play measurements or an approved launch target.',
            'Instance count never creates extra world base allowance; all active users share one budget per group.',
            'Successful cycles do not price crashes, uncertain candidates or native orphan discovery.',
            'A fitting lower bound is not a launch pass; omitted login/settlement/shared work adds consumption.',
            'A deficit changes no game intervals, rewards, storage behavior or client timeout.',
        ],
    }


def load_comparisons(path: Path) -> list[dict]:
    resolved = path.resolve()
    if not resolved.is_relative_to(ROOT):
        raise ValueError('input must stay inside the project')
    with resolved.open('rb') as stream:
        data = stream.read(MAX_INPUT + 1)
    if len(data) > MAX_INPUT:
        raise ValueError('input exceeds four MiB')
    text = data.decode('utf-16') if data.startswith((b'\xff\xfe', b'\xfe\xff')) else data.decode('utf-8-sig')
    marker = 'REPLAY_CYCLE_COMPARISON '
    rows = [json.loads(line.split(marker, 1)[1]) for line in text.splitlines() if marker in line]
    if not rows:
        raise ValueError('no authored-cycle comparison records were found')
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path, help='regression log containing REPLAY_CYCLE_COMPARISON records')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    comparisons = load_comparisons(args.input)
    results = []
    for comparison in comparisons:
        for users in (1, 5, 25, 100):
            for fraction in (0.25, 1):
                for cycle_rate in (12, 60):
                    active = max(1, math.ceil(users * fraction))
                    results.append({'input': comparison['input'], 'before': scenario(comparison['before'],
                        users=users, active_users=active, cycles_per_hour=cycle_rate),
                        'after': scenario(comparison['after'], users=users, active_users=active,
                            cycles_per_hour=cycle_rate)})
    report = {'source': str(args.input), 'sourceComparisons': len(comparisons),
        'scenarioPairs': len(results), 'operationalPassClaimed': False, 'results': results}
    if args.output:
        path = args.output.resolve()
        if not path.is_relative_to(ROOT / 'Docs/Operations/ReviewEvidence'):
            raise ValueError('output must be a new evidence file')
        with path.open('x', encoding='utf-8') as stream:
            json.dump(report, stream, ensure_ascii=True, indent=2)
        print(json.dumps({key: value for key, value in report.items() if key != 'results'}))
    else:
        print(json.dumps(report))


if __name__ == '__main__':
    main()
