"""Offline worldwide capacity scenarios, not an admission controller or native load test.

Inputs are measured host cycle counters plus explicitly assumed cycle/user rates.
No phase omitted by the source workload becomes zero-cost production coverage.
The model keeps independent Get/Set/Delete budgets, one worldwide allowance, and
reports finite buffer exhaustion instead of treating a short burst as sustainable.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
from decimal import Decimal
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
GROUPS = {"Get": (100, 10), "Set": (100, 10), "Delete": (50, 2)}
ALL_GROUPS = {**GROUPS, 'ListSorted': (50, 2), 'List': (10, 2),
              'ListDataStorage': (10, 2), 'DeleteDataStorage': (10, 2)}
MAX_INPUT = 4 * 1024 * 1024
PRODUCER_MANIFEST_KIND = 'ROOTDESK_MLUA_CSV_MSW_PY_V1'


def producer_hashes() -> dict[str, str]:
    """Bounded conservative namespace for transitive game/catalog/host producers."""
    paths = set((ROOT / 'RootDesk').rglob('*.mlua'))
    paths.update((ROOT / 'RootDesk').rglob('*.csv'))
    paths.update((ROOT / 'tools/msw').rglob('*.py'))
    if len(paths) > 10000:
        raise ValueError('producer manifest exceeds the bounded capacity-reader limit')
    return {path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(paths)}


def number(value: Any, name: str, maximum: float, *, integer: bool = False) -> float:
    if isinstance(value, bool) or not isinstance(value, (float, int)):
        raise ValueError(f"{name} must be a number")
    if not math.isfinite(value) or value < 0 or value > maximum or (integer and value != int(value)):
        raise ValueError(f"{name} is outside its bounded numeric range")
    return value


def scenario(cycle: dict, *, users: int, active_users: int, cycles_per_hour: float,
             instances: int = 1, duration_minutes: float = 30,
             initial_buffer_minutes: float = 2, safety_fraction: float = 0.75,
             extra_per_minute: dict | None = None,
             burst_credits: dict | None = None) -> dict:
    """Calculate a lower-bound workload scenario without synthesizing missing phases."""
    number(users, 'users', 10_000_000, integer=True)
    number(active_users, 'active_users', users, integer=True)
    number(instances, 'instances', 1_000_000, integer=True)
    if instances < 1:
        raise ValueError('instances must be positive')
    number(cycles_per_hour, 'cycles_per_hour', 10000)
    number(duration_minutes, 'duration_minutes', 100000)
    number(initial_buffer_minutes, 'initial_buffer_minutes', 2)
    number(safety_fraction, 'safety_fraction', 1)
    if safety_fraction == 0:
        raise ValueError('safety_fraction must be positive')
    def costs(value, name):
        if value is None:
            return {}
        if not isinstance(value, dict) or any(key not in ALL_GROUPS for key in value):
            raise ValueError(f'{name} requires known independent function groups')
        return {key: number(cost, f'{name}.{key}', 10**12) for key, cost in value.items()}
    extras, bursts = costs(extra_per_minute, 'extra_per_minute'), costs(burst_credits, 'burst_credits')
    if duration_minutes <= 2:
        raise ValueError('scenario duration must exceed the two-minute accumulation window')
    totals = cycle.get('totals')
    if not isinstance(totals, dict) or any(group not in totals for group in GROUPS):
        raise ValueError('all independent measured Get/Set/Delete counters are required')
    cycle_rate = active_users * cycles_per_hour / 60
    rows = {}
    # Unknown List/sorted/storage-wide costs are NOT silently replaced by zero.
    measured_groups = {key: rule for key, rule in ALL_GROUPS.items() if key in totals}
    if any(key not in totals for key in set(extras) | set(bursts)):
        raise ValueError('extra/burst group also requires an explicit measured cycle counter')
    for group, (base, per_user) in measured_groups.items():
        cost = number(totals[group], f'{group} cycle credits', 10**12, integer=True)
        budget = base + per_user * users
        workload_rate = cycle_rate * cost
        rate = workload_rate + extras.get(group, 0)
        excess = max(0, rate - budget)
        initial = initial_buffer_minutes * budget
        burst = bursts.get(group, 0)
        available = max(0, initial - burst)
        # Keep exact user-entered decimal boundaries (e.g. 350 * 0.7 == 245),
        # rather than classifying equality as an excess due to binary float noise.
        safe_budget = float(Decimal(budget) * Decimal(str(safety_fraction)))
        rows[group] = {
            'cycleCredits': cost, 'worldwideCreditsPerMinute': budget,
            'workloadConsumptionPerMinute': workload_rate,
            'additionalAssumedCreditsPerMinute': extras.get(group, 0),
            'assumedConsumptionPerMinute': rate, 'headroomPerMinute': budget - rate,
            'continuousLowerBoundFits': rate <= budget,
            'initialCreditsAssumed': initial,
            'assumedBurstCredits': burst,
            'creditsAfterAssumedBurst': available,
            'initialBurstDeficit': max(0, burst - initial),
            'burstPreservesReservedHeadroom': burst <= float(Decimal(str(initial)) * Decimal(str(safety_fraction))),
            'safetyBudgetPerMinute': safe_budget,
            'withinSafetyEnvelope': rate <= safe_budget,
            'safetyHeadroomPerMinute': safe_budget - rate,
            'firstUniformDeficitAfterMinutes': (0 if burst > initial else
                available / excess if excess > 0 else None),
            'minimumDeficitAfterDuration': max(0, burst - initial) + max(0, excess * duration_minutes - available),
            'maximumActiveCyclesPerHourAtThisLowerBound': max(0, budget - extras.get(group, 0)) * 60 / cost if cost > 0 else None,
            'maximumActiveCyclesPerHourWithinSafetyEnvelope': max(0, safe_budget - extras.get(group, 0)) * 60 / cost if cost > 0 else None,
        }
    created = cycle.get('checkpointKeysCreated')
    deleted = cycle.get('checkpointKeysDeleted')
    cleanup = {'coverageKnown': created is not None and deleted is not None,
               'failureCandidateDiscoveryCovered': False}
    if cleanup['coverageKnown']:
        number(created, 'checkpointKeysCreated', 10**12, integer=True)
        number(deleted, 'checkpointKeysDeleted', 10**12, integer=True)
        available_delete_budget = max(0, rows['Delete']['worldwideCreditsPerMinute'] - extras.get('Delete', 0))
        available_safe_delete_budget = max(0, rows['Delete']['safetyBudgetPerMinute'] - extras.get('Delete', 0))
        cleanup.update({
            'createdPerSuccessfulCycle': created, 'deletedPerSuccessfulCycle': deleted,
            'observedRemainingPerSuccessfulCycle': created - deleted,
            'assumedCreationPerMinute': created * cycle_rate,
            'assumedSuccessfulCleanupDemandPerMinute': deleted * cycle_rate,
            'availableDeleteBudgetAfterOtherWork': available_delete_budget,
            'availableSafetyDeleteBudgetAfterOtherWork': available_safe_delete_budget,
            'minimumCleanupBacklogGrowthPerMinuteAtFullDeleteBudget': max(
                0, created * cycle_rate - available_delete_budget),
            'minimumCleanupBacklogGrowthPerMinuteAtSafetyDeleteBudget': max(
                0, created * cycle_rate - available_safe_delete_budget),
            'modelNote': 'Conservative one Delete credit per key; BatchDelete native billing remains separately unverified.',
        })
    fits = all(row['continuousLowerBoundFits'] and row['initialBurstDeficit'] == 0 for row in rows.values())
    safe = all(row['withinSafetyEnvelope'] and row['burstPreservesReservedHeadroom'] for row in rows.values())
    if cleanup['coverageKnown']:
        # Successful observed deletes alone can fit while creating an unsustainable
        # future cleanup obligation. Do not promote that known failure to FITS.
        fits = fits and cleanup['minimumCleanupBacklogGrowthPerMinuteAtFullDeleteBudget'] == 0
        safe = safe and cleanup['minimumCleanupBacklogGrowthPerMinuteAtSafetyDeleteBudget'] == 0
    return {
        'scenarioOnly': True, 'nativeLoadExecuted': False, 'operationalPassClaimed': False,
        'inputMode': cycle.get('mode', 'unspecified'),
        'assumptions': {'worldwideUsers': users, 'activeUsers': active_users,
            'instances': instances, 'cyclesPerActiveUserHour': cycles_per_hour,
            'durationMinutes': duration_minutes, 'initialBufferMinutes': initial_buffer_minutes,
            'safetyFraction': safety_fraction,
            'safetyFractionAuthority': 'analysis parameter, not an MSW rule or an approved launch target',
            'extraRatesSupplied': extra_per_minute is not None,
            'burstCostsSupplied': burst_credits is not None,
            'arrivalPattern': 'uniform analytical scenario; bursts can fail earlier'},
        'groups': rows, 'cleanup': cleanup,
        'unmeasuredGroups': [key for key in ALL_GROUPS if key not in totals],
        'allFunctionGroupsMeasured': all(key in totals for key in ALL_GROUPS),
        'safetyStatus': ('LOWER_BOUND_WITHIN_SAFETY_ENVELOPE_FULL_TRACE_REQUIRED' if safe
                         else 'LOWER_BOUND_EXCEEDS_SAFETY_ENVELOPE'),
        'modelStatus': 'LOWER_BOUND_FITS_FULL_TRACE_REQUIRED' if fits else 'LOWER_BOUND_EXCEEDS_BUDGET',
        'missingCoverage': cycle.get('excludedPhases', ['full production workflow coverage not supplied']),
        'limitations': [
            'User and cycle rates are assumptions, not actual play measurements or an approved launch target.',
            'Instance count never creates extra world base allowance; all active users share one budget per group.',
            'Successful cycles do not price crashes, uncertain candidates or native orphan discovery.',
            'A fitting lower bound is not a launch pass; omitted login/settlement/shared work adds consumption.',
            'A deficit changes no game intervals, rewards, storage behavior or client timeout.',
            'Unprovided overheads/bursts and function groups remain unmeasured; a fitting partial workload is never operational acceptance.',
        ],
    }


def parse_comparisons(text: str) -> list[dict]:
    """Read measured pairs without merging duplicate logs or comparing different work."""
    stripped = text.lstrip('\ufeff \r\n\t')
    if stripped.startswith('{'):
        document = json.loads(stripped)
        if not isinstance(document, dict):
            raise ValueError('comparison JSON must be an object')
        if document.get('changedInputsDuringRun'):
            raise ValueError('source inputs changed during measurement')
        rows = document.get('comparisons', [])
    else:
        marker = 'REPLAY_CYCLE_COMPARISON '
        rows = [json.loads(line.split(marker, 1)[1]) for line in text.splitlines() if marker in line]
    if not isinstance(rows, list) or not rows or len(rows) > 100:
        raise ValueError('one to 100 authored-cycle comparison records are required')
    seen = set()
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get('input'), str) or not row['input']:
            raise ValueError('each comparison requires its input identity')
        if row['input'] in seen:
            raise ValueError('duplicate input comparison; do not add repeated measurements as new work')
        seen.add(row['input'])
        before, after = row.get('before'), row.get('after')
        if not isinstance(before, dict) or not isinstance(after, dict):
            raise ValueError('both measured comparison modes are required')
        for field in ('logicalSha256', 'publicRepliesSha256'):
            if (not isinstance(before.get(field), str)
                    or re.fullmatch('[0-9a-f]{64}', before[field]) is None
                    or before[field] != after.get(field)):
                raise ValueError(f'comparison has missing or unequal {field}')
        number(before.get('commandCount'), 'commandCount', 10**9, integer=True)
        number(after.get('commandCount'), 'commandCount after', 10**9, integer=True)
        if before['commandCount'] != after.get('commandCount'):
            raise ValueError('comparison has different successful work counts')
    return rows


def read_input(path: Path) -> bytes:
    resolved = path.resolve()
    if not resolved.is_relative_to(ROOT):
        raise ValueError('input must stay inside the project')
    with resolved.open('rb') as stream:
        data = stream.read(MAX_INPUT + 1)
    if len(data) > MAX_INPUT:
        raise ValueError('input exceeds four MiB')
    return data


def decode_input(data: bytes) -> str:
    return data.decode('utf-16') if data.startswith((b'\xff\xfe', b'\xfe\xff')) else data.decode('utf-8-sig')


def load_comparisons(path: Path) -> list[dict]:
    return parse_comparisons(decode_input(read_input(path)))


def source_status(text: str) -> dict:
    """Hashes prove input identity; absence is explicit and cannot imply current source."""
    if not text.lstrip('\ufeff \r\n\t').startswith('{'):
        return {'status': 'LOG_HAS_NO_PRODUCER_HASH_MANIFEST', 'currentSourceVerified': False}
    document = json.loads(text)
    hashes = document.get('sourceHashes')
    if not isinstance(hashes, dict) or not hashes:
        return {'status': 'PRODUCER_HASHES_NOT_SUPPLIED', 'currentSourceVerified': False}
    if len(hashes) > 10000:
        raise ValueError('too many producer hash entries')
    kind = document.get('producerManifestKind')
    if kind is not None and kind != PRODUCER_MANIFEST_KIND:
        raise ValueError('unknown producer manifest namespace')
    changed = []
    for name, expected in hashes.items():
        if not isinstance(name, str) or not isinstance(expected, str) or re.fullmatch('[0-9a-f]{64}', expected) is None:
            raise ValueError('invalid producer hash entry')
        path = (ROOT / name).resolve()
        if not path.is_relative_to(ROOT):
            raise ValueError('producer path leaves project')
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            changed.append(name)
    if kind == PRODUCER_MANIFEST_KIND:
        current = producer_hashes()
        changed = sorted(name for name in hashes.keys() | current.keys()
                         if hashes.get(name) != current.get(name))
    return {'status': 'CURRENT' if not changed else 'STALE_PRODUCER_INPUTS',
            'currentSourceVerified': not changed, 'changedProducerInputs': changed,
            'manifestEntries': len(hashes),
            'manifestScope': kind or 'LISTED_INPUTS_ONLY'}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path, help='paired comparison JSON or REPLAY_CYCLE_COMPARISON log')
    parser.add_argument('--output', type=Path)
    parser.add_argument('--users', type=int)
    parser.add_argument('--active-users', type=int)
    parser.add_argument('--cycles-per-hour', type=float)
    parser.add_argument('--safety-fraction', type=float, default=0.75)
    parser.add_argument('--require-current-source', action='store_true',
                        help='refuse stale or unhashed evidence before writing a current capacity report')
    args = parser.parse_args()
    raw = read_input(args.input)
    text = decode_input(raw)
    comparisons = parse_comparisons(text)
    source = source_status(text)
    if args.require_current_source and source.get('currentSourceVerified') is not True:
        parser.error('current producer evidence required: ' + source['status'])
    explicit = (args.users, args.active_users, args.cycles_per_hour)
    if any(value is not None for value in explicit) and not all(value is not None for value in explicit):
        parser.error('--users, --active-users and --cycles-per-hour must be provided together')
    populations = ([explicit] if args.users is not None else
                   [(users, max(1, math.ceil(users * fraction)), cycle_rate)
                    for users in (1, 5, 25, 100) for fraction in (0.25, 1) for cycle_rate in (12, 60)])
    results = []
    for comparison in comparisons:
        for users, active, cycle_rate in populations:
            results.append({'input': comparison['input'], 'before': scenario(comparison['before'],
                users=users, active_users=active, cycles_per_hour=cycle_rate,
                safety_fraction=args.safety_fraction),
                'after': scenario(comparison['after'], users=users, active_users=active,
                    cycles_per_hour=cycle_rate, safety_fraction=args.safety_fraction)})
    report = {'source': str(args.input), 'sourceComparisons': len(comparisons),
        'sourceSha256': hashlib.sha256(raw).hexdigest(), 'sourceValidation': source,
        'scenarioPairs': len(results), 'operationalPassClaimed': False,
        'currentSourceRequired': args.require_current_source, 'results': results}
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
