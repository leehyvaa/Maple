"""2026-10-11 node-function button removal: rest maintains itself on arrival, slot 1 camps, slot 2 opens tactics.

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
    def test_each_manual_auto_and_rival_reentry_restores_without_waiting(self):
        h = rest_harness()
        h.lua.execute('''
            for _,automatic in ipairs({false,true})do
              for _,id in ipairs({'P','Q'})do
                local r=restRun();r.autoMode=automatic;local p=r.parties[id]
                for visit=1,3 do
                    if visit>1 then relocate(r,p,'S');relocate(r,p,'R')end
                    p.supply=1;p.snapshots[1].hp=20
                    local before=rests
                    assert(arrive(r,id)=='USER_CHOICE' and rests==before+1 and p.supply==p.maxSupply)
                    assert(p.snapshots[1].hp==50 and p.restArrival.sequence==visit)
                    assert(not p.deferredNodeFunction and status(r,id).remainingTicks==0)
                    assert(_ManualExplorationNodeFunctionLedgerSupportLogic:GetNodeFunctionCooldownTicks('REST')==0)
                    -- Same arrival delivered again cannot refill/heal again, even after a wait/command.
                    p.supply=5;p.commandIndex=p.commandIndex+1;r.elapsedTicks=r.elapsedTicks+1
                    relocate(r,p,'R') -- failed/no-op relocation does not count as a new entry
                    assert(arrive(r,id)=='USER_CHOICE' and rests==before+1 and p.supply==5)
                    assert(p.snapshots[1].hp==50)
                end
              end
            end
        ''')

    def test_legacy_cooldown_claim_choice_and_unrelated_save_data_are_preserved(self):
        h = rest_harness()
        h.lua.execute('''
            local r=restRun();local p=r.parties.P
            p.restNodeCooldowns={schemaVersion=1,R={readyTick=99999,lastUsedTurn=4}}
            p.restSupplyClaimed={schemaVersion=1,R=true};p.receipts={reward='claimed'}
            p.cargo={items={sword=3}};p.eventNodeCooldowns={schemaVersion=2,S={readyTick=900}}
            p.deferredNodeFunction=true;p.deferredNodeId='R';p.deferredNodeReason='NODE_FUNCTION_CHOICE'
            local legacy=_HttpService:JSONEncode({p.restNodeCooldowns,p.restSupplyClaimed,p.receipts,p.cargo,p.eventNodeCooldowns})
            r=_HttpService:JSONDecode(_HttpService:JSONEncode(r));p=r.parties.P
            assert(status(r).available and status(r).readyTick==0)
            assert(arrive(r)=='USER_CHOICE' and p.supply==p.maxSupply and rests==1)
            assert(not p.deferredNodeFunction and p.deferredNodeId=='' and p.deferredNodeReason=='')
            local encoded=_PlayerRunStateComponent:EncodeData({schemaVersion=1,run={manual=r}},'MANUAL_COMMAND')
            r=_HttpService:JSONDecode(encoded).run.manual;p=r.parties.P
            assert(arrive(r)=='USER_CHOICE' and rests==1,'reload repeated the serviced arrival')
            relocate(r,p,'S');relocate(r,p,'R');p.supply=1
            assert(arrive(r)=='USER_CHOICE' and rests==2 and p.supply==p.maxSupply)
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
                assert(arrive(r)=='USER_CHOICE' and p.supply==p.maxSupply and p.restArrival.sequence==1)
            end
        ''')

    def test_failed_healing_does_not_consume_an_arrival_or_grant_supplies(self):
        h=rest_harness()
        h.lua.execute('''
            local r=restRun();local p=r.parties.P;p.supply=1
            failHp=true
            assert(arrive(r)=='FAILURE:HP_FAILED' and p.supply==1 and p.restArrival==nil)
            failHp=false
            assert(arrive(r)=='USER_CHOICE' and p.supply==p.maxSupply and p.restArrival.sequence==1)
            assert(arrive(r)=='USER_CHOICE' and rests==1)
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
        'GetPlayerParty', 'BuildContextActions', 'ResolveContextCommand', 'IsPortOpened', 'PortClock'})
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
                assert(dto.first=='ui.manual.tactical_camp' and dto.firstKind=='CAMP' and dto.second=='ui.manual.089')
                -- 2026-10-13: the escape slot carries the port clock on every node, so a closed gate shows it disabled.
                assert(dto.portEscapeVisible and not dto.portEscapeEnabled and dto.portStatusMode=='CLOCK',
                    'a closed gate shows the disabled port clock card')
                assert(policy:ResolveContextCommand(manual,1).command=='WAIT')
                assert(policy:ResolveContextCommand(manual,2).command=='WAIT', 'slot 2 toggles the tactical menu')
                manual.environment.centralGateOpen=true
                dto=policy:BuildContextActions(manual,nodeType)
                assert(dto.first=='ui.manual.tactical_camp' and dto.firstKind=='CAMP')
                assert(dto.portEscapeVisible and dto.portEscapeEnabled and dto.portEscapeText=='ui.manual.096')
                assert(dto.portStatusMode=='', 'the opened central gate keeps its own label')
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
