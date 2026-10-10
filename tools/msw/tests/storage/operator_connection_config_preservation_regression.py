"""Private connection configuration decode/update preserves released raw documents.

The authored application/storage methods run with fake credentials and HTTP/native
ports. No collector, live DB, player data, Maker or actual credentials are accessed.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class OperatorConnectionConfigPreservationTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('OperatorConnectionStorageLogic')
        self.h.load_class('OperatorConnectionLogic')
        self.h.lua.execute(r'''
            connection=_OperatorConnectionLogic
            Environment={WorldId='synthetic-world',IsPublishedPlay=function() return true end}
            _UtilLogic.ElapsedSeconds=100
            _OperationalFlagLogic={IsSnapshotVerified=function() return true end}
            _OperatorFeatureGateSupportLogic={IsEnabled=function() return true end}
            _OperatorAuthorizationLogic={ResolveCapability=function() return {ok=true} end}
            _OperatorAuditStorageLogic={Record=function() return {ok=true} end}
            _LiveOpsTransportStorageLogic={InvalidateConfiguration=function() invalidations=invalidations+1 end}
            HttpContentType={ApplicationJson=1}
            fakeCredential=string.rep('synthetic-only-',4)
            raw,reads,writes,calls,invalidations,readCode,writeCode='',0,0,0,0,0,0
            _DataStorageService={GetGlobalDataStorage=function(_,name)
                assert(name=='DE_LIVEOPS_TRANSPORT_PRIVATE_V1')
                return {
                    GetAndWait=function(_,key) assert(key=='config');reads=reads+1;return readCode,raw end,
                    SetAndWait=function(_,key,value)
                        assert(key=='config');writes=writes+1
                        if writeCode==0 then raw=value;readCode=0 end
                        return writeCode
                    end,
                    UpdateAndWait=function(_,key,expected,value)
                        assert(key=='config' and expected==raw);writes=writes+1
                        if writeCode==0 then raw=value end
                        return writeCode,raw
                    end
                }
            end}
            _HttpService.PostAndWait=function(_,url,body,kind,headers)
                assert(url==connection.CollectorOrigin..'/checkpoint')
                assert(headers.Authorization=='Bearer '..fakeCredential)
                assert(not string.find(body,fakeCredential,1,true))
                calls=calls+1
                return _HttpService:JSONEncode({ok=true,present=false,count=0,failed=0})
            end
            function config()
                return {enabled=true,worldId=Environment.WorldId,url=connection.CollectorOrigin,
                    token=fakeCredential,allowMaker=false,extension={receipt='retained-config-evidence',enabled=false}}
            end
            function run(verb)
                _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+3
                local result=connection:Execute('operator',{verb=verb,token=fakeCredential})
                assert(not string.find(_HttpService:JSONEncode(result),fakeCredential,1,true),'private value in DTO')
                return result
            end
        ''')

    def test_invalid_or_future_document_blocks_status_check_and_save_without_overwrite(self):
        self.h.lua.execute(r'''
            local cases={'{bad-json','[]','false'}
            for _,field in ipairs({'enabled','allowMaker','worldId','url','token','schemaVersion'}) do
                local value=config()
                if field=='schemaVersion' then value[field]=2
                elseif field=='enabled' or field=='allowMaker' then value[field]='true'
                else value[field]={wrong='type'} end
                table.insert(cases,_HttpService:JSONEncode(value))
            end
            for _,original in ipairs(cases) do
                raw=original
                for _,verb in ipairs({'STATUS','CHECK','SAVE'}) do
                    local result=run(verb)
                    assert(not result.ok and result.code=='CONNECTION_STORAGE_READ_FAILED','invalid original was treated as unconfigured')
                    assert(raw==original and writes==0 and calls==0 and invalidations==0)
                end
            end
        ''')

    def test_released_configuration_save_reload_preserves_extensions_and_legacy_envelope(self):
        self.h.lua.execute(r'''
            local previous=config();previous.url=previous.url..'/'
            raw=_HttpService:JSONEncode(previous)
            assert(run('STATUS').configured and calls==0)
            assert(run('SAVE').code=='CONNECTION_SAVED' and writes==1 and calls==1)
            local reloaded=_HttpService:JSONDecode(raw)
            assert(reloaded.schemaVersion==nil and reloaded.enabled and reloaded.allowMaker==false)
            assert(reloaded.worldId==Environment.WorldId and reloaded.token==fakeCredential)
            assert(reloaded.extension.receipt=='retained-config-evidence' and reloaded.extension.enabled==false)
            assert(run('CHECK').code=='CONNECTION_VERIFIED' and writes==1 and calls==2)
        ''')

    def test_new_missing_key_and_disabled_config_keep_existing_first_registration_path(self):
        self.h.lua.execute(r'''
            readCode=1000002
            assert(run('STATUS').code=='CONNECTION_NOT_CONFIGURED' and writes==0)
            assert(run('SAVE').code=='CONNECTION_SAVED' and writes==1)
            raw=_HttpService:JSONEncode({enabled=false,extension={enabled=false}})
            assert(run('SAVE').code=='CONNECTION_SAVED' and writes==2)
            local reloaded=_HttpService:JSONDecode(raw)
            assert(reloaded.enabled and reloaded.extension.enabled==false)
        ''')

    def test_native_read_and_write_failure_preserve_original_and_existing_uncertainty_code(self):
        self.h.lua.execute(r'''
            raw=_HttpService:JSONEncode(config());local original=raw
            readCode=1000005
            assert(run('SAVE').code=='CONNECTION_STORAGE_READ_FAILED')
            assert(raw==original and calls==0 and writes==0)
            readCode=0;writeCode=1000004
            assert(run('SAVE').code=='CONNECTION_SAVE_UNCONFIRMED')
            assert(raw==original and calls==1 and writes==1)
        ''')


if __name__=='__main__':
    unittest.main(verbosity=2)
