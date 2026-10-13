"""Map brawl clouds: which nodes get the scuffle cloud, and what the server lets the client know.

A squad that just beat another squad (RIVAL_CLASH freeze, not a fight with the player) and a disclosed boss
someone else is fighting each get one cloud. The cloud discloses nothing the rival marker or the boss portrait
does not already disclose (2026-10-13).
"""
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class MapBrawlSiteRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('ManualExplorationMapViewPolicyLogic', {'BuildBrawlSites'})
        self.h.load_class('PlayerRunStateClientProjectionSupportLogic', {'ProjectClientRivalParty'})
        self.lua = self.h.lua
        self.lua.execute('''
            Vector2=function(x,y) return {x=x,y=y} end
            _ManualExplorationPresentationCatalogLogic={GetInteger=function(_,key)
                return key=='MANUAL_PARTY_COUNT_MIN' and 1 or 4 end}
            _ManualExplorationPartyDomainLogic={IsGaugeFrozen=function(_,run,party)
                return (run.elapsedTicks or 0) < (party.gaugeFrozenUntilTick or 0) end}
            local policy=_ManualExplorationMapViewPolicyLogic
            policy.GetNodePosition=function(_,m,id) return Vector2(#id,0) end
            bossHealth={}
            policy.BuildBossNodeHealth=function(_,m,p,id) return bossHealth[id] or {visible=false} end
            function brawlRun()
                local manual={playerPartyId='P01',graph={bossNodeId='B',hiddenBossNodeId='H',
                    nodeLayout={A={},B={},C={},H={},N={}}},environment={},
                    parties={P01={nodeId='A',state='ACTIVE'},P02={nodeId='C',state='ACTIVE',clash=true},
                        P03={nodeId='N',state='ACTIVE',clash=false},P04={nodeId='A',state='DEFEATED',clash=true}}}
                return manual,manual.parties.P01
            end
            function siteMap(m,p)
                local out={}
                for _,s in ipairs(_ManualExplorationMapViewPolicyLogic:BuildBrawlSites(m,p)) do out[s.nodeId]=s.kind end
                return out
            end
        ''')

    def test_squad_clash_gets_a_cloud(self):
        self.lua.execute('''
            local m,p=brawlRun();local s=siteMap(m,p)
            assert(s.C=='RIVAL', 'a squad that just beat another squad must brawl')
            assert(s.N==nil, 'an idle squad must not brawl')
            assert(s.A==nil, 'a defeated squad must not brawl')
        ''')

    def test_boss_cloud_needs_a_disclosed_fight_by_someone_else(self):
        self.lua.execute('''
            local m,p=brawlRun()
            bossHealth={B={visible=true,engaged=true,defeated=false},H={visible=false,engaged=true}}
            local s=siteMap(m,p)
            assert(s.B=='BOSS')
            assert(s.H==nil, 'a boss the squad cannot see must not brawl')
            p.bossEngaged=true;p.nodeId='B'
            assert(siteMap(m,p).B==nil, 'the squad\\'s own boss fight is not a brawl on the map')
            p.bossEngaged=false;p.nodeId='A';bossHealth.B.engaged=false
            assert(siteMap(m,p).B==nil)
        ''')

    def test_projection_discloses_only_a_live_clash_at_the_real_node(self):
        self.lua.execute('''
            local support=_PlayerRunStateClientProjectionSupportLogic
            local run={elapsedTicks=5}
            local squad={partyId='P02',nodeId='C',state='ACTIVE',gaugeFrozenReason='RIVAL_CLASH',gaugeFrozenUntilTick=9}
            assert(support:ProjectClientRivalParty(squad,'C',run).clash==true)
            assert(support:ProjectClientRivalParty(squad,'D',run).clash==false, 'stale trace intel leaked a live fight')
            assert(support:ProjectClientRivalParty(squad,'C',{elapsedTicks=9}).clash==false, 'clash outlived the freeze')
            squad.gaugeFrozenReason='RIVAL_WIN'
            assert(support:ProjectClientRivalParty(squad,'C',run).clash==false, 'a win over the player is not a brawl')
            squad.gaugeFrozenReason='RIVAL_CLASH'
            assert(support:ProjectClientRivalParty(squad,'C',nil).clash==false)
        ''')

    def test_clash_flash_scatters_between_beats(self):
        # Consecutive flashes must jump around above the dust, not slide in a line (2026-10-13 runtime finding).
        self.h.load_class('ManualExplorationBrawlPresenterLogic', {'Animate'})
        self.lua.execute('''
            Vector3=function(x,y,z) return {x=x,y=y,z=z} end
            Color=function(r,g,b,a) return {r=r,g=g,b=b,a=a} end
            isvalid=function(e) return e~=nil end
            local numbers={MAP_BRAWL_JIGGLE_HZ=5.5,MAP_BRAWL_JIGGLE_PX=4,MAP_BRAWL_PULSE=0.08,MAP_BRAWL_FLASH_SECONDS=0.42,
                MAP_BRAWL_FLASH_X_SPREAD=30,MAP_BRAWL_FLASH_Y_MIN=24,MAP_BRAWL_FLASH_Y_SPREAD=22}
            _ManualExplorationPresentationCatalogLogic.GetNumber=function(_,key) return numbers[key] end
            local brawl=_ManualExplorationBrawlPresenterLogic
            brawl.StyleColor=function() return Color(1,1,1,1) end
            brawl.Puffs={}
            brawl.FlashSize=Vector2(46,46)
            local flash={UITransformComponent={},SpriteGUIRendererComponent={}}
            local slot={seed=4321,phase=0,cycle=-1,parts={},flash=flash}
            local xs,ys,turns={},{},0
            for beat=0,11 do
                brawl.Elapsed=beat*0.42+0.05
                brawl:Animate(slot,false)
                local p=flash.UITransformComponent.anchoredPosition
                assert(p.x>=-30 and p.x<=30 and p.y>=24 and p.y<=46, 'flash left the dust')
                xs[#xs+1]=p.x;ys[#ys+1]=p.y
            end
            for i=2,#xs-1 do
                if (xs[i]-xs[i-1])*(xs[i+1]-xs[i])<0 then turns=turns+1 end
            end
            assert(turns>=4, 'flash x slides in one direction beat after beat')
            local spread=math.max(table.unpack(ys))-math.min(table.unpack(ys))
            assert(spread>=10, 'flash height barely changes')
        ''')

    def test_npc_collision_tags_the_freeze(self):
        source = (ROOT / 'RootDesk/MyDesk/Exploration/Domain/ManualExplorationEncounterDomainLogic.mlua').read_text(
            encoding='utf-8')
        body = source[source.index('method table ResolveNpcSquadCollision'):source.index('method table BuildRivalCombatEncounter')]
        self.assertEqual(body.count('"RIVAL", "RIVAL_CLASH"'), 2)
        self.assertNotIn('"RIVAL_WIN"', body)


if __name__ == '__main__':
    unittest.main()
