"""2026-10-11 node-function button removal: slot 1 camps, slot 2 opens tactics. Rest (2026-10-19): one supply per
squad per rest node; the manual player is asked yes/no on each arrival until it has supplied.

Actual methods: node arrival handlers, node-function ledger (per-arrival REST completion, choice kinds), the map view
policy's context actions/commands and ManualNodeGuideLogic's node-kind grouping. ApplyRest, encounters and
hashing are host ports (see random_node_regression.server_harness). No Maker or published DB verification.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mlua_test_harness import create_harness
from random_node_regression import server_harness


def rest_harness():
    h = server_harness()
    h.load_class('ManualExplorationPartyDomainLogic', {'ApplyRest', 'AfterPartyRelocated'})
    # Arrival pickup (AfterPartyRelocated) is gated on nodeLootRuleVersion; these runs predate it.
    h.load_class('NodeLootDomainLogic')
    h.load_class('PlayerRunStateComponent', {'EncodeData'})
    h.load_class('MasterDataValueLogic', {'CopyJsonSafe'})
    h.lua.execute('''
        encounters.rest={handlerKind='REST',supplyDelta=0,traceDelta=0}
        rests=0
        local domain=_ManualExplorationPartyDomainLogic
        _DungeonExplorationRulesLogic.GetThemeRestHealingBp=function()return 3000 end
        _DungeonExplorationRulesLogic.ApplyPartyHpDeltaBp=function(_,p,bp)
            if failHp then return {ok=false,code='HP_FAILED'}end
            rests=rests+1
            for _,member in ipairs(p.snapshots)do member.hp=math.min(100,member.hp+bp/100)end
            return {ok=true}
        end
        domain.RecordPartyTrace=function()end;domain.ResolveDepartureTrace=function()end
        domain.ResolveArrivalTraceIntel=function()end;domain.RefreshProximityIntelAfterRelocation=function()end
        function relocate(r,p,node)
            domain:AfterPartyRelocated(r,p,node,p.nodeId)
        end
        function restRun()
            local r=newRun();r.environment.schemaVersion=1
            r.frozenNodeLayout.R={nodeId='R',nodeType='REST',encounterId='rest'}
            r.parties.P.nodeId='R';r.parties.Q.nodeId='R'
            return r
        end
    ''')
    return h


class RestOnArrivalTests(unittest.TestCase):
    def test_manual_player_is_asked_until_it_supplies_once_and_never_again(self):
        # 2026-10-19: one supply per squad per rest node; the manual player answers a yes/no choice each arrival.
        h = rest_harness()
        h.lua.execute('''
            local r=restRun();local p=r.parties.P;p.supply=1;p.snapshots[1].hp=20
            assert(arrive(r)=='USER_CHOICE' and p.deferredNodeReason=='NODE_FUNCTION_CHOICE' and rests==0 and p.supply==1)
            assert(status(r).available and status(r).kind=='REST')
            -- The same arrival delivered again keeps the open choice and grants nothing.
            assert(arrive(r)=='USER_CHOICE' and rests==0)
            -- 아니오: only the defer clears; leaving and coming back asks again.
            p.deferredNodeFunction=false;p.deferredNodeId='';p.deferredNodeReason=''
            relocate(r,p,'S');relocate(r,p,'R')
            assert(arrive(r)=='USER_CHOICE' and p.deferredNodeReason=='NODE_FUNCTION_CHOICE' and rests==0)
            -- 예: NODE_FUNCTION_CHOICE USE clears the defer and fires the node through HandleNode.
            p.deferredNodeFunction=false;p.deferredNodeId='';p.deferredNodeReason=''
            _ManualExplorationNodeDomainLogic:HandleNode(r,p)
            assert(rests==1 and p.supply==p.maxSupply and p.snapshots[1].hp==50 and p.restSupplyClaimed.R==true)
            assert(not status(r).available and status(r).permanentlyUnavailable and status(r).statusCode=='NODE_CONSUMED')
            -- Spent for this squad: a later arrival neither asks nor supplies, and 보급하기 (ApplyRest) is a no-op.
            relocate(r,p,'S');relocate(r,p,'R');p.supply=5
            assert(arrive(r)=='NODE_CONSUMED' and not p.deferredNodeFunction and rests==1 and p.supply==5)
            assert(_ManualExplorationPartyDomainLogic:ApplyRest(r,p,'REST_NODE').alreadyApplied==true and rests==1)
        ''')

    def test_other_squads_and_automatic_runs_supply_once_on_arrival(self):
        h = rest_harness()
        h.lua.execute('''
            for _,automatic in ipairs({false,true})do
                local r=restRun();r.autoMode=automatic
                -- In the manual run the player squad has already supplied here; that never spends Q's supply.
                local ids={'Q'}
                if automatic then ids={'P','Q'} else r.parties.P.restSupplyClaimed={schemaVersion=1,R=true} end
                for _,id in ipairs(ids)do
                    local p=r.parties[id];p.supply=1;p.snapshots[1].hp=20
                    local before=rests
                    assert(arrive(r,id)=='USER_CHOICE' and rests==before+1 and p.supply==p.maxSupply)
                    assert(p.snapshots[1].hp==50 and p.restArrival.sequence==1 and not p.deferredNodeFunction)
                    assert(_ManualExplorationNodeFunctionLedgerSupportLogic:GetNodeFunctionCooldownTicks('REST')==0)
                    relocate(r,p,'S');relocate(r,p,'R');p.supply=5
                    assert(arrive(r,id)=='NODE_CONSUMED' and rests==before+1 and p.supply==5)
                end
            end
        ''')

    def test_legacy_claim_counts_as_supplied_and_unrelated_save_data_are_preserved(self):
        h = rest_harness()
        h.lua.execute('''
            local r=restRun();local p=r.parties.P
            p.restNodeCooldowns={schemaVersion=1,R={readyTick=99999,lastUsedTurn=4}}
            p.restSupplyClaimed={schemaVersion=1,R=true};p.receipts={reward='claimed'}
            p.cargo={items={sword=3}};p.eventNodeCooldowns={schemaVersion=2,S={readyTick=900}}
            p.deferredNodeFunction=true;p.deferredNodeId='R';p.deferredNodeReason='NODE_FUNCTION_CHOICE'
            local legacy=_HttpService:JSONEncode({p.restNodeCooldowns,p.restSupplyClaimed,p.receipts,p.cargo,p.eventNodeCooldowns})
            r=_HttpService:JSONDecode(_HttpService:JSONEncode(r));p=r.parties.P
            assert(not status(r).available and status(r).readyTick==0)
            -- A saved choice on a node the squad already supplied at closes without a second supply.
            assert(arrive(r)=='NODE_CONSUMED' and rests==0)
            assert(not p.deferredNodeFunction and p.deferredNodeId=='' and p.deferredNodeReason=='')
            local encoded=_PlayerRunStateComponent:EncodeData({schemaVersion=1,run={manual=r}},'MANUAL_COMMAND')
            r=_HttpService:JSONDecode(encoded).run.manual;p=r.parties.P
            relocate(r,p,'S');relocate(r,p,'R')
            assert(arrive(r)=='NODE_CONSUMED' and rests==0,'reload re-opened a spent rest node')
            _test_legacy_before=legacy
            _test_legacy_after=_HttpService:JSONEncode({p.restNodeCooldowns,p.restSupplyClaimed,p.receipts,p.cargo,p.eventNodeCooldowns})
        ''')
        # Lua table iteration may reorder JSON object keys on reload; keep value/type checks exact.
        before = json.dumps(json.loads(h.lua.globals()._test_legacy_before), sort_keys=True)
        after = json.dumps(json.loads(h.lua.globals()._test_legacy_after), sort_keys=True)
        self.assertEqual(after, before)

    def test_defeated_squads_still_resolve_rest_at_the_move_arrival_boundary(self):
        h=rest_harness()
        h.load_class('ManualExplorationCommandDomainLogic', {'ApplyMovePartyCommand'})
        h.lua.execute('''
            local query=_ExplorationRunQueryLogic
            query.IsSharedBossNode=function()return false end
            query.CountActivePartiesAtNode=function()return 0 end
            query.FindOtherPartyAtNode=function()return nil end
            _ManualExplorationEnvironmentDomainLogic.ResolveMoveDestination=function(_,r,p,id)return id end
            _DungeonExplorationRulesLogic.GetMoveSupplyCost=function()return 0 end
            _RivalEncounterPolicyLogic={IsDefeatRecoveryRequired=function()return true end}
            for _,automatic in ipairs({false,true})do
                local r=restRun();r.autoMode=automatic;local p=r.parties.P
                p.nodeId='S';p.lastCombatDefeat={cause='MONSTER'};p.supply=1
                assert(_ManualExplorationCommandDomainLogic:ApplyMovePartyCommand(r,p,'R',100,'BOSS')=='NONE')
                assert(p.deferredNodeReason=='ARRIVAL_WINDOW','defeat recovery bypassed rest arrival')
                assert(arrive(r)=='USER_CHOICE')
                if automatic then
                    assert(p.supply==p.maxSupply and p.restArrival.sequence==1)
                else
                    assert(p.deferredNodeReason=='NODE_FUNCTION_CHOICE' and p.supply==1)
                end
            end
        ''')

    def test_failed_healing_does_not_consume_an_arrival_or_grant_supplies(self):
        h=rest_harness()
        h.lua.execute('''
            local r=restRun();r.autoMode=true;local p=r.parties.P;p.supply=1
            failHp=true
            assert(arrive(r)=='FAILURE:HP_FAILED' and p.supply==1 and p.restArrival==nil and p.restSupplyClaimed==nil)
            failHp=false
            assert(arrive(r)=='USER_CHOICE' and p.supply==p.maxSupply and p.restArrival.sequence==1)
            assert(arrive(r)=='NODE_CONSUMED' and rests==1)
        ''')

    def test_monster_ambushes_and_mining_starts_on_arrival(self):
        # 2026-10-19: a monster arrival is a forced ambush (single 확인) and ore is mined without a question.
        h = rest_harness()
        h.lua.execute('''
            local r=newRun();randomRoll=0
            assert(arrive(r)=='USER_CHOICE' and r.parties.P.deferredNodeReason=='NODE_FUNCTION_CHOICE')
            assert(r.parties.P.nodeFunctionAmbush==true)
            r=newRun();randomRoll=3
            assert(arrive(r)=='MINIGAME' and r.parties.P.deferredNodeReason~='NODE_FUNCTION_CHOICE')
            assert(r.parties.P.pendingActivity.kind=='FARMING' and rests==0)
        ''')


class LandmarkProjectionTests(unittest.TestCase):
    """Server side of the 2026-10-19 map: landmark rows, supplied rest nodes, rest nodes known from a neighbour."""

    def harness(self):
        h = create_harness()
        h.lua.execute('''
            nodes={B={nodeType='BOSS',x=0,y=0},T1={nodeType='TREASURE',x=10,y=20},T2={nodeType='TREASURE',x=30,y=40},
                A={nodeType='ALTAR',x=-5,y=7},R1={nodeType='PORT',x=100,y=-100},R2={nodeType='PORT',x=-100,y=100},
                E={nodeType='TREASURE',x=1,y=1,eroded=true},S={nodeType='START',x=0,y=-500}}
            adjacency={S={'R1','T1'},R1={'S'},T1={'S'}}
            altarSpent=false
            _ExplorationRunQueryLogic={GetNodeForRun=function(_,r,id) return nodes[id] end,
                GetBossNodeId=function() return 'B' end,GetMainBossNodeId=function() return 'B' end,
                GetRunNeighbors=function(_,r,id) return adjacency[id] or {} end}
            _ManualExplorationNodeFunctionLedgerSupportLogic={IsHiddenAltarSpent=function() return altarSpent end}
            function manual(env)
                return {graph={nodeOrder={'S','B','T1','T2','A','R1','R2','E'}},elapsedTicks=50,turn=3,
                    nodeStates={T2={consumed=true}},environment=env}
            end
            function rows(list)
                local out={}
                for _,row in ipairs(list or {}) do out[#out+1]=row.kind..':'..row.nodeId..':'..row.state..':'..row.x..','..row.y end
                return table.concat(out,' ')
            end
        ''')
        h.load_class('PlayerRunStateClientProjectionSupportLogic', {'ProjectMapLandmarks', 'ProjectClientRestSuppliedNodes'})
        h.load_class('ManualExplorationPartyDomainLogic', {'RevealAdjacentRest'})
        return h

    def test_landmarks_skip_spent_targets_and_show_ports_only_once_open(self):
        h = self.harness()
        h.lua.execute('''
            local s=_PlayerRunStateClientProjectionSupportLogic
            local closed=manual({portClockVersion=2,portOpenTick=60,portsUsed={}})
            assert(rows(s:ProjectMapLandmarks(closed))=='BOSS:B::0,0 TREASURE:T1::10,20 ALTAR:A::-5,7',
                rows(s:ProjectMapLandmarks(closed)))
            local open=manual({portClockVersion=2,portOpenTick=50,portsUsed={R2=true}})
            assert(rows(s:ProjectMapLandmarks(open))=='BOSS:B::0,0 TREASURE:T1::10,20 ALTAR:A::-5,7 PORT:R1:OPEN:100,-100 PORT:R2:CLOSED:-100,100')
            -- Legacy turn clock still opens ports; a defeated boss, an invasion and a spent altar drop out.
            local legacy=manual({portOpenTurn=3,portsUsed={},bossHealth={defeated=true}})
            altarSpent=true
            assert(rows(s:ProjectMapLandmarks(legacy))=='TREASURE:T1::10,20 PORT:R1:OPEN:100,-100 PORT:R2:OPEN:-100,100')
            local invaded=manual({invasionActive=true,portOpenTick=999,portsUsed={}})
            nodes.T1=nil
            assert(s:ProjectMapLandmarks(invaded)==nil,'empty landmark list must be nil for JSONEncode')
            assert(s:ProjectMapLandmarks({})==nil and s:ProjectMapLandmarks(nil)==nil)
        ''')

    def test_boss_gate_is_a_single_use_port_and_the_hidden_boss_is_a_landmark(self):
        # 2026-10-19: after the kill the boss node carries a port (OPEN, CLOSED once used) and no boss; an
        # awakened, living hidden boss is listed at its current node.
        h = self.harness()
        h.lua.execute('''
            local s=_PlayerRunStateClientProjectionSupportLogic
            nodes.H1={nodeId='H1',nodeType='NORMAL',x=30,y=40}
            -- The server run carries bossDefeated, not the client-only bossHealth.
            local dead=manual({portOpenTick=999,portsUsed={},bossDefeated=true,centralGateOpen=true})
            assert(rows(s:ProjectMapLandmarks(dead))=='PORT:B:OPEN:0,0 TREASURE:T1::10,20 ALTAR:A::-5,7',
                rows(s:ProjectMapLandmarks(dead)))
            dead.environment.centralGateUsed=true
            assert(rows(s:ProjectMapLandmarks(dead))=='PORT:B:CLOSED:0,0 TREASURE:T1::10,20 ALTAR:A::-5,7')
            -- The invasion withdrawal opens the same gate without a kill.
            local invaded=manual({invasionActive=true,portOpenTick=999,portsUsed={},centralGateOpen=true})
            assert(rows(s:ProjectMapLandmarks(invaded))=='PORT:B:OPEN:0,0 TREASURE:T1::10,20 ALTAR:A::-5,7')
            local alive=manual({portOpenTick=999,portsUsed={},hiddenBoss={active=true,defeated=false,nodeId='H1'}})
            assert(rows(s:ProjectMapLandmarks(alive))=='BOSS:B::0,0 HIDDEN_BOSS:H1::30,40 TREASURE:T1::10,20 ALTAR:A::-5,7',
                rows(s:ProjectMapLandmarks(alive)))
            for _,hidden in ipairs({{active=false,nodeId='H1'},{active=true,defeated=true,nodeId='H1'},{active=true,nodeId=''}}) do
                local m=manual({portOpenTick=999,portsUsed={},hiddenBoss=hidden})
                assert(rows(s:ProjectMapLandmarks(m))=='BOSS:B::0,0 TREASURE:T1::10,20 ALTAR:A::-5,7')
            end
        ''')

    def test_supplied_rest_nodes_and_adjacent_rest_discovery(self):
        h = self.harness()
        h.lua.execute('''
            local s=_PlayerRunStateClientProjectionSupportLogic
            assert(s:ProjectClientRestSuppliedNodes({restSupplyClaimed={schemaVersion=1,R1=true,R2=false}}).R1==true)
            assert(s:ProjectClientRestSuppliedNodes({restSupplyClaimed={schemaVersion=1}})==nil)
            assert(s:ProjectClientRestSuppliedNodes({})==nil and s:ProjectClientRestSuppliedNodes(nil)==nil)
            local party={discoveredNodeTypes={schemaVersion=1}}
            _ManualExplorationPartyDomainLogic:RevealAdjacentRest({}, party, 'S')
            assert(party.discoveredNodeTypes.R1=='PORT' and party.discoveredNodeTypes.T1==nil)
            assert(party.knownPortNodes.R1==true)
            -- Eroded neighbours stay unknown; an already known type is not overwritten.
            adjacency.S={'R1','R2'};nodes.R2.eroded=true;party.discoveredNodeTypes.R1='REST'
            _ManualExplorationPartyDomainLogic:RevealAdjacentRest({}, party, 'S')
            assert(party.discoveredNodeTypes.R1=='REST' and party.discoveredNodeTypes.R2==nil)
        ''')


class LandmarkEdgeAreaTests(unittest.TestCase):
    """Edge indicators keep clear of the portrait rail, the escape card and the bottom buttons (2026-10-19 feedback)."""

    def harness(self, cooldown=''):
        h = create_harness()
        h.lua.execute("Vector2=function(x,y) return {x=x,y=y} end")
        h.load_class('ManualExplorationLandmarkPresenterLogic', {
            'LayerRect', 'ClearArea', 'VisibleArea', 'MeasureArea', 'InClearArea', 'BorderHit', 'SpreadOnBorder'})
        h.lua.execute(f"""
            V=function(x,y) return {{x=x,y=y}} end
            Vector2=V
            Vector3=function(x,y,z) return {{x=x,y=y,z=z or 0}} end
            isvalid=function(e) return type(e)=='table' end
            -- Unscaled screen-centre world space: each transform's pivot sits at world (wx, wy).
            local function transform(x,y,w,h,anchor,pivot,wx,wy)
                wx,wy=wx or x,wy or y
                return {{AnchorsMin=anchor or V(0.5,0.5),AnchorsMax=anchor or V(0.5,0.5),Pivot=pivot or V(0.5,0.5),
                    anchoredPosition=V(x,y),RectSize=V(w,h),
                    ToWorldPoint=function(_,p) return Vector3(wx+p.x,wy+p.y,p.z) end,
                    ToLocalPoint=function(_,p) return Vector3(p.x-wx,p.y-wy,p.z) end}}
            end
            -- Authored 1920x1080 map screen: CommandPanel/HeaderStatus are window-sized layers at the centre.
            local layer={{UITransformComponent=transform(0,0,1920,1080)}}
            local function control(name,x,y,w,h,text)
                local e={{Name=name,EnabledInHierarchy=true,Parent=layer,UITransformComponent=transform(x,y,w,h)}}
                if text==nil then e.ButtonComponent={{}} else e.TextGUIRendererComponent={{Text=text}} end
                return e
            end
            local W='/ui/ManualExplorationUI/ScreenRoot/Window/'
            byPath={{
                [W..'CommandPanel/Action1Button']=control('Action1Button',-386,-154,300,88),
                [W..'CommandPanel/Action2Button']=control('Action2Button',-70,-154,300,88),
                [W..'CommandPanel/Action1CooldownText']=control('Action1CooldownText',-386,-92,190,30,'{cooldown}'),
                [W..'CommandPanel/Action2CooldownText']=control('Action2CooldownText',5,-92,150,24,''),
                [W..'CommandPanel/EscapeButton']=control('EscapeButton',-752,-172,328,144),
                ['/ui/PartyStatusHudUI/ScreenRoot']={{UITransformComponent=transform(0,0,1920,1080)}},
                ['/ui/PartyStatusHudUI/ScreenRoot/PlayerPartyRoot']={{EnabledInHierarchy=true,
                    UITransformComponent=transform(44,-128,344,488,V(0,1),V(0,1),-916,412)}},
            }}
            local chip=control('SupplyChip',-228,-232,640,56,'');chip.TextGUIRendererComponent=nil
            byPath[W..'HeaderStatus/SupplyChip']=chip
            _EntityService={{GetEntityByPath=function(_,path) return byPath[path] end}}
            lm=_ManualExplorationLandmarkPresenterLogic
            -- The edge layer fills the map panel, whose centre sits at (-228, 128) on the 1920x1080 screen.
            lm.EdgeLayer={{UITransformComponent=transform(0,0,1384,744,nil,nil,-228,128)}}
            lm.Toggles=nil
            function hit(x,y) local h=lm:BorderHit(lm:ClearArea(),x,y) return h end
        """)
        return h

    def test_area_starts_right_of_the_rail_and_rises_only_over_the_buttons(self):
        h = self.harness()
        h.lua.execute("""
            local a=lm:ClearArea()
            assert(a.left==-284 and a.right==648 and a.top==262 and a.bottom==-328, a.left..','..a.bottom)
            -- Buttons' top -110 and the supply gauge's right end 92 (window units), 60 clear of both.
            assert(a.notchTop==-178 and a.notchRight==380, a.notchTop..','..a.notchRight)
            assert(lm:InClearArea(a,0,0) and not lm:InClearArea(a,-290,0), 'rail side')
            assert(not lm:InClearArea(a,0,-200) and not lm:InClearArea(a,379,-300), 'over the buttons')
            assert(lm:InClearArea(a,500,-300) and lm:InClearArea(a,640,-320), 'bottom-right reaches the corner')
            assert(not lm:InClearArea(a,500,-340))
        """)

    def test_border_spots_lift_over_the_buttons_and_keep_the_bottom_right_corner(self):
        h = self.harness()
        h.lua.execute("""
            local function at(spot,x,y,horizontal,low,high)
                return math.abs(spot.x-x)<0.01 and math.abs(spot.y-y)<0.01 and spot.horizontal==horizontal
                    and spot.low==low and spot.high==high
            end
            assert(at(hit(0,-1000),0,-178,true,-284,380), 'straight down sits above the buttons')
            assert(at(hit(-1000,-1000),-284,-284,false,-178,262) == false)
            local downLeft=hit(-1000,-1000)
            assert(at(downLeft,-178,-178,true,-284,380), downLeft.x..','..downLeft.y)
            local left=hit(-1000,-100)
            assert(at(left,-284,-28.4,false,-178,262), left.x..','..left.y)
            -- Low and far right: the outer bottom edge beside the buttons, down to the corner.
            local corner=hit(1200,-800)
            assert(at(corner,492,-328,true,380,648), corner.x..','..corner.y)
            local right=hit(1000,-300)
            assert(at(right,648,-194.4,false,-328,262), right.x..','..right.y)
            assert(at(hit(0,1000),0,262,true,-284,648))
            -- Neighbours slide along the lifted edge and stay inside its span.
            lm.IndicatorGap=64
            local first=lm:SpreadOnBorder(hit(0,-1000),{})
            local second=lm:SpreadOnBorder(hit(5,-1000),{first})
            assert(first.y==-178 and second.y==-178 and math.abs(second.x-first.x)>=64)
        """)

    def test_an_icon_already_on_screen_needs_no_indicator_even_near_the_border(self):
        h = self.harness()
        h.lua.execute("""
            -- No insets: the viewport edge, the rail's right side and the controls' own edges.
            local v=lm:VisibleArea()
            assert(v.left==-344 and v.right==692 and v.top==372 and v.bottom==-372, v.left..','..v.top)
            assert(v.notchTop==-238 and v.notchRight==320, v.notchTop..','..v.notchRight)
            local a=lm:ClearArea()
            -- Icons in the band the indicators keep clear of are already visible, so they get no indicator.
            for _,p in ipairs({{670,0},{0,350},{-330,0},{0,-230},{500,-360}}) do
                assert(not lm:InClearArea(a,p[1],p[2]) and lm:InClearArea(v,p[1],p[2]), p[1]..','..p[2])
            end
            -- Past the viewport, under the rail or on the buttons the icon is hidden, so the indicator shows.
            for _,p in ipairs({{700,0},{0,380},{-350,0},{0,-240},{319,-300}}) do
                assert(not lm:InClearArea(v,p[1],p[2]), p[1]..','..p[2])
            end
        """)

    def test_a_shown_cooldown_raises_the_cut_and_a_missing_rail_falls_back_to_the_escape_card(self):
        h = self.harness(cooldown='3')
        h.lua.execute("""
            local a=lm:ClearArea()
            assert(a.notchTop==-145, a.notchTop)
            byPath['/ui/PartyStatusHudUI/ScreenRoot/PlayerPartyRoot'].EnabledInHierarchy=false
            lm.PartyRail=nil
            -- The escape card's right edge (-588) still pushes the left edge right.
            assert(lm:ClearArea().left==-300)
        """)


def policy_harness():
    h = create_harness()
    h.lua.execute('''
        _PresentationCopyCatalogLogic = {Text=function(_,key) return key end}
    ''')
    h.load_class('ManualExplorationMapViewPolicyLogic', {
        'GetPlayerParty', 'BuildContextActions', 'ResolveContextCommand', 'IsPortOpened', 'PortClock',
        'IsRestSupplyOffered', 'BuildLandmarkDTOs', 'NodeFogTier'})
    h.lua.execute('''
        policy=_ManualExplorationMapViewPolicyLogic
        function manualAt(nodeType, party)
            party=party or {}
            party.partyId='P';party.nodeId=party.nodeId or 'N1'
            return {playerPartyId='P',parties={P=party},currentNodeType=nodeType,turn=3,elapsedTicks=40,
                environment={portsUsed={},portClockVersion=2,portOpenTick=999}}
        end
    ''')
    return h


class ContextActionTests(unittest.TestCase):
    def test_supply_is_offered_only_on_an_unspent_rest_node_with_nothing_pending(self):
        h = policy_harness()
        h.lua.execute('''
            local function at(party) return manualAt('REST', party) end
            local open={kind='REST',available=true}
            assert(policy:IsRestSupplyOffered(at({currentNodeFunction=open})))
            assert(not policy:IsRestSupplyOffered(at({currentNodeFunction={kind='REST',available=false}})))
            assert(not policy:IsRestSupplyOffered(at({currentNodeFunction={kind='MONSTER',available=true}})))
            assert(not policy:IsRestSupplyOffered(at({currentNodeFunction=open,deferredNodeFunction=true,
                deferredNodeReason='NODE_FUNCTION_CHOICE'})))
            assert(not policy:IsRestSupplyOffered(at({currentNodeFunction=open,pendingActivity={kind='MINING'}})))
            assert(policy:IsRestSupplyOffered(at({currentNodeFunction=open,pendingActivity={kind='NONE'}})))
            assert(not policy:IsRestSupplyOffered(at({currentNodeFunction=open,bossEngaged=true})))
            assert(not policy:IsRestSupplyOffered(nil))
        ''')

    def test_landmarks_follow_toggles_and_ports_always_show(self):
        h = policy_harness()
        h.lua.execute('''
            Vector2=function(x,y) return {x=x,y=y} end
            -- N1 (squad) - N2 - R2 (closed port); R1 (open port) and R3 (closed port, visited earlier) are far away.
            local manual={playerPartyId='P',parties={P={partyId='P',nodeId='N1',visited={N1=true,R3=true}}},
                graph={adjacency={N1={'N2'},N2={'N1','R2'},R2={'N2'},R3={}}},
                mapLandmarks={{nodeId='B',kind='BOSS',x=400,y=300},{nodeId='T',kind='TREASURE',x=-10,y=5},
                {nodeId='A',kind='ALTAR',x=1,y=2},{nodeId='R1',kind='PORT',state='OPEN',x=3,y=4},
                {nodeId='R2',kind='PORT',state='CLOSED',x=5,y=6},{nodeId='R3',kind='PORT',state='CLOSED',x=7,y=8}}}
            local function keys(rows) local out={} for _,row in ipairs(rows) do out[#out+1]=row.visual..':'..row.nodeId..
                ':'..tostring(row.edge) end return table.concat(out,',') end
            -- Open ports show through the fog; closed ones stay dark, even one the squad remembers (R3).
            assert(keys(policy:BuildLandmarkDTOs(manual,{}))=='PORT_OPEN:R1:false')
            local shown=policy:BuildLandmarkDTOs(manual,{BOSS=true,ALTAR=true})
            assert(keys(shown)=='BOSS:B:true,ALTAR:A:true,PORT_OPEN:R1:false', keys(shown))
            assert(shown[1].position.x==400 and shown[1].position.y==300 and shown[1].key=='BOSS:B')
            -- Next to the closed port it lights up; standing on it too; moving away puts it out again.
            manual.parties.P.nodeId='N2'
            assert(keys(policy:BuildLandmarkDTOs(manual,{}))=='PORT_OPEN:R1:false,PORT_CLOSED:R2:false')
            manual.parties.P.nodeId='R2'
            assert(keys(policy:BuildLandmarkDTOs(manual,{}))=='PORT_OPEN:R1:false,PORT_CLOSED:R2:false')
            manual.parties.P.nodeId='N1'
            assert(keys(policy:BuildLandmarkDTOs(manual,{}))=='PORT_OPEN:R1:false')
            -- During a walk the sight follows the observed node, like the map fog.
            manual.presentationObservationNodeId='N2'
            assert(keys(policy:BuildLandmarkDTOs(manual,{}))=='PORT_OPEN:R1:false,PORT_CLOSED:R2:false')
            assert(#policy:BuildLandmarkDTOs({},{BOSS=true})==0 and #policy:BuildLandmarkDTOs(nil,nil)==0)
            -- The boss toggle also shows the roaming hidden boss: same icon and border arrow, one key wherever it is.
            manual.parties.P.nodeId='N1';manual.presentationObservationNodeId=nil
            manual.mapLandmarks={{nodeId='B',kind='BOSS',x=400,y=300},{nodeId='N9',kind='HIDDEN_BOSS',x=9,y=9}}
            assert(keys(policy:BuildLandmarkDTOs(manual,{}))=='')
            local both=policy:BuildLandmarkDTOs(manual,{BOSS=true})
            assert(keys(both)=='BOSS:B:true,BOSS:N9:true', keys(both))
            assert(both[2].key=='HIDDEN_BOSS' and both[2].kind=='HIDDEN_BOSS')
            manual.mapLandmarks[2].nodeId='N2'
            assert(policy:BuildLandmarkDTOs(manual,{BOSS=true})[2].key=='HIDDEN_BOSS')
        ''')

    def test_slot_one_camps_on_every_ordinary_node(self):
        h = policy_harness()
        h.lua.execute('''
            local choice={deferredNodeFunction=true,deferredNodeId='N1',deferredNodeReason='NODE_FUNCTION_CHOICE',
                currentNodeFunction={applicable=true,available=true,kind='MONSTER'}}
            local cooling={currentNodeFunction={applicable=true,available=false,kind='REST',remainingTicks=9}}
            for nodeType,party in pairs({START=false,RANDOM=choice,REST=cooling,PORT=false,EVENT=false,
                    ALTAR=false,TREASURE=false,MONSTER=choice,FARMING=false}) do
                local manual=manualAt(nodeType, party or nil)
                local dto=policy:BuildContextActions(manual,nodeType)
                -- Camping left (2026-10-24) and WAIT with it (2026-10-25): slot 1 stays hidden and sends nothing.
                assert(dto.firstKind=='NONE' and not dto.firstVisible, nodeType)
                assert(dto.second=='ui.manual.089', nodeType)
                assert(policy:ResolveContextCommand(manual,1).enabled==false, nodeType)
                local route=policy:ResolveContextCommand(manual,2)
                -- Slot 2 is the client-only tactical-menu route, never a server command.
                assert(route.command=='TACTICAL_MENU' and route.enabled~=false, nodeType .. route.command)
            end
            local rest=policy:BuildContextActions(manualAt('REST'),'REST')
            assert(rest.portEscapeVisible and rest.portEscapeText=='ui.manual.093' and not rest.portEscapeEnabled)
            -- 2026-10-13: the closed port shows "탈출 포트" over the clock and the remaining ticks (999-40).
            assert(rest.portStatusMode=='CLOCK' and rest.portStatusValue=='959' and rest.portStatusIcon)
            assert(rest.portStatusTitle=='ui.manual.port_title')
        ''')

    def test_boss_node_camps_opens_tactics_and_puts_the_gate_on_the_escape_slot(self):
        # 2026-10-11: arriving already joins the boss battle, so there is no boss-challenge button; the opened
        # central gate uses the rest-port escape slot, and slot 2 is 전술행동 like every node (no 탐험 철수/ROUT).
        h = policy_harness()
        h.lua.execute('''
            for _,nodeType in ipairs({'BOSS','BOSS_GATE'}) do
                local manual=manualAt(nodeType)
                local dto=policy:BuildContextActions(manual,nodeType)
                assert(dto.firstKind=='NONE' and dto.second=='ui.manual.089')
                -- 2026-10-13: the escape slot carries the port clock on every node, so a closed gate shows it disabled.
                assert(dto.portEscapeVisible and not dto.portEscapeEnabled and dto.portStatusMode=='CLOCK',
                    'a closed gate shows the disabled port clock card')
                assert(policy:ResolveContextCommand(manual,1).enabled==false)
                assert(policy:ResolveContextCommand(manual,2).command=='TACTICAL_MENU', 'slot 2 toggles the tactical menu')
                manual.environment.centralGateOpen=true
                dto=policy:BuildContextActions(manual,nodeType)
                assert(dto.firstKind=='NONE')
                assert(dto.portEscapeVisible and dto.portEscapeEnabled and dto.portEscapeText=='ui.manual.096')
                assert(dto.portStatusMode=='', 'the opened central gate keeps its own label')
                assert(dto.portEscapeStyle=='PORT_ESCAPE')
                assert(dto.second=='ui.manual.089' and policy:ResolveContextCommand(manual,2).command=='TACTICAL_MENU')
                assert(policy:ResolveContextCommand(manual,1).enabled==false)
                -- Single-use (2026-10-19): once one squad went through, the gate card stays disabled.
                manual.environment.centralGateUsed=true
                dto=policy:BuildContextActions(manual,nodeType)
                assert(dto.portEscapeVisible and not dto.portEscapeEnabled and dto.portEscapeText=='ui.manual.central_gate_used')
                assert(dto.portEscapeStyle=='DEFAULT')
            end
            local engaged=manualAt('BOSS',{bossEngaged=true})
            local hidden=policy:BuildContextActions(engaged,'BOSS')
            assert(hidden.hideCombatActions and hidden.firstVisible==false)
            assert(policy:ResolveContextCommand(engaged,1).enabled==false and policy:ResolveContextCommand(engaged,2).enabled==false)
        ''')

    def test_layout_recovery_keeps_its_own_pair(self):
        h = policy_harness()
        h.lua.execute('''
            local manual=manualAt('RANDOM');manual.layoutRecoveryRequired=true
            local dto=policy:BuildContextActions(manual,'RANDOM')
            assert(dto.first=='ui.manual.recovery_blocked' and dto.firstKind=='RECOVERY')
            assert(policy:ResolveContextCommand(manual,1).enabled==false, 'no WAIT left to send')
            assert(policy:ResolveContextCommand(manual,2).command=='CANCEL_RUN')
        ''')


class TacticalMenuSourceTests(unittest.TestCase):
    def test_tactical_menu_binds_supply_ambush_and_trace(self):
        source = (ROOT / 'RootDesk/MyDesk/Exploration/UI/ManualExplorationUILogic.mlua').read_text(encoding='utf-8')
        # The button table lives in TacticalMenuConfigs (2026-10-19) so the bind-once check counts it, not a literal.
        start = source.index('method table TacticalMenuConfigs()')
        self.assertIn('#self.TacticalEntities == #configs', source[start:])
        body = source[start:source.index('end\n', source.index('TACTICAL_MENU_READY', start))]
        self.assertNotIn('TacticalCampBtn', body)
        self.assertIn('"TacticalAmbushBtn"', body)
        # 2026-10-25: recon took the erase-traces slot; erasing is a move option now.
        self.assertIn('{ name = "TacticalReconBtn", label = "ui.manual.tactical_recon", cmd = "RECON" }', body)
        self.assertNotIn('REMOVE_TRACE', body)
        self.assertIn('{ name = "TacticalSupplyBtn", label = "ui.manual.tactical_supply", cmd = "REST" }', body)
        toggle = source[source.index('method void ToggleTacticalMenu()'):source.index('method void CloseTacticalMenu()')]
        self.assertIn('IsRestSupplyOffered(self.Manual)', toggle)
        presenter = (ROOT / 'RootDesk/MyDesk/Exploration/Presentation/ManualExplorationMapPresenterLogic.mlua').read_text(
            encoding='utf-8')
        self.assertIn('GetChildByName("CampIcon", false)', presenter)
        self.assertIn('dto.firstKind == "CAMP"', presenter)

    def test_escape_button_sends_the_central_gate_on_boss_nodes(self):
        source = (ROOT / 'RootDesk/MyDesk/Exploration/UI/ManualExplorationUILogic.mlua').read_text(encoding='utf-8')
        start = source.index('method void HandleEscapeAction()')
        body = source[start:source.index('REPLAY_SKIPPED', start)]
        self.assertIn('self:SendCommand("USE_CENTRAL_GATE", "")', body)
        self.assertIn('centralGateOpen == true', body)
        self.assertIn('centralGateUsed ~= true', body)
        self.assertIn('"BOSS_GATE"', body)


if __name__ == '__main__':
    unittest.main(verbosity=2)
