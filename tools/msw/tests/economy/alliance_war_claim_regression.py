"""Alliance-war delivery replay through authored RPC/application and Lua 5.4.

Personal storage/JSON/Entity and shared CAS are explicit ports. Shared command
and claim-domain logic execute; unrelated succession/activity/DTO adapters are
isolated. No Maker build, native storage atomicity, or real RPC is exercised.
"""
import csv
import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SPEC = importlib.util.spec_from_file_location(
    "alliance_login_fixture",
    ROOT / "tools/msw/tests/storage/login_hook_failure_regression.py",
)
FIXTURE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(FIXTURE)


class AllianceWarClaimRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        FIXTURE.LoginHookFailureRegression.setUpClass()
        cls.h, cls.lua = FIXTURE.LoginHookFailureRegression.h, FIXTURE.LoginHookFailureRegression.lua
        cls.clock = cls.h.load_class("UtcSchedulePolicyLogic")
        # Run the authored authorization gate; alliance-war claim is not a restricted scope.
        cls.h.load_class("OperatorRestrictionLogic", {"Check"})
        cls.h.load_class("CalendarRuleCatalogLogic", {"GetUtcWeekIndex"})
        cls.h.load_class("EndgameAllianceCommandLogic")
        cls.h.load_class("AllianceLogic", {"ClaimWarResult"})
        cls.h.load_class("AllianceWarDomainLogic", {"ClaimWarResult"})
        cls.score_projection = cls.h.load_class("AllianceProjectionDomainLogic", {"BuildWarScoreDto"})

        def rows(name):
            with (ROOT / "RootDesk/MyDesk/Data/Catalogs" / name).open(
                encoding="utf-8-sig", newline=""
            ) as stream:
                return list(csv.DictReader(stream))

        cls.limit = next(int(row["numberValue"]) for row in rows(
            "PersistenceRuntimePolicyData.csv"
        ) if row["policyKey"] == "RESOURCE_OPERATION_HISTORY_MAX")
        cls.divisor = next(int(row["numberValue"]) for row in rows(
            "AllianceWarScoringData.csv"
        ) if row["ruleId"] == "WAR_REWARD_DIVISOR")
        cls.wallet_keys = {
            row["itemId"]: True for row in rows("ResourceLedgerData.csv")
            if row["enabled"] == "true" and row["store"] == "WALLET"
        }
        cls.poll_policy = {
            row["policyKey"]: int(row["numberValue"]) for row in rows("PersistenceRuntimePolicyData.csv")
            if row["policyKey"] in ("CLIENT_LOAD_POLL_MAX_ATTEMPTS", "CLIENT_LOAD_POLL_DELAY_MS")
        }
        cls.event_retained = next(int(row['numberValue']) for row in rows('AllianceRuleData.csv')
                                  if row['ruleId'] == 'EVENT_LOG_RETAINED')

    def setUp(self):
        FIXTURE.LoginHookFailureRegression().setUp()
        # Load-poll transport is outside the war-claim fixture; keep its policy port data-backed.
        self.lua.globals().war_poll_policy = self.lua.table_from(self.poll_policy)
        self.lua.globals().war_event_retained = self.event_retained
        self.lua.execute("""
            _PersistenceDomainRegistryLogic.QuestProgressKey='QuestProgress'
            _PersistenceDomainRegistryLogic.AchievementProgressKey='AchievementProgress'
            _PersistenceDomainRegistryLogic.GameplayFactOutboxKey='GameplayFactOutbox'
            _PersistenceDomainRegistryLogic.ActiveRunKey='ActiveRun'
            _PersistenceDomainRegistryLogic.PendingJobsKey='PendingJobs'
            _PersistenceRuntimePolicyCatalogLogic.GetClientLoadPollPolicy=function()
                return {maxAttempts=war_poll_policy.CLIENT_LOAD_POLL_MAX_ATTEMPTS,
                    delayMs=war_poll_policy.CLIENT_LOAD_POLL_DELAY_MS,
                    millisecondsPerSecond=authoredCombatRuntimeRules.MILLISECONDS_PER_SECOND}
            end
        """)
        self.lua.globals().probe_clock = self.clock
        self.lua.globals().probe_limit = self.limit
        self.lua.globals().probe_divisor = self.divisor
        self.lua.globals().probe_wallet_keys = self.lua.table_from(self.wallet_keys)
        self.lua.globals().probe_score_projection = self.score_projection
        self.lua.execute(r"""
            _UtcSchedulePolicyLogic = probe_clock
            DateTime = {UtcNow={Elapsed=62135596800000 + 20000*86400000 + 1000}}
            _PersistenceRuntimePolicyCatalogLogic.GetInteger = function(self, key)
                assert(key == "RESOURCE_OPERATION_HISTORY_MAX")
                return probe_limit
            end
            _PersistenceDomainRegistryLogic.ResourcesKey = "Resources"
            _PersistenceDomainRegistryLogic.GetStorageKeys = function() return {"Resources"} end
            resources = setmetatable({Entity=owner}, {__index=_PlayerResourceComponent})
            components["script.PlayerResourceComponent"] = resources
            resources:ReplaceData({
                schemaVersion=4, dataVersion=1, gold=100, wallet={expedition_token=100},
                appliedOps={schemaVersion=1}, appliedOpOrder={"__ORDER_SENTINEL__"},
                convenience={schemaVersion=1, cosmetics={schemaVersion=1}}
            })
            before = resources.PayloadJson
            durable = before
            mode, shared_mode = "OK", "OK"
            manager.RequestReady, manager.LoadComplete, manager.LoadSucceeded = true, true, true
            manager.IsLoading = false
            coordinator:Initialize()
            _ResourceLedgerCatalogLogic = {AcceptsIntoStore=function(self, store, key)
                return store == "WALLET" and probe_wallet_keys[key] == true
            end}
            _PersistenceDomainRegistryLogic.CollectPayloadsResult = function(self, entity, keys)
                assert(#keys == 1 and keys[1] == "Resources")
                if mode == "CODEC" then
                    return {ok=false, key="Resources", code="PROBE_CODEC_REFUSAL"}
                end
                return {ok=true, values={Resources=resources.PayloadJson}}
            end
            _DataStorageService = {GetUserDataStorage=function(self, profile)
                assert(profile == "login-test-profile")
                return {TransactSetByInfoAndWait=function(self, tagged)
                    local values, infos = {}, {}
                    for info, raw in pairs(tagged) do
                        assert(type(info) == "table" and type(info.Key) == "string")
                        values[info.Key] = raw
                        table.insert(infos, info)
                    end
                    writes = writes + 1
                    assert(values.Resources ~= nil)
                    if mode == "EXCEPTION" then error("personal exception before commit") end
                    if mode == "ERROR" then return 1000001, nil end
                    durable = values.Resources
                    durable_tagged_values = values
                    if mode == "EXCEPTION_COMMITTED" then error("personal exception after commit") end
                    if mode == "ERROR_COMMITTED" then return 1000001, nil end
                    if mode == "ACK_COMMITTED" then return 0, {} end
                    assert(mode == "OK")
                    return 0, infos
                end}
            end}
            _AllianceCatalogLogic = {GetRuleInteger=function(_,key)
                assert(key=='EVENT_LOG_RETAINED');return war_event_retained
            end,GetWarScoringSnapshot=function()
                return {WAR_REWARD_DIVISOR=probe_divisor}
            end}
            -- The selected aggregate has already completed unrelated succession/activity work.
            -- These same out-of-scope ports now live behind the extracted owners;
            -- the RPC, application, war-claim domain and persistence still execute unchanged.
            _AllianceAggregatePolicyLogic = {EnsureSchema = function(self, data) return data end}
            _AllianceOwnershipDomainLogic = {
                EnsureSuccessionState = function() return {mutated=false} end,
                EvaluateAutoSuccession = function() return {mutated=false} end,
                TouchMemberActivity = function() return false end
            }
            _AllianceProjectionDomainLogic = {BuildClientDto = function() return {allianceId="probe-alliance"} end}
            _AllianceProjectionDomainLogic.BuildWarDto = function(self, dispatch)
                return {warId=dispatch.warId, status=dispatch.status}
            end
            _AllianceProjectionDomainLogic.BuildWarScoreDto = function(self, score)
                return probe_score_projection:BuildWarScoreDto(score)
            end
            shared_writes, shared_version = 0, 0
            function seed_war(preserveExisting)
                local currentWeek = _CalendarRuleCatalogLogic:GetUtcWeekIndex(DateTime.UtcNow.Elapsed)
                local nextWar = "W" .. tostring(currentWeek - 1)
                local aggregate = preserveExisting and _HttpService:JSONDecode(shared_durable) or {
                    allianceId="probe-alliance", status="ACTIVE",
                    members={["login-test-profile"]={publicId="public-user", role="OWNER"}},
                    warOrder={}, warDispatches={schemaVersion=1}
                }
                assert(aggregate.warDispatches[nextWar] == nil)
                aggregate.warDispatches[nextWar] = {
                    warId=nextWar, status="SIMULATED", parties={{memberPublicId="public-user"}},
                    eventLog={}, eventSequence=0,
                    partiesByMember={["login-test-profile"]="public-user"},
                    personalClaims={schemaVersion=1},
                    personalScores={["public-user"]={total=10*probe_divisor}}
                }
                table.insert(aggregate.warOrder, 1, nextWar)
                war = nextWar
                reward_key = "alliance-war:probe-alliance:" .. war
                shared_durable = _HttpService:JSONEncode(aggregate)
            end
            seed_war()
            _SharedEndgameStorageLogic = {
                GetMaxCasRetries=function() return 3 end,
                IsDurableRelease=function() return true end,
                GetAlliance=function(self, id)
                    assert(id == "probe-alliance")
                    return {ok=true, durable=true, token=tostring(shared_version),
                        alliance=_HttpService:JSONDecode(shared_durable)}
                end,
                CompareAndSwapAlliance=function(self, id, token, data)
                    assert(id == "probe-alliance" and token == tostring(shared_version))
                    shared_writes = shared_writes + 1
                    if shared_mode == "ERROR" then return {ok=false, code="ALLIANCE_UPDATE_1000001"} end
                    if shared_mode == "EXCEPTION" then error("shared exception before commit") end
                    shared_durable = _HttpService:JSONEncode(data)
                    shared_version = shared_version + 1
                    if shared_mode == "ERROR_COMMITTED" then return {ok=false, code="ALLIANCE_UPDATE_1000001"} end
                    if shared_mode == "EXCEPTION_COMMITTED" then error("shared exception after commit") end
                    assert(shared_mode == "OK")
                    return {ok=true, durable=true, token=tostring(shared_version)}
                end
            }
            _SharedStoragePolicyCatalogLogic = {
                WaitBeforeCasRetry=function() error("unexpected conflict") end
            }
            bridge = setmetatable({Entity=owner, SecurityReady=true, _T={}},
                {__index=_GameRequestBridgeComponent})
            components["script.GameRequestBridgeComponent"] = bridge
            components["script.PlayerIdentityComponent"] = {MatchesCurrentPlayer=function() return true end}
            _ProjectReadinessLogic = {EnsureReady=function() return true end}
            _UserService.GetUserEntityByUserId = function(self, userId)
                return userId == owner.PlayerComponent.UserId and owner or nil
            end
            _GameRequestBridgeSupportLogic._T = {}
            _GameRequestBridgeSupportLogic.AdmitRequest = function() return true end
            owner.Id = "alliance-claim-probe"
            senderUserId = owner.PlayerComponent.UserId
            responses = {}
            bridge.SendTrackedResult = function(self, operation, ok, code, message, raw, version, action, user)
                assert(operation == "AllianceWarClaim" and user == senderUserId)
                table.insert(responses, {ok=ok, code=code, raw=raw, action=action})
            end
            function claim(action, expect_no_response, requestedWarId)
                local count = #responses
                local id = action or "claim-action-0001"
                _GameRequestBridgeAllianceLogic:RequestClaimAllianceWar(
                    bridge, "probe-alliance", id, requestedWarId or war)
                assert(not coordinator.OperationInProgress and not coordinator.WriteInProgress)
                if expect_no_response then
                    assert(#responses == count)
                    return nil
                end
                assert(#responses == count + 1, table.concat(test_logs, "\n"))
                local result = responses[#responses]
                assert(result.action == id)
                if result.raw ~= "" then result.payload = _HttpService:JSONDecode(result.raw) end
                return result
            end
            function reload_personal()
                resources:RestorePayload(durable)
                -- A fresh load starts without the previous session's scoped write barrier.
                coordinator._T, manager._T = {}, {}
                manager.RequestReady, manager.LoadComplete, manager.LoadSucceeded = true, true, true
                manager.IsLoading = false
                coordinator.Closing, coordinator.OperationInProgress, coordinator.WriteInProgress = false, false, false
                coordinator:Initialize()
            end
            function assert_paid(balance)
                -- The personal war reward is gold; unrelated wallet operations never touch it.
                assert(resources:GetData().gold == balance)
                assert(resources:GetData().appliedOps[reward_key] == true)
                local dispatch = _HttpService:JSONDecode(shared_durable).warDispatches[war]
                assert(dispatch.personalClaims["public-user"].reward == 10)
            end
            function unrelated_operations(count)
                for n=1,count do
                    local result = resources:AddWalletOnce("probe-normal:" .. n, {expedition_token=1})
                    assert(result.ok and result.mutated)
                end
            end
        """)

    def test_former_member_reads_only_confirmed_unpaid_claim_after_recreation(self):
        self.lua.execute("""
            local oldWeek = _CalendarRuleCatalogLogic:GetUtcWeekIndex(DateTime.UtcNow.Elapsed) - 1
            local oldWar = "W" .. tostring(oldWeek)
            local aggregate = _HttpService:JSONDecode(shared_durable)
            aggregate.members = {["new-owner"]={publicId="new-public", role="OWNER"}}
            aggregate.warOrder = {oldWar}
            aggregate.warDispatches = {schemaVersion=1, [oldWar]={
                warId=oldWar, status="SIMULATED",
                partiesByMember={["login-test-profile"]="public-user"},
                personalClaims={["public-user"]={reward=10, operationId="frozen-claim"}}
            }}
            shared_durable = _HttpService:JSONEncode(aggregate)
            _AllianceProjectionDomainLogic.BuildClientDto = function(self, data, viewer)
                return {allianceId=data.allianceId, status=data.status,
                    viewerRole=data.members[viewer] ~= nil and "MEMBER" or "", wars={}}
            end
            local result = _EndgameApplicationLogic:GetAlliance(owner, "probe-alliance")
            assert(result.ok and result.alliance.recoveryOnly == true)
            assert(result.alliance.status == "ACTIVE" and result.alliance.viewerRole == "")
            assert(#result.alliance.members == 0 and #result.alliance.wars == 1)
            assert(result.alliance.wars[1].warId == oldWar)
            assert(result.alliance.claimWarId == oldWar)
            assert(result.alliance.treasury == nil and result.alliance.identity == nil)
            assert(shared_writes == 0 and writes == 0)

            aggregate.status = "DISSOLVED"
            shared_durable = _HttpService:JSONEncode(aggregate)
            local dissolved = _EndgameApplicationLogic:GetAlliance(owner, "probe-alliance")
            assert(dissolved.ok and dissolved.alliance.recoveryOnly == true)
            assert(dissolved.alliance.status == "DISSOLVED")
            aggregate.status = "ACTIVE"
            shared_durable = _HttpService:JSONEncode(aggregate)
        """)

    def test_recovery_query_rejects_wrong_owner_unconfirmed_and_paid_claims(self):
        self.lua.execute("""
            local currentWeek = _CalendarRuleCatalogLogic:GetUtcWeekIndex(DateTime.UtcNow.Elapsed)
            local oldWar = "W" .. tostring(currentWeek - 1)
            local aggregate = _HttpService:JSONDecode(shared_durable)
            aggregate.members = {["new-owner"]={publicId="new-public", role="OWNER"}}
            aggregate.warOrder = {oldWar}
            aggregate.warDispatches = {schemaVersion=1, [oldWar]={
                warId=oldWar, status="SIMULATED",
                partiesByMember={["login-test-profile"]="public-user"},
                personalClaims={["public-user"]={reward=10, operationId="frozen-claim"}}
            }}
            _AllianceProjectionDomainLogic.BuildClientDto = function(self, data, viewer)
                return {allianceId=data.allianceId, status=data.status,
                    viewerRole=data.members[viewer] ~= nil and "MEMBER" or "", wars={}}
            end
            local function read()
                shared_durable = _HttpService:JSONEncode(aggregate)
                return _EndgameApplicationLogic:GetAlliance(owner, "probe-alliance")
            end
            local other = {PlayerComponent={ProfileCode="wrong-profile"}}
            other.GetComponent = function() return resources end
            shared_durable = _HttpService:JSONEncode(aggregate)
            local wrong = _EndgameApplicationLogic:GetAlliance(other, "probe-alliance")
            assert(wrong.ok and wrong.alliance.recoveryOnly ~= true and wrong.alliance.claimWarId == "")

            aggregate.warDispatches[oldWar].personalClaims["public-user"] = nil
            local unconfirmed = read()
            assert(unconfirmed.ok and unconfirmed.alliance.recoveryOnly ~= true)
            aggregate.warDispatches[oldWar].personalClaims["public-user"] =
                {reward=10, operationId="frozen-claim"}
            aggregate.warOrder = {"W" .. tostring(currentWeek)}
            local current = read()
            assert(current.ok and current.alliance.recoveryOnly ~= true)
            aggregate.warOrder = {oldWar}

            local personal = resources:CreateWorkingCopy()
            personal.appliedOps["alliance-war:probe-alliance:" .. oldWar] = true
            resources:ReplaceData(personal)
            local paid = read()
            assert(paid.ok and paid.alliance.recoveryOnly ~= true)
            assert(shared_writes == 0 and writes == 0)
        """)

    def test_current_week_war_remains_closed_to_claim(self):
        self.lua.execute("""
            local currentWar = _EndgameApplicationLogic:CurrentAllianceWarId()
            local aggregate = _HttpService:JSONDecode(shared_durable)
            aggregate.warDispatches[currentWar] = aggregate.warDispatches[war]
            aggregate.warDispatches[war] = nil
            aggregate.warDispatches[currentWar].warId = currentWar
            aggregate.warOrder = {currentWar}
            shared_durable = _HttpService:JSONEncode(aggregate)
            local rejected = claim("claim-open-week-0001", false, currentWar)
            assert(not rejected.ok and rejected.code == "WAR_RECRUITMENT_OPEN")
            assert(shared_writes == 0 and writes == 0 and resources.PayloadJson == before)
        """)

    def test_nonparticipant_cannot_claim_completed_war(self):
        self.lua.execute("""
            local aggregate = _HttpService:JSONDecode(shared_durable)
            aggregate.warDispatches[war].partiesByMember = {}
            shared_durable = _HttpService:JSONEncode(aggregate)
            local rejected = claim("claim-nonparticipant-0001")
            assert(not rejected.ok and rejected.code == "WAR_NOT_PARTICIPANT")
            assert(shared_writes == 0 and writes == 0 and resources.PayloadJson == before)
        """)

    def test_claimed_war_receipt_survives_count_trim_and_reload(self):
        self.lua.execute("""
            local first = claim()
            assert(first.ok, tostring(first.code) .. " | " .. table.concat(test_logs, " | "))
            unrelated_operations(probe_limit)
            assert(resources:GetData().appliedOps[reward_key] == true,
                "replayable war receipt was evicted by ordinary operations")
            manager:MarkDomainsDirty({"Resources"})
            assert(manager:SaveDomainsAtomicAndWait({"Resources"}, "PROBE_OTHER_OPERATIONS"))
            reload_personal()
            local saved_writes = writes
            local duplicate = claim("claim-action-0002")
            assert(duplicate.ok and duplicate.payload.duplicate and duplicate.payload.personalSaveOk)
            assert_paid(110)
            assert(writes == saved_writes and shared_writes == 1)
        """)

    def test_claimed_war_receipt_survives_real_resource_byte_watermark(self):
        self.lua.execute("""
            assert(claim().ok)
            unrelated_operations(10)
            local draft = resources:CreateWorkingCopy()
            local warn = test_descriptors.Resources.warnBytes
            local n = 0
            while #_HttpService:JSONEncode(draft) <= warn + 10 do
                n = n + 1
                draft.convenience.cosmetics["probe-cosmetic-" .. n .. string.rep("x", 35)] = true
            end
            resources:ReplaceData(draft)
            assert(#resources.PayloadJson < test_descriptors.Resources.maxBytes)
            manager:MarkDomainsDirty({"Resources"})
            assert(manager:SaveDomainsAtomicAndWait({"Resources"}, "PROBE_BYTE_PRESSURE"))
            assert(resources:GetData().appliedOps[reward_key] == true,
                "replayable war receipt was evicted at the byte watermark")
            assert(#resources.PayloadJson < warn)
            reload_personal()
            local saved_writes = writes
            assert(claim("claim-action-0002").ok)
            assert_paid(110)
            assert(writes == saved_writes)
        """)

    def test_prior_week_receipt_remains_pinned_and_new_week_can_pay(self):
        self.lua.execute("""
            assert(claim().ok)
            local previous_key = reward_key
            local previous_war = war
            unrelated_operations(probe_limit)
            DateTime.UtcNow.Elapsed = DateTime.UtcNow.Elapsed + 604800000
            local another = resources:AddWalletOnce("probe-next-week", {expedition_token=1})
            assert(another.ok and resources:GetData().appliedOps[previous_key] == true)
            local duplicate = claim("claim-old-week-0001", false, previous_war)
            assert(duplicate.ok and duplicate.payload.duplicate)
            assert_paid(110)
            seed_war(true)
            assert(claim("claim-next-week-0002").ok)
            assert_paid(120)
            assert(resources:GetData().appliedOps[previous_key] == true)
        """)

    def test_inflight_prior_week_replay_checks_receipt_before_cleanup(self):
        self.lua.execute("""
            assert(claim().ok)
            unrelated_operations(probe_limit)
            local load = _SharedEndgameStorageLogic.GetAlliance
            _SharedEndgameStorageLogic.GetAlliance = function(self, id)
                -- The requested completed war remains bound across this storage wait.
                DateTime.UtcNow.Elapsed = DateTime.UtcNow.Elapsed + 604800000
                _SharedEndgameStorageLogic.GetAlliance = load
                return load(self, id)
            end
            local saved_writes = writes
            local duplicate = claim("claim-boundary-0001")
            assert(duplicate.ok and duplicate.payload.duplicate)
            assert_paid(110)
            assert(writes == saved_writes and shared_writes == 1)
            local old_key = reward_key
            assert(resources:AddWalletOnce("probe-after-boundary", {expedition_token=1}).ok)
            assert(resources:GetData().appliedOps[old_key] == true)
        """)

    def test_personal_failures_restore_and_replay_once(self):
        for mode in ("CODEC", "ERROR", "ERROR_COMMITTED", "ACK_COMMITTED",
                     "EXCEPTION", "EXCEPTION_COMMITTED"):
            with self.subTest(mode=mode):
                self.setUp()
                self.lua.globals().mode = mode
                self.lua.execute("""
                    local failed = claim()
                    assert(not failed.ok and failed.code == "PARTIAL_SAVE")
                    assert(failed.payload.retryable and not failed.payload.personalSaveOk)
                    assert(resources.PayloadJson == before and shared_writes == 1)
                    if mode == "CODEC" then
                        assert(writes == 0 and manager.RequestReady)
                    else
                        -- f1142b5a6: an uncertain personal write keeps the loaded session and
                        -- isolates only the written domain until it is reconciled.
                        assert(writes == 1 and manager.RequestReady
                            and manager.LoadComplete and manager.LoadSucceeded)
                        assert(not coordinator:CanWriteDomains({"Resources"}))
                        local blocked = claim("claim-blocked-0001")
                        assert(not blocked.ok and (blocked.code == "PERSISTENCE_DOMAIN_UNAVAILABLE"
                            or blocked.code == "LOAD_NOT_READY"), tostring(blocked.code))
                        assert(writes == 1 and shared_writes == 1)
                    end
                    local committed = mode:find("COMMITTED", 1, true) ~= nil
                    local expected_writes = (mode == "CODEC" or committed) and 1 or 2
                    if mode ~= "CODEC" then reload_personal() end
                    mode = "OK"
                    local retried = claim("claim-retry-0001")
                    assert(retried.ok and retried.payload.personalSaveOk)
                    assert_paid(110)
                    assert(writes == expected_writes)
                    local saved_writes = writes
                    assert(claim("claim-retry-0002").ok)
                    assert_paid(110)
                    assert(writes == saved_writes and shared_writes == 1)
                """)

    def test_shared_cas_failures_never_publish_personal_success(self):
        for mode in ("ERROR", "ERROR_COMMITTED", "EXCEPTION", "EXCEPTION_COMMITTED"):
            with self.subTest(mode=mode):
                self.setUp()
                self.lua.globals().shared_mode = mode
                self.lua.execute("""
                    local exception = shared_mode:find("EXCEPTION", 1, true) ~= nil
                    local failed = claim(nil, exception)
                    if exception then
                        -- f1142b5a6: an unknown request outcome now isolates the request's domains
                        -- (scoped barrier) instead of dropping the whole loaded session.
                        assert(manager.RequestReady and manager.LoadComplete and manager.LoadSucceeded)
                        assert(not coordinator:CanWriteDomains({"Resources"}))
                    else
                        assert(not failed.ok and failed.code == "ALLIANCE_UPDATE_1000001")
                    end
                    assert(resources.PayloadJson == before and writes == 0)
                    if exception then reload_personal() end
                    shared_mode = "OK"
                    assert(claim("claim-retry-0001").ok)
                    assert_paid(110)
                    local saved_writes = writes
                    assert(claim("claim-retry-0002").ok)
                    assert_paid(110)
                    assert(writes == saved_writes)
                """)

    def test_unready_rpc_does_not_claim_shared_or_personal(self):
        for flag in ("RequestReady", "LoadComplete", "LoadSucceeded"):
            with self.subTest(flag=flag):
                self.setUp()
                self.lua.globals().gate = flag
                self.lua.execute("""
                    manager[gate] = false
                    local failed = claim()
                    assert(not failed.ok and failed.code == "LOAD_NOT_READY")
                    assert(resources.PayloadJson == before and writes == 0 and shared_writes == 0)
                    manager[gate] = true
                    assert(claim("claim-ready-0001").ok)
                    assert_paid(110)
                """)


if __name__ == "__main__":
    unittest.main()
