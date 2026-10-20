"""Rows 65-69 execute authored optional validators and full bootstrap on a local copy.

Only synthetic edits are stored in the fixture. Native IO/timers and unrelated
primary-domain migrations retain the documented rollback harness ports.
"""
import copy
import json
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw/tests/storage'))
import domain_load_isolation_regression as optional


class OptionalDomainLoadRows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        optional.DomainLoadIsolationRegression.setUpClass()
        cls.cases=json.loads((ROOT/'tools/msw/fixtures/resilience/optional_domain_load_faults.json').read_text(encoding='utf-8'))['cases']

    @classmethod
    def tearDownClass(cls):
        optional.DomainLoadIsolationRegression.tearDownClass()

    def setUp(self):
        self.fixture=optional.DomainLoadIsolationRegression();self.fixture.setUp()
        self.h,self.lua=self.fixture.h,self.fixture.lua
        self.lua.execute('''
            optional_source=copy(isolation_source);optional_baselines={}
            for _,key in ipairs({'RunHistory','QuestProgress','AchievementProgress','GameplayFactOutbox','GeneralMail','League'})do
                local decoded=_PersistencePayloadCodecLogic:DecodePayload(optional_source[key],_PersistenceDomainRegistryLogic:GetDescriptor(key))
                assert(decoded.ok,'representative optional domain must decode')
                optional_baselines[key]=decoded.logicalJson
            end
            function optional_reset()
                rewrite_durable=copy(optional_source);rewrite_reads=0;rewrite_writes=0;rewrite_kicks=0
                rewrite_timers={};isolation_writes={};rewrite_new_session()
            end
        ''')
        self.baselines={key:json.loads(raw) for key,raw in self.lua.globals().optional_baselines.items()}

    def run_row(self,row):
        cases=[case for case in self.cases if case['row']==row]
        self.assertTrue(cases)
        for case in cases:
            data=copy.deepcopy(self.baselines[case['domain']])
            for edit in case['edits']:
                target=data
                for key in edit['path'][:-1]:
                    if key not in target:target[key]={}
                    target=target[key]
                key=edit['path'][-1]
                if edit.get('remove'):target.pop(key,None)
                else:target[key]=copy.deepcopy(edit['value'])
            raw=json.dumps(data,separators=(',',':'),ensure_ascii=False)
            for enabled in (False,True):
                with self.subTest(case=case['id'],flags=enabled):
                    self.lua.globals().leaf_key=case['domain'];self.lua.globals().leaf_raw=raw
                    self.lua.globals().leaf_enabled=enabled
                    self.lua.execute('''
                        optional_reset();_ResiliencePolicyLogic.IsEnabled=function()return leaf_enabled end
                        local descriptor=_PersistenceDomainRegistryLogic:GetDescriptor(leaf_key)
                        local target=rewrite_components[descriptor.componentType]
                        target:RestorePayload(optional_baselines[leaf_key])
                        assert(target:ValidatePayload(),'baseline must pass before a single leaf edit')
                        target:RestorePayload(leaf_raw)
                        assert(not target:ValidatePayload(),'injected leaf did not reach the authored rejecting branch')
                        assert(target.PayloadJson==leaf_raw,'validator changed rejected source')
                        optional_reset()
                        isolate_payload(leaf_key,leaf_raw)
                        assert(rewrite_durable[leaf_key]==leaf_raw)
                        assert(rewrite_manager._T.bootstrapAccountKind=='RETURNING')
                        if leaf_key=='QuestProgress' or leaf_key=='AchievementProgress' or leaf_key=='GameplayFactOutbox' then
                            assert(not _GameplayFactOutboxLogic:Stage(rewrite_owner,'synthetic-leaf','LOGIN',1,'{}'))
                        elseif leaf_key=='GeneralMail' then
                            assert(not _PersonalMailDeliveryLogic:Ingest(rewrite_owner,'rewrite-user').ok)
                        elseif leaf_key=='League' then
                            assert(_PersistenceDomainRegistryLogic:IsOperationUnavailable(rewrite_owner,'RequestPickLeagueRewardChest'))
                        end
                        assert(rewrite_reads==1 and rewrite_writes==0 and rewrite_kicks==0)
                    ''')

    def test_row_65_history_existing_maximum_and_missing_entries_checks_preserve_raw(self):self.run_row(65)
    def test_row_66_present_invalid_objective_clocks_and_headers_isolate_whole_group(self):self.run_row(66)
    def test_row_67_fact_collision_sparse_input_and_receipts_never_filter_to_a_success(self):self.run_row(67)
    def test_row_68_duplicate_mail_types_and_claim_ledgers_never_default_ownership(self):self.run_row(68)
    def test_row_69_chest_slot_ticket_member_and_season_faults_preserve_frozen_rights(self):self.run_row(69)

    def test_absent_legacy_objective_clocks_are_supported_and_do_not_write_on_login(self):
        for key in ('QuestProgress','AchievementProgress'):
            with self.subTest(domain=key):
                self.lua.globals().leaf_key=key
                self.lua.execute('''
                    optional_reset()
                    local raw='{"schemaVersion":1}'
                    rewrite_durable[leaf_key]=raw
                    rewrite_manager:LoadAndBootstrap()
                    assert(rewrite_manager.RequestReady and rewrite_manager.LoadSucceeded)
                    assert(not _PersistenceDomainRegistryLogic:IsLoadIsolated(rewrite_owner,leaf_key))
                    local data=rewrite_components[_PersistenceDomainRegistryLogic:GetDescriptor(leaf_key).componentType]:GetData()
                    assert(data.resetAtUtcMs==0 and data.cycleReset.DAY==0 and data.cycleReset.WEEK==0)
                    assert(rewrite_durable[leaf_key]==raw and rewrite_writes==0 and rewrite_reads==1 and rewrite_kicks==0)
                ''')

    def test_history_entries_type_is_not_claimed_as_an_existing_strict_rejection(self):
        # P0 explicitly identified this reader boundary: it checks presence, not entry collection type.
        self.lua.execute('''
            local target=rewrite_components['script.RunHistoryComponent']
            local raw='{"schemaVersion":1,"maxEntries":1,"entries":"opaque-existing-value"}'
            target:RestorePayload(raw)
            assert(target:ValidatePayload() and target.PayloadJson==raw)
        ''')


if __name__=='__main__':unittest.main(verbosity=2)
