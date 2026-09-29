"""Measure authored 13-domain lifecycle using bounded journal storage or its legacy start switch."""
import argparse
import json
import sys
import time
from pathlib import Path
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/"tools/msw"))
sys.path.insert(0,str(Path(__file__).resolve().parent))
import mlua_test_harness as harness

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--legacy",action="store_true")
    parser.add_argument("--step-wait-ms",type=int,default=0)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    original=harness.create_harness
    def create():
        h=original()
        load=h.load_class
        for name in ("ExplorationJournalCodecLogic","ExplorationJournalStorageLogic"):
            load(name)
        def configured(name, only=None):
            if name=="LiveAutoExplorationApplicationLogic": only=None
            obj=load(name,only)
            if name=="LiveAutoExplorationApplicationLogic": obj.JournalStartsEnabled=not args.legacy
            if name=="AutoSnapshotRetentionLogic": obj.ArchivePacketWritesEnabled=not args.legacy
            return obj
        h.load_class=configured
        return h
    harness.create_harness=create
    harness.json=SimpleNamespace(loads=json.loads,
        dumps=lambda *v,**kw:json.dumps(*v,**(kw|{"sort_keys":True})))
    import credit_buffered_exploration_probe as buffered
    started=time.perf_counter()
    timings={}
    class Cadence(buffered.CheckpointCadence):
        def capture_io(self):
            super().capture_io()
            self.journal_stats=getattr(self,"journal_stats",{"peakDictionaryBytes":0,"peakNodes":0,"rebaseSeen":False})
            contexts=self.g.pending._T.liveJournalCodecs
            for _,context in (contexts.items() if contexts is not None else []):
                self.journal_stats["peakDictionaryBytes"]=max(self.journal_stats["peakDictionaryBytes"],int(context.dictionary.nodeBytes))
                self.journal_stats["peakNodes"]=max(self.journal_stats["peakNodes"],len(context.dictionary.nodes))
                reference=json.loads(str(context.identity))
                self.journal_stats["rebaseSeen"]|=reference["firstSequence"]>0
        def install(self,case,dispatch,initial):
            super().install(case,dispatch,initial)
            if args.step_wait_ms:
                assert args.step_wait_ms >= self.response_wait_ms
                self.response_wait_ms=args.step_wait_ms
        def report(self):
            report=super().report()
            report["explicitStepWaitMs"]=args.step_wait_ms
            report["journalCacheBounds"]=getattr(self,"journal_stats",{})
            if args.step_wait_ms: report["submodel"]="ADDED_USER_THINK_TIME_FOR_LONG_CHECKPOINT_CHAIN"
            return report
    def factory(branch):
        timing=Cadence(branch)
        timings[branch]=timing
        return timing
    result=buffered.flow.build_actual_lifecycle_report(strategy="BOSS",repeat_current=True,
        current_dispatch_writer=True,source_timing_factory=factory)
    branch=result["comparisons"][0]["after"]
    def public(value):
        if isinstance(value,dict): return {k:public(v) for k,v in value.items() if not k.startswith("_")}
        if isinstance(value,list): return [public(v) for v in value]
        return value
    report={"scope":"AUTHORED_JOURNAL_HOST_PORTS","nativeBillingMeasured":False,
        "journal":not args.legacy,"seconds":time.perf_counter()-started,"report":public(result)}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with args.output.open("x",encoding="utf-8")as stream:json.dump(report,stream,ensure_ascii=False,indent=2)
    print(json.dumps({"mode":"legacy" if args.legacy else "journal","seconds":report["seconds"],
        "cycle":branch["cycleOnlyTotals"],"phases":branch["byPhase"],
        "active":branch["sourceTiming"]["activeCreditsPerMinute"],
        "max60":branch["sourceTiming"]["maximumMoving60Seconds"],
        "logicalSeconds":branch["sourceTiming"]["sourceLogicalWallSeconds"],
        "equality":result["equality"]},ensure_ascii=False))
if __name__=="__main__":main()
