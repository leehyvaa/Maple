"""Derive activity-separated lower-bound envelopes from accepted lifecycle traces.

This is an offline evidence calculator, not a gameplay throttle or production
quota controller. It performs no network, database or deployment operations.
The complete correctness trace is never charged once per expedition here.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from decimal import Decimal
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = next(parent for parent in HERE.parents if (parent / 'AGENTS.md').is_file())
sys.path.insert(0, str(ROOT / 'tools/msw/probes'))
import credit_capacity_scenario as capacity

GROUPS = ('Get', 'Set', 'Delete', 'ListSorted')
BASE = {'Get': 100, 'Set': 100, 'Delete': 50, 'ListSorted': 50}
RATE = {'Get': 10, 'Set': 10, 'Delete': 2, 'ListSorted': 2}
ALL_GROUPS = GROUPS + ('List', 'ListDataStorage', 'DeleteDataStorage')
ALL_BASE = {**BASE, 'List': 10, 'ListDataStorage': 10, 'DeleteDataStorage': 10}
ALL_RATE = {**RATE, 'List': 2, 'ListDataStorage': 2, 'DeleteDataStorage': 2}


def amount(value: object) -> int:
    if type(value) is not int or not 0 <= value <= 10**12:
        raise ValueError('credit amount must be a bounded nonnegative integer')
    return value


def add(*rows: dict) -> dict[str, int]:
    return {group: sum(amount(row.get(group, 0)) for row in rows) for group in GROUPS}


def extract(report: dict) -> dict:
    if report.get('scope') != 'ACTUAL_CONNECTED_13_DOMAIN_LIFECYCLE_V1' \
            or report.get('hostOnly') is not True \
            or report.get('nativeDataStorageExecuted') is not False \
            or report.get('operationalPassClaimed') is not False:
        raise ValueError('an explicit host-only actual lifecycle report is required')
    equality = report.get('equality')
    required = {'all13FinalLogicalDomains', 'allPublicResponses', 'sameCommands',
                'sameActualJob', 'sameLiveRngAndSession', 'allRetainedArchiveData'}
    if not isinstance(equality, dict) or not required.issubset(equality) \
            or any(equality[key] is not True for key in required):
        raise ValueError('all complete content-equivalence gates must pass')
    pairs = report.get('comparisons')
    if not isinstance(pairs, list) or len(pairs) != 1:
        raise ValueError('one actual paired lifecycle is required per input')
    common, pair = report['common'], pairs[0]
    output = {'input': pair['input'], 'modes': {}}
    expected_phases = {'authoredLiveWithoutSubsetCold', 'settlementOperationalReads',
                       'actualClaimAndFactDrain', 'actualSettlementAckAndCleanup',
                       'actualUserLeave', 'actualFullColdBootstrap', 'actualColdRetainedArchiveRead'}
    for side in ('before', 'after'):
        row, phases = pair[side], pair[side]['byPhase']
        if set(phases) != expected_phases:
            raise ValueError('phase coverage changed; update the activity boundary explicitly')
        if row.get('sharedRecordsUnchangedAfterDispatch') is not True:
            raise ValueError('shared handoff must preserve all records')
        activities = {
            'newAccountLogin': add(common['firstLogin']['storage']['totals']),
            'expeditionThroughAck': add(common['dispatchCosts'],
                phases['authoredLiveWithoutSubsetCold'], phases['settlementOperationalReads'],
                phases['actualClaimAndFactDrain'], phases['actualSettlementAckAndCleanup']),
            'userLeave': add(phases['actualUserLeave']),
            'returningColdLogin': add(phases['actualFullColdBootstrap']),
            'retainedArchiveView': add(phases['actualColdRetainedArchiveRead']),
        }
        total = add(*activities.values())
        if total != {group: amount(row['totals'][group]) for group in GROUPS}:
            raise ValueError('activity costs do not exactly cover the observed trace')
        output['modes'][side] = {'mode': row['mode'], 'activities': activities,
                                'traceTotals': total, 'steps': amount(row['steps']),
                                'commands': amount(row['commandCount'])}
    return output


def envelopes(extracted: dict) -> list[dict]:
    results = []
    for population in (1, 5, 25, 100):
        budget = {group: BASE[group] + RATE[group] * population for group in GROUPS}
        for fraction in (.5, .75, .9):
            modes = {}
            for side, row in extracted['modes'].items():
                cost = row['activities']['expeditionThroughAck']
                limits = {group: 60 * fraction * budget[group] / credits
                          for group, credits in cost.items() if credits > 0}
                limiting = min(limits, key=limits.get)
                world_hour = limits[limiting]
                modes[side] = {
                    'limitingGroup': limiting,
                    'upperBoundExpeditionsPerWorldHour': world_hour,
                    'upperBoundPerActivePlayerHourWhenAllNActive': world_hour / population,
                    'maximumWholeActivePlayersAt12ExpeditionsPerHour': min(population, math.floor(world_hour / 12)),
                    'perGroupUpperBoundExpeditionsPerWorldHour': limits,
                }
            all_budgets = {group: ALL_BASE[group] + ALL_RATE[group] * population for group in ALL_GROUPS}
            results.append({'worldwideConnectedN': population, 'analysisSafetyFraction': fraction,
                            'independentCreditsPerMinute': all_budgets,
                            'archivedMaximumBank': {group: 2 * value for group, value in all_budgets.items()},
                            'unmeasuredGroupsHaveNoCapacityPass': list(ALL_GROUPS[len(GROUPS):]),
                            'modes': modes})
    return results


def rate(value: object) -> float:
    if type(value) not in (int, float) or not math.isfinite(value) or not 0 <= value <= 10**9:
        raise ValueError('activity rates must be explicit finite nonnegative numbers')
    return float(value)


def mixed_activity_envelope(activities: dict, specification: dict) -> dict:
    """Apply a declared worldwide mix, never multiply a whole correctness trace by runs."""
    expected = {'worldwideConnectedN', 'safetyFraction', 'ratesPerMinute', 'otherCreditsPerMinute'}
    if not isinstance(specification, dict) or set(specification) != expected:
        raise ValueError('the complete activity-mix schema is required; unknown fields are rejected')
    n = amount(specification['worldwideConnectedN'])
    safety = rate(specification['safetyFraction'])
    if n > 10**6 or not 0 < safety <= 1:
        raise ValueError('bounded worldwide population and safety fraction in (0,1] required')
    rates, other = specification['ratesPerMinute'], specification['otherCreditsPerMinute']
    if not isinstance(rates, dict) or set(rates) != set(activities):
        raise ValueError('every measured activity rate, including zero, must be supplied exactly once')
    if not isinstance(other, dict) or set(other) != set(ALL_GROUPS):
        raise ValueError('other traffic must explicitly cover all seven independent groups')
    rates = {name: rate(value) for name, value in rates.items()}
    rows = {}
    for group in ALL_GROUPS:
        budget = ALL_BASE[group] + ALL_RATE[group] * n
        additional = None if other[group] is None else rate(other[group])
        safe_decimal = Decimal(str(safety)) * budget
        known_decimal = (sum((Decimal(amount(cost[group])) * Decimal(str(rates[name]))
                              for name, cost in activities.items()), Decimal(0)) if group in GROUPS else None)
        demand_decimal = (None if known_decimal is None or additional is None
                          else known_decimal + Decimal(str(additional)))
        known = None if known_decimal is None else float(known_decimal)
        demand = None if demand_decimal is None else float(demand_decimal)
        rows[group] = {'creditsPerMinute': budget, 'analysisSafeCreditsPerMinute': float(safe_decimal),
                       'archivedMaximumBank': 2 * budget, 'measuredActivityDemandPerMinute': known,
                       'otherDemandPerMinute': additional, 'modeledDemandPerMinute': demand,
                       'analysisHeadroomPerMinute': None if demand_decimal is None else float(safe_decimal - demand_decimal),
                       'withinModeledSafeBudget': None if demand_decimal is None else demand_decimal <= safe_decimal,
                       'measurementStatus': 'UNMEASURED' if known is None else 'ARCHIVED_MODEL'}
    return {'worldwideConnectedN': n, 'analysisSafetyFraction': safety, 'ratesPerMinute': rates,
            'independentGroups': rows, 'launchTargetStatus': 'UNCONFIRMED',
            'fullWorkloadCovered': False, 'operationalPassClaimed': False,
            'deleteAuthority': 'REQUESTED_KEY_MODEL_NOT_NATIVE_BILLING',
            'initialBankObserved': False}


def retention_queue_envelope(*, archives_created_per_minute: float, eligible_cleanup_calls_per_minute: float,
                             max_detached_purges_per_call: int, retention_ms: int) -> dict:
    """Count-only, constant-rate model. It cannot discard records or establish native capacity."""
    created, calls = rate(archives_created_per_minute), rate(eligible_cleanup_calls_per_minute)
    limit, duration = amount(max_detached_purges_per_call), amount(retention_ms)
    if limit < 1 or duration < 1:
        raise ValueError('original positive retention and actual cleanup limit required')
    service = calls * limit
    return {'arrivalPerMinute': created, 'faultFreeServiceUpperBoundPerMinute': service,
            'minimumRetainedReferencesAtConstantRate': created * duration / 60000,
            'expiredBacklogGrowthLowerBoundPerMinute': max(0., created - service),
            'strictSlackForCatchingUpAfterFailure': service > created,
            'retentionMsUnchanged': duration, 'modelOnly': True,
            'storageBytesOrCreditsInferredFromCounts': False, 'operationalPassClaimed': False,
            'limitations': ['Calls must be eligible normal cleanup invocations; RPCs can contain multiple invocations.',
                           'Pins, failed reads/deletes and failed owner commits reduce actual service.',
                           'Measure whole-owner bytes and read/delete/commit costs separately; no retention truncation is allowed.']}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', action='append', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--mix', type=Path, help='optional explicit analysis-only worldwide activity rates and other traffic')
    args = parser.parse_args()
    if not 1 <= len(args.input) <= 8:
        raise ValueError('between one and eight explicit traces are required')
    output = args.output.resolve()
    if not output.is_relative_to(ROOT / 'Docs/Operations/ReviewEvidence') or output.exists():
        raise ValueError('a new report path inside the evidence directory is required')
    mix = None
    if args.mix:
        mix_path = args.mix.resolve()
        if not mix_path.is_relative_to(ROOT) or not mix_path.is_file() or mix_path.stat().st_size > 65536:
            raise ValueError('bounded local analysis-mix input required')
        mix = json.loads(mix_path.read_text(encoding='utf-8-sig'))
    cases, hashes = [], {}
    for path in args.input:
        resolved = path.resolve()
        if ROOT not in resolved.parents or not resolved.is_file() or resolved.stat().st_size > 4 * 1024 * 1024:
            raise ValueError('bounded local trace required')
        raw = resolved.read_text(encoding='utf-8-sig')
        status = capacity.source_status(raw)
        if not status['currentSourceVerified']:
            raise ValueError('trace input is no longer current: ' + resolved.name)
        capacity.parse_comparisons(raw)
        extracted = extract(json.loads(raw))
        extracted['envelopes'] = envelopes(extracted)
        if mix is not None:
            extracted['explicitActivityMix'] = {side: mixed_activity_envelope(row['activities'], mix)
                                               for side, row in extracted['modes'].items()}
        cases.append(extracted)
        hashes[resolved.relative_to(ROOT).as_posix()] = hashlib.sha256(resolved.read_bytes()).hexdigest()
    report = {
        'schemaVersion': 2, 'status': 'MODEL_ONLY_ACTIVITY_SEPARATED_LOWER_BOUND',
        'creditModelAuthority': 'ARCHIVED_MODEL', 'launchTargetStatus': 'UNCONFIRMED',
        'nativeDataStorageExecuted': False, 'operationalPassClaimed': False,
        'calculatorSha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'analysisMixSupplied': mix is not None,
        'inputFilesSha256': hashes, 'cases': cases,
        'assumptions': ['ARCHIVED_MODEL: per-key minimum one credit, ceil UTF8/4000, Transact twice Batch',
            'Each FunctionGroup has its own world-wide ledger; Get and Set are not added together',
            'N and safety fractions are analysis examples, not approved launch targets',
            'Expedition upper bounds reserve all modeled capacity for expeditions: login/history/other traffic is not free',
            'No FAST/long-run population mix or mature-account distribution is assumed',
            'No burst success is claimed; actual initial credit balance is not observed'],
        'unmeasuredGroups': ['List', 'ListDataStorage', 'DeleteDataStorage'],
        'unmeasuredWork': ['nonempty shared world and other-player traffic', 'market/league/mail/LiveOps workload mix',
                           'mature-history eviction, failures and long-term cleanup require their separate measured activities',
                           'native latency and renderer/user experience'],
        'activityFormula': 'groupCreditsPerMinute = sum(activityCredits[group] * observedActivityRatePerMinute) + otherGroupCreditsPerMinute',
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('x', encoding='utf-8') as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2, sort_keys=True)
        stream.write('\n')
    print(json.dumps({'status': report['status'], 'caseCount': len(cases), 'operationalPassClaimed': False}))


if __name__ == '__main__':
    main()
