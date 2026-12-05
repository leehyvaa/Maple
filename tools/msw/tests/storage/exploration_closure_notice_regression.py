"""Authored acknowledgement/UoW/component bodies; storage and UI delivery are detached ports."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
sys.path.insert(0, str(ROOT / 'tools/msw/tests/ui'))
from mlua_test_harness import create_harness
from ui_request_ownership_regression import load_authored_handler


class ExplorationClosureNoticeRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        for name in ('ExplorationClosureNoticeApplicationLogic', 'ExplorationClosureNoticePolicyLogic',
                     'PersistenceUnitOfWorkLogic', 'PersistencePayloadCacheLogic'):
            self.h.load_class(name)
        for name in ('PlayerRunStateComponent', 'PendingJobComponent'):
            self.h.load_class(name, {'RestorePayload', 'CreateWorkingCopy', 'GetData'})
        self.lua.execute(r'''
            notice = _ExplorationClosureNoticeApplicationLogic
            policy = _ExplorationClosureNoticePolicyLogic
            run = _PlayerRunStateComponent; pending = _PendingJobComponent
            saveCalls = 0; saveOk = true; saved = {}
            types = {ActiveRun='script.PlayerRunStateComponent', PendingJobs='script.PendingJobComponent'}
            owner = {PlayerComponent={ProfileCode='fixture'}}
            manager = {LoadComplete=true, LoadSucceeded=true,
                MarkDomainsDirty=function() end,
                SaveDomainsAtomicAndWait=function(_,keys,reason)
                    assert(reason=='EXPLORATION_CLOSURE_ACK')
                    saveCalls=saveCalls+1
                    if saveOk then
                        for _,key in ipairs(keys) do saved[key]=owner:GetComponent(types[key]).PayloadJson end
                    end
                    return saveOk
                end}
            function owner:GetComponent(name)
                if name=='script.PlayerDBManagerComponent' then return manager end
                if name==types.ActiveRun then return run end
                if name==types.PendingJobs then return pending end
            end
            _PersistenceHooksLogic = {SaveCoordinatorState=function()
                return {present=true,writeInProgress=false} end}
            _PersistenceDomainRegistryLogic = {ActiveRunKey='ActiveRun',PendingJobsKey='PendingJobs',
                GetDescriptor=function(_,key) return {componentType=types[key]} end}
            run:RestorePayload(_HttpService:JSONEncode({schemaVersion=1,dataVersion=8,version=6,
                ownerProfileCode='fixture',state='NONE',lastActionId='leave-abandon:old-run',
                lastActionKind='EPHEMERAL_LEAVE_ABANDON',
                lastEphemeralClosure={kind='DISCONNECT_ABANDON',runId='old-run'},
                run={runId='',state='NONE',version=6}}))
            pending:RestorePayload(_HttpService:JSONEncode({schemaVersion=1,dataVersion=12,
                lastEphemeralClosure={kind='DISCONNECT_ABANDON',count=2},
                jobs={clinic={jobId='clinic',state='RUNNING',endUtcMs=1234},
                    unclaimed={jobId='finished',state='SETTLEMENT',settlementDraftStorageKey='draft:keep'}},
                appliedOps={entries={['paid:keep']=true}},
                autoResultHistory={old={settlementId='claim:keep'}},
                marketReleaseOutbox={entries={['mail:keep']={state='PENDING'}}},
                extension={unknownField='preserve'}}))
            beforeRun=run.PayloadJson; beforePending=pending.PayloadJson
            function overview() return policy:BuildNotice(run:GetData(),pending:GetData()) end
            shown=overview()
            function confirm() return notice:Acknowledge(owner,shown.manualToken,shown.autoToken) end
        ''')

    def test_old_records_confirm_once_then_survive_reload_without_losing_work_or_receipts(self):
        self.lua.execute('assert(confirm().ok and saveCalls==1); run:RestorePayload(saved.ActiveRun); pending:RestorePayload(saved.PendingJobs); assert(overview()==nil)')
        for old, component in (('beforeRun', 'run'), ('beforePending', 'pending')):
            before = json.loads(str(self.lua.globals()[old]))
            after = json.loads(str(self.lua.globals()[component].PayloadJson))
            before['lastEphemeralClosure']['acknowledged'] = True
            before['dataVersion'] += 1
            self.assertEqual(before, after)
        self.lua.execute('assert(confirm().ok and saveCalls==1, "duplicate acknowledgement must not write again")')

    def test_failed_save_restores_original_bytes_and_keeps_notice_pending(self):
        self.lua.execute(r'''
            saveOk=false
            local result=confirm()
            assert(not result.ok and result.code=='SAVE_FAILED' and saveCalls==1)
            assert(run.PayloadJson==beforeRun and pending.PayloadJson==beforePending and overview()~=nil)
            saveOk=true; assert(confirm().ok and overview()==nil and saveCalls==2)
        ''')

    def test_load_gate_blocks_writes_and_does_not_replace_original_data(self):
        self.lua.execute(r'''
            manager.LoadSucceeded=false
            assert(not confirm().ok and saveCalls==0)
            assert(run.PayloadJson==beforeRun and pending.PayloadJson==beforePending)
            run:RestorePayload('')
            assert(not confirm().ok and saveCalls==0 and run.PayloadJson=='')
        ''')

    def test_old_confirmation_does_not_acknowledge_newer_closure_or_partially_change_manual(self):
        self.lua.execute(r'''
            local nextData=pending:CreateWorkingCopy()
            nextData.lastEphemeralClosure={kind='DISCONNECT_ABANDON',count=1,noticeId='new-closure'}
            nextData.dataVersion=13
            pending:RestorePayload(_HttpService:JSONEncode(nextData))
            local untouched=pending.PayloadJson
            local result=confirm()
            assert(not result.ok and result.code=='VERSION_CONFLICT' and saveCalls==0)
            assert(run.PayloadJson==beforeRun and pending.PayloadJson==untouched)
        ''')

    def test_new_auto_identity_survives_unrelated_pending_job_updates(self):
        self.lua.execute(r'''
            local data=pending:CreateWorkingCopy()
            data.lastEphemeralClosure.noticeId='auto-unique'
            pending:RestorePayload(_HttpService:JSONEncode(data)); shown=overview()
            data.dataVersion=data.dataVersion+1; data.jobs.clinic.state='READY'
            pending:RestorePayload(_HttpService:JSONEncode(data))
            assert(confirm().ok and overview()==nil and pending:GetData().jobs.clinic.state=='READY')
        ''')

    def test_new_disconnect_is_shown_after_previous_one_was_confirmed(self):
        self.lua.execute(r'''
            assert(confirm().ok and overview()==nil)
            local data=run:CreateWorkingCopy()
            data.lastEphemeralClosure={kind='DISCONNECT_ABANDON',runId='another-run'}
            data.dataVersion=data.dataVersion+1
            run:RestorePayload(_HttpService:JSONEncode(data))
            local nextNotice=overview()
            assert(nextNotice.manualToken~=shown.manualToken and nextNotice.autoToken=='')
            assert(not confirm().ok and overview()~=nil)
        ''')

    def test_manual_abandon_or_acknowledged_manual_does_not_hide_pending_auto_notice(self):
        self.lua.execute(r'''
            local data=run:CreateWorkingCopy()
            data.lastEphemeralClosure.kind='ABANDON'
            run:RestorePayload(_HttpService:JSONEncode(data))
            local view=overview()
            assert(view.manualToken=='' and view.autoToken~='')
            local untouched=run.PayloadJson
            assert(notice:Acknowledge(owner,'',view.autoToken).ok and run.PayloadJson==untouched)
            assert(saved.ActiveRun==nil and saved.PendingJobs~=nil and overview()==nil)
        ''')

    def test_legacy_auto_version_conflict_is_retryable_and_read_does_not_mutate(self):
        self.lua.execute(r'''
            assert(overview()~=nil and saveCalls==0 and pending.PayloadJson==beforePending)
            local data=pending:CreateWorkingCopy(); data.dataVersion=data.dataVersion+1
            pending:RestorePayload(_HttpService:JSONEncode(data))
            assert(not confirm().ok and run.PayloadJson==beforeRun and saveCalls==0)
            shown=overview(); assert(confirm().ok and overview()==nil)
        ''')

    def test_client_keeps_unknown_ack_without_replay_and_only_fast_success_navigates(self):
        self.h.load_class('HeadquartersExplorationEntryLogic')
        self.h.load_class('UIRequestWaitLogic')
        load_authored_handler(self.h, 'HeadquartersExplorationEntryLogic', 'OnRequestResult')
        self.lua.execute(r'''
            isvalid=function(v)return v~=nil end
            _PostSettlementGrowthQueueLogic={Active=false}
            _UIPresentationEventBusLogic={DecodePresentationEnvelope=function(_,topic,action,raw)
                return _HttpService:JSONDecode(raw) end}
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end,FormatLegacy=function(_,text)return text end}
            notices={}; navigations={}; requests={}; timers={}
            _TimerService={ClearTimer=function()end,SetTimerOnce=function(_,fn)
                table.insert(timers,fn);return #timers end}
            _NoticePopupLogic={ShowNotice=function(_,n)table.insert(notices,n);return true end,
                Show=function()end}
            _UIScreenStateLogic={CurrentScreen='PRODUCT_HOME',Navigate=function(_,action)table.insert(navigations,action)end}
            _GameRequestBridgeExplorationLogic={RequestAcknowledgeExplorationClosure=function(_,bridge,manual,auto,id)
                table.insert(requests,{manual=manual,auto=auto,id=id}) end}
            local entry=_HeadquartersExplorationEntryLogic
            local button={Enable=true}
            entry.GetContext=function()return {ScreenRoot={Enable=true},GetCurrentScreen=function()return 'HOME'end,
                GetBridge=function()return {}end,ManualButton=button}end
            local view={explorationClosure=shown}
            entry:Present(view)
            -- Escape closes the single-button modal without a confirmation callback.
            assert(entry.Phase=='IDLE' and button.Enable and #requests==0 and #navigations==0)
            notices[1].onConfirm()
            assert(entry.Phase=='ACK_CLOSURE' and #requests==1 and #navigations==0)
            notices[1].onConfirm(); assert(#requests==1)
            local function reply(id,ok)
                entry:OnRequestResult({Topic='REQUEST_RESULT',Action='AcknowledgeExplorationClosure',
                    PayloadJson=_HttpService:JSONEncode({clientActionId=id,ok=ok,code=ok and 'OK' or 'SAVE_FAILED'})})
            end
            reply('stale',true); assert(entry.Phase=='ACK_CLOSURE' and #navigations==0)
            reply(requests[1].id,false); assert(entry.Phase=='RECOVERING' and button.Enable and #navigations==0)
            notices[1].onConfirm(); assert(#requests==1,'unknown ACK was reissued with a new id')
            _UIRequestWaitLogic:Advance(10); assert(button.Enable and #timers==0)
            reply(requests[1].id,true); assert(#navigations==0, 'late success must wait for post-proof read')
            -- Reads are OFF here (no policy port): the confirmed outcome frees HOME instead of holding RECOVERING for the session.
            assert(entry._T.entryPending==nil and entry.Phase=='IDLE' and button.Enable)
            entry:OnEndPlay()
            entry:Present(view); notices[#notices].onConfirm()
            reply(requests[2].id,true)
            assert(entry.Phase=='IDLE' and #navigations==1 and navigations[1]=='OPEN_DUNGEON_EXPEDITION')
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
