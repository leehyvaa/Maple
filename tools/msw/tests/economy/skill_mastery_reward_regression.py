"""Retired skill fragments: authored rejection rewards and repeat-safe conversion."""
import csv
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness

class MasteryRewardRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('GrowthChoiceLogic', {'RejectSkillChoice', 'IsOfferedCandidate', 'FragmentBucketForSkill'})
        self.h.load_class('SkillProjectionDomainLogic', {'GetFragmentYield', 'ConvertLegacyFragments', 'LegacyFragmentStoneRate'})
        self.h.load_class('PlayerInventoryComponent', {'ExchangeSkillFragments', 'AddStackableOnce'})
        self.h.load_class('InventoryOperationCatalogLogic', {'CanonicalEngravingScrollId', 'IsRetiredUnusedMaterial',
                                                         'IsDungeonOnlyItem', 'IsDungeonOnlyFlower'})
        with (ROOT/'RootDesk/MyDesk/Data/Catalogs/SkillGradeEconomyData.csv').open(encoding='utf-8-sig',newline='') as f:
            rules={r['grade']:{'fragmentId':r['fragmentId'],'dismantleYield':int(r['dismantleYield']),
                               'exchangeCost':int(r['exchangeCost'])} for r in csv.DictReader(f)}
        self.h.lua.globals().rules=self.h.lua.table_from(rules,recursive=True)
        self.h.lua.execute('''
            _FacilityTrainingDomainLogic={NormalizeCharacter=function(_,c) return c end}
            _SkillDefinitionCatalogLogic={GetSkill=function(_,id) if rules[id] then return {grade=id} end end}
            _SkillDefinitionCatalogLogic.GetOwnedSkill=_SkillDefinitionCatalogLogic.GetSkill
            _SkillEconomyCatalogLogic={GetGradeEconomyRule=function(_,g) return rules[g] end}
            _SkillGrowthRuleCatalogLogic={GetUnlockedSlotCount=function() return 2 end}
            function fixture(g)
                return {skillSlots={slot1="owned1",slot2="owned2"},pendingLevelUps={count=1,
                    offersById={offer={state="SKILL_CHOICE",result={generalSkillId=g}}}}}
            end
        ''')

    def test_all_five_grades_and_duplicate_rejection(self):
        self.h.lua.execute('''
            for g,n in pairs({COMMON=1,RARE=2,EPIC=4,LEGENDARY=8,ULTIMATE=16}) do
                local c=fixture(g)
                local r=_GrowthChoiceLogic:RejectSkillChoice(c,"offer",g)
                assert(r.ok and r.fragmentId=="mastery_stone" and r.fragmentAmount==n)
                assert(c.pendingLevelUps.count==0 and r.offer.result.masteryStoneAmount==n)
                local again=_GrowthChoiceLogic:RejectSkillChoice(c,"offer",g)
                assert(again.ok and again.duplicate and again.fragmentAmount==nil)
                local duplicateBook=_SkillProjectionDomainLogic:GetFragmentYield(g)
                assert(duplicateBook.id=="mastery_stone" and duplicateBook.amount==n)
                assert(rules[g].exchangeCost==0)
            end
        ''')

    def test_invalid_choice_or_empty_slot_has_no_reward(self):
        self.h.lua.execute('''
            local c=fixture("EPIC")
            assert(not _GrowthChoiceLogic:RejectSkillChoice(c,"offer","LEGENDARY").ok)
            assert(c.pendingLevelUps.count==1 and c.pendingLevelUps.offersById.offer.state=="SKILL_CHOICE")
            -- 1a187fe5 (Docs/GDD_Appendices/12 #7, 02_DB_Table_Spec): declining while a slot is empty
            -- completes only this offer and grants no mastery stones (it was refused before).
            c.skillSlots.slot2=""
            local r=_GrowthChoiceLogic:RejectSkillChoice(c,"offer","EPIC")
            assert(r.ok and not r.duplicate and r.code=="OK")
            assert(r.fragmentId=="" and r.fragmentAmount==0 and r.masteryStoneAmount==0)
            local offer=c.pendingLevelUps.offersById.offer
            assert(offer.state=="RESOLVED" and c.pendingLevelUps.count==0)
            assert(offer.result.declinedSkillId=="EPIC" and offer.result.masteryStoneAmount==0)
            assert(offer.result.fragmentedSkillId=="" and offer.result.selectedSkillId=="")
            assert(c.skillSlots.slot1=="owned1" and c.skillSlots.slot2=="")
            local again=_GrowthChoiceLogic:RejectSkillChoice(c,"offer","EPIC")
            assert(again.ok and again.duplicate and again.fragmentAmount==nil and c.pendingLevelUps.count==0)
        ''')

    def test_existing_balances_archive_and_convert_once(self):
        self.h.lua.execute('''
            local d={stackables={skill_fragment_low=3,skill_fragment_mid=2,skill_fragment_high=1,mastery_stone=5}}
            assert(_SkillProjectionDomainLogic:ConvertLegacyFragments(d))
            assert(d.stackables.mastery_stone==27 and d.stackables.skill_fragment_low==0)
            assert(d.legacySkillFragments.skill_fragment_low==3 and d.legacySkillFragments.skill_fragment_high==1)
            assert(not _SkillProjectionDomainLogic:ConvertLegacyFragments(d))
            assert(d.stackables.mastery_stone==27)
        ''')

    def test_retired_exchange_cannot_spend_mastery_stones(self):
        self.h.lua.execute('''
            local r=_PlayerInventoryComponent:ExchangeSkillFragments({},"RARE","skill_minor_heal",0,"old-client")
            assert(not r.ok and not r.mutated and r.code=="SKILL_FRAGMENT_RETIRED")
        ''')

    def test_outstanding_fragment_grants_preserve_receipts(self):
        self.h.load_class('PlayerInventorySupportLogic', {'CanonicalEngravingScrollId', 'SupportAddStackablesOnce', 'IsRetiredUnusedMaterial'})
        self.h.lua.execute('''
            _ResourceLedgerCatalogLogic={AcceptsIntoStore=function() return true end,IsDynamicStackable=function() return false end}
            _EquipmentCatalogLogic={EnsureLoaded=function()return true end,
                GetOwned=function()error('fragment-only fixture queried equipment')end}
            _InventoryOperationCatalogLogic.ContainsStackable=function() return true end
            local d={schemaVersion=1,stackables={},appliedOps={},dataVersion=1}
            local inv=_PlayerInventoryComponent
            inv.CreateWorkingCopy=function() return d end
            inv.RestorePayload=function() end
            local first=inv:AddStackableOnce("old-mail","skill_fragment_mid",3,1)
            assert(first.ok and d.stackables.mastery_stone==12 and d.stackables.skill_fragment_mid==nil)
            assert(inv:AddStackableOnce("old-mail","skill_fragment_mid",3,1).ok)
            assert(d.stackables.mastery_stone==12 and d.dataVersion==2)
            local grant=_PlayerInventorySupportLogic:SupportAddStackablesOnce(d,"old-settlement",
                {skill_fragment_low=2,skill_fragment_high=1})
            assert(grant.ok and d.stackables.mastery_stone==24)
            local again=_PlayerInventorySupportLogic:SupportAddStackablesOnce(d,"old-settlement",
                {skill_fragment_low=2,skill_fragment_high=1})
            assert(again.ok and d.stackables.mastery_stone==24)
        ''')

if __name__=='__main__': unittest.main(verbosity=2)
