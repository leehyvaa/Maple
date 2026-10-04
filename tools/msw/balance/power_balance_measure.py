"""Paired actual win-score changes against a fixed, authored opponent population.

No root inversion, monotonicity assumption, extrapolation or displayed power is
used. A win is one, a draw one half, a loss zero; contributions use percentage
points. Health, saturation and the complete opponent profile remain diagnostic.
"""
from __future__ import annotations

import hashlib
import json
import random
import sqlite3
import statistics as st
from pathlib import Path

from .power_calibration_host import CalibrationHost
from .power_sampling import Designer
from .power_simulator import STATS, base_build

OPPONENT_FACTORS = (.25, .5, .75, 1., 1.35, 1.8)
CONTEXTS = tuple((style, budget) for style in ("physical", "magic") for budget in (10, 20, 30))
PROTOCOL = "paired-win-population-v3"


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":")).encode()).hexdigest()


def stripped_build(style, budget):
    b = base_build(style, budget)
    b["equipment"]["weapon"] = "wp_sword_1302009" if style == "physical" else "wp_staff_1382019"
    return b


def effective_parameters(row):
    """Read authored V2 combat metadata without falling back to stale fields."""
    parameters = json.loads(row["parametersJson"])
    return {**parameters, **parameters.get("v2", {})}


def has_status(parameters, status):
    """Find a legacy status or an authored, possibly nested V2 operation."""
    if parameters.get("status") == status:
        return True
    def visit(value):
        if isinstance(value, list):
            return any(visit(child) for child in value)
        if not isinstance(value, dict):
            return False
        if value.get("op") == "CONTROL" and value.get("kind") == status:
            return True
        if status == "SLOW" and value.get("op") == "STAT" and value.get("field") == "moveSpeed" and value.get("bp", 0) < 0:
            return True
        return any(visit(child) for child in value.values() if isinstance(child, (list, dict)))
    return visit(parameters.get("ops", []))


class CapacityMeter:
    def __init__(self, source, work):
        self.source = Path(source)
        self.host = CalibrationHost(self.source)
        self.work = Path(work)
        self.work.mkdir(parents=True, exist_ok=True)
        # The actual mLua source identity is part of every cache key. Catalog
        # treatments are already completely represented in frozen snapshots.
        scripts = {p.relative_to(self.source).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                   for p in sorted((self.source / "RootDesk/MyDesk").rglob("*.mlua"))}
        for name in ("power_host.py", "power_calibration_host.py", "power_balance_measure.py"):
            scripts["evaluation/" + name] = hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
        self.source_id = digest(scripts)
        self.db = sqlite3.connect(self.work / "combat-cache.sqlite3", timeout=120)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=NORMAL")
        self.db.execute("CREATE TABLE IF NOT EXISTS battles (id TEXT PRIMARY KEY, result TEXT NOT NULL)")
        self.db.commit()
        self.new_battles = 0
        self.reused_battles = 0
        self.refs = {}
        self.companions = {}
        self.curves = {}
        self.threats = {}
        self.prepared = {}
        self.reference_specs = {}
        designer = Designer(self.host, {"design_seed": 20260927})
        skills = [(r, effective_parameters(r)) for r in designer.skills
                  if r["kind"] == "ACTIVE" and r["grade"] in ("COMMON", "RARE", "EPIC")]

        def threat_build(style, budget, element=""):
            damage_type = "PHYSICAL" if style == "physical" else "MAGICAL"
            status = "STUN" if style == "physical" else "SLOW"
            candidates = [(r, p) for r, p in skills
                          if p.get("damageType") == damage_type and p.get("coefficientBp", 0) > 0]
            available = sorted(candidates, key=lambda pair: (
                budget == 20 and not has_status(pair[1], status),
                bool(element) and pair[1].get("element", "") != element,
                pair[0]["skillId"]))
            if not available: raise ValueError(f"Missing authored threat fixture: {style}/{budget}")
            for row, parameters in available:
                result = designer.place(stripped_build(style, budget), row["skillId"])
                if result is None:
                    continue
                if element and parameters.get("element", "") != element:
                    weapons = [r for r in self.host.rows("EquipmentCatalogData") if r["enabled"] == "true"
                               and r["slot"] == "WEAPON" and r["element"] == element.lower()]
                    if not weapons: raise ValueError("No authored elemental weapon threat: " + element)
                    weapon = min(weapons, key=lambda r: (r["damageType"] != style, int(r["level"]), r["templateId"]))
                    result["equipment"]["weapon"] = weapon["templateId"]
                return result, row["skillId"]
            raise ValueError("No legal authored threat fixture")

        for style, budget in CONTEXTS:
            context = f"{style}-{budget}"
            element = {10: "FIRE", 20: "ICE", 30: "WIND" if style == "physical" else "EARTH"}[budget]
            physical, physical_id = threat_build("physical", budget)
            magical, magic_id = threat_build("magic", budget, element)
            self.companions[context] = [self.host.freeze(b, omit_unique=True) for b in (physical, magical)]
            self.threats[context] = {"physical": physical_id, "magical": magic_id, "element": element,
                                    "magical_weapon": magical["equipment"]["weapon"]}
            enemy_style = ("magic" if style == "physical" else "physical") if budget == 20 else style
            self.refs[context] = []
            self.reference_specs[context] = []
            builds = []
            weakest = stripped_build(enemy_style, 1)
            weakest["equipment"] = {}
            builds.append(weakest)
            for index, factor in enumerate(OPPONENT_FACTORS):
                opponent = stripped_build(enemy_style, max(1, min(80, round(budget * factor))))
                level = 1 if index < 2 else 5 if index < 4 else 10
                opponent["equipment"]["weapon"] = designer.weapon_map[(enemy_style, level)]
                builds.append(opponent)
            strongest = stripped_build(enemy_style, 80)
            strongest["equipment"]["weapon"] = designer.weapon_map[(enemy_style, 10)]
            strongest = designer.place(strongest, physical_id if enemy_style == "physical" else magic_id)
            if strongest is None: raise ValueError("Strongest reference is not legal")
            builds.append(strongest)
            for index, opponent in enumerate(builds):
                snapshot = self.host.freeze(opponent, omit_unique=True)
                self.refs[context].append(snapshot)
                self.reference_specs[context].append({"index": index, "build": opponent,
                    "actual_stat_sum": sum(snapshot["stats"][s] for s in STATS), "fingerprint": digest(snapshot)})

    def close(self):
        self.db.commit()
        self.db.close()

    def prepare(self, value):
        key = digest(value)
        if key not in self.prepared:
            # Lupa's memory limit stays authoritative. Frozen inputs are reused
            # only after full-result/immutability equivalence tests.
            if len(self.prepared) > 700:
                self.prepared.clear()
                self.host.lua.gccollect()
            self.prepared[key] = self.host.table(value)
        return key, self.prepared[key]

    def battle(self, focal, reference, seed, mode, companions, side):
        key = digest([PROTOCOL, self.source_id, focal[0], reference[0], seed, mode, companions[0], side])
        stored = self.db.execute("SELECT result FROM battles WHERE id=?", (key,)).fetchone()
        if stored:
            self.reused_battles += 1
            return json.loads(stored[0])
        left, right = (focal[1], reference[1]) if side == 0 else (reference[1], focal[1])
        result = self.host.duel(left, right, seed, mode, companions[1])
        if self.host.errors:
            raise RuntimeError("Host logged errors: " + repr(self.host.errors[-4:]))
        teams = {team: [u for u in result["units"] if u["team"] == team] for team in ("PARTY", "MONSTER")}
        health = {team: sum(max(0, u["hp"]) for u in units) / max(1, sum(u["maxHp"] for u in units))
                  for team, units in teams.items()}
        sign = 1 if side == 0 else -1
        measured = {"margin": sign * (health["PARTY"] - health["MONSTER"]),
                    "win": result["score"] if side == 0 else 1 - result["score"],
                    "draw": bool(result["draw"]), "ticks": result["endTick"],
                    "casts": sum(u["casts"] for u in result["units"])}
        self.db.execute("INSERT OR IGNORE INTO battles VALUES (?, ?)", (key, json.dumps(measured)))
        # A transaction spans only one battle, not a whole job: multiple worker
        # processes must not hold SQLite's writer lock while simulating.
        self.db.commit()
        self.new_battles += 1
        return measured

    def curve(self, snapshot, context, seeds, mode=3, hint=None):
        key = digest([snapshot, context, seeds, mode])
        if key in self.curves:
            return self.curves[key]
        focal = self.prepare(snapshot)
        companions = self.prepare(self.companions[context])
        points = []
        for reference_snapshot in self.refs[context]:
            reference = self.prepare(reference_snapshot)
            blocks = []
            for seed in seeds:
                rows = [self.battle(focal, reference, seed, mode, companions, side)
                        for side in (0, 1)]
                blocks.append({k: st.mean(row[k] for row in rows) for k in ("margin", "win", "draw", "ticks", "casts")})
            points.append(blocks)
        win_rates = [st.mean(b["win"] for b in blocks) for blocks in points]
        seed_scores = [100 * st.mean(blocks[i]["win"] for blocks in points) for i in range(len(seeds))]
        result = {"win_score_pp": st.mean(seed_scores), "status": "FIXED_POPULATION_OBSERVED",
                  "opponent_count": len(points), "blocks": points,
                  "margins": [st.mean(b["margin"] for b in blocks) for blocks in points],
                  "win_rates": win_rates, "seed_scores_pp": seed_scores, "seeds": list(seeds),
                  "saturated_win_curve": all(p == 0 for p in win_rates) or all(p == 1 for p in win_rates),
                  "draw_rate": st.mean(b["draw"] for blocks in points for b in blocks),
                  "battle_observations": len(points) * len(seeds) * 2}
        self.curves[key] = result
        return result


def bootstrap_ci(values, draws=200, random_seed=827902):
    if len(values) < 20 or draws < 1:
        return None
    rng = random.Random(random_seed)
    samples = sorted(st.mean(rng.choices(values, k=len(values))) for _ in range(draws))
    return [samples[int((len(samples) - 1) * q)] for q in (.025, .975)]


def summarize_pairs(pairs, *, bootstrap=0, random_seed=827902):
    if not pairs: raise ValueError("No paired contexts")
    for p in pairs:
        if p["treatment"]["seeds"] != p["control"]["seeds"]:
            raise ValueError("Unpaired seed partitions")
    values = [p["treatment"]["win_score_pp"] - p["control"]["win_score_pp"] for p in pairs]
    n = len(pairs[0]["treatment"]["seeds"])
    seed_values = [st.mean(p["treatment"]["seed_scores_pp"][i] - p["control"]["seed_scores_pp"][i]
                           for p in pairs) for i in range(n)]
    return {"contribution": st.mean(values), "context_contributions": values,
            "seed_contributions": seed_values, "identified_contexts": len(values), "contexts": len(values),
            "ci95": bootstrap_ci(seed_values, bootstrap, random_seed),
            "bootstrap_identified_fraction": 1 if bootstrap else None,
            "saturated_contexts": sum(p["treatment"]["saturated_win_curve"] or p["control"]["saturated_win_curve"] for p in pairs)}
