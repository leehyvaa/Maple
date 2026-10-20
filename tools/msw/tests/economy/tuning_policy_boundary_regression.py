"""Authored-policy failures must not guess prices or relax inheritance/clinic rules."""
import csv
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness

class TuningPolicyBoundaryRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua

    def dataset(self, name, override=None):
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs" / (name + ".csv")).open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        if override:
            rows = override(rows)
        return self.lua.table_from({
            "GetRowCount": lambda _: len(rows),
            "GetCell": lambda _, index, key: rows[int(index)-1].get(key, "")})

    def load_refine_controller(self):
        self.h.load_class("UIScreenRequestSessionLogic")
        self.h.load_class("UIRequestWaitLogic")
        self.h.load_class("EngravingRequestRecoveryLogic")
        self.h.load_class("MagicEngravingActionControllerLogic", {"ExecuteRefine"})
        self.lua.execute('''
            function refineSession()
                _EngravingRequestRecoveryLogic:OnEndPlay()
                local session=_UIScreenRequestSessionLogic:Begin()
                _EngravingRequestRecoveryLogic:Install(session,{current=function()return true end,item=function()return 'item' end,
                    bridge=function()return {}end,release=function()end,apply=function()end,unavailable=function()end,failed=function()end})
                return session
            end
        ''')

    def test_boss_extra_grade_mapping_is_authored_and_atomic(self):
        self.h.load_class("BossSkillLoadoutPolicyLogic", {"ExtraSkillGrade"})
        self.lua.execute('''
            local c = _BossSkillLoadoutPolicyLogic
            local mapping = { ["1"]="RARE", ["2"]="EPIC", ["3"]="LEGENDARY", ["4"]="ULTIMATE" }
            _CombatRuntimeCatalogLogic = {GetString=function() return _HttpService:JSONEncode(mapping) end}
            assert(c:ExtraSkillGrade(1)=="RARE" and c:ExtraSkillGrade(4)=="ULTIMATE")
            assert(c:ExtraSkillGrade(0)=="" and c:ExtraSkillGrade(5)=="ULTIMATE")
            c.ExtraGrades=nil
            mapping["2"]="COMMON"
            assert(c:ExtraSkillGrade(2)=="COMMON")
            for _, value in ipairs({"", "UNKNOWN"}) do
                c.ExtraGrades=nil
                mapping["3"]=value
                assert(not pcall(function() c:ExtraSkillGrade(1) end))
                assert(c.ExtraGrades==nil)
            end
            mapping["3"]=nil
            assert(not pcall(function() c:ExtraSkillGrade(1) end))
        ''')

    def test_inheritance_public_projection_preserves_all_grades_and_slots(self):
        self.lua.execute("""
            local c = _SkillInheritanceCatalogLogic
            for level=1,4 do assert(c:IsAllowedLevel(level)) end
            assert(not c:IsAllowedLevel(0) and not c:IsAllowedLevel(5))
            for promotion=0,6 do assert(c:GetUnlockedSlots(promotion)==math.min(5,promotion+1)) end
            assert(c:GetGradeLevel("ULTIMATE")==5)
        """)
        c = self.lua.globals()._SkillInheritanceCatalogLogic
        slots = self.dataset("SkillSlotUnlockData")
        bad = self.dataset("SkillGradeEconomyData", lambda rows: rows[:-1])
        c.AllowedLevels = None
        c.SlotRules = None
        self.lua.globals()._DataService = self.lua.table_from({
            "GetTable": lambda _, name: slots if name=="SkillSlotUnlockData" else bad})
        self.assertFalse(c.EnsureLoaded(c))
        self.assertIsNone(c.AllowedLevels)
        self.assertIsNone(c.SlotRules)

    def test_clinic_rounding_values_are_required_and_bounded(self):
        self.h.load_class("CharacterLifecycleCatalogLogic", {"LoadLifecycleRuleCatalog", "ParseInteger"})
        c = self.lua.globals()._CharacterLifecycleCatalogLogic
        parsed = c.LoadLifecycleRuleCatalog(c, self.dataset("CharacterLifecycleRuleData"))
        self.assertTrue(parsed.ok)
        self.assertEqual(parsed.lifecycleRule.clinicInstantStepGold, 100)
        self.assertEqual(parsed.lifecycleRule.clinicInstantMinGold, 100)
        self.assertEqual(parsed.lifecycleRule.clinicOpenSlots, 5)
        for key in ("clinicInstantStepGold", "clinicInstantMinGold", "clinicOpenSlots"):
            for value in ("", "0", "-1", "0.5", "1000000"):
                bad = self.dataset("CharacterLifecycleRuleData",
                    lambda rows: [dict(row, **{key:value}) for row in rows])
                self.assertFalse(c.LoadLifecycleRuleCatalog(c,bad).ok)

    def test_missing_client_refine_price_never_dispatches(self):
        self.load_refine_controller()
        self.lua.execute("""
            local snapshot = {gold=999999,inventory={stackables={engraving_refine_stone=1}}}
            for _, protected in ipairs({false,true}) do
                local session = refineSession()
                local result = _MagicEngravingActionControllerLogic:ExecuteRefine({},snapshot,"item",1,protected,nil,session)
                assert(not result.handled and session.actionId=="")
            end
        """)

    def test_client_refine_checks_basic_and_protected_total_prices(self):
        self.load_refine_controller()
        self.lua.execute("""
            local snapshot = {gold=0, inventory={dataVersion=7,stackables={engraving_refine_stone=1}},
                skillRules={refineGoldCost=10000,protectedRefineGoldCost=50000}}
            _PowerChangeFeedbackLogic = {CaptureMutation=function() return "price-check" end}
            local requests = 0
            _GameRequestBridgeCharacterLogic = {RequestApplyEngravingRefine=function(self,bridge,item,socket,protect)
                requests = requests + 1
            end}
            for _, protected in ipairs({false,true}) do
                local price = protected and 50000 or 10000
                snapshot.gold = price - 1
                local session = refineSession()
                local result = _MagicEngravingActionControllerLogic:ExecuteRefine({},snapshot,"item",1,protected,nil,session)
                assert(not result.handled and session.actionId=="")
                snapshot.gold = price
                session = refineSession()
                assert(_MagicEngravingActionControllerLogic:ExecuteRefine({},snapshot,"item",1,protected,nil,session).handled)
            end
            assert(requests == 2)
        """)

    def test_mana_exchange_uses_catalog_and_rejects_partial_rates(self):
        self.h.load_class("ManaStoneSettlementPolicyLogic")
        self.lua.execute("""
            local rates={low_mana_stone=100,mid_mana_stone=1000,high_mana_stone=10000}
            _ResourceEconomyCatalogLogic={GetSettlementJson=function()return rates end}
            local c=_ManaStoneSettlementPolicyLogic
            local receipt=c:BuildConversionReceipt({low_mana_stone=2,mid_mana_stone=3,high_mana_stone=4})
            assert(receipt.totalMeso==43200 and #receipt.rows==3)
            rates.mid_mana_stone=nil
            assert(not pcall(function()c:BuildConversionReceipt({low_mana_stone=2})end))
            rates.mid_mana_stone=-1
            assert(not pcall(function()c:GetExchangeRates()end))
        """)

    def test_equipment_score_follows_authored_rows_not_a_literal_level_ceiling(self):
        self.h.load_class("SkillGrowthRuleCatalogLogic", {"GetEquipmentSlotLevelScore"})
        self.lua.execute("""
            local c=_SkillGrowthRuleCatalogLogic
            c.GetPowerScore=function(self,kind,key) return key=="11" and 123 or 0 end
            assert(c:GetEquipmentSlotLevelScore("WEAPON",11)==123)
            assert(c:GetEquipmentSlotLevelScore("WEAPON",12)==0)
            assert(c:GetEquipmentSlotLevelScore("WEAPON",1.5)==0)
            assert(c:GetEquipmentSlotLevelScore("BAD",11)==0)
        """)

    def test_closed_empty_clinic_slots_preserve_occupied_legacy_slots(self):
        self.h.load_class("ClinicSlotPolicyLogic")
        self.lua.execute("""
            _CharacterLifecycleCatalogLogic={GetLifecycleRule=function()return {clinicOpenSlots=2}end}
            local p=_ClinicSlotPolicyLogic
            local lifecycle={jobs={a={jobId='a',kind='HEAL_HEAVY',state='RUNNING',clinicSlotIndex=5}}}
            assert(p:BuildSlots(lifecycle)[5].jobId=='a')
            assert(p:FirstFree(lifecycle)==1)
            lifecycle.jobs.b={jobId='b',kind='HEAL_HEAVY',state='RUNNING',clinicSlotIndex=1}
            lifecycle.jobs.c={jobId='c',kind='HEAL_HEAVY',state='RUNNING',clinicSlotIndex=2}
            assert(p:FirstFree(lifecycle)==0)
        """)

    def test_energy_rules_are_required_and_shared_with_ui_projection(self):
        self.h.load_class("ResourceEconomyCatalogSupportLogic", {"SupportLoadPlayerResourceRules", "IsNonNegativeInteger"})
        c=self.lua.globals()._ResourceEconomyCatalogSupportLogic
        result=c.SupportLoadPlayerResourceRules(c,self.dataset("PlayerResourceRuleData"))
        self.assertTrue(result.ok)
        self.assertEqual(result.numberRules.ENERGY_PER_LEVEL,100)
        self.assertEqual(result.numberRules.ENERGY_PURCHASE_MAX_BUNDLES,1000)
        self.lua.globals()._ResourceEconomyCatalogLogic=self.lua.table_from({
            "GetNumber":lambda _,key:result.numberRules[key]})
        self.h.classes.pop("PlayerClientSnapshotProjectorLogic", None)
        self.h.load_class("PlayerClientSnapshotProjectorLogic", {"BuildEnergyPurchaseRule"})
        self.h.load_class("ExpeditionProgressionDomainLogic", {"ApplyLevelEnergy"})
        self.lua.execute("""
            local rule=_PlayerClientSnapshotProjectorLogic:BuildEnergyPurchaseRule()
            assert(rule.maxBundles==1000 and rule.amount==100)
            _PlayerResourceSupportLogic.SupportRefreshEnergy=function()return {ok=true}end
            local resources={dataVersion=1,energy={current=950,max=100}}
            local added=_ExpeditionProgressionDomainLogic:ApplyLevelEnergy(resources,{changed=true,level=3,fromLevel=1},0)
            assert(added==50 and resources.energy.current==1000)
        """)
        for key in ("ENERGY_PER_LEVEL","ENERGY_PURCHASE_MAX_BUNDLES","SCOUT_TICKET_FREE_PER_LEVEL","DIMENSION_CRYSTAL_FREE_PER_LEVEL"):
            bad=self.dataset("PlayerResourceRuleData",lambda rows:[r for r in rows if r["ruleId"]!=key])
            self.assertFalse(c.SupportLoadPlayerResourceRules(c,bad).ok)

    def test_level_up_grants_free_scout_ticket_and_free_crystal_per_level(self):
        self.h.load_class("ResourceEconomyCatalogSupportLogic", {"SupportLoadPlayerResourceRules", "IsNonNegativeInteger"})
        c=self.lua.globals()._ResourceEconomyCatalogSupportLogic
        result=c.SupportLoadPlayerResourceRules(c,self.dataset("PlayerResourceRuleData"))
        self.assertTrue(result.ok)
        self.assertEqual(result.numberRules.SCOUT_TICKET_FREE_PER_LEVEL,1)
        self.assertEqual(result.numberRules.DIMENSION_CRYSTAL_FREE_PER_LEVEL,1)
        self.lua.globals()._ResourceEconomyCatalogLogic=self.lua.table_from({
            "GetNumber":lambda _,key:result.numberRules[key]})
        self.h.classes.pop("ExpeditionProgressionDomainLogic", None)
        self.h.load_class("ExpeditionProgressionDomainLogic", {"LevelRewardPerLevel","ApplyLevelItems"})
        self.lua.execute("""
            local p=_ExpeditionProgressionDomainLogic
            local reward=p:LevelRewardPerLevel()
            assert(reward.energy==100 and reward.scout_ticket_free==1 and reward.dimension_crystal==1)
            local resources={dataVersion=1,wallet={scout_ticket=4,scout_ticket_free=2,dimension_crystal=10},paidDimensionCrystal=6}
            local granted=p:ApplyLevelItems(resources,{changed=true,level=4,fromLevel=2})
            assert(granted.scout_ticket_free==2 and granted.dimension_crystal==2)
            -- Free identities only: paid scout tickets and the paid crystal share stay untouched.
            assert(resources.wallet.scout_ticket_free==4 and resources.wallet.scout_ticket==4)
            assert(resources.wallet.dimension_crystal==12 and resources.paidDimensionCrystal==6)
            assert(resources.dataVersion==2)
            assert(next(p:ApplyLevelItems(resources,{changed=false,level=4,fromLevel=4}))==nil)
            assert(next(p:ApplyLevelItems(resources,{changed=true,level=4,fromLevel=4}))==nil)
            assert(resources.wallet.scout_ticket_free==4 and resources.dataVersion==2)
        """)

    def test_early_expedition_levels_follow_the_authored_table(self):
        # Playtest 2026-10-11: Lv1 -> 2 after about two runs and a faster 1..10 band; Lv10+ keeps BASE + STEP x L.
        self.h.load_class("ResourceEconomyCatalogSupportLogic",
                          {"SupportLoadSettlementRules", "ValidateSettlementJsonShapes", "IsNonNegativeInteger"})
        c=self.lua.globals()._ResourceEconomyCatalogSupportLogic
        result=c.SupportLoadSettlementRules(c,self.dataset("SettlementRuleData"))
        self.assertTrue(result.ok, (result.code, result.column))
        early=list(result.jsonRules.EXPEDITION_LEVEL_EARLY_XP.values())
        self.assertEqual(early, [20,40,60,80,100,120,145,170,200])
        def broken(value):
            def edit(rows):
                for row in rows:
                    if row["ruleId"]=="EXPEDITION_LEVEL_EARLY_XP":
                        row["jsonValue"]=value
                return rows
            return edit
        for value in ("[20,0,60]", "[20,1.5]", '{"1":20}'):
            bad=c.SupportLoadSettlementRules(c,self.dataset("SettlementRuleData",broken(value)))
            self.assertFalse(bad.ok, value)
            self.assertEqual(bad.column, "EXPEDITION_LEVEL_EARLY_XP")
        self.lua.globals()._ResourceEconomyCatalogLogic=self.lua.table_from({
            "GetSettlementNumber":lambda _,key:result.numberRules[key],
            "GetSettlementJson":lambda _,key:result.jsonRules[key]})
        self.h.load_class("ExpeditionProgressionDomainLogic", {"RequiredXp","Project","ApplySettlement"})
        self.lua.execute("""
            local p=_ExpeditionProgressionDomainLogic
            local function run(core) return p:ApplySettlement(core,{state="COMPLETE"},"STANDARD") end
            local core={dataVersion=1}
            assert(run(core).level==1 and run(core).level==2, "two standard runs reach Lv2")
            local runs=2
            while core.expeditionProgression.level<10 do run(core); runs=runs+1 end
            assert(runs==94, "runs to Lv10: " .. runs)
            -- Lv10 onward still follows BASE + STEP x L, continuous with the table end.
            assert(p:RequiredXp(9)==200 and p:RequiredXp(10)==230 and p:RequiredXp(11)==245)
            -- A live account saved under the old curve keeps its XP and catches up on its next run,
            -- crossing several levels at once with the remainder carried (never on load).
            local legacy={dataVersion=1,expeditionProgression={level=1,xp=90,acknowledgedLevel=1}}
            assert(p:Project(legacy).level==1)
            local result=run(legacy)
            assert(result.fromLevel==1 and result.level==3 and legacy.expeditionProgression.xp==40)
        """)

    def test_unique_stage_feature_flags_preserve_previous_activation_stages(self):
        import json
        with (ROOT/"RootDesk/MyDesk/Data/Catalogs/UniqueSkillEvolutionData.csv").open(encoding="utf-8-sig",newline="") as stream:
            rows=list(csv.DictReader(stream))
        flags={"vitality":("allowFullHpRefresh",3),"frost":("secondaryColdEnabled",4),
               "shadow":("markCapEnabled",4),"gravity":("pullEnabled",4)}
        checked=0
        for row in rows:
            behavior=row.get("behaviorKey") or row["familyId"]
            if behavior in flags:
                key,minimum=flags[behavior]
                self.assertEqual(json.loads(row["parametersJson"])[key],int(int(row["stage"])>=minimum))
                checked+=1
        self.assertGreaterEqual(checked,20)

if __name__ == "__main__":
    unittest.main(verbosity=2)
