"""Deterministic, authored synthetic accounts for B2; never accepts account exports.

Native engine facilities are host ports. The generated fixture contains public
synthetic values, not reconstructions of a fingerprint or private account.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/msw/probes"))
sys.path.insert(0, str(ROOT / "tools/msw/liveops"))
import credit_connected_bootstrap_probe as bootstrap
from storage_shapes import capture_shape, normalize_shape, shape_hash

FIXTURE = ROOT / "tools/msw/fixtures/resilience/synthetic_account_corpus.json"
PROFILE = "host-connected-account"
SEED = 721603
SEED_KIND = "AUTHORED_SYNTHETIC_STARTER_V1"
EMPTY_RECIPE = "NEW_ACCOUNT_ALL_ABSENT_V1"
# STARTER_RESAVED_CURRENT_V1 is what the current build writes back after a login migrates an older stored
# format, so accounts captured after a format-changing update still map to an exercised recipe.
RECIPES = ("STARTER_BUNDLED_V1", "STARTER_SPLIT_V1", "STARTER_OPTIONAL_MISSING_V1", "STARTER_RESAVED_CURRENT_V1",
           EMPTY_RECIPE)
OPTIONAL_FIELDS = ("audioSettings", "displaySettings")


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def clone(value):
    return json.loads(canonical(value))


def deterministic_case(stores=None):
    case = bootstrap.bootstrap_case(stores, profile=PROFILE)
    # Stable JSON order and native RNG input are engine ports, not rule stubs.
    http = case.lua.globals()._HttpService
    original = http.JSONEncode
    http.JSONEncode = lambda receiver, value: canonical(json.loads(original(receiver, value)))
    case.lua.execute(f"math.randomseed({SEED})")
    return case


def assert_ready(case, result):
    if not result["requestReady"] or not result["loadSucceeded"] or result["hydratedDomainCount"] != 13:
        raise AssertionError("CORPUS_LOAD_REJECTED")
    if result["kickCount"] or result["unsafeSession"]:
        raise AssertionError("CORPUS_TERMINAL_OR_KICK")
    g = case.lua.globals()
    for descriptor in case.descriptors:
        if g._PersistenceDomainRegistryLogic.IsLoadIsolated(
                g._PersistenceDomainRegistryLogic, g.owner, descriptor["key"]):
            raise AssertionError("CORPUS_DOMAIN_ISOLATED:" + descriptor["key"])
    if next(iter(g.coordinator.GetBlockedDomains(g.coordinator).items()), None) is not None:
        raise AssertionError("CORPUS_WRITE_BARRIER")


def logical(case):
    return {key: json.loads(raw) for key, raw in bootstrap._collect_current_logical(case).items()}


def check_relations(values):
    """Check the generated starter's actual IDs/receipt relationships, not names."""
    chars = values["Characters"]["characters"]
    squads = values["Squads"]["squads"]
    if not isinstance(chars, list) or not isinstance(squads, list) or not chars or not squads:
        raise AssertionError("CORPUS_STARTER_REFERENCES_EMPTY")
    char_ids = {row["characterId"] for row in chars
                if isinstance(row, dict) and "characterId" in row}
    if not char_ids:
        raise AssertionError("CORPUS_CHARACTER_IDS_EMPTY")
    assigned = set()
    for squad in squads:
        if not isinstance(squad, dict):
            continue
        for member in squad.get("memberIds", []):
            if member:
                assigned.add(member)
    if not assigned or not assigned <= char_ids:
        raise AssertionError("CORPUS_SQUAD_REFERENCE_INVALID")
    receipts = values["GameplayFactOutbox"]["receipts"]
    if len([key for key in receipts if key != "schemaVersion"]) != 1:
        raise AssertionError("CORPUS_LOGIN_RECEIPT_INVALID")
    for key in ("QuestProgress", "AchievementProgress"):
        if values[key]["facts"].get("LOGIN") != 1:
            raise AssertionError("CORPUS_LOGIN_FACT_INVALID")


def fault_index():
    """Reuse executable inline faults; no private source snapshots are exported."""
    rows = json.loads((ROOT / "tools/msw/fixtures/resilience/load_failure_rows.json").read_text(encoding="utf-8"))["rows"]
    scenarios = json.loads((ROOT / "tools/msw/fixtures/resilience/scenarios.json").read_text(encoding="utf-8"))["cases"]
    by_id = {entry["id"]: entry for entry in scenarios}
    if sorted(row["row"] for row in rows) != list(range(1, 78)):
        raise ValueError("CORPUS_FAULT_ROWS_INCOMPLETE")
    result = []
    for row in rows:
        case_id = f"LOAD_ROW_{row['row']:02d}"
        case = by_id.get(case_id)
        if not row.get("fixture") or not case or not case.get("test"):
            raise ValueError("CORPUS_FAULT_CASE_MISSING:" + str(row["row"]))
        test = case["test"]
        if not (ROOT / test["file"]).is_file():
            raise ValueError("CORPUS_FAULT_TEST_MISSING:" + str(row["row"]))
        result.append({"row": row["row"], "caseId": case_id, "test": test,
                       "inputKind": row["fixture"].get("kind", "EXECUTABLE_FIXTURE"),
                       "selection": "NAMED_METHOD" if test.get("method") else "WHOLE_REGISTERED_SUITE",
                       "execution": "B3_EXECUTES_REGISTERED_CASE_NOT_GENERATOR"})
    return result


def recipe_shapes(entry, case):
    """Project the actual pre-migration logical input and physical codec/bundle."""
    g = case.lua.globals()
    if entry["id"] == EMPTY_RECIPE:
        if entry["stores"] != {}:
            raise ValueError("CORPUS_EMPTY_RECIPE_HAS_EXISTING_DATA")
        result = []
        for descriptor in sorted(case.descriptors, key=lambda row: row["key"]):
            shape = capture_shape(descriptor["key"], None, "ABSENT", "LEGACY_KEY")
            result.append({"shapeHash": shape_hash(shape), "shape": shape})
        return result
    physical = entry["stores"]["USER:" + PROFILE]
    decoded = bootstrap._decode_profile_store(case, physical)
    encoded = bootstrap._expand_profile_store(case, physical)
    groups = bootstrap.plain(case, g._PersistenceAccountLayoutLogic.Groups(g._PersistenceAccountLayoutLogic))
    result = []
    for domain in sorted(decoded):
        codec = json.loads(encoded[domain]).get("storageCodec", "RAW_JSON")
        bundle = "LEGACY_KEY"
        for anchor, members in groups.items():
            if domain in members:
                envelope = json.loads(physical.get(anchor, "{}"))
                bundle = envelope.get("storageCodec", "LEGACY_KEY")
        shape = capture_shape(domain, json.loads(decoded[domain]), codec, bundle)
        result.append({"shapeHash": shape_hash(shape), "shape": shape})
    return result


def shape_support(cases, case):
    complete, incomplete = {}, []
    for entry in cases:
        for row in recipe_shapes(entry, case):
            if row["shape"]["incomplete"]:
                incomplete.append({"recipeId": entry["id"], **row})
                continue
            support = complete.setdefault(row["shapeHash"], {**row, "recipeIds": []})
            if entry["id"] not in support["recipeIds"]:
                support["recipeIds"].append(entry["id"])
    return [complete[key] for key in sorted(complete)], incomplete


def encode_synthetic_values(case, values):
    """Canonical JSON input through authored codecs/layout; no game-value repair."""
    g = case.lua.globals()
    keys = case.lua.table_from([row["key"] for row in case.descriptors])
    source = case.lua.table_from({key: canonical(value) for key, value in values.items()})
    encoded = g._PersistenceDomainRegistryLogic.EncodePayloads(g._PersistenceDomainRegistryLogic, source, keys)
    if not encoded.ok:
        raise AssertionError("CORPUS_CANONICAL_CODEC_FAILED")
    state = case.lua.table_from({"bundles": {}, "confirmed": encoded["values"],
                                 "physicalConfirmed": encoded["values"]}, recursive=True)
    prepared = g._PersistenceAccountLayoutLogic.Prepare(
        g._PersistenceAccountLayoutLogic, state, encoded["values"], keys, True)
    if not prepared.ok:
        raise AssertionError("CORPUS_CANONICAL_LAYOUT_FAILED")
    # Object order is not part of this synthetic format. Packed data strings and
    # every scalar stay intact; only the outer JSON object order is normalized.
    physical = {key: canonical(json.loads(str(raw))) for key, raw in prepared["values"].items()}
    restored = bootstrap._decode_profile_store(case, physical)
    if {key: json.loads(raw) for key, raw in restored.items()} != values:
        raise AssertionError("CORPUS_CANONICALIZATION_CHANGED_VALUES")
    return physical


def resave_stores(stores):
    """Login on the given stores, then the product's normal full save; returns the resaved stores and values."""
    case = deterministic_case(clone(stores))
    assert_ready(case, bootstrap.load_once(case))
    g = case.lua.globals()
    g.manager.MarkDomainsDirty(g.manager, case.lua.table_from([row["key"] for row in case.descriptors]))
    g.bootPhase = "CORPUS_NORMAL_SAVE"
    if not g.manager.SaveDirtyAndWait(g.manager, "CORPUS_COMPATIBILITY_SAVE"):
        raise AssertionError("CORPUS_NORMAL_SAVE_FAILED")
    values = logical(case)
    namespace = "USER:" + PROFILE
    written = bootstrap.plain(case, g.bootStores)[namespace]
    if {key: json.loads(raw) for key, raw in bootstrap._decode_profile_store(case, written).items()} != values:
        raise AssertionError("CORPUS_SAVED_PAYLOAD_MISMATCH")
    # The written strings keep Lua pairs order, so the same values go back through the authored codecs
    # with only outer object order normalized, exactly like the bundled recipe.
    resaved = clone(stores)
    resaved[namespace] = encode_synthetic_values(case, values)
    return resaved, values


def generate_fixture():
    case = deterministic_case()
    result = bootstrap.run_dispatch_handoff_scenario(case=case)
    assert_ready(case, result["login"])
    values = logical(case)
    check_relations(values)
    # All supplied stores were created in this in-memory run from empty input.
    # Only exact static synthetic identities enter the fixture.
    stores = bootstrap.plain(case, case.lua.globals().bootStores)
    bundled = clone(stores)
    # Encode from a canonical logical copy because the product's lexical codec
    # preserves JSON object ordering, which Lua pairs does not promise to fix.
    bundled["USER:" + PROFILE] = encode_synthetic_values(case, values)
    split = clone(stores)
    split["USER:" + PROFILE] = {key: canonical(value) for key, value in values.items()}
    optional = clone(split)
    resources = clone(values["Resources"])
    for field in OPTIONAL_FIELDS:
        if field not in resources:
            raise AssertionError("CORPUS_OPTIONAL_FIELD_UNEXPECTEDLY_ABSENT")
        resources.pop(field)
    optional["USER:" + PROFILE]["Resources"] = canonical(resources)
    supplemented = clone(values)
    # Authored migration increments dataVersion once when it supplies these fields.
    # This metadata change is exact; no economic field or receipt is exempted.
    supplemented["Resources"]["dataVersion"] += 1
    resaved, resaved_values = resave_stores(split)
    cases = [
        {"id": RECIPES[0], "stores": bundled, "expectedLogical": values,
         "allowedSupplementPaths": []},
        {"id": RECIPES[1], "stores": split, "expectedLogical": values,
         "allowedSupplementPaths": []},
        {"id": RECIPES[2], "stores": optional, "expectedLogical": supplemented,
         "allowedSupplementPaths": ["Resources." + field for field in OPTIONAL_FIELDS] + ["Resources.dataVersion"]},
        {"id": RECIPES[3], "stores": resaved, "expectedLogical": resaved_values,
         "allowedSupplementPaths": []},
        {"id": EMPTY_RECIPE, "stores": {}, "expectedLogical": values,
         "allowedSupplementPaths": ["NEW_ACCOUNT_ALL_13_DOMAINS_ONLY"]},
    ]
    support, incomplete = shape_support(cases, case)
    return {"schemaVersion": 1, "kind": SEED_KIND, "seed": SEED,
            "syntheticOnly": True, "domainCount": 13, "profile": PROFILE,
            "source": "actual empty-store LoadAndBootstrap -> authored LOGIN fact -> normal SaveDirtyAndWait",
            "cases": cases, "faultCases": fault_index(),
            "shapeSupport": support, "unsupportedGeneratedShapes": incomplete,
            "limitations": ["Fingerprint values and cross-references cannot be reconstructed",
                            "Only explicitly supported starter and optional-field shapes are generated",
                            "Rare/uncollected or incomplete shapes fail instead of using a default account",
                            "Native engine, Maker and full account old-reader rollback are separate gates"]}


def validate_fixture(document):
    if (document.get("schemaVersion") != 1 or document.get("kind") != SEED_KIND
            or document.get("syntheticOnly") is not True or document.get("seed") != SEED
            or document.get("profile") != PROFILE or document.get("domainCount") != 13):
        raise ValueError("CORPUS_NOT_SUPPORTED_SYNTHETIC_FIXTURE")
    if [row.get("id") for row in document.get("cases", [])] != list(RECIPES):
        raise ValueError("CORPUS_RECIPE_SET_INVALID")
    if document["cases"][-1]["stores"] != {}:
        raise ValueError("CORPUS_EMPTY_RECIPE_HAS_EXISTING_DATA")
    if document.get("faultCases") != fault_index():
        raise ValueError("CORPUS_FAULT_INDEX_STALE")
    seen = set()
    for row in document.get("shapeSupport", []):
        safe = normalize_shape(row["shape"])
        if (safe["incomplete"] or row["shapeHash"] != shape_hash(safe)
                or row["shapeHash"] in seen or not row.get("recipeIds")
                or any(recipe not in RECIPES for recipe in row["recipeIds"])):
            raise ValueError("CORPUS_SHAPE_SUPPORT_INVALID")
        seen.add(row["shapeHash"])
    if not seen:
        raise ValueError("CORPUS_SHAPE_SUPPORT_EMPTY")
    return document


def materialize_shapes(request, corpus):
    """Select known synthetic recipes; never synthesize values from private shapes."""
    validate_fixture(corpus)
    if (not isinstance(request, dict) or set(request) != {"schemaVersion", "shapes"}
            or type(request["schemaVersion"]) is not int or request["schemaVersion"] != 1
            or not isinstance(request["shapes"], list) or not 1 <= len(request["shapes"]) <= 4096):
        raise ValueError("CORPUS_SHAPE_REQUEST_INVALID")
    support = {row["shapeHash"]: row for row in corpus["shapeSupport"]}
    recipes, assignments = set(), {}
    absent = [row for row in request["shapes"] if isinstance(row, dict)
              and isinstance(row.get("shape"), dict) and row["shape"].get("codec") == "ABSENT"]
    if absent:
        domains = set(corpus["cases"][0]["expectedLogical"])
        if (len(absent) != 13 or len(request["shapes"]) != 13
                or {row["shape"].get("domain") for row in absent} != domains
                or any(row["shape"].get("schemaVersion") != 0
                       or row["shape"].get("bundle") != "LEGACY_KEY"
                       or row["shape"].get("fields") != [{"path": "$", "valueType": "missing"}]
                       for row in absent)):
            raise ValueError("CORPUS_PARTIAL_OR_MIXED_ABSENCE_UNSUPPORTED")
    for row in request["shapes"]:
        if not isinstance(row, dict) or set(row) != {"shapeHash", "shape"}:
            raise ValueError("CORPUS_SHAPE_REQUEST_INVALID")
        shape = normalize_shape(row["shape"])
        digest = shape_hash(shape)
        if row["shapeHash"] != digest:
            raise ValueError("CORPUS_SHAPE_HASH_MISMATCH")
        if shape["incomplete"]:
            raise ValueError("CORPUS_SHAPE_INCOMPLETE:" + digest)
        matched = support.get(digest)
        if matched is None or matched["shape"] != shape:
            raise ValueError("CORPUS_SHAPE_UNSUPPORTED:" + digest)
        recipe = matched["recipeIds"][0]
        if recipe == EMPTY_RECIPE and not absent:
            raise ValueError("CORPUS_EMPTY_RECIPE_REQUIRES_ALL_ABSENT")
        recipes.add(recipe)
        assignments[digest] = recipe
    # Returning an entire valid seed preserves its synthetic cross-references and
    # receipts. Independently combining fields from unrelated shapes is forbidden.
    return {"schemaVersion": 1, "kind": "SYNTHETIC_SHAPE_CORPUS_V1", "syntheticOnly": True,
            "inputSha256": hashlib.sha256(canonical(request).encode("utf-8")).hexdigest(),
            "assignments": assignments,
            "cases": [clone(entry) for entry in corpus["cases"] if entry["id"] in recipes],
            "limitations": clone(corpus["limitations"])}


def load_shape_request(source):
    request = json.loads(Path(source).read_text(encoding="utf-8"))
    # Collector exports only this array; no account or world identifiers.
    return {"schemaVersion": 1, "shapes": request} if isinstance(request, list) else request


def exercise_case(entry):
    """Actual thirteen-domain bootstrap, supplementation, forced normal save and cold reload."""
    case = deterministic_case(clone(entry["stores"]))
    loaded = bootstrap.load_once(case)
    assert_ready(case, loaded)
    before = logical(case)
    if before != entry["expectedLogical"]:
        changed = sorted(key for key in before if before[key] != entry["expectedLogical"].get(key))
        raise AssertionError("CORPUS_SUPPLEMENT_CHANGED_SEMANTICS:" + ",".join(changed))
    check_relations(before)
    g = case.lua.globals()
    keys = [row["key"] for row in case.descriptors]
    g.manager.MarkDomainsDirty(g.manager, case.lua.table_from(keys))
    start = len(bootstrap.plain(case, g.bootIo))
    g.bootPhase = "CORPUS_NORMAL_SAVE"
    if not g.manager.SaveDirtyAndWait(g.manager, "CORPUS_COMPATIBILITY_SAVE"):
        raise AssertionError("CORPUS_NORMAL_SAVE_FAILED")
    if g.coordinator.IsDirty(g.coordinator) or logical(case) != before:
        raise AssertionError("CORPUS_SAVE_CHANGED_LOGICAL_STATE")
    events = bootstrap.plain(case, g.bootIo)[start:]
    if not any("Set" in event["method"] for event in events):
        raise AssertionError("CORPUS_NORMAL_SAVE_NOT_EXECUTED")
    stores = bootstrap.plain(case, g.bootStores)
    persisted = bootstrap._decode_profile_store(case, bootstrap._profile_store(stores))
    if {key: json.loads(raw) for key, raw in persisted.items()} != before:
        raise AssertionError("CORPUS_SAVED_PAYLOAD_MISMATCH")
    cold_case = deterministic_case(stores)
    cold = bootstrap.load_once(cold_case)
    assert_ready(cold_case, cold)
    if logical(cold_case) != before:
        raise AssertionError("CORPUS_COLD_RELOAD_CHANGED_STATE_OR_RECEIPTS")
    check_relations(logical(cold_case))
    return {"recipeId": entry["id"], "domains": 13, "kickCount": 0, "isolatedDomains": 0,
            "logicalPreserved": True, "normalSaveExecuted": True, "coldReloadExact": True,
            "saveCreditModel": bootstrap.summarize(events), "makerVerified": False}


def exercise_new_account():
    case = deterministic_case()
    handoff = bootstrap.run_dispatch_handoff_scenario(case=case)
    assert_ready(case, handoff["login"])
    values = logical(case)
    check_relations(values)
    g = case.lua.globals()
    if not g.manager.RequestReady or int(g.bootKickCount) != 0 or len(values) != 13:
        raise AssertionError("CORPUS_NEW_ACCOUNT_INCOMPLETE")
    stores = bootstrap.plain(case, g.bootStores)
    cold_case = deterministic_case(stores)
    cold = bootstrap.load_once(cold_case)
    assert_ready(cold_case, cold)
    if logical(cold_case) != values:
        raise AssertionError("CORPUS_NEW_ACCOUNT_COLD_RELOAD_MISMATCH")
    return {"domains": 13, "newAccountCreated": True, "normalSaveExecuted": True,
            "coldReloadExact": True, "kickCount": 0, "isolatedDomains": 0,
            "saveCreditModel": handoff["normalFlushStorage"], "makerVerified": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-fixture", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--shapes", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if sum((args.write_fixture, args.check, args.shapes is not None)) != 1:
        parser.error("choose exactly one of --write-fixture, --check or --shapes")
    if bool(args.output) != bool(args.shapes):
        parser.error("--shapes requires --output; no other mode accepts --output")
    if args.write_fixture:
        fixture = generate_fixture()
        FIXTURE.write_text(json.dumps(fixture, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        print(canonical({"fixture": FIXTURE.relative_to(ROOT).as_posix(), "recipes": len(fixture["cases"]),
                         "faultRows": len(fixture["faultCases"]), "syntheticOnly": True}))
    elif args.check:
        fixture = validate_fixture(json.loads(FIXTURE.read_text(encoding="utf-8")))
        results = [exercise_case(entry) for entry in fixture["cases"]]
        print(canonical({"status": "HOST_PASS_MAKER_NOT_RUN", "results": results}))
    else:
        output = args.output.resolve()
        if not output.is_relative_to(ROOT / "tools/msw/fixtures") or output.suffix != ".json" or output == FIXTURE:
            raise ValueError("CORPUS_OUTPUT_MUST_BE_SEPARATE_FIXTURE_JSON")
        request = load_shape_request(args.shapes)
        corpus = json.loads(FIXTURE.read_text(encoding="utf-8"))
        generated = materialize_shapes(request, corpus)
        output.write_text(json.dumps(generated, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        print(canonical({"status": "SYNTHETIC_ONLY", "shapeCount": len(generated["assignments"]),
                         "recipeCount": len(generated["cases"]), "output": output.relative_to(ROOT).as_posix()}))


if __name__ == "__main__":
    main()
