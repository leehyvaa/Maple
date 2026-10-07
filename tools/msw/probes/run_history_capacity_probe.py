"""Measure authored history payload growth through the claim byte gate.

This probe reuses fixture setup, never existing test bodies. Completed runs,
native JSON/storage, catalog delivery, zero-XP character progression, the
no-injury branch, reward writes, meta/outbox and transport are explicit ports.
Cargo, settlement stages/report facts, summary, request, UoW and size rejection
execute authored methods. This does not verify Maker or native serialization.
"""
import argparse
import csv
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/msw/tests/storage"))
sys.path.insert(0, str(ROOT / "tools/msw/tests/exploration"))
import manual_replay_retention_backlog_regression as backlog
from auto_manual_reward_parity_regression import AutoManualRewardParityRegression as Rewards


def prepare(authored_names=False, current_codec=True):
    """Reuse native ports without running the backlog fixture's seeded claims."""
    backlog.ManualReplayRetentionBacklogRegression.setUpClass()
    Rewards.setUpClass()
    fixture = backlog.ManualReplayRetentionBacklogRegression()
    harness, lua = fixture.h, fixture.lua
    backlog.fixture.ClaimFixture.setUp(fixture)
    lua.execute("claimOwner=owner")
    backlog.fixture.ArchiveFixture.setUp(fixture)
    for name, (obj, methods) in fixture.actual.items():
        lua.globals()["_" + name] = obj
        for method, function in methods.items():
            obj[method] = function
    # The current history producer always needs its codec; the flag selects
    # only whether this measurement uses the encoded or raw storage boundary.
    backlog.connect_history_codec(harness, bind_storage=False)
    lua.execute(backlog.fixture.SETUP)
    marker = "for index=1,retentionLimit do"
    assert backlog.PORTS.count(marker) == 1, "fixture seeding boundary changed"
    lua.execute(backlog.PORTS.split(marker)[0])

    additions = {
        "SupportDiagnosticLogic": {"BeginRequest", "Context", "RecordDetail", "Prune"},
        "SupportInquiryPolicyLogic": {"IsDiagnosticAction", "CleanDetail", "SafeToken",
                                      "BoundedCount", "IsStatus", "Priority"},
        "ManualRewardSummaryHandoffLogic": set(),
        "SettlementLogic": {"BuildRewardCargo", "BuildRecoveredWallet",
                            "BuildProgressionDropItems", "ComputeCargoExperience"},
        "SettlementRewardSupportLogic": {"SupportBuildProgressionDropItems", "SupportGrantExperience"},
        "SettlementRewardPolicyLogic": {"BuildRecoveredWallet"},
        "ManaStoneSettlementPolicyLogic": {"GetExchangeRates", "BuildConversionReceipt", "RemoveConvertedManaStones"},
        "ManualProgressionCargoSupportLogic": {"BuildSettlementItems"},
        "CharacterPersistencePolicyLogic": {"GetOperationLimit", "SameOrder", "NormalizeOperationLedger",
                                             "HasOperation", "MarkOperation"},
    }
    for name, methods in additions.items():
        previous = harness.classes.pop(name, None)
        obj = harness.load_class(name, methods)
        if previous is not None:
            for key, value in previous.items():
                if obj[key] is None:
                    obj[key] = value
        assert all(obj[method] is not None for method in methods), name
    harness.load_class("SkillGrowthRuleCatalogLogic")
    lua.execute('''
        -- The claim UI now records support diagnostics before dispatch. Keep that real
        -- helper in this DB fixture while providing only its unrelated presentation context.
        _UIScreenStateLogic.CurrentScreen=''
        _ManualExplorationLogic=_ManualExplorationLogic or {}
        _ManualExplorationLogic.ContentVersion=_ManualExplorationLogic.ContentVersion or 'fixture-content'
        _ManualExplorationLogic.BalanceVersion=_ManualExplorationLogic.BalanceVersion or 'fixture-balance'
        _UtilLogic.ElapsedSeconds=0
        _SupportDiagnosticLogic.Entries={}
        _SupportDiagnosticLogic.Pending={}
        _SupportDiagnosticLogic.EvictedEvents=0
        _SupportDiagnosticLogic.ExpiredEvents=0
    ''')
    for key, value in (("rewardNumbers", Rewards.numbers), ("rewardStructures", Rewards.structures),
                       ("rewardGrade", Rewards.grade), ("rewardRows", Rewards.rewards)):
        lua.globals()[key] = lua.table_from(value, recursive=True)
    lua.execute(INPUT_AND_OBSERVERS)
    if authored_names:
        def rows(name):
            with (ROOT / "RootDesk/MyDesk/Data/Catalogs" / name).open(encoding="utf-8-sig", newline="") as stream:
                return list(csv.DictReader(stream))
        dungeon = next(row for row in rows("DungeonCatalogData.csv")
                       if row["enabled"] == "true" and row["grade"] == "LOWER")
        names = [row["displayName"] for row in rows("CharacterNamePoolData.csv")
                 if row["enabled"] == "true" and row["legacyGenerated"] == "false"][:3]
        assert len(names) == 3
        lua.globals().capacityDungeon = lua.table_from(dungeon)
        lua.globals().capacityNames = lua.table_from(names)
        lua.execute('''
            claimTemplate.run.dungeonId=capacityDungeon.dungeonId
            claimTemplate.run.dungeonName=capacityDungeon.displayName
            for index,snapshot in ipairs(claimTemplate.run.manual.parties.P1.snapshots) do
                snapshot.displayName=capacityNames[index]
            end
        ''')
    if current_codec:
        backlog.connect_history_storage(harness)
    lua.globals().currentHistoryCodec = current_codec
    return harness


INPUT_AND_OBSERVERS = r'''
_ResourceEconomyCatalogLogic.GetSettlementNumber=function(_,key) assert(rewardNumbers[key],key);return rewardNumbers[key] end
_ResourceEconomyCatalogLogic.GetSettlementJson=function(_,key) return copy(rewardStructures[key]) end
_ResourceEconomyCatalogLogic.GetSettlementGrade=function(_,grade) assert(grade=='LOWER');return copy(rewardGrade) end
_CharacterProgressionRepositoryLogic={GetSettlementReward=function(_,outcome) return copy(rewardRows[outcome]) end}
_PersonalityPolicyLogic={GetDungeonPartyModifiers=function() return {goldBonusBp=0} end}
_DimensionalInvasionDomainLogic={ApplyFailureLoss=function() end}
_AsyncSnapshotLogic={CopyValue=function(_,value) return copy(value) end}
_InventoryOperationCatalogLogic={ContainsStackable=function(_,id) assert(id=='MAT_SLIME_GEL');return true end}
_CombatRuntimeCatalogLogic={GetInteger=function(_,key) assert(key=='PERCENTAGE_POINT_BP');return 100 end}
_SettlementRewardPolicyLogic.ApplyExperienceToCharacter=function(_,character,amount)
 assert(amount==0);return {gainedLevels=0}
end
_UtcSchedulePolicyLogic.NowUtcMs=function() return 1789794000000 end
local data=copy(claimTemplate)
data.run.settlement=nil;data.run.rewardMode='STANDARD';data.run.dungeonGrade='LOWER'
-- Deliberately shorter than live display values; this measures a lower bound.
data.run.dungeonId='D';data.run.dungeonName='';data.run.memberIds={}
data.run.manual.carriedItemRuleVersion='manual-carried-items-v1'
data.run.manual.carriedRewardsMaterializedVersion=1
local party=data.run.manual.parties.P1
party.snapshots={};party.retainedRewardBp=10000;party.resourceScore=0
party.recoveredResources={schemaVersion=2}
local chars={schemaVersion=1,dataVersion=1,characters={}}
for index=1,3 do
 local id=string.format('%032x',index)
 table.insert(data.run.memberIds,id)
 table.insert(party.snapshots,{characterId=id,displayName='',level=1})
 table.insert(chars.characters,{characterId=id})
end
characters:ReplaceData(chars);claimTemplate=data
function finishedInput(index)
 local nextData=copy(claimTemplate)
 local id=string.format('%032x',index+100)
 nextData.run.runId=id;nextData.run.manual.runId=id
 return nextData
end
function freshFinished(index)
 local nextData=finishedInput(index)
 runState:RestorePayload(_HttpService:JSONEncode(nextData))
 view.CurrentRunId=nextData.run.runId;view.CurrentRunVersion=7
 checkpointDomains()
end
byteReports={};local buildReport=coordinator.BuildByteReport
coordinator.BuildByteReport=function(self,values,keys)
 local report=buildReport(self,values,keys)
 table.insert(byteReports,{bytes=values.RunHistory and #values.RunHistory or 0,
  overLimitKey=report.overLimitKey})
 candidateHistory=values.RunHistory
 return report
end
'''


MEASURE = r'''
samples={}
for index=1,retentionLimit do
 local reply=claimNext(index)
 assert(reply,'missing response: '..observedException)
 table.insert(samples,{index=index,ok=reply.ok,code=reply.code,
  bytes=byteReports[#byteReports].bytes,durableBytes=#durable.RunHistory,
  reservations=reservationCount(durable.RunHistory)})
 if not reply.ok then
  assertReply(reply,false,'SAVE_FAILED');failedIndex=index
  assert(history.PayloadJson==durable.RunHistory)
  break
 end
 assertReply(reply,true,'OK')
end
measurement={samples=samples,byteReports=byteReports,exception=observedException,
 nativeTransactions=aggregateAttempts,deletions=#deleteAttempts,
 maxBytes=retentionDescriptors.RunHistory.maxBytes,historyLimit=retentionLimit,
 candidate=_HttpService:JSONDecode(currentHistoryCodec and decodeHistory(candidateHistory) or candidateHistory),
 durableBytes=#durable.RunHistory}
'''


FOLLOW_UP = r'''
assert(failedIndex and failedIndex<=retentionLimit,'expected the recorded counterexample')
local transactionCount=aggregateAttempts
local requestId=requestFrames[#requestFrames].requestId
local saved=copy(durable)
local function assertRollback()
 for key,raw in pairs(saved) do
  assert(durable[key]==raw,'durable aggregate changed: '..key)
  assert(components[retentionDescriptors[key].componentType].PayloadJson==raw,
   'aggregate did not roll back: '..key)
 end
 assert(aggregateAttempts==transactionCount and #deleteAttempts==0)
 assert(manager.RequestReady and manager.LoadComplete and blocked==0)
 assert(runState:GetData().state=='FINISHED_UNCLAIMED')
end
assertRollback()
local followups={}
for attempt=1,2 do
 local result=assertReply(sendClaim(requestId),false,'SAVE_FAILED')
 assert(result.run==nil and result.reportFacts==nil)
 assertRollback()
 table.insert(followups,{attempt=attempt,code=result.code,bytes=byteReports[#byteReports].bytes})
end
local cleanup=_SettlementRewardSupportLogic:SupportProcessPendingReplayDeletes(owner,history)
assert(cleanup.ok and not cleanup.changed and cleanup.deletedCount==0)
assertReply(sendClaim(requestId),false,'SAVE_FAILED');assertRollback()
local projected=_HttpService:JSONDecode(_PlayerClientSnapshotProjectorLogic:BuildRunHistoryJson(owner))
_RunHistoryPresenterLogic:SetEntries(projected.runHistory)
assert(#_RunHistoryPresenterLogic.Entries==failedIndex-1)
for _,entry in ipairs(_RunHistoryPresenterLogic.Entries) do
 assert(entry.runId~=view.CurrentRunId and entry.replayAvailable)
 local loaded=_ExplorationSettlementApplicationLogic:LoadManualReplay(owner,entry.runId)
 assert(loaded.ok and loaded.replay.runId==entry.runId)
end
-- Continue only the real history producer in memory, not the rejected saves.
for index=failedIndex,retentionLimit do
 local run=finishedInput(index).run
 local archive=_ExplorationSettlementApplicationLogic:SaveManualReplayArchive(owner,run)
 assert(archive.ok)
 run.manual.replayAvailable=true;run.manual.replayStorageKey=archive.storageKey
 local result=_SettlementLogic:ResumeAll(run,
  {resources=resources,inventory=inventory,characters=characters,history=history})
 assert(result.ok and result.settlement.state=='COMPLETE')
end
measurement.fullHistory=_HttpService:JSONDecode(history.PayloadJson)
measurement.fullHistoryBytes=#history.PayloadJson
restoreDomains();assertRollback()
measurement.followups={retries=followups,afterCleanupCode='SAVE_FAILED',cleanupChanged=cleanup.changed,
 projectedEntries=#_RunHistoryPresenterLogic.Entries,allAggregatePayloadsRestored=true,
 rejectedSaveTransactions=aggregateAttempts-transactionCount,deleteAttempts=#deleteAttempts,
 observedRequests=#requestFrames,observedResponses=#responses}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True,
                        help="Use system TEMP or Docs/Operations/ReviewEvidence/YYYY-MM-DD.")
    parser.add_argument("--authored-names", action="store_true",
                        help="Use the current enabled dungeon and non-legacy character names from CSV.")
    parser.add_argument("--legacy-pass-through", action="store_true",
                        help="Reproduce the former raw-JSON storage boundary instead of the current codec.")
    args = parser.parse_args()
    harness = prepare(args.authored_names, current_codec=not args.legacy_pass_through)
    harness.lua.execute(MEASURE)
    if harness.lua.globals().failedIndex is not None:
        harness.lua.execute(FOLLOW_UP)
    else:
        harness.lua.execute('''
            measurement.fullHistory=history:GetData()
            measurement.fullHistoryBytes=#history.PayloadJson
            measurement.storedHistoryBytes=#durableStored.RunHistory
            measurement.codecFingerprint=_PersistenceCodecAliasCatalogLogic:GetFingerprint(
                retentionDescriptors.RunHistory.codecId)
        ''')
    raw = harness.lua.eval("_HttpService:JSONEncode(measurement)")
    result = json.loads(raw)
    result["at"] = datetime.now().astimezone().isoformat()
    result["profile"] = "authored_names" if args.authored_names else "short_display_lower_bound"
    result["storage_mode"] = "legacy_pass_through_port" if args.legacy_pass_through else "current_authored_codec"
    result["probe_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    # Capture actual loaded source and fixture inputs so a later review can reuse this result.
    paths = {Path(__file__), ROOT / "tools/msw/mlua_test_harness.py"}
    for name in harness.classes:
        matches = list((ROOT / "RootDesk/MyDesk").rglob(name + ".mlua"))
        assert len(matches) == 1, name
        paths.add(matches[0])
    for module in (backlog, backlog.fixture, sys.modules[Rewards.__module__],
                   sys.modules[backlog.fixture.ClaimFixture.__module__],
                   sys.modules[backlog.fixture.ArchiveFixture.__module__]):
        paths.add(Path(module.__file__))
    for name in ("RequestRateLimitData", "PersistenceRuntimePolicyData", "PersistenceDomainData",
                 "CharacterLifecycleRuleData", "ExplorationNumericRuleData", "LeagueRuleData",
                 "SettlementRuleData", "SettlementProgressionGradeData", "SettlementRewardData"):
        paths.add(ROOT / "RootDesk/MyDesk/Data/Catalogs" / (name + ".csv"))
    if args.authored_names:
        for name in ("DungeonCatalogData.csv", "CharacterNamePoolData.csv"):
            paths.add(ROOT / "RootDesk/MyDesk/Data/Catalogs" / name)
    if not args.legacy_pass_through:
        paths.add(ROOT / "tools/msw/tests/storage/checkpoint_decode_failure_regression.py")
        for name in ("DataSetManifestData.csv", "PersistenceCodecAliasData.csv"):
            paths.add(ROOT / "RootDesk/MyDesk/Data/Catalogs" / name)
    result["input_sha256"] = {path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
                               for path in sorted(paths)}
    result["limitations"] = __doc__
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in result.items()
                      if key not in {"candidate", "fullHistory", "input_sha256", "samples", "byteReports"}},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
