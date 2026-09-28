"""Host-only N/2N catalog and authored-account codec measurements.

Fixtures stay in memory. Times include the Python DataService port and are not
Maker, network, or production-load measurements.
"""
import csv
import hashlib
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/msw"))
sys.path.insert(0, str(ROOT / "tools/msw/probes"))
from mlua_test_harness import create_harness
from credit_connected_bootstrap_probe import bootstrap_case, load_once

DATA = ROOT / "RootDesk/MyDesk/Data/Catalogs"


def rows(name):
    with (DATA / (name + ".csv")).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def catalog_measure(multiplier):
    unique = rows("UniqueSkillEvolutionData")
    skills = rows("MonsterSkillData")
    monsters = rows("MonsterFullData")
    original_counts = {"uniqueStages": len(unique), "monsterSkills": len(skills)}
    if multiplier == 2:
        family_order = list(dict.fromkeys(row["familyId"] for row in unique))
        for row in list(unique):
            clone = dict(row)
            clone["familyId"] = "fixture_" + row["familyId"]
            clone["stageSkillId"] = "unique_v2_" + clone["familyId"] + "_s" + row["stage"]
            clone["sortOrder"] = str(101 + family_order.index(row["familyId"]))
            unique.append(clone)
        for row in list(skills):
            clone = dict(row)
            clone["monsterId"] += "_fixture"
            clone["skillId"] = "skill_monster_" + clone["monsterId"]
            visual = hashlib.sha256(clone["skillId"].encode()).hexdigest()[:32]
            for key in ("casterRuid", "hitRuid", "iconRuid"):
                if clone[key]:
                    clone[key] = visual
            skills.append(clone)
        for row in list(monsters):
            clone = dict(row)
            clone["monsterId"] += "_fixture"
            monsters.append(clone)
    source = {
        "UniqueSkillEvolutionData": unique,
        "MonsterSkillData": skills,
        "MonsterFullData": monsters,
    }
    calls = {"getTable": 0, "getCell": 0, "getRowCount": 0}

    def get_table(_, name):
        calls["getTable"] += 1
        data = source.get(name)
        if data is None:
            return None

        def row_count(_):
            calls["getRowCount"] += 1
            return len(data)

        def cell(_, index, key):
            calls["getCell"] += 1
            return data[index - 1].get(key, "")

        return harness.lua.table_from({"GetRowCount": row_count, "GetCell": cell})

    harness = create_harness()
    harness.lua.globals()._DataService = harness.lua.table_from({"GetTable": get_table})
    harness.lua.globals()._MasterDataValueLogic = harness.lua.table_from({
        "CopyValue": lambda _, value: value,
    })
    harness.load_class("UniqueSkillEvolutionCatalogLogic", only={"EnsureLoaded", "GetIds", "Get"})
    harness.load_class("MonsterSkillCatalogLogic", only={"EnsureLoaded", "ParseSkillIdentity", "GetIds", "Get"})
    harness.lua.globals()._MonsterSkillCatalogLogic.IsServer = lambda _: True
    unique_catalog = harness.lua.globals()._UniqueSkillEvolutionCatalogLogic
    monster_catalog = harness.lua.globals()._MonsterSkillCatalogLogic

    start = time.perf_counter()
    if not unique_catalog.EnsureLoaded(unique_catalog) or not monster_catalog.EnsureLoaded(monster_catalog):
        raise AssertionError("fixture catalog load rejected")
    loaded_ms = (time.perf_counter() - start) * 1000
    calls_after_load = dict(calls)

    start = time.perf_counter()
    unique_ids = list(unique_catalog.GetIds(unique_catalog).values())
    monster_ids = list(monster_catalog.GetIds(monster_catalog).values())
    for skill_id in unique_ids:
        if unique_catalog.Get(unique_catalog, skill_id) is None:
            raise AssertionError("unique lookup missing " + skill_id)
    for skill_id in monster_ids:
        if monster_catalog.Get(monster_catalog, skill_id) is None:
            raise AssertionError("monster lookup missing " + skill_id)
    listed_ms = (time.perf_counter() - start) * 1000
    if len(unique_ids) * 5 != len(unique) or len(monster_ids) != len(skills):
        raise AssertionError("fixture list count drift")
    return {
        "multiplier": multiplier,
        "inputRows": {"uniqueStages": len(unique), "monsterSkills": len(skills), "monsterDefinitions": len(monsters)},
        "originalRows": original_counts,
        "listed": {"uniqueFamilies": len(unique_ids), "monsterSkills": len(monster_ids)},
        "catalogGetCalls": len(unique_ids) + len(monster_ids),
        "loadMs": round(loaded_ms, 3),
        "listAndLookupMs": round(listed_ms, 3),
        "dataServiceCallsAfterLoad": calls_after_load,
        "dataServiceCallsAfterList": calls,
    }


def codec_measure():
    first = load_once(bootstrap_case())
    if not first["requestReady"]:
        raise AssertionError("authored model account did not reach request-ready")
    case = first["_case"]
    registry = case.lua.globals()._PersistenceDomainRegistryLogic
    logical = {name: json.dumps(json.loads(value), ensure_ascii=False, separators=(",", ":"))
               for name, value in first["_logical"].items()}
    base_inventory = json.loads(logical["Inventory"])
    base_resources = json.loads(logical["Resources"])
    stacked = dict(base_inventory["stackables"])
    wallet = dict(base_resources["wallet"])

    def encode(values):
        value_table = case.lua.table_from(values)
        result = registry.EncodePayloads(registry, value_table, registry.GetStorageKeys(registry))
        if not result.ok:
            raise AssertionError("authored persistence codec rejected fixture: " + str(result.code))
        encoded = json.loads(str(case.lua.globals()._HttpService.JSONEncode(
            case.lua.globals()._HttpService, result["values"])))
        return {name: len(encoded[name].encode("utf-8")) for name in ("Inventory", "Resources")}

    baseline_bytes = encode(logical)
    for index in range(len(stacked)):
        base_inventory["stackables"][f"fixture_stackable_{index:03d}"] = 0
    for index in range(len(wallet)):
        base_resources["wallet"][f"fixture_wallet_{index:03d}"] = 0
    doubled = dict(logical)
    doubled["Inventory"] = json.dumps(base_inventory, ensure_ascii=False, separators=(",", ":"))
    doubled["Resources"] = json.dumps(base_resources, ensure_ascii=False, separators=(",", ":"))
    doubled_bytes = encode(doubled)
    return {
        "modelAccount": "authored first-login, 13 domains, native DataStorage port mocked",
        "baselineKeys": {"inventoryStackables": len(stacked), "wallet": len(wallet)},
        "doubledKeys": {"inventoryStackables": len(base_inventory["stackables"]),
                        "wallet": len(base_resources["wallet"])},
        "storedBytesN": baseline_bytes,
        "storedBytes2N": doubled_bytes,
        "deltaBytes": {name: doubled_bytes[name] - baseline_bytes[name] for name in baseline_bytes},
    }


if __name__ == "__main__":
    print(json.dumps({"catalog": [catalog_measure(1), catalog_measure(2)],
                      "codec": codec_measure()}, ensure_ascii=False, indent=2))
