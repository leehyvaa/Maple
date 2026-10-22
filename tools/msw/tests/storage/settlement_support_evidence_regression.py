"""Actual claim application + UoW + operator projection with explicit storage/reward ports.
Reward calculation, MSW storage atomicity and published transport are not simulated proofs.
"""
import json
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
from mlua_test_harness import create_harness

class SettlementEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.h=create_harness(); self.lua=self.h.lua
        self.h.load_class('ExplorationSettlementServiceLogic', {'ClaimManual','RecordClaimEvidence',
            'SupportFinalizeAutoSettleJob','ClaimAutoFinalizeResponse','AutoEnvelope'})
        self.h.load_class('OperatorAccountInspectionLogic')
        self.h.load_class('MasterDataValueLogic')
        self.lua.execute("""
            app=_ExplorationSettlementServiceLogic
            components={}; saved={}; attempts=0; failSave=false
            function component(name,data)
                local c={PayloadJson=_HttpService:JSONEncode(data)}
                function c:GetData() return _HttpService:JSONDecode(self.PayloadJson) end
                c.CreateWorkingCopy=c.GetData
                function c:RestorePayload(raw) self.PayloadJson=raw end
                function c:ReplaceData(value) self.PayloadJson=_HttpService:JSONEncode(value) end
                function c:EncodeData(value) return _HttpService:JSONEncode(value) end
                components['script.'..name]=c;return c
            end
            run=component('PlayerRunStateComponent',{schemaVersion=1,version=1,run={runId='run-1',state='FINISHED_UNCLAIMED',rewardMode='PRACTICE'}})
            resources=component('PlayerResourceComponent',{schemaVersion=4,gold=0})
            history=component('RunHistoryComponent',{schemaVersion=1,dataVersion=1,entries={}})
            characters=component('CharacterDataComponent',{})
            inventory=component('PlayerInventoryComponent',{})
            core=component('PlayerCoreDataComponent',{})
	            facts=component('PlayerGameplayFactOutboxComponent',{})
	            quests=component('PlayerQuestProgressComponent',{schemaVersion=1})
	            achievements=component('PlayerAchievementProgressComponent',{schemaVersion=1})
	            pending=component('PendingJobComponent',{})
            function characters:ClearRunLock() end
            function core:GrantExpeditionExperience() end
            function run:PrepareRunClaim(profile,id,version)
                local d=self:GetData();return {ok=true,data=d,duplicate=d.run.state=='CLAIMED'} end
            function run:Failure(code,version) return {ok=false,code=code,version=version} end
            function run:Success(value,version) return {ok=true,code='OK',run=value,version=version} end
            function run:CommitRunClaim(data,request,settled)
                data.run.state='CLAIMED';data.version=2;self:ReplaceData(data)
                return self:Success(data.run,2) end
            owner={GetComponent=function(_,name)return components[name]end}
            local names={ActiveRun='PlayerRunStateComponent',Resources='PlayerResourceComponent',
                RunHistory='RunHistoryComponent',Characters='CharacterDataComponent',Inventory='PlayerInventoryComponent',
	                PlayerCore='PlayerCoreDataComponent',GameplayFactOutbox='PlayerGameplayFactOutboxComponent',
	                QuestProgress='PlayerQuestProgressComponent',AchievementProgress='PlayerAchievementProgressComponent',
	                PendingJobs='PendingJobComponent'}
            _PersistenceDomainRegistryLogic={GetDescriptor=function(_,key)return {componentType='script.'..names[key]}end}
            for key,name in pairs(names)do _PersistenceDomainRegistryLogic[key..'Key']=key;saved[key]=components['script.'..name].PayloadJson end
            manager={LoadComplete=true,LoadSucceeded=true,MarkDomainsDirty=function()end,
                SaveDomainsAtomicAndWait=function(_,keys)
                    attempts=attempts+1;if failSave then return false end
                    for _,key in ipairs(keys)do saved[key]=components['script.'..names[key]].PayloadJson end
                    return true end}
            components['script.PlayerDBManagerComponent']=manager
            components['script.PlayerSaveCoordinatorComponent']={WriteInProgress=false,_T={}}
            app.SaveManualReplayArchive=function()return {ok=true,storageKey='manual-replay:run-1'}end
            app.ApplyManualCharacterMeta=function()end
	            _GameplayFactOutboxLogic={Drain=function()end,Stage=function()return true end,StageExplorationAttempt=function()return true end,
	                PrepareDrain=function()return {ok=true,applied=0}end}
            -- Reward engine port: deterministic result only; the actual claim/UoW/evidence path is under test.
            _SettlementLogic={ResumeAll=function(_,value,domains)
                local d=resources:GetData();d.gold=d.gold+25;resources:ReplaceData(d)
                value.settlement={settlementId='settlement:run-1',state='COMPLETE',reportFacts={},cargo={gold=25}}
                history:ReplaceData({schemaVersion=1,dataVersion=1,entries={['settlement:run-1']={
                    runId='run-1',settlementId='settlement:run-1',summary={gold=25},seed=42,
                    replayStorageKey='manual-replay:run-1'}}})
                return {ok=true,code='OK',settlement=value.settlement} end}
            function claim(id)return app:ClaimManual(owner,'target','run-1',1,id)end
            function evidence(id)
                local rows={};_OperatorAccountInspectionLogic:ProjectMatching(rows,'RunHistory',
                    _HttpService:JSONDecode(saved.RunHistory),id)
                return _HttpService:JSONEncode(rows),#rows end
        """)

    def test_failed_save_rolls_back_reward_and_evidence_then_retry_once(self):
        self.lua.execute("""
            local before=history.PayloadJson; failSave=true
            assert(claim('request-1').code=='SAVE_FAILED')
            assert(resources:GetData().gold==0 and history.PayloadJson==before)
            local text,count=evidence('request-1');assert(count==0)
            failSave=false;assert(claim('request-1').ok)
            text,count=evidence('request-1');assert(count==1)
            assert(string.find(text,'COMPLETED_CLAIM_RECORDED',1,true))
            assert(string.find(text,'gold=25',1,true))
            assert(resources:GetData().gold==25 and attempts==2)
        """)

    def test_response_loss_reload_and_new_request_duplicate_preserve_first_evidence(self):
        self.lua.execute("""
            claim('request-first') -- intentionally discard successful response
            run:RestorePayload(saved.ActiveRun);resources:RestorePayload(saved.Resources);history:RestorePayload(saved.RunHistory)
            local before=history.PayloadJson
            local retry=claim('request-retry');assert(retry.ok and retry.duplicate)
            assert(resources:GetData().gold==25 and attempts==1)
            assert(history.PayloadJson==before)
            local text,count=evidence('run-1');assert(count==1)
            assert(string.find(text,'requestId=request-first',1,true))
            local _,missing=evidence('request-retry');assert(missing==0)
        """)

    def test_auto_finalize_evidence_rolls_back_with_atomic_failure(self):
        self.lua.execute("""
            pending.MarkAppliedOperation=function()end
            pending.ProjectAutoJobForClient=function(_,job)return copy(job)end
            _AutoSnapshotRetentionLogic={Archive=function()return {ok=true,record={report={}},storageKey='auto-snapshot:run-1',purgeAtUtcMs=999}end}
            local domains={pending=pending,resources=resources,core=core,history=history}
            local uow=_PersistenceUnitOfWorkLogic:Begin(owner,{{target=pending,domainKey='PendingJobs'},
                {target=resources,domainKey='Resources'},{target=history,domainKey='RunHistory'}})
            local settled=_SettlementLogic:ResumeAll({},domains)
            local job={jobId='run-1',state='CLAIMABLE',version=1,transitionTrace={},snapshot={},rewardMode='PRACTICE'}
            local data={dataVersion=1,jobs={s=job}}
            local r=app:SupportFinalizeAutoSettleJob(owner,uow,domains,data,job,'s','run-1','auto-req',{},settled,
                {simulation={signature='sig',traceCount=3},frozenSnapshot={}})
            assert(r.result.ok)
            assert(history:GetData().entries['settlement:run-1'].requestId=='auto-req')
            assert(history:GetData().entries['settlement:run-1'].snapshotStorageKey=='auto-snapshot:run-1')
            failSave=true
            local response=app:ClaimAutoFinalizeResponse(owner,uow,domains,data,r.result,{},'run-1')
            assert(response.code=='SAVE_FAILED' and resources:GetData().gold==0)
            assert(history:GetData().entries['settlement:run-1']==nil)
            local _,count=evidence('auto-req');assert(count==0)
        """)

    def test_history_reproduction_metadata_survives_serialization(self):
        self.h.load_class('SettlementRewardSupportLogic', {'SupportUpdateHistory'})
        self.lua.execute("""
            _SettlementRewardSupportLogic.BuildHistorySummary=function()return {gold=25,items={{kind='EQUIPMENT',templateId='sword',quantity=1}}}end
            _CharacterLifecycleCatalogLogic={GetLifecycleRule=function()return {historyMaxEntries=20}end}
            _SettlementRewardSupportLogic:SupportUpdateHistory({runId='run-meta',seed=42,dungeonId='dungeon-1',
                contentVersion='old-content',balanceVersion='old-balance',runRulesVersion='old-rules',
                manual={replayAvailable=true,replayStorageKey='manual-replay:run-meta',layoutFingerprint='fingerprint'}},
                {settlementId='settlement:run-meta',settlementAtUtcMs=100,reportFacts={}},history)
            local row=history:GetData().entries['settlement:run-meta']
            assert(row.seed==42 and row.balanceVersion=='old-balance')
            assert(row.claimState==nil)
            local detail=_OperatorAccountInspectionLogic:SettlementEvidence(row)
            assert(string.find(detail,'old-rules',1,true))
            assert(string.find(detail,'manual-replay:run-meta',1,true))
            detail=_OperatorAccountInspectionLogic:EconomicSummary(row)
            assert(string.find(detail,'templateId=sword',1,true) and string.find(detail,'quantity=1',1,true))
        """)

    def test_legacy_or_incomplete_history_does_not_claim_completion(self):
        self.lua.execute("""
            local row={runId='legacy',summary={gold=25}}
            local detail=_OperatorAccountInspectionLogic:SettlementEvidence(row)
            assert(not string.find(detail,'COMPLETED_CLAIM_RECORDED',1,true))
            local before=history.PayloadJson
            app:RecordClaimEvidence(history,{state='BLOCKED_INVENTORY',settlementId='legacy'},'req',{})
            assert(before==history.PayloadJson)
        """)

    def prepare_analytics_claim(self, cause='', winner='', outcome='', exit_code=''):
        """Use the authored claim/UoW/analytics queue; only reward/native IO are ports."""
        self.h.load_class('LiveOpsAnalyticsLogic')
        self.lua.globals().analyticsCase = self.lua.table_from({
            'cause': cause, 'winner': winner, 'outcome': outcome, 'exit_code': exit_code})
        self.lua.execute("""
            analyticsEnabled=true
            _OperationalFlagLogic={IsFeatureEnabled=function()return analyticsEnabled end}
            _UtcSchedulePolicyLogic.NowUtcMs=function()return 1000000 end
            Environment.WorldId='synthetic-claim-analytics'
            _LiveOpsAnalyticsLogic:OnBeginPlay()
            local data=run:GetData()
            data.version=1;data.run.state='FINISHED_UNCLAIMED';data.run.settlement=nil
            data.run.settlementOutcome=analyticsCase.cause;data.run.winner=analyticsCase.winner
            data.run.resultReport={summary={outcomeCode=analyticsCase.outcome,exitCode=analyticsCase.exit_code}}
            run:ReplaceData(data)
        """)

    def analytics_settlements(self):
        rows = json.loads(self.lua.eval("""(function()
            local result={}
            for _,event in ipairs(_LiveOpsAnalyticsLogic._T.queue)do
                if event.event_name=='settlement_committed' then table.insert(result,event) end
            end
            return _HttpService:JSONEncode(result)
        end)()"""))
        # The native JSON port encodes an empty Lua table as an object.
        return [] if rows == {} else rows

    def test_analytics_uses_actual_terminal_category_not_reward_claim_success(self):
        cases = [
            ('SUCCESS', 'PARTY', 'SUCCESS', 'FORMAL_PORT', 'SUCCESS'),
            ('SUCCESS', 'PARTY', 'SUCCESS', 'CENTRAL_GATE', 'SUCCESS'),
            ('SUCCESS', 'PARTY', 'SUCCESS', 'BOSS_DIRECT_EXIT', 'SUCCESS'),
            ('MONSTER_DEFEAT', 'MONSTER', 'FAILED', 'ROUTED', 'DEFEAT'),
            ('DUNGEON_TIMEOUT', 'MONSTER', 'FAILED', 'TIMEOUT', 'DEFEAT'),
            ('SUPPLY_EXHAUSTION', 'MONSTER', 'FAILED', 'SUPPLY_EXHAUSTION', 'DEFEAT'),
            # Escape has a successful report but is not an ordinary clear.
            ('EMERGENCY_ESCAPE', 'MONSTER', 'SUCCESS', 'EMERGENCY_ESCAPE', 'ESCAPE'),
            ('ABANDON_RUN', 'MONSTER', 'FAILED', 'ABANDON', 'CANCEL'),
        ]
        for cause, winner, outcome, exit_code, expected in cases:
            with self.subTest(exit_code=exit_code):
                self.prepare_analytics_claim(cause, winner, outcome, exit_code)
                gold = self.lua.eval('resources:GetData().gold')
                result = self.lua.eval("claim('analytics-result')")
                self.assertTrue(result['ok'])
                rows = self.analytics_settlements()
                self.assertEqual(len(rows), 1)
                self.assertEqual(rows[0]['payload']['outcome'], expected)
                self.assertEqual((rows[0]['payload']['run_id'], rows[0]['payload']['settlement_id']),
                                 ('run-1', 'settlement:run-1'))
                self.assertEqual(self.lua.eval('resources:GetData().gold'), gold + 25)

    def test_analytics_unknown_terminal_facts_do_not_invent_a_success(self):
        self.prepare_analytics_claim()
        self.assertTrue(self.lua.eval("claim('unknown-result').ok"))
        rows = self.analytics_settlements()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['payload']['outcome'], 'UNKNOWN')
        self.assertEqual(self.lua.eval('resources:GetData().gold'), 25)

    def test_analytics_legacy_fallback_uses_only_existing_run_facts(self):
        for cause, winner, expected in (('SUCCESS', 'PARTY', 'SUCCESS'),
                                       ('MONSTER_DEFEAT', 'MONSTER', 'DEFEAT'),
                                       ('EMERGENCY_ESCAPE', 'MONSTER', 'ESCAPE'),
                                       ('ABANDON_RUN', 'MONSTER', 'CANCEL')):
            with self.subTest(cause=cause):
                self.prepare_analytics_claim(cause, winner)
                self.lua.execute('local data=run:GetData();data.run.resultReport=nil;run:ReplaceData(data)')
                self.assertTrue(self.lua.eval("claim('legacy-result').ok"))
                self.assertEqual(self.analytics_settlements()[0]['payload']['outcome'], expected)

    def test_analytics_failed_save_retry_and_duplicate_keep_one_committed_result(self):
        self.prepare_analytics_claim('MONSTER_DEFEAT', 'MONSTER', 'FAILED', 'ROUTED')
        self.lua.execute('failSave=true')
        self.assertEqual(self.lua.eval("claim('retry-result').code"), 'SAVE_FAILED')
        self.assertEqual(self.analytics_settlements(), [])
        self.assertEqual(self.lua.eval('resources:GetData().gold'), 0)
        self.lua.execute('failSave=false')
        self.assertTrue(self.lua.eval("claim('retry-result').ok"))
        before = self.analytics_settlements()
        self.assertEqual(len(before), 1)
        self.assertEqual(before[0]['payload']['outcome'], 'DEFEAT')
        self.assertTrue(self.lua.eval("claim('duplicate-result').duplicate"))
        self.assertEqual(self.analytics_settlements(), before)
        self.assertEqual(self.lua.eval('resources:GetData().gold'), 25)

    def test_analytics_disabled_does_not_change_claim_or_rewards(self):
        self.prepare_analytics_claim('MONSTER_DEFEAT', 'MONSTER', 'FAILED', 'ROUTED')
        self.lua.execute('analyticsEnabled=false')
        self.assertTrue(self.lua.eval("claim('disabled-result').ok"))
        self.assertEqual(self.lua.eval('#_LiveOpsAnalyticsLogic._T.queue'), 0)
        self.assertEqual(self.lua.eval('resources:GetData().gold'), 25)

if __name__=='__main__':unittest.main()
