"""Run authored account preset, selection, preview and deferred persistence paths."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness


class AppearancePresetRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class("AppearancePresetDomainLogic")
        self.h.load_class("AppearanceCodeLogic", only={"DecodeSelection", "IsSelectionValid"})
        self.h.load_class("CharacterMetaApplicationLogic", only={"DecodeAppearanceSelection", "IsAppearanceSelectionValid", "HandleSaveAppearancePreset"})
        self.h.lua.execute('''
            domain=_AppearancePresetDomainLogic
            function appearance(hair)
                return {hairIndex=hair or 1,faceIndex=2,outfitIndex=1,capIndex=0,
                    coatIndex=3,longcoatIndex=0,pantsIndex=4,gloveIndex=1,shoesIndex=2,
                    capeIndex=0,outfitMode="COAT_PANTS",seed=789,appearanceStyle="FEMININE",
                    bodyRuid=string.rep("a",32),eyeAccessoryRuid=string.rep("b",32),
                    faceAccessoryRuid="",wingCosmeticId=""}
            end
            _CharacterGenerationCatalogLogic={
                PoolCount=function() return 100 end,
                GetEditableAppearance=function(_,a) return a end,
                GetRuleInteger=function() return 10 end,
                BuildAppearanceFromSelection=function(_,seed,selection,style)
                    local a=appearance(selection.hairIndex)
                    a.seed=seed; a.appearanceStyle=style
                    a.bodyRuid="DIFFERENT"; a.eyeAccessoryRuid="DIFFERENT"
                    return a
                end
            }
            _CharacterMetaDomainLogic={BuildAppearanceFromSelection=function()return appearance(9)end}
            data={schemaVersion=4,dataVersion=1,wallet={appearance_token=2}}
        ''')

    def run_lua(self, code):
        return self.h.lua.eval("function() " + code + " end")()

    def test_three_slots_and_legacy_save_round_trip(self):
        self.run_lua('''
            assert(domain:Validate(nil))
            for slot=1,3 do assert(domain:Store(data,slot,0,appearance(slot)).mutated) end
            assert(domain:Validate(data.appearancePresets))
            assert(not domain:Store(data,4,0,appearance()).ok)
            local raw=_HttpService:JSONEncode(data)
            assert(#_HttpService:JSONEncode(data.appearancePresets)<4000)
            local restored=_HttpService:JSONDecode(raw)
            assert(restored.appearancePresets["3"].revision==1)
            assert(restored.wallet.appearance_token==2)
        ''')

    def test_overwrite_no_op_and_late_request(self):
        self.run_lua('''
            assert(domain:Store(data,1,0,appearance(1)).ok)
            assert(not domain:Store(data,1,1,appearance(1)).mutated)
            assert(data.dataVersion==2)
            assert(domain:Store(data,1,1,appearance(2)).mutated)
            assert(domain:Store(data,1,1,appearance(3)).code=="PRESET_CHANGED")
            assert(data.appearancePresets["1"].selectionCode:sub(1,1)=="2")
        ''')

    def test_shared_look_source_and_reference_revision(self):
        self.run_lua('''
            domain:Store(data,1,0,appearance(7))
            local entry=data.appearancePresets["1"]
            local selection=_CharacterMetaApplicationLogic:DecodeAppearanceSelection(entry.selectionCode.."|1|1")
            local first=domain:Resolve(data,selection,"account","character-a","MASCULINE")
            local second=domain:Resolve(data,selection,"account","character-b","MASCULINE")
            assert(first.ok and second.ok and first.appearance.seed==second.appearance.seed)
            assert(first.appearance.hairIndex==7 and first.appearance.bodyRuid==string.rep("a",32))
            assert(second.appearance.eyeAccessoryRuid==string.rep("b",32))
            selection.presetRevision=2
            assert(domain:Resolve(data,selection,"account","character-b","").code=="PRESET_CHANGED")
            assert(_CharacterMetaApplicationLogic:DecodeAppearanceSelection(entry.selectionCode.."|4|1")==nil)
        ''')

    def test_empty_projection_is_a_json_object(self):
        self.run_lua('''
            local projection=domain:Project(data)
            assert(projection.schemaVersion==1)
            assert(_HttpService:JSONDecode(_HttpService:JSONEncode(projection)).schemaVersion==1)
        ''')

    def test_application_defers_storage_and_keeps_tokens(self):
        self.run_lua('''
            writes,commits=0,0
            _DataStorageService=setmetatable({},{__index=function()error("preset direct DB call")end})
            _CharacterMetaApplicationLogic.ValidateRequest=function()return "OK"end
            local resources={CreateWorkingCopy=function()return _HttpService:JSONDecode(_HttpService:JSONEncode(data))end,
                ReplaceData=function(_,draft)data=draft end,GetData=function()return data end}
            local characters={GetData=function()return {}end}
            local owner={GetComponent=function(_,name)
                if name=="script.PlayerResourceComponent" then return resources else return characters end
            end}
            _CharacterMetaApplicationLogic.FindOwner=function()return owner end
            _CharacterMetaDomainLogic.FindCharacter=function()return {appearance=appearance(4)}end
            _PersistenceDomainRegistryLogic={ResourcesKey="RESOURCES"}
            _PersistenceUnitOfWorkLogic={Begin=function()return {ok=true}end,
                Commit=function(_,unit,options)
                    commits=commits+1
                    assert(options.deferKeys[1]=="RESOURCES" and options.reason=="APPEARANCE_PRESET")
                    return {ok=true,code="OK",mutated=true,deferred=true}
                end}
            local result=_CharacterMetaApplicationLogic:HandleSaveAppearancePreset("u","c",1,0,"","NONE",true,"op")
            assert(result.ok and commits==1 and data.wallet.appearance_token==2)
            assert(_HttpService:JSONDecode(result.payloadJson).presets["1"].available)
            assert(_HttpService:JSONDecode(result.payloadJson).resourceDataVersion==data.dataVersion)
            assert(_CharacterMetaApplicationLogic:HandleSaveAppearancePreset("u","c",1,1,"","NONE",true,"op2").ok)
            assert(commits==1)
        ''')


if __name__ == "__main__":
    unittest.main()
