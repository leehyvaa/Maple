"""Authoritative metric calculations. JavaScript must not recompute these."""
import base64
import json
import sqlite3

from analytics_contracts import (
    DAY_MS, KST_OFFSET_MS, METRIC_VERSION, ContractError, canonical, csv_row,
    kst_day_index, metric_catalog, sha256_text, validate_filters,
)
from analytics_store import meta_map


def metric_spec(metric_id):
    for item in metric_catalog()['metrics']:
        if item['metric_id'] == metric_id:
            return item
    raise ContractError('METRIC_UNKNOWN')


def _as_of(db):
    raw = meta_map(db).get('analysis_as_of_utc_ms') or ''
    return int(raw) if raw.lstrip('-').isdigit() else None


def envelope(db, metric_id, filters, quality, summary, rows, observed_users=None, unknown_count=0):
    meta = meta_map(db)
    return {
        'ok': True,
        'package_id': meta.get('package_id'),
        'metric_id': metric_id,
        'metric_version': METRIC_VERSION,
        'as_of': _as_of(db),
        'filters': filters,
        'observed_users': observed_users,
        'unknown_count': unknown_count,
        'quality_flags': quality,
        'summary': summary,
        'rows': rows,
    }


def _payload(row):
    return json.loads(row['payload_json'])


def _time_where(filters, column='occurred_at_ms'):
    """Half-open period predicate; column names come only from internal callers."""
    clauses = ['1=1']
    args = []
    for key, comparison in (('from_utc_ms', '>='), ('to_utc_ms', '<')):
        if filters.get(key) is not None:
            clauses.append(f'{column}{comparison}?')
            args.append(filters[key])
    return ' AND '.join(clauses), args


def _events(db, names, filters, cancel=None):
    clauses = ['event_name IN (%s)' % ','.join('?' for _ in names)]
    args = list(names)
    if filters.get('from_utc_ms') is not None:
        clauses.append('occurred_at_ms>=?')
        args.append(filters['from_utc_ms'])
    if filters.get('to_utc_ms') is not None:
        clauses.append('occurred_at_ms<?')
        args.append(filters['to_utc_ms'])
    if filters.get('subject_key'):
        clauses.append('subject_key=?')
        args.append(filters['subject_key'])
    query = f'''SELECT id,scope,event_id,subject_key,event_name,occurred_at_ms,run_id,balance_version,authority,payload_json
                FROM events WHERE {' AND '.join(clauses)} ORDER BY subject_key,occurred_at_ms,id'''
    if cancel is not None:
        db.set_progress_handler(lambda: 1 if cancel.is_set() else 0, 1000)
    try:
        return list(db.execute(query, args))
    except sqlite3.OperationalError as exc:
        if cancel is not None and cancel.is_set():
            raise ContractError('CANCELLED') from exc
        raise
    finally:
        db.set_progress_handler(None, 0)


def journey_funnel(db, filters, cancel=None):
    steps = filters.get('steps') or ['account_created', 'controls_ready', 'expedition_started', 'settlement_committed', 'second_expedition']
    if not isinstance(steps, list) or not 2 <= len(steps) <= 8:
        raise ContractError('FUNNEL_STEPS')
    window = filters.get('window_ms')
    names = ['account_created', 'controls_ready', 'expedition_entry_result', 'settlement_committed', 'expedition_terminal']
    rows = _events(db, names, {k: filters[k] for k in filters if k in ('from_utc_ms', 'to_utc_ms')}, cancel)
    by_user = {}
    unattributed = 0
    for row in rows:
        if not row['subject_key']:
            # Missing owners are separate observations, not one shared user.
            unattributed += 1
            continue
        by_user.setdefault((row['scope'], row['subject_key']), []).append(row)
    reached = [0 for _ in steps]
    converted_time = []
    incomplete = 0
    immature = 0
    as_of = _as_of(db)
    for events in by_user.values():
        cursor_at = None
        first_at = None
        first_run = None
        ok = True
        for index, step in enumerate(steps):
            match = _match_step(events, step, cursor_at, first_at, window, first_run)
            if match is None:
                ok = False
                if _out_of_order(events, step):
                    incomplete += 1
                break
            if index == 0:
                first_at = match['occurred_at_ms']
            if step == 'expedition_started':
                first_run = match['run_id']
            cursor_at = match['occurred_at_ms']
            reached[index] += 1
        if ok and len(steps) > 1:
            converted_time.append(cursor_at - first_at if cursor_at is not None and first_at is not None else None)
        elif first_at is not None and window is not None and as_of is not None and as_of < first_at + window:
            # Only an entered, unfinished funnel can still have observation time
            # remaining. Use the saved cutoff, not the date the report is opened.
            immature += 1
    base = reached[0]
    output = []
    for index, step in enumerate(steps):
        output.append({
            'step': step,
            'users': reached[index],
            'from_first': None if base == 0 else reached[index] / base,
            'from_previous': None if index == 0 or reached[index - 1] == 0 else reached[index] / reached[index - 1],
        })
    flags = ['ORDER_INCOMPLETE'] if incomplete else []
    if unattributed:
        flags.append('FUNNEL_SUBJECT_UNKNOWN')
    return envelope(db, 'journey_funnel', filters, flags, {
        'incomplete_users': incomplete, 'immature_users': immature,
        'unattributed_events': unattributed,
        'median_converted_ms': _median([v for v in converted_time if v is not None]),
    }, output, observed_users=base, unknown_count=unattributed)


def _match_step(events, step, after, first_at, window, first_run):
    for row in events:
        when = row['occurred_at_ms']
        if after is not None and (when is None or when < after):
            continue
        if first_at is not None and window is not None and (when is None or when > first_at + window):
            continue
        payload = _payload(row)
        if step == 'account_created' and row['event_name'] == 'account_created':
            return row
        if step == 'controls_ready' and row['event_name'] == 'controls_ready':
            return row
        if step == 'expedition_started' and row['event_name'] == 'expedition_entry_result' and payload.get('outcome') == 'STARTED':
            return row
        if step == 'settlement_committed' and row['event_name'] == 'settlement_committed':
            if first_run and row['run_id'] not in (None, '', first_run):
                continue
            return row
        if step == 'second_expedition' and row['event_name'] == 'expedition_entry_result' and payload.get('outcome') == 'STARTED':
            if first_run and row['run_id'] == first_run:
                continue
            return row
    return None


def _out_of_order(events, step):
    return step == 'settlement_committed' and any(row['event_name'] == 'settlement_committed' for row in events)


def retention(db, filters, cancel=None):
    as_of = _as_of(db)
    offsets = (1, 3, 7, 14, 30)
    users = list(db.execute('SELECT scope,subject_key,created_at_ms,created_known FROM users'))
    days = {(row['subject_key'], row['day_index']) for row in db.execute(
        "SELECT subject_key,day_index FROM activity_days WHERE timezone='KST' AND activity_definition='GAMEPLAY'")}
    cohorts = {}
    excluded = 0
    for user in users:
        if not user['created_known'] or user['created_at_ms'] is None:
            excluded += 1
            continue
        day = kst_day_index(user['created_at_ms'])
        if filters.get('from_utc_ms') is not None and user['created_at_ms'] < filters['from_utc_ms']:
            continue
        if filters.get('to_utc_ms') is not None and user['created_at_ms'] >= filters['to_utc_ms']:
            continue
        bucket = cohorts.setdefault(day, {'cohort_day': day, 'users': 0})
        bucket['users'] += 1
        for offset in offsets:
            target = day + offset
            end = (target + 1) * DAY_MS - KST_OFFSET_MS
            eligible = as_of is not None and as_of >= end
            bucket.setdefault(f'eligible_d{offset}', 0)
            bucket.setdefault(f'returned_d{offset}', 0)
            if not eligible:
                bucket[f'd{offset}'] = 'IMMATURE'
                continue
            bucket[f'eligible_d{offset}'] += 1
            if (user['subject_key'], target) in days:
                bucket[f'returned_d{offset}'] += 1
            eligible_count = bucket[f'eligible_d{offset}']
            bucket[f'd{offset}'] = None if eligible_count == 0 else bucket[f'returned_d{offset}'] / eligible_count
    flags = ['SIGNUP_COHORT_ONLY']
    if excluded:
        flags.append('CREATED_UNKNOWN_EXCLUDED')
    return envelope(db, 'retention', filters, flags, {'excluded_unknown_created': excluded, 'as_of': as_of},
                    list(cohorts.values()), observed_users=sum(row['users'] for row in cohorts.values()))


def content_outcomes(db, filters, cancel=None):
    clauses = ['1=1']
    args = []
    if filters.get('dungeon_ids'):
        clauses.append('dungeon_id IN (%s)' % ','.join('?' for _ in filters['dungeon_ids']))
        args.extend(filters['dungeon_ids'])
    if filters.get('balance_versions'):
        clauses.append('balance_version IN (%s)' % ','.join('?' for _ in filters['balance_versions']))
        args.extend(filters['balance_versions'])
    period_filtered = filters.get('from_utc_ms') is not None or filters.get('to_utc_ms') is not None
    excluded_unknown_time = 0
    excluded_legacy_time_unknown = 0
    if period_filtered:
        unknown = db.execute(f'''SELECT COUNT(*) total,
                                 SUM(CASE WHEN mode='LEGACY_RUN_HISTORY' THEN 1 ELSE 0 END) legacy
                                 FROM runs WHERE {" AND ".join(clauses)} AND started_at_ms IS NULL''', args).fetchone()
        excluded_unknown_time = unknown['total'] or 0
        excluded_legacy_time_unknown = unknown['legacy'] or 0
    if filters.get('from_utc_ms') is not None:
        clauses.append('started_at_ms>=?')
        args.append(filters['from_utc_ms'])
    if filters.get('to_utc_ms') is not None:
        clauses.append('started_at_ms<?')
        args.append(filters['to_utc_ms'])
    known = {'SUCCESS', 'DEFEAT', 'ESCAPE', 'CANCEL'}
    grouped = {}
    replays = db.execute("SELECT COUNT(*) FROM events WHERE event_name='replay_observation'").fetchone()[0]
    for row in db.execute(f'SELECT * FROM runs WHERE {" AND ".join(clauses)}', args):
        if row['mode'] == 'LEGACY_RUN_HISTORY':
            key = ('LEGACY', row['dungeon_id'] or 'UNKNOWN', row['balance_version'] or 'UNKNOWN')
        else:
            key = (row['dungeon_id'] or 'UNKNOWN', row['balance_version'] or 'UNKNOWN')
        item = grouped.setdefault(key, {'dungeon_id': row['dungeon_id'], 'balance_version': row['balance_version'],
                                        'starts': 0, 'success': 0, 'defeat': 0, 'escape': 0, 'cancel': 0,
                                        'unknown': 0, 'open': 0, 'legacy': row['mode'] == 'LEGACY_RUN_HISTORY',
                                        '_started_success': 0})
        started = row['started_at_ms'] is not None
        if started:
            item['starts'] += 1
        outcome = row['outcome'] or 'UNKNOWN'
        if not row['terminal_known']:
            item['open'] += 1
        elif outcome == 'SUCCESS':
            item['success'] += 1
            if started:
                item['_started_success'] += 1
        elif outcome == 'DEFEAT':
            item['defeat'] += 1
        elif outcome == 'ESCAPE':
            item['escape'] += 1
        elif outcome == 'CANCEL':
            item['cancel'] += 1
        else:
            item['unknown'] += 1
        known_count = item['success'] + item['defeat'] + item['escape'] + item['cancel']
        item['terminal_success_rate'] = None if known_count == 0 else item['success'] / known_count
        item['start_success_rate'] = None if item['starts'] == 0 else item['_started_success'] / item['starts']
    flags = []
    if replays:
        flags.append('REPLAY_EXCLUDED_FROM_RUNS')
    if any(item['legacy'] for item in grouped.values()):
        flags.append('LEGACY_RETAINED_SETTLEMENTS')
    if excluded_unknown_time:
        flags.append('RUN_TIME_UNKNOWN_EXCLUDED')
    rows = list(grouped.values())
    for item in rows:
        item.pop('_started_success', None)
    return envelope(db, 'content_outcomes', filters, flags,
                    {'replay_observations': replays, 'known_outcomes': sorted(known),
                     'excluded_unknown_time': excluded_unknown_time,
                     'excluded_legacy_time_unknown': excluded_legacy_time_unknown},
                    rows, unknown_count=excluded_unknown_time)


def growth_energy(db, filters, cancel=None):
    target = filters.get('target_level')
    where, args = _time_where(filters)
    xp_rows = list(db.execute(f"SELECT * FROM growth_changes WHERE kind='CHARACTER_XP' AND {where}", args))
    reached_subjects = set()
    high_subjects = set()
    subjects = set()
    source = applied = 0
    for row in xp_rows:
        source += row['source_amount'] or 0
        applied += row['applied'] or 0
        if not row['subject_key']:
            continue
        subject = (row['scope'], row['subject_key'])
        subjects.add(subject)
        if target is None or row['before_value'] is None:
            continue
        elif row['before_value'] >= target:
            high_subjects.add(subject)
        elif row['after_value'] is not None and row['after_value'] >= target:
            reached_subjects.add(subject)
    # User counts share one population even when several characters level up.
    # A later high-level change cannot erase an observed crossing in this period.
    reached = len(reached_subjects)
    unknown_reach = len(high_subjects - reached_subjects)
    energy = []
    balance = None
    for row in db.execute(f"SELECT payload_json FROM events WHERE event_name='energy_change_observed' AND {where} ORDER BY occurred_at_ms,id", args):
        payload = json.loads(row['payload_json'])
        energy.append(payload)
        balance = payload.get('after')
    users = len(subjects)
    not_reached = max(0, users - reached - unknown_reach) if target is not None else None
    return envelope(db, 'growth_energy', filters, ['HIGH_LEVEL_FIRST_SEEN_IS_NOT_REACH_DATE'] if unknown_reach else [], {
        'source_xp': source, 'applied_xp': applied, 'capped_xp': source - applied,
        'reached': reached if target is not None else None,
        'not_reached': not_reached,
        'already_high_unknown_reach': unknown_reach,
        'energy_end': balance,
        'energy': energy,
    }, xp_rows and [{
        'source_xp': source, 'applied_xp': applied, 'capped_xp': source - applied, 'reached': reached, 'users': len(subjects)
    }] or [], observed_users=len(subjects))


def economy(db, filters, cancel=None):
    resource_filter = filters.get('resource_ids')
    where, args = _time_where(filters, 't.occurred_at_ms')
    if resource_filter:
        where += ' AND t.resource_id IN (%s)' % ','.join('?' for _ in resource_filter)
        args.extend(resource_filter)
    transactions = list(db.execute(f'SELECT t.* FROM economy_transactions t WHERE {where} ORDER BY t.rowid', args))
    # Select at transaction grain, then keep every leg of that same transaction.
    # Totals, identity checks, and transfers must use the same selected population.
    legs = list(db.execute(f'''SELECT l.* FROM economy_legs l
                              JOIN economy_transactions t ON t.scope=l.scope
                              AND t.transaction_id=l.transaction_id AND t.resource_id=l.resource_id
                              WHERE {where} ORDER BY l.rowid''', args))
    by_resource = {}
    flags = []
    for row in transactions:
        item = by_resource.setdefault(row['resource_id'], {'resource_id': row['resource_id'], 'net': 0, 'gross_in': 0,
                                                           'gross_out': 0, 'gross_transactions': 0, 'net_only': 0,
                                                           'opening': row['opening'], 'closing': row['closing']})
        if row['net'] is not None:
            item['net'] += row['net']
        if row['coverage'] == 'NET_ONLY':
            item['net_only'] += 1
            flags.append('NET_ONLY')
        else:
            item['gross_transactions'] += 1
        if item['gross_transactions'] + item['net_only'] > 1:
            # Transaction balances are not a population's opening/closing stock.
            item['opening'] = None
            item['closing'] = None
    for leg in legs:
        item = by_resource.get(leg['resource_id'])
        if item is None:
            continue
        if leg['direction'] == 'IN':
            item['gross_in'] += leg['amount']
        elif leg['direction'] == 'OUT':
            item['gross_out'] += leg['amount']
    transfers = {}
    for leg in legs:
        if not leg['transfer_id']:
            continue
        key = (leg['scope'], leg['transfer_id'], leg['resource_id'])
        bucket = transfers.setdefault(key, {'buy': False, 'sell': False, 'fee': 0,
                                            'in': 0, 'out': 0, 'valid': True})
        expected_direction = {'BUY': 'OUT', 'SELL': 'IN', 'FEE': 'OUT'}.get(leg['cause'])
        if (leg['direction'] != expected_direction or not isinstance(leg['amount'], int)
                or leg['amount'] < 0):
            bucket['valid'] = False
            continue
        bucket[leg['direction'].lower()] += leg['amount']
        if leg['cause'] == 'BUY':
            bucket['buy'] = True
        elif leg['cause'] == 'SELL':
            bucket['sell'] = True
        elif leg['cause'] == 'FEE':
            bucket['fee'] += leg['amount']
    transfer_rows = []
    for (_scope, transfer_id, resource_id), bucket in transfers.items():
        row = {'transfer_id': transfer_id, 'resource_id': resource_id,
               'mint': None, 'burn': None, 'conservation': 'UNKNOWN'}
        if not bucket['valid'] or not (bucket['buy'] and bucket['sell']):
            flags.append('CONSERVATION_UNKNOWN')
        elif bucket['in'] - bucket['out'] != -bucket['fee']:
            # FEE is already an OUT leg. Merely observing both sides cannot
            # certify a transfer whose actual flow differs from that fee.
            row['conservation'] = 'MISMATCH'
            flags.append('CONSERVATION_MISMATCH')
        else:
            row.update(mint=0, burn=bucket['fee'], conservation='CHECKED')
        transfer_rows.append(row)
    identities = []
    per_txn = {}
    for leg in legs:
        bucket = per_txn.setdefault((leg['scope'], leg['transaction_id'], leg['resource_id']), {'in': 0, 'out': 0})
        if leg['direction'] == 'IN':
            bucket['in'] += leg['amount']
        elif leg['direction'] == 'OUT':
            bucket['out'] += leg['amount']
    resource_checks = {}
    for row in transactions:
        if row['coverage'] != 'GROSS' or row['opening'] is None or row['closing'] is None:
            continue
        bucket = per_txn.get((row['scope'], row['transaction_id'], row['resource_id']), {'in': 0, 'out': 0})
        ok = row['opening'] + bucket['in'] - bucket['out'] == row['closing']
        identities.append({'transaction_id': row['transaction_id'], 'ok': ok})
        resource_checks.setdefault(row['resource_id'], []).append(ok)
    for item in by_resource.values():
        checks = resource_checks.get(item['resource_id'], [])
        # Validate at the declared transaction grain, then summarize. Missing
        # balances stay unknown; a known failure cannot cancel against another.
        if False in checks:
            item['identity_ok'] = False
            flags.append('BALANCE_IDENTITY_MISMATCH')
        elif checks and len(checks) == item['gross_transactions'] and not item['net_only']:
            item['identity_ok'] = True
        else:
            item['identity_ok'] = None
        if item['net_only'] and not item['gross_transactions']:
            item['gross_in'] = None
            item['gross_out'] = None
    return envelope(db, 'economy', filters, sorted(set(flags)), {'transfers': transfer_rows, 'identities': identities}, list(by_resource.values()))


def technical_quality(db, filters, cancel=None):
    rows = []
    committed = 0
    client_only = 0
    where, args = _time_where(filters)
    for row in db.execute(f"SELECT payload_json,authority FROM events WHERE event_name='command_observed' AND {where} ORDER BY id", args):
        payload = json.loads(row['payload_json'])
        rows.append({'phase': payload.get('phase'), 'outcome': payload.get('outcome'), 'authority': row['authority']})
        if payload.get('phase') == 'SERVER_RESULT' and payload.get('outcome') == 'OK' and row['authority'] == 'SERVER_COMMITTED':
            committed += 1
        if payload.get('phase') == 'CLIENT_RESPONSE':
            client_only += 1
    points = list(db.execute('''SELECT scope,producer,generation,observed_at_ms,cumulative FROM metric_windows
                                WHERE producer='storage' OR producer LIKE 'storage:%'
                                ORDER BY observed_at_ms,id'''))
    delta = 0
    intervals = 0
    unresolved = 0
    previous = {}
    flags = set()
    for point in points:
        when = point['observed_at_ms']
        if when is None:
            flags.add('STORAGE_TIME_UNKNOWN')
            continue
        key = (point['scope'], point['producer'])
        prior = previous.get(key)
        previous[key] = point
        if filters.get('from_utc_ms') is not None and when < filters['from_utc_ms']:
            continue
        if filters.get('to_utc_ms') is not None and when >= filters['to_utc_ms']:
            continue
        reason = None
        if point['producer'] in ('storage', 'storage:unknown'):
            # Old projections discarded instance identity and all but one bucket.
            reason = 'STORAGE_PRODUCER_UNKNOWN'
        elif point['cumulative'] is None:
            reason = 'STORAGE_SNAPSHOT_INCOMPLETE'
        elif prior is None or prior['cumulative'] is None:
            reason = 'STORAGE_BASELINE_MISSING'
        elif prior['generation'] != point['generation']:
            reason = 'STORAGE_GENERATION_CHANGED'
        elif point['cumulative'] < prior['cumulative']:
            reason = 'STORAGE_COUNTER_REVERSED'
        if reason:
            flags.add(reason)
            unresolved += 1
            continue
        delta += point['cumulative'] - prior['cumulative']
        intervals += 1
    if client_only:
        flags.add('CLIENT_RESPONSE_IS_NOT_COMMIT')
    return envelope(db, 'technical_quality', filters, sorted(flags), {
        'server_committed_ok': committed, 'client_responses': client_only,
        'storage_delta': delta if intervals else None,
        'storage_compared_intervals': intervals, 'storage_unresolved_intervals': unresolved,
    }, rows)


def activity_windows(db, filters, cancel=None):
    clauses = ['1=1']
    args = []
    if filters.get('subject_key'):
        clauses.append('subject_key=?')
        args.append(filters['subject_key'])
    by_user = {}
    raw = unattributed = unknown = 0
    for row in db.execute(
        f'SELECT scope,subject_key,start_ms,end_ms FROM activity_windows WHERE {" AND ".join(clauses)} ORDER BY start_ms,id', args):
        start, end = row['start_ms'], row['end_ms']
        raw += end - start
        if not row['subject_key']:
            # Preserve the observation, but do not invent an owner or merge it
            # with a known user's time merely because the clocks overlap.
            unattributed += end - start
            unknown += 1
            continue
        merged = by_user.setdefault((row['scope'], row['subject_key']), [])
        if not merged or start > merged[-1][1]:
            merged.append([start, end])
        else:
            merged[-1][1] = max(merged[-1][1], end)
    union = sum(end - start for merged in by_user.values() for start, end in merged)
    flags = ['UNION_NOT_SUM'] if raw - unattributed != union else []
    if unknown:
        flags.append('ACTIVITY_SUBJECT_UNKNOWN')
    if unknown and not by_user:
        union = None
    return envelope(db, 'activity_windows', filters, flags,
                    {'union_ms': union, 'raw_sum_ms': raw, 'unattributed_raw_ms': unattributed},
                    [{'union_ms': union}], observed_users=len(by_user), unknown_count=unknown)


def version_compare(db, filters, cancel=None):
    clauses = ['balance_version IS NOT NULL']
    args = []
    if filters.get('from_utc_ms') is not None:
        clauses.append('occurred_at_ms>=?')
        args.append(filters['from_utc_ms'])
    if filters.get('to_utc_ms') is not None:
        clauses.append('occurred_at_ms<?')
        args.append(filters['to_utc_ms'])
    if filters.get('balance_versions'):
        clauses.append('balance_version IN (%s)' % ','.join('?' for _ in filters['balance_versions']))
        args.extend(filters['balance_versions'])
    rows = db.execute(f'''SELECT balance_version, COUNT(DISTINCT subject_key) users FROM events
                         WHERE {" AND ".join(clauses)} GROUP BY balance_version''', args)
    output = [{'balance_version': row['balance_version'], 'users': row['users']} for row in rows]
    flags = ['NOT_A_CAUSAL_EFFECT']
    if any((row['users'] or 0) < 30 for row in output):
        flags.append('SMALL_SAMPLE_DISPLAY_POLICY')
    return envelope(db, 'version_compare', filters, flags, {}, output)


DIRECTORY_LIMIT = 200


def account_directory(db, filters):
    """Every account observed in the period from any source, newest first.

    Snapshots alone miss accounts that only produced journals or activity
    days (for example legacy accounts before event capture). Exact times
    come from events, wallet journals and snapshots; activity days count
    their own calendars separately because KST gameplay days and legacy
    UTC days cannot be merged exactly.
    """
    people = {}

    def entry(scope, subject):
        return people.setdefault((scope, subject), {
            'subject_key': subject, 'display_label': '', 'created_at_ms': None,
            'first_seen_ms': None, 'last_seen_ms': None, 'events': 0, 'wallet_changes': 0,
            'gameplay_days': 0, 'legacy_days': 0, 'snapshots': 0, 'last_snapshot_ms': None})

    def seen(item, first, last):
        for value in (first, last):
            if value is None:
                continue
            if item['first_seen_ms'] is None or value < item['first_seen_ms']:
                item['first_seen_ms'] = value
            if item['last_seen_ms'] is None or value > item['last_seen_ms']:
                item['last_seen_ms'] = value

    where, args = _time_where(filters)
    for row in db.execute(f'''SELECT scope,subject_key,COUNT(*) n,MIN(occurred_at_ms) a,MAX(occurred_at_ms) b FROM events
                             WHERE subject_key IS NOT NULL AND {where} GROUP BY scope,subject_key''', args):
        item = entry(row['scope'], row['subject_key'])
        item['events'] = row['n']
        seen(item, row['a'], row['b'])
    for row in db.execute(f'''SELECT scope,subject_key,COUNT(DISTINCT transaction_id) n,MIN(occurred_at_ms) a,MAX(occurred_at_ms) b
                             FROM economy_transactions WHERE subject_key IS NOT NULL AND {where} GROUP BY scope,subject_key''', args):
        item = entry(row['scope'], row['subject_key'])
        item['wallet_changes'] = row['n']
        seen(item, row['a'], row['b'])
    where, args = _time_where(filters, 'observed_at_ms')
    for row in db.execute(f'''SELECT scope,subject_key,COUNT(*) n,MIN(observed_at_ms) a,MAX(observed_at_ms) b
                             FROM account_snapshots WHERE subject_key IS NOT NULL AND {where} GROUP BY scope,subject_key''', args):
        item = entry(row['scope'], row['subject_key'])
        item['snapshots'] = row['n']
        item['last_snapshot_ms'] = row['b']
        seen(item, row['a'], row['b'])
    # A day belongs to the period when its calendar start does.
    day_starts = {'KST': f'(day_index*{DAY_MS}-{KST_OFFSET_MS})', 'UTC': f'(day_index*{DAY_MS})'}
    for zone, column, key in (('KST', 'GAMEPLAY', 'gameplay_days'), ('UTC', 'LEGACY_UTC_ACTIVE_DAY', 'legacy_days')):
        where, args = _time_where(filters, day_starts[zone])
        for row in db.execute(f'''SELECT scope,subject_key,COUNT(*) n,MIN({day_starts[zone]}) a,MAX({day_starts[zone]}) b FROM activity_days
                                 WHERE timezone=? AND activity_definition=? AND {where} GROUP BY scope,subject_key''',
                              [zone, column, *args]):
            item = entry(row['scope'], row['subject_key'])
            item[key] = row['n']
            if item['first_seen_ms'] is None:
                # Only a day is known; keep its start so the account still sorts by recency.
                seen(item, row['a'], row['b'])
    for row in db.execute('SELECT scope,subject_key,created_at_ms,created_known,display_label FROM users'):
        item = people.get((row['scope'], row['subject_key']))
        if item is not None:
            item['display_label'] = row['display_label'] or ''
            item['created_at_ms'] = row['created_at_ms'] if row['created_known'] else None
    query = filters.get('query') or ''
    rows = [item for item in people.values()
            if not query or query in item['display_label'] or query in item['subject_key']]
    rows.sort(key=lambda item: (-(item['last_seen_ms'] if item['last_seen_ms'] is not None else -1), item['subject_key']))
    return rows


def accounts(db, filters, cancel=None):
    query = filters.get('query') or ''
    rows = []
    where, args = _time_where(filters, 'observed_at_ms')
    for row in db.execute(f'''SELECT display_label,subject_key,observed_at_ms,export_id,read_status FROM account_snapshots
                             WHERE {where} ORDER BY observed_at_ms,id''', args):
        label = row['display_label'] or ''
        if query and query not in label and query not in (row['subject_key'] or ''):
            continue
        rows.append(dict(row))
    directory = account_directory(db, filters)
    # The summary travels with every page; the most recent accounts are enough to browse.
    return envelope(db, 'accounts', filters, [], {'matched': len(rows), 'observed_accounts': len(directory),
                                                  'directory': directory[:DIRECTORY_LIMIT]}, rows, observed_users=len(directory))


def collection(db, filters, cancel=None):
    clauses = ['1=1']
    args = []
    if filters.get('min_value') is not None:
        clauses.append('sort_value>=?')
        args.append(filters['min_value'])
    if filters.get('max_value') is not None:
        clauses.append('sort_value<=?')
        args.append(filters['max_value'])
    if filters.get('query'):
        clauses.append('item_id LIKE ?')
        args.append('%' + filters['query'].replace('%', '') + '%')
    rows = [dict(row) for row in db.execute(
        f'''SELECT item_kind,item_id,sort_value,subject_key FROM collection_items
            WHERE {" AND ".join(clauses)} ORDER BY sort_value IS NULL, sort_value DESC, id''', args)]
    return envelope(db, 'collection', filters, ['PAGE_IS_NOT_THE_POPULATION'], {'matched': len(rows)}, rows)


def timeline(db, filters, cancel=None):
    if not filters.get('subject_key'):
        raise ContractError('SUBJECT_REQUIRED')
    rows = _events(db, [row['event_name'] for row in db.execute('SELECT DISTINCT event_name FROM events')], filters, cancel)
    return envelope(db, 'timeline', filters, [], {'events': len(rows)}, [
        {'event_id': row['event_id'], 'event_name': row['event_name'], 'occurred_at_ms': row['occurred_at_ms'], 'id': row['id']}
        for row in rows
    ])


def paths(db, filters, cancel=None):
    rows = _events(db, [row['event_name'] for row in db.execute('SELECT DISTINCT event_name FROM events')], filters, cancel)
    by_user = {}
    for row in rows:
        if row['subject_key']:
            by_user.setdefault((row['scope'], row['subject_key']), []).append(row['event_name'])
    edges = {}
    for names in by_user.values():
        # The catalog declares users, not how many times one user repeats an edge.
        for left, right in set(zip(names, names[1:])):
            edges.setdefault(f'{left}->{right}', 0)
            edges[f'{left}->{right}'] += 1
    return envelope(db, 'paths', filters, [], {}, [{'edge': key, 'users': value} for key, value in sorted(edges.items())],
                    observed_users=len(by_user))


def overview(db, filters, cancel=None):
    funnel_filters = dict(filters)
    funnel_filters['steps'] = ['account_created', 'controls_ready', 'expedition_started', 'settlement_committed', 'second_expedition']
    funnel = journey_funnel(db, funnel_filters, cancel)
    retain = retention(db, filters, cancel)
    mature = []
    for row in retain['rows']:
        if row.get('d1') not in (None, 'IMMATURE'):
            mature.append({'cohort_day': row['cohort_day'], 'd1': row['d1'], 'd7': row.get('d7')})
    # Use the same known, distinct users as the first funnel step, not event rows.
    created = funnel['observed_users']
    directory = account_directory(db, {key: value for key, value in filters.items() if key != 'query'})
    return envelope(db, 'overview', filters, funnel['quality_flags'] + retain['quality_flags'], {
        'new_users': created,
        'observed_accounts': len(directory),
        'last_seen_ms': directory[0]['last_seen_ms'] if directory else None,
        'unattributed_events': funnel['summary']['unattributed_events'],
        'funnel': funnel['rows'],
        'retention': mature,
    }, funnel['rows'], observed_users=created, unknown_count=funnel['unknown_count'])


def data_status(db, filters, cancel=None):
    meta = meta_map(db)
    quality = [dict(row) for row in db.execute('SELECT channel,reason,count,note FROM quality_intervals')]
    counts = {row['source_kind']: row['n'] for row in db.execute('SELECT source_kind,COUNT(*) n FROM raw_records GROUP BY source_kind')}
    return envelope(db, 'data_status', filters, [], {'metadata': meta, 'raw_counts': counts}, quality)


CALCULATORS = {
    'overview': overview,
    'journey_funnel': journey_funnel,
    'retention': retention,
    'content_outcomes': content_outcomes,
    'growth_energy': growth_energy,
    'economy': economy,
    'technical_quality': technical_quality,
    'version_compare': version_compare,
    'accounts': accounts,
    'collection': collection,
    'timeline': timeline,
    'activity_windows': activity_windows,
    'paths': paths,
    'data_status': data_status,
}


def calculate(db, metric_id, filters=None, cancel=None):
    spec = metric_spec(metric_id)
    raw = dict(filters or {})
    steps = raw.pop('steps', None)
    for key in raw:
        if key not in (spec.get('filters') or []):
            raise ContractError('FILTER_UNSUPPORTED')
    validate_filters({'filters': raw, 'page_size': 100}, spec)
    if steps is not None:
        raw['steps'] = steps
    return CALCULATORS[metric_id](db, raw, cancel)


def page_rows(result, page_size, cursor):
    rows = result['rows']
    start = int(cursor or 0)
    page = rows[start:start + page_size]
    next_cursor = None if start + page_size >= len(rows) else str(start + page_size)
    return page, next_cursor, len(rows)


def _median(values):
    if not values:
        return None
    ordered = sorted(values)
    mid = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[mid]
    return (ordered[mid - 1] + ordered[mid]) / 2


def encode_cursor(package_id, filters, last_id):
    raw = canonical({'package_id': package_id, 'filters': filters, 'last_id': last_id}).encode('utf-8')
    if len(raw) > 512:
        raise ContractError('CURSOR_TOO_LARGE')
    return base64.urlsafe_b64encode(raw).decode('ascii')


def result_csv(result):
    rows = result['rows'] or [result['summary']]
    if not rows:
        return ''
    if isinstance(rows[0], sqlite3.Row):
        rows = [dict(row) for row in rows]
    headers = list(rows[0].keys())
    lines = [csv_row(headers)]
    for row in rows:
        lines.append(csv_row([row.get(header) for header in headers]))
    return '\n'.join(lines) + '\n'


def filter_fingerprint(filters):
    return sha256_text(canonical(filters))
