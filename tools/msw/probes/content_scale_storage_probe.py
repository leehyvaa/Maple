"""Measure catalog load, list, lookup count, and Inventory/Resources bytes.

Baseline N is the shipped enabled ResourceLedgerData. Isolated 2N clones every
enabled non-GOLD row in memory and adds one pad stackable. Product CSV is read
only. Native DataService, JSON, manifest, and validation are host ports.
This is a model account, not a live load.
"""
import csv
import hashlib
import json
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RULE_PATH = ROOT / "tools/msw/fixtures/content_scale_2n_rule.json"
CATALOG = ROOT / "RootDesk/MyDesk/Data/Catalogs"
SUPPORT_CSVS = (
    "InventoryOperationRuleData.csv",
    "EquipmentDismantleRewardData.csv",
    "PlayerResourceRuleData.csv",
    "SettlementProgressionGradeData.csv",
    "SettlementRuleData.csv",
)


def load_rule():
    return json.loads(RULE_PATH.read_text(encoding="utf-8"))


def read_csv(name):
    with (CATALOG / name).open(encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source))


def domain_limits():
    with (ROOT / "RootDesk/MyDesk/Data/Catalogs/PersistenceDomainData.csv").open(
            encoding="utf-8-sig", newline="") as source:
        rows = {row["domainKey"]: row for row in csv.DictReader(source)}
    return {key: {"warnBytes": int(rows[key]["warnBytes"]), "maxBytes": int(rows[key]["maxBytes"])}
            for key in ("Inventory", "Resources")}


def enabled(row):
    return row.get("enabled") == "true"


def store_counts(rows):
    counts = {"enabled": 0, "GOLD": 0, "WALLET": 0, "STACKABLE": 0}
    for row in rows:
        if not enabled(row):
            continue
        counts["enabled"] += 1
        counts[row["store"].upper()] += 1
    return counts


def isolated_rows(shipped, rule):
    clones = []
    used = {row["sortOrder"] for row in shipped if enabled(row)}
    next_order = max(int(value) for value in used) + 1
    for row in shipped:
        if not enabled(row) or row["store"].upper() == "GOLD":
            continue
        clone = dict(row)
        clone["itemId"] = rule["cloneIdPrefix"] + row["itemId"]
        clone["sortOrder"] = str(next_order)
        clone["maintainerNote"] = "isolated 2N content scale fixture"
        next_order += 1
        clones.append(clone)
    pad = dict(next(row for row in shipped if enabled(row) and row["store"].upper() == "STACKABLE"))
    pad.update(itemId=rule["padItemId"], sortOrder=str(next_order), initialAmount="0",
               makerTestMinimum="0", effectKind="", effectValue="", enabled="true",
               maintainerNote="isolated 2N pad stackable")
    return list(shipped) + clones + [pad]


def dataset(lua, rows):
    table = lua.table()

    def row_count(self):
        return len(rows)

    def cell(self, index, key):
        return rows[int(index) - 1].get(key, "")

    table.GetRowCount = row_count
    table.GetCell = cell
    return table


def install(lua, ledger_rows, support):
    tables = {"ResourceLedgerData": dataset(lua, ledger_rows)}
    for name, rows in support.items():
        tables[name[:-4] if name.endswith(".csv") else name] = dataset(lua, rows)
    queries = []

    def get_table(self, name):
        queries.append(name)
        return tables[name]

    service = lua.table()
    service.GetTable = get_table
    lua.globals()._DataService = service
    lua.globals()._ValidationResultLogic = lua.table_from({
        "Fail": lambda *args: None,
        "FailFalse": lambda *args: False,
    })
    lua.globals()._DataSetManifestCatalogLogic = lua.table_from({
        "HasDeclaredRows": lambda *args: True,
    })
    return queries


def prepare_harness():
    import sys
    sys.path.insert(0, str(ROOT / "tools/msw"))
    from mlua_test_harness import create_harness
    harness = create_harness()
    for name in ("MasterDataValueLogic", "ResourceLedgerCatalogLogic",
                 "ResourceEconomyCatalogSupportLogic", "ResourceEconomyCatalogLogic",
                 "InventoryOperationCatalogLogic"):
        harness.load_class(name)
    return harness


def encode(lua, expression):
    return lua.eval("_HttpService:JSONEncode(" + expression + ")")


def measure_case(label, ledger_rows, support, limits):
    harness = prepare_harness()
    lua = harness.lua
    queries = install(lua, ledger_rows, support)
    started = time.perf_counter()
    loaded = lua.eval("_InventoryOperationCatalogLogic:EnsureLoaded()")
    load_ms = (time.perf_counter() - started) * 1000
    load_queries = list(queries)
    queries.clear()
    started = time.perf_counter()
    lua.execute("""
        scaleStackList = _ResourceLedgerCatalogLogic:GetEntriesByStore('STACKABLE')
        scaleWalletList = _ResourceLedgerCatalogLogic:GetEntriesByStore('WALLET')
        scaleStackables = _InventoryOperationCatalogLogic:BuildDefaultStackables()
        scaleWallet = _ResourceEconomyCatalogLogic:BuildInitialWallet()
    """)
    list_ms = (time.perf_counter() - started) * 1000
    list_queries = list(queries)
    stack_json = encode(lua, "scaleStackables")
    wallet_json = encode(lua, "scaleWallet")
    lua.globals().scaleStackJson = stack_json
    lua.globals().scaleWalletJson = wallet_json
    lua.execute("""
        local goldId = _ResourceLedgerCatalogLogic:GetGoldItemId()
        local gold = _ResourceLedgerCatalogLogic.EntriesById[goldId].initialAmount
        scaleInventory = {schemaVersion=2, dataVersion=1, capacity=0, items={schemaVersion=1},
            equippedByCharacter={schemaVersion=1}, stackables=scaleStackables,
            growthDataVersion=1, appliedOps={schemaVersion=1}, lastActionId=''}
        scaleResources = {schemaVersion=4, gold=gold,
            wallet=scaleWallet, energy={schemaVersion=1}, appliedOps={schemaVersion=1}}
        scaleResources.wallet.schemaVersion = 1
    """)
    inventory_json = encode(lua, "scaleInventory")
    resources_json = encode(lua, "scaleResources")
    counts = store_counts(ledger_rows)
    identity = hashlib.sha256("\n".join(sorted(
        row["itemId"] for row in ledger_rows if enabled(row))).encode("utf-8")).hexdigest()
    return {
        "label": label,
        "modelAccount": "model-account-content-scale-v1",
        "loaded": bool(loaded),
        "ledgerError": lua.eval("_ResourceLedgerCatalogLogic:GetLastErrorCode()") or "",
        "inventoryError": lua.eval("_InventoryOperationCatalogLogic:GetLastErrorCode()") or "",
        "input": {**counts, "rows": len(ledger_rows), "enabledIdSha256": identity},
        "loadMs": round(load_ms, 3),
        "listMs": round(list_ms, 3),
        "catalogQueriesOnLoad": load_queries,
        "catalogQueriesOnList": list_queries,
        "stackableKeys": lua.eval("#_InventoryOperationCatalogLogic.StackableOrder"),
        "walletKeys": lua.eval("#_ResourceEconomyCatalogLogic.WalletOrder"),
        "bytes": {
            "stackables": len(stack_json.encode("utf-8")),
            "wallet": len(wallet_json.encode("utf-8")),
            "inventoryModel": len(inventory_json.encode("utf-8")),
            "resourcesModel": len(resources_json.encode("utf-8")),
        },
        "limits": limits,
    }


def measure():
    rule = load_rule()
    shipped = read_csv("ResourceLedgerData.csv")
    support = {name: read_csv(name) for name in SUPPORT_CSVS}
    limits = domain_limits()
    doubled = isolated_rows(shipped, rule)
    baseline = measure_case("baseline-N", shipped, support, limits)
    isolated = measure_case("isolated-2N", doubled, support, limits)
    return {"rule": rule, "baseline": baseline, "isolated": isolated}


if __name__ == "__main__":
    print(json.dumps(measure(), ensure_ascii=False, indent=2))
