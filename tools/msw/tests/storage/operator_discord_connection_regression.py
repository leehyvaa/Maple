"""Authoritative Discord setup uses isolated native ports; no real credentials or DB."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness


class DiscordConnectionTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        for name in ('OperatorConnectionLogic', 'OperatorConnectionStorageLogic', 'OperatorDiscordConnectionLogic'):
            self.h.load_class(name)
        self.h.load_class('SupportDiscordStorageLogic', {'ValidWebhook', 'InvalidateConfiguration', 'ReadConfiguration', 'GetPolicy'})
        self.h.lua.execute(r'''
            secret='https://discord.com/api/webhooks/123/synthetic-token'
            raw, writes, calls, allowed, published, phase, readCode, writeCode='',0,0,true,true,'',0,0
            auditFails, httpFails, badReply, conflict=false,false,false,false
            evidence={}
            _UtilLogic={ElapsedSeconds=100}
            Environment={WorldId='world',IsPublishedPlay=function()return published end}
            _OperationalFlagLogic={IsSnapshotVerified=function()return true end}
            _OperatorFeatureGateSupportLogic={IsEnabled=function()return true end}
            _OperatorAuthorizationLogic={ResolveCapability=function()return {ok=allowed,code='FORBIDDEN'} end}
            _OperatorAuditStorageLogic={Record=function(_,user,action,target,ok,code)
                assert(action=='DISCORD_CONNECTION_SAVE' and target==(published and 'PUBLISHED' or 'MAKER'))
                table.insert(evidence,{action=action,target=target,code=code})
                if phase=='audit' then allowed=false end
                return {ok=not auditFails}
            end}
            _DiagnosticLogLogic={BeginStorageObservation=function(_,op,method,values)
                table.insert(evidence,{operation=op,method=method,values=values}) return {} end,
                FinishStorageObservation=function(_,obs,code,value)table.insert(evidence,{code=code,value=value})end}
            log=function(text)table.insert(evidence,text)end
            log_warning=log
            _DataStorageService={GetGlobalDataStorage=function(_,name)
                assert(name=='DE_SUPPORT_DISCORD_PRIVATE_V1','collector settings were touched')
                return {
                    GetAndWait=function(_,key) assert(key=='config');if phase=='read' then allowed=false end;return readCode,raw end,
                    SetAndWait=function(_,key,value) writes=writes+1;if writeCode==0 then raw=value end;return writeCode end,
                    UpdateAndWait=function(_,key,expected,value)
                        writes=writes+1
                        if expected~=raw then return 2000000,raw end
                        if writeCode==0 then raw=value end
                        return writeCode,raw
                    end
                }
            end}
            _HttpService.GetAndWait=function(_,url)
                calls=calls+1;assert(url==secret)
                if phase=='http' then allowed=false end
                if conflict then raw='concurrent-setting' end
                if httpFails then error('secret-bearing exception '..secret) end
                if badReply then return '{"code":10015}' end
                return '{"id":"123","type":1,"channel_id":"456"}'
            end
            function run(verb,input)
                _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+3
                local result=_OperatorConnectionLogic:Execute('operator',{verb=verb,token=input,target='DISCORD',environment='SPOOFED'},
                    {discord=function(user,v,token) return _OperatorDiscordConnectionLogic:ExecuteBody(user,v,token) end})
                assert(not string.find(_HttpService:JSONEncode(result),secret,1,true),'credential in client DTO')
                assert(not string.find(_HttpService:JSONEncode(evidence),secret,1,true),'credential in audit/diagnostics')
                return result
            end
            function savedConfig()
                return {enabled=true,worldId='world',allowMaker=false,webhook=secret,
                    exportWebhook='https://discord.com/api/webhooks/987/retained-export',extension={receipt='keep'}}
            end
        ''')

    def test_native_missing_registration_check_and_environment(self):
        self.h.lua.execute(r'''
            raw=nil
            assert(run('STATUS').code=='CONNECTION_NOT_CONFIGURED' and calls==0 and writes==0)
            assert(run('SAVE',secret).code=='CONNECTION_SAVED' and writes==1)
            local saved=_HttpService:JSONDecode(raw)
            assert(saved.webhook==secret and saved.worldId=='world' and saved.allowMaker==false)
            assert(run('CHECK').code=='CONNECTION_VERIFIED' and writes==1)
            published=false;raw=''
            assert(run('SAVE',secret).environment=='MAKER')
            assert(_HttpService:JSONDecode(raw).allowMaker==true)
        ''')

    def test_authorization_revocation_and_failed_validation_never_write(self):
        self.h.lua.execute(r'''
            allowed=false;assert(run('SAVE',secret).code=='OPERATOR_FORBIDDEN' and calls==0)
            allowed=true
            for _,bad in ipairs({'https://example.invalid/webhook','https://discord.com.evil.invalid/api/webhooks/123/x',
                secret..'?wait=true',secret..'\n','https://discord.com/api/webhooks/123/x/extra'}) do
                assert(run('SAVE',bad).code=='CONNECTION_TOKEN_REQUIRED' and calls==0)
            end
            for _,p in ipairs({'read','http','audit'}) do
                phase=p;allowed=true
                assert(run('SAVE',secret).code=='OPERATOR_FORBIDDEN' and writes==0)
            end
            phase='';allowed=true;auditFails=true
            assert(run('SAVE',secret).code=='CONNECTION_AUDIT_FAILED' and writes==0)
        ''')

    def test_released_config_and_unknown_fields_survive_save_reload(self):
        self.h.lua.execute(r'''
            local original=savedConfig();raw=_HttpService:JSONEncode(original)
            assert(run('STATUS').configured)
            assert(run('SAVE',secret).ok)
            local saved=_HttpService:JSONDecode(raw)
            assert(saved.exportWebhook==original.exportWebhook and saved.extension.receipt=='keep')
            assert(saved.schemaVersion==nil and run('CHECK').verified)
        ''')

    def test_invalid_stored_document_and_native_failure_are_preserved(self):
        self.h.lua.execute(r'''
            local cases={'{bad-json','[]','false','{"schemaVersion":2}','{"webhook":false}'}
            for _,original in ipairs(cases) do
                raw=original
                assert(run('SAVE',secret).code=='CONNECTION_STORAGE_READ_FAILED')
                assert(raw==original and writes==0 and calls==0)
            end
            raw=_HttpService:JSONEncode(savedConfig());local original=raw
            readCode=1000005
            assert(run('SAVE',secret).code=='CONNECTION_STORAGE_READ_FAILED' and writes==0)
            readCode=0;writeCode=1000004
            assert(run('SAVE',secret).code=='CONNECTION_SAVE_UNCONFIRMED' and raw==original)
        ''')

    def test_http_failure_and_conflict_never_replace_another_saved_value(self):
        self.h.lua.execute(r'''
            raw=_HttpService:JSONEncode(savedConfig());local original=raw
            httpFails=true;assert(run('SAVE',secret).code=='CONNECTION_CHECK_FAILED' and raw==original and writes==0)
            httpFails=false;badReply=true
            assert(run('SAVE',secret).code=='CONNECTION_CHECK_FAILED' and writes==0)
            badReply=false;conflict=true
            assert(run('SAVE',secret).code=='CONNECTION_SAVE_UNCONFIRMED' and raw=='concurrent-setting')
        ''')

    def test_cache_invalidation_preserves_pending_work_and_discards_old_reads(self):
        self.h.lua.execute(r'''
            local d=_SupportDiscordStorageLogic
            d.PolicyRules={DISCORD_CONFIG_CACHE_SECONDS=300,DISCORD_PROCESS_SECONDS=10,DISCORD_RETRY_BASE_SECONDS=60}
            local pending={'ticket:pending'};local incidents={{id='incident'}}
            d._T.pending=pending;d._T.incidentPending=incidents
            d._T.configUntil=0
            _SharedStorageLogic={Get=function()
                d:InvalidateConfiguration()
                return {ok=true,value=_HttpService:JSONEncode(savedConfig())}
            end}
            assert(d:ReadConfiguration().enabled==nil and d._T.config==nil and d._T.configUntil==0)
            assert(d._T.pending==pending and d._T.incidentPending==incidents)
            assert(run('SAVE',secret).ok and d._T.pending==pending)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
