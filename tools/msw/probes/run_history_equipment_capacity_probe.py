"""Measure history growth with three actual distinct equipment reward rows.

Equipment CSV parsing, deterministic selection, carried-item aggregation,
cargo, history, claim, UoW and the current codec/byte gate are authored methods.
Three pending equipment rolls and completed runs are inputs, not simulated
playthroughs. Inventory equipment detail objects, native JSON/IO, catalog
delivery and character XP effects are ports. Omitting optional level-up/injury
facts gives a conservative size, not a universal gameplay bound or Maker test.
"""
import argparse
import copy
import csv
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

sys.dont_write_bytecode = True
from run_history_capacity_probe import ROOT, prepare as prepare_baseline


def catalog_envelopes(harness, baseline):
    """Serialize current candidate sets with deliberately large scalar values.

    This is a conservative catalog stress case, not an assertion that all
    rewards/causes co-occur in a playthrough or a bound on arbitrary old data.
    Selection/enumeration is independently inspectable; actual carried-row
    construction and current storage encode/decode execute in Lua.
    """
    def rows(name):
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs" / (name + ".csv")).open(
                encoding="utf-8-sig", newline="") as source:
            return list(csv.DictReader(source))

    locale = {}
    for path in (ROOT / "RootDesk/MyDesk/Data/Catalogs").glob("Locale*Data.csv"):
        for row in rows(path.stem):
            locale[row["Key"]] = [row.get("ko", ""), row.get("en", ""), row["Key"]]
    growth = [row for row in rows("GrowthItemCatalogData") if row["enabled"] == "true"]
    skills = {row["skillId"]: row for row in rows("SkillCatalogData") if row["enabled"] == "true"}
    equipment = [row for row in rows("EquipmentCatalogData")
                 if row["enabled"] == "true" and row["dropEnabled"] == "true"]
    grade_rules = {int(row["sortOrder"]): row for row in rows("SettlementProgressionGradeData")}
    pools, hidden = rows("DungeonMonsterPoolData"), rows("DungeonHiddenBossPoolData")
    cart = {row["monsterId"] for row in rows("MonsterEncounterPoolData")
            if row["poolId"] == "pool_forest_low_normal_a"}
    drops = rows("MonsterDropData")
    causes = [row for row in rows("InjuryOutcomeData") if row["enabled"] == "true" and row["cause"] != "NONE"]
    maximum_integer = 9223372036854775807
    encoded_length = lambda value: len(json.dumps(value, ensure_ascii=False).encode("utf-8"))

    def name_for(item):
        if item["kind"] == "EQUIPMENT":
            return next(row["displayName"] for row in equipment if row["templateId"] == item["templateId"])
        if item["kind"] == "SKILL_STONE":
            return skills.get(item["skillId"], {}).get("displayName", item["templateId"])
        matches = [row for row in growth if row["matchMode"] == "EXACT" and row["itemId"] == item["templateId"]]
        if not matches:
            matches = sorted((row for row in growth if row["matchMode"] == "PREFIX"
                              and item["templateId"].startswith(row["itemId"])),
                             key=lambda row: len(row["itemId"]), reverse=True)
        if not matches:
            matches = [row for row in growth if row["matchMode"] not in {"EXACT", "PREFIX"}]
        return max(locale.get(matches[0]["titleKey"], [item["templateId"]]), key=encoded_length)

    measured = []
    for dungeon in rows("DungeonCatalogData"):
        if dungeon["enabled"] != "true":
            continue
        grade = int(dungeon["gradeOrder"])
        main_ids = {row["monsterId"] for row in pools if row["dungeonId"] == dungeon["dungeonId"]} | cart
        hidden_ids = {row["monsterId"] for row in hidden if row["dungeonId"] == dungeon["dungeonId"]}
        candidates = {}
        for row in drops:
            allowed_ids = hidden_ids if row["dropContext"] == "HIDDEN" else main_ids
            if row["monsterId"] not in allowed_ids or int(row["minGradeOrder"]) > grade:
                continue
            if row["itemKind"] not in {"CONSUMABLE", "MATERIAL", "SKILL_STONE"}:
                continue
            item = {"templateId": row["itemTemplateId"], "kind": row["itemKind"]}
            if item["kind"] == "SKILL_STONE":
                item["skillId"] = item["templateId"].removeprefix("skill_stone.")
            candidates[item["kind"] + ":" + item["templateId"]] = item
        rule = grade_rules[grade]
        for slot in json.loads(rule["equipmentSlotWeightsJson"]):
            if slot["weight"] <= 0:
                continue
            for wanted in json.loads(rule["equipmentLevelWeightsJson"]):
                eligible = [row for row in equipment if row["slot"] == slot["slot"]
                            and int(row["level"]) <= wanted["level"]]
                if not eligible or wanted["weight"] <= 0:
                    continue
                best = max(int(row["level"]) for row in eligible)
                for row in eligible:
                    if int(row["level"]) == best:
                        candidates["EQUIPMENT:" + row["templateId"]] = {
                            "kind": "EQUIPMENT", "templateId": row["templateId"], "itemLevel": best}
        bloom = "luminous_bloom_" + dungeon["themeId"].lower()
        candidates["GATHERING_MATERIAL:" + bloom] = {"kind": "GATHERING_MATERIAL", "templateId": bloom}
        lua = harness.lua
        bag = lua.table_from({})
        support = lua.globals()._ManualProgressionCargoSupportLogic
        for item in candidates.values():
            item["quantity"] = maximum_integer
            item["displayName"] = name_for(item)
            result = support.AddRecoveredItem(support, bag, lua.table_from(item), "")
            assert result.ok, result.code
        lua.globals().stressBag = bag
        items = json.loads(lua.eval("_HttpService:JSONEncode(stressBag.recoveredItems.rows)"))
        assert len(items) == len(candidates)
        data = copy.deepcopy(baseline)
        for key, entry in data["entries"].items():
            if key == "schemaVersion":
                continue
            summary = entry["summary"]
            baseline_items = [item for item in summary["items"] if item["kind"] != "EQUIPMENT"]
            summary["items"] = items + baseline_items
            summary["dungeonId"], summary["dungeonName"] = dungeon["dungeonId"], dungeon["displayName"]
            summary["dungeonGrade"] = dungeon["grade"]
            for member in summary["members"]:
                entry["reportFacts"].append({"messageKey": "report.level_up", "values": {
                    "characterId": member["characterId"], "gainedLevels": 100}})
                for cause in causes:
                    entry["reportFacts"].append({"messageKey": "report.injury", "values": {
                        "characterId": member["characterId"], "severity": "HEAVY", "cause": cause["cause"],
                        "baseBp": 10000, "resistanceBp": 10000, "finalBp": 10000, "roll": 9999}})
        raw = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
        lua.globals().stressJson = raw
        encoded = lua.eval("encodeHistory(stressJson)")
        lua.globals().stressStored = encoded
        restored = json.loads(lua.eval("decodeHistory(stressStored)"))
        assert restored == data, "catalog stress roundtrip lost content"
        measured.append({"dungeonId": dungeon["dungeonId"], "candidateRows": len(items),
                         "logicalBytes": len(raw.encode("utf-8")), "storedBytes": len(encoded.encode("utf-8")),
                         "factsPerEntry": len(next(value for key, value in data["entries"].items()
                                                   if key != "schemaVersion")["reportFacts"])})
    return {"measurements": measured, "quantityStress": str(maximum_integer),
            "maxCandidateRows": max(row["candidateRows"] for row in measured),
            "maxStoredBytes": max(row["storedBytes"] for row in measured),
            "roundtrip": True, "limits": "Current catalog candidate union, not a reachable playthrough. "
            "All10 injury causes for all3 members plus level-up facts deliberately coexist; numeric item "
            "quantities use the host Lua64 integer maximum. Old/unknown fields, translated names not in "
            "the current catalogs, gameplay maximum magnitudes and native JSON formatting are not bounded here."}


def prepare():
    harness = prepare_baseline(authored_names=True, current_codec=True)
    lua = harness.lua
    inventory_builder = lua.globals()._EquipmentCatalogLogic.BuildInventoryItem

    additions = {
        "ManualProgressionCargoSupportLogic": {"CreateRecoveredItems", "BuildRecoveredItemKey",
            "EnsureRecoveredItems", "AddRecoveredItem", "StoreCarriedProgressionItems", "MaterializePendingRewards"},
        "SettlementRewardPolicyLogic": {"StableRewardRoll", "NormalizeProgressionGrade",
            "RollEquipmentLevel", "SelectDroppedEquipmentTemplate", "RetainDiscreteDrop",
            "AppendEquipmentDrop", "ReportRewardFault"},
        "DeterministicRandomLogic": {"Djb2HashFromSeedV1"},
        "SkillCatalogCodecLogic": None,
        "CombatFormulaLogic": {"NormalizeElementKey"},
        "EquipmentCatalogLogic": None,
    }
    for name, methods in additions.items():
        old = harness.classes.pop(name, None)
        obj = harness.load_class(name, methods)
        if old is not None:
            for key, value in old.items():
                if obj[key] is None:
                    obj[key] = value

    datasets = {}
    for name in ("EquipmentCatalogData", "EquipmentAliasData", "EquipmentData"):
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs" / (name + ".csv")).open(
                encoding="utf-8-sig", newline="") as source:
            rows = list(csv.DictReader(source))
        datasets[name] = lua.table_from({
            "GetRowCount": lambda _, rows=rows: len(rows),
            "GetCell": lambda _, index, key, rows=rows: rows[int(index) - 1].get(key, ""),
        })
    get_table = lua.globals()._DataService.GetTable
    lua.globals()._DataService.GetTable = lambda service, name: datasets.get(name) or get_table(service, name)
    # Availability of the unrelated combat catalog and the destination item's
    # combat details do not choose equipment rows or change the history payload.
    lua.globals()._CombatRuntimeCatalogLogic.EnsureLoaded = lambda _: True
    lua.globals()._EquipmentCatalogLogic.BuildInventoryItem = inventory_builder
    with (ROOT / "RootDesk/MyDesk/Data/Catalogs/SettlementProgressionGradeData.csv").open(
            encoding="utf-8-sig", newline="") as source:
        grade = next(row for row in csv.DictReader(source) if row["grade"] == "LOW")
    # The baseline only needs XP/resource fields. Supply the two additional
    # authored arrays consumed by the actual equipment selector.
    for name in ("equipmentLevelWeights", "equipmentSlotWeights"):
        lua.globals().rewardGrade[name] = lua.table_from(json.loads(grade[name + "Json"]), recursive=True)
    with (ROOT / "RootDesk/MyDesk/Data/Catalogs/InventoryBootstrapData.csv").open(
            encoding="utf-8-sig", newline="") as source:
        lua.globals().inventoryCapacity = int(next(csv.DictReader(source))["capacity"])
    lua.execute(INPUT)
    return harness


INPUT = r'''
assert(_EquipmentCatalogLogic:EnsureLoaded(),'equipment catalog validation failed')
_GrowthItemCatalogLogic={GetSnapshot=function() return {} end}
_SettlementRewardPolicyLogic.ApplyExperienceToCharacter=function(_,character,amount)
    assert(amount>0);return {gainedLevels=0}
end
local inv=inventory:GetData();inv.capacity=inventoryCapacity;inventory:ReplaceData(inv)
selectedSeeds={}
function equipmentInput(index)
    local data=finishedInput(index);local party=data.run.manual.parties.P1
    for seed=1,1000 do
        data.run.seed=seed;party.recoveredItems=nil
        party.pendingEquipmentRewardRolls=3;party.pendingSkillStoneRewards=0
        local result=_ManualProgressionCargoSupportLogic:MaterializePendingRewards(data.run,party,'chest-rewards')
        assert(result.ok,result.code)
        if result.added==3 and #(party.recoveredItems.rows or {})==3 then
            table.insert(selectedSeeds,{index=index,seed=seed,rows=copy(party.recoveredItems.rows)})
            return data
        end
    end
    error('no seed produced three distinct current equipment rewards')
end
function freshFinished(index)
    local data=equipmentInput(index)
    runState:RestorePayload(_HttpService:JSONEncode(data))
    view.CurrentRunId=data.run.runId;view.CurrentRunVersion=7;checkpointDomains()
end
'''

MEASURE = r'''
samples={};failedIndex=nil
for index=1,retentionLimit do
    local reply=claimNext(index);assert(reply,observedException)
    table.insert(samples,{index=index,ok=reply.ok,code=reply.code,
        storedBytes=byteReports[#byteReports].bytes,logicalBytes=#history.PayloadJson})
    if not reply.ok then
        assertReply(reply,false,'SAVE_FAILED');failedIndex=index
        local before=copy(durable);local attempts=aggregateAttempts
        assertReply(sendClaim(requestFrames[#requestFrames].requestId),false,'SAVE_FAILED')
        for key,raw in pairs(before) do
            assert(durable[key]==raw and components[retentionDescriptors[key].componentType].PayloadJson==raw,key)
        end
        assert(aggregateAttempts==attempts)
        break
    end
    assertReply(reply,true,'OK')
end
result={samples=samples,failedIndex=failedIndex,seeds=selectedSeeds,historyLimit=retentionLimit,
    maxBytes=retentionDescriptors.RunHistory.maxBytes,inventoryCapacity=inventoryCapacity,
    nativeTransactions=aggregateAttempts,deletions=#deleteAttempts,exception=observedException,
    failedCandidate=_HttpService:JSONDecode(decodeHistory(candidateHistory))}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--catalog-envelope", type=Path,
                        help="Read the logical 20-entry history from a prior full-history measurement; no claims rerun.")
    args = parser.parse_args()
    harness = prepare()
    if args.catalog_envelope:
        baseline = json.loads(args.catalog_envelope.read_text(encoding="utf-8"))["logical"]
        result = catalog_envelopes(harness, baseline)
    else:
        harness.lua.execute(MEASURE)
        result = json.loads(harness.lua.eval("_HttpService:JSONEncode(result)"))
    result["at"] = datetime.now().astimezone().isoformat()
    result["limitations"] = __doc__
    paths = {Path(__file__), ROOT / "tools/msw/probes/run_history_capacity_probe.py"}
    for name in harness.classes:
        matches = list((ROOT / "RootDesk/MyDesk").rglob(name + ".mlua"))
        assert len(matches) == 1, name
        paths.add(matches[0])
    for name in ("EquipmentCatalogData", "EquipmentAliasData", "EquipmentData", "InventoryBootstrapData",
                 "SettlementProgressionGradeData", "SettlementRuleData", "PersistenceCodecAliasData",
                 "PersistenceDomainData", "TreasureChestRewardData"):
        paths.add(ROOT / "RootDesk/MyDesk/Data/Catalogs" / (name + ".csv"))
    result["input_sha256"] = {path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
                              for path in sorted(paths)}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in result.items()
                      if key not in {"seeds", "failedCandidate", "input_sha256"}}, ensure_ascii=True))


if __name__ == "__main__":
    main()
