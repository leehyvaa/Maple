"""Actual presentation methods: HP trail, pending input and bounded UI shake."""
import csv
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness

class FeedbackRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('PlacementCombatPresenterLogic', {'RenderHealthTrail', 'UpdateHealthTrail', 'RefreshStartButton', 'StartPreparedBattle', 'Install', 'GetContext', 'GetFacadeContext'})
        self.h.load_class('ScreenShakePresenterLogic', {'PlayLocalGated', 'PlayLocal', 'ResolveIntensity', 'ResolveHitShakeKey', 'WouldAccept', 'RememberPlay', 'ResetGate'})
        self.lua = self.h.lua
        catalog = {}
        for path in (ROOT / 'RootDesk/MyDesk/Data/Catalogs').glob('Locale*Data.csv'):
            with path.open(encoding='utf-8-sig', newline='') as stream:
                catalog.update({row['Key']: row.get('ko') or row['Source'] for row in csv.DictReader(stream)})
        self.lua.globals().copyText = self.lua.table_from(catalog)
        self.lua.execute('_PresentationCopyCatalogLogic={Text=function(_,key) return copyText[key] or key end}')
        self.lua.execute('''
            function isvalid(e) return e ~= nil end
            function Vector2(x,y) return {x=x,y=y} end
            function Color(r,g,b,a) return {r=r,g=g,b=b,a=a} end
            reduced=false; mobile=false; clones=0; requests=0; shakes=0
            _ClientDisplaySettingsLogic={IsReducedMotion=function() return reduced end}
            Environment={IsMobilePlatform=function() return mobile end}
            -- Production now reads the platform from the native application service port.
            _ApplicationService={IsMobilePlatform=function() return mobile end}
            _UtilLogic={ElapsedSeconds=10}
            _UILogic={SetSiblingIndex=function() end}
            function fill()
                return {Enable=true,UITransformComponent={},PixelGUIRendererComponent={ResetWithColor=function() end},
                    Clone=function() clones=clones+1; return fill() end}
            end
            f=fill(); bar={GetChildByName=function() return f end}
            r={hp=100,maxHp=100,hpText={GetChildByName=function() return bar end}}
            _PresentationCopyCatalogLogic={Text=function(_,key) return key=="ui.combat.placement.start_button_pending" and "시작 중..." or key end}
            p=_PlacementCombatPresenterLogic
            b={ButtonComponent={},TextGUIRendererComponent={}}
            function p:Find(path) if path=='/StartBattleButton' then return b end return nil end
            function p:RefreshPlacementHighlights() end
            view={Run={},RequestPhase='IDLE',SendCommand=function(self) requests=requests+1; self.RequestPhase='PENDING' end}
            _ManualExplorationMapGraphPresenterLogic={GetContext=function() return {
                GetRun=function() return view.Run end,
                GetRequestPhase=function() return view.RequestPhase end,
                SendCommand=function() requests=requests+1;view.RequestPhase='PENDING' end
            } end}
            _SkillLoadoutViewStateLogic={IsOpen=function() return false end}; _ExpeditionPresentationUILogic={}
            -- The infinite tower board port (2026-10-23) asks whether a tower floor owns the board.
            _InfiniteTowerBattleSessionLogic={OwnsPreparation=function() return false end}
            _PlacementCombatDragLogic={Reset=function() end}
            intro={}
            _FeatureIntroCardLogic={RaiseTrigger=function(_,key) table.insert(intro,'+'..key) end,
                WithdrawTrigger=function(_,key) table.insert(intro,'-'..key) end}
            p:Install("default", {
                GetGuardianPlacementCell=function() return 19 end,
                GetScoutPlacementCell=function() return 27 end,
                GetMagePlacementCell=function() return 35 end
            })
            _HttpService={JSONEncode=function() return '[]' end}
            definitions={HIT_CRITICAL={priority=20,intensity=.35,durationMs=180,cooldownMs=80,mobileIntensityBp=7000,reducedMotionBp=0},
                HIT_BOSS={priority=40,intensity=.55,durationMs=280,cooldownMs=120,mobileIntensityBp=7000,reducedMotionBp=0}}
            _ScreenShakeCatalogLogic={GetDefinition=function(_,key) return definitions[key] end}
            _UIPresentationMotionLogic={PlayLocalShake=function(_,target,intensity) shakes=shakes+1; lastIntensity=intensity end}
            q=_ScreenShakePresenterLogic; q:ResetGate()
            target={Name='GridSurface',UITransformComponent={}}
        ''')

    def test_damage_pause_repeated_hit_and_settle(self):
        self.lua.execute('''
            p:RenderHealthTrail(r); assert(not r.hpTrail.Enable)
            r.hp=60; p:RenderHealthTrail(r)
            assert(r.hpTrailRatio==1 and r.hpTrailTarget==.6)
            p:UpdateHealthTrail(r,0); assert(r.hpTrailRatio==1)
            p:UpdateHealthTrail(r,.25); assert(math.abs(r.hpTrailRatio-.8)<.00001)
            p:RenderHealthTrail(r); assert(r.hpTrailElapsed==.25)
            r.hp=30; p:RenderHealthTrail(r); assert(math.abs(r.hpTrailFrom-.8)<.00001)
            p:UpdateHealthTrail(r,.4); assert(r.hpTrailRatio==.3 and not r.hpTrail.Enable and clones==1)
        ''')

    def test_heal_max_hp_reduced_motion_and_lethal(self):
        self.lua.execute('''
            p:RenderHealthTrail(r); r.hp=30; p:RenderHealthTrail(r)
            r.hp=60; p:RenderHealthTrail(r); assert(r.hpTrailRatio==.6 and not r.hpTrail.Enable)
            r.maxHp=200; p:RenderHealthTrail(r); assert(r.hpTrailRatio==.3)
            r.hp=0; p:RenderHealthTrail(r); assert(r.hpTrail.Enable)
            reduced=true; p:UpdateHealthTrail(r,0); assert(r.hpTrailRatio==0 and not r.hpTrail.Enable)
            reduced=false; p:UpdateHealthTrail(r,0); assert(r.hpTrailRatio==0)
        ''')

    def test_pending_stays_visible_rejects_duplicate_and_recovers(self):
        self.lua.execute('''
            p.Preparing=true; p.StartPending=false; p:RefreshStartButton()
            assert(b.Enable and b.ButtonComponent.Enable)
            p:StartPreparedBattle(); p:StartPreparedBattle()
            assert(requests==1 and b.Enable and not b.ButtonComponent.Enable and b.TextGUIRendererComponent.Text=='시작 중...')
            -- The started battle withdraws the placement film once; the rejected repeat never reaches it.
            assert(#intro==1 and intro[1]=='-NODE:PLACEMENT')
            p.StartPending=false; p:RefreshStartButton(); assert(b.ButtonComponent.Enable)
            p.Preparing=false; p:RefreshStartButton(); assert(not b.Enable)
        ''')

    def test_shake_priority_cooldown_mobile_and_reduced_motion(self):
        self.lua.execute('''
            assert(q:ResolveHitShakeKey(false,false)=='')
            assert(q:PlayLocalGated(target,'HIT_CRITICAL'))
            assert(not q:PlayLocalGated(target,'HIT_CRITICAL'))
            assert(q:PlayLocalGated(target,'HIT_BOSS'))
            assert(not q:PlayLocalGated(target,'HIT_CRITICAL'))
            _UtilLogic.ElapsedSeconds=11; mobile=true
            assert(q:PlayLocalGated(target,'HIT_BOSS')); assert(math.abs(lastIntensity-.385)<.00001)
            _UtilLogic.ElapsedSeconds=12; reduced=true
            assert(not q:PlayLocalGated(target,'HIT_BOSS') and shakes==3)
        ''')

if __name__ == '__main__':
    unittest.main(verbosity=2)
