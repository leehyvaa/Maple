"""Capture immutable host lifecycle inputs for isolated storage layout experiments.

This instruments a frozen source tree, never a Maker or published account. It
retains all intermediate owner saves and exact journal/archive inputs so that
disconnected before/after deltas cannot masquerade as a complete account log.
"""
import argparse
import copy
import csv
import hashlib
import json
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--step-wait-ms', type=int, default=0)
    parser.add_argument('--continuation-runs', type=int, default=1)
    parser.add_argument('--resume-baseline', type=Path)
    parser.add_argument('--checkpoint-interval-seconds', type=float,
                        help='Host-only cadence scenario; compare later runs with a common --resume-baseline')
    parser.add_argument('--checkpoint-timer-age-seconds', type=float, default=0,
                        help='Host-only age of the save timer at dispatch; does not delay player actions')
    args = parser.parse_args()
    if args.checkpoint_interval_seconds is not None and not (
            30 <= args.checkpoint_interval_seconds < float('inf')):
        parser.error('--checkpoint-interval-seconds must be finite and at least 30')
    if not (0 <= args.checkpoint_timer_age_seconds < float('inf')):
        parser.error('--checkpoint-timer-age-seconds must be finite and nonnegative')
    if ((args.checkpoint_interval_seconds is not None or args.checkpoint_timer_age_seconds != 0)
            and args.continuation_runs > 1
            and args.resume_baseline is None):
        parser.error('cadence continuation comparisons require a common --resume-baseline '
                     'to keep the next expedition RNG/GUID inputs fixed')
    root, out = args.root.resolve(), args.output_dir.resolve()
    out.mkdir(parents=True, exist_ok=False)
    sys.path[:0] = [str(root / '.snapshot/python_deps'), str(root / 'tools/msw'),
                    str(root / 'tools/msw/probes')]
    import mlua_test_harness as harness
    from credit_tagged_storage_ports import TaggedUserStoragePort
    tagged_storage = TaggedUserStoragePort()
    original = harness.create_harness
    rows = {'collections': [], 'journals': [], 'archives': [], 'bodies': []}
    scenario = {'scope': 'HOST_SCENARIO_ONLY', 'productChanged': False,
                'checkpointIntervalSeconds': args.checkpoint_interval_seconds,
                'checkpointTimerAgeSeconds': args.checkpoint_timer_age_seconds,
                'resumeBaseline': str(args.resume_baseline.resolve()) if args.resume_baseline else None}
    rows['scenarioOverrides'] = scenario
    counter = 0

    def create():
        nonlocal counter
        h = original()
        counter += 1
        number = counter
        load = h.load_class
        # Departure now persists the content version. The older connected-dispatch
        # port exposes a limited table set, so initialise this real catalog from
        # its captured CSV before that port can silently produce LEGACY_UNKNOWN.
        content = load('ContentBuildCatalogLogic')
        with (root / 'RootDesk/MyDesk/Data/Catalogs/ContentBuildData.csv').open(
                encoding='utf-8-sig', newline='') as stream:
            content_rows = list(csv.DictReader(stream))
        dataset = h.lua.table_from({
            'GetRowCount': lambda _: len(content_rows),
            'GetCell': lambda _, index, key: content_rows[index - 1].get(key, ''),
        })
        globals_ = h.lua.globals()
        previous_service = globals_._DataService
        globals_._DataService = h.lua.table_from({
            'GetTable': lambda _, name: dataset if name == 'ContentBuildData' else None,
        })
        try:
            assert content.EnsureLoaded(content), 'captured ContentBuildData rejected'
        finally:
            globals_._DataService = previous_service
        wrapped = set()
        tagged_wrapped = h.lua.table()

        def value(obj):
            return json.loads(h.lua.globals()._HttpService.JSONEncode(None, obj))

        def configured(name, only=None):
            obj = load(name, only)
            if name == 'ExplorationCheckpointStorageLogic' and not tagged_wrapped[obj]:
                for tagged_method in ('SaveTaggedEncoded', 'LoadTagged'):
                    tagged_call = obj[tagged_method]
                    if tagged_call is not None:
                        def native_tag_call(target, owner, *arguments, _call=tagged_call):
                            tagged_storage.install(h, owner)
                            return _call(target, owner, *arguments)
                        obj[tagged_method] = native_tag_call
                tagged_wrapped[obj] = True
            if name == 'PlayerSaveCoordinatorComponent' and args.checkpoint_interval_seconds is not None:
                obj.ExplorationCheckpointIntervalSeconds = args.checkpoint_interval_seconds
            methods = {'PlayerSaveCoordinatorComponent': 'CollectWritePayloads',
                       'ExplorationJournalStorageLogic': 'Save',
                       'AutoSnapshotRetentionLogic': 'SaveArchive',
                       'ExplorationCheckpointStorageLogic': 'SaveEncoded'}
            method = methods.get(name)
            if name == 'ExplorationCheckpointStorageLogic' and obj.SavePreparedEncoded is not None:
                method = 'SavePreparedEncoded'
            if method and name not in wrapped and obj[method] is not None:
                wrapped.add(name)
                call = obj[method]

                def capture(self, *arguments):
                    row = {'harness': number}
                    if name == 'PlayerSaveCoordinatorComponent':
                        row['reason'] = str(arguments[1])
                        row['confirmedWire'] = value(self._T.accountLayout.confirmed) if self._T.accountLayout else {}
                    elif name == 'ExplorationJournalStorageLogic':
                        row['session'] = value(self.Snapshot(self, arguments[1]))
                        row['referenceBefore'] = value(arguments[2]) if arguments[2] else None
                        row['frozen'] = value(arguments[3]) if arguments[3] else None
                    elif name == 'AutoSnapshotRetentionLogic':
                        row['arguments'] = [value(v) if h.lua.eval('type')(v) == 'table' else str(v)
                                            for v in arguments[1:]]
                    else:
                        row['wire'] = str(arguments[1])
                    result = call(self, *arguments)
                    row['result'] = value(result)
                    if name == 'PlayerSaveCoordinatorComponent':
                        rows['collections'].append(row)
                    elif name == 'ExplorationJournalStorageLogic':
                        rows['journals'].append(row)
                    elif name == 'AutoSnapshotRetentionLogic':
                        rows['archives'].append(row)
                    else:
                        rows['bodies'].append(row)
                    return result

                obj[method] = capture
            return obj

        h.load_class = configured
        return h

    harness.create_harness = create

    def configure_checkpoint_phase(timing):
        if args.checkpoint_interval_seconds is not None:
            assert timing.interval == args.checkpoint_interval_seconds, (
                'requested checkpoint interval was not executed',
                args.checkpoint_interval_seconds, timing.interval)
        timing.next_checkpoint = timing.interval - args.checkpoint_timer_age_seconds % timing.interval

    def describe_checkpoint_phase(report, timing):
        report['timerPhaseSeconds'] = args.checkpoint_timer_age_seconds % timing.interval
        report['timerAgeAtDispatchSeconds'] = args.checkpoint_timer_age_seconds

    def capture_details(result):
        rows['nativeTagMetadata'] = tagged_storage.export()
        rows['corpus'] = result['_corpus']
        rows['equality'] = result['equality']
        rows['branches'] = {name: {'logical': branch['logical'], 'records': branch['records']}
                            for name, branch in result['_branches'].items()}
        rows['baselineContinuationState'] = {k: result['_branches']['current'][k]
                                             for k in ('logical', 'records', 'stores', 'engineContext')}
        (out / 'baseline_inputs.json').write_text(json.dumps(rows, ensure_ascii=False), encoding='utf-8')
        if args.continuation_runs > 1:
            import credit_mature_account_probe as mature
            import credit_buffered_exploration_probe as buffered
            flow, authored = mature.full_flow, mature.authored
            # The older continuation port assumed 13 physical keys. Expand the
            # current 10 roots at its logical read boundary without changing data.
            meter = flow.CodecMeter(active_run_packed_8191=True)
            mature._stored_domains = meter.expand_physical
            install_healing = mature._install_healing_application

            def healing_current(case):
                for name in ('PlayerRunStateClientProjectionSupportLogic', 'FacilityScoutPolicyLogic',
                             'FacilityStateDomainLogic', 'FacilityPromotionCatalogLogic',
                             'ExpeditionProfileDomainLogic', 'LeagueEmblemCatalogLogic'):
                    case.h.load_class(name)
                mature.settlement_probe._extend(case, 'CharacterDataSupportLogic', {
                    'FindCombatantCharacter', 'BuildCombatantSnapshotCore',
                    'ApplyCombatantPowerAndAppearance', 'FinalizeCombatantCombatStats',
                    'BuildCombatantSnapshot', 'BuildStarterRoster',
                    'ResolveStarterHighPotentialIndex'})
                authored._install_source_method(case,
                    'RootDesk/MyDesk/Character/Domain/CharacterDataSupportLogic.mlua',
                    'CharacterDataSupportLogic', 'BuildCombatSkillSlotContext')
                mature.settlement_probe._extend(case, 'HeadlessCombatUnitTargetLogic', {
                    'BuildPartyUnitDerivedCombatStats', 'BuildPartyElementResists'})
                install_healing(case)
                if not hasattr(case, '_prototype_energy_refresh_times'):
                    case._prototype_energy_refresh_times = []
                    resource = case.lua.globals().owner.GetComponent(case.lua.globals().owner,
                                                                    'script.PlayerResourceComponent')
                    refresh = resource.RefreshEnergy

                    def refresh_energy(component, now):
                        case._prototype_energy_refresh_times.append(int(now))
                        return refresh(component, now)

                    resource.RefreshEnergy = refresh_energy

            mature._install_healing_application = healing_current
            heal_one = mature._normal_heal_if_needed

            def heal_roster(case, context, run_number):
                # The older FAST fixture healed one patient. A BOSS run can
                # injure several members; perform the same actual clinic jobs
                # for every eligible injured member, with distinct action IDs.
                patients, events = [], []
                for patient_index in range(32):
                    result = heal_one(case, context, run_number * 100 + patient_index)
                    if not result['executed']:
                        return {'executed': bool(patients), 'patients': patients, '_events': events,
                                'storage': flow.summarize_storage_events(events)}
                    patients.append({k: v for k, v in result.items() if not k.startswith('_')})
                    events.extend(result['_events'])
                raise AssertionError('clinic did not finish the current roster')

            mature._normal_heal_if_needed = heal_roster

            def state_from_case(case, context, stores_seed):
                g = case.lua.globals()
                logical = flow._all_actual_domains(case)
                profile = str(g.owner.PlayerComponent.ProfileCode)
                if g.cycleRecords is not None:
                    records = {str(k): str(v) for k, v in g.cycleRecords.items()}
                    stores = copy.deepcopy(stores_seed)
                    if g.settlementGlobalRecords is not None:
                        stores.update(mature.settlement_probe._current_shared_stores(g))
                    stores['USER:' + profile] = dict(records)
                else:
                    stores = mature.bootstrap_probe.plain(case, g.bootStores)
                    records = dict(stores['USER:' + profile])
                values = meter.expand_physical(records)
                assert set(values) == set(mature.ACCOUNT_DOMAINS)
                decoded = {k: meter.decode(k, v) for k, v in values.items()}
                # Clinic responses refresh energy after the business commit. Keep
                # that warm dirty state for the next dispatch, and prove the whole
                # difference by replaying the exact pure source refresh with the
                # observed timestamps. No added storage or allowed-field bypass.
                if json.loads(decoded['Resources']) != json.loads(logical['Resources']):
                    refreshed = g._HttpService.JSONDecode(None, decoded['Resources'])
                    support = g._PlayerResourceSupportLogic
                    for now in case._prototype_energy_refresh_times:
                        support.SupportRefreshEnergy(support, refreshed, now)
                    decoded['Resources'] = str(g._HttpService.JSONEncode(None, refreshed))
                flow._assert_all_domain_values(logical, decoded,
                                               'prototype continuation durable state')
                authored._capture_connected_engine_context(case, context)
                return dict(case=case, logical=logical, records=records, stores=stores,
                            profile=profile, engineContext=context)

            mature._state_from_case = state_from_case
            run_live = authored.run_authored_live
            continuation_live = {}

            class ContinuationCadence(buffered.CheckpointCadence):
                def install(self, *arguments):
                    super().install(*arguments)
                    configure_checkpoint_phase(self)

                def report(self):
                    report = super().report()
                    describe_checkpoint_phase(report, self)
                    return report

            def live_current(dispatch, **kwargs):
                dispatch.update(_activeRunPacked8191Writes=True, _runRecordWrites=True,
                                _combineAutoFacts=True, _compactSettledCheckpoints=True)
                kwargs.update(inline_writer=True, buffered=True, fixed=True,
                              source_timing=ContinuationCadence('continuation'))
                live = run_live(dispatch, **kwargs)
                # Keep the actual later-run clock and public response hashes;
                # command counts alone cannot establish equal minute workloads.
                continuation_live.update(sourceTiming=live.get('sourceTiming'),
                                         commands=live['commands'])
                return live

            authored.run_authored_live = live_current
            branch = result['_branches']['current']
            state = dict(case=branch['case'], logical=dict(branch['logical']), records=dict(branch['records']),
                         stores=copy.deepcopy(branch['stores']), profile=result['_corpus']['profileCode'],
                         engineContext=copy.deepcopy(branch['engineContext']))
            rows['continuations'] = []
            for run_number in range(2, args.continuation_runs + 1):
                start = len(rows['collections'])
                continuation_live.clear()
                state, continuation = mature._one_later_run(state, run_number=run_number,
                                                           strategy='BOSS', max_commands=192)
                assert continuation_live.get('sourceTiming') is not None, 'continuation clock missing'
                rows['continuations'].append({'run': run_number, 'collectionStart': start,
                    'collectionEnd': len(rows['collections']), 'logical': state['logical'],
                    'records': state['records'], 'costs': continuation['costs'],
                    'history': continuation['history'], 'retention': continuation['retention'],
                    'healing': {k: v for k, v in continuation['healing'].items() if not k.startswith('_')},
                    'liveMeasurement': copy.deepcopy(continuation_live),
                    'battleCount': continuation['battleCount'], 'commandCount': continuation['commandCount'],
                    'claimStatus': continuation['claimStatus'], 'ackJobRemoved': continuation['ackJobRemoved']})
                print(json.dumps({'continuationRun': run_number, 'costs': continuation['costs']}, ensure_ascii=False), flush=True)
                rows['nativeTagMetadata'] = tagged_storage.export()
                (out / 'partial_inputs.json').write_text(json.dumps(rows, ensure_ascii=False), encoding='utf-8')
        rows['nativeTagMetadata'] = tagged_storage.export()
        (out / 'inputs.json').write_text(json.dumps(rows, ensure_ascii=False), encoding='utf-8')

    probe = root / 'tools/msw/probes/credit_journal_lifecycle_probe.py'
    source = probe.read_text(encoding='utf-8')
    # Install after the capture and journal harness hooks, preserving module
    # import order. Importing the timing module earlier can retain uninstrumented
    # create_harness aliases and silently execute 30 seconds in a 60-second test.
    install_needle = '            super().install(case,dispatch,initial)\n'
    report_needle = '            report=super().report()\n'
    assert source.count(install_needle) == source.count(report_needle) == 1
    source = source.replace(install_needle, install_needle + '            configure_checkpoint_phase(self)\n')
    source = source.replace(report_needle, report_needle + '            describe_checkpoint_phase(report,self)\n')
    needle = '    branch=result['
    assert source.count(needle) == 1
    source = source.replace(needle, '    capture_details(result)\n' + needle)
    def resume_result():
        nonlocal counter
        import credit_connected_bootstrap_probe as bootstrap
        import credit_full_flow_probe as flow
        payload = args.resume_baseline.read_bytes()
        saved = json.loads(payload)
        tagged_storage.restore(saved.get('nativeTagMetadata', []))
        rows.clear()
        rows.update(saved)
        # Resuming is the comparison boundary: both cadence scenarios start from
        # the same account AND engine RNG/GUID context, rather than letting prior
        # storage allocations change the next expedition's generated identity.
        rows['scenarioOverrides'] = scenario
        counter = max(x['harness'] for field in ('collections', 'journals', 'archives', 'bodies')
                      for x in rows[field])
        state = copy.deepcopy(saved['baselineContinuationState'])
        case = bootstrap.bootstrap_case(state['stores'], profile=saved['corpus']['profileCode'],
                                        engine_context=state['engineContext'])
        loaded = bootstrap.load_once(case)
        assert loaded['loadSucceeded'] and loaded['requestReady'], loaded
        assert loaded['storage']['totals']['Set'] == 0, 'resume must not add account writes'
        flow._assert_all_domain_values(state['logical'], flow._all_actual_domains(case), 'resume baseline')
        state['case'] = case
        rows['resumeBaselineSha256'] = hashlib.sha256(payload).hexdigest()
        return {'_corpus': rows['corpus'], 'equality': rows['equality'],
                '_branches': {'current': state, 'current_repeat': rows['branches']['current_repeat']}}

    if args.resume_baseline:
        original_result = ('    result=buffered.flow.build_actual_lifecycle_report(strategy="BOSS",repeat_current=True,\n'
                           '        current_dispatch_writer=True,source_timing_factory=factory)')
        assert source.count(original_result) == 1
        source = source.replace(original_result, '    result=resume_result()')
        source = source.replace('    capture_details(result)\n', '    capture_details(result)\n    return\n')
    sys.argv = ['capture', '--output', str(out / 'lifecycle.json'),
                '--step-wait-ms', str(args.step_wait_ms)]
    exec(compile(source, str(probe), 'exec'), {'__name__': '__main__', '__file__': str(probe),
                                            'capture_details': capture_details, 'resume_result': resume_result,
                                            'configure_checkpoint_phase': configure_checkpoint_phase,
                                            'describe_checkpoint_phase': describe_checkpoint_phase})


if __name__ == '__main__':
    main()
