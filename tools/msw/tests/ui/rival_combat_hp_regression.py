"""Real rival damage/heal/death cues reach matching portrait HP slots; monsters keep their own HUD."""
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
from mlua_test_harness import create_harness

class RivalCombatHpRegression(unittest.TestCase):
    def setUp(self):
        self.h=create_harness()
        for name,methods in [
            ('PlacementCombatPresenterLogic',{'ApplyCue','PublishReplayHpCue','PreparePlacement'}),
            ('PartyStatusHudUILogic',{'ApplyReplayHpCue','MapReplayUnit'}),
            ('PartyStatusHudViewPolicyLogic',{'BuildHpRowFromCue','MapUnitIdToSideAndIndex','FormatHpText'})]:
            self.h.load_class(name,methods)
        self.h.lua.execute("""
            p=_PlacementCombatPresenterLogic;hud=_PartyStatusHudUILogic
            hud.Owner='MANUAL_REPLAY';hud._T={ReplayUnitSlots={}}
            values={};bossUpdates=0;kind='RIVAL'
            _PartyStatusHudPresenterLogic={ApplyHp=function(_,side,index,bp) values[side..index]=bp end}
            _PartyStatusHudSinkLogic={ApplyReplayHpCue=function(_,id,hp,max,presentation) hud:ApplyReplayHpCue(id,hp,max,presentation) end,
                ApplyBossHpCue=function()bossUpdates=bossUpdates+1 end,
                ApplyLiveAnalysisCue=function()end,RegisterLiveAnalysisMember=function()end,
                BeginLiveAnalysis=function()end,EndLiveAnalysis=function()end}
            _LowHealthVignettePresenterLogic={ReportMemberHp=function()end}
            _GameAudioPresentationLogic={OnCue=function()end}
            _CombatInspectionPresenterLogic={Records={},Apply=function()end}
            _PlacementCombatEffectsPresenterLogic={QueueImpact=function()return false end,PresentHit=function()end}
            _DamageNumberPresenterLogic={PlayHealAt=function()end}
            p.GetContext=function()return {GetCombatPresentationKind=function()return kind end}end
            p.Render=function()end;p.Find=function()return nil end
            p.BeginDeath=function(_,id,record)record.hp=0;record.dead=true end
            p.Active=true;p.ApplyingImpact=true
            p.Units={M01={team='MONSTER',avatar=true,hp=100,maxHp=100},
                C01={team='PARTY',avatar=true,hp=100,maxHp=100}}
        """)
    def test_damage_healing_and_death_update_rival_portrait(self):
        self.h.lua.execute("""
            p:ApplyCue('default',{type='DAMAGE',unitId='M01',remainingHp=42,amount=58})
            assert(values.rival1==4200 and values.player1==nil)
            p:ApplyCue('default',{type='HEAL',unitId='M01',remainingHp=67,amount=25})
            assert(values.rival1==6700)
            p:ApplyCue('default',{type='DEATH',unitId='M01'})
            assert(values.rival1==0)
            p:ApplyCue('default',{type='DAMAGE',unitId='C01',remainingHp=50})
            assert(values.player1==5000)
        """)
    def test_monsters_bosses_and_unowned_views_do_not_write_rival_hp(self):
        self.h.lua.execute("""
            kind='MONSTER'
            p:PublishReplayHpCue('default','M01',{team='MONSTER',avatar=false,hp=1,maxHp=100})
            assert(next(values)==nil)
            p:PublishReplayHpCue('default','M01',{team='MONSTER',boss=true,hp=1,maxHp=100})
            assert(bossUpdates==1 and next(values)==nil)
            kind='RIVAL';hud.Owner='MANUAL_MAP'
            p:PublishReplayHpCue('default','M01',{team='MONSTER',avatar=true,hp=1,maxHp=100})
            assert(next(values)==nil)
        """)
    def test_rival_preparation_sets_kind_before_spawning(self):
        self.h.lua.execute("""
            local context={SetScreen=function()end,SetCombatPresentation=function()end,
                SetCombatPresentationKind=function(value)kind=value end,
                GetBattlePanel=function()return {}end,SetSelectedPlacementUnit=function()end,
                SetPlacementCell=function()end,RefreshPlacementBoard=function()end}
            p.GetContext=function()return context end
            p.BeginWithCompletion=function()end;p.RefreshStartButton=function()end
            p.Spawn=function()assert(kind=='RIVAL');p.PartyCount=3 end
            local raised={}
            _FeatureIntroCardLogic={RaiseTrigger=function(_,key)assert(p.Preparing);table.insert(raised,key)end}
            kind='MONSTER'
            p:PreparePlacement('default',{presentationKind='RIVAL',preparation=true,
                cues={{type='SPAWN',team='MONSTER',unitId='M01'}}})
            assert(p.Preparing and not p.Active and kind=='RIVAL')
            -- The ready board (not a half-built one) raises the first-placement film.
            assert(#raised==1 and raised[1]=='NODE:PLACEMENT')
        """)

if __name__=='__main__':
    unittest.main()
