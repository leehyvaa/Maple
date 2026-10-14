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

        cls.h.load_class('PlayerSaveCoordinatorComponent', {'WriteJournalWithRecovery'})

    def setUp(self):
        self.lua.execute('''
            test_logs = {}
            function log(s) table.insert(test_logs,s) end
            function log_warning(s) table.insert(test_logs,s) end
            function log_error(s) table.insert(test_logs,s) end
            function isvalid(x) return x ~= nil and not x.destroyed end
            reads,writes,waits,closing=0,0,0,false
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
            local r=save:WriteJournalWithRecovery(expected,
                {key='opsjournal:one',raw=expected['opsjournal:one']},'SETTLEMENT_ACK')
            assert(r.code==0 and #r.keys==3 and reads==1 and writes==1)
            assert(manager.LoadSucceeded and not manager.UnsafeSession)
            assert(manager._T.persistenceIncidentId==nil)
            nativeCode,reads,writes=0,0,0
            local normal=save:WriteJournalWithRecovery(expected,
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
