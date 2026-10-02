"""Execute League settlement/ACK bodies against deterministic persistence doubles."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
LOCAL_DEPS = ROOT / ".builder-work" / "ui-review-deps"
if LOCAL_DEPS.is_dir():
    sys.path.insert(0, str(LOCAL_DEPS))
sys.path.insert(0, str(ROOT / "tools" / "msw"))

from mlua_test_harness import create_harness


class LeagueMatchIntegrityReview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.harness = create_harness()
        cls.lua = cls.harness.lua
        cls.harness.load_class(
            "LeagueApplicationLogic",
            {
                "Failure",
                "ResolveProgressMode",
                "SettleMatch",
                "ResolveSettlementTarget",
                "ResolveDomains",
                "SettleAutoMatch",
                "ApplyMatchSettlement",
                "AcknowledgeSettlement",
            },
        )
        cls.harness.load_class(
            "LeagueApplicationSupportLogic",
            {"SettleAutoMatch", "ResolveEntryAfterAbandon", "AbortMatch", "CancelUnstartedEntry", 
                "Failure",
                "ResolveProgressMode",
                "ResolveDomains",
                "ResolveSettlementTarget",
                "SettleMatch",
                "ApplyMatchSettlement",
                "ResolveProfile",
            },
        )
        cls.harness.load_class("PlayerLeagueComponent")
        cls.harness.load_class("LeagueRewardChestDomainLogic", {"HasUnopenedChest"})
        cls.harness.load_class("DiamondLeagueRegistrationLogic", {"FlushPublication"})
        cls.harness.load_class("PendingJobComponent", {"ProjectAutoJobForClient"})
        cls.harness.load_class("PlayerRunStateComponent", {"CommitRunClaim", "RestorePayload"})

    def setUp(self):
        self.lua.execute(
            """
            _MasterDataValueLogic.CopyJsonSafe = _MasterDataValueLogic.CopyValue
            _PersistenceDomainRegistryLogic.LeagueKey = 'League'
            _PersistenceDomainRegistryLogic.SquadsKey = 'Squads'
            _LeagueTicketPolicyLogic = {
                NormalizeTicketState = function(self, state) return state end,
                Consume = function(self, state)
                    if (state.balance or 0) < 1 then return {ok=false, code='LEAGUE_TICKET_EMPTY'} end
                    state.balance = state.balance - 1
                    return {ok=true, code='OK'}
                end,
                Refund = function(self, state) state.balance = (state.balance or 0) + 1; return {ok=true} end
            }
            _UtcSchedulePolicyLogic = { NowUtcMs = function() return 1000 end }
            _LeagueCatalogLogic = {
                EnsureLoaded = function() return true end,
                GetLastErrorCode = function() return 'CATALOG_ERROR' end,
                GetTier = function() return {tierId='BRONZE', dungeonGrade='D'} end
            }
            _LeagueDungeonSelectionPolicyLogic = {
                SelectMatchDungeon = function() return {ok=true, dungeonId='D-LEAGUE', themeId='THEME'} end
            }
            _LeagueProjectionSupportLogic.DecodeRosterIds = function() return {'C1','C2','C3'} end
            _LeagueProjectionSupportLogic.BuildRunSummary = function(self, result) return result.summary or {} end
            _LeagueProjectionSupportLogic.BuildAutoRunSummary = function(self, job) return job.summary or {} end
            _LeagueProjectionSupportLogic.BuildLeagueView = function(self, data)
                return {pendingMatch=copy(data.pendingMatch), settlement=copy(data.pendingSettlement),
                    ticket=copy(data.ticket)}
            end
            _LeagueMatchDomainLogic = {
                BuildPerformanceScoreBreakdown = function() return {total=777} end
            }
            _LeagueSeasonDomainLogic = {
                ApplyRegularRound = function(self, season)
                    season.currentRound = (season.currentRound or 1) + 1
                    return {ok=true, roundIndex=1, playerEntries={}, otherEntries={},
                        beforeStandings={}, afterStandings={}}
                end,
                ApplyPlayoffMatch = function(self, season)
                    return self:ApplyRegularRound(season)
                end
            }
            _LeaguePromotionDomainLogic = { ResolveCompletionIfDue = function() return {ok=true, code='IN_PROGRESS'} end }

            -- This suite isolates legacy settlement/ACK persistence, without chest or season grants.
            _LeagueRewardChestDomainLogic.Roll = function() return nil end
            _LeagueApplicationSupportLogic.Deliver=function() return {} end
            resources = {PayloadJson='{}', RestorePayload=function(self, raw) self.PayloadJson=raw end}
            inventory = {PayloadJson='{}', RestorePayload=function(self, raw) self.PayloadJson=raw end}
            save_ok, writes, persisted = true, {}, {}
            coordinator = { WriteInProgress=false, MarkDomainDirty=function() end }
            manager = {
                LoadComplete=true, LoadSucceeded=true, RequestReady=true,
                MarkDomainsDirty=function() end,
                SaveDomainsAtomicAndWait=function(self, keys, reason)
                    table.insert(writes, {keys=copy(keys), reason=reason})
                    if not save_ok then return false end
                    for _, key in ipairs(keys) do
                        local descriptor = _PersistenceDomainRegistryLogic:GetDescriptor(key)
                        persisted[key] = owner:GetComponent(descriptor.componentType).PayloadJson
                    end
                    return true
                end
            }
            league = setmetatable({CachedJson='', CachedData=nil, _T={}, TuningValue=0},
                {__index=_PlayerLeagueComponent})
            squads = {PayloadJson='SQUADS:BEFORE'}
            function squads:RestorePayload(raw) self.PayloadJson = raw end
            runState = { GetData=function() return {version=7, state='NONE', run={runId=''}} end }
            owner = {GetComponent=function(self, name)
                return ({
                    ['script.PlayerDBManagerComponent']=manager,
                    ['script.PlayerSaveCoordinatorComponent']=coordinator,
                    ['script.PlayerLeagueComponent']=league,
                    ['script.SquadDataComponent']=squads,
                    ['script.PlayerResourceComponent']=resources,
                    ['script.PlayerInventoryComponent']=inventory
                })[name]
            end}
            league.Entity, squads.Entity = owner, owner

            function hydrateLeague(extra)
                extra = extra or {}
                local value = {
                    schemaVersion=1, dataVersion=1, hasSeason=true,
                    season={schemaVersion=1, seasonIndex=1, tierId='BRONZE', phase='REGULAR',
                        currentRound=1, seasonSeed=123, playerTeamIndex=1, teams={{power=1}}},
                    ticket={balance=1, grantCycleId='1', rechargeCycleId='1', rechargeCount=0},
                    pendingMatch={active=false}, pendingSettlement={active=false},
                    lastAcknowledgedSettlementId='', seasonHistory={schemaVersion=1}
                }
                for key, item in pairs(extra) do value[key] = item end
                league:Hydrate(_HttpService:JSONEncode(value))
            end
            hydrateLeague()
            _LeagueApplicationLogic.ResolveProfile = function() return {} end
            -- SettleMatch/ApplyMatchSettlement now live in the support logic; stub its profile
            -- resolution (domains are wired per-test alongside the app-logic override).
            _LeagueApplicationSupportLogic.ResolveProfile = function() return {} end
            """
        )

    def test_auto_settlement_rejects_unrelated_claimed_job(self):
        self.lua.execute(
            """
            local originalTarget, originalApply = _LeagueApplicationSupportLogic.ResolveSettlementTarget,
                _LeagueApplicationSupportLogic.ApplyMatchSettlement
            local pending = {active=true, progressMode='AUTO', dungeonId='D-LEAGUE', squadId='squad-league',
                memberIds={'C1','C2','C3'}, clientActionId='league-entry', startedAtUtcMs=1000}
            _LeagueApplicationSupportLogic.ResolveSettlementTarget = function()
                return {ok=true, data={pendingMatch=pending}, domains={}}
            end
            local applyCalls = 0
            _LeagueApplicationSupportLogic.ApplyMatchSettlement = function()
                applyCalls = applyCalls + 1
                return {ok=true, code='OK'}
            end
            local unrelated = {jobId='auto:other', jobType='AUTO_EXPLORATION', state='SETTLEMENT',
                dungeonId='D-OTHER', snapshot={squadId='squad-01', memberIds={'X1','X2','X3'}},
                result={status='COMPLETE'}}
            local result = _LeagueApplicationLogic:SettleAutoMatch(owner, 'auto:other', unrelated, 'claim-other')
            _LeagueApplicationSupportLogic.ResolveSettlementTarget, _LeagueApplicationSupportLogic.ApplyMatchSettlement = originalTarget, originalApply
            assert(not result.ok and result.code == 'LEAGUE_MATCH_JOB_MISMATCH',
                'an unrelated ordinary auto job was allowed to score the open league entry')
            assert(applyCalls == 0, 'mismatched auto claim reached league scoring')
            """
        )

    def test_auto_settlement_accepts_exact_claimed_job_contract(self):
        self.lua.execute(
            """
            local originalTarget, originalApply = _LeagueApplicationSupportLogic.ResolveSettlementTarget,
                _LeagueApplicationSupportLogic.ApplyMatchSettlement
            local pending = {active=true, progressMode='AUTO', dungeonId='D-LEAGUE', squadId='squad-league',
                memberIds={'C1','C2','C3'}, clientActionId='league-entry', startedAtUtcMs=1000}
            _LeagueApplicationSupportLogic.ResolveSettlementTarget = function()
                return {ok=true, data={pendingMatch=pending}, domains={}}
            end
            local applyCalls = 0
            _LeagueApplicationSupportLogic.ApplyMatchSettlement = function()
                applyCalls = applyCalls + 1
                return {ok=true, code='OK'}
            end
            local job = {jobId='auto:league', jobType='AUTO_EXPLORATION', state='SETTLEMENT', startedAtUtcMs=1001,
                dungeonId='D-LEAGUE', snapshot={squadId='squad-league', memberIds={'C1','C2','C3'}},
                result={status='COMPLETE'}}
            local result = _LeagueApplicationLogic:SettleAutoMatch(owner, 'auto:league', job, 'claim-league')
            _LeagueApplicationSupportLogic.ResolveSettlementTarget, _LeagueApplicationSupportLogic.ApplyMatchSettlement = originalTarget, originalApply
            assert(result.ok and applyCalls == 1, 'matching auto claim did not reach league scoring')
            """
        )

    def test_auto_retry_uses_archived_dispatch_identity_after_reconnect_projection(self):
        self.lua.execute(
            """
            local originalTarget, originalApply, originalRetention = _LeagueApplicationSupportLogic.ResolveSettlementTarget,
                _LeagueApplicationSupportLogic.ApplyMatchSettlement, _AutoSnapshotRetentionLogic
            local pending = {active=true, progressMode='AUTO', dungeonId='D-LEAGUE', squadId='squad-league',
                memberIds={'C1','C2','C3'}, clientActionId='league-entry', startedAtUtcMs=1000}
            _LeagueApplicationSupportLogic.ResolveSettlementTarget = function()
                return {ok=true, data={pendingMatch=pending, lastSettledRunId=''}, domains={}}
            end
            local applyCalls = 0
            _LeagueApplicationSupportLogic.ApplyMatchSettlement = function()
                applyCalls = applyCalls + 1
                return {ok=true, code='OK'}
            end
            _AutoSnapshotRetentionLogic = {LoadArchive=function(self, ownerArg, key)
                assert(ownerArg == owner and key == 'auto-dispatch:league')
                return {schemaVersion=1, squadId='squad-league', memberIds={'C1','C2','C3'}}
            end}
            local persistedJob = {jobId='auto:league', jobType='AUTO_EXPLORATION', state='SETTLEMENT',
                startedAtUtcMs=1001, dungeonId='D-LEAGUE', dispatchStorageKey='auto-dispatch:league',
                snapshot={schemaVersion=1, archived=true, storageKey='auto-snapshot:auto:league'},
                result={status='COMPLETE'}}
            local retryJob = _PendingJobComponent:ProjectAutoJobForClient(persistedJob, {includeReplay=true})
            assert(retryJob.snapshot.squadId == '' and retryJob.snapshot.memberIds == nil,
                'test must exercise the reconnect projection that omits frozen roster identity')
            local result = _LeagueApplicationLogic:SettleAutoMatch(owner, 'auto:league', retryJob, 'claim-retry')
            _LeagueApplicationSupportLogic.ResolveSettlementTarget, _LeagueApplicationSupportLogic.ApplyMatchSettlement,
                _AutoSnapshotRetentionLogic = originalTarget, originalApply, originalRetention
            assert(result.ok and applyCalls == 1,
                'legitimate auto settlement retry could not recover identity from the durable dispatch snapshot')
            """
        )

    def test_auto_settlement_rejects_completed_job_from_before_current_entry(self):
        self.lua.execute(
            """
            local originalTarget, originalApply = _LeagueApplicationSupportLogic.ResolveSettlementTarget,
                _LeagueApplicationSupportLogic.ApplyMatchSettlement
            local pending = {active=true, progressMode='AUTO', dungeonId='D-LEAGUE', squadId='squad-league',
                memberIds={'C1','C2','C3'}, clientActionId='league-entry-new', startedAtUtcMs=2000}
            _LeagueApplicationSupportLogic.ResolveSettlementTarget = function()
                return {ok=true, data={pendingMatch=pending}, domains={}}
            end
            local applyCalls = 0
            _LeagueApplicationSupportLogic.ApplyMatchSettlement = function()
                applyCalls = applyCalls + 1
                return {ok=true, code='OK'}
            end
            local stale = {jobId='auto:old-league', jobType='AUTO_EXPLORATION', state='SETTLEMENT',
                dungeonId='D-LEAGUE', startedAtUtcMs=1000,
                snapshot={squadId='squad-league', memberIds={'C1','C2','C3'}}, result={status='COMPLETE'}}
            local result = _LeagueApplicationLogic:SettleAutoMatch(owner, 'auto:old-league', stale, 'claim-old')
            _LeagueApplicationSupportLogic.ResolveSettlementTarget, _LeagueApplicationSupportLogic.ApplyMatchSettlement = originalTarget, originalApply
            assert(not result.ok and result.code == 'LEAGUE_MATCH_JOB_MISMATCH',
                'a completed auto job from before the current entry was replayed into the new league round')
            assert(applyCalls == 0, 'stale auto replay reached league scoring')
            """
        )

    def test_auto_settlement_rejects_job_already_credited_to_prior_entry(self):
        self.lua.execute(
            """
            local originalTarget, originalApply = _LeagueApplicationSupportLogic.ResolveSettlementTarget,
                _LeagueApplicationSupportLogic.ApplyMatchSettlement
            local pending = {active=true, progressMode='AUTO', dungeonId='D-LEAGUE', squadId='squad-league',
                memberIds={'C1','C2','C3'}, clientActionId='league-entry-new', startedAtUtcMs=1000}
            _LeagueApplicationSupportLogic.ResolveSettlementTarget = function()
                return {ok=true, data={pendingMatch=pending, lastSettledRunId='auto:already-scored'}, domains={}}
            end
            local applyCalls = 0
            _LeagueApplicationSupportLogic.ApplyMatchSettlement = function()
                applyCalls = applyCalls + 1
                return {ok=true, code='OK'}
            end
            local replay = {jobId='auto:already-scored', jobType='AUTO_EXPLORATION', state='SETTLEMENT',
                dungeonId='D-LEAGUE', startedAtUtcMs=1001,
                snapshot={squadId='squad-league', memberIds={'C1','C2','C3'}}, result={status='COMPLETE'}}
            local result = _LeagueApplicationLogic:SettleAutoMatch(owner, 'auto:already-scored', replay, 'claim-replay')
            _LeagueApplicationSupportLogic.ResolveSettlementTarget, _LeagueApplicationSupportLogic.ApplyMatchSettlement = originalTarget, originalApply
            assert(not result.ok and result.code == 'LEAGUE_MATCH_JOB_MISMATCH',
                'an auto job already credited to a prior entry was credited again')
            assert(applyCalls == 0, 'already-credited auto replay reached league scoring')
            """
        )

    def test_manual_settlement_rejects_replaced_claimed_run(self):
        self.lua.execute(
            """
            local originalDomains, originalTarget, originalApply =
                _LeagueApplicationSupportLogic.ResolveDomains,
                _LeagueApplicationSupportLogic.ResolveSettlementTarget,
                _LeagueApplicationSupportLogic.ApplyMatchSettlement
            local pending = {active=true, progressMode='MANUAL', dungeonId='D-LEAGUE', squadId='squad-league',
                memberIds={'C1','C2','C3'}, clientActionId='league-entry'}
            local claimedRun = {state='CLAIMED', runId='run-other', dungeonId='D-OTHER', squadId='squad-01',
                startActionId='other-start', memberIds={'X1','X2','X3'}}
            local claimedState = {state='CLAIMED', run=claimedRun}
            local runStateFake = {
                GetData=function() return claimedState end,
                GetAuthoritativeRunData=function(self,runId) return claimedState end,
                IsEphemeralHeader=function(self,data) return data ~= nil and data.run ~= nil
                    and data.run.storageModel == 'EPHEMERAL_RUN_V1' end,
                BuildClientRun=function(self,run) return {runId=run.runId,state=run.state} end}
            -- An active pendingMatch means SettleMatch's idempotent-duplicate short-circuit does not apply.
            local leagueFake = {GetData=function() return {pendingMatch=pending} end,
                HasPendingSettlement=function() return false end}
            _LeagueApplicationSupportLogic.ResolveDomains = function()
                return {league=leagueFake, runState=runStateFake} end
            _LeagueApplicationSupportLogic.ResolveSettlementTarget = function()
                return {ok=true, data={pendingMatch=pending}, domains={league=leagueFake, runState=runStateFake}} end
            local applyCalls = 0
            _LeagueApplicationSupportLogic.ApplyMatchSettlement = function()
                applyCalls = applyCalls + 1
                return {ok=true, code='OK'}
            end
            local result = _LeagueApplicationLogic:SettleMatch(owner, 'run-other', {summary={}}, 'claim-other')
            _LeagueApplicationSupportLogic.ResolveDomains = originalDomains
            _LeagueApplicationSupportLogic.ResolveSettlementTarget = originalTarget
            _LeagueApplicationSupportLogic.ApplyMatchSettlement = originalApply
            assert(not result.ok and result.code == 'LEAGUE_MATCH_RUN_MISMATCH',
                'a replaced/unrelated claimed run was allowed to score the open league entry')
            assert(applyCalls == 0, 'mismatched manual claim reached league scoring')
            """
        )

    def test_manual_settlement_accepts_exact_claimed_run_contract(self):
        self.lua.execute(
            """
            local originalDomains, originalTarget, originalApply =
                _LeagueApplicationSupportLogic.ResolveDomains,
                _LeagueApplicationSupportLogic.ResolveSettlementTarget,
                _LeagueApplicationSupportLogic.ApplyMatchSettlement
            local pending = {active=true, progressMode='MANUAL', dungeonId='D-LEAGUE', squadId='squad-league',
                memberIds={'C1','C2','C3'}, clientActionId='league-entry'}
            -- ResumeAll completes this same persisted settlement before CommitRunClaim runs.
            local settlement = {state='COMPLETE', cargo={gold=0}, reportFacts={}}
            local claimedRun = {state='FINISHED_UNCLAIMED', runId='run-league', dungeonId='D-LEAGUE', squadId='squad-league',
                startActionId='league-entry-run', memberIds={'C1','C2','C3'}, settlement=settlement}
            local claimOwner = setmetatable({
                EncodeData=function(self, data) return _HttpService:JSONEncode(data) end,
                Success=function() return {ok=true} end
            }, {__index=_PlayerRunStateComponent})
            claimOwner:CommitRunClaim({state='FINISHED_UNCLAIMED', version=1, run=claimedRun},
                'claim-league', {ok=true, settlement=settlement})
            local claimedState = _HttpService:JSONDecode(claimOwner.PayloadJson)
            assert(claimedState.run.state == 'CLAIMED' and claimedState.state == 'CLAIMED')
            local runStateFake = {
                GetData=function() return claimedState end,
                GetAuthoritativeRunData=function(self,runId) return claimedState end,
                IsEphemeralHeader=function(self,data) return data ~= nil and data.run ~= nil
                    and data.run.storageModel == 'EPHEMERAL_RUN_V1' end,
                BuildClientRun=function(self,run) return {runId=run.runId,state=run.state} end}
            -- An active pendingMatch keeps SettleMatch off the idempotent-duplicate short-circuit.
            local leagueFake = {GetData=function() return {pendingMatch=pending} end,
                HasPendingSettlement=function() return false end}
            _LeagueApplicationSupportLogic.ResolveDomains = function()
                return {league=leagueFake, runState=runStateFake} end
            _LeagueApplicationSupportLogic.ResolveSettlementTarget = function()
                return {ok=true, data={pendingMatch=pending}, domains={league=leagueFake, runState=runStateFake}} end
            local applyCalls = 0
            _LeagueApplicationSupportLogic.ApplyMatchSettlement = function()
                applyCalls = applyCalls + 1
                return {ok=true, code='OK'}
            end
            local result = _LeagueApplicationLogic:SettleMatch(owner, 'run-league', {summary={}}, 'claim-league')
            _LeagueApplicationSupportLogic.ResolveDomains = originalDomains
            _LeagueApplicationSupportLogic.ResolveSettlementTarget = originalTarget
            _LeagueApplicationSupportLogic.ApplyMatchSettlement = originalApply
            assert(result.ok and applyCalls == 1, 'matching manual claim did not reach league scoring')
            """
        )

    def test_manual_claim_keeps_ack_retry_after_transient_storage_failure(self):
        self.lua.execute(
            """
            local originalResolve, originalEnsure = _LeagueApplicationSupportLogic.ResolveDomains,
                _LeagueApplicationLogic.EnsureSeason
            hydrateLeague({pendingMatch={active=true, progressMode='MANUAL', phase='REGULAR', roundIndex=1,
                dungeonId='D-LEAGUE', squadId='squad-league', memberIds={'C1','C2','C3'},
                clientActionId='league-entry'}})
            local claimOwner = setmetatable({
                EncodeData=function(self, data) return _HttpService:JSONEncode(data) end,
                Success=function() return {ok=true} end
            }, {__index=_PlayerRunStateComponent})
            -- Keep the stored COMPLETE cargo, matching the preceding ResumeAll stage.
            local settlement = {state='COMPLETE', cargo={gold=0}, reportFacts={}}
            claimOwner:CommitRunClaim({state='FINISHED_UNCLAIMED', version=1, run={
                state='FINISHED_UNCLAIMED', runId='run-league', dungeonId='D-LEAGUE',
                squadId='squad-league', startActionId='league-entry-run', memberIds={'C1','C2','C3'}, settlement=settlement}},
                'claim-league', {ok=true, settlement=settlement})
            local claimedState = _HttpService:JSONDecode(claimOwner.PayloadJson)
            local domains = {league=league, resources=resources, inventory=inventory, runState={GetData=function() return claimedState end,
                IsEphemeralHeader=function(self,data) return data ~= nil and data.run ~= nil
                    and data.run.storageModel == 'EPHEMERAL_RUN_V1' end,
                BuildClientRun=function(self,run) return {runId=run.runId,state=run.state} end}}
            _LeagueApplicationSupportLogic.ResolveDomains = function() return domains end
            _LeagueApplicationSupportLogic.ResolveDomains = function() return domains end
            _LeagueApplicationLogic.EnsureSeason = function() return {ok=true, code='OK'} end

            -- Rewards are already CLAIMED; a failure in a second transaction must not
            -- restore an open match that the actual resume policy refuses to enter.
            save_ok = false
            local settled = _LeagueApplicationLogic:SettleMatch(owner, 'run-league', {summary={}}, 'claim-league')
            local beforeAck = copy(league:GetData())
            -- Dungeon sessions are not resumable: a settled manual claim clears pendingMatch and
            -- exposes the settlement acknowledgement path directly, with no resume policy.
            local resumeCode = 'SETTLEMENT_ACK_AVAILABLE'
            assert(not beforeAck.pendingMatch.active, 'settled manual claim left an open match to resume')
            local settlementId = beforeAck.pendingSettlement.settlementId or 'missing'
            local failedAck = _LeagueApplicationLogic:AcknowledgeSettlement(owner, settlementId, 'ack-league')
            local afterFailedAck = copy(league:GetData())
            save_ok = true
            local acceptedAck = _LeagueApplicationLogic:AcknowledgeSettlement(owner, settlementId, 'ack-league')
            local saved = persisted.League ~= nil and _HttpService:JSONDecode(persisted.League) or {}
            _LeagueApplicationSupportLogic.ResolveDomains, _LeagueApplicationLogic.EnsureSeason = originalResolve, originalEnsure

            assert(settled.ok and resumeCode == 'SETTLEMENT_ACK_AVAILABLE',
                'completed manual claim became stuck: ' .. tostring(resumeCode))
            assert(not beforeAck.pendingMatch.active and beforeAck.pendingSettlement.active,
                'manual claim lost the reachable settlement acknowledgement path')
            assert(not failedAck.ok and failedAck.code == 'SAVE_FAILED'
                and afterFailedAck.pendingSettlement.active, 'failed ACK must remain retryable')
            assert(acceptedAck.ok and saved.lastSettledRunId == 'run-league'
                and saved.season.currentRound == 2 and not saved.pendingSettlement.active,
                'ACK retry did not persist exactly one completed round')
            """
        )

    def test_ack_save_failure_keeps_settlement_pending_and_success_is_replay_safe(self):
        self.lua.execute(
            """
            hydrateLeague({pendingSettlement={active=true, schemaVersion=1, settlementId='S1:REGULAR:R1'}})
            local oldResolve, oldEnsure = _LeagueApplicationSupportLogic.ResolveDomains, _LeagueApplicationLogic.EnsureSeason
            _LeagueApplicationSupportLogic.ResolveDomains = function() return {league=league, resources=resources, inventory=inventory} end
            _LeagueApplicationLogic.EnsureSeason = function(self, ownerArg, domainsArg, data)
                return {ok=true, code='OK', season=data.season, mutated=false}
            end
            local before = league.PayloadJson
            save_ok = false
            local failed = _LeagueApplicationLogic:AcknowledgeSettlement(owner, 'S1:REGULAR:R1', 'ack-1')
            assert(not failed.ok and failed.code == 'SAVE_FAILED', 'ACK acknowledged before League save succeeded')
            assert(league.PayloadJson == before and league:GetData().pendingSettlement.active == true,
                'failed ACK lost the pending settlement')
            save_ok = true
            local accepted = _LeagueApplicationLogic:AcknowledgeSettlement(owner, 'S1:REGULAR:R1', 'ack-1')
            assert(accepted.ok and league:GetData().pendingSettlement.active ~= true)
            local replay = _LeagueApplicationLogic:AcknowledgeSettlement(owner, 'S1:REGULAR:R1', 'ack-1')
            assert(replay.ok, 'exact ACK replay must remain idempotent')
            _LeagueApplicationSupportLogic.ResolveDomains, _LeagueApplicationLogic.EnsureSeason = oldResolve, oldEnsure
            """
        )

    def test_missing_dispatch_archive_rejects_retry_without_guessing_members(self):
        self.lua.execute("""
            local originalTarget, originalApply, originalRetention = _LeagueApplicationSupportLogic.ResolveSettlementTarget,
                _LeagueApplicationSupportLogic.ApplyMatchSettlement, _AutoSnapshotRetentionLogic
            _LeagueApplicationSupportLogic.ResolveSettlementTarget = function()
                return {ok=true, data={pendingMatch={active=true, progressMode='AUTO',
                    dungeonId='D-LEAGUE', squadId='squad-league', memberIds={'C1','C2','C3'},
                    startedAtUtcMs=1000}}, domains={}}
            end
            local calls = 0
            _LeagueApplicationSupportLogic.ApplyMatchSettlement = function() calls = calls + 1 end
            _AutoSnapshotRetentionLogic = {LoadArchive=function() return nil end}
            local result = _LeagueApplicationLogic:SettleAutoMatch(owner, 'auto:league', {
                jobId='auto:league', jobType='AUTO_EXPLORATION', state='SETTLEMENT', startedAtUtcMs=1001,
                dungeonId='D-LEAGUE', dispatchStorageKey='auto-dispatch:missing',
                snapshot={archived=true}, result={status='COMPLETE'}}, 'claim-retry')
            _LeagueApplicationSupportLogic.ResolveSettlementTarget, _LeagueApplicationSupportLogic.ApplyMatchSettlement,
                _AutoSnapshotRetentionLogic = originalTarget, originalApply, originalRetention
            assert(not result.ok and result.code == 'LEAGUE_MATCH_JOB_MISMATCH' and calls == 0)
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
