"""Exercise the real export RPC, caller validation and published roster policy.

Only user entities, the roster storage document, account data and reply transport
are synthetic ports. No actual user data is read or exported.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class OperatorExportAuthorizationTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        for name in ['OperatorDataExplorerLogic', 'OperatorAuthorizationLogic',
                     'OperatorProfileCodeLogic', 'OperatorInspectionPolicyLogic']:
            self.h.load_class(name)
        self.lua = self.h.lua
        self.lua.execute('''
            Environment={WorldId='synthetic-world',IsPublishedPlay=function() return true end}
            _UtilLogic.ElapsedSeconds=100
            _UtcSchedulePolicyLogic={NowUtcMs=function() return 100000 end}
            _ProjectReadinessLogic={EnsureReady=function() return true end}
            _PersistenceRuntimePolicyCatalogLogic={
                GetRequestRateLimitSpec=function() return {maxCalls=100,refillPerSecond=100} end,
                GetClientLoadPollPolicy=function() return {intervalSeconds=1} end,
                GetInteger=function() return 100 end
            }
            _MasterDataValueLogic.CopyJsonSafe=function(_,value) return copy(value) end
            _SupportInquiryPolicyLogic={BuildId='synthetic-build'}
            _PersistenceDomainRegistryLogic.GetDescriptor=function()
                return {maxBytes=20000,schemaVersion=1,codecId='synthetic'}
            end
            _PersistencePayloadCodecLogic={DecodePayload=function(_,raw) return {ok=true,logicalJson=raw} end}
            roster={entries={
                admin={enabled=true,roles={SECURITY_ADMIN=true},expiresAtUtcMs=0},
                delegated={enabled=true,roles={READ=true},expiresAtUtcMs=0},
                second={enabled=true,roles={READ=true},expiresAtUtcMs=0},
                disabled={enabled=false,roles={READ=true},expiresAtUtcMs=0},
                expired={enabled=true,roles={READ=true},expiresAtUtcMs=99999}
            }}
            rosterUnavailable=false
            _OperatorRosterStorageLogic.LoadDocument=function()
                return {ok=not rosterUnavailable,missing=false,data=roster}
            end
            _OperatorRosterStorageLogic.LoadLegacy=function() return nil end
            users={}
            for _,id in ipairs({'ordinary','admin','delegated','second','disabled','expired'}) do
                users[id]={Id='entity-'..id,PlayerComponent={UserId=id,ProfileCode=id}}
            end
            _UserService={GetUserEntityByUserId=function(_,id) return users[id] end}
            bridge=_GameRequestBridgeComponent
            bridge.SecurityReady=true
            for _,entity in pairs(users) do
                entity.GetComponent=function(_,kind)
                    if kind=='script.GameRequestBridgeComponent' then return bridge end
                    if kind=='script.PlayerIdentityComponent' then return {MatchesCurrentPlayer=function() return true end} end
                    if kind=='script.PlayerDBManagerComponent' then return {LoadComplete=true,LoadSucceeded=true,RequestReady=true} end
                end
            end
            bridge.SendTrackedResult=function(_,action,ok,code,message,payload)
                reply={ok=ok,code=code,payload=payload}
            end
            accountReads=0
            revokeDuringRead=false
            _SharedStorageLogic={Get=function(_,name,key)
                assert(name=='DE_OPERATOR_ROSTER_V1' and key:sub(1,9)=='operator:')
                return {ok=true,missing=true,value='',stale=false}
            end,ReadAccountInspectionKeys=function(_,profile,keys)
                accountReads=accountReads+1
                local values={}
                for _,key in ipairs(keys) do
                    values[key]=_HttpService:JSONEncode({schemaVersion=1,ownerProfileCode=profile,
                        evidence='synthetic-game-record'})
                end
                if revokeDuringRead then roster.entries[senderUserId].enabled=false end
                return {ok=true,values=values}
            end}
            function beginExport(user)
                senderUserId=user bridge.Entity=users[user] reply=nil
                _GameRequestBridgeFeatureLogic:RequestBeginOperatorAccountExport(bridge,
                    '{"targetProfileCode":"synthetic-other-account"}', 'export-request-0001')
                assert(reply~=nil,'RPC produced no reply')
                return reply
            end
            function getPart(user,id)
                senderUserId=user bridge.Entity=users[user] reply=nil
                _GameRequestBridgeFeatureLogic:RequestGetOperatorAccountExportPart(bridge,
                    _HttpService:JSONEncode({exportId=id,page=1}), 'export-part-0001')
                assert(reply~=nil,'RPC produced no part reply')
                return reply
            end
            function denied(result)
                assert(not result.ok and result.code=='CAPABILITY_FORBIDDEN')
                local envelope=_HttpService:JSONDecode(result.payload)
                assert(envelope.report==nil)
            end
        ''')

    def test_ordinary_user_is_denied_before_any_account_read(self):
        self.lua.execute('''
            denied(beginExport('ordinary'))
            denied(getPart('ordinary','guessed-export'))
            assert(accountReads==0 and _OperatorDataExplorerLogic.Sessions.ordinary==nil)
        ''')

    def test_admin_and_delegated_read_role_can_export(self):
        self.lua.execute('''
            for _,user in ipairs({'admin','delegated'}) do
                local result=beginExport(user) assert(result.ok,result.code)
                local part=_HttpService:JSONDecode(result.payload).report
                assert(part.kind=='DE_ACCOUNT_EXPORT_PART' and #part.data>0)
                local again=getPart(user,part.exportId) assert(again.ok)
                assert(_HttpService:JSONDecode(again.payload).report.data==part.data)
            end
            assert(accountReads==2)
        ''')

    def test_disabled_and_expired_roster_entries_are_denied(self):
        self.lua.execute('''
            denied(beginExport('disabled')) denied(beginExport('expired'))
            assert(accountReads==0)
        ''')

    def test_roster_read_failure_denies_without_account_access(self):
        self.lua.execute('''
            rosterUnavailable=true
            denied(beginExport('admin'))
            assert(accountReads==0)
        ''')

    def test_revocation_during_storage_wait_discards_result(self):
        self.lua.execute('''
            revokeDuringRead=true
            denied(beginExport('delegated'))
            assert(accountReads==1 and _OperatorDataExplorerLogic.Sessions.delegated==nil)
        ''')

    def test_revocation_blocks_and_deletes_cached_export(self):
        self.lua.execute('''
            local first=beginExport('delegated') assert(first.ok)
            local id=_HttpService:JSONDecode(first.payload).report.exportId
            roster.entries.delegated.enabled=false
            denied(getPart('delegated',id))
            assert(accountReads==1 and _OperatorDataExplorerLogic.Sessions.delegated==nil)
            roster.entries.delegated.enabled=true
            assert(getPart('delegated',id).code=='EXPORT_EXPIRED')
        ''')

    def test_another_authorized_user_cannot_fetch_someone_elses_export(self):
        self.lua.execute('''
            local first=beginExport('admin') assert(first.ok)
            local id=_HttpService:JSONDecode(first.payload).report.exportId
            assert(getPart('second',id).code=='EXPORT_EXPIRED')
            assert(accountReads==1 and _OperatorDataExplorerLogic.Sessions.admin~=nil)
        ''')

    def test_direct_entry_and_command_wrapper_share_same_policy(self):
        self.lua.execute('''
            local explorer=_OperatorDataExplorerLogic
            assert(explorer:ExportAccount('ordinary','synthetic-other-account').code=='CAPABILITY_FORBIDDEN')
            assert(explorer:Run('ordinary',{'accounts','export','synthetic-other-account'}).code=='CAPABILITY_FORBIDDEN')
            assert(accountReads==0)
            assert(explorer:Run('delegated',{'accounts','export','synthetic-other-account'}).ok)
            assert(accountReads==1)
        ''')

    def test_console_result_audit_wait_rechecks_account_read(self):
        self.h.load_class('OperatorCommandLogic', {'BuildAuditTarget', 'Finish', 'RequiredReadResponseCapability'})
        self.lua.execute('''
            local command={handlerId='ACCOUNT_DIRECTORY',keyword='accounts'}
            local explorer=_OperatorDataExplorerLogic
            explorer.Sessions.delegated={exportId='old',parts={'private-bytes'},exportExpires=1000}
            _OperatorAuditStorageLogic={Record=function()
                roster.entries.delegated.enabled=false
                return {ok=true,recordId='audit-1'}
            end}
            local result=_OperatorCommandLogic:Finish('delegated',command,{'accounts','export','target'},
                {ok=true,code='OK',report={data='private-bytes'}})
            assert(not result.ok and result.code=='CAPABILITY_FORBIDDEN' and result.report==nil)
            assert(result.auditId=='audit-1' and explorer.Sessions.delegated==nil)
            roster.entries.delegated.enabled=true
            assert(explorer:ExportPart('delegated','old',1).code=='EXPORT_EXPIRED')
            _OperatorAuditStorageLogic.Record=function()
                return {ok=true,recordId='audit-2'}
            end
            result=_OperatorCommandLogic:Finish('delegated',command,{'accounts','help'},
                {ok=true,code='OK',report={data='authorized'}})
            assert(result.ok and result.report.data=='authorized' and result.auditId=='audit-2')
        ''')

    def test_archive_revoke_during_journal_wait_prevents_document_send(self):
        self.lua.execute('''
            local explorer=_OperatorDataExplorerLogic
            local session={scan={id='scan-1',offset=1,limit=1,exported=0,failed=0,
                pages={GetCurrentPageDatas=function() return {{UserId='synthetic-other-account'}} end}},
                pendingArchiveProfile='synthetic-other-account',archiveRaw='{"kind":"synthetic-export"}'}
            explorer.Sessions.delegated=session
            local sends=0
            _LiveOpsTransportStorageLogic={
                Request=function() return {ok=true,present=false,count=0,failed=0} end,
                Send=function() sends=sends+1 return true end}
            _LiveOpsJournalStorageLogic={ArchivePage=function(_,profile,kind)
                assert(profile=='synthetic-other-account')
                if kind=='opsactivity' then roster.entries.delegated.enabled=false end
                return {ok=true,complete=true}
            end}
            explorer:ArchiveAccount('delegated',session)
            assert(sends==0 and explorer.Sessions.delegated==nil)
        ''')

    def test_archive_revoke_during_account_read_prevents_failure_send(self):
        self.lua.execute('''
            local explorer=_OperatorDataExplorerLogic
            local session={scan={id='scan-2',offset=1,limit=1,exported=0,failed=0,
                pages={GetCurrentPageDatas=function() return {{UserId='synthetic-other-account'}} end}}}
            explorer.Sessions.delegated=session
            local sends=0
            _LiveOpsTransportStorageLogic={
                Request=function() return {ok=true,present=false,count=0,failed=0} end,
                Send=function() sends=sends+1 return true end}
            explorer.EncodeAccountExport=function()
                roster.entries.delegated.enabled=false
                return {ok=false,code='CAPABILITY_FORBIDDEN'}
            end
            explorer:ArchiveAccount('delegated',session)
            assert(sends==0 and explorer.Sessions.delegated==nil)
        ''')


if __name__ == '__main__':
    unittest.main()
