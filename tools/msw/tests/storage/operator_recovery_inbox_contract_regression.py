"""Login/hint recovery must consume the same validated released inbox contract.

Real storage JSON reader and recovery methods use copied inbox/jobs with synthetic
entities and application ports. No live DB, account mutations, Maker or MSW locks.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness, method_bodies


class OperatorRecoveryInboxContractTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('OperatorOperationStorageLogic', {'Name','InboxKey','JobKey','Read','ReadInbox'})
        self.h.load_class('OperatorOperationRecoveryLogic', {'OnAccountLogin'})
        self.h.load_class('OperatorAccountResetLogic', {'FindOpenReset','OnAccountLogin'})
        # The host harness parses methods; adapt only the event declaration and execute its authored body.
        source = (ROOT / 'RootDesk/MyDesk/Operator/Application/OperatorOperationRecoveryLogic.mlua').read_text(encoding='utf-8-sig')
        source = source.replace('handler OnOperatorHint(', 'method void OnOperatorHint(')
        for name, _, body in method_bodies(source):
            if name == 'OnOperatorHint':
                self.h.lua.execute('function _OperatorOperationRecoveryLogic:OnOperatorHint(event)\n' + body + '\nend')
                break
        else:
            self.fail('Authored OnOperatorHint body was not found')
        self.h.lua.execute(r'''
            recovery=_OperatorOperationRecoveryLogic; storage=_OperatorOperationStorageLogic
            _OperatorAccountFieldCatalogLogic={OperationStorageName=function() return 'DE_OPERATOR_OPERATIONS_V1' end}
            profile='recovery-profile';id='reserved-review-1234'
            inboxKey=storage:InboxKey(profile);jobKey=storage:JobKey(id)
            records={}
            records[jobKey]=_HttpService:JSONEncode({kind='DE_OPERATOR_OPERATION',schemaVersion=1,
                id=id,targetProfileCode=profile,action='RECLAIM_ASSETS',state='READY'})
            readFail,jobReads,writes,applied,online,copied,throwApply=false,0,0,0,0,0,false
            enabled=true; logs={}
            log=function(message) table.insert(logs,message) end
            _SharedStorageLogic={Get=function(_,name,key)
                assert(name=='DE_OPERATOR_OPERATIONS_V1')
                if key==jobKey then jobReads=jobReads+1 end
                if readFail then return {ok=false,code='STORAGE_READ_FAILED'} end
                return {ok=true,value=records[key] or '',stale=false}
            end,CompareAndSwap=function() writes=writes+1;error('unexpected recovery storage write') end}
            _OperatorFeatureGateSupportLogic={IsEnabled=function(_,flag)
                return enabled and (flag=='OPERATOR_RESERVED_ACTION_ENABLED' or flag=='OPERATOR_ASSET_RECLAIM_ENABLED')
            end}
            _OperationalFlagLogic={LastVerifiedAt=1,RefreshInProgress=false}
            save={Closing=false,WriteInProgress=false,OperationInProgress=false,_T={}}
            failedLoads=0;failedLoadCode=nil
            manager={RequestReady=false,FailLoad=function(_,code) failedLoads=failedLoads+1;failedLoadCode=code end}
            owner={PlayerComponent={ProfileCode=profile,UserId='synthetic-user'},GetComponent=function(_,name)
                if name=='script.PlayerSaveCoordinatorComponent' then return save end
                if name=='script.PlayerDBManagerComponent' then return manager end
            end}
            _OperatorAccountResetLogic.FindOwner=function(_,requested) assert(requested==profile);return owner end
            _OperatorOperationLogic={ApplyReserved=function(_,actor,job,raw)
                assert(actor==owner and job.id==id and raw==records[jobKey]);applied=applied+1
                if throwApply then error('synthetic apply failure') end
            end,ExecuteOnline=function(_,actor,job,raw)
                assert(actor==owner and job.id==id and raw==records[jobKey]);online=online+1
            end,CopyResult=function() copied=copied+1 end}
            function inbox()
                return {kind='DE_OPERATOR_INBOX',schemaVersion=1,profileCode=profile,operationIds={id},
                    extension={receipt='retained-receipt',enabled=false}}
            end
            function hint()
                manager.RequestReady=true
                recovery:OnOperatorHint({PolicyKey='OPERATOR_PLAYER_ACTION',TargetProfileCode=profile,OperationId=id})
            end
            function login()
                manager.RequestReady=false;recovery:OnAccountLogin(owner)
            end
        ''')

    def test_future_misbound_or_wrong_kind_inbox_never_enters_job_application(self):
        self.h.lua.execute(r'''
            for _,cause in ipairs({'FUTURE','PROFILE','KIND','OBJECT','ENTRY'}) do
                local body=inbox()
                if cause=='FUTURE' then body.schemaVersion=2 end
                if cause=='PROFILE' then body.profileCode='other-profile' end
                if cause=='KIND' then body.kind='OTHER' end
                if cause=='OBJECT' then body.operationIds={hidden=id} end
                if cause=='ENTRY' then body.operationIds={id,42} end
                local raw=_HttpService:JSONEncode(body);records[inboxKey]=raw
                jobReads,applied,online=0,0,0
                login();hint()
                assert(jobReads==0 and applied==0 and online==0,'invalid inbox reached recovery execution')
                assert(records[inboxKey]==raw and writes==0 and copied==0 and not save.OperationInProgress)
            end
        ''')

    def test_released_v1_login_and_hint_preserve_raw_refs_and_use_existing_application_boundaries(self):
        self.h.lua.execute(r'''
            records[inboxKey]=_HttpService:JSONEncode(inbox())
            local originalInbox,originalJob=records[inboxKey],records[jobKey]
            login();assert(applied==1 and not save.OperationInProgress)
            hint();assert(online==1 and jobReads==2)
            assert(records[inboxKey]==originalInbox and records[jobKey]==originalJob and writes==0)
            assert(_HttpService:JSONDecode(originalInbox).extension.enabled==false)
        ''')

    def test_missing_empty_or_failed_inbox_does_not_execute_or_initialize_anything(self):
        self.h.lua.execute(r'''
            login();hint()
            local seed=inbox();seed.operationIds=nil
            records[inboxKey]=_HttpService:JSONEncode(seed);local raw=records[inboxKey]
            login();hint();readFail=true;login();hint()
            assert(applied==0 and online==0 and jobReads==0 and writes==0 and records[inboxKey]==raw)
        ''')

    def test_feature_and_existing_business_busy_boundaries_are_preserved(self):
        self.h.lua.execute(r'''
            records[inboxKey]=_HttpService:JSONEncode(inbox())
            enabled=false;login();hint();assert(jobReads==0 and applied==0 and online==0)
            enabled=true;save.OperationInProgress=true;login()
            assert(applied==0 and save.OperationInProgress==true,'existing business owner was released')
            save.OperationInProgress=false;save.Closing=true;login();hint()
            assert(applied==0 and online==0 and writes==0)
        ''')

    def test_application_exception_releases_business_busy_and_is_not_logged_as_completed(self):
        self.h.lua.execute(r'''
            records[inboxKey]=_HttpService:JSONEncode(inbox());throwApply=true
            login()
            assert(applied==1 and not save.OperationInProgress and writes==0)
            assert(#logs==1 and logs[1]=='DE-OPS LOGIN_RECOVERY completed=false',
                'caught recovery failure was logged as completed')
        ''')

    def test_reset_lookup_and_login_also_reject_unsupported_inbox_before_job_reads(self):
        self.h.lua.execute(r'''
            for _,cause in ipairs({'FUTURE','PROFILE','OBJECT'}) do
                local body=inbox()
                if cause=='FUTURE' then body.schemaVersion=2 end
                if cause=='PROFILE' then body.profileCode='other-profile' end
                if cause=='OBJECT' then body.operationIds={hidden=id} end
                local raw=_HttpService:JSONEncode(body);records[inboxKey]=raw
                jobReads,failedLoads=0,0;manager.RequestReady=false
                local existing=_OperatorAccountResetLogic:FindOpenReset(profile)
                assert(not existing.ok and existing.code=='INBOX_READ_FAILED','invalid inbox allowed a new reset lookup')
                _OperatorAccountResetLogic:OnAccountLogin(owner)
                assert(failedLoads==1 and failedLoadCode=='ACCOUNT_RESET_INBOX_INVALID')
                assert(jobReads==0 and writes==0 and applied==0 and online==0 and not save.OperationInProgress)
                assert(records[inboxKey]==raw)
            end
        ''')

    def test_existing_membership_cannot_bypass_the_validated_inbox_boundary(self):
        self.h.load_class('OperatorOperationLogic', {'EnsureInbox'})
        self.h.lua.execute(r'''
            local job=_HttpService:JSONDecode(records[jobKey])
            for _,cause in ipairs({'FUTURE','PROFILE','KIND'}) do
                local body=inbox()
                if cause=='FUTURE' then body.schemaVersion=2 end
                if cause=='PROFILE' then body.profileCode='other-profile' end
                if cause=='KIND' then body.kind='OTHER' end
                local raw=_HttpService:JSONEncode(body);records[inboxKey]=raw
                local result=_OperatorOperationLogic:EnsureInbox(job)
                assert(not result.ok and result.code=='INBOX_LINK_PENDING','existing id bypassed inbox validation')
                assert(result.operationId==id and result.effectState=='READY' and records[inboxKey]==raw and writes==0)
            end
            records[inboxKey]=_HttpService:JSONEncode(inbox())
            assert(_OperatorOperationLogic:EnsureInbox(job).ok and writes==0)
        ''')


if __name__=='__main__':
    unittest.main(verbosity=2)
