"""bench.csv (+ rival_bench.json) -> escape_model win curves, per-grade battle ticks."""
import collections, csv, json, statistics, sys
from pathlib import Path

GRADE = {"LOWER": "LOW", "INTERMEDIATE": "MID", "UPPER": "HIGH", "HIGHEST": "TOP"}
SLOTS = {"LOW": 4, "SIMILAR": 2, "HIGH": 1}


def isotonic(points):
    """Pool-adjacent-violators: non-decreasing win rate in power ratio."""
    blocks = []
    for x, y in sorted(points):
        blocks.append([x, y, 1])
        while len(blocks) > 1 and blocks[-2][1] > blocks[-1][1]:
            b = blocks.pop()
            a = blocks[-1]
            n = a[2] + b[2]
            a[0] = (a[0] * a[2] + b[0] * b[2]) / n
            a[1] = (a[1] * a[2] + b[1] * b[2]) / n
            a[2] = n
    points = []
    for x, y, _ in blocks:
        point = [round(x, 3), round(y, 3)]
        if points and points[-1][0] == point[0]:
            points[-1] = point  # rounding merged two ratios; keep the later (higher) rate
        else:
            points.append(point)
    # Interpolation only needs the ends of flat runs.
    return [p for i, p in enumerate(points)
            if i == 0 or i == len(points) - 1 or not (points[i - 1][1] == p[1] == points[i + 1][1])]


def main(bench_dir):
    rows = list(csv.DictReader(open(Path(bench_dir) / "bench.csv", encoding="utf-8-sig")))
    curves, ticks = {}, collections.defaultdict(lambda: collections.defaultdict(list))
    for role in ("normal", "elite"):
        by_grade = collections.defaultdict(list)
        for r in rows:
            by_grade[GRADE.get(r["grade"], r["grade"])].append((float(r["power_ratio"]), float(r[role + "_win"])))
        curves[role] = {"default": isotonic([p for pts in by_grade.values() for p in pts]),
                        "by_grade": {g: isotonic(p) for g, p in sorted(by_grade.items())}}
    for r in rows:
        g = GRADE.get(r["grade"], r["grade"])
        for role in ("normal", "elite", "boss"):
            if r.get(role + "_ticks"):
                ticks[g][role].append(float(r[role + "_ticks"]))
    rival_path = Path(bench_dir) / "rival_bench.json"
    if rival_path.exists():
        agg = collections.defaultdict(list)
        for r in json.loads(rival_path.read_text(encoding="utf-8")):
            agg[(r["power_ratio"], r["band"])].append(r["win"])
        pts, bands = [], {}
        for ratio in sorted({k[0] for k in agg}):
            w = {b: statistics.mean(agg[(ratio, b)]) for b in SLOTS if agg.get((ratio, b))}
            bands[ratio] = {b: round(v, 3) for b, v in w.items()}
            pts.append((ratio, sum(SLOTS[b] * w[b] for b in w) / sum(SLOTS[b] for b in w)))
        curves["rival"] = {"default": isotonic(pts)}
        curves["_rival_bands"] = bands
    out = {"win_curves": curves,
           "battle_ticks_median": {g: {role: round(statistics.median(v), 1) for role, v in roles.items()}
                                   for g, roles in sorted(ticks.items())}}
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
