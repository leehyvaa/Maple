"""Host acceptance for the live-content extensibility contract. Native ports are mocks."""
import csv
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness, ROOT

DATA = ROOT / "RootDesk/MyDesk/Data/Catalogs"
BEHAVIORS = ["vitality", "bulwark", "flurry", "ignition", "frost", "lightning", "venom", "shadow", "gravity", "resonance"]


def read_rows(name):
    with (DATA / (name + ".csv")).open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def bind_tables(harness, tables):
    tables.setdefault("PromotionProgressionData", read_rows("PromotionProgressionData"))
    tables.setdefault("DataSetManifestData", read_rows("DataSetManifestData"))
    def get_table(_, name):
        source = tables.get(name)
        if source is None:
            return None
        return harness.lua.table_from({
            "GetRowCount": lambda _, source=source: len(source),
            "GetCell": lambda _, index, key, source=source: source[index - 1].get(key, ""),
        })
    harness.lua.globals()._DataService = harness.lua.table_from({"GetTable": get_table})
    harness.load_class("MasterDataValueLogic")


class Acceptance(unittest.TestCase):
    def test_double_unique_family_catalog_keeps_dense_generation_order_with_gaps(self):
        h = create_harness()
        unique = read_rows("UniqueSkillEvolutionData")
        originals = list(unique)
        families = list(dict.fromkeys(row["familyId"] for row in originals))
        for row in originals:
            clone = dict(row)
            clone["familyId"] = "fixture_" + row["familyId"]
            clone["stageSkillId"] = "unique_v2_" + clone["familyId"] + "_s" + row["stage"]
            clone["sortOrder"] = str(101 + families.index(row["familyId"]))
            clone["behaviorKey"] = row["familyId"]
            unique.append(clone)
        bind_tables(h, {"UniqueSkillEvolutionData": unique})
        h.load_class("UniqueSkillEvolutionCatalogLogic", only={
            "EnsureLoaded", "Get", "GetIds", "GetGenerationIds"})
        result = h.lua.eval("""function()
            assert(_UniqueSkillEvolutionCatalogLogic:EnsureLoaded())
            local all=_UniqueSkillEvolutionCatalogLogic:GetIds()
            local offered=_UniqueSkillEvolutionCatalogLogic:GetGenerationIds()
            return {#all,#offered,all[11],all[20],
                _UniqueSkillEvolutionCatalogLogic:Get("unique_v2_fixture_vitality_s5").behaviorKey}
        end""")()
        self.assertEqual(list(result.values()), [20, 20, "unique_v2_fixture_vitality",
                                                  "unique_v2_fixture_resonance", "vitality"])

    def test_id01_legacy_unique_migrates_once_and_id03_unknown_is_rejected(self):
        h = create_harness()
        bind_tables(h, {
            "SkillCompatibilityData": read_rows("SkillCompatibilityData"),
            "SkillLegacyPoolData": read_rows("SkillLegacyPoolData"),
            "UniqueSkillEvolutionData": read_rows("UniqueSkillEvolutionData"),
        })
        h.lua.globals()._CharacterGenerationCatalogLogic = h.lua.table_from({
            "StableHash": lambda _, text: sum(text.encode("utf-8")) % 100000,
        })
        h.load_class("SkillCompatibilityCatalogLogic")
        h.load_class("UniqueSkillEvolutionCatalogLogic")
        h.load_class("CharacterDomainLogic", only={"PreflightCharacterSkills", "BackfillCharacterSkills", "ResolveDefaultUniqueSkillId"})
        h.lua.execute("""
            _MonsterSkillCatalogLogic = {EnsureLoaded=function() return true end, GetOwned=function(self,id)
                if string.sub(id or "",1,14)=="skill_monster_" then return {id=id} end
            end}
            _SkillDefinitionCatalogLogic = {EnsureLoaded=function() return true end,
                CanonicalOwnedUniqueSkillId=function() return "" end, CanonicalOwnedSkillId=function() return "" end,
                GetOwnedUniqueSkill=function() return nil end}
            _SkillGrowthRuleCatalogLogic = {GetMaximumPowerScoreLevel=function() return 5 end,
                GetMasteryMaxLevel=function() return 5 end}
            _SkillSelectionPolicyLogic = {MigratePendingLevelUpSkills=function() return false end}
            _CharacterDomainLogic.MigrateRetiredSlotSkills=function() return false end
            _CharacterDomainLogic.BackfillSlotSkillMastery=function() return false end
            _CharacterDomainLogic.ReconcileSkillSlotUnlocks=function() return false end
        """)
        result = h.lua.eval("""function()
            local slots={slot1="skill_monster_mon_slime",slot2="",slot3="",slot4="",slot5=""}
            local current={characterId="c", uniqueSkillId="unique_v2_vitality", uniqueSkillLevel=3, skillSlots=slots}
            local changed=_CharacterDomainLogic:BackfillCharacterSkills(current)
            local unknown=_CharacterDomainLogic:PreflightCharacterSkills({
                characterId="c", uniqueSkillId="unique_v2_not_real",
                skillSlots={slot1="",slot2="",slot3="",slot4="",slot5=""}})
            return {changed, current.uniqueSkillId=='unique_v2_vitality_s1', current.uniqueSkillLevel, unknown.code,
                current.uniqueSkillsByStage.stage3=='unique_v2_vitality_s3',
                not _CharacterDomainLogic:BackfillCharacterSkills(current)}
        end""")()
        values = list(result.values())
        self.assertEqual(values[0], True)
        self.assertEqual(values[1], True)
        self.assertEqual(values[2], 3)
        self.assertEqual(values[3], "CONTENT_REFERENCE_UNRESOLVED")
        self.assertEqual(values[4:], [True, True])

    def test_id05_extra_family_does_not_change_legacy_roll(self):
        h = create_harness()
        unique = read_rows("UniqueSkillEvolutionData")
        donor = next(row for row in unique if row["familyId"] == "vitality" and row["stage"] == "1")
        for stage in range(1, 6):
            row = dict(donor)
            row["familyId"] = "fixturevitality"
            row["stage"] = str(stage)
            row["stageSkillId"] = "unique_v2_fixturevitality_s" + str(stage)
            row["sortOrder"] = "11"
            row["behaviorKey"] = "vitality"
            row["generationEnabled"] = "true"
            unique.append(row)
        bind_tables(h, {
            "UniqueSkillEvolutionData": unique,
            "SkillCompatibilityData": read_rows("SkillCompatibilityData"),
            "SkillLegacyPoolData": read_rows("SkillLegacyPoolData"),
        })
        h.lua.globals()._CharacterGenerationCatalogLogic = h.lua.table_from({
            "StableHash": lambda _, text: sum(text.encode("utf-8")) % 100000,
        })
        h.load_class("UniqueSkillEvolutionCatalogLogic", only={"EnsureLoaded", "GetIds", "GetGenerationIds"})
        h.load_class("SkillCompatibilityCatalogLogic")
        h.load_class("CharacterDomainLogic", only={"ResolveDefaultUniqueSkillId"})
        counts = h.lua.eval("""function()
            assert(_UniqueSkillEvolutionCatalogLogic:EnsureLoaded())
            local character={characterId="owned-1", templateId="legacy", baseName="Ada"}
            return {#_UniqueSkillEvolutionCatalogLogic:GetIds(), #_UniqueSkillEvolutionCatalogLogic:GetGenerationIds(),
                _CharacterDomainLogic:ResolveDefaultUniqueSkillId(character),
                #_SkillCompatibilityCatalogLogic:GetLegacyUniqueCandidates()}
        end""")()
        values = list(counts.values())
        self.assertEqual(values[0], 11)
        self.assertEqual(values[1], 11)
        self.assertEqual(values[3], 10)
        self.assertNotIn("fixturevitality", values[2])

    def test_id08_unknown_tail_does_not_publish_earlier_characters(self):
        h = create_harness()
        bind_tables(h, {
            "SkillCompatibilityData": read_rows("SkillCompatibilityData"),
            "SkillLegacyPoolData": read_rows("SkillLegacyPoolData"),
            "UniqueSkillEvolutionData": read_rows("UniqueSkillEvolutionData"),
        })
        h.load_class("SkillCompatibilityCatalogLogic")
        h.load_class("UniqueSkillEvolutionCatalogLogic")
        h.load_class("CharacterDomainLogic", only={"PreflightCharacterSkills", "IsSupportedLevelVersion"})
        h.load_class("CharacterDataComponent", only={"MigrateToCurrent", "CreateWorkingCopy", "RestorePayload"})
        h.lua.execute("""
            _MonsterSkillCatalogLogic = {EnsureLoaded=function() return true end, GetOwned=function() return nil end}
            _SkillDefinitionCatalogLogic = {EnsureLoaded=function() return true end,
                CanonicalOwnedUniqueSkillId=function() return "" end, CanonicalOwnedSkillId=function() return "" end,
                GetOwnedUniqueSkill=function() return nil end}
            _SkillGrowthRuleCatalogLogic = {GetMaximumPowerScoreLevel=function() return 5 end,
                GetMasteryMaxLevel=function() return 5 end}
            _CharacterLifecycleCatalogLogic = {GetLifecycleRule=function() return {promotionPotentialCap=100} end}
            backfillCalls = 0
            _CharacterDomainLogic.BackfillCharacter=function() backfillCalls = backfillCalls + 1 return true end
        """)
        payload = json.dumps({
            "schemaVersion": 2, "dataVersion": 3,
            "characters": [
                {"characterId": "first", "uniqueSkillId": "unique_v2_vitality", "skillSlots": {"slot1": "", "slot2": "", "slot3": "", "slot4": "", "slot5": ""}},
                {"characterId": "last", "uniqueSkillId": "unique_v2_missing", "skillSlots": {"slot1": "", "slot2": "", "slot3": "", "slot4": "", "slot5": ""}},
            ],
        }, separators=(",", ":"))
        h.lua.globals().originalPayload = payload
        outcome = h.lua.eval("""function()
            local component=_CharacterDataComponent
            component.PayloadJson=originalPayload
            local result=component:MigrateToCurrent()
            return {result.ok, result.code, backfillCalls, component.PayloadJson==originalPayload}
        end""")()
        values = list(outcome.values())
        self.assertEqual(values[0], False)
        self.assertEqual(values[1], "CONTENT_REFERENCE_UNRESOLVED")
        self.assertEqual(values[2], 0)
        self.assertEqual(values[3], True)

    def test_mon05_acquisition_flag_hides_offers_not_owned_rows(self):
        h = create_harness()
        monsters = [
            {"monsterId": "mon_a", "skillId": "skill_monster_mon_a"},
            {"monsterId": "mon_b", "skillId": "skill_monster_mon_b"},
        ]
        skills = []
        for monster in monsters:
            skills.append({
                "skillId": monster["skillId"], "monsterId": monster["monsterId"], "displayName": "n", "monsterName": "n",
                "kind": "PASSIVE", "grade": "COMMON", "cooldownSec": "0", "selector": "SELF",
                "parametersJson": json.dumps({
                    "coefficientBp": 0, "hits": 1, "damageType": "PHYSICAL", "element": "", "status": "",
                    "statusBp": 0, "statusSec": 0, "targets": 1, "primaryOnly": False, "cooldownSec": 0,
                    "passive": "HEAVY_SHIELD", "durationSec": 4, "valueBp": 1, "intervalSec": 6,
                    "healBp": 1, "shieldBp": 1, "thresholdBp": 1,
                }),
                "description": "d", "synergy": "s", "casterRuid": ("a" if monster["monsterId"] == "mon_a" else "b") * 32,
                "hitRuid": "", "iconRuid": "",
                "visualName": "v", "visualStatus": "MAPLE_ANIMATION", "dropSummary": "x",
                "acquisitionEnabled": "false" if monster["monsterId"] == "mon_b" else "true",
            })
        bind_tables(h, {"MonsterSkillData": skills, "MonsterFullData": [{"monsterId": "mon_a"}, {"monsterId": "mon_b"}]})
        h.load_class("MonsterSkillCatalogLogic", only={"EnsureLoaded", "ParseSkillIdentity", "Get", "GetIds", "GetAcquisitionIds"})
        h.lua.execute("_MonsterSkillCatalogLogic.IsServer=function() return true end")
        result = h.lua.eval("""function()
            assert(_MonsterSkillCatalogLogic:EnsureLoaded())
            return {#_MonsterSkillCatalogLogic:GetIds(), #_MonsterSkillCatalogLogic:GetAcquisitionIds(),
                _MonsterSkillCatalogLogic:Get("skill_monster_mon_b") ~= nil}
        end""")()
        self.assertEqual(list(result.values()), [2, 1, True])

    def test_behavior_key_reuses_vitality_without_sharing_identity(self):
        h = create_harness()
        rows = read_rows("UniqueSkillEvolutionData")
        self.assertEqual(len(rows), 50)
        families = {}
        for row in rows:
            families.setdefault(row["familyId"], set()).add(int(row["stage"]))
            self.assertEqual(row["behaviorKey"], row["familyId"])
            self.assertEqual(row["generationEnabled"], "true")
        self.assertEqual(set(families), set(BEHAVIORS))
        self.assertTrue(all(stages == set(range(1, 6)) for stages in families.values()))
        h.load_class("UniqueSkillEffectPolicyLogic", only={"BehaviorKey"})
        h.load_class("UniqueSkillEvolutionRuntimeDomainLogic", only={"BehaviorKey"})
        identity = h.lua.eval("""function()
            local owned={family="fixturevitality", behaviorKey="vitality", stageSkillId="unique_v2_fixturevitality_s1"}
            local original={family="vitality", behaviorKey="vitality", stageSkillId="unique_v2_vitality_s1"}
            return {_UniqueSkillEvolutionRuntimeDomainLogic:BehaviorKey(owned), _UniqueSkillEvolutionRuntimeDomainLogic:BehaviorKey(original),
                owned.stageSkillId ~= original.stageSkillId, owned.family ~= original.family}
        end""")()
        self.assertEqual(list(identity.values()), ["vitality", "vitality", True, True])

    def test_item03_requested_mastery_item_is_the_only_balance_changed(self):
        h = create_harness()
        rows = read_rows("ItemUseData")
        rows.append(dict(next(row for row in rows if row["itemId"] == "mastery_stone"), itemId="mastery_stone_b"))
        bind_tables(h, {"ItemUseData": rows})
        h.load_class("ItemUseCatalogLogic")
        h.load_class("PlayerInventoryComponent", only={"UseMasteryItem", "MasterySpendFingerprint"})
        h.lua.execute("""
            _SkillMasteryProgressPolicyLogic = {
                PlanStoneSpend=function() return {ok=true, total=1, entries={}} end,
                ApplyStoneSpendPlan=function() return {ok=true, levelsGained=0, results={}} end
            }
            local component=_PlayerInventoryComponent
            component.PayloadJson=_HttpService:JSONEncode({dataVersion=4, appliedOps={schemaVersion=1},
                stackables={mastery_stone=5, mastery_stone_b=2}})
            component.CreateWorkingCopy=function(self) return _HttpService:JSONDecode(self.PayloadJson) end
            component.RestorePayload=function(self, payload) self.PayloadJson=payload end
        """)
        outcome = h.lua.eval("""function()
            local character={characterId="c1"}
            local spends={{slot="slot1", count=1}}
            local first=_PlayerInventoryComponent:UseMasteryItem(character, "mastery_stone_b", spends, 4, "req-1")
            local data=_HttpService:JSONDecode(_PlayerInventoryComponent.PayloadJson)
            local retry=_PlayerInventoryComponent:UseMasteryItem(character, "mastery_stone_b", spends, data.dataVersion, "req-1")
            local conflict=_PlayerInventoryComponent:UseMasteryItem(character, "mastery_stone", spends, data.dataVersion, "req-1")
            local after=_HttpService:JSONDecode(_PlayerInventoryComponent.PayloadJson)
            return {first.ok, first.spent, after.stackables.mastery_stone, after.stackables.mastery_stone_b,
                retry.ok, retry.mutated, conflict.code}
        end""")()
        self.assertEqual(list(outcome.values()), [True, 1, 5, 1, True, False, "REQUEST_CONFLICT"])

    def test_eq_every_shipped_option_passes_and_a_typo_fails(self):
        h = create_harness()
        h.load_class("EquipmentOptionContractLogic")
        h.lua.globals().options = h.lua.table_from([
            option for row in read_rows("EquipmentCatalogData") for option in json.loads(row["optionsJson"] or "[]")
        ], recursive=True)
        passed = h.lua.eval("""function()
            local count=0
            for index, option in ipairs(options) do
                assert(_EquipmentOptionContractLogic:ValidateOption("shipped", index, option), option.op)
                count=count+1
            end
            local typo=_EquipmentOptionContractLogic:ValidateOption("shipped", 1, {op="STAT_FLATT", stat="str", value=1})
            return {count, typo}
        end""")()
        values = list(passed.values())
        self.assertGreater(values[0], 0)
        self.assertEqual(values[1], False)

    def test_gim03_unknown_operation_does_not_publish_and_gim04_restore(self):
        h = create_harness()
        h.load_class("DungeonEventLogic", only={"ApplyCanonicalOperation", "ApplyCanonicalOperations", "SupportApplyCanonicalResourceOp", "SupportApplyCanonicalPartyEffectOp", "SupportApplyCanonicalRevealOp", "SupportApplyCanonicalEncounterOp"})
        h.load_class("ManualExplorationActivityDomainLogic", only={"ResolveEventActivity"})
        h.lua.execute("""
            _ExplorationRuleCatalogLogic={GetInteger=function(self,key)
                local values={MANUAL_BP_FULL=10000, START_MAX_SUPPLY_BASE=10, MANUAL_PARTY_PERCENT_CAP=100,
                    MANUAL_EVENT_INVESTIGATE_TRACE_GAIN=1}
                return values[key] or 1
            end}
            _ExplorationResourceDeltaDomainLogic={ApplyThemeActionResult=function(self,p,r) if type(r)=='table' and r.supplyAfter~=nil then self:SetSupply(p,r.supplyAfter) end return r end,SetSupply=function(self,party,value) party.supply=value end}
            _ManualRewardSummaryDomainLogic={CaptureParty=function() return {} end}
            _DungeonContentRepositoryLogic={GetEventDefinition=function() return nil end}
            _MasterDataValueLogic={CopyValue=function(self,value) return _HttpService:JSONDecode(_HttpService:JSONEncode(value)) end}
            _DungeonEventLogic.ResolveActivity=function(self, run, party) party.supply=99 return {ok=false, code="UNSUPPORTED_EVENT_OPERATION"} end
        """)
        result = h.lua.eval("""function()
            local party={supply=3, maxSupply=10, trace=1, resourceScore=0,
                pendingActivity={kind="EVENT", eventId="evt_fixture", nodeId="N", choices={}}}
            local result={appliedOps={}}
            _DungeonEventLogic:ApplyCanonicalOperation({}, party, {}, {op="NOT_A_REAL_OP"}, result, "S")
            local rejected=result.failureCode
            local sequence=_DungeonEventLogic:ApplyCanonicalOperations({}, {supply=3, maxSupply=10}, {},
                {{op="SUPPLY_FLAT", value=2}, {op="NOT_A_REAL_OP"}}, {appliedOps={}}, "S")
            local restored=_ManualExplorationActivityDomainLogic:ResolveEventActivity({}, party, "YES")
            return {rejected, sequence.code, restored.code, party.supply, party.trace}
        end""")()
        self.assertEqual(list(result.values()), ["UNSUPPORTED_EVENT_OPERATION", "UNSUPPORTED_EVENT_OPERATION", "UNSUPPORTED_EVENT_OPERATION", 3, 1])

    def test_run04_handoff_keeps_start_version(self):
        h = create_harness()
        h.load_class("LiveAutoExplorationApplicationLogic", only={"BuildRun"})
        h.lua.execute("""
            _HeadlessCombatLogic={SimRuleVersion="V2"}
            _ManualExplorationLogic={BalanceVersion="V2", ContentVersion="V2"}
        """)
        versions = h.lua.eval("""function()
            local owner={PlayerComponent={ProfileCode="profile"}}
            local function run(manual)
                return _LiveAutoExplorationApplicationLogic:BuildRun(owner,
                    {jobId="auto:1", seed=1, dungeonId="DUN_LOW_FOREST", snapshot={squadId="S", memberIds={"C"}}},
                    {run=manual}, 2)
            end
            local kept=run({parties={player={nodeId="N1"}}, playerPartyId="player",
                contentVersion="V1", balanceVersion="V1", simRuleVersion="V1", runRulesVersion="V1",
                contentBundleId="bundle-v1", patchPolicyId="LAYOUT_FROZEN_UNRESOLVED_LIVE_V1"})
            local unknown=run({parties={player={nodeId="N1"}}, playerPartyId="player"})
            return {kept.contentVersion, kept.balanceVersion, kept.contentBundleId, unknown.contentVersion, unknown.patchPolicyId}
        end""")()
        self.assertEqual(list(versions.values()), ["V1", "V1", "bundle-v1", "LEGACY_UNKNOWN", "LEGACY_UNKNOWN"])

    def test_dun04_grade_page_reaches_the_sixth_dungeon_by_id(self):
        h = create_harness()
        h.load_class("ExpeditionDispatchLifecycleSupportLogic", only={"Install", "GetContext", "SupportSelectGrade"})
        h.lua.execute("""
            local view={SelectedGrade="", VisibleDungeons=nil, DungeonPage=1, DungeonPageCount=1, SelectedDungeon=nil,
                Dungeon1Button={}, Dungeon2Button={}, Dungeon3Button={}, Dungeon4Button={}, Dungeon5Button={},
                LowerButton={}, IntermediateButton={}, UpperButton={}, HighestButton={}, MutationButton={},
                DetailText={Text=""}, CatalogByGrade={LOWER={}}}
            for index=1,6 do view.CatalogByGrade.LOWER[index]={dungeonId="DUN_"..index} end
            local context={ Dungeon1Button=view.Dungeon1Button, Dungeon2Button=view.Dungeon2Button,
                Dungeon3Button=view.Dungeon3Button, Dungeon4Button=view.Dungeon4Button, Dungeon5Button=view.Dungeon5Button,
                LowerButton=view.LowerButton, IntermediateButton=view.IntermediateButton, UpperButton=view.UpperButton,
                HighestButton=view.HighestButton, MutationButton=view.MutationButton, DetailText=view.DetailText,
                GetCatalogByGrade=function() return view.CatalogByGrade end,
                GetSelectedGrade=function() return view.SelectedGrade end,
                SetSelectedGrade=function(value) view.SelectedGrade=value end,
                GetVisibleDungeons=function() return view.VisibleDungeons end,
                SetVisibleDungeons=function(value) view.VisibleDungeons=value end,
                SetSelectedDungeon=function(value) view.SelectedDungeon=value end,
                GetDungeonPage=function() return view.DungeonPage end,
                SetDungeonPage=function(value) view.DungeonPage=value end,
                SetDungeonPageCount=function(value) view.DungeonPageCount=value end,
                SetButtonText=function() end, RenderDungeonButton=function() end }
            _ExpeditionDispatchLifecycleSupportLogic:Install("s", context)
            _PresentationCopyCatalogLogic={Text=function() return "" end}
            _ExpeditionDispatchLifecycleSupportLogic:SupportSelectGrade("s", "LOWER")
            local first=view.VisibleDungeons[5].dungeonId
            _ExpeditionDispatchLifecycleSupportLogic:SupportSelectGrade("s", "LOWER")
            pageTwoLast=view.VisibleDungeons[1].dungeonId
            pageTwoCount=#view.VisibleDungeons
            firstPageLast=first
        """)
        self.assertEqual(h.lua.globals().firstPageLast, "DUN_5")
        self.assertEqual(h.lua.globals().pageTwoLast, "DUN_6")
        self.assertEqual(h.lua.globals().pageTwoCount, 1)

    def test_item01_owned_material_is_listed_without_a_special_adapter(self):
        h = create_harness()
        h.load_class("ExpeditionMaintenanceGrowthItemPolicyLogic", only={"AppendUnlistedOwnedSlots", "OwnedCount"})
        h.lua.execute("""
            _ExpeditionMaintenanceRosterPolicyLogic={StackableCount=function(self, snapshot, itemId) return snapshot.stackables[itemId] or 0 end}
            _ItemUseCatalogLogic={Resolve=function() return {useKind="NONE", enabled=true} end}
            local slots={}
            local function push(entry) table.insert(slots, entry) end
            _ExpeditionMaintenanceGrowthItemPolicyLogic:AppendUnlistedOwnedSlots(
                {stackables={mat_new=3, retired_remedy=0}},
                {entries={mat_new={itemId="mat_new", storageCategory="MATERIAL", quantitySource="STACKABLE", matchMode="EXACT"},
                    retired_remedy={itemId="retired_remedy", storageCategory="MATERIAL", quantitySource="STACKABLE", matchMode="EXACT"}}},
                "MATERIAL", false, slots, push)
            listedId=slots[1] and slots[1].itemId or ""
            listedCount=slots[1] and slots[1].count or 0
            listedSize=#slots
        """)
        self.assertEqual(h.lua.globals().listedSize, 1)
        self.assertEqual(h.lua.globals().listedId, "mat_new")
        self.assertEqual(h.lua.globals().listedCount, 3)

    def test_rollback_without_behavior_support_is_rejected(self):
        import subprocess
        script = r"""
const {assessRollback}=require('./tools/msw/lib/content_compatibility.cjs');
const breaks=assessRollback([{stageSkillId:'unique_v2_new_s1', behaviorKey:'unreleased_behavior'}], ['vitality']);
if (breaks.length!==1 || breaks[0].kind!=='IDENTITY_BREAK') process.exit(2);
const same=assessRollback([{stageSkillId:'unique_v2_vitality_s1', behaviorKey:'vitality'}], ['vitality']);
if (same.length!==0) process.exit(3);
"""
        completed = subprocess.run([sys.executable and "node", "-e", script], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(completed.returncode, 0, completed.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
