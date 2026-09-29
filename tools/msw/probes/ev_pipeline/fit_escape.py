"""Summarize escape batches: exit causes, per-role battle counts/win rates, turns -> escape model inputs."""
import collections, json, statistics, sys
from pathlib import Path

for path in sys.argv[1:]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    rows = [r for r in data["rows"] if r.get("ok")]
    n = len(rows)
    esc = [r for r in rows if r["outcome"] == "SUCCESS"]
    exits = collections.Counter(f"{r['outcome']}/{r['exit']}" for r in rows)
    battles = collections.Counter()
    for r in rows:
        for k, v in (r.get("battles") or {}).items():
            battles[k] += v
    roles = {}
    for role in ("NORMAL", "ELITE", "BOSS", "RIVAL"):
        won = battles.get(role + ":PARTY", 0)
        lost = sum(v for k, v in battles.items() if k.startswith(role + ":") and not k.endswith(":PARTY"))
        if won + lost:
            roles[role] = {"per_run": round((won + lost) / n, 2), "win": round(won / (won + lost), 3)}
    # A run with zero battles that still failed is a pure navigation/supply failure.
    nav_fail = sum(1 for r in rows if r["outcome"] != "SUCCESS" and not r.get("battles"))
    turns_s = [r["turns"] for r in esc]
    turns_f = [r["turns"] for r in rows if r["outcome"] != "SUCCESS"]
    print(Path(path).name, json.dumps({
        "n": n, "escape": round(len(esc) / max(1, n), 3), "exits": exits, "battle_kinds": battles,
        "roles": roles, "nav_fail_no_battle": nav_fail,
        "turns_escape_median": statistics.median(turns_s) if turns_s else None,
        "turns_fail_median": statistics.median(turns_f) if turns_f else None,
        "kills_mean": round(statistics.mean(r["kills"] or 0 for r in rows), 2) if rows else 0}, default=str))
