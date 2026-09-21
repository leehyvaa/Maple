"""Bounded host probe for DB-credit S09/S10 account-save ordering boundaries.

Runs the authored PlayerDBManagerComponent.SaveDomainsAtomicAndWait and
PlayerSaveCoordinatorComponent save/generation methods against one explicit shared
UserDataStorage port. The port can yield or defer a write after returning a timeout
to expose order-sensitive states that *could* matter if native DataStorage permits
those orderings. It is not evidence that MSW permits concurrent sessions or late
commit after timeout, and it does not model a platform exploit.

Official UserDataStorage contract used by this probe:
- TransactSetAndWait(Dictionary<string,string>) has no expected-value parameter.
- UpdateAndWait(key, expectedValue, newValue) is the documented single-key
  conditional update API. This probe does not invent a transactional compare API.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "msw"))

from mlua_test_harness import create_harness


KEYS = ("PendingJobs", "PlayerCore")
PROFILE = "shared-profile"


def lua_to_python(lua, value):
    """Round-trip small probe values through the harness JSON port."""
    return json.loads(lua.globals()._HttpService.JSONEncode(lua.globals()._HttpService, value))


class SessionOrderProbe:
    def __init__(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class("MasterDataValueLogic", {"ContainsEveryKey"})
        self.h.load_class("PlayerSaveCoordinatorComponent")
        self.h.load_class(
            "PlayerDBManagerComponent",
            {"SaveDomainsAtomicAndWait", "BlockUnsafeSaves", "HandleTerminalLoadFailure"},
        )
        self.lua.execute(
            r'''
            coordinatorClass = _PlayerSaveCoordinatorComponent
            managerClass = _PlayerDBManagerComponent
            _PersistenceDomainRegistryLogic.PendingJobsKey = 'PendingJobs'
            _PersistenceDomainRegistryLogic.PlayerCoreKey = 'PlayerCore'
            _PersistenceDomainRegistryLogic.GetStorageKeys = function()
                return {'PendingJobs','PlayerCore'}
            end
            _PersistenceDomainRegistryLogic.GetDescriptor = function(_, key)
                if key == 'PendingJobs' then
                    return {componentType='script.PendingJobComponent', warnBytes=100000, maxBytes=200000}
                end
                if key == 'PlayerCore' then
                    return {componentType='script.PlayerCoreDataComponent', warnBytes=100000, maxBytes=200000}
                end
                return nil
            end
            _PersistenceDomainRegistryLogic.CollectPayloadsResult = function(_, entity, keys)
                local values = {}
                for _, key in ipairs(keys) do
                    local component = key == 'PendingJobs'
                        and entity:GetComponent('script.PendingJobComponent')
                        or entity:GetComponent('script.PlayerCoreDataComponent')
                    if component == nil or component.PayloadJson == nil then
                        return {ok=false,key=key,code='PROBE_COMPONENT_MISSING'}
                    end
                    values[key] = component.PayloadJson
                end
                return {ok=true,values=values}
            end

            -- Published behavior is not asserted. Keeping this false avoids kick side effects
            -- while still executing authored BlockUnsafeSaves state transitions.
            Environment.IsPublishedPlay = function() return false end

            shared = { durable={}, calls={}, late={}, nextMode={} }

            function resetShared()
                shared.durable = {}
                shared.calls = {}
                shared.late = {}
                shared.nextMode = {}
            end

            function copyValues(values)
                local result = {}
                for key, value in pairs(values) do result[key] = value end
                return result
            end

            function keyList(values)
                local result = {}
                for key, _ in pairs(values) do table.insert(result, key) end
                table.sort(result)
                return result
            end

            function commitValues(values, label)
                for key, value in pairs(values) do shared.durable[key] = value end
                table.insert(shared.calls, {event='COMMIT', label=label, values=copyValues(values)})
            end

            storage = {}
            function storage:TransactSetAndWait(values)
                local callIndex = #shared.calls + 1
                local mode = table.remove(shared.nextMode, 1) or 'SUCCESS'
                local captured = copyValues(values)
                table.insert(shared.calls, {event='BEGIN', label='call-'..tostring(callIndex), mode=mode,
                    values=copyValues(captured)})
                if mode == 'YIELD_SUCCESS' then
                    coroutine.yield('STORAGE_PENDING')
                    commitValues(captured, 'call-'..tostring(callIndex))
                    return 0, keyList(captured)
                end
                if mode == 'TIMEOUT_LATE' then
                    table.insert(shared.late, {label='call-'..tostring(callIndex), values=captured})
                    return 1000004, nil
                end
                commitValues(captured, 'call-'..tostring(callIndex))
                return 0, keyList(captured)
            end

            -- These are present only so the authored coordinator can select either API without
            -- inventing any stronger semantics. Scenarios intentionally use two keys, therefore
            -- the actual product path is TransactSetAndWait.
            function storage:BatchSetAndWait(values)
                commitValues(copyValues(values), 'batch')
                return 0, keyList(values)
            end

            function applyLate(index)
                local row = shared.late[index]
                assert(row ~= nil, 'missing late write '..tostring(index))
                commitValues(row.values, row.label..':LATE')
            end

            _DataStorageService = {
                GetUserDataStorage=function(_, profile)
                    assert(profile == 'shared-profile')
                    return storage
                end
            }

            function makeSession(name, pendingBody, coreBody)
                local pending = {PayloadJson=pendingBody}
                local core = {PayloadJson=coreBody}
                local manager = setmetatable({
                    _T={}, RequestReady=true, LoadComplete=true, LoadSucceeded=true,
                    IsLoading=false, AutosaveTimerId=0, LoadAttempt=0,
                }, {__index=managerClass})
                local coordinator = setmetatable({
                    _T={}, DomainGenerations=nil, SavedDomainGenerations=nil,
                    DataGeneration=0, SavedGeneration=0, WriteInProgress=false,
                    OperationInProgress=false, Closing=false,
                }, {__index=coordinatorClass})
                local owner = {
                    Id='entity:'..name,
                    PlayerComponent={ProfileCode='shared-profile',UserId='user:'..name},
                    GetComponent=function(self, typeName)
                        if typeName=='script.PlayerDBManagerComponent' then return manager end
                        if typeName=='script.PlayerSaveCoordinatorComponent' then return coordinator end
                        if typeName=='script.PendingJobComponent' then return pending end
                        if typeName=='script.PlayerCoreDataComponent' then return core end
                        return nil
                    end
                }
                manager.Entity, coordinator.Entity = owner, owner
                coordinator:Initialize()
                return {name=name,owner=owner,manager=manager,coordinator=coordinator,
                    pending=pending,core=core}
            end

            function save(session, reason)
                return session.manager:SaveDomainsAtomicAndWait({'PendingJobs','PlayerCore'}, reason)
            end

            function durableSnapshot()
                return copyValues(shared.durable)
            end
            '''
        )

    def reset(self):
        self.lua.globals().resetShared()

    def make_session(self, name: str, version: str):
        return self.lua.globals().makeSession(
            name,
            json.dumps({"session": name, "version": version, "domain": "PendingJobs"}, separators=(",", ":")),
            json.dumps({"session": name, "version": version, "domain": "PlayerCore"}, separators=(",", ":")),
        )

    def set_modes(self, *modes: str):
        self.lua.globals().shared.nextMode = self.lua.table_from(list(modes))

    def calls(self):
        return lua_to_python(self.lua, self.lua.globals().shared.calls)

    def durable(self):
        return lua_to_python(self.lua, self.lua.globals().durableSnapshot())

    def scenario_local_overlap_guard(self):
        self.reset()
        session = self.make_session("A", "old")
        self.set_modes("YIELD_SUCCESS")
        self.lua.globals().probeSession = session
        self.lua.execute(
            r'''
            localResult1, localResult2 = nil, nil
            localTask = coroutine.create(function() localResult1=save(probeSession,'PROBE_LOCAL_FIRST') end)
            local ok,state=coroutine.resume(localTask)
            assert(ok and state=='STORAGE_PENDING' and probeSession.coordinator.WriteInProgress)
            localResult2=save(probeSession,'PROBE_LOCAL_SECOND')
            assert(localResult2==false and #shared.calls==1)
            assert(coroutine.resume(localTask) and coroutine.status(localTask)=='dead')
            assert(localResult1==true and not probeSession.coordinator.WriteInProgress)
            '''
        )
        return {
            "id": "local_overlap_guard",
            "observed": "second authored save on the same coordinator is rejected while WriteInProgress is true",
            "storageBeginCount": sum(1 for row in self.calls() if row["event"] == "BEGIN"),
            "secondSaveAccepted": bool(self.lua.globals().localResult2),
            "durable": self.durable(),
        }

    def scenario_generation_keeps_newer_mutation_dirty(self):
        self.reset()
        session = self.make_session("A", "v1")
        self.lua.globals().probeSession = session
        self.lua.execute("probeSession.coordinator:MarkDomainDirty('PendingJobs')")
        self.set_modes("YIELD_SUCCESS", "SUCCESS")
        self.lua.execute(
            r'''
            genFirst=nil
            genTask=coroutine.create(function() genFirst=save(probeSession,'PROBE_GEN_FIRST') end)
            assert(coroutine.resume(genTask))
            probeSession.pending.PayloadJson='{"session":"A","version":"v2","domain":"PendingJobs"}'
            probeSession.coordinator:MarkDomainDirty('PendingJobs')
            assert(coroutine.resume(genTask) and genFirst==true)
            genDirtyAfterFirst=probeSession.coordinator:IsDirty()
            assert(genDirtyAfterFirst)
            genSecond=save(probeSession,'PROBE_GEN_SECOND')
            assert(genSecond==true and not probeSession.coordinator:IsDirty())
            '''
        )
        return {
            "id": "generation_retains_inflight_mutation",
            "observed": "generation mismatch leaves the newer in-memory mutation dirty after the older write ACK",
            "dirtyAfterOlderAck": bool(self.lua.globals().genDirtyAfterFirst),
            "finalDurable": self.durable(),
            "commitOrder": [row["label"] for row in self.calls() if row["event"] == "COMMIT"],
        }

    def scenario_two_sessions_stale_completion(self):
        self.reset()
        a = self.make_session("A", "old-A")
        b = self.make_session("B", "new-B")
        self.lua.globals().sessionA, self.lua.globals().sessionB = a, b
        self.set_modes("YIELD_SUCCESS", "SUCCESS")
        self.lua.execute(
            r'''
            crossA=nil
            crossTask=coroutine.create(function() crossA=save(sessionA,'PROBE_CROSS_A') end)
            local ok,state=coroutine.resume(crossTask)
            assert(ok and state=='STORAGE_PENDING' and sessionA.coordinator.WriteInProgress)
            crossB=save(sessionB,'PROBE_CROSS_B')
            assert(crossB==true)
            durableAfterB=durableSnapshot()
            assert(coroutine.resume(crossTask) and crossA==true)
            durableAfterA=durableSnapshot()
            '''
        )
        after_b = lua_to_python(self.lua, self.lua.globals().durableAfterB)
        after_a = lua_to_python(self.lua, self.lua.globals().durableAfterA)
        stale_overwrite = after_b.get("PendingJobs") != after_a.get("PendingJobs") and '"session":"A"' in after_a.get("PendingJobs", "")
        assert stale_overwrite, (after_b, after_a)
        return {
            "id": "two_sessions_completion_order",
            "nativeAssumption": "two independent server account instances for one ProfileCode may overlap and their TransactSet completions may arrive B then A",
            "observedConditionalCounterexample": "older A can overwrite newer B because local WriteInProgress/generations are not shared",
            "durableAfterB": after_b,
            "durableAfterLateA": after_a,
            "commitOrder": [row["label"] for row in self.calls() if row["event"] == "COMMIT"],
        }

    def scenario_timeout_blocks_same_session(self):
        self.reset()
        a = self.make_session("A", "timeout-A")
        self.lua.globals().sessionA = a
        self.set_modes("TIMEOUT_LATE", "SUCCESS")
        self.lua.execute(
            r'''
            timeoutFirst=save(sessionA,'PROBE_TIMEOUT_A')
            timeoutCallCount=#shared.calls
            timeoutSecond=save(sessionA,'PROBE_TIMEOUT_A_RETRY')
            assert(timeoutFirst==false and timeoutSecond==false)
            assert(#shared.calls==timeoutCallCount)
            assert(not sessionA.manager.RequestReady and not sessionA.manager.LoadComplete and not sessionA.manager.LoadSucceeded)
            '''
        )
        return {
            "id": "timeout_closes_same_session",
            "observed": "authored BlockUnsafeSaves closes the timed-out manager and a same-session retry does not reach storage",
            "storageEventsAfterRetry": len(self.calls()),
            "managerReady": bool(a.manager.RequestReady),
            "pendingLateCount": len(lua_to_python(self.lua, self.lua.globals().shared.late)),
        }

    def scenario_timeout_late_after_new_session(self):
        self.reset()
        a = self.make_session("A", "timeout-old-A")
        b = self.make_session("B", "fresh-new-B")
        self.lua.globals().sessionA, self.lua.globals().sessionB = a, b
        self.set_modes("TIMEOUT_LATE", "SUCCESS")
        self.lua.execute(
            r'''
            lateA=save(sessionA,'PROBE_TIMEOUT_A')
            assert(lateA==false and #shared.late==1)
            lateB=save(sessionB,'PROBE_FRESH_B')
            assert(lateB==true)
            durableBeforeLate=durableSnapshot()
            applyLate(1)
            durableAfterLate=durableSnapshot()
            '''
        )
        before = lua_to_python(self.lua, self.lua.globals().durableBeforeLate)
        after = lua_to_python(self.lua, self.lua.globals().durableAfterLate)
        stale_overwrite = '"session":"B"' in before.get("PendingJobs", "") and '"session":"A"' in after.get("PendingJobs", "")
        assert stale_overwrite, (before, after)
        return {
            "id": "timeout_late_completion_after_fresh_session",
            "nativeAssumption": "a timed-out TransactSet may commit later, after another server session has already completed a newer save",
            "observedConditionalCounterexample": "the late old payload overwrites the newer session because TransactSet has no expected-value fence",
            "beforeLateCompletion": before,
            "afterLateCompletion": after,
            "commitOrder": [row["label"] for row in self.calls() if row["event"] == "COMMIT"],
        }

    def scenario_timeout_late_before_new_session(self):
        self.reset()
        a = self.make_session("A", "timeout-old-A")
        b = self.make_session("B", "fresh-new-B")
        self.lua.globals().sessionA, self.lua.globals().sessionB = a, b
        self.set_modes("TIMEOUT_LATE", "SUCCESS")
        self.lua.execute(
            r'''
            orderedA=save(sessionA,'PROBE_TIMEOUT_A')
            assert(orderedA==false and #shared.late==1)
            applyLate(1)
            orderedB=save(sessionB,'PROBE_FRESH_B')
            assert(orderedB==true)
            orderedFinal=durableSnapshot()
            '''
        )
        final = lua_to_python(self.lua, self.lua.globals().orderedFinal)
        assert '"session":"B"' in final.get("PendingJobs", ""), final
        return {
            "id": "timeout_late_completion_before_fresh_session",
            "nativeAssumption": "same synthetic timeout, but the old write completes before the replacement session writes",
            "observed": "newer B wins when its write is last; safety therefore depends on native/session ordering not represented by local guards",
            "finalDurable": final,
            "commitOrder": [row["label"] for row in self.calls() if row["event"] == "COMMIT"],
        }

    def run(self):
        scenarios = [
            self.scenario_local_overlap_guard(),
            self.scenario_generation_keeps_newer_mutation_dirty(),
            self.scenario_two_sessions_stale_completion(),
            self.scenario_timeout_blocks_same_session(),
            self.scenario_timeout_late_after_new_session(),
            self.scenario_timeout_late_before_new_session(),
        ]
        return {
            "probe": "credit_session_order_probe",
            "scenarioCount": len(scenarios),
            "scope": {
                "authored": [
                    "PlayerDBManagerComponent.SaveDomainsAtomicAndWait",
                    "PlayerDBManagerComponent.BlockUnsafeSaves",
                    "PlayerSaveCoordinatorComponent.SaveAtomicKeysAndWait/RunSerializedSave/WriteAtomicKeysAndWait",
                    "PlayerSaveCoordinatorComponent generation snapshot/acknowledgement",
                ],
                "ports": [
                    "native UserDataStorage transport and completion ordering",
                    "JSON serialization",
                    "account entity/component lookup and persistence payload collection",
                ],
                "notClaimed": [
                    "MSW permits two live server sessions for one ProfileCode",
                    "MSW commits TransactSet after returning timeout",
                    "native DataStorage ordering, exploitability, or production race reproduction",
                ],
            },
            "officialApiConstraint": {
                "TransactSetAndWait": "multi-key atomic set; no expectedValue argument in UserDataStorage definition",
                "UpdateAndWait": "single-key expectedValue conditional update; UpdateApiFailed(2000000) on mismatch",
                "inventedTransactionalCompare": False,
            },
            "scenarios": scenarios,
            "findings": {
                "localGuards": "same-instance overlap is blocked and in-flight generation changes remain dirty",
                "crossInstanceGap": "those guards are instance-local; under overlapping-session ordering the shared port accepts both authored writes",
                "timeoutGap": "BlockUnsafeSaves prevents same-session replay, but cannot retract a backend write that the caller already issued",
                "decisionBoundary": "S09/S10 can be closed without a product change only if native tests establish sufficient session exclusivity and timeout completion ordering",
            },
            "minimalDesignOptions": [
                {
                    "option": "keep_current_if_native_contract_is_strong_enough",
                    "condition": "native play proves one authoritative account writer at a time and/or proves a timed-out TransactSet cannot later overwrite a replacement session",
                    "productChange": "none",
                },
                {
                    "option": "single_key_writer_lease_or_epoch",
                    "api": "documented UpdateAndWait on one coordination key",
                    "limit": "can fence admission between sessions, but by itself cannot cancel an already-issued stale multi-key TransactSet after lease handoff",
                },
                {
                    "option": "versioned_payloads_plus_conditional_head",
                    "api": "write versioned payload keys, then publish one head with documented UpdateAndWait",
                    "benefit": "a stale payload write cannot replace the current head",
                    "cost": "larger schema/migration/read/write/GC change; requires credit and recovery proof before adoption",
                },
            ],
        }


def main():
    probe = SessionOrderProbe()
    report = probe.run()
    report["selfSha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
