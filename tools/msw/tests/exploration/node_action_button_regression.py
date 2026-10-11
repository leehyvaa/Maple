"""2026-10-11 node-function button removal: rest maintains itself on arrival, slot 1 camps, slot 2 opens tactics.

Actual methods: node arrival handlers, node-function ledger (REST cooldown, choice kinds), the map view
policy's context actions/commands and ManualNodeGuideLogic's node-kind grouping. ApplyRest, encounters and
hashing are host ports (see random_node_regression.server_harness). No Maker or published DB verification.
"""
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
    h.lua.execute('''
        encounters.rest={handlerKind='REST',supplyDelta=0,traceDelta=0}
        rests=0
        _ManualExplorationPartyDomainLogic.ApplyRest=function(_,r,p,source)
            assert(source=='REST_NODE');rests=rests+1;p.supply=p.maxSupply;return {ok=true} end
        function restRun()
            local r=newRun()
            r.frozenNodeLayout.R={nodeId='R',nodeType='REST',encounterId='rest'}
            r.parties.P.nodeId='R';r.parties.Q.nodeId='R'
            return r
        end
        restCooldown=authoredExplorationRules.MANUAL_REST_NODE_COOLDOWN_TICKS
            or authoredExplorationRules.MANUAL_NODE_COOLDOWN_TICKS
    ''')
    return h


class RestOnArrivalTests(unittest.TestCase):
    def test_player_rest_node_maintains_without_a_choice_and_passes_while_cooling(self):
        h = rest_harness()
        h.lua.execute('''
            local r=restRun();local p=r.parties.P
            assert(_ManualExplorationNodeFunctionLedgerSupportLogic:IsManualChoiceNodeFunctionKind('REST'),
                'saved rest choices must stay answerable')
            assert(not _ManualExplorationNodeFunctionLedgerSupportLogic:IsArrivalChoiceNodeFunctionKind('REST'))
            assert(arrive(r)=='USER_CHOICE' and rests==1 and p.supply==p.maxSupply)
            assert(not p.deferredNodeFunction and p.deferredNodeReason=='')
            assert(p.restNodeCooldowns.R.readyTick>r.elapsedTicks)
            -- Arriving again while cooling passes through: no rest, no choice, no wait defer.
            p.supply=10
            local stop=arrive(r)
            assert(stop=='NODE_FUNCTION_COOLDOWN' and rests==1 and p.supply==10, stop)
            assert(not p.deferredNodeFunction and p.deferredNodeReason=='')
            -- Once ready, the next arrival maintains again.
            r.elapsedTicks=p.restNodeCooldowns.R.readyTick
            assert(arrive(r)=='USER_CHOICE' and rests==2)
        ''')

    def test_rest_choice_saved_by_an_older_build_is_closed_by_the_maintenance(self):
        h = rest_harness()
        h.lua.execute('''
            local r=restRun();local p=r.parties.P
            p.deferredNodeFunction=true;p.deferredNodeId='R';p.deferredNodeReason='NODE_FUNCTION_CHOICE'
            r=_HttpService:JSONDecode(_HttpService:JSONEncode(r));p=r.parties.P
            assert(arrive(r)=='USER_CHOICE' and rests==1)
            assert(not p.deferredNodeFunction and p.deferredNodeId=='' and p.deferredNodeReason=='')
            -- A replayed arrival cannot rest twice.
            assert(arrive(r)=='NODE_FUNCTION_COOLDOWN' and rests==1)
        ''')

    def test_monster_and_mining_still_ask_on_arrival(self):
        h = rest_harness()
        h.lua.execute('''
            local r=newRun();randomRoll=0
            assert(arrive(r)=='USER_CHOICE' and r.parties.P.deferredNodeReason=='NODE_FUNCTION_CHOICE')
            r=newRun();randomRoll=3
            assert(arrive(r)=='USER_CHOICE' and r.parties.P.deferredNodeReason=='NODE_FUNCTION_CHOICE')
            assert(rests==0)
        ''')


def policy_harness():
    h = create_harness()
    h.lua.execute('''
        _PresentationCopyCatalogLogic = {Text=function(_,key) return key end}
    ''')
    h.load_class('ManualExplorationMapViewPolicyLogic', {
        'GetPlayerParty', 'BuildContextActions', 'ResolveContextCommand', 'IsPortOpened'})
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
                assert(dto.first=='ui.manual.tactical_camp' and dto.firstKind=='CAMP', nodeType)
                assert(dto.firstVisible and dto.firstEnabled and dto.firstCooldownText=='', nodeType)
                assert(dto.second=='ui.manual.089', nodeType)
                for slot=1,2 do
                    local route=policy:ResolveContextCommand(manual,slot)
                    -- Slot 1 sends WAIT (camp); slot 2's WAIT is the tactical-menu toggle in ContextAction2.
                    assert(route.command=='WAIT' and route.enabled~=false, nodeType .. slot .. route.command)
                end
            end
            local rest=policy:BuildContextActions(manualAt('REST'),'REST')
            assert(rest.portEscapeVisible and rest.portEscapeText=='ui.manual.093' and not rest.portEscapeEnabled)
        ''')

    def test_boss_node_camps_opens_tactics_and_puts_the_gate_on_the_escape_slot(self):
        # 2026-10-11: arriving already joins the boss battle, so there is no boss-challenge button; the opened
        # central gate uses the rest-port escape slot, and slot 2 is 전술행동 like every node (no 탐험 철수/ROUT).
        h = policy_harness()
        h.lua.execute('''
            for _,nodeType in ipairs({'BOSS','BOSS_GATE'}) do
                local manual=manualAt(nodeType)
                local dto=policy:BuildContextActions(manual,nodeType)
                assert(dto.first=='ui.manual.tactical_camp' and dto.firstKind=='CAMP' and dto.second=='ui.manual.089')
                assert(not dto.portEscapeVisible, 'a closed gate shows no escape button')
                assert(policy:ResolveContextCommand(manual,1).command=='WAIT')
                assert(policy:ResolveContextCommand(manual,2).command=='WAIT', 'slot 2 toggles the tactical menu')
                manual.environment.centralGateOpen=true
                dto=policy:BuildContextActions(manual,nodeType)
                assert(dto.first=='ui.manual.tactical_camp' and dto.firstKind=='CAMP')
                assert(dto.portEscapeVisible and dto.portEscapeEnabled and dto.portEscapeText=='ui.manual.096')
                assert(dto.portEscapeStyle=='PORT_ESCAPE')
                assert(dto.second=='ui.manual.089' and policy:ResolveContextCommand(manual,2).command=='WAIT')
                assert(policy:ResolveContextCommand(manual,1).command=='WAIT')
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
            assert(policy:ResolveContextCommand(manual,1).command=='WAIT')
            assert(policy:ResolveContextCommand(manual,2).command=='CANCEL_RUN')
        ''')


class TacticalMenuSourceTests(unittest.TestCase):
    def test_tactical_menu_binds_only_ambush_and_trace(self):
        source = (ROOT / 'RootDesk/MyDesk/Exploration/UI/ManualExplorationUILogic.mlua').read_text(encoding='utf-8')
        start = source.index('method void EnsureTacticalMenu()')
        body = source[start:source.index('end\n', source.index('TACTICAL_MENU_READY', start))]
        self.assertNotIn('TacticalCampBtn', body)
        self.assertIn('"TacticalAmbushBtn"', body)
        self.assertIn('"TacticalTraceBtn"', body)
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
        self.assertIn('"BOSS_GATE"', body)


if __name__ == '__main__':
    unittest.main(verbosity=2)
