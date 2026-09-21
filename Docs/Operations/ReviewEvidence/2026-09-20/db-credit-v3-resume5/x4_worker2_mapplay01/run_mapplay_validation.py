from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = next(parent for parent in HERE.parents if (parent / "AGENTS.md").is_file())
CURRENT02 = ROOT / "Docs/Operations/ReviewEvidence/2026-09-20/db-credit-v3-resume5/x4_noncombat_current02"
MAIN96 = CURRENT02 / "external_stored_main_96.json"
PENDING96 = CURRENT02 / "external_stored_pendingjobs_96.json"
CATALOG = ROOT / "RootDesk/MyDesk/Data/Catalogs"

for relative in ("tools/msw", "tools/msw/probes", "tools/msw/tests/storage"):
    sys.path.insert(0, str(ROOT / relative))

from mlua_test_harness import create_harness
from credit_live_payload_candidate_probe import ActiveRunCodec


def sha_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def canonical(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def source_hash(relative: str) -> str:
    return sha_bytes((ROOT / relative).read_bytes())


def load_exact_inputs() -> tuple[dict, str]:
    stored_main = MAIN96.read_text(encoding="utf-8-sig")
    session = ActiveRunCodec().decode(stored_main)
    pending = PENDING96.read_text(encoding="utf-8-sig")
    if session.get("finished") is not True or int(session.get("steps", 0)) != 96:
        raise AssertionError("stored main96 is not the completed 96-step current02 session")
    if len(session.get("run", {}).get("autoBattleReplays", [])) != 0:
        raise AssertionError("actual retained input unexpectedly contains battle replay rows")
    return session, pending


def presentation_walk_seconds() -> float:
    with (CATALOG / "ExpeditionPresentationRuleData.csv").open(encoding="utf-8-sig", newline="") as stream:
        row = next(row for row in csv.DictReader(stream) if row["ruleId"] == "WALK_RETURN_SECONDS")
    return float(row["value"])


def build_harness(session: dict, pending_raw: str):
    h = create_harness()
    lua = h.lua
    g = lua.globals()

    h.load_class("MasterDataValueLogic", {"CopyValue", "CopyJsonSafe"})
    h.load_class("PendingJobComponent", {
        "RestorePayload", "CreateWorkingCopy", "AutoJobKey", "GetAutoJobFromData", "ProjectAutoJobForClient"
    })
    h.load_class("AutoSnapshotRetentionLogic", {
        "EnsurePolicy", "ProjectReplayNodeLayout", "BuildArchiveRecord",
        "BuildScrubbedReplayParties", "BuildScrubbedReplayDecisionTrace",
    })
    h.load_class("ManualExplorationRequestPollSupportLogic", {
        "RegisterView", "GetRegisteredView", "ParseReplayPartyNumber", "IsPlayerAutoReplayRow",
        "BuildAutoReplayTrace", "BuildAutoReplayRivalParties", "BuildAutoReplayMemberHud",
        "BuildAutoReplayObserverResources", "ApplyAutoReplayMemberHp", "SupportOpenAutoReplay",
        "SupportAdvanceAutoReplay", "SupportAutoReplayLabel",
    })
    h.load_class("ManualExplorationEventPresentationSupportLogic", {
        "SupportSetAutoReplayControlsEnabled", "SupportStopAutoReplayTimer", "SupportStartAutoReplayTimer",
    })
    h.load_class("ManualExplorationUILogic", {
        "BeginAutoReplayViewing", "SetAutoReplayControlsEnabled", "StartAutoReplayTimer",
        "StopAutoReplayTimer", "FindAutoBattle", "AutoReplayLabel", "CycleAutoReplaySpeed",
        "ResumeAutoReplayAfterBattle", "FinishAutoReplay", "GetPlayerParty", "GetCanonicalNodeType",
    })
    h.load_class("ManualExplorationMapViewPolicyLogic", {"GetPlayerParty", "GetCanonicalNodeType"})
    h.load_class("ManualExplorationPresentationCatalogLogic", {"GetSharedWalkReturnSeconds"})
    h.load_class("ExpeditionPresentationRuleCatalogLogic", {"EnsureLoaded", "GetNumber"})
    h.load_class("FixedPointMathLogic", {"BasisPointsFull", "BasisPointsPerPercent"})

    walk_seconds = presentation_walk_seconds()
    expedition = g._ExpeditionPresentationRuleCatalogLogic
    expedition.IsReady = True
    expedition.NumberRules = lua.table_from({"WALK_RETURN_SECONDS": walk_seconds})
    expedition.UnitDefinitions = lua.table()
    expedition.Colors = lua.table()
    expedition.ReplaySpeeds = lua.table_from([1, 2, 4])
    g._ManualExplorationPresentationCatalogLogic.EnsureLoaded = lambda _self: True

    retention = g._AutoSnapshotRetentionLogic
    retention.DetailRetentionMs = 604800000
    retention.MaxSummaryHistory = 100

    g.exactSession = lua.table_from(session, recursive=True)
    g.exactPendingRaw = pending_raw
    lua.execute(r'''
        runtime = {
            timerNext = 0, timerSchedules = {}, timerClears = {}, activeTimers = {},
            timerCallbacks = 0, simulatedSeconds = 0, renderCalls = 0,
            partyAnimations = 0, rivalAnimations = 0, hpPresentCalls = 0,
            rpcCalls = 0, dataStorageCalls = 0, sharedStorageCalls = 0,
            localNavigations = {}, catalogFallbackCalls = 0,
        }

        Environment = { IsPublishedPlay = function() return false end }
        isvalid = function(value) return value ~= nil end
        _PresentationCopyCatalogLogic = { Text = function(_, key) return tostring(key or '') end }
        _AvatarEquipmentAppearanceLogic = { ResolveAppearance = function() return {} end }
        _PartyStatusHudUILogic = { PresentManual = function() runtime.hpPresentCalls = runtime.hpPresentCalls + 1 end }
        _DungeonCatalogLogic = { GetNode = function() runtime.catalogFallbackCalls = runtime.catalogFallbackCalls + 1; return nil end }

        _DataStorageService = {
            GetUserDataStoragePagesAndWait = function() runtime.dataStorageCalls = runtime.dataStorageCalls + 1; error('unexpected DataStorage') end,
            GetUserDataStorageAndWait = function() runtime.dataStorageCalls = runtime.dataStorageCalls + 1; error('unexpected DataStorage') end,
        }
        _SharedStorageLogic = {
            Get = function() runtime.sharedStorageCalls = runtime.sharedStorageCalls + 1; error('unexpected shared storage') end,
            Set = function() runtime.sharedStorageCalls = runtime.sharedStorageCalls + 1; error('unexpected shared storage') end,
            BatchGet = function() runtime.sharedStorageCalls = runtime.sharedStorageCalls + 1; error('unexpected shared storage') end,
            BatchSetAndWait = function() runtime.sharedStorageCalls = runtime.sharedStorageCalls + 1; error('unexpected shared storage') end,
            TransactSetAndWait = function() runtime.sharedStorageCalls = runtime.sharedStorageCalls + 1; error('unexpected shared storage') end,
        }
        _GameRequestBridgeExplorationLogic = setmetatable({}, { __index = function()
            return function() runtime.rpcCalls = runtime.rpcCalls + 1; error('unexpected replay RPC') end
        end })
        _GameRequestBridgeComponent = setmetatable({}, { __index = function()
            return function() runtime.rpcCalls = runtime.rpcCalls + 1; error('unexpected replay RPC') end
        end })

        _UIScreenStateLogic = { Navigate = function(_, action, payload)
            table.insert(runtime.localNavigations, { action = tostring(action or ''), payloadBytes = #(payload or '') })
        end }
        _TimerService = {}
        function _TimerService:SetTimerRepeat(callback, initialSeconds, intervalSeconds)
            runtime.timerNext = runtime.timerNext + 1
            local id = runtime.timerNext
            runtime.activeTimers[id] = { callback = callback, initialSeconds = initialSeconds, intervalSeconds = intervalSeconds }
            table.insert(runtime.timerSchedules, { id = id, initialSeconds = initialSeconds,
                intervalSeconds = intervalSeconds, speed = currentView ~= nil and currentView.AutoReplaySpeed or 0 })
            return id
        end
        function _TimerService:ClearTimer(id)
            table.insert(runtime.timerClears, id)
            runtime.activeTimers[id] = nil
        end

        function fireReplayTimer()
            local view = currentView
            if view == nil or not view.AutoReplayActive or view.AutoReplayTimerId == 0 then return false end
            local timer = runtime.activeTimers[view.AutoReplayTimerId]
            if timer == nil then return false end
            runtime.timerCallbacks = runtime.timerCallbacks + 1
            runtime.simulatedSeconds = runtime.simulatedSeconds + timer.intervalSeconds
            timer.callback()
            return true
        end

        -- Restore exact PendingJobs bytes, then use the current aggregate-owned GetJob entry.
        pending = _PendingJobComponent
        pending:RestorePayload(exactPendingRaw)
        exactPendingData = pending:CreateWorkingCopy()
        local actualSquad = ''
        for key, value in pairs(exactPendingData.jobs or {}) do
            if key ~= 'schemaVersion' and type(value) == 'table' and value.liveAuto == true then
                actualSquad = value.snapshot ~= nil and (value.snapshot.squadId or '') or (value.squadId or '')
                break
            end
        end
        assert(actualSquad ~= '')
        exactJob = pending:GetAutoJobFromData(exactPendingData, actualSquad)
        assert(exactJob ~= nil and exactJob.liveAuto == true and exactJob.state == 'CLAIMABLE')

        -- Current archive projector creates the observer replay from the exact completed run.
        exactArchiveRecord = _AutoSnapshotRetentionLogic:BuildArchiveRecord(exactJob, { run = exactSession.run }, 0)
        assert(exactArchiveRecord ~= nil and exactArchiveRecord.replay ~= nil)
        assert(#(exactArchiveRecord.replay.battleReplays or {}) == 0)

        -- Current client projection owns the job shape. The replay field below is the exact output of
        -- BuildArchiveRecord, mirroring the response-only attachment performed by settlement finalization.
        observerJob = pending:ProjectAutoJobForClient(exactJob, { includeReplay = true })
        assert(observerJob ~= nil)
        observerJob.result = _MasterDataValueLogic:CopyValue(observerJob.result or {})
        observerJob.result.replay = _MasterDataValueLogic:CopyValue(exactArchiveRecord.replay)
        observerPayloadJson = _HttpService:JSONEncode({ job = observerJob })

        function makeButton()
            return { Enable = true, Entity = { Enable = true, TextGUIRendererComponent = { Text = '' } } }
        end

        function makeView()
            local source = _ManualExplorationUILogic
            local view = {
                _T = {}, AutoReplayActive = false, AutoReplayWaitingForBattle = false,
                AutoReplayTimerId = 0, AutoReplaySpeed = 1, AutoReplayIndex = 0,
                SelectedDungeonId = '', SelectedDungeonName = '', SelectedSquadId = '',
                SessionActive = false, ScreenRoot = { Enable = false }, CloseButton = makeButton(),
                Action1Button = makeButton(), Action2Button = makeButton(), EscapeButton = makeButton(),
                InventoryButton = makeButton(), StatusText = { Text = '' },
            }
            for _, name in ipairs({ 'BeginAutoReplayViewing', 'SetAutoReplayControlsEnabled',
                'StartAutoReplayTimer', 'StopAutoReplayTimer', 'FindAutoBattle', 'AutoReplayLabel',
                'CycleAutoReplaySpeed', 'ResumeAutoReplayAfterBattle', 'FinishAutoReplay',
                'GetPlayerParty', 'GetCanonicalNodeType' }) do
                view[name] = source[name]
            end
            view.AdvanceAutoReplay = function(...)
                _ManualExplorationRequestPollSupportLogic:SupportAdvanceAutoReplay('default')
            end
            view.Render = function() runtime.renderCalls = runtime.renderCalls + 1 end
            view.AnimatePartyMarker = function() runtime.partyAnimations = runtime.partyAnimations + 1 end
            view.AnimateRivalMarkers = function() runtime.rivalAnimations = runtime.rivalAnimations + 1 end
            view.EnsureAutoReplayNodeLayout = function() end
            view.ClearPresentationTimers = function() end
            view.ClearPollTimer = function() end
            view.SetRunInteractionEnabled = function(self, enabled) self.RunInteractionEnabled = enabled end
            return view
        end

        function resetRuntimeCounters()
            runtime.timerNext = 0; runtime.timerSchedules = {}; runtime.timerClears = {}; runtime.activeTimers = {}
            runtime.timerCallbacks = 0; runtime.simulatedSeconds = 0; runtime.renderCalls = 0
            runtime.partyAnimations = 0; runtime.rivalAnimations = 0; runtime.hpPresentCalls = 0
            runtime.rpcCalls = 0; runtime.dataStorageCalls = 0; runtime.sharedStorageCalls = 0
            runtime.localNavigations = {}; runtime.catalogFallbackCalls = 0
        end

        function runScenario(kind)
            resetRuntimeCounters()
            currentView = makeView()
            _ManualExplorationRequestPollSupportLogic:RegisterView('default', currentView)
            _ManualExplorationEventPresentationSupportLogic.RegisteredViews = _ManualExplorationRequestPollSupportLogic.RegisteredViews
            -- Both support objects resolve the same view registry in the product. Host-bind that shared client instance.
            _ManualExplorationEventPresentationSupportLogic.GetRegisteredView = function(_, key)
                return _ManualExplorationRequestPollSupportLogic:GetRegisteredView(key)
            end

            _ManualExplorationRequestPollSupportLogic:SupportOpenAutoReplay('default', observerPayloadJson)
            local openedTrace = _MasterDataValueLogic:CopyValue(currentView.AutoReplayTrace)
            local openedTraceJson = _HttpService:JSONEncode(openedTrace)
            local rawTraceCount = #(exactArchiveRecord.replay.decisionTrace or {})
            local visibleTraceCount = #(currentView.AutoReplayTrace or {})

            if kind == 'x2' then currentView:CycleAutoReplaySpeed() end
            if kind == 'x4' then currentView:CycleAutoReplaySpeed(); currentView:CycleAutoReplaySpeed() end

            local switchMarks = {}
            local safety = 0
            while currentView.AutoReplayActive do
                safety = safety + 1
                assert(safety < 1000, 'replay callback safety bound exceeded')
                if kind == 'switch' and runtime.timerCallbacks == 8 and #switchMarks == 0 then
                    currentView:CycleAutoReplaySpeed(); table.insert(switchMarks, currentView.AutoReplaySpeed)
                    currentView:CycleAutoReplaySpeed(); table.insert(switchMarks, currentView.AutoReplaySpeed)
                elseif kind == 'switch' and runtime.timerCallbacks == 24 and #switchMarks == 2 then
                    currentView:CycleAutoReplaySpeed(); table.insert(switchMarks, currentView.AutoReplaySpeed)
                    currentView:CycleAutoReplaySpeed(); table.insert(switchMarks, currentView.AutoReplaySpeed)
                end
                assert(fireReplayTimer(), 'active replay lost its timer')
            end

            local finalManualJson = _HttpService:JSONEncode(currentView.Manual or {})
            local lastNavigation = runtime.localNavigations[#runtime.localNavigations]
            return {
                kind = kind,
                rawTraceCount = rawTraceCount,
                visibleTraceCount = visibleTraceCount,
                openedTraceJson = openedTraceJson,
                finalManualJson = finalManualJson,
                callbacks = runtime.timerCallbacks,
                simulatedSeconds = runtime.simulatedSeconds,
                schedules = _MasterDataValueLogic:CopyValue(runtime.timerSchedules),
                timerClearCount = #runtime.timerClears,
                switchMarks = _MasterDataValueLogic:CopyValue(switchMarks),
                final = {
                    autoReplayActive = currentView.AutoReplayActive,
                    waitingForBattle = currentView.AutoReplayWaitingForBattle,
                    sessionActive = currentView.SessionActive,
                    screenEnabled = currentView.ScreenRoot.Enable,
                    index = currentView.AutoReplayIndex,
                    turn = currentView.Manual ~= nil and currentView.Manual.turn or 0,
                    statusText = currentView.StatusText.Text,
                    lastNavigation = lastNavigation ~= nil and lastNavigation.action or '',
                },
                renderCalls = runtime.renderCalls,
                partyAnimations = runtime.partyAnimations,
                rivalAnimations = runtime.rivalAnimations,
                hpPresentCalls = runtime.hpPresentCalls,
                rpcCalls = runtime.rpcCalls,
                dataStorageCalls = runtime.dataStorageCalls,
                sharedStorageCalls = runtime.sharedStorageCalls,
                catalogFallbackCalls = runtime.catalogFallbackCalls,
                localNavigationCount = #runtime.localNavigations,
            }
        end
    ''')
    return h, walk_seconds


def plain(lua, value):
    g = lua.globals()
    return json.loads(str(g._HttpService.JSONEncode(g._HttpService, value)))


def main() -> None:
    if HERE.name != "x4_worker2_mapplay01":
        raise AssertionError("evidence script must stay inside x4_worker2_mapplay01")
    result_path = HERE / "report.json"
    if result_path.exists():
        raise FileExistsError("report already exists")

    session, pending_raw = load_exact_inputs()
    harness, walk_seconds = build_harness(session, pending_raw)
    lua = harness.lua
    g = lua.globals()
    scenarios = {}
    for kind in ("x1", "x2", "x4", "switch"):
        row = plain(lua, g.runScenario(kind))
        row["traceSha256"] = sha_bytes(row.pop("openedTraceJson").encode("utf-8"))
        row["finalDisplayStateSha256"] = sha_bytes(row.pop("finalManualJson").encode("utf-8"))
        row["statusTextSha256"] = sha_bytes(row["final"].pop("statusText").encode("utf-8"))
        scenarios[kind] = row

    trace_hashes = {row["traceSha256"] for row in scenarios.values()}
    final_hashes = {row["finalDisplayStateSha256"] for row in scenarios.values()}
    expected = {"x1": 0.72, "x2": 0.36, "x4": 0.18}
    for kind, interval in expected.items():
        schedules = scenarios[kind]["schedules"]
        if abs(float(schedules[-1]["intervalSeconds"]) - interval) > 1e-9:
            raise AssertionError(f"{kind} interval mismatch")
    if len(trace_hashes) != 1 or len(final_hashes) != 1:
        raise AssertionError("speed changed replay rows or final display state")
    if any(row["rpcCalls"] or row["dataStorageCalls"] or row["sharedStorageCalls"] for row in scenarios.values()):
        raise AssertionError("map playback reached an RPC/storage host port")
    if any(row["final"]["lastNavigation"] != "SHOW_AUTO_SETTLEMENT" for row in scenarios.values()):
        raise AssertionError("map playback did not complete through settlement navigation")
    if any(row["final"]["waitingForBattle"] for row in scenarios.values()):
        raise AssertionError("zero-battle input unexpectedly waited for battle")

    archive = plain(lua, g.exactArchiveRecord)
    observer_payload = str(g.observerPayloadJson)
    output = {
        "schemaVersion": 1,
        "scope": "HOST_ONLY_COMPLETED_AUTO_MAP_REPLAY_CURRENT_SOURCE",
        "nativePassClaimed": False,
        "productOrProbeChanged": False,
        "input": {
            "main96Sha256": sha_bytes(MAIN96.read_bytes()),
            "main96Bytes": MAIN96.stat().st_size,
            "pendingJobs96Sha256": sha_bytes(PENDING96.read_bytes()),
            "pendingJobs96Bytes": PENDING96.stat().st_size,
            "decodedFinished": bool(session.get("finished")),
            "decodedSteps": int(session.get("steps", 0)),
            "retainedTraceRows": len(session.get("run", {}).get("decisionTrace", [])),
            "battleReplayRows": len(session.get("run", {}).get("autoBattleReplays", [])),
        },
        "serverProjection": {
            "getJobMethod": "PendingJobComponent.GetAutoJobFromData",
            "archiveProjectionMethod": "AutoSnapshotRetentionLogic.BuildArchiveRecord",
            "publicJobProjectionMethod": "PendingJobComponent.ProjectAutoJobForClient(includeReplay=true)",
            "storedJobIdentityReused": True,
            "storedTraceReused": True,
            "replayRows": len(archive.get("replay", {}).get("decisionTrace", [])),
            "battleReplayRows": len(archive.get("replay", {}).get("battleReplays", [])),
            "observerPayloadBytes": len(observer_payload.encode("utf-8")),
            "observerPayloadSha256": sha_bytes(observer_payload.encode("utf-8")),
            "note": "Stored96 is pre-settlement. The harness does not invent a trace/job: current BuildArchiveRecord projects the exact completed run and that replay is attached to the current public projection of the exact GetJob result, matching the response-only observer field shape.",
        },
        "authoredTiming": {
            "walkReturnSeconds": walk_seconds,
            "x1Interval": walk_seconds,
            "x2Interval": walk_seconds / 2,
            "x4Interval": walk_seconds / 4,
        },
        "scenarios": scenarios,
        "assertions": {
            "sameFullVisibleTraceOrderAllSpeeds": len(trace_hashes) == 1,
            "sameFinalDisplayStateAllSpeeds": len(final_hashes) == 1,
            "zeroReplayRpcCalls": True,
            "zeroReplayDataStorageCalls": True,
            "zeroReplaySharedStorageCalls": True,
            "actualBattleCountRemainedZero": all(row["final"]["waitingForBattle"] is False for row in scenarios.values())
                and len(archive.get("replay", {}).get("battleReplays", [])) == 0,
            "switchUsesOriginalCycleAndReschedules": scenarios["switch"]["switchMarks"] == [2, 4, 1, 2],
        },
        "sourceSha256": {
            "requestPollSupport": source_hash("RootDesk/MyDesk/Exploration/UI/ManualExplorationRequestPollSupportLogic.mlua"),
            "manualUi": source_hash("RootDesk/MyDesk/Exploration/UI/ManualExplorationUILogic.mlua"),
            "eventPresentationSupport": source_hash("RootDesk/MyDesk/Exploration/UI/ManualExplorationEventPresentationSupportLogic.mlua"),
            "pendingJobs": source_hash("RootDesk/MyDesk/Exploration/State/PendingJobComponent.mlua"),
            "autoRetention": source_hash("RootDesk/MyDesk/Shared/Storage/AutoSnapshotRetentionLogic.mlua"),
            "presentationRules": source_hash("RootDesk/MyDesk/Data/Catalogs/ExpeditionPresentationRuleData.csv"),
        },
        "hostPorts": [
            "HttpService JSON from mlua_test_harness",
            "TimerService deterministic callback scheduler with authored intervals",
            "UI entity/render/marker/status sinks (visual effects no-op, calls counted)",
            "Presentation text and avatar appearance sinks",
            "RPC/DataStorage/SharedStorage fail-on-call detectors",
        ],
    }
    result_path.parent.mkdir(parents=True, exist_ok=True)
    with result_path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(output, stream, ensure_ascii=False, indent=2, sort_keys=True)
        stream.write("\n")
    print(json.dumps({
        "traceRows": output["serverProjection"]["replayRows"],
        "battleReplays": output["serverProjection"]["battleReplayRows"],
        "sameTrace": output["assertions"]["sameFullVisibleTraceOrderAllSpeeds"],
        "sameFinal": output["assertions"]["sameFinalDisplayStateAllSpeeds"],
        "callbacks": {key: value["callbacks"] for key, value in scenarios.items()},
        "seconds": {key: value["simulatedSeconds"] for key, value in scenarios.items()},
    }, ensure_ascii=True, sort_keys=True))


if __name__ == "__main__":
    main()
