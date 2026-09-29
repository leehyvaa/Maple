"""Compare both codec rollout flags through the complete existing authored host lifecycle.

All native services remain declared ports. This does not measure MSW billing,
network latency, rendered replay time or a whole-session credits/minute rate.
"""
import argparse
import json
from pathlib import Path
from types import SimpleNamespace

import credit_full_flow_probe as flow
import credit_buffered_exploration_probe as buffered
import mlua_test_harness as harness


def compare(strategy):
    harness.json = SimpleNamespace(loads=json.loads,
        dumps=lambda *v, **kw: json.dumps(*v, **(kw | {"sort_keys": True})))
    reports = []
    for enabled in (False, True):
        reports.append(flow.build_actual_lifecycle_report(strategy=strategy, compare_records=True,
            current_dispatch_writer=True, account_packed_8191=enabled, record_shapes=enabled,
            replay_segment_threshold_bytes=12000 if enabled else 16000,
            source_timing_factory=buffered.CheckpointCadence))
        print(json.dumps({"codecFlags": enabled,
                          "totals": reports[-1]["comparisons"][0]["after"]["totals"]}), flush=True)
    left, right = (report["comparisons"][0]["after"] for report in reports)
    left_live, right_live = (report["_branches"]["buffered_split_records"]["live"] for report in reports)
    equality = {
        "all13FinalLogicalDomains": left["logicalSha256"] == right["logicalSha256"],
        "allPublicResponses": left["publicRepliesSha256"] == right["publicRepliesSha256"],
        "sameCommands": left["commandCount"] == right["commandCount"],
        "sameActualJob": left_live["jobId"] == right_live["jobId"],
        "sameLiveRngAndSession": left_live["_logicalSession"] == right_live["_logicalSession"],
        "allRetainedArchiveData": left["coldRetainedArchive"]["archiveSha256"] == right["coldRetainedArchive"]["archiveSha256"],
        "sameSourceLogicalWallTime": left["sourceTiming"]["sourceLogicalWallSeconds"] == right["sourceTiming"]["sourceLogicalWallSeconds"],
        "sameSourceCommandKindsAndTimes": all(left["sourceTiming"][k] == right["sourceTiming"][k]
                                             for k in ("commandKinds", "commandTimesSeconds")),
    }
    if not all(equality.values()):
        raise AssertionError("codec flags changed authoritative values: " + json.dumps(equality))
    if reports[0]["sourceHashes"] != reports[1]["sourceHashes"]:
        raise AssertionError("producer sources changed between comparisons")
    deltas = {group: right["totals"][group] - left["totals"][group]
              for group in ("Get", "Set", "Delete", "ListSorted")}
    return {"schemaVersion": 1, "scope": "ACCOUNT_PACKED_AND_RECORD_SHAPES_CONNECTED_HOST_V1",
        "strategy": strategy, "hostOnly": True, "nativeDataStorageExecuted": False,
        "fullFlowComplete": False, "equality": equality, "creditDeltas": deltas,
        "before": left, "after": right,
        "storageEvents": {side: {
            "live": report["_branches"]["buffered_split_records"]["live"]["_storageEvents"],
            "claim": report["_branches"]["buffered_split_records"]["settlement"]["storage"]["events"],
            "ack": report["_branches"]["buffered_split_records"]["settlement"]["ack"]["events"],
        } for side, report in zip(("before", "after"), reports)},
        "sourceHashes": reports[0]["sourceHashes"], "changedInputsDuringRun": [],
        "selection": {"before": {"accountPacked": False, "recordShapes": False, "replaySegmentThresholdBytes": 16000},
                      "after": {"accountPacked": True, "recordShapes": True, "replaySegmentThresholdBytes": 12000}},
        "notMeasured": ["native billed credits", "whole-lifecycle wall time",
            "shared-world campaigns/market/league workloads", "real client comfort", "multi-user load"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directive", default="BOSS", choices=("BOSS", "FAST", "SAFE", "TREASURE"))
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    report = compare(args.directive)
    with args.output.open("x", encoding="utf-8") as out:
        json.dump(report, out, ensure_ascii=False, indent=2)
    print(json.dumps({"equality": report["equality"], "deltas": report["creditDeltas"],
        **{side: {"totals": report[side]["totals"], "cycle": report[side]["cycleOnlyTotals"],
                  "active": report[side]["sourceTiming"]["activeCreditsPerMinute"],
                  "phases": report[side]["byPhase"]} for side in ("before", "after")}}, ensure_ascii=False))
    if any(value > 0 for value in report["creditDeltas"].values()):
        raise AssertionError("credit group increased; retained full evidence at " + str(args.output))


if __name__ == "__main__":
    main()
