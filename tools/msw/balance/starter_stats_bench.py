"""Compare the fixed 32-point starters with their previous 42-point bases.

Uses the authored account bootstrap, equipment, character snapshots, encounters,
and combat tick loop. Only the baseline's six basic stats are replaced in memory.
No player storage or game data files are written.
"""
import argparse
import copy
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools/msw/probes"))
from credit_connected_bootstrap_probe import bootstrap_case, load_once
from tools.msw.balance.dungeon_combat_bench import DungeonBenchHost, run_bench, STAT_KEYS

LEGACY = {"char-guardian": (10, 5, 4, 10, 7, 6),
          "char-scout": (5, 10, 4, 6, 11, 6), "char-mage": (4, 5, 11, 6, 9, 7)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, default=24)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    if args.seeds < 1:
        parser.error("--seeds must be positive")
    account = load_once(bootstrap_case())
    assert account["requestReady"], account["terminalReason"]
    characters = json.loads(account["_logical"]["Characters"])["characters"]
    inventory = json.loads(account["_logical"]["Inventory"])
    host = DungeonBenchHost(ROOT)
    dungeons = [d for d in host.dungeons() if d["dungeon_id"] in ("DUN_LOW_FOREST", "DUN_LOW_SNOW")]
    assert len(dungeons) == 2
    report = {"seeds": args.seeds, "chain": 4, "states": [], "limitations": [
        "One fresh account personality seed; Lv1, initial equipment and unique skills, no slot skills.",
        "Isolated battles begin at full HP; chains carry HP without WAIT/REST or theme actions.",
        "Boss run-environment tier empowerment is absent; these are encounter wins, not whole-run clear rates."]}
    for label in ("previous_42", "fixed_32"):
        squad = []
        for original in characters:
            char = copy.deepcopy(original)
            cid = char["characterId"]
            if label == "previous_42":
                char["stats"] = dict(zip(STAT_KEYS, LEGACY[cid]))
                char["ability"] = 42
            else:
                assert char["ability"] == sum(char["stats"].values()) == 32
            gear = {slot: inventory["items"][iid]["templateId"]
                    for slot, iid in inventory["equippedByCharacter"][cid].items()
                    if slot in ("weapon", "armor", "accessory") and iid}
            squad.append(host.member({"character": char, "equipment": gear}, cid))
        state = {"id": label, "party_power": sum(m["power"] for m in squad),
                 "members": [{k: m.get(k) for k in ("characterId", "stats", "maxHp", "attack", "magic", "power")}
                             for m in squad],
                 "rows": run_bench(host, squad, dungeons, seeds=args.seeds, chain=4)}
        report["states"].append(state)
        print(json.dumps(state, ensure_ascii=True), flush=True)
    host.verify()
    Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
