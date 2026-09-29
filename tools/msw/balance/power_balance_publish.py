"""Merge measured effect cells without overwriting concurrent visual/identity edits.

Default is a review-only preview. --apply writes only reviewed effect/description
fields. Display-score alignment is a separate decision, never evidence of effect
growth. MonsterSkillData is never written here: run its official
generator explicitly afterwards. Original bytes/merge receipts live outside git.
"""
from __future__ import annotations

import argparse
import copy
import csv
import hashlib
import io
import json
import os
import tempfile
from pathlib import Path


def percent(value):
    return f"{value / 100:g}%"


def describe_monster(parameters, kind):
    p = parameters
    v = percent(p.get("valueBp", 0))
    shield, heal = percent(p.get("shieldBp", 0)), percent(p.get("healBp", 0))
    duration, interval = p.get("durationSec", 0), p.get("intervalSec", 0)
    threshold = percent(p.get("thresholdBp", 0))
    passive = p.get("passive")
    descriptions = {
        "HEAVY_SHIELD": f"최대 HP {threshold} 이상의 직접 피해를 받으면 최대 HP {shield} 보호막({duration:g}초). 내부 간격 {interval:g}초.",
        "START_GUARD": f"전투 시작 시 {duration:g}초 동안 물리·마법 피해 {v} 감소.",
        "START_PHYSICAL": f"전투 시작 시 {duration:g}초 동안 물리 피해 {v} 감소.",
        "MELEE_GUARD": f"인접한 적의 직접 피해를 {v} 감소시키고 {duration:g}초 동안 물리·마법 피해 {v} 감소. 내부 간격 {interval:g}초.",
        "STORE": f"받은 직접 피해의 {percent(p.get('storeRateBp', 2000))} 저장(공격력의 {percent(p.get('storeCapBp', 6000))} 한도). 다음 기본 공격에 저장량만큼 추가 물리 피해.",
        "CURSE": f"직접 피격 시 공격한 적의 공격력을 {percent(p.get('curseBp', 1500))} 감소({p.get('curseSec', 3):g}초). 내부 간격 {interval:g}초.",
        "CHASE": f"둔화된 적에게 기본 공격을 적중시키면 {p.get('chaseSec', 3):g}초 동안 추격 효과 {v}.",
        "LOW_HEAL": f"HP {threshold} 이하에서 최대 HP의 {heal} 회복. 전투당 1회.",
        "LOW_HEAL_SHIELD": f"HP {threshold} 이하에서 최대 HP의 {heal} 회복하고 최대 HP {shield} 보호막({duration:g}초). 전투당 1회.",
        "LOW_GUARD": f"HP {threshold} 이하에서 {duration:g}초 동안 물리·마법 피해 {v} 감소. 내부 간격 {interval:g}초.",
        "LOW_SLOW_RESIST": f"HP {threshold} 이하에서 둔화 지속시간 {v} 감소.",
        "SUPPORT_SHIELD": f"자신·아군 대상 지원 스킬 사용 후 최대 HP {shield} 보호막({duration:g}초). 내부 간격 {interval:g}초.",
        "FIRST_GUARD": f"첫 직접 피해를 {v} 감소시키고 최대 HP {shield} 보호막({duration:g}초). 전투당 1회.",
    }
    if kind == "PASSIVE":
        if passive not in descriptions: raise ValueError("Unspecified passive description: " + str(passive))
        return descriptions[passive]
    parts = []
    if p.get("support"):
        if p["support"] == "GUARD":
            parts.append(f"자신의 {'물리' if p.get('physicalOnly') else '물리·마법'} 피해 {v} 감소({duration:g}초).")
        else:
            parts.append(f"자신의 주는 피해 {v} 증가({duration:g}초).")
    else:
        if p.get("coefficientBp", 0) > 0:
            base = "마법 공격력" if p["damageType"] == "MAGICAL" else "공격력"
            element = {"FIRE": "불", "ICE": "얼음", "WIND": "바람", "EARTH": "땅"}.get(p.get("element"), "")
            parts.append(f"{base}의 총 {percent(p['coefficientBp'])} {'('+element+' 속성) ' if element else ''}피해"
                         + (f"({p['hits']}회 분할)" if p.get("hits", 1) > 1 else "") + ".")
        if p.get("targets", 1) > 1: parts.append(f"최대 {p['targets']}명 대상.")
        status = p.get("status")
        if status:
            label = {"SLOW": "둔화", "STUN": "기절", "MANA_SEAL": "마나 봉인", "WEAKEN": "공격 약화",
                     "VULNERABLE": "받는 피해 증가"}.get(status, status)
            magnitude = "" if status in ("STUN", "MANA_SEAL") else f" {percent(p.get('statusBp', 0))}"
            parts.append(f"{'주 대상에만 ' if p.get('primaryOnly') else ''}{label}{magnitude}({p['statusSec']:g}초).")
        if p.get("dotBp", 0): parts.append(f"{p['dotSec']:g}초 동안 매초 마법 공격력 {percent(p['dotBp'])}의 불 속성 지속 피해.")
        if p.get("healReductionBp", 0): parts.append(f"받는 회복량 {percent(p['healReductionBp'])} 감소(4초).")
        if p.get("chain"): parts.append("연쇄 대상마다 피해가 앞선 대상의 80%로 감소.")
        if p.get("secondaryBp") not in (None, 10000): parts.append(f"부 대상 피해 {percent(p['secondaryBp'])}.")
        if p.get("executeBp", 0): parts.append(f"HP 30% 이하 적에게 피해 {percent(p['executeBp'])} 증가.")
        if p.get("knockback"): parts.append("적을 뒤로 밀어냄(제어 면역 대상 제외).")
        if p.get("ignorePhysicalReductionBp", 0): parts.append(f"물리 피해 감소 {percent(p['ignorePhysicalReductionBp'])} 무시.")
        if p.get("hitBonusBp", 0): parts.append(f"명중 보정 +{percent(p['hitBonusBp'])}.")
    parts.append(f"재사용 {p['cooldownSec']:g}초.")
    return " ".join(parts)


def csv_decode(raw):
    stream = io.StringIO(raw.decode("utf-8-sig"), newline="")
    reader = csv.DictReader(stream)
    rows = list(reader)
    return reader.fieldnames, rows


def csv_encode(headers, rows, original):
    newline = "\r\n" if b"\r\n" in original else "\n"
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=headers, lineterminator=newline)
    writer.writeheader()
    writer.writerows(rows)
    return (b"\xef\xbb\xbf" if original.startswith(b"\xef\xbb\xbf") else b"") + stream.getvalue().encode("utf-8")


def same_cell(a, b, field):
    if field.endswith("Json"):
        return json.loads(a or "{}") == json.loads(b or "{}")
    try:
        return float(a) == float(b)
    except (ValueError, TypeError):
        return a == b


def merge_csv(raw, fits, kind):
    headers, rows = csv_decode(raw)
    key = "templateId" if kind == "equipment" else "stageSkillId"
    lookup = {row[key]: row for row in rows}
    changes = []
    for fit in fits:
        if fit["target"]["kind"] != kind: continue
        identifier = fit["target"]["id"]
        row, baseline, candidate = lookup[identifier], fit["target"]["row"], fit["row"]
        fields = ("attack", "rangeBonusCells", "physicalReduction", "magicReduction", "elementResistJson", "optionsJson") if kind == "equipment" else ("parametersJson",)
        for field in fields:
            if same_cell(candidate[field], baseline[field], field): continue
            if not same_cell(row[field], baseline[field], field) and not same_cell(row[field], candidate[field], field):
                raise ValueError(f"Concurrent numeric conflict: {identifier}/{field}")
            if not same_cell(row[field], candidate[field], field):
                changes.append({"id": identifier, "field": field, "before": row[field], "after": candidate[field]})
                row[field] = candidate[field]
    return csv_encode(headers, rows, raw), changes


def merge_master(raw, fits):
    rows = json.loads(raw.decode("utf-8-sig"))
    lookup = {row["skillId"]: row for row in rows}
    changes = []
    for fit in fits:
        if fit["target"]["kind"] != "slot": continue
        identifier = fit["target"]["id"]
        row = lookup[identifier]
        baseline = json.loads(fit["target"]["row"]["parametersJson"])
        candidate = json.loads(fit["row"]["parametersJson"])
        if row["parameters"] != baseline and row["parameters"] != candidate:
            raise ValueError("Concurrent numeric conflict: " + identifier)
        description = describe_monster(candidate, row["kind"])
        if candidate != baseline:
            baseline_description = fit["target"]["row"].get("description")
            if baseline_description is None:
                raise ValueError("Missing baseline description: " + identifier)
            if row["description"] not in (baseline_description, description):
                raise ValueError("Concurrent description conflict: " + identifier)
            if row["parameters"] != candidate:
                changes.append({"id": identifier, "field": "parameters", "before": row["parameters"], "after": candidate})
            if row["description"] != description:
                changes.append({"id": identifier, "field": "description", "before": row["description"], "after": description})
            row["parameters"] = candidate
            row["description"] = description
        # Unchanged entries retain concurrently authored descriptions verbatim.
    return (json.dumps(rows, ensure_ascii=False, indent=2) + "\n").encode("utf-8"), changes


def verify_publication_evidence(work, fits):
    """Do not turn unmeasured fitting candidates into an apparently verified edit.

    Numeric publication is not a claim that the requested growth goal passed.
    Provisional synergies and target deviations remain in the receipt. Missing,
    stale, or tuning-seed validation prevents --apply altogether.
    """
    from .power_balance import TRAIN_SEEDS
    evidence = []
    for fit in fits:
        identifier = fit["target"]["id"]
        path = work / "validation-results" / (identifier + ".json")
        if not path.exists():
            raise ValueError("Missing independent measurement: " + identifier)
        measured = json.loads(path.read_text(encoding="utf-8"))
        if (measured.get("protocol") != fit.get("protocol")
                or measured.get("measurement_identity") != fit.get("measurement_identity")
                or measured.get("row") != fit["row"]
                or measured.get("target", {}).get("id") != identifier
                or measured.get("refinement_identity") != fit.get("refinement_identity")
                or measured.get("round_identity") != fit.get("round_identity")):
            raise ValueError("Stale independent measurement: " + identifier)
        if measured.get("stage") != "INDEPENDENT_HOST_VALIDATION":
            raise ValueError("Not independent host validation: " + identifier)
        development = set(fit.get("development_seeds", TRAIN_SEEDS))
        packages = measured.get("packages", {})
        selected = fit.get("selected")
        if selected != measured.get("selected") or not {"solo", selected}.issubset(packages):
            raise ValueError("Validation reselected/missed a package: " + identifier)
        seeds = None
        for package in dict.fromkeys(("solo", selected)):
            pairs = packages[package].get("pairs", [])
            expected_contexts = 3 if fit["target"].get("slot") == "WEAPON" else 6
            if len(pairs) != expected_contexts or len({p.get("context") for p in pairs}) != expected_contexts:
                raise ValueError("Missing/duplicate validation contexts: " + identifier)
            for pair in pairs:
                left = pair["treatment"]["seeds"]
                right = pair["control"]["seeds"]
                if left != right or len(left) < 20 or len(left) != len(set(left)) or development.intersection(left):
                    raise ValueError("Invalid independent seed partition: " + identifier)
                if seeds is not None and seeds != left:
                    raise ValueError("Inconsistent validation seeds: " + identifier)
                seeds = left
        if not seeds or measured.get("score") is None or measured.get("score_ci95") is None:
            raise ValueError("Insufficient measured evidence: " + identifier)
        evidence.append({"id": identifier, "standalone": measured.get("standalone"),
                         "high": measured.get("high"), "selected": measured.get("selected"),
                         "score": measured["score"], "target": fit["combat_target"],
                         "score_ci95": measured["score_ci95"], "seed_blocks": len(seeds),
                         "provisional": measured.get("provisional", True),
                         "maker_verified": measured.get("maker_verified", False),
                         "validation_sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    return evidence


def publish(root, work, apply=False, identifiers=None, review_evidence=False):
    from .power_balance_measure import PROTOCOL
    paths = sorted((work / "fit-results").glob("*.json"))
    fits = [json.loads(path.read_text(encoding="utf-8")) for path in paths]
    if identifiers is not None:
        wanted = set(identifiers)
        fits = [f for f in fits if f["target"]["id"] in wanted]
        if not wanted or len(fits) != len(wanted):
            raise ValueError("Missing/duplicate explicitly selected fit result")
    elif len(fits) != 228 or len({f["target"]["id"] for f in fits}) != 228:
        raise ValueError("Exactly 228 fit results are required unless --ids explicitly scopes a partial edit")
    if any(f.get("protocol") != PROTOCOL for f in fits): raise ValueError("Mixed/stale fit protocols")
    if len({f["measurement_identity"] for f in fits}) != 1: raise ValueError("Mixed measurement identities")
    evidence = verify_publication_evidence(work, fits) if apply or review_evidence else []
    catalog = Path("RootDesk/MyDesk/Data/Catalogs")
    edits = []
    for relative, kind in ((catalog / "EquipmentCatalogData.csv", "equipment"),
                           (catalog / "UniqueSkillEvolutionData.csv", "unique"),
                           (Path("master/monster_skills.json"), "slot")):
        if not any(f["target"]["kind"] == kind for f in fits):
            continue
        raw = (root / relative).read_bytes()
        new, changes = merge_master(raw, fits) if kind == "slot" else merge_csv(raw, fits, kind)
        edits.append((relative, raw, new, changes))
    receipt = {"applied": apply, "protocol": PROTOCOL, "measurement_identity": fits[0]["measurement_identity"],
               "scope": "ALL_TARGETS" if identifiers is None else "EXPLICIT_PARTIAL_TARGETS",
               "target_ids": [f["target"]["id"] for f in fits], "independent_evidence": evidence,
               "growth_goal_verified": False,
               "files": [{"path": str(rel), "before_sha256": hashlib.sha256(old).hexdigest(),
                          "after_sha256": hashlib.sha256(new).hexdigest(), "changes": changes}
                         for rel, old, new, changes in edits]}
    folder = "publication" if apply else "publication-preview"
    if identifiers is not None:
        scope_hash = hashlib.sha256("\n".join(sorted(identifiers)).encode()).hexdigest()[:12]
        folder += "-partial-" + scope_hash
    destination = work / folder
    # A resumed or later release of the same target set must not erase the first
    # receipt. Keep each attempt's before-bytes and delta paired with its receipt.
    if apply and (destination / "receipt.json").exists():
        signature = hashlib.sha256(json.dumps(receipt, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]
        destination = work / (folder + "-attempt-" + signature)
        previous_receipt = destination / "receipt.json"
        if previous_receipt.exists():
            previous = json.loads(previous_receipt.read_text(encoding="utf-8"))
            if previous != receipt:
                raise ValueError("Publication receipt identity collision")
            for relative, _, new, _ in edits:
                if (root / relative).read_bytes() != new:
                    raise ValueError("Published file no longer matches this attempt: " + str(relative))
            return previous
    destination.mkdir(parents=True, exist_ok=True)
    for relative, raw, new, _ in edits:
        preview = destination / relative
        preview.parent.mkdir(parents=True, exist_ok=True)
        preview.write_bytes(new)
        before = destination / (relative.as_posix().replace("/", "__") + ".before")
        if not before.exists(): before.write_bytes(raw)
    if apply:
        # Verify all observed versions before the first write. Windows same-file
        # replace is atomic; a concurrent edit causes an explicit conflict.
        for relative, raw, _, _ in edits:
            if (root / relative).read_bytes() != raw: raise ValueError("Concurrent file changed: " + str(relative))
        for relative, raw, new, _ in edits:
            if new == raw: continue
            if (root / relative).read_bytes() != raw: raise ValueError("Concurrent file changed: " + str(relative))
            handle, temporary = tempfile.mkstemp(prefix="atomic-balance-", dir=destination)
            with os.fdopen(handle, "wb") as stream:
                stream.write(new)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, root / relative)
    (destination / "receipt.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2), encoding="utf-8")
    return receipt


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[3])
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--ids", nargs="+", help="Explicitly scope a partial, independently measured numeric edit")
    parser.add_argument("--show-changes", action="store_true", help="Print exact numeric changes from the publication receipt")
    parser.add_argument("--show-evidence", action="store_true", help="Validate and print the selected independent measurements even for a preview")
    args = parser.parse_args()
    if args.work.resolve().is_relative_to(args.root.resolve()): raise SystemExit("Work must be outside the project")
    receipt = publish(args.root, args.work, args.apply, args.ids, args.show_evidence)
    print(json.dumps({"applied": receipt["applied"], "scope": receipt["scope"],
                     "growth_goal_verified": receipt["growth_goal_verified"],
                     **({"independent_evidence": receipt["independent_evidence"]} if args.show_evidence else {}),
                     "files": [{"path": f["path"], "changed_cells": len(f["changes"]),
                                **({"changes": f["changes"]} if args.show_changes else {})}
                    for f in receipt["files"]]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
