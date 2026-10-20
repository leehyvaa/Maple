"""Tutorial RPC/application -> actual account coordinator and native RAM boundary.

The three existing tutorial mutations use their authored bodies, including the
existing no-currency starter marker. The shop fixture supplies the real account
write/recovery pipeline and explicit synthetic collection/catalog/engine ports.
The compatibility class separately compares three released catalog inputs and
their old/new codec/writer round trips. Neither class proves Maker billing or
all tutorial rows and account shapes.
"""
from pathlib import Path
import itertools
import json
import os
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.msw.tests.resilience import shop_native_recovery_regression as native_ports


class TutorialHandlerPhases(unittest.TestCase):
    KINDS = ('PROGRESS', 'GRANT', 'INTRO')

    def setUp(self):
        native_ports.ShopNativeRecovery.setUp(self)
        self.h.load_class('TutorialProgressSupportLogic')
        self.h.load_class('GameRequestBridgeTutorialLogic')
        self.h.load_class('GameRequestBridgeSupportLogic', {'DispatchTrackedMutation'})
        self.lua.execute('''
            _UIPresentationFeatureCatalogLogic={
                BuildTutorialCatalog=function()return {stepIndexById={['FIXTURE:A']=1,['FIXTURE:B']=2}}end,
                BuildIntroCardCatalog=function()return {cardsByKey={FIXTURE_CARD={}}}end}
            _LiveOpsAnalyticsLogic={RecordCommitted=function()end}
            local data=resources:CreateWorkingCopy()
            data.tutorialState={schemaVersion=1,flowId='FIXTURE',stepId='A',completed=false,
                skipped=false,grantGeneration=1,rewardGranted=false,seenCards={PRIOR_CARD=true}}
            resources:ReplaceData(data)
            stored.Resources=resources.PayloadJson
            coordinator._T.accountLayout.confirmed.Resources=resources.PayloadJson
            coordinator._T.accountLayout.physicalConfirmed.Resources=resources.PayloadJson
            tutorialBefore=resources.PayloadJson
            tutorialWallet=copy(resources:GetData().wallet)
            tutorialReceipts=copy(resources:GetData().appliedOps)
            tracked={};replyMode='ACK';phaseErrors=0
            bridge.SendTrackedResult=function(_,operation,ok,code,message,payload,version,id,user)
                assert(user==owner.PlayerComponent.UserId and id=='tutorial-original')
                local result={operation=operation,ok=ok,code=code,payloadJson=payload,id=id,version=version}
                if replyMode=='THROW'then error('synthetic tutorial response exception')end
                if replyMode=='DELAY'then delayedTutorial=result;return end
                if replyMode~='DROP'then table.insert(tracked,result)end
            end
            function tutorialInvoke(kind)
                if kind=='PROGRESS'then
                    _GameRequestBridgeTutorialLogic:RequestPersist(bridge,'FIXTURE','B',false,false,1,'tutorial-original')
                elseif kind=='GRANT'then
                    _GameRequestBridgeTutorialLogic:RequestGrantStarterBundle(bridge,1,'tutorial-original')
                else
                    _GameRequestBridgeTutorialLogic:RequestMarkIntroCardSeen(bridge,'FIXTURE_CARD','tutorial-original')
                end
            end
            local function sameValue(left,right)
                if type(left)~=type(right)then return false end
                if type(left)~='table'then return left==right end
                for key,value in pairs(left)do if not sameValue(value,right[key])then return false end end
                for key in pairs(right)do if left[key]==nil then return false end end
                return true
            end
            function tutorialAssertOnce(kind)
                local value=resources:GetData()
                assert(sameValue(value.wallet,tutorialWallet),'tutorial changed wallet')
                assert(sameValue(value.appliedOps,tutorialReceipts),'tutorial changed economic receipts')
                assert(value.tutorialState.seenCards.PRIOR_CARD)
                if kind=='PROGRESS'then assert(value.tutorialState.stepId=='B')
                elseif kind=='GRANT'then assert(value.tutorialState.rewardGranted)
                else assert(value.tutorialState.seenCards.FIXTURE_CARD)end
                assert(stored.Resources==resources.PayloadJson)
                assert_original_progress();assert_queue_clean()
            end
        ''')

    def tearDown(self):
        self.assertEqual(self.lua.globals().unexpectedNative, 0)
        errors = list(self.lua.globals().security_error_logs.values())
        self.assertEqual(len(errors), self.lua.globals().phaseErrors)
        allowed = {
            'DE-PERSIST ACCOUNT_OPERATION_EXCEPTION reason=' + method + ' errorType=string'
            for method in ('RequestPersist', 'RequestGrantStarterBundle', 'RequestMarkIntroCardSeen')
        }
        self.assertTrue(all(error in allowed for error in errors), errors)

    def each(self, body):
        for kind in self.KINDS:
            with self.subTest(kind=kind):
                self.setUp()
                self.lua.globals().tutorialKind = kind
                self.lua.execute(body)
                self.tearDown()

    def test_each_rpc_normal_and_duplicate_keep_original_identity_without_economic_effect(self):
        self.each('''
            tutorialInvoke(tutorialKind)
            assert(#tracked==1 and tracked[1].ok and writes==1 and reads==0)
            tutorialAssertOnce(tutorialKind)
            local committed=resources.PayloadJson
            tutorialInvoke(tutorialKind)
            assert(#tracked==2 and tracked[2].ok and writes==1 and reads==0)
            assert(resources.PayloadJson==committed);tutorialAssertOnce(tutorialKind)
        ''')

    def test_each_rpc_rejects_foreign_domain_disabled_and_operator_restriction_before_write(self):
        self.each('''
            senderUserId='foreign';tutorialInvoke(tutorialKind)
            assert(#tracked==0 and writes==0)
            senderUserId=owner.PlayerComponent.UserId
            domainBlocked=true;tutorialInvoke(tutorialKind)
            assert(tracked[#tracked].code=='PERSISTENCE_DOMAIN_UNAVAILABLE')
            domainBlocked=false;featureEnabled=false;tutorialInvoke(tutorialKind)
            assert(tracked[#tracked].code=='FEATURE_DISABLED')
            featureEnabled=true;restriction='RESTRICTION_UNAVAILABLE';tutorialInvoke(tutorialKind)
            assert(tracked[#tracked].code=='RESTRICTION_UNAVAILABLE')
            assert(resources.PayloadJson==tutorialBefore and writes==0 and reads==0)
            assert_original_progress();assert_queue_clean()
        ''')

    def test_each_rpc_prewrite_exception_preserves_prior_same_domain_and_independent_dirty(self):
        self.each('''
            local data=resources:CreateWorkingCopy();data.priorDeferredTutorial='KEEP'
            resources:ReplaceData(data);coordinator:MarkDomainDirty('Resources')
            local before=resources.PayloadJson
            local generation=coordinator.DomainGenerations.Resources
            local apply=resources.ApplySupportPayload
            resources.ApplySupportPayload=function(self,value)
                apply(self,value);error('synthetic tutorial prewrite exception')
            end
            phaseErrors=1;tutorialInvoke(tutorialKind)
            assert(writes==0 and reads==0 and resources.PayloadJson==before)
            assert(coordinator.DomainGenerations.Resources==generation)
            assert(stored.Resources==tutorialBefore)
            assert_original_progress();assert_queue_clean()
        ''')

    def test_each_rpc_unknown_commit_and_incomplete_ack_confirm_without_second_business_write(self):
        for mode in ('1000001', 'PARTIAL_ACK', 'THROW'):
            with self.subTest(mode=mode):
                self.each('''
                    nativeMode=''' + repr(mode) + '''
                    tutorialInvoke(tutorialKind)
                    assert(writes==1 and reads==0 and not tracked[#tracked].ok)
                    assert(coordinator._T.pendingWriteRecovery~=nil and resources.PayloadJson==tutorialBefore)
                    assert(manager.RequestReady and manager.LoadSucceeded and manager.LoadComplete)
                    nativeMode='ACK';tick()
                    assert(writes==1 and reads==1);tutorialAssertOnce(tutorialKind)
                    tutorialInvoke(tutorialKind)
                    assert(tracked[#tracked].ok and writes==1 and reads==1)
                    tutorialAssertOnce(tutorialKind)
                ''')

    def test_each_rpc_known_uncommitted_recovery_reuses_frozen_bytes_and_original_state(self):
        self.each('''
            nativeMode='1000001';commitNative=false
            tutorialInvoke(tutorialKind)
            assert(writes==1 and reads==0 and stored.Resources==tutorialBefore)
            nativeMode='ACK';commitNative=true;tick()
            assert(writes==2 and reads==1)
            for key,raw in pairs(submissions[1])do assert(submissions[2][key]==raw,'tutorial replay changed bytes')end
            for key in pairs(submissions[2])do assert(submissions[1][key]~=nil)end
            tutorialAssertOnce(tutorialKind)
        ''')

    def test_each_rpc_confirmation_failure_and_flags_keep_original_pending_without_duplicate(self):
        self.each('''
            nativeMode='1000001';tutorialInvoke(tutorialKind)
            local pending=coordinator._T.pendingWriteRecovery
            confirmCode=1000006;tick()
            assert(writes==1 and reads==1 and coordinator._T.pendingWriteRecovery==pending)
            flags.RESILIENCE_RECHECK_ENABLED=false
            local beforeReads=reads;scheduled.callback()
            assert(reads==beforeReads and coordinator._T.pendingWriteRecovery==pending)
            flags.RESILIENCE_RECHECK_ENABLED=true;nativeMode='ACK';confirmCode=0
            coordinator:OnUpdate(1);tick()
            assert(writes==1 and reads==2);tutorialAssertOnce(tutorialKind)
        ''')

    def test_each_rpc_confirmed_write_survives_throw_drop_or_delayed_reply(self):
        for mode in ('THROW', 'DROP', 'DELAY'):
            with self.subTest(mode=mode):
                self.each('''
                    replyMode=''' + repr(mode) + '''
                    phaseErrors=replyMode=='THROW' and 1 or 0
                    tutorialInvoke(tutorialKind)
                    assert(writes==1 and reads==0);tutorialAssertOnce(tutorialKind)
                    assert(#tracked==0)
                    replyMode='ACK';tutorialInvoke(tutorialKind)
                    assert(tracked[#tracked].ok and writes==1 and reads==0)
                    if delayedTutorial~=nil then table.insert(tracked,delayedTutorial)end
                    tutorialAssertOnce(tutorialKind)
                ''')

    def test_each_app_json_response_exception_after_durable_ack_preserves_committed_state(self):
        self.each('''
            local encode=_HttpService.JSONEncode
            local injected=false
            _HttpService.JSONEncode=function(self,value)
                local count=0
                if type(value)=='table'then for _ in pairs(value)do count=count+1 end end
                if not injected and writes==1 and count==1 and value.tutorialState~=nil then
                    injected=true;error('synthetic app post-ACK response serialization exception')
                end
                return encode(self,value)
            end
            phaseErrors=1;tutorialInvoke(tutorialKind)
            assert(injected and writes==1 and reads==0 and #tracked==0)
            tutorialAssertOnce(tutorialKind)
            local committed=resources.PayloadJson
            tutorialInvoke(tutorialKind)
            assert(tracked[#tracked].ok and writes==1 and reads==0)
            assert(resources.PayloadJson==committed);tutorialAssertOnce(tutorialKind)
        ''')

    def test_each_rpc_three_recovery_switches_gate_reads_replay_and_memory_finalization(self):
        self.each('''
            nativeMode='1000001';commitNative=false;tutorialInvoke(tutorialKind)
            local pending=coordinator._T.pendingWriteRecovery
            assert(pending and writes==1 and reads==0 and resources.PayloadJson==tutorialBefore)
            flags.RESILIENCE_RECHECK_ENABLED=false
            flags.RESILIENCE_ROLLFORWARD_ENABLED=false
            flags.RESILIENCE_LIVE_RELOAD_ENABLED=false
            scheduled.callback()
            assert(reads==0 and writes==1 and coordinator._T.pendingWriteRecovery==pending)
            flags.RESILIENCE_RECHECK_ENABLED=true
            tick()
            assert(reads==1 and writes==1 and coordinator._T.pendingWriteRecovery==pending)
            assert(stored.Resources==tutorialBefore and resources.PayloadJson==tutorialBefore)
            flags.RESILIENCE_ROLLFORWARD_ENABLED=true;nativeMode='ACK';commitNative=true
            tick()
            assert(reads==2 and writes==2 and pending.confirmed~=nil)
            assert(coordinator._T.pendingWriteRecovery==pending and resources.PayloadJson==tutorialBefore)
            for key,raw in pairs(submissions[1])do assert(submissions[2][key]==raw)end
            for key in pairs(submissions[2])do assert(submissions[1][key]~=nil)end
            flags.RESILIENCE_LIVE_RELOAD_ENABLED=true
            tick()
            assert(reads==2 and writes==2 and coordinator._T.pendingWriteRecovery==nil)
            tutorialAssertOnce(tutorialKind)
            tutorialInvoke(tutorialKind)
            assert(tracked[#tracked].ok and reads==2 and writes==2);tutorialAssertOnce(tutorialKind)
        ''')


class TutorialReleaseCompatibility(unittest.TestCase):
    """Three direct-save tutorial operations on one public thirteen-domain seed.

    The released/current RPC, app, Resources arithmetic, descriptor/physical
    codec and coordinator execute. The inherited native RAM, collection/header
    validation, identity, clock, final transport and wallet normalization ports
    are explicit. Cold bootstrap also executes the actual Resources validator.
    Policy decisions use the inherited RAM port; shared flag propagation and
    Maker/native billing are not measured by this host comparison.
    """

    KINDS = ('PROGRESS', 'GRANT', 'INTRO')
    SWITCHES = ('RESILIENCE_RECHECK_ENABLED', 'RESILIENCE_ROLLFORWARD_ENABLED',
                'RESILIENCE_LIVE_RELOAD_ENABLED')
    logical = native_ports.ShopReleaseCompatibility.logical
    metrics = native_ports.ShopReleaseCompatibility.metrics

    @classmethod
    def setUpClass(cls):
        native_ports.ShopReleaseCompatibility.setUpClass.__func__(cls)

    @classmethod
    def tearDownClass(cls):
        report = os.environ.get('DE_TUTORIAL_COMPAT_REPORT')
        if report:
            Path(report).write_text(json.dumps({
                'release': native_ports.RELEASE, 'nativeBillingMeasured': False,
                'operations': list(cls.KINDS), 'cases': cls.measurements,
            }, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        cls.old_tree.cleanup()

    def make_case(self, *, old=False, bundled=False, physical=None, switches=(True, True, True)):
        case = native_ports.ShopReleaseCompatibility.make_case(
            self, old=old, bundled=bundled, physical=physical)
        for name in ('TutorialProgressSupportLogic', 'GameRequestBridgeTutorialLogic',
                     'UIPresentationFeatureCatalogLogic'):
            case.h.classes.pop(name, None)
            case.h.load_class(name)
        case.h.load_class('GameRequestBridgeSupportLogic', {'DispatchTrackedMutation'})
        source = self.old_root if old else ROOT
        tables = {}
        for name in ('TutorialStepData', 'FeatureIntroCardData'):
            with (source / 'RootDesk/MyDesk/Data/Catalogs' / (name + '.csv')).open(
                    encoding='utf-8-sig', newline='') as stream:
                records = list(native_ports.csv.DictReader(stream))
            tables[name] = case.lua.table_from({
                'GetRowCount': lambda _, rows=records: len(rows),
                'GetCell': lambda _, index, column, rows=records: rows[int(index)-1].get(column, ''),
            })
        get_table = case.lua.globals()._DataService.GetTable
        case.lua.globals()._DataService.GetTable = (
            lambda service, name: tables[name] if name in tables else get_table(service, name))
        case.lua.globals().tutorialSwitches = case.lua.table_from(dict(zip(self.SWITCHES, switches)))
        case.lua.execute('''
            local tutorial=_UIPresentationFeatureCatalogLogic:BuildTutorialCatalog()
            local cards=_UIPresentationFeatureCatalogLogic:BuildIntroCardCatalog()
            assert(tutorial and tutorial.stepIndexById['FLOW_MAIN:CONFIRM_DUNGEON']==3)
            assert(tutorial.stepIndexById['FLOW_MAIN:SELECT_MEMBERS']==4)
            assert(cards and cards.cardsByKey.SCOUT and cards.cardsByKey.CLINIC)
            _LiveOpsAnalyticsLogic={RecordCommitted=function()end}
            if compat_physical==nil then
                local data=resources:CreateWorkingCopy()
                -- Both releases rewind SELECT_DUNGEON during migration. Use the next
                -- supported adjacent steps; this test does not waive that legacy behavior.
                data.tutorialState={schemaVersion=1,flowId='FLOW_MAIN',stepId='CONFIRM_DUNGEON',
                    completed=false,skipped=false,grantGeneration=1,rewardGranted=false,
                    seenCards={SCOUT=true}}
                resources:ReplaceData(data)
                local raw={}
                for _,descriptor in ipairs(full_descriptors)do
                    raw[descriptor.key]=components[descriptor.componentType].PayloadJson
                end
                local registry=_PersistenceDomainRegistryLogic
                local encoded=registry:EncodePayloads(raw);assert(encoded.ok,encoded.code)
                stored=copy(encoded.values)
                if compat_bundled then
                    local layout=_PersistenceAccountLayoutLogic
                    local previous=layout.EnableBundleMigrations;layout.EnableBundleMigrations=true
                    local packed=layout:Prepare({bundles={},confirmed=copy(stored),physicalConfirmed=copy(stored)},
                        encoded.values,registry:GetStorageKeys(),true)
                    layout.EnableBundleMigrations=previous;assert(packed.ok,packed.code);stored=packed.values
                end
                local expanded=_PersistenceAccountLayoutLogic:Expand(stored,registry:GetStorageKeys())
                assert(expanded.ok,expanded.code);coordinator._T.accountLayout=expanded.state
                compat_before=copy(stored)
            end
            flags=copy(tutorialSwitches)
            tutorialBefore=resources.PayloadJson
            tutorialWallet=copy(resources:GetData().wallet)
            tutorialReceipts=copy(resources:GetData().appliedOps)
            tutorialUowBegins=0
            _PersistenceUnitOfWorkLogic.Begin=function()
                tutorialUowBegins=tutorialUowBegins+1;error('TUTORIAL_USES_DIRECT_SAVE_NOT_UOW')
            end
            tracked={}
            bridge.SendTrackedResult=function(_,operation,ok,code,message,payload,version,id,user)
                assert(user==owner.PlayerComponent.UserId and id=='tutorial-released-original')
                table.insert(tracked,{operation=operation,ok=ok,code=code,payloadJson=payload,id=id})
            end
            function tutorialInvoke(kind)
                if kind=='PROGRESS'then
                    _GameRequestBridgeTutorialLogic:RequestPersist(bridge,'FLOW_MAIN','SELECT_MEMBERS',
                        false,false,1,'tutorial-released-original')
                elseif kind=='GRANT'then
                    _GameRequestBridgeTutorialLogic:RequestGrantStarterBundle(bridge,1,'tutorial-released-original')
                else
                    _GameRequestBridgeTutorialLogic:RequestMarkIntroCardSeen(bridge,'CLINIC','tutorial-released-original')
                end
            end
        ''')
        return case

    def assert_outcome(self, case, kind, before):
        after = self.logical(case, dict(case.lua.globals().stored.items()))
        expected = json.loads(json.dumps(before))
        state = expected['Resources']['tutorialState']
        if kind == 'PROGRESS':
            state['stepId'] = 'SELECT_MEMBERS'
        elif kind == 'GRANT':
            state['rewardGranted'] = True
        else:
            state['seenCards']['CLINIC'] = True
        expected['Resources']['dataVersion'] += 1
        self.assertEqual(after, expected)
        self.assertEqual(case.lua.globals().tutorialUowBegins, 0)
        return after

    def compare_normal(self, bundled):
        for kind in self.KINDS:
            with self.subTest(kind=kind, bundled=bundled):
                old = self.make_case(old=True, bundled=bundled)
                physical = dict(old.lua.globals().compat_before.items())
                before = self.logical(old, physical)
                old.lua.globals().tutorialKind = kind
                old.lua.execute('''
                    tutorialInvoke(tutorialKind);assert(tracked[#tracked].ok,tracked[#tracked].code)
                    assert(writes==1 and reads==0);assert_original_progress();assert_queue_clean()
                ''')
                expected = self.assert_outcome(old, kind, before)
                released = self.metrics(old)
                for switches in itertools.product((False, True), repeat=3):
                    current = self.make_case(physical=physical, switches=switches)
                    self.assertEqual(dict(current.lua.globals().compat_before.items()), physical)
                    current.lua.globals().tutorialKind = kind
                    current.lua.execute('''
                        tutorialInvoke(tutorialKind);assert(tracked[#tracked].ok,tracked[#tracked].code)
                        assert(writes==1 and reads==0);assert_original_progress();assert_queue_clean()
                    ''')
                    self.assertEqual(self.assert_outcome(current, kind, before), expected)
                    measured = self.metrics(current)
                    self.assertEqual(measured, released)
                    current.lua.execute('''
                        local original=resources.PayloadJson;tutorialInvoke(tutorialKind)
                        assert(tracked[#tracked].ok and writes==1 and reads==0)
                        assert(resources.PayloadJson==original and tutorialUowBegins==0)
                    ''')
                    self.measurements.append({
                        'kind': kind, 'layout': 'bundled' if bundled else 'split',
                        'switches': dict(zip(self.SWITCHES, switches)),
                        'released': released, 'candidate': measured,
                        'additionalSetCredits': 0, 'additionalGetCredits': 0,
                    })

    def test_three_operations_same_split_input_match_a23_cost_in_all_eight_switch_states(self):
        self.compare_normal(False)

    def test_three_operations_same_bundled_input_match_a23_cost_in_all_eight_switch_states(self):
        self.compare_normal(True)

    def cold_load(self, physical, old, switches=(False, False, False)):
        import checkpoint_decode_failure_regression as codec_fixture
        import presentation_repair_rollback_regression as rollback_fixture
        fixture = rollback_fixture.PresentationRepairRollbackRegression()
        fixture.old_root = self.old_root
        with native_ports.patch.object(codec_fixture, 'ROOT', self.old_root if old else ROOT):
            case = fixture.make_case(physical, old=old)
        if not old:
            case.lua.globals().tutorialColdSwitches = case.lua.table_from(dict(zip(self.SWITCHES, switches)))
            case.lua.execute('''
                _ResiliencePolicyLogic.IsEnabled=function(_,flag)return tutorialColdSwitches[flag]==true end
            ''')
        case.lua.execute('''
            rewrite_manager:LoadAndBootstrap()
            assert(rewrite_manager.RequestReady and rewrite_manager.LoadSucceeded and rewrite_manager.LoadComplete)
            assert(rewrite_writes==0 and rewrite_kicks==0 and rewrite_reads==1)
            assert(#rewrite_unexpected_io==0)
            assert(_PlayerResourceSupportLogic:SupportValidatePayload(rewrite_components['script.PlayerResourceComponent']:GetData()))
        ''')
        self.assertEqual(dict(case.lua.globals().rewrite_durable.items()), physical)
        return case

    def test_three_new_operations_old_cold_load_save_and_new_cold_reload_preserve_all_domains(self):
        for bundled, kind, enabled in itertools.product((False, True), self.KINDS, (False, True)):
            with self.subTest(bundled=bundled, kind=kind, enabled=enabled):
                current = self.make_case(bundled=bundled, switches=(enabled,) * 3)
                before = self.logical(current, dict(current.lua.globals().stored.items()))
                current.lua.globals().tutorialKind = kind
                current.lua.execute('tutorialInvoke(tutorialKind);assert(tracked[#tracked].ok)')
                saved = dict(current.lua.globals().stored.items())
                expected = self.assert_outcome(current, kind, before)
                old_load = self.cold_load(saved, old=True)
                self.assertEqual(self.logical(old_load, saved), expected)
                old_writer = self.make_case(old=True, physical=saved)
                old_writer.lua.globals().tutorialKind = kind
                old_writer.lua.execute('''
                    compat_guid=1000
                    tutorialInvoke(tutorialKind)
                    assert(tracked[#tracked].ok and writes==0 and reads==0)
                    local data=resources:CreateWorkingCopy()
                    data.audioSettings.bgmVolume=0.25;data.dataVersion=data.dataVersion+1
                    resources:ReplaceData(data);coordinator:MarkDomainDirty('Resources')
                    assert(coordinator:SaveAtomicKeysAndWait({'Resources'},'ROLLBACK_COMPAT_SAVE'))
                    assert(writes==1 and reads==0 and tutorialUowBegins==0)
                ''')
                old_saved = dict(old_writer.lua.globals().stored.items())
                for key, value in saved.items():
                    if key.startswith('opsjournal:'):
                        self.assertEqual(old_saved[key], value)
                expected['Resources']['audioSettings']['bgmVolume'] = 0.25
                expected['Resources']['dataVersion'] += 1
                self.assertEqual(self.logical(old_writer, old_saved), expected)
                new_load = self.cold_load(old_saved, old=False, switches=(not enabled,) * 3)
                self.assertEqual(self.logical(new_load, old_saved), expected)
                new_writer = self.make_case(physical=old_saved, switches=(not enabled,) * 3)
                new_writer.lua.globals().tutorialKind = kind
                new_writer.lua.execute('''
                    compat_guid=2000;tutorialInvoke(tutorialKind)
                    assert(tracked[#tracked].ok and writes==0 and reads==0 and tutorialUowBegins==0)
                ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
