"""Stat-point combat value probe (PvE attrition + PvP head-to-head). Run with --help.

Answers "is STAT_POINT:ANY = 10 for every stat right?" with the authored combat code:

- PvE: for each dungeon grade a natural growth squad close to the recommended power is
  built with the monster-balance growth path (AttritionHost). One member at a time gets
  +D of one stat; the squad then runs consecutive NORMAL encounters without recovery
  (the same attrition standard the monster balance uses) and progress is measured as
  cleared fights + fraction of the losing fight's monster HP removed. Every variant uses
  the same encounter and battle seeds as the baseline (paired comparison).
- Yardsticks: the same member's weapon/armor one level lower, whose display delta is
  known, converts the metric delta to "display power equivalent per stat point".
- PvP: 1v1 mirror duels where only the stat allocation differs at equal stat total.

Characters come from the authored BuildStarterRoster with personality removed so the
measurement isolates stats. Nothing is written to game data.
"""
from __future__ import annotations

import argparse
import copy
import json
import math
import statistics as st
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from .monster_attrition_balance import AttritionHost
from .monster_calibration import battle, cached_encounter, party_for, FULL_HP_BP

ROOT = Path(__file__).resolve().parents[3]
STATS = ("str", "agi", "int", "vit", "sense", "luck")
# sense/luck have no combat path in NORMAL fights (measured exactly 0); probe them with --stats.
PROBE_STATS = ("str", "int", "vit", "agi")
DEFAULT_DUNGEONS = ("DUN_LOW_LAVA", "DUN_MID_LAVA", "DUN_UP_LAVA", "DUN_TOP_LAVA")


def weapon_family(stats):
    # Recruit weapon rule (TestingFixtureRunnerLogic): str >= int -> sword, otherwise staff.
    # The calibration growth path instead takes the first physical template id per level (a bow).
    return "wp_sword_" if stats["str"] >= stats["int"] else "wp_staff_"


def starter_initial(host) -> dict:
    roster = host.plain(host.call("CharacterDataSupportLogic", "BuildStarterRoster", "analysis"))
    if not roster or not roster.get("ok"):
        raise RuntimeError("BuildStarterRoster failed")
    chars = []
    for char in roster["characters"]:
        char = dict(char)
        char["personalityTag"] = ""
        # AttritionHost keys unique evolution by family (unique_v2_<family>); the roster stores stage 1.
        char["uniqueSkillId"] = char["uniqueSkillId"].rsplit("_s", 1)[0]
        chars.append(char)
    return {"characters": {"characters": chars}}


class ProbeHost(AttritionHost):
    """AttritionHost whose member() applies controlled per-character modifications."""

    def __init__(self, root, overrides=None):
        from .dungeon_combat_bench import DungeonBenchHost
        bootstrap = DungeonBenchHost(Path(root))
        super().__init__(Path(root), starter_initial(bootstrap))
        # In-memory candidate cells ({dataset: {key: {column: value}}}); Lua catalogs load lazily after this.
        self.cell_overrides = overrides or {}
        self.datasets = {}
        self.mods: dict[str, dict] = {}

    def weapon(self, family, level):
        pool = [r for r in self.equipment if r["slot"] == "WEAPON" and r["dropEnabled"] == "true"
                and r["templateId"].startswith(family) and int(r["level"]) == level]
        return sorted(pool, key=lambda r: r["templateId"])[0]["templateId"]

    def member(self, build, character_id):
        mod = self.mods.get(character_id) or {}
        build = copy.deepcopy(build)
        level = next(int(r["level"]) for r in self.equipment if r["templateId"] == build["equipment"]["weapon"])
        if mod.get("swap"):
            # Same character as the other weapon family: exchange str and int values.
            stats = build["character"]["stats"]
            stats["str"], stats["int"] = stats["int"], stats["str"]
        # Weapon family follows the stats before +D probes so a probe never swaps the weapon.
        family = weapon_family(build["character"]["stats"])
        if mod.get("family"):
            # Forced family: the main stat follows it (bow/sword use str, staff uses int).
            stats = build["character"]["stats"]
            wants_int = mod["family"] == "wp_staff_"
            if (stats["int"] > stats["str"]) != wants_int and stats["int"] != stats["str"]:
                stats["str"], stats["int"] = stats["int"], stats["str"]
            family = mod["family"]
        build["equipment"]["weapon"] = self.weapon(family, level)
        if mod:
            stats = build["character"]["stats"]
            for key, delta in (mod.get("stats") or {}).items():
                stats[key] = max(1, stats[key] + delta)
            # Base stats can exceed the 25 cap only in this analysis; ability/potential follow.
            total = sum(stats.values())
            build["character"]["ability"] = total
            build["character"]["potential"] = max(int(build["character"].get("potential", 0)), total)
            for slot, level in (mod.get("gear") or {}).items():
                magic = build["character"].get("attackType") == "MAGICAL"
                build["equipment"][slot] = (self.weapon(family, level) if slot == "weapon"
                                            else self.gear_item(slot, level, magic))
        return super().member(build, character_id)

    def build_squad(self, state, mods=None):
        self.mods = mods or {}
        try:
            return self.squad(state, seed=17)
        finally:
            self.mods = {}


def attrition_progress(host, squad, dungeon_id, seeds, cap):
    """Per seed: cleared NORMAL fights (HP carried, no recovery) + monster HP fraction removed in the losing fight."""
    values = []
    for seed in seeds:
        hp = {m["characterId"]: FULL_HP_BP for m in squad}
        progress = 0.0
        for step in range(cap):
            alive = [dict(m, currentHpBp=hp[m["characterId"]]) for m in squad if hp[m["characterId"]] > 0]
            if not alive:
                break
            enc = cached_encounter(host, dungeon_id, "NORMAL", 7919 * seed + 131 * step + 17)
            result = battle(host, alive, enc, 104729 * seed + 31 * step + 11)
            for cid, s in result["members"].items():
                hp[cid] = int(FULL_HP_BP * s["hp"] / max(1, s["maxHp"]))
            if result["winner"] != "PARTY":
                left = sum(m["hp"] for m in result["monsters"])
                total = sum(m["maxHp"] for m in result["monsters"])
                progress += 1 - left / max(1, total)
                break
            progress += 1
        values.append(progress)
    return values


def boss_damage(host, squad, dungeon_id, seeds):
    """Single full-HP attempt against the grade boss encounter: fraction of total monster HP removed (1 = win)."""
    values = []
    for seed in seeds:
        enc = cached_encounter(host, dungeon_id, "BOSS", 7919 * seed + 13)
        result = battle(host, [dict(m, currentHpBp=FULL_HP_BP) for m in squad], enc, 104729 * seed + 7)
        if result["winner"] == "PARTY":
            values.append(1.0)
            continue
        left = sum(m["hp"] for m in result["monsters"])
        total = sum(m["maxHp"] for m in result["monsters"])
        values.append(1 - left / max(1, total))
    return values


_HOST = {}


def _init(root, overrides=None):
    _HOST["host"] = ProbeHost(root, overrides)


def _measure(task):
    host = _HOST["host"]
    squad = host.build_squad(task["state"], task["mods"])
    seeds = list(range(task["seed_start"], task["seed_start"] + task["seeds"]))
    out = {"id": task["id"], "dungeon": task["dungeon"],
           "power": [int(m["power"]) for m in squad],
           "member": {m["characterId"]: {k: m.get(k) for k in ("maxHp", "attack", "magic", "power")}
                      | {"stats": m.get("stats")} for m in squad}}
    out["attrition"] = attrition_progress(host, squad, task["dungeon"], seeds, task["cap"])
    if task.get("boss"):
        out["boss"] = boss_damage(host, squad, task["dungeon"], seeds)
    return out


def paired(base, variant):
    diffs = [v - b for b, v in zip(base, variant)]
    mean = st.mean(diffs)
    se = st.stdev(diffs) / math.sqrt(len(diffs)) if len(diffs) > 1 else 0.0
    return mean, se


def plan_pve(host, dungeons, delta, seeds, cap, boss, stats=PROBE_STATS, yard_steps=1):
    tasks, contexts = [], []
    for dungeon_id in dungeons:
        d = host.dungeon_rows[dungeon_id]
        grade = dungeon_id.split("_")[1]
        state, power = party_for(host, grade, d["recommended_power"])
        squad = host.build_squad(state)
        chars = [m["characterId"] for m in squad]
        ctx = {"dungeon": dungeon_id, "recommended": d["recommended_power"], "party_power": power,
               "state": state, "members": {m["characterId"]: {"stats": m["stats"], "power": m["power"],
                                                             "breakdown": m["matchingPowerBreakdown"],
                                                             "maxHp": m["maxHp"], "attack": m["attack"],
                                                             "magic": m["magic"]} for m in squad}}
        contexts.append(ctx)
        common = {"dungeon": dungeon_id, "state": state, "seeds": seeds, "seed_start": 1, "cap": cap, "boss": boss}
        tasks.append(common | {"id": f"{dungeon_id}|base", "mods": {}})
        for cid in chars:
            member = next(m for m in squad if m["characterId"] == cid)
            main = "int" if member["stats"]["int"] > member["stats"]["str"] else "str"
            for stat in stats:
                # "main" is the weapon's offense stat; the off stat is skipped (no combat path).
                stat = main if stat == "main" else stat
                tasks.append(common | {"id": f"{dungeon_id}|{cid}|{stat}", "mods": {cid: {"stats": {stat: delta}}}})
            gear = (state.get("gear_by_char") or {}).get(cid) or {s: state["gear"] for s in ("weapon", "armor", "accessory")}
            for slot in ("weapon", "armor", "accessory"):
                level = gear[slot]
                lower = max(1, level - yard_steps)
                if lower < level:
                    tasks.append(common | {"id": f"{dungeon_id}|{cid}|{slot}-{level - lower}",
                                           "mods": {cid: {"gear": {slot: lower}}},
                                           "yard": {"slot": slot, "from": level, "to": lower}})
    return contexts, tasks


def plan_parity(host, dungeons, seeds, cap, boss):
    """Each member once as the other weapon family (str<->int swapped) against the unchanged squad."""
    contexts, tasks = [], []
    for dungeon_id in dungeons:
        d = host.dungeon_rows[dungeon_id]
        state, power = party_for(host, dungeon_id.split("_")[1], d["recommended_power"])
        squad = host.build_squad(state)
        contexts.append({"dungeon": dungeon_id, "recommended": d["recommended_power"], "party_power": power,
                         "state": state, "members": {m["characterId"]: {"stats": m["stats"], "power": m["power"],
                         "maxHp": m["maxHp"], "attack": m["attack"], "magic": m["magic"]} for m in squad}})
        common = {"dungeon": dungeon_id, "state": state, "seeds": seeds, "seed_start": 1, "cap": cap, "boss": boss}
        tasks.append(common | {"id": f"{dungeon_id}|base", "mods": {}})
        for m in squad:
            tasks.append(common | {"id": f"{dungeon_id}|{m['characterId']}|swap", "mods": {m["characterId"]: {"swap": True}}})
    return contexts, tasks


FAMILIES = {"sword": "wp_sword_", "staff": "wp_staff_", "bow": "wp_bow_"}


def plan_weapons(host, dungeons, seeds, cap, boss):
    """Each member as sword, staff and bow (main stat follows the weapon), rest of the squad unchanged."""
    contexts, tasks = [], []
    for dungeon_id in dungeons:
        d = host.dungeon_rows[dungeon_id]
        state, power = party_for(host, dungeon_id.split("_")[1], d["recommended_power"])
        squad = host.build_squad(state)
        contexts.append({"dungeon": dungeon_id, "recommended": d["recommended_power"], "party_power": power,
                         "members": [m["characterId"] for m in squad]})
        common = {"dungeon": dungeon_id, "state": state, "seeds": seeds, "seed_start": 1, "cap": cap, "boss": boss}
        for m in squad:
            for name, family in FAMILIES.items():
                tasks.append(common | {"id": f"{dungeon_id}|{m['characterId']}|{name}",
                                       "mods": {m["characterId"]: {"family": family}}})
    return contexts, tasks


def summarize_weapons(contexts, results):
    by_id = {r["id"]: r for r in results}
    rows = []
    for ctx in contexts:
        for cid in ctx["members"]:
            sword = by_id[f"{ctx['dungeon']}|{cid}|sword"]
            row = {"dungeon": ctx["dungeon"], "character": cid, "sword": st.mean(sword["attrition"])}
            for name in ("staff", "bow"):
                diff, se = paired(sword["attrition"], by_id[f"{ctx['dungeon']}|{cid}|{name}"]["attrition"])
                row[f"{name}_minus_sword"], row[f"{name}_se"] = diff, se
            rows.append(row)
    return rows


def summarize_parity(contexts, results):
    by_id = {r["id"]: r for r in results}
    rows = []
    for ctx in contexts:
        did = ctx["dungeon"]
        base = by_id[f"{did}|base"]
        ctx["base_attrition"] = st.mean(base["attrition"])
        if "boss" in base:
            ctx["base_boss"] = st.mean(base["boss"])
        for cid, m in ctx["members"].items():
            r = by_id[f"{did}|{cid}|swap"]
            magic_now = m["stats"]["int"] > m["stats"]["str"]
            diff, se = paired(base["attrition"], r["attrition"])
            row = {"dungeon": did, "character": cid, "base_weapon": "staff" if magic_now else "sword",
                   "swap_minus_base": diff, "se": se, "swap_member": r["member"][cid]}
            if "boss" in base:
                row["boss_swap_minus_base"], row["boss_se"] = paired(base["boss"], r["boss"])
            # Positive = staff version is stronger for this member.
            row["staff_minus_sword"] = -diff if magic_now else diff
            rows.append(row)
    return rows


def display_score(host, slot, level):
    if level < 1:
        return 0
    return int(host.call("SkillGrowthRuleCatalogLogic", "GetPowerScore", f"EQUIPMENT_{slot.upper()}_LEVEL", str(level)))


def summarize_pve(host, contexts, tasks, results, delta, stat_score):
    by_id = {r["id"]: r for r in results}
    summary = []
    for ctx in contexts:
        did = ctx["dungeon"]
        base = by_id[f"{did}|base"]
        ctx["base_attrition"] = st.mean(base["attrition"])
        if "boss" in base:
            ctx["base_boss"] = st.mean(base["boss"])
        for cid in ctx["members"]:
            row = {"dungeon": did, "character": cid, "stats": {}, "yard": {}}
            for t in tasks:
                if not t["id"].startswith(f"{did}|{cid}|") or "yard" not in t:
                    continue
                y = t["yard"]
                m, se = paired(by_id[t["id"]]["attrition"], base["attrition"])  # base - lower gear
                display = display_score(host, y["slot"], y["from"]) - display_score(host, y["slot"], y["to"])
                row["yard"][y["slot"]] = {"from": y["from"], "to": y["to"], "metric": m, "se": se, "display": display,
                                          "per_display": m / display if display else None}
            for stat in STATS:
                if f"{did}|{cid}|{stat}" not in by_id:
                    continue
                r = by_id[f"{did}|{cid}|{stat}"]
                m, se = paired(base["attrition"], r["attrition"])
                entry = {"metric_per_point": m / delta, "se_per_point": se / delta}
                if "boss" in base:
                    bm, bse = paired(base["boss"], r["boss"])
                    entry["boss_per_point"] = bm / delta
                    entry["boss_se_per_point"] = bse / delta
                for slot, y in row["yard"].items():
                    if y["per_display"] and y["metric"] > 2 * y["se"]:
                        entry[f"display_eq_{slot}"] = entry["metric_per_point"] / y["per_display"]
                row["stats"][stat] = entry
            summary.append(row)
    return summary


# ---- PvP head-to-head -------------------------------------------------------------------------
def pvp_tasks(styles, stat_levels, shifts, seeds):
    tasks = []
    for style in styles:
        main = "str" if style == "physical" else "int"
        for level in stat_levels:
            for shift in shifts:
                tasks.append({"style": style, "level": level, "a": {main: shift, "vit": -shift},
                              "b": {}, "seeds": seeds, "label": f"{main}+{shift}/vit-{shift}"})
                tasks.append({"style": style, "level": level, "a": {"vit": shift, main: -shift},
                              "b": {}, "seeds": seeds, "label": f"vit+{shift}/{main}-{shift}"})
    return tasks


def _pvp(task):
    from .power_host import PowerHost
    from .power_simulator import base_build
    host = _HOST.get("pvp")
    if host is None:
        host = _HOST["pvp"] = PowerHost(ROOT)
    def snap(change):
        build = base_build(task["style"], task["level"])
        for k, v in change.items():
            build["character"]["stats"][k] += v
        return host.snapshot(build)
    a, b = snap(task["a"]), snap(task["b"])
    host.lua.globals().powerBackground = host.table(b)
    scores = []
    for seed in range(1, task["seeds"] + 1):
        r1 = host.duel(a, b, seed, 1)
        r2 = host.duel(b, a, seed, 1)
        scores.append((r1["score"] + (1 - r2["score"])) / 2)
    return task | {"score": st.mean(scores), "se": st.stdev(scores) / math.sqrt(len(scores)),
                   "a_snapshot": {k: a.get(k) for k in ("maxHp", "attack", "magic", "power")},
                   "b_snapshot": {k: b.get(k) for k in ("maxHp", "attack", "magic", "power")}}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", required=True)
    parser.add_argument("--dungeons", default=",".join(DEFAULT_DUNGEONS))
    parser.add_argument("--delta", type=int, default=5)
    parser.add_argument("--seeds", type=int, default=48)
    parser.add_argument("--cap", type=int, default=10)
    parser.add_argument("--boss", action="store_true")
    parser.add_argument("--stats", default=",".join(PROBE_STATS))
    parser.add_argument("--yard-steps", type=int, default=1, help="equipment levels removed for the yardstick")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--skip-pvp", action="store_true")
    parser.add_argument("--parity", action="store_true", help="staff vs sword version of each member")
    parser.add_argument("--weapons", action="store_true", help="each member as sword, staff and bow")
    parser.add_argument("--overrides", default="", help="JSON {dataset: {key: {column: value}}} in-memory cells")
    parser.add_argument("--pvp-seeds", type=int, default=60)
    args = parser.parse_args(argv)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    overrides = json.loads(args.overrides) if args.overrides else None
    host = ProbeHost(ROOT, overrides)
    stat_score = int(host.call("SkillGrowthRuleCatalogLogic", "GetPowerScore", "STAT_POINT", "ANY"))
    dungeons = [d for d in args.dungeons.split(",") if d]
    if args.weapons:
        contexts, tasks = plan_weapons(host, dungeons, args.seeds, args.cap, args.boss)
    elif args.parity:
        contexts, tasks = plan_parity(host, dungeons, args.seeds, args.cap, args.boss)
    else:
        contexts, tasks = plan_pve(host, dungeons, args.delta, args.seeds, args.cap, args.boss,
                                   tuple(x for x in args.stats.split(",") if x), args.yard_steps)
    print(f"PvE tasks {len(tasks)}", flush=True)
    results = []
    with ProcessPoolExecutor(args.workers, initializer=_init, initargs=(str(ROOT), overrides)) as pool:
        for i, r in enumerate(pool.map(_measure, tasks)):
            results.append(r)
            if i % 10 == 0:
                print(f"  {i+1}/{len(tasks)} {time.monotonic()-started:.0f}s", flush=True)
        if args.weapons:
            rows = summarize_weapons(contexts, results)
            (out / "weapons.json").write_text(json.dumps({"overrides": overrides or {}, "seeds": args.seeds,
                "contexts": contexts, "rows": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
            for row in rows:
                print(f"{row['dungeon'][4:]:<10} {row['character'][5:]:<9} sword={row['sword']:.2f} "
                      f"staff-sword={row['staff_minus_sword']:+.2f}±{row['staff_se']:.2f} "
                      f"bow-sword={row['bow_minus_sword']:+.2f}±{row['bow_se']:.2f}")
            return 0
        if args.parity:
            parity = summarize_parity(contexts, results)
            report = {"overrides": overrides or {}, "seeds": args.seeds, "contexts": contexts, "parity": parity,
                      "elapsed_sec": round(time.monotonic() - started)}
            (out / "parity.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
            for ctx in contexts:
                print(f"== {ctx['dungeon']} base attrition {ctx['base_attrition']:.2f} boss {ctx.get('base_boss', float('nan')):.2f}")
                for row in parity:
                    if row["dungeon"] == ctx["dungeon"]:
                        sm = row["swap_member"]
                        print(f"   {row['character']:<14} now {row['base_weapon']:<5} staff-sword={row['staff_minus_sword']:+.3f}±{row['se']:.3f}"
                              + (f" boss {row['boss_swap_minus_base']:+.3f}" if 'boss_swap_minus_base' in row else "")
                              + f"  swapped hp={sm['maxHp']} atk={sm['attack']} mag={sm['magic']}")
            return 0
        summary = summarize_pve(host, contexts, tasks, results, args.delta, stat_score)
        pvp = []
        if not args.skip_pvp:
            ptasks = pvp_tasks(("physical", "magic"), (10, 15, 20), (3, 6), args.pvp_seeds)
            print(f"PvP tasks {len(ptasks)}", flush=True)
            pvp = list(pool.map(_pvp, ptasks))
    report = {"stat_score": stat_score, "delta": args.delta, "seeds": args.seeds, "cap": args.cap,
              "contexts": contexts, "pve": summary, "pvp": pvp, "elapsed_sec": round(time.monotonic() - started)}
    (out / "stat_probe.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "raw.json").write_text(json.dumps(results, ensure_ascii=False), encoding="utf-8")
    print_report(report)
    return 0


def print_report(report):
    for ctx in report["contexts"]:
        did = ctx["dungeon"]
        print(f"\n== {did} rec={ctx['recommended']} party={ctx['party_power']:.0f} "
              f"attrition={ctx.get('base_attrition', 0):.2f} boss={ctx.get('base_boss', float('nan')):.2f}")
        for cid, m in ctx["members"].items():
            print(f"   {cid:<14} power={m['power']} hp={m['maxHp']} atk={m['attack']} mag={m['magic']} stats={m['stats']}")
        for row in report["pve"]:
            if row["dungeon"] != did:
                continue
            yard = " ".join(f"{s}{y['from']}->{y['to']}: {y['metric']:+.3f}±{y['se']:.3f} (disp {y['display']})"
                            for s, y in row["yard"].items())
            print(f"  {row['character']:<14} {yard}")
            for stat, e in row["stats"].items():
                eq = " ".join(f"eq_{k[11:]}={v:.1f}" for k, v in e.items() if k.startswith("display_eq_"))
                boss = f" boss={e['boss_per_point']:+.4f}" if "boss_per_point" in e else ""
                print(f"     {stat:<6} {e['metric_per_point']:+.4f}±{e['se_per_point']:.4f}/pt{boss} {eq}")
    for p in report["pvp"]:
        print(f"PvP {p['style']:<8} base{p['level']:>3} {p['label']:<16} score={p['score']:.3f}±{p['se']:.3f} "
              f"A={p['a_snapshot']} B={p['b_snapshot']}")


if __name__ == "__main__":
    raise SystemExit(main())
