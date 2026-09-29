"""Real application/UoW/wallet rollback; native storage is a failing test port."""
import unittest
from pathlib import Path
from unittest.mock import patch
import inventory_dismantle_regression as shared


class EngravingInheritanceRegression(unittest.TestCase):
    def setUp(self):
        shared.InventoryDismantleRegression.setUp(self)
        self.h.load_class("EngravingInheritanceLogic")
        # The shared fixture already loaded support; add this actual method separately.
        support = self.h.classes.pop("PlayerInventorySupportLogic")
        loaded = self.h.load_class("PlayerInventorySupportLogic", {"EnsureItemEngravingSockets"})
        support.EnsureItemEngravingSockets = loaded.EnsureItemEngravingSockets
        self.lua.globals()._PlayerInventorySupportLogic = support
        value = next(r["numberValue"] for r in shared.catalog_rows("SkillSystemRuleData.csv")
                     if r["ruleId"] == "ENGRAVING_INHERIT_GOLD_COST")
        self.lua.globals()._SkillGrowthRuleCatalogLogic = self.lua.table_from({
            "GetSystemNumber": lambda _, key: int(value)})
        self.lua.execute('''
            function inheritFixture()
                fixture()
                local d=inventory:CreateWorkingCopy()
                d.items.blade.itemInstanceId="blade"
                d.items.blade.engravingSockets={{occupied=true,optionType="STAT_STR",tier="T7",value=17}}
                d.items.target=copy(d.items.blade)
                d.items.target.itemInstanceId="target"
                d.items.target.equipmentLevel=7
                inventory:ReplaceData(d)
                local r=resources:CreateWorkingCopy() r.gold=20000 resources:ReplaceData(r)
                saved.Inventory,saved.Resources=inventory.PayloadJson,resources.PayloadJson
            end
            function inherit()
                return _EngravingInheritanceLogic:Transfer(owner,"blade","target",7,"inherit-test")
            end
        ''')

    def test_save_failure_then_retry_and_reload(self):
        self.lua.execute('''
            inheritFixture()
            local i,r=inventory.PayloadJson,resources.PayloadJson
            saveFails=true
            assert(inherit().code=="SAVE_FAILED")
            assert(inventory.PayloadJson==i and resources.PayloadJson==r)
            assert(saved.Inventory==i and saved.Resources==r)
            saveFails=false
            assert(inherit().ok)
            assert(resources:GetData().gold==10000 and inventory:GetData().items.blade==nil)
            reloadSaved()
            assert(inherit().ok and resources:GetData().gold==10000 and saveAttempts==2)
            local d=inventory:CreateWorkingCopy()
            d.equippedByCharacter.hero={weapon="target"}
            inventory:ReplaceData(d)
            assert(inherit().ok and saveAttempts==2)
        ''')

    def test_insufficient_gold_and_equipped_index_preserve_both(self):
        self.lua.execute('''
            inheritFixture()
            local d=resources:CreateWorkingCopy() d.gold=9999 resources:ReplaceData(d)
            local i,r=inventory.PayloadJson,resources.PayloadJson
            assert(inherit().code=="GOLD_LOW")
            assert(inventory.PayloadJson==i and resources.PayloadJson==r and saveAttempts==0)
            inheritFixture()
            d=inventory:CreateWorkingCopy() d.equippedByCharacter.hero={weapon="blade"} inventory:ReplaceData(d)
            i,r=inventory.PayloadJson,resources.PayloadJson
            assert(inherit().code=="INHERIT_ITEM_BUSY")
            assert(inventory.PayloadJson==i and resources.PayloadJson==r and saveAttempts==0)
        ''')

    def test_weapon_claim_save_failure_preserves_entitlement_then_claims_once(self):
        self.h.load_class("StarterPackageLogic")
        original_read = Path.read_text
        def read_for_lua(path, *args, **kwargs):
            text = original_read(path, *args, **kwargs)
            if path.name == "StarterPackageDomainLogic.mlua":
                text = text.replace("count += 1 end end", "count = count + 1 end end")
            return text
        with patch.object(Path, "read_text", read_for_lua):
            self.h.load_class("StarterPackageDomainLogic", {"WeaponChoices", "ClaimState"})
        self.h.load_class("PlayerCoreDataComponent", {"RestorePayload", "ReplaceData", "CreateWorkingCopy"})
        self.lua.execute('''
            inheritFixture()
            local core=_PlayerCoreDataComponent
            _PersistenceDomainRegistryLogic.PlayerCoreKey="PlayerCore"
            local oldGet=owner.GetComponent
            owner.GetComponent=function(self,name)
                if name=="script.PlayerCoreDataComponent" then return core end
                return oldGet(self,name)
            end
            core:ReplaceData({dataVersion=1,starterPackage={schemaVersion=1,purchaseId="paid-test",weaponClaimed=false}})
            _EquipmentCatalogLogic={TemplateOrder={"test-lv7"},EnsureLoaded=function() return true end,
                Get=function() return {id="test-lv7",name="test",slot="WEAPON",level=7} end,
                BuildInventoryItem=function(self,id) return {itemInstanceId=id,kind="EQUIPMENT",slot="WEAPON",equipmentLevel=7} end}
            owner:GetComponent("script.CharacterDataComponent").GetData=function() return {} end
            _CommerceEntitlementDomainLogic={BuildShopSnapshot=function() return {ok=true,code="OK"} end}
            _CommerceShopPresentationLogic={BuildClientShopSnapshot=function(self,snapshot)return snapshot end}
            local i,c=inventory.PayloadJson,core.PayloadJson
            saveFails=true
            assert(_StarterPackageLogic:Claim(owner,"test-lv7").code=="SAVE_FAILED")
            assert(inventory.PayloadJson==i and core.PayloadJson==c)
            saveFails=false
            assert(_StarterPackageLogic:Claim(owner,"test-lv7").ok)
            assert(inventory:GetData().items["starter-package-weapon"]~=nil)
            assert(core:CreateWorkingCopy().starterPackage.weaponClaimed)
            assert(_StarterPackageLogic:Claim(owner,"test-lv7").ok and saveAttempts==2)
        ''')


if __name__ == "__main__":
    unittest.main(verbosity=2)
