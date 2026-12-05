"""Current UI review regressions: authored methods with explicit Lua/native/storage doubles."""
import json
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import mlua_test_harness as harness

def main():
    instance = harness.create_harness()
    load, lua = instance.load_class, instance.lua
    load('PlayerSaveCoordinatorComponent')
    load('LeagueSeasonRewardDomainLogic', {'ResolveMilestones'})
    load('UIScreenRequestSessionLogic')
    load('ObjectiveProgressLogic', {'SeedLifetimeCounters', 'IsCounterMilestone', 'RefreshMilestones',
        'RefreshCompletion', 'EnsureConditionValues', 'ResolveEligibilityState', 'RefreshEligibilityObjectives',
        'Claim', 'ApplyClaim', 'ApplyClaimWithChoice', 'ClaimAll'})
    load('ExpeditionDispatchLifecycleSupportLogic')
    load('ExpeditionDispatchUILogic', {'ApplyMutationConfigs', 'BuildDispatchContext', 'PopulateDispatchHandles', 'PopulateDispatchStateGetters', 'PopulateDispatchStateSetters', 'PopulateDispatchEntityAccessors', 'PopulateDispatchCommandCallbacks'})
    load('UIFloatingIconFxLogic', {'OnUpdate'})
    # 0c64c4058: dispatch reads are owned and accepted by the authored recovery owner and wait clock.
    load('UIRequestWaitLogic')
    load('ExpeditionDispatchRequestRecoveryLogic')
    lua.execute((Path(__file__).with_name('ui_review_cases.lua')).read_text(encoding='utf-8'))
    load('GameRequestBridgeComponent', {'BuildSnapshotDomainStamp'})
    load('TransferMarketLogic', {'PlanRetiredListings', 'CompactRetiredState'})
    load('TransferMarketStorageLogic', {'RetiredReleaseKey', 'ReadRetiredRecord', 'ArchiveRetiredRecords', 'DataStorageMissingCode'})
    load('TransferMarketApplicationLogic', {'ExecuteMarketCommand'})
    lua.execute((Path(__file__).with_name('ui_improvement_cases.lua')).read_text(encoding='utf-8'))
    print(json.dumps({'ok': True, 'reviewChecks': lua.globals().review_checks,
                      'runtime': 'Lua 5.4; authored methods, deterministic scheduling and storage doubles'}))


if __name__ == "__main__":
    main()
