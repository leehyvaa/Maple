"""Six isolated Lua worlds share only native storage bytes, never tables/entities.

Runs authored season codecs, CAS/application, queue/submission/round application,
archive and per-owner projections. Combat simulation is a deterministic port:
this suite tests distributed orchestration, not combat balance or MSW transport.
"""
import csv
import json
import sys
import unittest
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / '.builder-work/ui-review-deps'))
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class NativeStorage:
    def __init__(self):
        self.values = {}
        self.counters = {}
        self.writes = []
        self.before_update = None
        self.set_error = 0
        self.commit_on_error = False
        self.fail_parts = False
        self.missing_code = 0  # Maker native GetAndWait observation: success + nil.
        self.get_error = 0

    def attach(self, h):
        lua = h.lua

        def global_store(_, name):
            def get(_s, key):
                if self.get_error:
                    return self.get_error, None
                value = self.values.get((name, key))
                return (self.missing_code, None) if value is None else (0, value)

            def put(_s, key, value):
                self.writes.append(('set', name, key))
                if not self.set_error or self.commit_on_error:
                    self.values[name, key] = value
                return self.set_error

            def update(_s, key, expected, value):
                if self.before_update:
                    callback, self.before_update = self.before_update, None
                    callback()
                previous = self.values.get((name, key))
                if previous is None:
                    return 1000002, None  # MSW Update cannot create.
                if previous != expected:
                    return 2000000, previous
                self.values[name, key] = value
                self.writes.append(('cas', name, key))
                return 0, value

            def batch_put(_s, values):
                if self.fail_parts:
                    return 1000006, lua.table()
                keys = []
                for key, value in values.items():
                    self.values[name, key] = value
                    keys.append(key)
                return 0, lua.table_from(keys)

            def batch_get(_s, keys):
                items = []
                for _i, key in keys.items():
                    if (name, key) in self.values:
                        items.append({'KeyInfo': {'Key': key}, 'Value': self.values[name, key]})
                return 0, lua.table_from({'IsLastPage': True,
                    'GetCurrentPageDatas': lambda _p: lua.table_from(items, recursive=True)})

            return lua.table_from({'GetAndWait': get, 'SetAndWait': put,
                'UpdateAndWait': update, 'BatchSetAndWait': batch_put,
                'TransactSetAndWait': batch_put, 'BatchGetAndWait': batch_get})

        def sortable_store(_, name):
            def increase(_s, key, delta):
                self.counters[name, key] = self.counters.get((name, key), 0) + delta
                return 0, self.counters[name, key]

            def put(_s, key, value):
                self.counters[name, key] = value
                return 0
            return lua.table_from({'IncreaseAndWait': increase, 'SetAndWait': put})

        lua.globals()._DataStorageService = lua.table_from({
            'GetGlobalDataStorage': global_store, 'GetSortableDataStorage': sortable_store})


def world(db, index):
    h = create_harness()
    h.load_class('HeadlessCombatLogic', {'YieldSimulationFrame', 'IsAtomicSimulation', 'CanContinueSimulationFrame', 'HasSimulationFrameBudget'})
    lua = h.lua
    for name in ('AsyncSnapshotLogic', 'SharedStoragePolicyCatalogLogic', 'SharedEndgameStorageLogic',
                 'SharedEndgameStorageSupportLogic', 'ChampionsSeasonPartStorageLogic',
                 'ChampionsReplayArchiveStorageLogic', 'ChampionsLeagueCatalogLogic',
                 'ChampionsLeaguePolicyLogic', 'ChampionsRegistrationDomainLogic',
                 'ChampionsMatchRosterDomainLogic', 'ChampionsBracketDomainLogic',
                 'ChampionsMatchDomainLogic', 'ChampionsSeasonDomainLogic',
                 'ChampionsSimulationDomainLogic',
                 'ChampionsLeagueLogic', 'EndgameApplicationLogic'):
        h.load_class(name)
    # Real authored data; the calendar is frozen to a single fixture tournament below.
    with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/ChampionsRuleData.csv').open(encoding='utf-8-sig') as stream:
        rules = {row['ruleKey']: int(row['value']) for row in csv.DictReader(stream)}
    with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/SharedStoragePolicyData.csv').open(encoding='utf-8-sig') as stream:
        policy = list(csv.DictReader(stream))
    lua.globals().championRules = lua.table_from(rules)
    lua.globals().sharedPolicy = lua.table_from({row['policyKey']: row.get('stringValue') or int(row['numberValue']) for row in policy})
    lua.globals()._UtilLogic.NewGuid = lambda _s: uuid.uuid4().hex
    lua.globals().actorId = f'U{index}'
    lua.execute(SETUP)
    db.attach(h)
    return h


SETUP = r'''
Environment.IsPublishedPlay=function() return true end
DateTime.UtcNow.Elapsed=1000
_UtilLogic.ElapsedSeconds=0
_TimerService={SetTimerOnce=function() return 1 end, SetTimerRepeat=function() return 2 end, ClearTimer=function() end}
SendEventRequestResultCode={OK=0}
ChampionsSeasonChangedEvent=function() return {} end
notifications={}
_WorldInstanceService={RequestSendEventToAllWorldInstancesAsync=function(_,event,cb)
    table.insert(notifications,event.SeasonId); cb(0,event) end}
_SharedStoragePolicyCatalogLogic.EnsureLoaded=function() return true end
_SharedStoragePolicyCatalogLogic.GetInteger=function(_,key) return sharedPolicy[key] end
_SharedStoragePolicyCatalogLogic.GetString=function(_,key) return sharedPolicy[key] end
_SharedStoragePolicyCatalogLogic.WaitBeforeCasRetry=function() end
_ChampionsLeaguePolicyLogic.EnsureReady=function() return true end
_ChampionsLeaguePolicyLogic.GetRuleInteger=function(_,key) assert(championRules[key],key);return championRules[key] end
_ChampionsLeagueCatalogLogic.GetRuleInteger=_ChampionsLeaguePolicyLogic.GetRuleInteger
_ChampionsLeaguePolicyLogic.GetLeagueOrder=function() return {{leagueId='TRACK_A'},{leagueId='TRACK_B'}} end
_ChampionsLeaguePolicyLogic.IsLeague=function(_,id) return id=='TRACK_A' or id=='TRACK_B' end
_ChampionsLeaguePolicyLogic.BuildSchedule=function() return {schemaVersion=6,registrationEndsAtUtcMs=2000,
    preliminaryEndsAtUtcMs=10000000,mainEndsAtUtcMs=20000000,finalsEndsAtUtcMs=30000000,endsAtUtcMs=40000000} end
_ChampionsLeaguePolicyLogic.GetEventConditions=function() return {schemaVersion=4,periodSeed=12} end
_ChampionsLeaguePolicyLogic.GetWeeklyConditions=_ChampionsLeaguePolicyLogic.GetEventConditions
_ChampionsLeaguePolicyLogic.BuildWeek=function() return {weekId='TEST',eventId='TEST',active=true} end
_ChampionsLeaguePolicyLogic.BuildEvent=function() return {eventId='TEST',state='ACTIVE',active=true} end
_ChampionsLeaguePolicyLogic.GetFairnessRules=function() return {} end
_ChampionsLeaguePolicyLogic.GetRewardTier=function(_,league,stage,rank) return stage..':'..rank end
_AutoExplorationPolicyCatalogLogic={IsCanonicalStrategyId=function(_,id) return id=='BOSS' end}
_AutoExplorationPolicyCatalogLogic.NormalizeStrategyPlan=function(_,plan)
    if type(plan)~='table' or plan.schemaVersion~=1 or plan.strategyId~='BOSS' then return nil end
    local p=copy(plan);p.huntTokens=p.huntTokens or {};p.avoidTokens=p.avoidTokens or {};p.cooperateTokens=p.cooperateTokens or {};return p end
_EndgameApplicationSupportLogic={SupportListAvailableCharacters=function() return {} end,
    SupportTryGrantChampionsReward=function() return {ok=true,code='RESULTS_PENDING'} end}
_RequestPayloadCodecLogic={DecodeRequestJson=function(_,raw) return _HttpService:JSONDecode(raw) end}
_SystemTextCatalogLogic={Get=function(_,key) return key end}
owner={GetComponent=function(_,name)
    assert(name=='script.PlayerCoreDataComponent','only this instance local owner may be read')
    return {GetOrCreatePublicOwnerId=function() return actorId end} end}
_UserService.UserEntities.Values={owner}
function registration(id)
    local roster={}
    for i=1,9 do roster[i]={sourceCharacterId=id..'C'..i,characterId=id..'C'..i,
        maxHp=100,attack=10,magic=10,defense=5,magicDefense=5,power=50} end
    return {schemaVersion=6,registrationId='R'..id,ownerToken=id,league='TRACK_A',
        rosterSize=9,roster=roster,power=450,prelimMatchesPlayed=0}
end
function submitPlan(match)
    return _HttpService:JSONEncode({matchId=match.matchId,roundIndex=match.roundIndex,
        memberIds={actorId..'C1',actorId..'C2',actorId..'C3'},strategyId='BOSS',
        strategyPlan={schemaVersion=1,strategyId='BOSS',huntTokens={},avoidTokens={},cooperateTokens={}}})
end
-- Only the expensive combat computation is stubbed. Prepare/submit/apply/archive/CAS are authored.
_ChampionsSimulationDomainLogic.SimulateSharedChampionshipRound=function(_,squads,league,roundIndex,conditions)
    local results,jobs,partyMap={},{},{}
    for i,player in ipairs(squads) do
        local pid='P0'..i
        results[player.teamId]={score=100-i,bossWin=false,heavyInjuredIds={}}
        jobs[player.teamId]={jobId=conditions.matchId..':'..roundIndex..':'..pid,partyId=pid,
            directive='BOSS',championshipRound=true,rewardMode='PRACTICE'}
        partyMap[pid]={partyId=pid,snapshots={}}
    end
    return {ok=true,results=results,jobs=jobs,replay={schemaVersion=1,parties=partyMap,nodes={},battleReplays={}}}
end
'''


class CrossInstanceChampions(unittest.TestCase):
    def setUp(self):
        self.db = NativeStorage()

    def test_losing_colliding_plan_variant_cannot_overwrite_committed_round_archive(self):
        h=world(self.db,1)
        h.lua.execute(r'''
            local domain=_ChampionsMatchDomainLogic
            local season=_ChampionsLeagueLogic:CreateSeasonState('TEST')
            season.leagueStates.TRACK_A.state='PRELIMINARY'
            local players={}
            for i=1,6 do
                local id='U'..i
                season.registrations['R'..id]=registration(id)
                players[i]={ownerToken=id,registrationId='R'..id,isFill=false,totalScore=0}
            end
            local firstId='P_4b5ac7ec-a02f-45bc-86d5-c4afd938d968'
            local secondId='P_fccc14b0-a5f4-43aa-82ff-2b10070f1c60'
            season.registrations.RU1.roster[1].sourceCharacterId=firstId
            season.registrations.RU1.roster[2].sourceCharacterId=secondId
            local match=domain:CreateMatch(season,'TRACK_A','PRELIMINARY',players,3000)
            for i=1,6 do
                local id='U'..i
                match.plans[id]={memberIds={id..'C1',id..'C2',id..'C3'},strategyId='BOSS',
                    strategyPlan={schemaVersion=1,strategyId='BOSS'}}
            end
            match.plans.U1.memberIds={firstId,'U1C3','U1C4'}
            local initial=_SharedEndgameStorageLogic:CompareAndSwapSeason('TEST','',season)
            assert(initial.ok,initial.code)
            local losing=copy(season)
            losing.matches[match.matchId].plans.U1.memberIds[1]=secondId
            assert(domain:BuildReplayPlanFingerprint(match)==
                domain:BuildReplayPlanFingerprint(losing.matches[match.matchId]),
                'fixture must collide under the authored legacy plan hash')
            local simulation=_ChampionsSimulationDomainLogic.SimulateSharedChampionshipRound
            _ChampionsSimulationDomainLogic.SimulateSharedChampionshipRound=function(self,entrants,...)
                local result=simulation(self,entrants,...)
                result.replay.selectedMember=entrants[1].combatants[1].sourceCharacterId
                return result
            end
            assert(_ChampionsLeagueLogic:ResolvePendingRound(season,match).ok)
            local firstRef=domain:ResolveOwnerReplayRef(season,'U1')
            local saved=_SharedEndgameStorageLogic:CompareAndSwapSeason('TEST',initial.token,season)
            assert(saved.ok,saved.code)
            local losingMatch=losing.matches[match.matchId]
            assert(_ChampionsLeagueLogic:ResolvePendingRound(losing,losingMatch).ok)
            local losingRef=domain:ResolveOwnerReplayRef(losing,'U1')
            local rejected=_SharedEndgameStorageLogic:CompareAndSwapSeason('TEST',initial.token,losing)
            assert(not rejected.ok and rejected.conflict,'second draft must lose season CAS')
            local loaded=_SharedEndgameStorageLogic:LoadSeasonRecord('TEST');assert(loaded.ok,loaded.code)
            local committedRef=domain:ResolveOwnerReplayRef(loaded.season,'U1')
            local committed=_SharedEndgameStorageLogic:LoadChampionshipReplay(committedRef.cacheKey)
            assert(committed.ok and committed.replay.selectedMember==firstId,
                'losing colliding plan overwrote committed archive')
            assert(firstRef.cacheKey~=losingRef.cacheKey)
            assert(#firstRef.cacheKey==35 and string.match(firstRef.cacheKey,'^CR:%x+$'))
            assert(#_ChampionsReplayArchiveStorageLogic:ChampionshipReplayChunkKey(firstRef.cacheKey,19)<=100)
            local second=_SharedEndgameStorageLogic:LoadChampionshipReplay(losingRef.cacheKey)
            assert(second.ok and second.replay.selectedMember==secondId)
            local legacyKey=_ChampionsReplayArchiveStorageLogic:BuildCacheKey('TEST','LEGACY',1,'7')
            assert(legacyKey=='TEST:LEGACY:R1:V7','legacy addressing API changed')
            assert(_SharedEndgameStorageLogic:SaveChampionshipReplay(legacyKey,{oldHeldReplay=true}).ok)
            local legacy=_SharedEndgameStorageLogic:LoadChampionshipReplay(legacyKey)
            assert(legacy.ok and legacy.replay.oldHeldReplay,'legacy archive lookup changed')
        ''')

    def test_other_matches_cannot_prune_a_players_latest_replay(self):
        h=world(self.db,1)
        h.lua.execute(r'''
            local season=_ChampionsLeagueLogic:CreateSeasonState('TEST')
            local domain=_ChampionsMatchDomainLogic
            for i=1,25 do
                DateTime.UtcNow.Elapsed=i
                local result=domain:ApplyChampionshipReplayBundle(season,
                    {replay={},jobs={['U'..i]={jobId='J'..i,partyId='P01'}}},'M'..i,1,'K'..i,true)
                assert(result.ok)
            end
            for i=1,25 do
                local ref=domain:ResolveOwnerReplayRef(season,'U'..i)
                assert(ref and ref.cacheKey=='K'..i,'other matches pruned latest replay for U'..i)
            end
            local saved=_SharedEndgameStorageLogic:CompareAndSwapSeason('TEST','',season)
            assert(saved.ok,saved.code)
        ''')
        restarted=world(self.db,2)
        restarted.lua.execute(r'''
            local loaded=_SharedEndgameStorageLogic:LoadSeasonRecord('TEST');assert(loaded.ok,loaded.code)
            for i=1,25 do
                local ref=_ChampionsMatchDomainLogic:ResolveOwnerReplayRef(loaded.season,'U'..i)
                assert(ref and ref.cacheKey=='K'..i,'persisted latest replay missing')
            end
        ''')

    def test_superseded_replay_history_stays_bounded_and_ai_seats_do_not_pin_it(self):
        h=world(self.db,1)
        h.lua.execute(r'''
            local season=_ChampionsLeagueLogic:CreateSeasonState('TEST')
            local domain=_ChampionsMatchDomainLogic
            DateTime.UtcNow.Elapsed=1 -- Equal timestamps still need deterministic history pruning.
            for i=1,40 do
                assert(domain:ApplyChampionshipReplayBundle(season,{replay={},jobs={
                    U1={jobId='J'..i,partyId='P01'},['AI:P:'..i]={jobId='A'..i,partyId='P02'}
                }},'M'..i,1,string.format('K%02d',i),true).ok)
            end
            local count=0
            for key,_ in pairs(season.championshipReplayBundles) do if key~='schemaVersion' then count=count+1 end end
            assert(count==20,'AI seats or superseded owners pinned every old replay')
            assert(domain:ResolveOwnerReplayRef(season,'U1').cacheKey=='K40')
            assert(season.championshipReplayBundles.K20==nil)
            for owner,key in pairs(season.latestChampionshipReplayKeyByOwner) do
                if owner~='schemaVersion' then assert(season.championshipReplayBundles[key],'dangling index') end
            end
        ''')

    def test_legacy_missing_and_foreign_owner_indices_are_repaired_before_pruning(self):
        h=world(self.db,1)
        h.lua.execute(r'''
            local season={championshipReplayBundles={schemaVersion=1},
                latestChampionshipReplayKeyByOwner={schemaVersion=1,U1='K2'}}
            for i=1,25 do
                season.championshipReplayBundles['K'..i]={cacheKey='K'..i,createdAtUtcMs=i,
                    roundIndex=1,viewers={['U'..i]={jobId='J'..i}}}
            end
            _ChampionsMatchDomainLogic:PruneReplayBundles(season)
            for i=1,25 do
                local ref=_ChampionsMatchDomainLogic:ResolveOwnerReplayRef(season,'U'..i)
                assert(ref and ref.cacheKey=='K'..i,'legacy index dropped another viewer')
            end
        ''')

    def test_foreign_latest_index_falls_back_to_owned_replay_without_mutating_saved_index(self):
        h=world(self.db,1)
        h.lua.execute(r'''
            local season={schemaVersion=6,championshipReplayBundles={schemaVersion=1,
                OWN={cacheKey='OWN',createdAtUtcMs=10,roundIndex=2,viewers={U1={jobId='old-earned-replay'}}},
                FOREIGN={cacheKey='FOREIGN',createdAtUtcMs=20,roundIndex=3,viewers={U2={jobId='other-owner'}}}},
                latestChampionshipReplayKeyByOwner={schemaVersion=1,U1='FOREIGN'}}
            local raw=_HttpService:JSONEncode(season)
            season=_HttpService:JSONDecode(raw)
            raw=_HttpService:JSONEncode(season)
            local ref=_ChampionsMatchDomainLogic:ResolveOwnerReplayRef(season,'U1')
            assert(ref and ref.cacheKey=='OWN','foreign owner index masked retained own replay')
            assert(ref.viewer.jobId=='old-earned-replay')
            assert(_HttpService:JSONEncode(season)==raw,'read rewrote saved history/index')
            assert(_ChampionsMatchDomainLogic:ResolveOwnerReplayRef(season,'UNKNOWN')==nil)
        ''')

    def test_shared_bundle_is_retained_until_every_real_viewer_has_a_newer_result(self):
        h=world(self.db,1)
        h.lua.execute(r'''
            local season={}
            local domain=_ChampionsMatchDomainLogic
            domain:GetTuning().bundleKeep=1
            local function append(key,viewers)
                assert(domain:ApplyChampionshipReplayBundle(season,{replay={},jobs=viewers},key,1,key,true).ok)
            end
            append('BOTH',{U1={jobId='one'},U2={jobId='two'}})
            append('NEXT1',{U1={jobId='new-one'}})
            assert(season.championshipReplayBundles.BOTH,'U2 still needs this shared result')
            append('NEXT2',{U2={jobId='new-two'}})
            assert(season.championshipReplayBundles.BOTH==nil,'unreferenced history exceeded budget')
            assert(domain:ResolveOwnerReplayRef(season,'U1').cacheKey=='NEXT1')
            assert(domain:ResolveOwnerReplayRef(season,'U2').cacheKey=='NEXT2')
        ''')

    def test_initial_read_failure_does_not_consume_season_creation(self):
        h=world(self.db,1)
        self.db.get_error=1000004
        h.lua.execute("local r=_SharedEndgameStorageLogic:CompareAndSwapSeason('TEST','',_ChampionsLeagueLogic:CreateSeasonState('TEST'));assert(not r.ok)")
        self.assertFalse(self.db.counters, 'read failure permanently consumed the only initializer')
        self.db.get_error=0
        h.lua.execute("local r=_SharedEndgameStorageLogic:CompareAndSwapSeason('TEST','',_ChampionsLeagueLogic:CreateSeasonState('TEST'));assert(r.ok,r.code)")

    def test_frozen_roster_projection_is_private_detached_and_does_not_change_storage(self):
        h=world(self.db,1)
        h.lua.execute(r'''
            local original=registration('U1')
            local season=_ChampionsLeagueLogic:CreateSeasonState('TEST')
            season.registrations[original.registrationId]=original
            local raw=_HttpService:JSONEncode(season)
            local view=_ChampionsLeagueLogic:BuildClientView(season,'U1')
            assert(view.serverNowUtcMs==DateTime.UtcNow.Elapsed)
            local roster=view.playerRegistration.rosterCandidates
            assert(#roster==9 and roster[1].characterId==original.roster[1].sourceCharacterId)
            assert(roster[1].attack==nil and roster[1].skillIds==nil,'selector leaked the combat snapshot')
            roster[1].characterId='changed';roster[1].displayName='changed'
            assert(_HttpService:JSONEncode(season)==raw,'client metadata mutated the stored registration')
            local stranger=_ChampionsLeagueLogic:BuildClientView(season,'U2')
            assert(not stranger.playerRegistration.registered and stranger.playerRegistration.rosterCandidates==nil)
            local restored=_HttpService:JSONDecode(raw)
            savedProjectionSource=raw
            reloadedProjectionSource=_HttpService:JSONEncode(restored)
        ''')
        self.assertEqual(json.loads(h.lua.globals().savedProjectionSource),
                         json.loads(h.lua.globals().reloadedProjectionSource))

    def test_idle_hint_read_lost_response_is_retried(self):
        h=create_harness()
        h.load_class('ChampionsSeasonRefreshLogic')
        h.load_class('HeadquartersUILogic',{'RequestSeasonRefresh','NeedsSeasonRefresh'})
        h.lua.execute(r'''
            _UtilLogic.ElapsedSeconds=100
            _UIScreenStateLogic={CurrentLayer='MODAL',CurrentScreen='PRODUCT_HOME'}
            local view=_HeadquartersUILogic
            view.CurrentScreen='CHAMPIONS';view.GetBridge=function() return {} end
            view.GetSeason=function() return {seasonId='S',playerMatch={}} end
            local count=0
            _GameRequestBridgeSeasonLogic={RequestGetSeason=function() count=count+1 end}
            local sync=_ChampionsSeasonRefreshLogic
            sync:InvalidateSeason('S');sync:Tick();assert(count==1)
            _UtilLogic.ElapsedSeconds=131
            sync:Tick();sync:Tick();sync:Tick()
            assert(count==2,'idle hint response loss permanently stopped automatic refresh')
        ''')

    def test_command_timeout_reconciles_without_resending_or_accepting_late_reply(self):
        sys.path.insert(0, str(ROOT / 'tools/msw/tests/ui'))
        from ui_request_ownership_regression import load_authored_handler
        h=create_harness()
        h.load_class('ChampionsSeasonRefreshLogic')
        h.load_class('HeadquartersUILogic',{'RequestSeasonRefresh','NeedsSeasonRefresh',
            'BeginChampionsMutation','RefreshChampionsActionButtons','ShowChampionsRequestFailure',
            'GetPresenterContext','HandleHeadquartersSeasonResult'})
        h.load_class('HeadquartersChampionsPresenterLogic',{'JoinQueue','BuildActionState'})
        load_authored_handler(h,'HeadquartersUILogic','OnHeadquartersRequestResult')
        h.lua.execute(r'''
            _UtilLogic.ElapsedSeconds=100
            _UIScreenStateLogic={CurrentLayer='MODAL',CurrentScreen='PRODUCT_HOME'}
            local view=_HeadquartersUILogic
            view.CurrentScreen='CHAMPIONS';view.GetBridge=function() return {} end
            view.SelectedLeague='TRACK_A'
            view.GetSeason=function() return {seasonId='S',playerMatch={},
                leagues={TRACK_A={state='PRELIMINARY'}},playerRegistration={registered=true,league='TRACK_A'}} end
            view.RegisterSeasonButton=nil;view.JoinChampionsQueueButton=nil;view.SubmitChampionsRoundButton=nil
            view.SetState=function() end
            _PresentationCopyCatalogLogic={Text=function(_,key) return key end}
            local reads,commands=0,0
            _GameRequestBridgeSeasonLogic={RequestGetSeason=function() reads=reads+1 end,
                RequestJoinChampionsQueue=function() commands=commands+1 end}
            local context=view:GetPresenterContext()
            _HeadquartersChampionsPresenterLogic:JoinQueue(context)
            local commandId=view._T.hqMutationIds.JoinChampionsQueue
            assert(commandId and commands==1 and view:NeedsSeasonRefresh())
            _HeadquartersChampionsPresenterLogic:JoinQueue(context)
            assert(commands==1,'pending command was duplicated')
            local sync=_ChampionsSeasonRefreshLogic
            sync:Tick();sync:Tick();sync:Tick();assert(reads==0)
            _UtilLogic.ElapsedSeconds=131;sync:Tick()
            assert(reads==1 and commands==1,'timeout must issue only a read')
            assert(view._T.hqMutationIds.JoinChampionsQueue==nil)
            _HeadquartersChampionsPresenterLogic:JoinQueue(context)
            assert(commands==1,'uncertain command allowed another mutation before reconciliation')
            view.ScreenRoot={Enable=true}
            _HeadquartersAlliancePresenterLogic={IsAllianceOperation=function() return false end}
            local payload={season={seasonId='S',playerMatch={},playerRegistration={}}}
            local envelope={clientActionId=commandId,ok=true,payloadJson='fixture'}
            local decoded=0
            _UIPresentationEventBusLogic={DecodePresentationEnvelope=function() return envelope end,
                DecodeObject=function() decoded=decoded+1;return payload end}
            view:OnHeadquartersRequestResult({Action='JoinChampionsQueue',Topic='REQUEST_RESULT'})
            assert(decoded==0 and view:NeedsSeasonRefresh(),'late command was accepted')
            -- Failed read retains reconciliation even though this player was previously idle.
            envelope={clientActionId=view._T.hqReadIds.GetSeason,ok=false,code='TEMPORARY'}
            view.FormatErrorMessage=function() return '' end
            view:OnHeadquartersRequestResult({Action='GetSeason',Topic='REQUEST_RESULT'})
            assert(view:NeedsSeasonRefresh())
            _UtilLogic.ElapsedSeconds=147;sync:Tick();sync:Tick();sync:Tick();assert(reads==2)
            -- Successful real response handling clears the retry condition; visual ports are inert.
            _HeadquartersChampionsPresenterLogic.CaptureSeasonPayload=function() end
            _HeadquartersChampionsPresenterLogic.RefreshStrategySummary=function() end
            view.UpdateLeagueButtons=function() end
            view.BuildHeadquartersSeasonLines=function() return {} end
            view.RegisterSeasonButton=nil;view.JoinChampionsQueueButton=nil;view.SubmitChampionsRoundButton=nil
            view.ChampionsBody={Text=''}
            envelope={clientActionId=view._T.hqReadIds.GetSeason,ok=true,payloadJson='fixture'}
            view:OnHeadquartersRequestResult({Action='GetSeason',Topic='REQUEST_RESULT'})
            assert(decoded==1 and not view:NeedsSeasonRefresh() and not view._T.championsCommandUncertain)
            _UtilLogic.ElapsedSeconds=200;for i=1,6 do sync:Tick() end;assert(reads==2)
        ''')

    def test_notification_transport_exception_is_isolated_after_commit(self):
        h=world(self.db,1)
        h.lua.execute(r'''
            local r=_SharedEndgameStorageLogic:CompareAndSwapSeason('TEST','',_ChampionsLeagueLogic:CreateSeasonState('TEST'))
            assert(r.ok,r.code)
            _WorldInstanceService.RequestSendEventToAllWorldInstancesAsync=function() error('transport unavailable') end
            _ChampionsSeasonPartStorageLogic:FlushSeasonNotifications()
            assert(_ChampionsSeasonPartStorageLogic.NotificationTimerId==0)
            assert(_SharedEndgameStorageLogic:LoadSeasonRecord('TEST').ok)
        ''')

    def test_client_conditions_hide_seed_without_changing_authoritative_season(self):
        h = world(self.db, 1)
        h.lua.execute(r'''
            local season=_ChampionsLeagueLogic:CreateSeasonState('TEST')
            local seed=season.conditions.periodSeed
            assert(type(seed)=='number' and seed>0)
            local view=_ChampionsLeagueLogic:BuildClientView(season,'U1')
            assert(view.conditions.periodSeed==nil)
            assert(view.conditions.mutationId==season.conditions.mutationId)
            assert(view.conditions.terrainId==season.conditions.terrainId)
            assert(season.conditions.periodSeed==seed)
            assert(_SharedEndgameStorageLogic:CompareAndSwapSeason('TEST','',season).ok)
            local response=_EndgameApplicationLogic:GetSeason(owner)
            assert(response.ok and response.season.conditions.periodSeed==nil)
            local saved=_SharedEndgameStorageLogic:LoadSeasonRecord('TEST')
            assert(saved.ok and saved.season.conditions.periodSeed==seed)
        ''')

    def test_mutation_responses_hide_rival_plans_without_erasing_committed_match(self):
        worlds = [world(self.db, i) for i in range(1, 7)]
        for h in worlds:
            h.lua.execute("local r=_EndgameApplicationLogic:PersistSeasonRegistration('TEST',registration(actorId),'register-'..actorId,1000);assert(r.ok,r.code)")
        for h in worlds:
            h.lua.execute("DateTime.UtcNow.Elapsed=3000;local r=_EndgameApplicationLogic:JoinChampionsQueue(owner,'join-'..actorId);assert(r.ok,r.code);assert(r.match==nil and r.pendingRound==nil)")
        for h in worlds:
            h.lua.execute("local loaded=_SharedEndgameStorageLogic:LoadSeasonRecord('TEST');match=_ChampionsMatchDomainLogic:FindActiveMatch(loaded.season,actorId);assert(match)")
        worlds[5].lua.execute("local r=_EndgameApplicationLogic:JoinChampionsQueue(owner,'join-U6');assert(r.ok and r.duplicate and r.match==nil and r.pendingRound==nil)")
        # U2 commits first; U1 rejoining before submission must not see U2's frozen plan.
        worlds[1].lua.execute("local r=_EndgameApplicationLogic:SubmitChampionsRound(owner,submitPlan(match),'plan-U2');assert(r.ok and r.season.playerMatch.submitted and r.match==nil and r.pendingRound==nil)")
        worlds[0].lua.execute(r'''
            local r=_EndgameApplicationLogic:JoinChampionsQueue(owner,'rejoin-U1')
            assert(r.ok and r.duplicate and r.season.playerMatch.active and not r.season.playerMatch.submitted)
            assert(r.match==nil and r.pendingRound==nil and r.season.playerMatch.plans==nil)
            local saved=_SharedEndgameStorageLogic:LoadSeasonRecord('TEST')
            local authoritative=_ChampionsMatchDomainLogic:FindActiveMatch(saved.season,actorId)
            assert(authoritative.plans.U2 and authoritative.plans.U2.strategyId=='BOSS')
            assert(authoritative.plans.U1==nil)
            local bad=_EndgameApplicationLogic:SubmitChampionsRound(owner,'{}','bad-U1')
            assert(not bad.ok and bad.match==nil and bad.pendingRound==nil)
            local submitted=_EndgameApplicationLogic:SubmitChampionsRound(owner,submitPlan(match),'plan-U1')
            assert(submitted.ok and submitted.season.playerMatch.submitted)
            assert(submitted.match==nil and submitted.pendingRound==nil)
            local duplicate=_EndgameApplicationLogic:SubmitChampionsRound(owner,submitPlan(match),'plan-U1')
            assert(duplicate.ok and duplicate.duplicate and duplicate.alreadySubmitted)
            assert(duplicate.match==nil and duplicate.pendingRound==nil)
        ''')
        for h in worlds[2:]:
            h.lua.execute("local r=_EndgameApplicationLogic:SubmitChampionsRound(owner,submitPlan(match),'plan-'..actorId);assert(r.ok,r.code);assert(r.match==nil and r.pendingRound==nil)")
        restarted = world(self.db, 1)
        restarted.lua.execute(r'''
            -- Reconnection preserves the current UTC phase; world() starts at registration time.
            DateTime.UtcNow.Elapsed=3000
            local view=_EndgameApplicationLogic:GetSeason(owner)
            assert(view.ok and view.match==nil and view.season.playerMatch.plans==nil)
            assert(view.season.conditions.periodSeed==nil)
            assert(view.championshipJob and view.championshipJob.result and view.championshipJob.result.replay)
            local saved=_SharedEndgameStorageLogic:LoadSeasonRecord('TEST')
            local authoritative=_ChampionsMatchDomainLogic:FindActiveMatch(saved.season,actorId)
            assert(authoritative.roundIndex==2 and authoritative.plans.U1==nil)
        ''')

    def test_six_worlds_match_submit_and_reload_results_with_cas_conflict(self):
        worlds = [world(self.db, i) for i in range(1, 7)]
        for h in worlds:
            h.lua.execute("local r=_EndgameApplicationLogic:PersistSeasonRegistration('TEST',registration(actorId),'register-'..actorId,1000);assert(r.ok,r.code)")
        for h in worlds:
            h.lua.execute("DateTime.UtcNow.Elapsed=3000; local r=_EndgameApplicationLogic:JoinChampionsQueue(owner,'join-'..actorId);assert(r.ok,r.code)")
        for h in worlds:
            h.lua.execute("loaded=_SharedEndgameStorageLogic:LoadSeasonRecord('TEST'); assert(loaded.ok,loaded.code); match=_ChampionsMatchDomainLogic:FindActiveMatch(loaded.season,actorId);assert(match and #match.players==6);for _,p in ipairs(match.players) do assert(not p.isAi) end")
        ids = [h.lua.globals().match.matchId for h in worlds]
        self.assertEqual(len(set(ids)), 1)
        # U2 commits after U1 reads; U1 must re-read and preserve both plans.
        self.db.before_update = lambda: worlds[1].lua.execute("local r=_EndgameApplicationLogic:SubmitChampionsRound(owner,submitPlan(match),'submit-U2');assert(r.ok,r.code)")
        worlds[0].lua.execute("local r=_EndgameApplicationLogic:SubmitChampionsRound(owner,submitPlan(match),'submit-U1');assert(r.ok,r.code);assert(r.attempts==2)")
        for h in worlds[2:]:
            h.lua.execute("local r=_EndgameApplicationLogic:SubmitChampionsRound(owner,submitPlan(match),'submit-'..actorId);assert(r.ok,r.code)")
        # Every isolated world, including a completely new process, sees the committed round.
        restarted = world(self.db, 1)
        for h in worlds + [restarted]:
            h.lua.execute("local loaded=_SharedEndgameStorageLogic:LoadSeasonRecord('TEST');assert(loaded.ok,loaded.code);local m=_ChampionsMatchDomainLogic:FindActiveMatch(loaded.season,actorId);assert(m.roundIndex==2);for _,p in ipairs(m.players) do assert(#p.roundScores==1 and p.totalScore>0) end;local job=_ChampionsLeagueLogic:ResolveOwnerChampionshipJob(loaded.season,actorId);assert(job and job.result and job.result.replay,'remote archive result missing')")
        # Late repeat of round 1 cannot apply to round 2, even after reconnect.
        worlds[0].lua.execute("local r=_EndgameApplicationLogic:SubmitChampionsRound(owner,submitPlan(match),'submit-U1');assert(r.ok,r.code);local loaded=_SharedEndgameStorageLogic:LoadSeasonRecord('TEST');local m=_ChampionsMatchDomainLogic:FindActiveMatch(loaded.season,actorId);assert(m.roundIndex==2 and m.plans[actorId]==nil)")
        # Complete the other rounds through each participant's local application entry.
        for round_index in (2, 3):
            for h in worlds:
                h.lua.execute("local loaded=_SharedEndgameStorageLogic:LoadSeasonRecord('TEST');local current=_ChampionsMatchDomainLogic:FindActiveMatch(loaded.season,actorId);local r=_EndgameApplicationLogic:SubmitChampionsRound(owner,submitPlan(current),'round-'..current.roundIndex..'-'..actorId);assert(r.ok,r.code)")
        for h in worlds + [restarted]:
            h.lua.execute("local r=_EndgameApplicationLogic:GetSeason(owner);assert(r.ok,r.code);assert(not r.season.playerMatch.active);assert(r.season.playerRegistration.prelimMatchesPlayed==1);assert(r.championshipJob.result.replay.playerPartyId~='');local loaded=_SharedEndgameStorageLogic:LoadSeasonRecord('TEST');local count=0;for id,m in pairs(loaded.season.matches) do if id~='schemaVersion' then count=count+1;assert(m.status=='RESOLVED' and m.roundIndex==4);for _,p in ipairs(m.players) do assert(#p.roundScores==3 and p.totalScore==p.roundScores[1]*3) end end end;assert(count==1)")

    def test_native_missing_key_creation_and_losing_initializer_cannot_overwrite(self):
        a,b = world(self.db,1),world(self.db,2)
        for h in (a,b):
            h.lua.execute("candidate=_ChampionsLeagueLogic:CreateSeasonState('TEST')")
        a.lua.execute("assert(_SharedEndgameStorageLogic:CompareAndSwapSeason('TEST','',candidate).ok)")
        committed = self.db.values['DungeonExplorersSeasons','season:TEST']
        b.lua.execute("local r=_SharedEndgameStorageLogic:CompareAndSwapSeason('TEST','',candidate);assert(not r.ok and r.conflict)")
        self.assertEqual(self.db.values['DungeonExplorersSeasons','season:TEST'],committed)
        self.assertEqual(sum(op[0]=='set' for op in self.db.writes),1)

    def test_preexisting_season_without_initializer_seed_is_preserved(self):
        h=world(self.db,1)
        self.db.values['DungeonExplorersSeasons','season:TEST']='legacy-authoritative-manifest'
        h.lua.execute("local r=_SharedEndgameStorageLogic:CompareAndSwapSeason('TEST','',_ChampionsLeagueLogic:CreateSeasonState('TEST'));assert(not r.ok and r.conflict)")
        self.assertEqual(self.db.values['DungeonExplorersSeasons','season:TEST'],'legacy-authoritative-manifest')
        self.assertFalse(self.db.writes)

    def test_both_native_absence_shapes_and_empty_corruption(self):
        h=world(self.db,1)
        for code in (0,1000002):
            self.db.missing_code=code
            h.lua.execute("local r=_SharedEndgameStorageLogic:LoadSeasonRecord('ABSENT');assert(not r.ok and r.missing,r.code)")
            h.lua.execute("local s=_ChampionsLeagueLogic:CreateSeasonState('MISSING-'..tostring("+str(code)+"));local r=_SharedEndgameStorageLogic:CompareAndSwapSeason(s.seasonId,'',s);assert(r.ok,r.code)")
        self.db.values['DungeonExplorersSeasons','season:EMPTY']=''
        h.lua.execute("local r=_SharedEndgameStorageLogic:LoadSeasonRecord('EMPTY');assert(not r.ok and not r.missing and r.code=='SEASON_PAYLOAD_EMPTY')")

    def test_unconfirmed_initialization_never_retries_unconditional_set(self):
        h=world(self.db,1)
        self.db.set_error=1000004
        h.lua.execute("candidate=_ChampionsLeagueLogic:CreateSeasonState('TEST');local r=_SharedEndgameStorageLogic:CompareAndSwapSeason('TEST','',candidate);assert(not r.ok and r.code=='SEASON_INITIALIZATION_UNCONFIRMED')")
        self.db.set_error=0
        h.lua.execute("local r=_SharedEndgameStorageLogic:CompareAndSwapSeason('TEST','',candidate);assert(not r.ok and r.code=='SEASON_INITIALIZATION_PENDING')")
        self.assertEqual(sum(op[0]=='set' for op in self.db.writes),1)

    def test_lost_success_response_is_reconciled_and_quota_rejection_can_retry(self):
        h=world(self.db,1)
        self.db.set_error=1000004; self.db.commit_on_error=True
        h.lua.execute("local r=_SharedEndgameStorageLogic:CompareAndSwapSeason('TEST','',_ChampionsLeagueLogic:CreateSeasonState('TEST'));assert(r.ok and r.reconciled)")
        self.db.set_error=1000005; self.db.commit_on_error=False
        h.lua.execute("local r=_SharedEndgameStorageLogic:CompareAndSwapSeason('QUOTA','',_ChampionsLeagueLogic:CreateSeasonState('QUOTA'));assert(not r.ok)")
        self.db.set_error=0
        h.lua.execute("local r=_SharedEndgameStorageLogic:CompareAndSwapSeason('QUOTA','',_ChampionsLeagueLogic:CreateSeasonState('QUOTA'));assert(r.ok,r.code)")

    def test_parts_failure_does_not_publish_or_notify(self):
        h=world(self.db,1); self.db.fail_parts=True
        h.lua.execute("local r=_SharedEndgameStorageLogic:CompareAndSwapSeason('TEST','',_ChampionsLeagueLogic:CreateSeasonState('TEST'));assert(not r.ok);assert(next(_ChampionsSeasonPartStorageLogic.PendingSeasonNotifications)==nil)")
        self.assertNotIn(('DungeonExplorersSeasons','season:TEST'),self.db.values)

    def test_notifications_coalesce_and_do_not_change_committed_state(self):
        h=world(self.db,1)
        h.lua.execute("local season=_ChampionsLeagueLogic:CreateSeasonState('TEST');local r=_SharedEndgameStorageLogic:CompareAndSwapSeason('TEST','',season);assert(r.ok);local r2=_SharedEndgameStorageLogic:CompareAndSwapSeason('TEST',r.token,season);assert(r2.ok);assert(#notifications==0);_ChampionsSeasonPartStorageLogic:FlushSeasonNotifications();assert(#notifications==1 and notifications[1]=='TEST')")

    def test_visible_observer_and_request_ownership(self):
        h=create_harness()
        h.load_class('ChampionsSeasonRefreshLogic')
        h.load_class('HeadquartersUILogic',{'RequestSeasonRefresh','NeedsSeasonRefresh'})
        h.lua.execute(r'''
            _UtilLogic.ElapsedSeconds=100
            _UIScreenStateLogic={CurrentLayer='MODAL',CurrentScreen='PRODUCT_HOME'}
            local view=_HeadquartersUILogic
            view.CurrentScreen='CHAMPIONS'
            view.GetBridge=function() return {} end
            view.SetState=function() error('background refresh must not flash loading') end
            local season={seasonId='S',playerMatch={queued=true}}
            view.GetSeason=function() return season end
            local requests=0
            _GameRequestBridgeSeasonLogic={RequestGetSeason=function() requests=requests+1 end}
            local sync=_ChampionsSeasonRefreshLogic
            sync:Tick();sync:Tick();assert(requests==0);sync:Tick();assert(requests==1)
            sync:InvalidateSeason('S');sync:InvalidateSeason('OTHER');sync:Tick();assert(requests==1,'overlapping request')
            assert(sync.DirtySeasonId=='S','foreign season erased current invalidation')
            _UtilLogic.ElapsedSeconds=131;sync:Tick();assert(requests==2,'lost response must recover')
            view._T.hqReadIds.GetSeason=nil
            _UtilLogic.ElapsedSeconds=140
            view._T.hqMutationIds={SubmitChampionsRound='pending'}
            sync:InvalidateSeason('S');sync:Tick();assert(requests==2,'must preserve pending submit')
            view._T.hqMutationIds={};sync:Tick();assert(requests==3)
            view._T.hqReadIds.GetSeason=nil;_UtilLogic.ElapsedSeconds=160
            _UIScreenStateLogic.CurrentScreen='AUTO_REPLAY';sync:InvalidateSeason('S')
            for i=1,6 do sync:Tick() end;assert(requests==3,'hidden championship may not steal replay screen')
            _UIScreenStateLogic.CurrentScreen='PRODUCT_HOME';sync:Tick();assert(requests==4)
            view._T.hqReadIds.GetSeason=nil;_UtilLogic.ElapsedSeconds=180
            view._T.championsNeedsRefresh=false -- An accepted server DTO has completed the read.
            season.playerMatch={};sync:InvalidateSeason('OTHER')
            for i=1,6 do sync:Tick() end;assert(requests==4,'idle season and foreign hints must not poll')
        ''')


class ChampionsFrontFlowRegression(unittest.TestCase):
    """Authored response, roster and observer paths with native UI/network ports."""

    def setUp(self):
        self.h = create_harness()
        for name in ('HeadquartersUILogic', 'HeadquartersChampionsPresenterLogic', 'ChampionsSeasonRefreshLogic'):
            self.h.load_class(name)
        self.lua = self.h.lua
        self.lua.execute(r'''
            view=_HeadquartersUILogic; presenter=_HeadquartersChampionsPresenterLogic
            sync=_ChampionsSeasonRefreshLogic
            _UtilLogic.ElapsedSeconds=100
            _UIScreenStateLogic={CurrentLayer='MODAL',CurrentScreen='PRODUCT_HOME'}
            _UIPresentationRuleCatalogLogic={GetNumber=function(_,key)
                return ({CHAMPIONS_REFRESH_TICK_SECONDS=5,CHAMPIONS_REFRESH_FALLBACK_SECONDS=15,
                    CHAMPIONS_READ_TIMEOUT_SECONDS=30})[key] or 0 end}
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
            _StrategyPlanSelectionLogic={SetRivalTokens=function()end}
            view.CurrentScreen='CHAMPIONS';view.SelectedLeague='TRACK_B'
            view.ScreenRoot={Enable=true};view.ChampionsBody={Text=''}
            view.RegisterSeasonButton={Enable=true};view.JoinChampionsQueueButton={Enable=true}
            view.SubmitChampionsRoundButton={Enable=true}
            view.GetBridge=function()return {}end
            view.SetState=function()end;view.UpdateLeagueButtons=function()end
            view.GetChampionsRosterButtons=function()return {}end
            view.EnsureStrategySelection=function()return {}end
            presenter.RefreshStrategySummary=function()end
            view.GetPresenterContext=function()return {
                GetSeason=function()return view:GetSeason()end,
                GetSelectedLeague=function()return view.SelectedLeague end,
                GetChampionsRosterIds=function()return view.ChampionsRosterIds end,
                SetChampionsRosterIds=function(v)view.ChampionsRosterIds=v end,
                GetChampionsCandidates=function()return view.ChampionsCandidates end,
                SetChampionsCandidates=function(v)view.ChampionsCandidates=v end,
                GetTempChampionsRosterBoundary=function()return view._T.championsRosterBoundary end,
                SetTempChampionsRosterBoundary=function(v)view._T.championsRosterBoundary=v end,
                SetTempChampionsSeason=function(v)view._T.championsSeason=v end,
                GetChampionsRosterButtons=function()return {}end,
                EnsureStrategySelection=function()return {}end,
                GetBridge=function()return {}end,
                BeginChampionsMutation=function(op,id)return view:BeginChampionsMutation(op,id)end,
                ShowToast=function(message)lastToast=message end,
                SetState=function()end
            }end
            reads=0;commands=0
            _GameRequestBridgeSeasonLogic={RequestGetSeason=function()reads=reads+1 end,
                RequestJoinChampionsQueue=function()commands=commands+1 end,
                RequestSubmitChampionsRound=function()commands=commands+1 end}
            season={seasonId='C_TEST',serverNowUtcMs=100000,
                calendar={state='ACTIVE',active=true,nextStartsAtUtcMs=900000},
                schedule={registrationEndsAtUtcMs=105000,preliminaryEndsAtUtcMs=200000,
                    mainEndsAtUtcMs=300000,finalsEndsAtUtcMs=400000,endsAtUtcMs=500000},
                leagues={TRACK_A={state='REGISTRATION'},TRACK_B={state='REGISTRATION'}},
                playerRegistration={registered=true,league='TRACK_B',registeredAtUtcMs=1,
                    rosterMemberIds={'C1','C2','C3','C4','C5','C6','C7','C8','C9'}},playerMatch={}}
            function receive()
                view:HandleHeadquartersSeasonResult('GetSeason',{season=season,availableCharacters={}})
            end
        ''')

    def test_queue_and_submitted_round_disable_duplicate_actions(self):
        self.lua.execute(r'''
            season.leagues.TRACK_B.state='PRELIMINARY'
            season.playerMatch={queued=true}
            receive()
            assert(not view.JoinChampionsQueueButton.Enable,'queued player can join again')
            presenter:JoinQueue(view:GetPresenterContext());assert(commands==0)
            season.playerMatch={active=true,submitted=true,matchId='M',roundIndex=1,roundWaitRemainingMs=1000}
            receive()
            assert(not view.SubmitChampionsRoundButton.Enable,'frozen round still looks editable')
            presenter:SubmitRound(view:GetPresenterContext());assert(commands==0)
            season.playerMatch.submitted=false;receive()
            assert(view.SubmitChampionsRoundButton.Enable)
            assert(view:BeginChampionsMutation('SubmitChampionsRound','request'))
            assert(not view.SubmitChampionsRoundButton.Enable,'pending command must disable the visible button')
        ''')

    def test_idle_registration_refreshes_only_when_phase_boundary_is_due(self):
        self.lua.execute(r'''
            receive()
            for i=1,6 do sync:Tick()end
            assert(reads==0,'idle snapshot polled before its deadline')
            _UtilLogic.ElapsedSeconds=106
            sync:Tick()
            assert(reads==1,'registration stayed stuck after the scheduled phase boundary')
            sync:Tick();assert(reads==1,'boundary emitted overlapping reads')
        ''')

    def test_off_season_boundary_and_hidden_screen_keep_request_ownership(self):
        self.lua.execute(r'''
            season.calendar={state='OFF_SEASON',nextStartsAtUtcMs=105000}
            season.leagues.TRACK_A.state='SETTLED';season.leagues.TRACK_B.state='SETTLED'
            receive();_UtilLogic.ElapsedSeconds=110
            _UIScreenStateLogic.CurrentScreen='AUTO_REPLAY'
            for i=1,6 do sync:Tick()end
            assert(reads==0)
            _UIScreenStateLogic.CurrentScreen='PRODUCT_HOME'
            for i=1,3 do sync:Tick()end
            assert(reads==1,'new monthly event never refreshed')
        ''')

    def test_frozen_reserve_can_replace_injury_after_live_character_retired(self):
        self.lua.execute(r'''
            season.playerRegistration.rosterCandidates={}
            for i=1,9 do table.insert(season.playerRegistration.rosterCandidates,
                {characterId='C'..i,displayName='Frozen '..i})end
            season.playerMatch={active=true,heavyInjuredIds={'C1'}}
            receive()
            presenter:CycleRosterSlot(view:GetPresenterContext(),1)
            assert(view.ChampionsRosterIds[1]=='C4' and view.ChampionsRosterIds[4]=='C1',
                'healthy frozen reserve disappeared with the live roster')
            receive()
            assert(view.ChampionsRosterIds[1]=='C4','refresh overwrote an unsent roster draft')
        ''')

    def test_injured_active_member_gets_visible_feedback_without_sending(self):
        self.lua.execute(r'''
            season.playerMatch={active=true,matchId='M',roundIndex=1,heavyInjuredIds={'C1'}}
            receive();presenter:SubmitRound(view:GetPresenterContext())
            assert(commands==0 and lastToast=='ui.auto.053','injured roster click failed silently')
        ''')

    def test_other_track_and_expired_round_cannot_submit(self):
        self.lua.execute(r'''
            season.leagues.TRACK_B.state='PRELIMINARY';receive()
            assert(view.JoinChampionsQueueButton.Enable)
            view.SelectedLeague='TRACK_A';view:RefreshChampionsActionButtons()
            assert(not view.JoinChampionsQueueButton.Enable)
            presenter:JoinQueue(view:GetPresenterContext());assert(commands==0)
            view.SelectedLeague='TRACK_B'
            season.playerMatch={active=true,matchId='M',roundIndex=1,roundWaitRemainingMs=0}
            receive();assert(not view.SubmitChampionsRoundButton.Enable)
            presenter:SubmitRound(view:GetPresenterContext());assert(commands==0)
        ''')

    def test_failed_command_is_visible_but_background_read_does_not_spam(self):
        sys.path.insert(0, str(ROOT / 'tools/msw/tests/ui'))
        from ui_request_ownership_regression import load_authored_handler
        load_authored_handler(self.h,'HeadquartersUILogic','OnHeadquartersRequestResult')
        self.lua.execute(r'''
            receive();assert(view:BeginChampionsMutation('JoinChampionsQueue','join'))
            _HeadquartersAlliancePresenterLogic={IsAllianceOperation=function()return false end}
            notices=0;_NoticePopupLogic={Show=function()notices=notices+1 end}
            view.FormatErrorMessage=function()return 'localized error'end
            local envelope={ok=false,code='TEMPORARY',clientActionId='join'}
            _UIPresentationEventBusLogic={DecodePresentationEnvelope=function()return envelope end}
            view:OnHeadquartersRequestResult({Topic='REQUEST_RESULT',Action='JoinChampionsQueue'})
            assert(notices==1,'published command error was only written to hidden StateText')
            assert(view:RequestSeasonRefresh(true))
            envelope.clientActionId=view._T.hqReadIds.GetSeason
            view:OnHeadquartersRequestResult({Topic='REQUEST_RESULT',Action='GetSeason'})
            assert(notices==1,'background poll failure showed another popup')
            assert(view:BeginChampionsMutation('SubmitChampionsRound','malformed'))
            envelope={ok=true,clientActionId='malformed',payloadJson='invalid'}
            _UIPresentationEventBusLogic.DecodeObject=function()return nil end
            view:OnHeadquartersRequestResult({Topic='REQUEST_RESULT',Action='SubmitChampionsRound'})
            assert(notices==2,'malformed command reply failed silently')
        ''')


if __name__=='__main__':
    unittest.main(verbosity=2)
