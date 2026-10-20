"""Execute authored recovery with explicit native IO ports; never touch the live DB."""
import json
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / '.builder-work/ui-review-deps'))
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class WriteRecoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.lua = cls.h.lua
        for name in ('PersistenceWriteRecoveryLogic', 'LiveOpsJournalStorageLogic',
                     'PersistenceIncidentLogic', 'AccountMaintenanceOverlayLogic',
                     'TutorialProgressSupportLogic'):
            cls.h.load_class(name)

        cls.h.load_class('PlayerSaveCoordinatorComponent', {'BuildPersistenceContext'})

    def setUp(self):
        self.lua.execute('''
            test_logs = {}
            function log(s) table.insert(test_logs,s) end
            function log_warning(s) table.insert(test_logs,s) end
            function log_error(s) table.insert(test_logs,s) end
            function isvalid(x) return x ~= nil and not x.destroyed end
            reads,writes,waits,closing=0,0,0,false
            _UtilLogic.ElapsedSeconds=0
            expected={PlayerCore='new balance and tutorial',ActiveRun='settled receipt',
                ['opsjournal:one']='immutable receipt'}
            baseline={PlayerCore='old balance and tutorial',ActiveRun='settled receipt'}
            actual={PlayerCore=baseline.PlayerCore,ActiveRun=baseline.ActiveRun}
            req={code=1000001,reason='TUTORIAL_PROGRESS',values=expected,before=baseline,journalKey='opsjournal:one'}
            ports={alive=function()return not closing end,
                pause=function(n) assert(n==2); waits=waits+1 end,
                read=function(keys) reads=reads+1;return {code=0,values=actual} end,
                write=function(values)
                    writes=writes+1
                    local keys={}
                    for k,v in pairs(values)do assert(v==expected[k]);actual[k]=v;table.insert(keys,k)end
                    return {code=0,keys=keys}
                end}
            function recover()return _PersistenceWriteRecoveryLogic:Resolve(req,ports)end
        ''')

    def check(self, script):
        self.lua.execute(script)

    def test_internal_error_unchanged_retries_exact_transaction_once(self):
        self.check("local r=recover();assert(r.ok and r.resolution=='RETRIED' and writes==1 and reads==1)")

    def test_lost_ack_confirms_without_regrant_or_rewrite(self):
        self.check("actual=expected; req.code=1000004; local r=recover();assert(r.ok and writes==0 and reads==1)")

    def test_missing_ack_with_success_code_is_read_back(self):
        self.check("actual=expected; req.code=0; local r=recover();assert(r.ok and writes==0)")

    def test_timeout_absent_marker_does_not_authorize_rewrite(self):
        self.check("req.code=1000004;local r=recover();assert(not r.ok and reads==3 and writes==0)")

    def test_missing_baseline_does_not_authorize_rewrite(self):
        self.check("req.before={};local r=recover();assert(not r.ok and reads==3 and writes==0)")

    def test_foreign_or_partial_data_preserved(self):
        self.check("actual.PlayerCore='newer data';local r=recover();assert(not r.ok and writes==0 and actual.PlayerCore=='newer data')")

    def test_marker_without_all_payloads_is_conflict(self):
        self.check("actual['opsjournal:one']=expected['opsjournal:one'];local r=recover();assert(not r.ok and r.resolution=='CONFLICT' and reads==1 and writes==0)")

    def test_conflicting_marker_never_rewritten(self):
        self.check("actual['opsjournal:one']='other';local r=recover();assert(not r.ok and writes==0 and reads==1)")

    def test_only_reviewed_tutorial_writes_retry(self):
        self.check("for _,reason in ipairs({'PAID_GRANT','SETTLEMENT_ACK','ACCOUNT_RESET','TUTORIAL_GRANT','USER_LEAVE'})do req.reason=reason;local r=recover();assert(not r.ok and writes==0)end")

    def test_credit_exhaustion_and_bad_request_do_not_retry(self):
        self.check("for _,code in ipairs({1000005,1000003,1000006,-1})do req.code=code;assert(not recover().ok)end;assert(reads==0 and writes==0 and waits==0)")

    def test_read_failure_is_not_absence_and_quota_stops(self):
        self.check("ports.read=function()reads=reads+1;return {code=1000005}end;local r=recover();assert(not r.ok and reads==1 and writes==0)")

    def test_read_errors_then_success(self):
        self.check("ports.read=function()reads=reads+1;if reads<3 then return {code=1000001}end;return {code=0,values=expected}end;assert(recover().ok and reads==3 and writes==0)")

    def test_live_incident_partial_read_then_chest_retry_keeps_original_grant(self):
        self.check('''
            req.reason='LEAGUE_REWARD_CHEST'
            ports.read=function()
                reads=reads+1
                if reads==1 then return {code=1000006,values=expected} end
                return {code=0,values=actual}
            end
            local r=recover()
            assert(r.ok and r.resolution=='RETRIED' and reads==2 and writes==1)
            for key,raw in pairs(expected)do assert(actual[key]==raw)end
            req.code=1000004
            assert(recover().ok and writes==1,'reconnect or a lost ACK must not repeat the grant')
        ''')

    def test_legacy_connected_flag_cannot_create_unbounded_failed_reads(self):
        self.check('''
            req.keepConnected=true;req.reason='LEAGUE_REWARD_CHEST'
            local delays={}
            ports.pause=function(n)table.insert(delays,n)end
            ports.read=function()
                reads=reads+1;assert(reads<=10,'recovery did not finish')
                if reads<10 then return {code=1000006}end
                return {code=0,values=expected}
            end
            local r=recover()
            assert(not r.ok and reads==3 and writes==0 and #delays==3)
            assert(delays[1]==2 and delays[3]==2 and r.nextCheckDelay==10)
        ''')

    def test_read_quota_ends_round_and_returns_explicit_retry_cooldown(self):
        self.check('''
            req.keepConnected=true
            local delays={}
            ports.pause=function(n)table.insert(delays,n)end
            ports.read=function()
                reads=reads+1
                if reads==1 then return {code=1000005}end
                return {code=0,values=expected}
            end
            local r=recover()
            assert(not r.ok and reads==1 and writes==0 and #delays==1 and r.nextCheckDelay==60)
        ''')

    def test_connected_timeout_only_reads_until_late_commit(self):
        self.check('''
            req.keepConnected=true;req.code=1000004;req.reason='LEAGUE_REWARD_CHEST'
            ports.pause=function()end
            ports.read=function()
                reads=reads+1;assert(reads<=6)
                return {code=0,values=reads<6 and baseline or expected}
            end
            assert(not recover().ok and reads==3 and writes==0)
            assert(recover().ok and reads==6 and writes==0,'only the explicit second round may confirm later data')
        ''')

    def test_connected_recovery_leaves_without_late_io_or_ack(self):
        self.check('''
            req.keepConnected=true
            ports.pause=function()waits=waits+1;if waits==2 then closing=true end end
            ports.read=function()reads=reads+1;return {code=1000006}end
            local r=recover()
            assert(not r.ok and r.resolution=='CLOSING' and reads==1 and writes==0)
        ''')

    def test_repeated_internal_rejection_can_cancel_only_after_fresh_unchanged_proof(self):
        self.check('''
            req.reason='LEAGUE_REWARD_CHEST';req.allowCancel=true
            ports.write=function()writes=writes+1;return {code=1000001,keys={}}end
            local r=recover()
            assert(not r.ok and r.safeToRollback and r.resolution=='NOT_COMMITTED' and reads==3 and writes==2)
            req.code=1000004;reads,writes=0,0
            r=recover()
            assert(not r.ok and not r.safeToRollback and reads==3 and writes==0)
        ''')

    def test_elapsed_budget_prevents_another_native_call_after_slow_read(self):
        self.check('''
            local now=0;ports.now=function()return now end
            ports.pause=function(n)now=now+n end
            ports.read=function()reads=reads+1;now=now+20;return {code=1000006}end
            local r=recover()
            assert(not r.ok and reads==1 and writes==0 and r.resolution=='CONFIRMATION_BUDGET_EXHAUSTED')
        ''')

    def test_explicit_write_rejection_survives_failed_confirmation_round(self):
        self.check('''
            req.code=1000005;req.confirmationOnly=true;req.writeRejected=true;req.allowCancel=true
            ports.read=function()reads=reads+1;return {code=1000006}end
            local r=recover()
            assert(not r.ok and r.writeRejected and r.writeCode==1000005 and reads==3)
            req.writeRejected=r.writeRejected
            ports.read=function()reads=reads+1;return {code=0,values=baseline}end
            r=recover()
            assert(r.safeToRollback and reads==4 and writes==0)
        ''')

    def test_explicit_round_after_write_exception_never_guesses_noncommit(self):
        self.check('''
            req.code=-1;req.confirmationOnly=true;req.allowCancel=true;req.reason='LEAGUE_REWARD_CHEST'
            local r=recover()
            assert(not r.ok and not r.safeToRollback and reads==3 and writes==0)
            actual=expected
            assert(recover().ok and writes==0)
        ''')

    def test_native_recovery_reads_distinguish_unwritten_marker_from_corruption(self):
        self.check('''
            local rows={}
            _DataStorageService={GetUserDataStorage=function()return {BatchGetAndWait=function()
                return 0,{IsLastPage=true,GetCurrentPageDatas=function()return rows end}
            end}end}
            local owner={PlayerComponent={ProfileCode='fixture'}}
            local function read()return _LiveOpsJournalStorageLogic:ReadRecoveryValues(owner,{'PlayerCore','opsjournal:one'})end
            rows={{KeyInfo={Key='PlayerCore'},Value=baseline.PlayerCore},
                {KeyInfo={Key='opsjournal:one',Version='*0'}}}
            local r=read()
            assert(r.code==0 and r.values.PlayerCore==baseline.PlayerCore and r.values['opsjournal:one']==nil)
            assert(_PersistenceWriteRecoveryLogic:CompareSnapshot(
                {PlayerCore=expected.PlayerCore,['opsjournal:one']=expected['opsjournal:one']},
                {PlayerCore=baseline.PlayerCore},'opsjournal:one',r.values)=='UNCHANGED')
            rows[2].Value='';assert(read().values['opsjournal:one']=='','empty stored string is present')
            for _,bad in ipairs({false,123})do rows[2].Value=bad;assert(read().invalid==true)end
            rows[2].Value=nil;rows[2].KeyInfo.Version='stored-version';assert(read().invalid==true)
            rows[2].KeyInfo.Version='*0';rows[3]=rows[2];assert(read().invalid==true,'duplicate absent rows are invalid')
        ''')

    def test_late_committed_timeout_is_confirmed(self):
        self.check("req.code=1000004;ports.read=function()reads=reads+1;return {code=0,values=reads<3 and baseline or expected}end;assert(recover().ok and writes==0)")

    def test_repeated_failure_is_bounded(self):
        self.check("ports.write=function()writes=writes+1;return {code=1000001,keys={}}end;local r=recover();assert(not r.ok and writes==2 and reads==3 and waits==3)")

    def test_retry_lost_ack_does_not_duplicate_write(self):
        self.check("ports.write=function(v)writes=writes+1;actual=v;return {code=1000004,keys={}}end;assert(recover().ok and writes==1 and reads==2)")

    def test_close_during_wait_stops_io(self):
        self.check("ports.pause=function()closing=true end;assert(not recover().ok and reads==0 and writes==0)")

    def test_close_during_read_never_retries(self):
        self.check("ports.read=function()closing=true;return {code=0,values=baseline}end;assert(not recover().ok and writes==0)")

    def test_exception_after_write_only_confirms(self):
        self.check("ports.write=function(v)writes=writes+1;actual=v;error('lost response')end;assert(recover().ok and writes==1)")

    def test_native_adapter_normal_and_failed_ack(self):
        self.check('''
            save=setmetatable({_T={accountLayout={physicalConfirmed=baseline}},WriteInProgress=true,Closing=false},
                {__index=_PlayerSaveCoordinatorComponent})
            manager={_T={},LoadComplete=true,LoadSucceeded=true,UnsafeSession=false}
            owner={PlayerComponent={ProfileCode='fixture',UserId='user'},GetComponent=function(_,name)
                if name=='script.PlayerSaveCoordinatorComponent'then return save end
                if name=='script.PlayerDBManagerComponent'then return manager end end}
            save.Entity=owner
            nativeCode=1000004
            DataStorageKeyInfo=function(k,v,t)return {Key=k,Tag=t}end
            _DataStorageService={GetUserDataStorage=function(_,profile)
                assert(profile=='fixture');return {
                TransactSetByInfoAndWait=function(_,tagged)
                    assert(save.WriteInProgress and not manager.UnsafeSession)
                    writes=writes+1;local keys={}
                    for info,raw in pairs(tagged)do actual[info.Key]=raw;table.insert(keys,info)end
                    return nativeCode,nativeCode==0 and keys or {}
                end,
                BatchGetAndWait=function(_,keys)
                    assert(save.WriteInProgress);reads=reads+1;local rows={}
                    for _,k in ipairs(keys)do if actual[k]~=nil then table.insert(rows,{KeyInfo={Key=k},Value=actual[k]})end end
                    return 0,{IsLastPage=true,GetCurrentPageDatas=function()return rows end}
                end} end}
            local originalIncident=_PersistenceIncidentLogic
            _PersistenceIncidentLogic={Begin=function()return 'incident'end,Finish=function()end}
            wait=function()end
            local r=_PersistenceWritePipelineLogic:WriteJournalWithRecovery(save:BuildPersistenceContext(),expected,
                {key='opsjournal:one',raw=expected['opsjournal:one']},'SETTLEMENT_ACK')
            assert(r.code==1000004 and #r.keys==0 and reads==0 and writes==1)
            assert(r.confirmation~=nil and r.confirmation.values.PlayerCore==expected.PlayerCore)
            assert(r.recovery.resolution=='PENDING_BACKGROUND' and r.recovery.reads==0)
            assert(manager.LoadSucceeded and not manager.UnsafeSession)
            assert(manager._T.persistenceIncidentId=='incident')
            nativeCode,reads,writes=0,0,0
            local normal=_PersistenceWritePipelineLogic:WriteJournalWithRecovery(save:BuildPersistenceContext(),expected,
                {key='opsjournal:one',raw=expected['opsjournal:one']},'TUTORIAL_PROGRESS')
            _PersistenceIncidentLogic=originalIncident
            assert(normal.code==0 and #normal.keys==3 and reads==0 and writes==1)
        ''')

    def test_released_snapshot_raw_values_survive_retry_and_reload(self):
        source = os.environ.get('DE_RELEASED_SNAPSHOT')
        if not source:
            self.skipTest('Explicit private released snapshot path not provided')
        docs = [json.loads(line)['document'] for line in Path(source).read_text(encoding='utf-8-sig').splitlines()]
        backup = next(d for d in docs if d['kind'] == 'DE_ACCOUNT_RESET_BACKUP')
        self.assertEqual(len(backup['domains']), 13)
        self.lua.globals().released = self.lua.table_from(backup['domains'])
        self.check('''
            expected={};baseline={};actual={}
            for k,raw in pairs(released)do expected[k]=raw;baseline[k]=raw;actual[k]=raw end
            expected['opsjournal:one']='immutable receipt'
            req.values,req.before=expected,baseline
            assert(recover().ok and writes==1)
            for k,raw in pairs(released)do assert(actual[k]==raw,'released domain changed: '..k)end
            req.code=1000004
            assert(recover().ok and writes==1,'reconnect must not grant or write again')
        ''')


if __name__ == '__main__':
    unittest.main()
