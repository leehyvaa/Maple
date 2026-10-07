"""Keep released summary records intact on invalid reads and stale reset epochs.

Exercises authored methods with synthetic GlobalDataStorage and actual JSON codec.
No Maker or live user/storage access; read/replace/reload of v1 copies only.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class OperatorSummaryStorageBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('MasterDataValueLogic', {'CopyJsonSafe'})
        self.h.load_class('OperatorPlayerSummaryStorageLogic')
        self.h.lua.execute(r'''
            writer = _OperatorPlayerSummaryStorageLogic
            _OperatorAccountFieldCatalogLogic={SummaryStorageName=function() return 'DE_OPERATOR_ACCOUNT_SUMMARY_V1' end}
            _SharedStorageLogic={MissingCode=function() return 1000002 end}
            DataStorageKeyInfo=function(key,version,tag) return {Key=key,Tag=tag} end
            saved,writeCount,readCode,writeCode=nil,0,0,0
            _DataStorageService={GetGlobalDataStorage=function(_,name)
                assert(name=='DE_OPERATOR_ACCOUNT_SUMMARY_V1')
                return {
                    GetAndWait=function(_,key)
                        assert(key=='summary:profile-a')
                        return readCode,saved or ''
                    end,
                    SetByInfoAndWait=function(_,info,raw)
                        assert(info.Key=='summary:profile-a' and info.Tag=='summary')
                        writeCount=writeCount+1
                        if writeCode==0 then saved=raw end
                        return writeCode
                    end
                }
            end}
            logs,warnings={},{}
            log=function(message) table.insert(logs,message) end
            log_warning=function(message) table.insert(warnings,message) end
            function summary(epoch,time)
                return {kind='DE_OPERATOR_ACCOUNT_SUMMARY',schemaVersion=1,profileCode='profile-a',
                    resetEpoch=epoch,observedAtUtcMs=time,resources={gold=50},
                    progression={level=3},counts={activeCharacters=2},expeditionName='Saved account'}
            end
        ''')

    def test_failed_invalid_future_or_misbound_existing_records_are_not_replaced(self):
        self.h.lua.execute(r'''
            local cases={'{bad-json','[]','false'}
            for _,mutation in ipairs({'KIND','VERSION','PROFILE','EPOCH','TIME'}) do
                local body=summary(1,100)
                if mutation=='KIND' then body.kind='OTHER' end
                if mutation=='VERSION' then body.schemaVersion=2 end
                if mutation=='PROFILE' then body.profileCode='another-profile' end
                if mutation=='EPOCH' then body.resetEpoch='1' end
                if mutation=='TIME' then body.observedAtUtcMs='100' end
                table.insert(cases,_HttpService:JSONEncode(body))
            end
            for _,raw in ipairs(cases) do
                saved,writeCount=raw,0
                writer:WriteIfNewer(summary(2,200))
                assert(saved==raw and writeCount==0,'invalid existing summary was rewritten')
            end
            saved=_HttpService:JSONEncode(summary(1,100)); local original=saved
            for _,code in ipairs({1000004,1000005}) do
                readCode,writeCount=code,0
                writer:WriteIfNewer(summary(2,200))
                assert(saved==original and writeCount==0)
            end
        ''')

    def test_epoch_precedes_clock_for_released_summary_replacement_and_reload(self):
        self.h.lua.execute(r'''
            saved=_HttpService:JSONEncode(summary(3,1000)); local original=saved
            writer:WriteIfNewer(summary(2,2000))
            assert(saved==original and writeCount==0,'pre-reset summary replaced a newer reset epoch')
            writer:WriteIfNewer(summary(3,900))
            assert(saved==original and writeCount==0,'older observation replaced a newer one')
            writer:WriteIfNewer(summary(4,800))
            local reloaded=_HttpService:JSONDecode(saved)
            assert(writeCount==1 and reloaded.resetEpoch==4 and reloaded.observedAtUtcMs==800)
            assert(reloaded.resources.gold==50 and reloaded.progression.level==3)
            writer:WriteIfNewer(summary(4,801))
            reloaded=_HttpService:JSONDecode(saved)
            assert(writeCount==2 and reloaded.observedAtUtcMs==801)
        ''')

    def test_missing_record_and_v1_without_epoch_or_time_keep_existing_default_semantics(self):
        self.h.lua.execute(r'''
            readCode=1000002
            writer:WriteIfNewer(summary(0,100))
            local body=_HttpService:JSONDecode(saved)
            assert(writeCount==1 and body.schemaVersion==1 and body.profileCode=='profile-a')
            readCode=0; body.resetEpoch=nil; body.observedAtUtcMs=nil
            saved=_HttpService:JSONEncode(body)
            writer:WriteIfNewer(summary(0,101))
            body=_HttpService:JSONDecode(saved)
            assert(writeCount==2 and body.resetEpoch==0 and body.observedAtUtcMs==101)
            local original=saved
            writer:WriteIfNewer(summary(nil,99))
            assert(saved==original and writeCount==2,'missing legacy epoch means zero, not a reset override')
        ''')

    def test_invalid_candidate_and_failed_write_do_not_claim_success(self):
        self.h.lua.execute(r'''
            saved=_HttpService:JSONEncode(summary(0,100)); local original=saved
            local candidate=summary(1,200); candidate.schemaVersion=2
            writer:WriteIfNewer(candidate)
            assert(saved==original and writeCount==0,'unrecognized candidate entered persistence')
            logs,warnings={},{}; writeCode=1000005
            writer:WriteIfNewer(summary(1,200))
            assert(saved==original and writeCount==1)
            assert(#warnings>0,'failed write needs observable native outcome')
            for _,message in ipairs(logs) do
                assert(not string.find(message,'DE-OPS SUMMARY_WRITE',1,true),'failed write logged as success')
            end
        ''')


if __name__=='__main__':
    unittest.main(verbosity=2)
