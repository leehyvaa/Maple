"""Rows 55-58: actual squad migrations retain raw source on deterministic refusal."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class SquadLoadRows(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class('SquadDataComponent')
        self.h.load_class('SpecialFormationRulesLogic')
        self.lua.execute('''
            _DataStorageService=setmetatable({},{__index=function()error('squad migration IO')end})
            squad_ready=true;squad_bad_id=false;squad_collision=false;squad_count=2
            _SquadRuleCatalogLogic={
                EnsureLoaded=function()return squad_ready end,
                GetInteger=function(_,key)return ({REGULAR_SQUAD_COUNT=squad_count,REGULAR_MEMBER_REQUIRED=3,
                    SPECIAL_MEMBER_REQUIRED=4})[key]end,
                NormalizePersistedSquadId=function(_,id)return squad_collision and 'collision' or id end,
                BuildRegularSquadId=function(_,index)return squad_bad_id and '' or 'squad-'..tostring(index)end}
            squad_component=_SquadDataComponent
            squad_component.Entity={GetComponent=function()return nil end}
            function squad_source()
                return {schemaVersion=1,dataVersion=7,activeSquadId='squad-1',
                    squads={{squadId='squad-1',version=4},{squadId='squad-2',version=5}},
                    unknown={receipt='preserve'},dispatchPresets={}}
            end
            function squad_refused(data,code)
                local raw=_HttpService:JSONEncode(data)
                squad_component:Hydrate(raw)
                local result=squad_component:MigrateToCurrent()
                assert(not result.ok and result.code==code,tostring(result.code))
                assert(squad_component.PayloadJson==raw,'refusal published a partial normalized squad')
                local cached=squad_component:GetData()
                assert(cached.squads[1].squadId==data.squads[1].squadId and cached.unknown.receipt=='preserve')
            end
        ''')

    def test_row_55_catalog_and_generated_id_failure_do_not_rebuild_formations(self):
        self.lua.execute('''
            squad_ready=false;squad_refused(squad_source(),'SQUAD_RULE_NOT_READY')
            squad_ready=true;squad_bad_id=true
            local data=squad_source();data.squads[1].squadId=''
            squad_refused(data,'SQUAD_ID_POLICY_INVALID')
        ''')

    def test_row_56_unknown_schema_refuses_but_known_nil_and_two_migrate_once(self):
        self.lua.execute('''
            for _,version in ipairs({0,3,999,'future',false})do
                local data=squad_source();data.schemaVersion=version
                squad_refused(data,'SQUAD_SCHEMA_UNSUPPORTED')
            end
            for _,version in ipairs({'absent',2})do
                local data=squad_source()
                if version=='absent' then data.schemaVersion=nil else data.schemaVersion=version end
                squad_component:Hydrate(_HttpService:JSONEncode(data))
                local result=squad_component:MigrateToCurrent()
                assert(result.ok and result.changed,tostring(result.code))
                assert(squad_component:ValidatePayload())
                local raw=squad_component.PayloadJson
                assert(squad_component:GetData().unknown.receipt=='preserve')
                squad_component:Hydrate(raw);result=squad_component:MigrateToCurrent()
                assert(result.ok and not result.changed and squad_component.PayloadJson==raw)
            end
        ''')

    def test_row_57_alias_collision_keeps_both_original_squad_identities(self):
        self.lua.execute("squad_collision=true;squad_refused(squad_source(),'SQUAD_ID_MIGRATION_CONFLICT')")

    def test_row_58_reduced_capacity_and_invalid_version_keep_owned_slots(self):
        self.lua.execute('''
            squad_count=1;squad_refused(squad_source(),'SQUAD_COUNT_UNSUPPORTED')
            squad_count=2
            for _,value in ipairs({0,-1,.5,'7',9007199254740992})do
                local data=squad_source();data.dataVersion=value
                squad_refused(data,'SQUAD_DATA_VERSION_INVALID')
            end
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
