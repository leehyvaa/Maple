"""Exercise expanded appearance selection, recolor families and old save compatibility."""
import csv
import sys
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(TOOLS))
from mlua_test_harness import create_harness


class AppearanceExpansionRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        for name in ("MasterDataValueLogic", "DeterministicRandomLogic", "CharacterAvatarPartCatalogSupportLogic",
                     "CharacterAppearanceGenerationSupportLogic", "CharacterGenerationCatalogLogic",
                     "AppearanceCodeLogic", "AppearancePresetDomainLogic", "AvatarAppearanceUILogic"):
            cls.h.load_class(name)
        cls.h.load_class("CharacterMetaApplicationLogic", only={"HandleAppearancePage"})
        cls.h.load_class("UIScreenHistoryExpeditionAdaptersLogic", only={"AppearanceAdapter"})
        data = TOOLS.parents[1] / "RootDesk/MyDesk/Data/Catalogs"
        def rows(name):
            with (data / f"{name}.csv").open(encoding="utf-8-sig", newline="") as f:
                return list(csv.DictReader(f))
        def dataset(name):
            values = rows(name)
            return cls.h.lua.table_from({"GetRowCount": lambda _: len(values),
                "GetCell": lambda _, index, key: values[index - 1].get(key, "")})
        g = cls.h.lua.globals()
        g.partData = dataset("AvatarPartPoolData")
        g.categoryData = dataset("AvatarPartCategoryData")
        g.rules = cls.h.lua.table_from({r["ruleId"]: int(r["numberValue"])
                                        for r in rows("CharacterGenerationRuleData")})
        cls.h.lua.execute('''
            catalog=_CharacterGenerationCatalogLogic
            local loaded=catalog:LoadAvatarPoolCatalog(categoryData,partData,rules)
            assert(loaded.ok)
            catalog.Pools=loaded.pools;catalog.PartEntries=loaded.partEntries
            catalog.OutfitSets=loaded.outfitSets;catalog.VariantGroups=loaded.variantGroups
            catalog.IndexByRuid=loaded.indexByRuid;catalog.Rules=rules;catalog.IsReady=true
            function selected()
                return {hairIndex=1,faceIndex=1,outfitIndex=1,capIndex=0,coatIndex=1,
                    longcoatIndex=0,pantsIndex=1,gloveIndex=1,shoesIndex=1,capeIndex=0,
                    outfitMode="COAT_PANTS",bodyIndex=2,eyeAccessoryIndex=3,
                    faceAccessoryIndex=4,earAccessoryIndex=5,earIndex=4}
            end
        ''')

    def run_lua(self, code):
        self.h.lua.execute(code)

    def test_all_new_slots_survive_selection_and_compact_round_trip(self):
        self.run_lua('''
            local a=catalog:BuildAppearanceFromSelection(321,selected(),"FEMININE")
            local wire=_AppearancePresetDomainLogic:SelectionCode(a)
            local choice=_AppearanceCodeLogic:DecodeSelection(wire)
            assert(_AppearanceCodeLogic:IsSelectionValid(choice))
            local compact=_AppearanceCodeLogic:Encode(a)
            local restored=_AppearanceCodeLogic:Decode(_HttpService:JSONDecode(_HttpService:JSONEncode(compact)))
            for _,field in ipairs({"body","eyeAccessory","faceAccessory","earAccessory","ear","hair","face"}) do
                assert(restored[field.."Ruid"]==a[field.."Ruid"],field)
                assert(restored[field.."Index"]==a[field.."Index"],field)
            end
            assert(compact.bodyRuid==nil and compact.earRuid==nil)
        ''')

    def test_native_slot_bounds_and_optional_unequip(self):
        self.run_lua('''
            for _,field in ipairs({"bodyIndex","eyeAccessoryIndex","faceAccessoryIndex","earAccessoryIndex","earIndex"}) do
                local s=selected();s[field]=999999
                assert(not _AppearanceCodeLogic:IsSelectionValid(s),field)
                s[field]=0
                assert(_AppearanceCodeLogic:IsSelectionValid(s)==(field~="bodyIndex"),field)
            end
            local s=selected();s.eyeAccessoryIndex=0;s.faceAccessoryIndex=0;s.earAccessoryIndex=0;s.earIndex=0
            local a=catalog:BuildAppearanceFromSelection(123,s,"")
            assert(a.eyeAccessoryRuid=="" and a.faceAccessoryRuid=="" and a.earAccessoryRuid=="" and a.earRuid=="")
            local wire=_AppearancePresetDomainLogic:SelectionCode(a)
            assert(_AppearanceCodeLogic:DecodeSelection(wire.."|1|2").presetRevision==2)
            assert(_AppearanceCodeLogic:DecodeSelection(wire.."|")==nil)
            assert(_AppearanceCodeLogic:DecodeSelection("1e999|1|1|0|1|0|1|1|1|0|COAT_PANTS")==nil)
            assert(_AppearanceCodeLogic:DecodeSelection("1||1|0|1|0|1|1|1|0|COAT_PANTS")==nil)
        ''')

    def test_renderer_preloads_applies_and_clears_ear_slots(self):
        self.run_lua('''
            local renderer=_AvatarAppearanceUILogic
            renderer.CachedRuids={};renderer.AppliedEntities={}
            local a=catalog:BuildAppearanceFromSelection(123,selected(),"")
            local ruids={};renderer:CollectAppearanceRuids(a,{},ruids)
            local found={};for _,ruid in ipairs(ruids)do found[ruid]=true end
            assert(found[a.earRuid] and found[a.earAccessoryRuid])
            local avatar={Id="appearance-expansion",CostumeManagerComponent={}}
            renderer:Apply(avatar,a)
            assert(renderer:IsApplied(avatar,a))
            assert(avatar.CostumeManagerComponent.CustomEarEquip==a.earRuid)
            local s=selected();s.earIndex=0;s.earAccessoryIndex=0
            local next=catalog:BuildAppearanceFromSelection(123,s,"")
            renderer:Apply(avatar,next)
            assert(renderer:IsApplied(avatar,next))
            assert(avatar.CostumeManagerComponent.CustomEarEquip=="" and avatar.CostumeManagerComponent.CustomEarAccessoryEquip=="")
        ''')

    def test_history_restores_new_parts_category_and_preset_source(self):
        self.run_lua('''
            _CharacterDetailUILogic={TargetCharacterId="",Snapshot={marker=1},BodyIndex=3,EyeAccessoryIndex=4,
                FaceAccessoryIndex=5,EarAccessoryIndex=6,EarIndex=2,HairIndex=42,FaceIndex=43,
                CurrentCharacter=function()return {characterId="owned"}end,GetAppearanceContext=function()return {}end}
            _MaintenanceAppearanceLayoutLogic={Category=16,CategoryGroup=1,Page=2,CurrentPreview=false,PresetSlot=3,Render=function()end}
            local calls=0
            _CharacterAppearanceSelectionSupportLogic={PresetSourceSlot=2,PresetSourceRevision=7,PresetOutfitIndex=99,
                RequestAppearancePreview=function()calls=calls+1 end,
                CurrentWingCosmeticId=function()return 'NONE'end,
                WingCosmeticOptions=function()return {{id='NONE'}}end}
            local adapter=_UIScreenHistoryExpeditionAdaptersLogic:AppearanceAdapter()
            local state=adapter.capture();local pending={}
            assert(adapter.open(state,pending).action=="OPEN_APPEARANCE")
            local view=_CharacterDetailUILogic
            view.Snapshot={marker=2};view.BodyIndex=1;view.EarIndex=0;view.EarAccessoryIndex=0
            _CharacterAppearanceSelectionSupportLogic.PresetSourceSlot=0
            assert(adapter.apply(state,pending))
            assert(view.BodyIndex==3 and view.EarIndex==2 and view.EarAccessoryIndex==6 and view.HairIndex==42)
            assert(_MaintenanceAppearanceLayoutLogic.Category==16 and _MaintenanceAppearanceLayoutLogic.Page==2)
            assert(_CharacterAppearanceSelectionSupportLogic.PresetSourceSlot==2 and _CharacterAppearanceSelectionSupportLogic.PresetSourceRevision==7)
            assert(calls==1)
        ''')

    def test_color_changes_keep_style_and_existing_indices(self):
        self.run_lua('''
            for _,category in ipairs({"hair","face"}) do
                local found=false
                for _,entry in ipairs(catalog.PartEntries[category]) do
                    local colors=catalog:GetColorOptions(category,entry.poolIndex)
                    if #colors>1 then
                        found=true
                        for _,variant in ipairs(colors) do
                            assert(variant.variantGroupId==entry.variantGroupId)
                            assert(catalog:PickRuid(category,1,variant.poolIndex)==variant.ruid)
                        end
                    end
                    if entry.colorVariantOnly then
                        assert(entry.poolIndex>(category=="hair" and 7232 or 3436))
                    end
                end
                assert(found,category)
            end
        ''')

    def test_appended_colors_leave_deterministic_generation_unchanged(self):
        self.run_lua('''
            local previous={}
            for category,entries in pairs(catalog.PartEntries) do
                previous[category]={}
                for _,entry in ipairs(entries) do
                    if not entry.colorVariantOnly then table.insert(previous[category],entry) end
                end
            end
            for _,seed in ipairs({1,2,123,555,866509935,1112147550}) do
                local a=_CharacterAppearanceGenerationSupportLogic:Build(catalog.PartEntries,catalog.OutfitSets,rules,seed,nil,nil,nil,"","")
                local old=_CharacterAppearanceGenerationSupportLogic:Build(previous,catalog.OutfitSets,rules,seed,nil,nil,nil,"","")
                for key,value in pairs(a) do assert(old[key]==value,key) end
            end
        ''')

    def test_old_ruid_saves_and_presets_retain_skin_and_accessories(self):
        self.run_lua('''
            local a=catalog:BuildAppearanceFromSelection(123,selected(),"")
            local old=_MasterDataValueLogic:CopyValue(a)
            for _,field in ipairs({"bodyIndex","eyeAccessoryIndex","faceAccessoryIndex","earAccessoryIndex","earIndex"}) do old[field]=nil end
            local projected=catalog:GetEditableAppearance(old)
            assert(old.bodyIndex==nil and projected.bodyRuid==old.bodyRuid)
            assert(projected.bodyIndex==2 and projected.earIndex==4 and projected.earAccessoryIndex==5)
            local compact=_AppearanceCodeLogic:Encode(old)
            local restored=_AppearanceCodeLogic:Decode(compact)
            assert(restored.bodyRuid==old.bodyRuid and restored.earRuid==old.earRuid)
            local legacy={revision=1,seed=old.seed,appearanceStyle=old.appearanceStyle,wingCosmeticId="",
                selectionCode=_AppearancePresetDomainLogic:SelectionCode(old),bodyRuid=old.bodyRuid,
                eyeAccessoryRuid=old.eyeAccessoryRuid,faceAccessoryRuid=old.faceAccessoryRuid}
            local p=_AppearancePresetDomainLogic:Project({appearancePresets={schemaVersion=1,["1"]=legacy}})["1"]
            assert(p.available and p.appearance.bodyIndex==2 and p.appearance.eyeAccessoryIndex==3)
        ''')

    def test_expanded_presets_allow_changing_original_fixed_parts(self):
        self.run_lua('''
            local a=catalog:BuildAppearanceFromSelection(789,selected(),"MASCULINE")
            local data={wallet={appearance_token=3},dataVersion=1}
            assert(_AppearancePresetDomainLogic:Store(data,1,0,a).mutated)
            assert(_AppearancePresetDomainLogic:Validate(data.appearancePresets))
            local choice=_AppearanceCodeLogic:DecodeSelection(data.appearancePresets["1"].selectionCode.."|1|1")
            choice.bodyIndex=3;choice.earIndex=1;choice.eyeAccessoryIndex=0
            local resolved=_AppearancePresetDomainLogic:Resolve(data,choice,"account","different-character","")
            assert(resolved.ok and resolved.appearance.bodyRuid==catalog.Pools.body[3])
            assert(resolved.appearance.earRuid==catalog.Pools.ear[1] and resolved.appearance.eyeAccessoryRuid=="")
            assert(data.wallet.appearance_token==3)
        ''')

    def test_page_projection_supports_accessories_and_style_recolors_without_writes(self):
        self.run_lua('''
            local app=_CharacterMetaApplicationLogic
            app.ValidateRequest=function()return "OK"end
            local before="UNCHANGED"
            app.FindOwner=function()return {GetComponent=function()return {CreateWorkingCopy=function()return {marker=before}end}end}end
            _CharacterMetaDomainLogic={FindCharacter=function(_,data,id)return id=="owned" and {characterId=id} or nil end}
            for _,category in ipairs({"BODY","EAR","EAR_ACCESSORY","FACE_ACCESSORY","EYE_ACCESSORY","HAIR_COLOR:1","FACE_COLOR:1"}) do
                local r=app:HandleAppearancePage("owner","owned",category,1,"request")
                assert(r.ok,category)
                local p=_HttpService:JSONDecode(r.payloadJson)
                assert(#p.options>0 and #p.options<=12 and p.category==category)
                if category:find("_COLOR:",1,true) then
                    local base=category:sub(1,4)=="HAIR" and "hair" or "face"
                    for _,o in ipairs(p.options) do
                        assert(catalog:GetPartEntry(base,o.index).variantGroupId==catalog:GetPartEntry(base,1).variantGroupId)
                    end
                end
            end
            assert(not app:HandleAppearancePage("owner","foreign","BODY",1,"request").ok)
            assert(not app:HandleAppearancePage("owner","owned","HAIR_COLOR:9999999",1,"request").ok)
            assert(not app:HandleAppearancePage("owner","owned","HEAD",1,"request").ok)
            assert(before=="UNCHANGED")
        ''')


if __name__ == "__main__":
    unittest.main(verbosity=2)
