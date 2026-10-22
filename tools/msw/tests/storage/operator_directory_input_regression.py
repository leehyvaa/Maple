"""Operator directory rejects malformed filter shapes at the request boundary."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))

from mlua_test_harness import create_harness


class OperatorDirectoryInputRegressionTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()

        # These extracted production helpers are dependencies of the directory boundary.
        self.h.load_class("OperatorProfileCodeLogic")
        self.h.load_class("OperatorFeatureGateSupportLogic")
        self.h.load_class("RequestPayloadCodecLogic", {"IsRequestEnvelope", "DecodeRequestJson"})
        self.h.load_class(
            "GameRequestBridgeSupportLogic",
            {"AuthorizeRead", "ConsumeRequestToken", "AdmitRequest", "IsCallerBridge", "RunRequest"},
        )
        self.h.load_class("GameRequestBridgeOperatorLogic", {"ListPlayers"})
        self.h.load_class("PlayerSaveCoordinatorComponent", {"RunAccountOperation"})
        self.h.load_class("OperatorAccountFieldCatalogLogic")
        self.h.load_class("OperatorInspectionPolicyLogic", {"IsProfileCode"})
        self.h.load_class("OperatorPlayerDirectoryLogic")
        self.h.lua.execute(
            r'''
            -- Resilience policy flags read the memory cache; a cold cache keeps the exception
            -- restore guard OFF, so an application exception must still block unsafe saves.
            _OperationalFlagLogic = { IsFeatureEnabled = function() return true end,
                IsCachedFeatureEnabled = function() return false end }
            _OperatorAuthorizationLogic = { HasCapability = function() return true end,
                ResolveCapability = function() return {ok=true,code='OK'} end }
            local loadPollPolicy = _PersistenceRuntimePolicyCatalogLogic:GetClientLoadPollPolicy()
            _PersistenceRuntimePolicyCatalogLogic = {
                GetClientLoadPollPolicy = function() return loadPollPolicy end,
                GetRequestRateLimitSpec = function(_, name)
                    if name == "RequestListOperatorPlayers" then
                        return { maxCalls = 100, refillPerSecond = 100 }
                    end
                    return nil
                end,
                GetInteger = function(_, key)
                    if key == "RPC_TOTAL_MAX_CALLS" then return 100 end
                    if key == "RPC_TOTAL_REFILL_PER_SECOND" then return 100 end
                    return 0
                end
            }
            DateTime = { UtcNow = { Elapsed = 100000 } }
            _UtilLogic.ElapsedSeconds = 100
            _UtcSchedulePolicyLogic = { NowUtcMs = function() return 100000 end }

            summaries = {}
            directoryEntries = {}
            directoryReads = 0
            blockedSaves = 0
            blockedReasons = {}
            lastEnvelope = nil

            for index = 1, 10 do
                local profile = string.format("PROFILE%02d", index)
                summaries[profile] = {
                    profileCode = profile,
                    expeditionName = "Team" .. tostring(index),
                    progression = { level = index, xp = index * 10 },
                    resources = { gold = index * 100, wallet = {}, energyStored = 10 },
                    facilities = {},
                    counts = {},
                    errors = {},
                    observedAtUtcMs = 100000,
                    availability = "PERSISTED"
                }
                table.insert(directoryEntries, { UserId = profile })
            end

            _OperatorAccountReadAdapterLogic = {
                ReadDomains = function(_, profile)
                    local summary = summaries[profile]
                    if summary == nil then return { ok = false, code = "TARGET_NOT_VERIFIED" } end
                    return { ok = true, summary = summary, observedAtUtcMs = 100000, domains = {} }
                end,
                BuildSummary = function(_, read)
                    return { ok = true, summary = read.summary }
                end
            }

            -- This query/filter fixture starts with an empty persisted summary projection.
            -- Summary schema/CAS behavior is covered by operator_projection_refresh_regression.
            _OperatorPlayerSummaryStorageLogic = {
                ReadPages = function() return {ok=true, missing=true} end,
                IsSummary = function(_, summary, profile) return summary == summaries[profile] end,
                CanReplaceSummary = function(_, previous, current)
                    return current.observedAtUtcMs >= previous.observedAtUtcMs
                end
            }

            _SharedStorageLogic = {
                ReadAccountDirectoryPages = function()
                    directoryReads = directoryReads + 1
                    return {
                        code = 0,
                        pages = {
                            IsLastPage = true,
                            GetCurrentPageDatas = function() return directoryEntries end,
                            LoadNextPageAndWait = function() return 0 end,
                            MoveToNextPageAndWait = function() end
                        }
                    }
                end
            }

            manager = {
                -- RunAccountOperation records request context/failure snapshots on the manager's _T.
                _T = {},
                RequestReady = true,
                BlockUnsafeSaves = function(_, reason)
                    blockedSaves = blockedSaves + 1
                    table.insert(blockedReasons, reason)
                    manager.RequestReady = false
                end
            }
            coordinator = nil
            owner = {
                Id = "operator-owner",
                PlayerComponent = { UserId = "operator" },
                GetComponent = function(_, name)
                    if name == "script.GameRequestBridgeComponent" then return bridge end
                    if name == "script.PlayerDBManagerComponent" then return manager end
                    if name == "script.PlayerSaveCoordinatorComponent" then return coordinator end
                    return nil
                end
            }
            coordinator = setmetatable({
                Entity = owner,
                OperationInProgress = false,
                WriteInProgress = false,
                Closing = false
            }, { __index = _PlayerSaveCoordinatorComponent })
            coordinator.GetDirtyKeys = function() return {} end
            bridge = {
                Entity = owner,
                _T = {},
                ValidateCaller = function() return "OK" end,
                EncodeJsonSafe = function(_, value) return _HttpService:JSONEncode(value) end,
                SendTrackedResult = function(_, action, ok, code, messageKey, payloadJson, version, requestId, userId)
                    lastEnvelope = {
                        action = action,
                        ok = ok,
                        code = code,
                        payloadJson = payloadJson,
                        requestId = requestId,
                        userId = userId
                    }
                end
            }
            _UserService = {
                GetUserEntityByUserId = function(_, userId)
                    if userId == "operator" then return owner end
                    return nil
                end
            }
            isvalid = function(value) return value ~= nil end

            function resetRequestState()
                blockedSaves = 0
                blockedReasons = {}
                directoryReads = 0
                lastEnvelope = nil
                manager.RequestReady = true
                coordinator.OperationInProgress = false
                coordinator.WriteInProgress = false
                coordinator.Closing = false
                _OperatorPlayerDirectoryLogic.Queries = {}
                _OperatorPlayerDirectoryLogic.NextScanAt = {}
                _GameRequestBridgeSupportLogic._T.requestQueues = {}
                _GameRequestBridgeSupportLogic._T.requestRateBuckets = {}
                _UtilLogic.ElapsedSeconds = 100
                DateTime.UtcNow.Elapsed = 100000
            end

            function dispatch(request, requestId)
                local raw = _HttpService:JSONEncode(request)
                _GameRequestBridgeSupportLogic:RunRequest(
                    bridge,
                    "operator",
                    "RequestListOperatorPlayers",
                    function()
                        _GameRequestBridgeOperatorLogic:ListPlayers(
                            bridge,
                            "operator",
                            raw,
                            requestId or "directory-request"
                        )
                    end
                )
                return lastEnvelope
            end
            '''
        )

    def test_filter_container_type_is_rejected_without_query_or_unsafe_save(self):
        self.h.lua.execute(
            r'''
            resetRequestState()
            local envelope = dispatch({ filters = "not-a-filter-list" }, "bad-container")
            assert(envelope ~= nil, "request threw instead of returning a result")
            assert(envelope.ok == false and envelope.code == "ARGUMENT_INVALID", tostring(envelope.code))
            assert(blockedSaves == 0, tostring(blockedSaves))
            assert(directoryReads == 0, tostring(directoryReads))
            '''
        )

    def test_filter_element_type_is_rejected_without_query_or_unsafe_save(self):
        self.h.lua.execute(
            r'''
            resetRequestState()
            local envelope = dispatch({ filters = { 7 } }, "bad-element")
            assert(envelope ~= nil, "request threw instead of returning a result")
            assert(envelope.ok == false and envelope.code == "ARGUMENT_INVALID", tostring(envelope.code))
            assert(blockedSaves == 0, tostring(blockedSaves))
            assert(directoryReads == 0, tostring(directoryReads))
            '''
        )

    def test_filter_field_and_operator_types_are_rejected_before_query(self):
        self.h.lua.execute(
            r'''
            resetRequestState()
            local badField = dispatch({
                filters = { { field = {}, ["operator"] = "eq", value = "x" } }
            }, "bad-field")
            assert(badField ~= nil, "field type threw instead of returning a result")
            assert(badField.ok == false and badField.code == "ARGUMENT_INVALID", tostring(badField.code))
            assert(blockedSaves == 0 and directoryReads == 0)

            resetRequestState()
            local badOperator = dispatch({
                filters = { { field = "expeditionName", ["operator"] = {}, value = "Team" } }
            }, "bad-operator")
            assert(badOperator ~= nil, "operator type threw instead of returning a result")
            assert(badOperator.ok == false and badOperator.code == "ARGUMENT_INVALID", tostring(badOperator.code))
            assert(blockedSaves == 0 and directoryReads == 0)
            '''
        )

    def test_real_account_operation_still_blocks_an_application_exception(self):
        self.h.lua.execute(
            r'''
            resetRequestState()
            _GameRequestBridgeSupportLogic:RunRequest(
                bridge,
                "operator",
                "RequestListOperatorPlayers",
                function() error("negative-control") end
            )
            assert(blockedSaves == 1, tostring(blockedSaves))
            assert(#blockedReasons == 1 and blockedReasons[1] == "ACCOUNT_OPERATION_EXCEPTION",
                tostring(blockedReasons[1]))
            assert(manager.RequestReady == false)
            '''
        )

    def test_missing_numeric_filter_excludes_stored_zero_and_positive_balances(self):
        result = self.h.lua.execute(
            r'''
            resetRequestState()
            summaries.PROFILE01.resources.gold = nil
            summaries.PROFILE02.resources.gold = 0
            local request = {
                filters = { { field = "resource.gold", ["operator"] = "isMissing" } },
                sortField = "profileCode", sortDirection = "asc", pageSize = 3
            }
            local first = dispatch(request, "missing-gold-scan")
            assert(first ~= nil and first.ok, tostring(first and first.code))
            local scanning = _HttpService:JSONDecode(first.payloadJson)
            assert(scanning.provisional == true and #scanning.rows == 0)

            _UtilLogic.ElapsedSeconds = _UtilLogic.ElapsedSeconds + 3
            DateTime.UtcNow.Elapsed = DateTime.UtcNow.Elapsed + 3000
            request.cursor = scanning.nextCursor
            local second = dispatch(request, "missing-gold-result")
            assert(second ~= nil and second.ok, tostring(second and second.code))
            local completed = _HttpService:JSONDecode(second.payloadJson)
            local profiles = {}
            for _, row in ipairs(completed.rows) do table.insert(profiles, row.profileCode) end
            return { count = completed.totalMatchedCount, profiles = table.concat(profiles, ","),
                exact = completed.exactResult, cursor = completed.nextCursor,
                blockedSaves = blockedSaves, directoryReads = directoryReads }
            '''
        )
        self.assertEqual(result["count"], 1, "isMissing must not select stored numeric balances")
        self.assertEqual(result["profiles"], "PROFILE01")
        self.assertTrue(result["exact"])
        self.assertEqual(result["cursor"], "")
        self.assertEqual(result["blockedSaves"], 0)
        self.assertEqual(result["directoryReads"], 1)

    def test_missing_and_exists_filters_keep_numeric_and_text_semantics(self):
        for field, missing in (("resource.gold", False), ("expeditionLevel", False),
                               ("resource.dimension_crystal", True), ("expeditionName", False)):
            for operator in ("isMissing", "exists"):
                with self.subTest(field=field, operator=operator):
                    self.h.lua.execute("resetRequestState(); summaries.PROFILE01.resources.gold = 0")
                    request = self.h.lua.table_from({
                        "searchField": "profileCode", "searchValue": "PROFILE01",
                        "filters": [{"field": field, "operator": operator}],
                    }, recursive=True)
                    envelope = self.h.lua.globals().dispatch(request, "presence-filter")
                    self.assertTrue(envelope["ok"], envelope["code"])
                    payload = self.h.lua.globals()._HttpService.JSONDecode(
                        self.h.lua.globals()._HttpService, envelope["payloadJson"]
                    )
                    expected = missing if operator == "isMissing" else not missing
                    self.assertEqual(payload["totalMatchedCount"], int(expected))
                    self.assertEqual(self.h.lua.globals().blockedSaves, 0)

    def test_valid_empty_numeric_text_filters_and_cursors_keep_working(self):
        self.h.lua.execute(
            r'''
            resetRequestState()
            local noFilters = dispatch({
                searchField = "profileCode",
                searchValue = "PROFILE01",
                pageSize = 3
            }, "nil-filters")
            assert(noFilters ~= nil and noFilters.ok, tostring(noFilters and noFilters.code))
            local noFiltersBody = _HttpService:JSONDecode(noFilters.payloadJson)
            assert(#noFiltersBody.rows == 1 and noFiltersBody.rows[1].profileCode == "PROFILE01")

            _UtilLogic.ElapsedSeconds = _UtilLogic.ElapsedSeconds + 3
            DateTime.UtcNow.Elapsed = DateTime.UtcNow.Elapsed + 3000
            _OperatorPlayerDirectoryLogic.Queries = {}
            _OperatorPlayerDirectoryLogic.NextScanAt = {}
            local emptyFilters = dispatch({
                searchField = "profileCode",
                searchValue = "PROFILE02",
                filters = {},
                pageSize = 3
            }, "empty-filters")
            assert(emptyFilters ~= nil and emptyFilters.ok, tostring(emptyFilters and emptyFilters.code))
            local emptyBody = _HttpService:JSONDecode(emptyFilters.payloadJson)
            assert(#emptyBody.rows == 1 and emptyBody.rows[1].profileCode == "PROFILE02")

            _UtilLogic.ElapsedSeconds = _UtilLogic.ElapsedSeconds + 3
            DateTime.UtcNow.Elapsed = DateTime.UtcNow.Elapsed + 3000
            _OperatorPlayerDirectoryLogic.Queries = {}
            _OperatorPlayerDirectoryLogic.NextScanAt = {}
            local filtered = dispatch({
                filters = {
                    { field = "expeditionLevel", ["operator"] = "gte", value = "1" },
                    { field = "expeditionName", ["operator"] = "contains", value = "Team" }
                },
                sortField = "profileCode",
                sortDirection = "asc",
                pageSize = 3
            }, "filtered-scan-1")
            assert(filtered ~= nil and filtered.ok, tostring(filtered and filtered.code))
            local scanBody = _HttpService:JSONDecode(filtered.payloadJson)
            assert(scanBody.provisional == true and string.sub(scanBody.nextCursor or "", 1, 5) == "SCAN:")

            _UtilLogic.ElapsedSeconds = _UtilLogic.ElapsedSeconds + 3
            DateTime.UtcNow.Elapsed = DateTime.UtcNow.Elapsed + 3000
            local pageOne = dispatch({
                filters = {
                    { field = "expeditionLevel", ["operator"] = "gte", value = "1" },
                    { field = "expeditionName", ["operator"] = "contains", value = "Team" }
                },
                sortField = "profileCode",
                sortDirection = "asc",
                pageSize = 3,
                cursor = scanBody.nextCursor
            }, "filtered-scan-2")
            assert(pageOne ~= nil and pageOne.ok, tostring(pageOne and pageOne.code))
            local pageOneBody = _HttpService:JSONDecode(pageOne.payloadJson)
            assert(#pageOneBody.rows == 3 and pageOneBody.rows[1].profileCode == "PROFILE01")
            assert(string.sub(pageOneBody.nextCursor or "", 1, 5) == "PAGE:")

            _UtilLogic.ElapsedSeconds = _UtilLogic.ElapsedSeconds + 3
            DateTime.UtcNow.Elapsed = DateTime.UtcNow.Elapsed + 3000
            local pageTwo = dispatch({
                filters = {
                    { field = "expeditionLevel", ["operator"] = "gte", value = "1" },
                    { field = "expeditionName", ["operator"] = "contains", value = "Team" }
                },
                sortField = "profileCode",
                sortDirection = "asc",
                pageSize = 3,
                cursor = pageOneBody.nextCursor
            }, "filtered-page-2")
            assert(pageTwo ~= nil and pageTwo.ok, tostring(pageTwo and pageTwo.code))
            local pageTwoBody = _HttpService:JSONDecode(pageTwo.payloadJson)
            assert(#pageTwoBody.rows == 3 and pageTwoBody.rows[1].profileCode == "PROFILE04")
            assert(blockedSaves == 0, tostring(blockedSaves))
            '''
        )


if __name__ == "__main__":
    unittest.main()
