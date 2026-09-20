"""Exercise authored manual claim/reload/League scoring; engine IO is explicit.

Actual methods own claim validation, completion, public run projection, League
identity checks, summary/scoring, and UoW commit. JSON/native persistence,
catalog lookup, reward-stage magnitude, character meta/outbox delivery, manual
graph projection, and season round simulation are deterministic ports below.
This is not a Maker build, real storage failure, or reconnect integration test.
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


class ManualClaimRecoveryRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.harness = create_harness()
        cls.lua = cls.harness.lua
        for name, methods in [
            ("LeagueApplicationLogic", {"Failure", "ResolveProgressMode",
                "ResolveSettlementTarget", "SettleMatch", "ApplyMatchSettlement"}),
            ("PlayerLeagueComponent", None),
            ("PlayerRunStateComponent", {"Hydrate", "GetData", "PrepareRunClaim",
                "CommitRunClaim", "RestorePayload", "CreateWorkingCopy", "Success",
                "BuildClientRun", "ProjectClientManual", "Failure"}),
            ("ExplorationSettlementApplicationLogic", {"ClaimManual"}),
            ("SettlementLogic", {"EnsureSettlement", "ResumeAll"}),
            ("LeagueMatchDomainLogic", {"ReadCount", "BuildPerformanceScoreBreakdown"}),
            ("PlayerRunStateClientProjectionSupportLogic", None),
        ]:
            cls.harness.load_class(name, methods)
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/LeagueRuleData.csv").open(
                encoding="utf-8-sig", newline="") as source:
            cls.league_rules = {
                row["ruleKey"]: int(row["value"])
                for row in csv.DictReader(source) if row["enabled"] == "true"
            }

    def setUp(self):
        self.lua.globals().league_rule = lambda key: self.league_rules[key]
        self.lua.execute("""
            _MasterDataValueLogic.CopyJsonSafe = _MasterDataValueLogic.CopyValue
            _PersistenceDomainRegistryLogic.ActiveRunKey = 'ActiveRun'
            _PersistenceDomainRegistryLogic.RunHistoryKey = 'RunHistory'
            _PersistenceDomainRegistryLogic.GameplayFactOutboxKey = 'GameplayFactOutbox'
            _PersistenceDomainRegistryLogic.PlayerCoreKey = 'PlayerCore'
            _PersistenceDomainRegistryLogic.LeagueKey = 'League'
            _UtcSchedulePolicyLogic = {NowUtcMs=function() return 1000 end}
            _LeagueCatalogLogic = {GetRuleInteger=function(self,key) return league_rule(key) end}
            _LeagueTicketPolicyLogic = {NormalizeTicketState=function(self,state) return state end}
            _ResourceEconomyCatalogLogic = {GetSettlementNumber=function() return 64 end}
            _ExplorationRunQueryLogic = {IsPlayerTerminalForSettlement=function() return true end}
            _ManualExplorationProjectionPolicyLogic = {ProjectClientManual=function() return nil end}
            _ExplorationSettlementApplicationLogic.SaveManualReplayArchive =
                function() return {ok=true, storageKey='replay-test'} end
            _ExplorationSettlementApplicationLogic.ApplyManualCharacterMeta = function() return false end
            -- This fixture ports history; archive/evidence regressions exercise its actual writer.
            _ExplorationSettlementApplicationLogic.RecordClaimEvidence = function() end
            grants, stages, drains, dirty, writes, persisted = 0, 0, 0, {}, {}, {}
            _GameplayFactOutboxLogic = {
                Stage=function() stages=stages+1 return true end,
                Drain=function() drains=drains+1 end
            }
            _SettlementLogic.ApplyCurrentStage = function(self,run,settlement,domains)
                -- Deterministic reward-stage port; retry must never reenter it.
                grants=grants+1
                local resourceData=domains.resources:GetData()
                resourceData.gold=resourceData.gold+settlement.cargo.gold
                domains.resources:RestorePayload(_HttpService:JSONEncode(resourceData))
                settlement.state='COMPLETE'
                return {ok=true, settlement=settlement}
            end
            _LeagueSeasonDomainLogic = {
                ApplyRegularRound=function(self,season,score)
                    season.currentRound=season.currentRound+1
                    season.lastScore=score
                    return {ok=true, roundIndex=1, playerEntries={}, otherEntries={},
                        beforeStandings={}, afterStandings={}}
                end,
                ApplyPlayoffMatch=function(self,season,score) return self:ApplyRegularRound(season,score) end
            }
            _LeaguePromotionDomainLogic = {ResolveCompletionIfDue=function()
                return {ok=true, code='IN_PROGRESS'} end}
            _LeagueApplicationLogic.ResolveProfile=function() return {} end
            _LeagueProjectionSupportLogic.BuildLeagueView=function(self,data)
                return {settlement=copy(data.pendingSettlement), currentRound=data.season.currentRound}
            end
            coordinator={WriteInProgress=false, MarkDomainDirty=function(self,key) dirty[key]=true end}
            manager={LoadComplete=true, LoadSucceeded=true, RequestReady=true,
                MarkDomainsDirty=function(self,keys) for _,key in ipairs(keys) do dirty[key]=true end end,
                SaveDomainsAtomicAndWait=function(self,keys,reason)
                    table.insert(writes,{keys=copy(keys),reason=reason})
                    for _,key in ipairs(keys) do
                        local descriptor=_PersistenceDomainRegistryLogic:GetDescriptor(key)
                        persisted[key]=owner:GetComponent(descriptor.componentType).PayloadJson
                    end
                    return true
                end
            }
            components={}
            owner={GetComponent=function(self,name) return components[name] end}
            function makeComponent(data)
                return {PayloadJson=_HttpService:JSONEncode(data or {}),
                    RestorePayload=function(self,raw) self.PayloadJson=raw end,
                    GetData=function(self) return _HttpService:JSONDecode(self.PayloadJson) end}
            end
            resources=makeComponent({gold=20})
            characters,inventory,history,factOutbox,core=
                makeComponent(),makeComponent(),makeComponent(),makeComponent(),makeComponent()
            characters.ClearRunLock=function() end
            core.GrantExpeditionExperience=function() end
            function makeRunState(raw)
                local component=setmetatable({Entity=owner, CachedJson='', CachedData=nil,
                    EncodeData=function(self,data) return _HttpService:JSONEncode(data) end},
                    {__index=_PlayerRunStateComponent})
                component:Hydrate(raw)
                return component
            end
            function makeLeague(raw)
                local component=setmetatable({Entity=owner,CachedJson='',CachedData=nil,
                    SeasonHistoryLimit=6,_T={}}, {__index=_PlayerLeagueComponent})
                component:Hydrate(raw)
                return component
            end
            local leagueData={schemaVersion=1,dataVersion=1,hasSeason=true,
                season={schemaVersion=1,seasonIndex=1,tierId='BRONZE',phase='REGULAR',
                    currentRound=1,playerTeamIndex=1,teams={{power=1}}},
                ticket={balance=1},pendingMatch={active=true,progressMode='MANUAL',
                    phase='REGULAR',roundIndex=1,dungeonId='D-LEAGUE',squadId='squad-league',
                    memberIds={'C1','C2','C3'},clientActionId='league-entry'},
                pendingSettlement={active=false},lastAcknowledgedSettlementId='',
                seasonHistory={schemaVersion=1}}
            savedLeague=_HttpService:JSONEncode(leagueData)
            league=makeLeague(savedLeague)
            runState=makeRunState(_HttpService:JSONEncode({
                state='FINISHED_UNCLAIMED',version=7,
                run={state='FINISHED_UNCLAIMED',runId='run-league',dungeonId='D-LEAGUE',
                    ownerProfileCode='private-owner',seed='private-seed',
                    combatantSnapshots={privateMarker='private-combatant'},
                    squadId='squad-league',startActionId='league-entry-run',
                    memberIds={'C1','C2','C3'},settlementOutcome='SUCCESS',winner='PARTY',
                    combat={rivalDefeatCount=9},
                    settlement={state='GRANT_CURRENCY',settlementId='private-settlement',
                        claimToken='private-claim-token',
                        cargo={gold=5,explorationScore=60,walletRewards={expedition_token=3}},
                        reportFacts={}}}
            }))
            components['script.PlayerDBManagerComponent']=manager
            components['script.PlayerSaveCoordinatorComponent']=coordinator
            components['script.PlayerLeagueComponent']=league
            components['script.PlayerRunStateComponent']=runState
            components['script.PlayerResourceComponent']=resources
            components['script.CharacterDataComponent']=characters
            components['script.PlayerInventoryComponent']=inventory
            components['script.RunHistoryComponent']=history
            components['script.PlayerGameplayFactOutboxComponent']=factOutbox
            components['script.PlayerCoreDataComponent']=core
            _LeagueApplicationLogic.ResolveDomains=function()
                return {league=league,runState=runState} end
            function claimNormally()
                local claim=_ExplorationSettlementApplicationLogic:ClaimManual(
                    owner,'private-owner','run-league',7,'claim-original')
                assert(claim.ok and claim.duplicate~=true)
                assert(grants==1 and resources:GetData().gold==25 and #writes==1)
                assert(persisted.ActiveRun==runState.PayloadJson and persisted.Resources==resources.PayloadJson)
                assert(persisted.League==nil,'claim unexpectedly wrote a second League transaction')
                assert(runState:GetData().run.settlement.state=='COMPLETE')
                return claim
            end
            function reloadClaimBoundary()
                -- The claim's saved bytes and prior League bytes construct independent components.
                runState=makeRunState(persisted.ActiveRun)
                league=makeLeague(savedLeague)
                components['script.PlayerRunStateComponent']=runState
                components['script.PlayerLeagueComponent']=league
            end
            function scoreClaim(claim,action)
                local result=_LeagueApplicationLogic:SettleMatch(owner,'run-league',claim,action)
                assert(result.ok,result.code)
                return copy(league:GetData().pendingSettlement.playerScoreBreakdown)
            end
            function assertSameScore(expected,actual)
                for _,key in ipairs({'base','resource','token','rivalDefeat','bossBonus','total'}) do
                    assert(actual[key]==expected[key],key..' changed across claim recovery: '
                        ..tostring(expected[key])..' -> '..tostring(actual[key]))
                end
            end
            function assertPublicClaim(claim)
                local raw=_HttpService:JSONEncode(claim)
                for _,private in ipairs({'private-owner','private-seed','private-combatant',
                    'private-settlement','private-claim-token'}) do
                    assert(not string.find(raw,private,1,true),'private claim data crossed the response')
                end
                assert(claim.run.settlement==nil and claim.payloadJson==nil)
            end
        """)

    def test_original_claim_uses_current_catalog_score_and_keeps_storage_private(self):
        self.lua.execute("""
            local normal=claimNormally()
            assertPublicClaim(normal)
            local score=scoreClaim(normal,'claim-original')
            assert(score.resource==60*league_rule('SCORE_RESOURCE_COEFFICIENT'))
            assert(score.token==3*league_rule('SCORE_TOKEN_COEFFICIENT'))
            assert(score.rivalDefeat==0,'recovery must preserve the existing projected run metrics')
            assert(#writes==1 and grants==1 and league:GetData().season.currentRound==2)
        """)

    def test_duplicate_claim_after_hydrate_preserves_score_for_same_or_new_action(self):
        for action in ("claim-original", "claim-retry"):
            with self.subTest(action=action):
                self.setUp()
                self.lua.globals().retry_action=action
                self.lua.execute("""
                    local normal=claimNormally()
                    local expected=scoreClaim(normal,'claim-original')
                    reloadClaimBoundary()
                    local savedRun=runState.PayloadJson
                    local retry=_ExplorationSettlementApplicationLogic:ClaimManual(
                        owner,'private-owner','run-league',7,retry_action)
                    assert(retry.ok and retry.duplicate,'completed claim did not accept stale-version retry')
                    assert(retry.cargo==nil,'do not replay public cargo to fix internal League scoring')
                    assertPublicClaim(retry)
                    local actual=scoreClaim(retry,retry_action)
                    assertSameScore(expected,actual)
                    assert(runState.PayloadJson==savedRun and resources:GetData().gold==25)
                    assert(grants==1 and stages==1 and #writes==1,'duplicate issued another reward/write')
                    assert(league:GetData().season.currentRound==2)
                    local repeated=_LeagueApplicationLogic:SettleMatch(owner,'run-league',retry,retry_action)
                    assert(repeated.ok and repeated.code=='LEAGUE_NO_PENDING_MATCH')
                    assert(league:GetData().season.currentRound==2 and #writes==1)
                """)

    def test_missing_or_forged_claim_dto_does_not_change_canonical_score(self):
        for variant in ("missing", "forged"):
            with self.subTest(variant=variant):
                self.setUp()
                self.lua.globals().dto_variant=variant
                self.lua.execute("""
                    local normal=claimNormally()
                    local expected=scoreClaim(normal,'claim-original')
                    reloadClaimBoundary()
                    local raw=runState.PayloadJson
                    local supplied=nil
                    if dto_variant=='forged' then
                        supplied={run={settlementOutcome='FAILED',winner='MONSTER',
                            combat={rivalDefeatCount=999}},cargo={explorationScore=999999,
                            walletRewards={expedition_token=888888}}}
                    end
                    local actual=scoreClaim(supplied,'claim-recovery')
                    assertSameScore(expected,actual)
                    assert(runState.PayloadJson==raw and grants==1 and #writes==1)
                """)

    def test_incomplete_canonical_settlement_cannot_score_even_with_complete_dto(self):
        for variant in ("missing_settlement", "incomplete", "missing_cargo"):
            with self.subTest(variant=variant):
                self.setUp()
                self.lua.globals().invalid_variant=variant
                self.lua.execute("""
                    local normal=claimNormally()
                    local data=runState:CreateWorkingCopy()
                    if invalid_variant=='missing_settlement' then data.run.settlement=nil
                    elseif invalid_variant=='incomplete' then data.run.settlement.state='GRANT_INVENTORY'
                    else data.run.settlement.cargo=nil end
                    runState:RestorePayload(_HttpService:JSONEncode(data))
                    local before=league.PayloadJson
                    local result=_LeagueApplicationLogic:SettleMatch(owner,'run-league',normal,'claim-recovery')
                    assert(not result.ok,'incomplete canonical settlement reached League scoring')
                    assert(league.PayloadJson==before and #writes==1 and grants==1)
                """)

    def test_claim_owner_guard_precedes_duplicate_and_league_identity_remains_strict(self):
        self.lua.execute("""
            local normal=claimNormally()
            local wrongOwner=_ExplorationSettlementApplicationLogic:ClaimManual(
                owner,'different-owner','run-league',7,'claim-retry')
            assert(not wrongOwner.ok and wrongOwner.code=='NOT_OWNER')
            assert(grants==1 and #writes==1)
        """)
        for field in ("runId", "dungeonId", "squadId", "startActionId",
                      "memberIds", "outerState", "innerState"):
            with self.subTest(field=field):
                self.setUp()
                self.lua.globals().identity_field=field
                self.lua.execute("""
                    local normal=claimNormally()
                    local data=runState:CreateWorkingCopy()
                    if identity_field=='memberIds' then data.run.memberIds={'C2','C1','C3'}
                    elseif identity_field=='outerState' then data.state='FINISHED_UNCLAIMED'
                    elseif identity_field=='innerState' then data.run.state='FINISHED_UNCLAIMED'
                    else data.run[identity_field]='different-identity' end
                    runState:RestorePayload(_HttpService:JSONEncode(data))
                    local before=league.PayloadJson
                    local result=_LeagueApplicationLogic:SettleMatch(owner,'run-league',normal,'claim-retry')
                    assert(not result.ok and result.code=='LEAGUE_MATCH_RUN_MISMATCH')
                    assert(league.PayloadJson==before and grants==1 and #writes==1)
                """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
