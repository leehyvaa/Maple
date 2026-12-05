"""RANDOM seats: actual arrival draw, decline cooldown, fresh re-draw, foreign-roll BUSY, and USE_NODE gate.

Actual methods: node arrival/immediate handlers, random-seat support, node-function ledger and status
classification, run queries (frozen layout, live roll, discovery type), and command validation/choice.
Encounter definitions, obstacle gate, hashing, and environment are host ports. No Maker or published
DB verification is performed by these tests.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


def server_harness():
    h = create_harness()
    # Danger skulls (2026-10-24) are covered by exploration_danger_sense_regression.py.
    h.lua.execute("_ExplorationDangerSensePolicyLogic = {BuildAdjacentDangerReads = function() return {tier = 'NONE', reads = {}} end}")
    h.load_class('AsyncSnapshotLogic', {'CopyValue'})
    h.load_class('ExplorationRunQueryLogic', {
        'GetNodeForRun', 'IsRandomNode', 'HasRandomNodes', 'GetRandomNodeReveal', 'GetDiscoveryNodeType',
        'GetResourceSiteKind'})
    h.load_class('ManualExplorationNodeDomainLogic', {'HandlePlayerArrivalNode', 'HandleNode', 'SupportHandleCombatNode'})
    h.load_class('ManualExplorationNodeStatusSupportLogic', {'ClassifyNodeFunctionKind', 'ResolveExhaustionStatus'})
    h.load_class('ManualExplorationNodeFunctionLedgerSupportLogic')
    h.load_class('ManualExplorationRandomNodeSupportLogic')
    h.load_class('ManualExplorationCommandDomainLogic', {'ApplyCommand', 'ValidateApplyCommandPreconditions'})
    h.lua.execute('''
        Environment = {IsPublishedPlay=function() return true end}
        encounters = {
            monster={handlerKind='MONSTER',supplyDelta=-2,traceDelta=3},
            elite={handlerKind='MONSTER',mobTier='ELITE',supplyDelta=-2,traceDelta=3},
            event={handlerKind='EVENT'}, ore={handlerKind='FARMING'},
            DIMENSIONAL_INVASION_MONSTER={handlerKind='MONSTER',supplyDelta=-2,traceDelta=3}}
        randomRoll, randomKeys = 0, {}
        _DeterministicRandomLogic = {HashV1=function(_,seed,key) table.insert(randomKeys,key);return randomRoll end}
        _DungeonExplorationRulesLogic = {HashDeterministic=function() return 9999 end}
        local query=_ExplorationRunQueryLogic
        query.GetEncounterForRun=function(_,run,id) return encounters[id] end
        query.GetBossNodeId=function() return 'BOSS' end
        query.AreAdjacentForRun=function() return true end
        query.IsAvailableMove=function() return true end
        -- Monster evasion (2026-10-19) against a fixed average squad: stat 10, mobility 10. Squads default to
        -- sense 0 and mobility 10, so a monster arrival is a forced ambush unless a test raises one of them.
        query.GetBestSense=function(_,p) return p.testSense or 0 end
        _DungeonCatalogLogic = {GetDungeon=function() return {recommendedPower=1900} end}
        _ExplorationMobilityPolicyLogic = {GetReferenceStat=function() return 10 end,
            GetReferenceMobility=function() return 10 end, GetPartyMobility=function() return 10 end}
        _ManualExplorationActivityDomainLogic = {ResolveObstacleGate=function() return {ok=true,stop=''} end,
            -- Ore is mined on arrival (2026-10-19): the activity opens without a choice.
            CreateFarmingActivity=function(_,r,p,node) return {kind='FARMING',nodeId=node.nodeId} end}
        _DungeonEventLogic = {CreateActivity=function(_,r,p,nodeId) return {kind='EVENT',nodeId=nodeId,eventId='evt'} end}
        _ManualExplorationRunDomainLogic = {EnsureGraphSchema=function() return true end,
            PrepareActionGauge=function() error('validation fixtures never consume an action') end}
        _ManualExplorationPartyDomainLogic = {EnsureDiscoveredNodeTypes=function() end}
        _ManualExplorationEnvironmentDomainLogic = {UpdateEarthquake=function() end,
            UpdateEnvironment=function() return {ok=true} end}
        _DimensionalInvasionDomainLogic = {IsEroded=function(_,r,id)
            return r.environment.erodedNodes~=nil and r.environment.erodedNodes[id]~=nil end,
            ApplyFailureLoss=function() end,HasPendingPlayerBattle=function() return false end}
        _AutoExplorationPartyIdentityLogic = {TreatAsPlayerParty=function(_,r,p) return r.playerPartyId==p.partyId end}
        _ExplorationResourceDeltaDomainLogic = {SetSupply=function(_,p,value)p.supply=value end}
        _ExplorationRunVersionLogic = {BuildMonsterBattleKeyV1=function(_,r,p,battle)
            return 'battle:'..p.partyId..':'..battle.nodeId..':'..r.turn end}
        local function seat(id,kind,enc,site)
            return {nodeId=id,nodeType='RANDOM',encounterId='',resourceSiteKind='NONE',
                randomOrigin={schemaVersion=1,kind=kind,encounterId=enc,resourceSiteKind=site}}
        end
        local function party(id,node)
            return {partyId=id,nodeId=node,state='ACTIVE',supply=50,maxSupply=100,trace=10,actionGauge=7,
                commandIndex=4,pendingEncounter={kind='NONE'},pendingActivity={kind='NONE'},
                snapshots={{characterId='hero'..id,hp=38}},discoveredNodeTypes={}}
        end
        function newRun()
            -- One seat per folded role, so the draw table is MONSTER, ELITE, EVENT, FARMING (weight 1 each).
            return {seed=777,turn=5,elapsedTicks=30,playerPartyId='P',
                graph={nodeOrder={'S','N1','N2','N3','N4'}},
                frozenNodeLayout={S={nodeId='S',nodeType='START',encounterId=''},
                    N1=seat('N1','MONSTER','monster','NONE'),N2=seat('N2','ELITE','elite','NONE'),
                    N3=seat('N3','EVENT','event','NONE'),N4=seat('N4','FARMING','ore','ORE')},
                parties={P=party('P','N1'),Q=party('Q','N1')},environment={},nodeStates={schemaVersion=3},
                resourceStages={},decisionTrace={},state='ACTIVE',stopReason='USER_CHOICE'}
        end
        function arrive(r,id) return _ManualExplorationNodeDomainLogic:HandlePlayerArrivalNode(r,r.parties[id or 'P']) end
        function status(r,id) return _ManualExplorationNodeFunctionLedgerSupportLogic:GetNodeFunctionStatus(
            r,r.parties[id or 'P'],r.parties[id or 'P'].nodeId) end
        function command(r,cmd,arg) return _ManualExplorationCommandDomainLogic:ApplyCommand(r,'P',cmd,arg or '',1,'','') end
        monsterCooldown=authoredExplorationRules.MANUAL_MONSTER_NODE_COOLDOWN_TICKS
        oreCooldown=authoredExplorationRules.MANUAL_RESOURCE_NODE_COOLDOWN_TICKS
        eventCooldown=authoredExplorationRules.MANUAL_NODE_COOLDOWN_TICKS
    ''')
    return h


class RandomNodeArrivalTests(unittest.TestCase):
    def test_rest_arrival_auto_and_manual_ignore_legacy_cooldown(self):
        h = server_harness()
        h.lua.execute('''
            encounters.rest={handlerKind='REST',supplyDelta=0,traceDelta=0}
            rests=0
            _ManualExplorationPartyDomainLogic.ApplyRest=function(_,r,p)
                if p.restArrival~=nil and p.restArrival.nodeId==p.nodeId then return {ok=true,alreadyApplied=true}end
                rests=rests+1;p.supply=p.maxSupply;p.restArrival={nodeId=p.nodeId,sequence=1};return {ok=true}end
            for _,automatic in ipairs({false,true})do
                local r=newRun();r.autoMode=automatic
                r.frozenNodeLayout.N1={nodeId='N1',nodeType='PORT',encounterId='rest'}
                local p=r.parties.P;p.supply=1;p.restNodeCooldowns={N1={readyTick=99999}}
                local before=rests
                if automatic then
                    assert(arrive(r)=='USER_CHOICE' and rests==before+1 and p.supply==100)
                    assert(p.restNodeCooldowns.N1.readyTick==99999 and status(r).remainingTicks==0)
                    p.supply=40;p.deferredNodeFunction=true;p.deferredNodeId='N1';p.deferredNodeReason='ARRIVAL_WINDOW'
                    -- Supplied once at this node: the next arrival reports the spent node instead of supplying again.
                    assert(arrive(r)=='NODE_CONSUMED' and rests==before+1 and p.supply==40)
                    assert(not p.deferredNodeFunction,'resolved arrival kept an automatic squad waiting')
                else
                    -- The manual player is asked first (2026-10-19); the legacy cooldown still does not block it.
                    assert(arrive(r)=='USER_CHOICE' and rests==before and p.supply==1)
                    assert(p.deferredNodeFunction==true and p.deferredNodeReason=='NODE_FUNCTION_CHOICE' and p.deferredNodeId=='N1')
                    assert(p.restNodeCooldowns.N1.readyTick==99999 and status(r).remainingTicks==0 and status(r).available==true)
                    assert(arrive(r)=='USER_CHOICE' and rests==before,'a repeated arrival must keep the open choice')
                end
                assert(arrive(r,'Q')=='USER_CHOICE' and rests==before+(automatic and 2 or 1),'rest cooldown leaked to another squad')
            end
        ''')

    def test_manual_and_auto_share_draw_claim_and_completed_cooldown(self):
        h = server_harness()
        h.lua.execute('''
            for _,automatic in ipairs({false,true})do
                local r=newRun();r.autoMode=automatic;randomRoll=1
                local stop=arrive(r)
                if not automatic then
                    assert(stop=='USER_CHOICE')
                    stop=command(r,'NODE_FUNCTION_CHOICE','USE').stopReason
                end
                assert(stop=='REPLAY' and r.parties.P.pendingNodeBattle.encounterKind=='MONSTER')
                assert(_ExplorationRunQueryLogic:GetNodeForRun(r,'N1').encounterId=='elite')
                assert(r.nodeStates.N1.activeClaimPartyId=='P')
                assert(r.nodeStates.N1.cooldownReadyTick==0,'arrival must not start completion cooldown')
                r.elapsedTicks=37
                _ManualExplorationNodeFunctionLedgerSupportLogic:SupportStartGlobalCooldown(r,r.parties.P,'N1','MONSTER')
                _ManualExplorationNodeFunctionLedgerSupportLogic:SupportReleaseGlobalNodeFunction(r,r.parties.P,'N1','','DONE')
                r.parties.P.pendingNodeBattle=nil
                assert(r.nodeStates.N1.cooldownReadyTick==37+monsterCooldown)
                local draws=#randomKeys
                assert(arrive(r)=='NODE_FUNCTION_COOLDOWN' and #randomKeys==draws)
                r.elapsedTicks=37+monsterCooldown;randomRoll=2
                assert(arrive(r)=='EVENT_PRESENTATION' and #randomKeys==draws+1)
                assert(r.randomNodeReveals.N1.kind=='EVENT')
            end
        ''')

    def test_draw_follows_origin_role_ratio_and_records_only_random(self):
        h = server_harness()
        h.lua.execute('''
            local expected={'MONSTER','MONSTER','EVENT','FARMING'}
            for roll=0,3 do
                local r=newRun();randomRoll=roll
                local stop=arrive(r)
                local reveal=r.randomNodeReveals.N1
                -- ELITE draws resolve through the monster handler (MONSTER function kind).
                local drawn=({[0]='MONSTER',[1]='ELITE',[2]='EVENT',[3]='FARMING'})[roll]
                assert(reveal.kind==drawn and reveal.totalWeight==4 and reveal.resolving==false, drawn)
                if drawn=='EVENT' then
                    -- Events fire at once; the open activity keeps the drawn role readable.
                    assert(stop=='EVENT_PRESENTATION' and r.parties.P.pendingActivity.nodeId=='N1')
                    assert(_ExplorationRunQueryLogic:GetNodeForRun(r,'N1').nodeType=='EVENT')
                elseif drawn=='FARMING' then
                    -- Ore is mined at once (2026-10-19): the open activity keeps the drawn role readable.
                    assert(stop=='MINIGAME' and r.parties.P.pendingActivity.kind=='FARMING' and status(r).kind=='FARMING')
                else
                    -- A drawn monster ambushes behind a single 확인 (no evasion at the default stats).
                    assert(stop=='USER_CHOICE' and status(r).kind==expected[roll+1] and r.parties.P.nodeFunctionAmbush==true)
                end
                assert(_ExplorationRunQueryLogic:GetDiscoveryNodeType(r,'N1')=='RANDOM')
            end
            assert(randomKeys[1]=='RANDOM_NODE:N1:P:5:30:4', randomKeys[1])
            local r=newRun();r.resourceStages.N1=authoredExplorationRules.MANUAL_RESOURCE_FINAL_STAGE
            r.nodeStates.N1={consumed=true}
            local kinds={}
            for _,row in ipairs(_ManualExplorationNodeFunctionLedgerSupportLogic:BuildRandomNodeRoles(r,'N1')) do
                kinds[#kinds+1]=row.kind
            end
            assert(table.concat(kinds,',')=='MONSTER,ELITE', table.concat(kinds,','))
        ''')

    def test_decline_spends_seat_and_next_arrival_draws_again(self):
        h = server_harness()
        h.lua.execute('''
            local r=newRun();randomRoll=0
            -- A forced ambush refuses 회피; a squad that senses the monster first may evade (2026-10-19).
            r.parties.P.testSense=18
            assert(arrive(r)=='USER_CHOICE' and r.parties.P.nodeFunctionEvade=='SENSE' and r.parties.P.nodeFunctionAmbush==nil)
            local skipped=command(r,'NODE_FUNCTION_CHOICE','SKIP')
            assert(skipped.ok, tostring(skipped.code))
            local p=r.parties.P
            assert(r.randomNodeReveals.N1==nil and not p.deferredNodeFunction and p.pendingNodeBattle==nil)
            assert(r.nodeStates.N1.cooldownReadyTick==30+monsterCooldown)
            local s=status(r);assert(s.kind=='RANDOM' and s.statusCode=='NODE_FUNCTION_COOLDOWN')
            local rejected=command(r,'USE_NODE')
            assert(not rejected.ok and rejected.code=='NODE_FUNCTION_COOLDOWN', tostring(rejected.code))
            -- Arriving again while cooling passes through without a draw or a wait defer.
            local draws=#randomKeys
            assert(arrive(r)=='NODE_FUNCTION_COOLDOWN' and #randomKeys==draws and not p.deferredNodeFunction)
            -- Ready again: standing on the seat cannot fire it; only a fresh arrival draws.
            r.elapsedTicks=30+monsterCooldown
            rejected=command(r,'USE_NODE')
            assert(not rejected.ok and rejected.code=='RANDOM_NODE_ARRIVAL_ONLY', tostring(rejected.code))
            assert(p.nodeFunctionEvade==nil,'the evade marker outlived its choice')
            -- A saved ore choice from before 2026-10-19 still answers 아니오 and spends the seat the same way.
            p.commandIndex=9;randomRoll=3
            r.randomNodeReveals={schemaVersion=1,N1={schemaVersion=1,partyId='P',kind='FARMING',encounterId='ore',
                resourceSiteKind='ORE',resolving=false}}
            p.deferredNodeFunction=true;p.deferredNodeId='N1';p.deferredNodeReason='NODE_FUNCTION_CHOICE'
            assert(status(r).kind=='FARMING')
            assert(command(r,'NODE_FUNCTION_CHOICE','SKIP').ok)
            assert(r.nodeStates.N1.cooldownReadyTick==30+monsterCooldown+oreCooldown)
            -- Ready again, a fresh arrival that draws ore starts mining without asking.
            r.elapsedTicks=30+monsterCooldown+oreCooldown;p.commandIndex=11
            local mined=arrive(r)
            assert(mined=='MINIGAME' and #randomKeys==draws+1 and r.parties.P.pendingActivity.kind=='FARMING', mined)
        ''')

    def test_accepted_monster_draw_fires_the_ordinary_hunt(self):
        h = server_harness()
        h.lua.execute('''
            local r=newRun();randomRoll=1
            assert(arrive(r)=='USER_CHOICE')
            local used=command(r,'NODE_FUNCTION_CHOICE','USE')
            assert(used.ok and used.stopReason=='REPLAY', tostring(used.code))
            local p=r.parties.P
            assert(p.pendingNodeBattle.encounterKind=='MONSTER' and p.pendingNodeBattle.battleKey=='battle:P:N1:5')
            assert(r.nodeStates.N1.activeClaimPartyId=='P' and #randomKeys==1)
            -- The pending battle keeps the drawn role readable; the seat stays RANDOM in memory.
            local node=_ExplorationRunQueryLogic:GetNodeForRun(r,'N1')
            assert(node.nodeType=='ELITE' and node.encounterId=='elite' and node.randomBase)
            assert(r.frozenNodeLayout.N1.nodeType=='RANDOM' and r.frozenNodeLayout.N1.encounterId=='')
            p.pendingNodeBattle=nil;r.nodeStates.N1.activeClaimPartyId=''
            assert(_ExplorationRunQueryLogic:GetNodeForRun(r,'N1').nodeType=='RANDOM')
        ''')

    def test_foreign_roll_reads_busy_without_wait_defer_or_second_draw(self):
        h = server_harness()
        h.lua.execute('''
            local r=newRun();randomRoll=0
            assert(arrive(r)=='USER_CHOICE')
            local q=r.parties.Q
            assert(arrive(r,'Q')=='NODE_FUNCTION_BUSY' and #randomKeys==1)
            assert(not q.deferredNodeFunction and q.deferredNodeReason=='')
            assert(status(r,'Q').kind=='RANDOM' and status(r,'Q').busy)
            assert(r.randomNodeReveals.N1.partyId=='P' and status(r).kind=='MONSTER')
        ''')

    def test_saved_open_choice_survives_json_and_does_not_redraw(self):
        h = server_harness()
        h.lua.execute('''
            local r=newRun();randomRoll=0;r.parties.P.mobility=15
            -- Mobility evasion (15 against the average squad's 10): the open 회피/전투 choice is saved.
            assert(arrive(r)=='USER_CHOICE' and r.parties.P.nodeFunctionEvade=='MOBILITY')
            r=_HttpService:JSONDecode(_HttpService:JSONEncode(r))
            randomRoll=3
            assert(arrive(r)=='USER_CHOICE' and #randomKeys==1 and r.parties.P.nodeFunctionEvade=='MOBILITY')
            assert(r.randomNodeReveals.N1.kind=='MONSTER' and status(r).kind=='MONSTER')
        ''')

    def test_held_arrival_may_use_node_and_event_decline_is_party_scoped(self):
        h = server_harness()
        h.lua.execute('''
            local r=newRun();local p=r.parties.P
            local function validate() return _ManualExplorationCommandDomainLogic:ValidateApplyCommandPreconditions(
                r,'P','USE_NODE','',1,'','') end
            local plain=validate()
            assert(not plain.ok and plain.failure.code=='RANDOM_NODE_ARRIVAL_ONLY')
            for _,reason in ipairs({'SQUAD_ENCOUNTER','ARRIVAL_WINDOW','OBSTACLE_RETRY'}) do
                p.deferredNodeFunction=true;p.deferredNodeId='N1';p.deferredNodeReason=reason
                assert(validate().ok, reason)
            end
            p.deferredNodeId='OLD'
            assert(not validate().ok)
            p.deferredNodeFunction=false;p.deferredNodeId='';p.deferredNodeReason=''
            r.randomNodeReveals={schemaVersion=1,N1={schemaVersion=1,partyId='P',kind='EVENT',
                encounterId='event',resourceSiteKind='NONE',resolving=true}}
            assert(_ManualExplorationRandomNodeSupportLogic:DeclineRandomNode(r,p,'N1')=='EVENT')
            assert(p.eventNodeCooldowns.N1.readyTick==30+eventCooldown and r.randomNodeReveals.N1==nil)
            assert(status(r).statusCode=='NODE_FUNCTION_COOLDOWN' and status(r,'Q').available)
        ''')

    def test_eroded_random_seat_never_draws(self):
        h = server_harness()
        h.lua.execute('''
            local r=newRun();r.environment.erodedNodes={N1={tick=1}}
            assert(arrive(r)=='USER_CHOICE' and #randomKeys==0 and r.randomNodeReveals==nil)
            assert(status(r).kind=='MONSTER')
            assert(_ExplorationRunQueryLogic:GetDiscoveryNodeType(r,'N1')=='MONSTER')
        ''')


    def test_elite_path_event_targets_folded_elite_seat(self):
        h = server_harness()
        h.load_class('DungeonEventLogic', {'RevealNearestElitePath', 'RevealEventNode'})
        h.lua.execute('''
            local adjacency={S={'N1'},N1={'N2','S'},N2={'N1','N3'},N3={'N2'}}
            _ExplorationRunQueryLogic.BuildAvailableMoves=function(_,r,id) return adjacency[id] or {} end
            local r=newRun();local p=r.parties.P;p.nodeId='S'
            local target=_DungeonEventLogic:RevealNearestElitePath(r,p,'S')
            assert(target=='N2', tostring(target))
            assert(p.eventRevealedNodes.N1 and p.eventRevealedNodes.N2)
            assert(p.discoveredNodeTypes.N2=='RANDOM' and p.discoveredNodeTypes.N1=='RANDOM')
        ''')

    def test_projection_hides_role_and_marks_only_adjacent_ready_seats(self):
        h = server_harness()
        h.load_class('PlayerRunStateClientProjectionSupportLogic', {'BuildClientGraphProjection'})
        h.lua.execute('''
            _HiddenBossAltarDomainLogic={OfferingState=function() return {flowerEnabled=false,crystalEnabled=false} end}
            local r=newRun();local p=r.parties.P
            r.graph.adjacency={S={'N1','N2'},N1={'S'},N2={'S','N3'},N3={'N2','N4'},N4={'N3'}}
            r.graph.edgeOrder={}
            p.nodeId='S';p.visited={S=true,N1=true,N2=true,N3=true}
            r.nodeStates.N1={cooldownReadyTick=999}
            local support=_PlayerRunStateClientProjectionSupportLogic
            local layout=support:BuildClientGraphProjection(r,p).graph.nodeLayout
            assert(layout.N1.nodeType=='RANDOM' and layout.N1.randomNode and not layout.N1.arrivalReady)
            assert(layout.N2.nodeType=='RANDOM' and layout.N2.arrivalReady, 'adjacent ready seat lost its mark')
            assert(layout.N3.nodeType=='RANDOM' and not layout.N3.arrivalReady, 'distant seat must not be marked')
            assert(layout.S.nodeType=='START' and not layout.S.arrivalReady)
            -- The player's own live roll surfaces on its current node; another squad's roll never does.
            p.nodeId='N2';randomRoll=3;assert(arrive(r)=='MINIGAME')
            layout=support:BuildClientGraphProjection(r,p).graph.nodeLayout
            assert(layout.N2.nodeType=='FARMING' and layout.N2.randomNode)
            local q=r.parties.Q;q.nodeId='S';q.visited={S=true,N2=true}
            layout=support:BuildClientGraphProjection(r,q).graph.nodeLayout
            assert(layout.N2.nodeType=='RANDOM' and not layout.N2.arrivalReady, 'foreign roll leaked or read ready')
        ''')

    def test_projection_marks_every_adjacent_node_that_fires_on_arrival(self):
        # 2026-10-22: "!" covers explicit monster/ore seats, unvisited neighbors, a chest only with the key
        # and the altar only with an offering in the bag; cooling, empty, boss and distant nodes stay unmarked.
        h = server_harness()
        h.load_class('PlayerRunStateClientProjectionSupportLogic', {'BuildClientGraphProjection'})
        h.lua.execute('''
            offering={flowerEnabled=false,crystalEnabled=false}
            _HiddenBossAltarDomainLogic={OfferingState=function() return offering end}
            hasKey=false
            _TreasureChestDomainLogic={HasKey=function() return hasKey end}
            encounters.treasure={handlerKind='TREASURE'};encounters.rest={handlerKind='REST'}
            encounters.boss={handlerKind='BOSS'}
            local r=newRun();local p=r.parties.P
            local function fixed(id,nodeType,enc,site)
                r.frozenNodeLayout[id]={nodeId=id,nodeType=nodeType,encounterId=enc,resourceSiteKind=site or 'NONE'}
            end
            fixed('M','MONSTER','monster');fixed('C','MONSTER','monster');fixed('F','FARMING','ore','ORE')
            fixed('T','TREASURE','treasure');fixed('A','ALTAR','');fixed('B','BOSS','boss')
            fixed('R','PORT','rest');fixed('X','EMPTY','');fixed('D','MONSTER','monster')
            r.graph.nodeOrder={'S','N1','M','C','F','T','A','B','R','X','D'}
            r.graph.adjacency={S={'N1','M','C','F','T','A','B','R','X'},M={'S','D'},D={'M'}}
            r.graph.edgeOrder={}
            r.nodeStates.C={cooldownReadyTick=999}
            p.nodeId='S';p.visited={S=true,M=true}
            local support=_PlayerRunStateClientProjectionSupportLogic
            local function marks()
                local layout=support:BuildClientGraphProjection(r,p).graph.nodeLayout
                local out={}
                for id,row in pairs(layout) do if id~='schemaVersion' then out[id]=row.arrivalReady==true end end
                return out,layout
            end
            local m,layout=marks()
            assert(m.N1 and m.M and m.F and m.R, 'ready neighbors (random, explicit monster/ore, rest) lost the mark')
            assert(layout.F.nodeType=='UNKNOWN' and layout.R.nodeType=='UNKNOWN', 'mark must not reveal an unvisited kind')
            assert(not m.C, 'cooling explicit monster seat marked')
            assert(not m.T, 'chest marked without the key')
            assert(not m.A, 'altar marked without an offering')
            assert(not m.B and not m.X and not m.S, 'boss, empty or current node marked')
            assert(m.D==nil or m.D==false, 'distant node marked')
            hasKey=true;offering.flowerEnabled=true
            m=marks()
            assert(m.T and m.A, 'key-holding chest or offering-ready altar lost the mark')
            r.nodeStates.T={consumed=true};r.environment.hiddenBoss={summonDueTick=40}
            m=marks()
            assert(not m.T and not m.A, 'spent chest or altar kept the mark')
            p.restSupplyClaimed={R=true};r.elapsedTicks=1000
            m=marks()
            assert(m.C and not m.R, 'cooled seat stayed dark or supplied rest kept the mark')
        ''')

if __name__ == '__main__':
    unittest.main(verbosity=2)
