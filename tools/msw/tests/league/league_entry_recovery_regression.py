"""Exercise claimed-run League recovery through authored entry, projection and ACK.

Actual methods own entry recovery, identity/completion gates, scoring, payload
hydrate/cache, season rollover guard, public settlement DTO, entry UI dispatch,
and ACK UnitOfWork rollback. JSON/native save, catalog values, season round math,
candidate/standings data and UI entities are deterministic ports. RPC identity and
FIFO admission are ports; the real account-operation method still wraps reads.
Dispatch coverage uses the real application/preflight/UoW and a run-generation
port to exercise replacement ordering and exact saved-payload reloads.
This is not a Maker build, real reconnect, or published storage failure test.
"""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
LOCAL_DEPS = ROOT / ".builder-work" / "ui-review-deps"
if LOCAL_DEPS.is_dir():
    sys.path.insert(0, str(LOCAL_DEPS))
sys.path.insert(0, str(ROOT / "tools" / "msw"))
from mlua_test_harness import create_harness


class LeagueEntryRecoveryRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.harness = create_harness()
        cls.lua = cls.harness.lua
        for name, methods in [
            ("LeagueApplicationSupportLogic", {"Failure", "ResolveDomains", "ResolveProfile",
                "ResolveProgressMode", "ResolveSettlementTarget", "SettleMatch", "ApplyMatchSettlement",
                "PreserveClaimedRunBeforeDispatch"}),
            ("LeagueApplicationLogic", {"Failure", "ResolveProgressMode",
                "ResolveSettlementTarget", "SettleMatch", "ApplyMatchSettlement",
                "GetEntryOptions", "EnsureSeason", "AcknowledgeSettlement",
                "BeginMatch", "ResolvePendingMatchResume", "ResolveAutoMatchResume",
                "PreserveClaimedRunBeforeDispatch"}),
            ("ManualExplorationApplicationLogic", {"StartRun", "Result", "Failure"}),
            ("PlayerLeagueComponent", None),
            ("PlayerRunStateComponent", {"Hydrate", "GetData", "RestorePayload",
                "CreateWorkingCopy", "BuildClientRun", "ProjectClientManual", "PreflightStartRun"}),
            ("PlayerRunStateClientProjectionSupportLogic", None),
            ("PlayerSaveCoordinatorComponent", {"RunAccountOperation"}),
            ("LeagueMatchDomainLogic", {"ReadCount", "BuildPerformanceScoreBreakdown"}),
            ("LeagueSettlementProjectionSupportLogic", None),
            ("LeagueEntryUILogic", {"ApplyEntryOptions"}),
            ("LeagueSettlementFlowLogic", {"TryStartSettlementFlowWithReturn"}),
            ("HeadquartersLeaguePresenterLogic", {"CanEnterFromHome"}),
        ]:
            cls.harness.load_class(name, methods)
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/LeagueRuleData.csv").open(
                encoding="utf-8-sig", newline="") as source:
            cls.rules = {row["ruleKey"]: int(row["value"])
                for row in csv.DictReader(source) if row["enabled"] == "true"}

    def setUp(self):
        self.lua.globals().league_rule = lambda key: self.rules[key]
        self.lua.execute("""
            _MasterDataValueLogic.CopyJsonSafe = _MasterDataValueLogic.CopyValue
            _PersistenceDomainRegistryLogic.LeagueKey = 'League'
            _UtcSchedulePolicyLogic = {NowUtcMs=function() return 1000 end}
            _LeagueCatalogLogic = {
                EnsureLoaded=function() return true end,
                GetRuleInteger=function(self,key) return league_rule(key) end,
                GetTier=function() return {tierId='BRONZE',dungeonGrade='D'} end
            }
            _LeagueTicketPolicyLogic = {
                NormalizeTicketState=function(self,state) return state end,
                BuildTicketView=function(self,state) return copy(state) end
            }
            _LeagueDungeonSelectionPolicyLogic = {ListTierThemes=function() return {} end}
            _ManualExplorationProjectionPolicyLogic = {ProjectClientManual=function() return nil end}
            rounds, rollovers, completeAfterMatch = 0, 0, false
            _LeagueSeasonDomainLogic = {
                ApplyRegularRound=function(self,season,score)
                    rounds=rounds+1
                    local round=season.currentRound
                    season.currentRound=round+1
                    season.lastScore=score
                    if completeAfterMatch then season.phase='COMPLETE' end
                    return {ok=true,roundIndex=round,playerEntries={},otherEntries={},
                        beforeStandings={},afterStandings={}}
                end,
                ApplyPlayoffMatch=function(self,season,score) return self:ApplyRegularRound(season,score) end,
                TotalRoundCount=function() return 11 end,
                FindPlayerRank=function() return 1 end,
                IsMatchAvailable=function(self,season) return season.phase~='COMPLETE' end
            }
            _LeaguePromotionDomainLogic = {ResolveCompletionIfDue=function()
                return {ok=true,code='IN_PROGRESS'} end}
            _LeagueTeamDomainLogic = {ReconcileEmblems=function() return false end}
            _LeagueApplicationLogic.ResolveProfile=function() return {name='Public Team'} end
            _LeagueApplicationSupportLogic.ResolveProfile=function() return {name='Public Team'} end
            _LeagueApplicationLogic.CreateNextSeason=function(self,who,domains,data,tier,index,now)
                rollovers=rollovers+1
                local nextSeason={schemaVersion=1,seasonIndex=index,tierId=tier,phase='REGULAR',
                    currentRound=1,playerTeamIndex=1,teams={{power=1}}}
                domains.league:SetSeason(data,nextSeason)
                domains.league:SetPendingMatch(data,nil)
                return {ok=true,code='OK',season=nextSeason,mutated=true}
            end
            _LeagueProjectionSupportLogic.BuildStandingsView=function() return {} end
            _LeagueProjectionSupportLogic.BuildCandidateList=function() return {} end
            _LeagueProjectionSupportLogic.BuildRivalRosters=function() return {} end
            _LeagueProjectionSupportLogic.BuildLastMatchView=function() return {} end
            _LeagueProjectionSupportLogic.BuildPlayoffView=function() return {} end

            save_ok,writes,persisted,dirty = true,{},{},{}
            components={}
            owner={GetComponent=function(self,name) return components[name] end}
            coordinator=setmetatable({Entity=owner,OperationInProgress=false,
                WriteInProgress=false,Closing=false,
                MarkDomainDirty=function(self,key) dirty[key]=true end},
                {__index=_PlayerSaveCoordinatorComponent})
            manager={LoadComplete=true,LoadSucceeded=true,RequestReady=true,
                MarkDomainsDirty=function(self,keys) for _,key in ipairs(keys) do dirty[key]=true end end,
                BlockUnsafeSaves=function(self) self.RequestReady=false end,
                SaveDomainsAtomicAndWait=function(self,keys,reason)
                    table.insert(writes,{keys=copy(keys),reason=reason})
                    if not save_ok then return false end
                    for _,key in ipairs(keys) do
                        local descriptor=_PersistenceDomainRegistryLogic:GetDescriptor(key)
                        persisted[key]=owner:GetComponent(descriptor.componentType).PayloadJson
                    end
                    return true
                end}
            components['script.PlayerDBManagerComponent']=manager
            components['script.PlayerSaveCoordinatorComponent']=coordinator
            function reload(leagueBytes,runBytes)
                league=setmetatable({Entity=owner,CachedJson='',CachedData=nil,
                    SeasonHistoryLimit=6,_T={}}, {__index=_PlayerLeagueComponent})
                league:Hydrate(leagueBytes)
                runState=setmetatable({Entity=owner,CachedJson='',CachedData=nil},
                    {__index=_PlayerRunStateComponent})
                runState:Hydrate(runBytes)
                components['script.PlayerLeagueComponent']=league
                components['script.PlayerRunStateComponent']=runState
            end
            local oldLeague={schemaVersion=1,dataVersion=1,hasSeason=true,
                season={schemaVersion=1,seasonIndex=1,tierId='BRONZE',phase='REGULAR',
                    currentRound=1,playerTeamIndex=1,teams={{power=1}}},
                ticket={balance=0},pendingMatch={active=true,progressMode='MANUAL',
                    phase='REGULAR',roundIndex=1,dungeonId='D-LEAGUE',squadId='squad-league',
                    memberIds={'C1','C2','C3'},clientActionId='league-entry'},
                pendingSettlement={active=false},lastAcknowledgedSettlementId='',
                seasonHistory={schemaVersion=1}}
            local claimed={state='CLAIMED',version=8,lastActionId='claim-original',
                run={state='CLAIMED',runId='run-league',dungeonId='D-LEAGUE',
                    ownerProfileCode='private-owner',seed='private-seed',
                    combatantSnapshots={privateMarker='private-combatant'},
                    squadId='squad-league',startActionId='league-entry-run',
                    memberIds={'C1','C2','C3'},settlementOutcome='SUCCESS',winner='PARTY',
                    combat={rivalDefeatCount=9},
                    settlement={state='COMPLETE',settlementId='private-settlement',
                        claimToken='private-claim-token',
                        cargo={gold=5,explorationScore=60,walletRewards={expedition_token=3}}}}}
            savedLeague,savedRun=_HttpService:JSONEncode(oldLeague),_HttpService:JSONEncode(claimed)
            reload(savedLeague,savedRun)
            _LeagueApplicationLogic.ResolveDomains=function()
                return {league=league,runState=runState} end
            _LeagueApplicationSupportLogic.ResolveDomains=function()
                return {league=league,runState=runState} end

            -- Auth and FIFO are gateway ports; real RunAccountOperation owns each read.
            senderUserId='user-test'
            _GameRequestBridgeSupportLogic.IsCallerBridge=function() return true end
            _GameRequestBridgeSupportLogic.IsRequestEnvelope=function() return true end
            _GameRequestBridgeSupportLogic.RunRequest=function(self,b,user,operation,invoke)
                local result=coordinator:RunAccountOperation(operation,true,function()
                    invoke()
                    return {ok=true}
                end)
                assert(result.ok,result.code)
            end
            bridge={Entity=owner,_T={},ValidateCaller=function() return 'OK' end,
                EncodeJsonSafe=function(self,data) return _HttpService:JSONEncode(data) end,
                SendTrackedResult=function(self,operation,ok,code,message,raw,version,id,user)
                    assert(coordinator.OperationInProgress,'read escaped account-operation boundary')
                    reply={operation=operation,ok=ok,code=code,raw=raw,id=id}
                end}
            function entry()
                reply=nil
                _GameRequestBridgeLeagueLogic:RequestGetLeagueEntry(bridge,'entry-read')
                assert(reply and reply.operation=='GetLeagueEntry' and reply.id=='entry-read')
                assert(not coordinator.OperationInProgress,'read leaked account-operation ownership')
                return _HttpService:JSONDecode(reply.raw)
            end
            function ack(id)
                return coordinator:RunAccountOperation('ACK_TEST',true,function()
                    return _LeagueApplicationLogic:AcknowledgeSettlement(owner,id,'ack-original')
                end)
            end
            function assertRecovered(result)
                assert(result.ok,result.code)
                assert(result.league.settlement.available,'claimed match did not become pending settlement on entry')
                assert(not result.league.pendingMatchOpen,'recovery left the entry in the match-resume branch')
                assert(league:GetData().season.currentRound==2 and league:GetData().ticket.balance==0)
                local score=result.league.settlement.playerSummary.scoreBreakdown
                assert(score.resource==60*league_rule('SCORE_RESOURCE_COEFFICIENT'))
                assert(score.token==3*league_rule('SCORE_TOKEN_COEFFICIENT'))
                assert(runState.PayloadJson==savedRun,'entry changed the canonical claimed run')
                assert(#writes==0,'entry introduced a separate immediate settlement commit')
                for _,private in ipairs({'private-owner','private-seed','private-combatant',
                    'private-settlement','private-claim-token'}) do
                    assert(not string.find(reply.raw,private,1,true),'entry leaked private run data')
                end
            end
            navigation,startRequests={},0
            _UIScreenStateLogic={Navigate=function(self,action,payload)
                table.insert(navigation,{action=action,payload=payload}) end}
            _LeagueSettlementFlowLogic.ActiveFlow=nil
            _LeagueSettlementFlowLogic.ClearAckTracking=function() end
            view=setmetatable({SessionActive=true,ScreenRoot={Enable=true},Selected={},RivalIndex=1,
                GetBridge=function() return bridge end,
                SetState=function(self,state) self.state=state end}, {__index=_LeagueEntryUILogic})
            for _,name in ipairs({'RenderInfo','RenderSelection','RenderRival','RenderTeamList','PreloadPortraits'}) do
                view[name]=function() end
            end
        """)

    def test_entry_restores_claimed_match_with_zero_tickets_and_existing_ui_handoff(self):
        self.lua.execute("""
            local result=entry()
            assertRecovered(result)
            assert(_HeadquartersLeaguePresenterLogic:CanEnterFromHome(result.league))
            view:ApplyEntryOptions(result.league)
            assert(not view.SessionActive and not view.ScreenRoot.Enable)
            assert(#navigation==1 and navigation[1].action=='OPEN_LEAGUE_MATCH_SETTLEMENT')
            assert(_LeagueSettlementFlowLogic.ActiveFlow.returnAction=='OPEN_LEAGUE_ENTRY')
            local public=_HttpService:JSONDecode(navigation[1].payload)
            assert(public.settlement.settlementId==result.league.settlement.settlementId)
            local again=entry()
            assert(again.league.settlement.settlementId==result.league.settlement.settlementId)
            assert(rounds==1 and #writes==0,'repeated entry scored or saved again')
        """)

    def test_ack_failure_retry_reload_and_same_ack_preserve_single_round(self):
        self.lua.execute("""
            local result=entry()
            assertRecovered(result)
            local id=result.league.settlement.settlementId
            local before=league.PayloadJson
            save_ok=false
            local failed=ack(id)
            assert(not failed.ok and failed.code=='SAVE_FAILED')
            assert(league.PayloadJson==before,'failed ACK did not restore exact pending settlement bytes')
            assert(persisted.League==nil and runState.PayloadJson==savedRun and dirty.League)
            local resumed=entry()
            assert(resumed.league.settlement.settlementId==id and rounds==1)
            save_ok=true
            assert(ack(id).ok)
            assert(#writes==2 and writes[2].reason=='LEAGUE_SETTLEMENT_ACK')
            assert(#writes[2].keys==1 and writes[2].keys[1]=='League')
            reload(persisted.League,savedRun)
            assert(not entry().league.settlement.available)
            assert(ack(id).ok,'saved ACK replay was not idempotent')
            assert(rounds==1 and league:GetData().season.currentRound==2)
            assert(not league:GetData().pendingMatch.active and not league:GetData().pendingSettlement.active)
            assert(runState.PayloadJson==savedRun and league:GetData().ticket.balance==0)
        """)

    def test_lost_unsaved_entry_reply_recovers_from_the_same_saved_pair(self):
        self.lua.execute("""
            local first=entry()
            assertRecovered(first)
            local id=first.league.settlement.settlementId
            local score=first.league.settlement.playerSummary.scoreBreakdown.total
            reload(savedLeague,savedRun)
            local second=entry()
            assertRecovered(second)
            assert(second.league.settlement.settlementId==id)
            assert(second.league.settlement.playerSummary.scoreBreakdown.total==score)
            assert(rounds==2 and league:GetData().season.currentRound==2 and #writes==0)
        """)

    def test_completed_season_waits_for_ack_before_rollover(self):
        self.lua.execute("""
            completeAfterMatch=true
            local result=entry()
            assertRecovered(result)
            assert(result.league.phase=='COMPLETE' and rollovers==0)
            local id=result.league.settlement.settlementId
            assert(entry().league.settlement.settlementId==id and rollovers==0)
            assert(ack(id).ok)
            assert(rollovers==1 and league:GetData().season.seasonIndex==2)
            reload(persisted.League,savedRun)
            assert(ack(id).ok and rollovers==1 and rounds==1)
        """)

    def test_active_auto_and_existing_settlement_keep_their_current_scope(self):
        for variant in ("ACTIVE", "FINISHED_UNCLAIMED", "AUTO", "existing", "legacy_manual"):
            with self.subTest(variant=variant):
                self.setUp()
                self.lua.globals().scope_variant=variant
                self.lua.execute("""
                    local data=_HttpService:JSONDecode(savedLeague)
                    local run=_HttpService:JSONDecode(savedRun)
                    if scope_variant=='AUTO' then data.pendingMatch.progressMode='AUTO'
                    elseif scope_variant=='existing' then
                        data.pendingMatch={active=false}
                        data.pendingSettlement={active=true,settlementId='existing',tierId='BRONZE',
                            phase='REGULAR',roundIndex=1}
                    elseif scope_variant=='legacy_manual' then data.pendingMatch.progressMode=nil
                    else run.state=scope_variant run.run.state=scope_variant end
                    reload(_HttpService:JSONEncode(data),_HttpService:JSONEncode(run))
                    local result=entry()
                    assert(result.ok,result.code)
                    if scope_variant=='legacy_manual' then
                        assert(result.league.settlement.available and rounds==1)
                    elseif scope_variant=='existing' then
                        assert(result.league.settlement.settlementId=='existing' and rounds==0)
                    else
                        assert(result.league.pendingMatchOpen and not result.league.settlement.available)
                        assert(rounds==0 and league:GetData().season.currentRound==1)
                    end
                    assert(#writes==0 and league:GetData().ticket.balance==0)
                """)

    def test_mismatched_or_incomplete_claimed_records_do_not_advance(self):
        for variant in ("squadId", "dungeonId", "startActionId", "memberIds", "innerState",
                        "missing_settlement", "incomplete", "missing_cargo"):
            with self.subTest(variant=variant):
                self.setUp()
                self.lua.globals().invalid_variant=variant
                self.lua.execute("""
                    local run=_HttpService:JSONDecode(savedRun)
                    if invalid_variant=='memberIds' then run.run.memberIds={'C2','C1','C3'}
                    elseif invalid_variant=='innerState' then run.run.state='FINISHED_UNCLAIMED'
                    elseif invalid_variant=='missing_settlement' then run.run.settlement=nil
                    elseif invalid_variant=='incomplete' then run.run.settlement.state='GRANT_INVENTORY'
                    elseif invalid_variant=='missing_cargo' then run.run.settlement.cargo=nil
                    else run.run[invalid_variant]='different' end
                    reload(savedLeague,_HttpService:JSONEncode(run))
                    local before=league.PayloadJson
                    local result=entry()
                    assert(not result.ok,'invalid claimed record was offered as resumable entry')
                    assert(league.PayloadJson==before,'invalid recovery changed league bytes')
                    assert(rounds==0 and #writes==0 and league:GetData().ticket.balance==0)
                """)

    def prepare_dispatch(self):
        # The real application, preflight and UoW own ordering/rollback. The run
        # generator is a port that replaces ActiveRun, just as SupportCreateManualRunRecord does.
        self.lua.execute("""
            _HeadlessCombatLogic={IsReady=true}
            _PersistenceDomainRegistryLogic.ActiveRunKey='ActiveRun'
            owner.PlayerComponent={ProfileCode='test-profile'}
            components['script.PlayerCoreDataComponent']={GetOrCreatePublicOwnerId=function() return 'test-owner' end}
            components['script.SquadDataComponent']={ResolveDispatchSquad=function() return {memberIds={'C1','C2','C3'}} end}
            local characters={PayloadJson='{}',GetEligibility=function() return {ok=true} end,
                BuildCombatantSnapshot=function() return {power=1} end,
                ReconcileRunLocks=function() return {ok=true,changed=false} end,
                RestorePayload=function(self,raw) self.PayloadJson=raw end}
            components['script.CharacterDataComponent']=characters
            components['script.PlayerInventoryComponent']={}
            components['script.PendingJobComponent']={}
            components['script.PlayerResourceComponent']={PayloadJson='{}',
                RestorePayload=function(self,raw) self.PayloadJson=raw end}
            _DungeonCatalogLogic={GetDungeon=function() return {enabled=true} end}
            _ExplorationRuleCatalogLogic={GetInteger=function() return 3 end}
            queries,generated=0,0
            _SharedStoragePolicyCatalogLogic={GetInteger=function() return 1 end}
            _SharedEndgameStorageLogic={QuerySnapshots=function()
                queries=queries+1
                return {ok=true,snapshots={}}
            end}
            runState.StartRun=function(self,request)
                generated=generated+1
                local data={state='ACTIVE',version=9,lastActionId=request.clientActionId,
                    run={state='ACTIVE',runId='ordinary-new',startActionId=request.clientActionId}}
                self:RestorePayload(_HttpService:JSONEncode(data))
                return {ok=true,code='OK',version=9,mutated=true,run=copy(data.run)}
            end
            function dispatch()
                return coordinator:RunAccountOperation('DISPATCH_TEST',true,function()
                    return _ManualExplorationApplicationLogic:StartRun(owner,8,'ordinary-start','STANDARD','D','squad-1')
                end)
            end
        """)

    def test_dispatch_preserves_recovery_before_replacing_claimed_run(self):
        for recovered in (False, True):
            with self.subTest(already_recovered_in_memory=recovered):
                self.setUp()
                if recovered:
                    self.lua.execute('assertRecovered(entry())')
                self.prepare_dispatch()
                self.lua.execute("""
                    assert(dispatch().ok)
                    assert(persisted.ActiveRun and generated==1)
                    reload(persisted.League or savedLeague,persisted.ActiveRun)
                    local result=entry()
                    assert(result.ok,result.code)
                    assert(result.league.settlement.available,
                        'ordinary dispatch discarded the only recoverable League claim')
                    assert(not result.league.pendingMatchOpen and league:GetData().season.currentRound==2)
                    assert(rounds==1 and league:GetData().ticket.balance==0)
                """)

    def test_dispatch_save_failure_retains_claimed_run_for_retry(self):
        self.prepare_dispatch()
        self.lua.execute("""
            save_ok=false
            local result=dispatch()
            assert(not result.ok and result.code=='SAVE_FAILED')
            assert(runState.PayloadJson==savedRun and generated==0 and queries==0,
                'failed League preservation reached new run generation')
            assert(league:GetPendingSettlement()~=nil and rounds==1)
            save_ok=true
            assert(dispatch().ok and generated==1 and rounds==1)
            reload(persisted.League,persisted.ActiveRun)
            assert(entry().league.settlement.available)
        """)

    def test_dispatch_does_not_settle_auto_or_new_manual_entry_or_acknowledged_result(self):
        for variant in ('AUTO', 'NEW_MANUAL', 'ACKNOWLEDGED', 'NO_MATCH'):
            with self.subTest(variant=variant):
                self.setUp()
                self.lua.globals().dispatch_variant=variant
                self.lua.execute("""
                    if dispatch_variant=='ACKNOWLEDGED' then
                        assert(ack(entry().league.settlement.settlementId).ok)
                    else
                        local data=league:GetData()
                        if dispatch_variant=='AUTO' then data.pendingMatch.progressMode='AUTO'
                        elseif dispatch_variant=='NEW_MANUAL' then data.pendingMatch.clientActionId='new-league-entry'
                        else data.pendingMatch={active=false} end
                        league:Store(data)
                    end
                    roundsBefore=rounds
                    writes={}
                """)
                self.prepare_dispatch()
                self.lua.execute("""
                    assert(dispatch().ok and generated==1)
                    assert(rounds==roundsBefore and #writes==1 and writes[1].reason=='MANUAL_DISPATCH')
                """)

    def test_invalid_dispatch_does_not_recover_or_save_league(self):
        self.prepare_dispatch()
        self.lua.execute("""
            _DungeonCatalogLogic.GetDungeon=function() return nil end
            local result=dispatch()
            assert(not result.ok and result.code=='DUNGEON_INVALID')
            assert(league.PayloadJson==savedLeague and runState.PayloadJson==savedRun)
            assert(rounds==0 and #writes==0 and queries==0 and generated==0)
        """)

    def test_incomplete_matching_claim_blocks_replacement_without_grants(self):
        self.lua.execute("""
            local data=runState:GetData()
            data.run.settlement.state='GRANT_INVENTORY'
            runState:RestorePayload(_HttpService:JSONEncode(data))
            invalidRun=runState.PayloadJson
        """)
        self.prepare_dispatch()
        self.lua.execute("""
            assert(not dispatch().ok)
            assert(runState.PayloadJson==invalidRun and league.PayloadJson==savedLeague)
            assert(rounds==0 and #writes==0 and queries==0 and generated==0)
        """)

    def test_dispatch_failure_after_preservation_keeps_durable_settlement_and_claim(self):
        self.prepare_dispatch()
        self.lua.execute("""
            local save=manager.SaveDomainsAtomicAndWait
            manager.SaveDomainsAtomicAndWait=function(self,keys,reason)
                save_ok=reason~='MANUAL_DISPATCH'
                return save(self,keys,reason)
            end
            local result=dispatch()
            assert(not result.ok and result.code=='SAVE_FAILED')
            assert(runState.PayloadJson==savedRun and persisted.ActiveRun==nil and persisted.League)
            reload(persisted.League,savedRun)
            assert(entry().league.settlement.available and rounds==1)
        """)

    def test_stale_direct_start_cannot_replace_claimed_match_or_pending_settlement(self):
        self.lua.execute("""
            local before=league.PayloadJson
            local stale=_LeagueApplicationLogic:BeginMatch(owner,'{}','stale-start',false)
            assert(not stale.ok and stale.code=='LEAGUE_MATCH_ALREADY_OPEN')
            assert(league.PayloadJson==before and rounds==0 and #writes==0)
            assertRecovered(entry())
            before=league.PayloadJson
            stale=_LeagueApplicationLogic:BeginMatch(owner,'{}','stale-start',false)
            assert(not stale.ok and stale.code=='LEAGUE_SETTLEMENT_PENDING')
            assert(league.PayloadJson==before and rounds==1 and #writes==0)
            assert(runState.PayloadJson==savedRun and league:GetData().ticket.balance==0)
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
