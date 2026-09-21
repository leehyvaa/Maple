"""Exercise actual presentation methods without mutating account data."""
import sys
import unittest
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class ProgressPresentationRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        for name in ('CharacterGrowthPresentationLogic', 'FacilityProgressPresentationLogic'):
            self.h.load_class(name, None)
        self.h.load_class('FacilityManagementLifecycleSupportLogic', {'SupportPresentScoutReveal'})
        self.h.load_class('ExpeditionMaintenanceLifecycleSupportLogic',
                          {'SupportConfirmRelease', 'SupportCancelRelease', 'SupportHandleCharacterActionResult'})
        self.h.load_class('FacilityManagementUILogic', {'OnFacilityPresentationResult'})
        source = (ROOT / 'RootDesk/MyDesk/Facility/UI/FacilityManagementUILogic.mlua').read_text(encoding='utf-8')
        body = re.search(r'\thandler OnFacilityPresentationResult\([^\n]+\)\n(.*?)^\tend', source, re.M | re.S).group(1)
        self.h.lua.globals()._FacilityManagementUILogic.OnFacilityPresentationResult = self.h.lua.eval(
            'function(self,event)\n' + body + '\nend')
        self.h.lua.execute('''
            function isvalid(e) return type(e)=='table' end
            function Vector2(x,y) return {x=x,y=y} end
            function Vector3(x,y,z) return {x=x,y=y,z=z} end
            function entity()
                local e={Enable=true,UITransformComponent={},CanvasGroupComponent={},children={}}
                e.Entity=e; e.TextGUIRendererComponent=e
                function e:GetChildByName(n) self.children[n]=self.children[n] or entity();return self.children[n] end
                return e
            end
            timers={}; timerId=0; preload=nil; applied=0; requests=0
            _TimerService={ClearTimer=function(_,i) timers[i]=nil end,
                SetTimerOnce=function(_,cb) timerId=timerId+1;timers[timerId]=cb;return timerId end}
            function flush() local old=timers;timers={};for _,cb in pairs(old) do cb() end end
            _AvatarAppearanceUILogic={PreloadAppearance=function(_,a,cb) preload=cb end,
                Apply=function() applied=applied+1 end,IsApplied=function() return true end}
            _ClientDisplaySettingsLogic={IsReducedMotion=function() return reduced==true end,
                StatLabel=function(_,k) return k end,FormatStatPair=function() return 'stats' end}
            _ExpeditionMaintenancePresenterLogic={RenderRadarSurface=function(_,r,s,m) drawn=s; maximum=m end}
            _SkillChoiceUILogic={ScreenRoot=entity()}
            _FacilityManagementUILogic.ScreenRoot=entity()
            _PresentationCopyCatalogLogic={Text=function(_,k) return k end}
            _UIPresentationMotionLogic={Play=function() end,Cancel=function() end}
            _UIPresentationEventBusLogic={DecodeObject=function(_,p) return p end}
            _FacilityPresentationRuleCatalogLogic={GetNumber=function() return .15 end}
            _ExpeditionMaintenanceActionControllerLogic={ConfirmPromotionAction=function() return false end}
            _UtilLogic={NewGuid=function() return 'id' end}
            _GameRequestBridgeMarketLogic={RequestReleaseCharacter=function() requests=requests+1 end}
            g=_CharacterGrowthPresentationLogic
            for _,k in ipairs({'PortraitPanel','Avatar','NameText','LevelRoll','StatsPanel','Radar','GainText'}) do g[k]=entity() end
            function growth() return {characterId='a',previousLevel=4,level=5,
                previousStats={str=9,agi=8,int=7,vit=6,sense=5,luck=4},
                stats={str=11,agi=8,int=7,vit=6,sense=5,luck=4}} end
            f=_FacilityProgressPresentationLogic
            for _,k in ipairs({'Banner','Background','LevelRoll','FacilityName','EffectText'}) do f[k]=entity() end
            v={_T={},ScreenRoot=entity(),ScoutRevealSerial=1,ScoutRevealTimerId=0,
                PendingReleaseVersion=0,PendingCharacterAction='',SelectedCharacterId='a'}
            for _,k in ipairs({'ScoutRevealAvatarEntity','ScoutRevealOverlayEntity','ScoutRevealStatsEntity',
                'StatusText','ReleaseTitleText','ReleaseQuoteText','ReleaseConfirm','ReleaseConfirmButton','ReleaseCancelButton'}) do v[k]=entity() end
            v.Bridge={RequestLoadCached=function() end}
            r=_ExpeditionMaintenanceLifecycleSupportLogic;r.GetRegisteredView=function() return v end
            scout=_FacilityManagementLifecycleSupportLogic;scout.GetRegisteredView=function() return v end
        ''')

    def test_graph_uses_fixed_scale_and_settles_exactly(self):
        self.h.lua.execute('''
            g:Begin(growth());assert(drawn.str==9 and maximum==20)
            g:Draw(.6);assert(drawn.str>9 and drawn.str<11 and maximum==20)
            assert(g:FinishAnimation());assert(not g:FinishAnimation())
            assert(drawn.str==11 and g.LevelRoll:GetChildByName('Current').Text=='Lv.5')
            g:ShowSkills();assert(not g.StatsPanel.Enable and g.PortraitPanel.Enable)
        ''')

    def test_late_avatar_cannot_restore_closed_or_replaced_growth(self):
        self.h.lua.execute('''
            local p=growth();p.appearance={};g:Begin(p);local old=preload
            g:Clear();old(true);assert(applied==0 and not g.PortraitPanel.Enable)
            g:Begin(growth());old(true);assert(applied==0)
            _SkillChoiceUILogic.ScreenRoot.Enable=false;g:OnUpdate(.1);assert(g.Payload==nil)
        ''')

    def test_reduced_motion_and_missing_appearance_finish(self):
        self.h.lua.execute('''
            local p=growth();p.appearance={};g:Begin(p)
            g:OnUpdate(1);assert(g.Animating);g:OnUpdate(3);assert(not g.Animating)
            reduced=true;g:Begin(growth());g:OnUpdate(.01);assert(not g.Animating and drawn.str==11)
        ''')

    def test_facility_reel_and_exit_cleanup(self):
        self.h.lua.execute('''
            f:Show('clinic',3,4,{},{});assert(f.Running and f.Banner.Enable)
            f:Draw(.4);assert(f.LevelRoll:GetChildByName('Current').UITransformComponent.anchoredPosition.y>0)
            f:Draw(1);assert(f.LevelRoll:GetChildByName('Current').Text=='Lv.4')
            _FacilityManagementUILogic.ScreenRoot.Enable=false;f:OnUpdate(.1)
            assert(not f.Running and not f.Banner.Enable)
            f:Show('clinic',4,4,{},{});assert(not f.Running)
        ''')

    def test_recruit_readiness_failure_and_stale_callback(self):
        self.h.lua.execute('''
            scout:SupportPresentScoutReveal('default',{characterId='a',appearance={}},1,true)
            assert(not v.ScoutRevealAvatarEntity.Enable and not v.ScoutRevealStatsEntity.Enable)
            flush();assert(v.ScoutRevealAvatarEntity.Enable and v.ScoutRevealStatsEntity.Enable)
            v.ScoutRevealSerial=2
            scout:SupportPresentScoutReveal('default',{characterId='b'},2,false);flush()
            assert(not v.ScoutRevealAvatarEntity.Enable and v.ScoutRevealStatsEntity.Enable)
            scout:SupportPresentScoutReveal('default',{characterId='b',appearance={}},2,true)
            flush();assert(not v.ScoutRevealAvatarEntity.Enable and applied==1)
            v.ScoutRevealSerial=3;scout:SupportPresentScoutReveal('default',{appearance={}},3,true)
            v.ScoutRevealSerial=4;flush();assert(not v.ScoutRevealAvatarEntity.Enable)
        ''')

    def test_release_farewell_then_existing_receipt_without_second_grant(self):
        self.h.lua.execute('''
            v._T.releaseCharacterName='루나'
            r:SupportHandleCharacterActionResult('default','ReleaseCharacter',{ok=true,payloadJson={releasePayout=2500}})
            assert(v.PendingCharacterAction=='RELEASE_FAREWELL')
            assert(v.ReleaseQuoteText.Text=='루나는 새로운 여정을 떠났습니다.')
            assert(not v.ReleaseCancelButton.Enable)
            r:SupportConfirmRelease('default')
            assert(v.PendingCharacterAction=='RELEASE_PAYOUT' and v.ReleaseQuoteText.Text:find('2500',1,true))
            r:SupportConfirmRelease('default');r:SupportConfirmRelease('default')
            assert(requests==0 and not v.ReleaseConfirm.Enable and v._T.releaseReceipt==nil)
        ''')

    def test_upgrade_response_requires_matching_success_and_only_plays_once(self):
        self.h.lua.execute('''
            local view=_FacilityManagementUILogic
            view.StatusText=entity();view.OpenMode='ALL';view.PendingScoutClaimJobId=''
            view.RebuildCharacterIds=function() end;view.Render=function() end
            view.PendingUpgradeId='request';view.PendingUpgradeFacility='clinic'
            view.PendingUpgradeSnapshot={lifecycle={facilities={clinic=3}}}
            _UIPresentationEventBusLogic.DecodePresentationEnvelope=function(_,topic,action,p) return p end
            _FacilityClinicUILogic={OnResult=function() end,Text=function() end}
            local count=0;f.Show=function(_,facility,a,b) count=count+1;assert(a==3 and b==4) end
            local payload={lifecycle={facilities={clinic=4}}}
            local event={Topic='REQUEST_RESULT',Action='UpgradeLifecycleFacility',
                PayloadJson={clientActionId='other',ok=true,payloadJson=payload}}
            view:OnFacilityPresentationResult(event);assert(count==0 and view.PendingUpgradeId=='request')
            event.PayloadJson.clientActionId='request';view:OnFacilityPresentationResult(event)
            view:OnFacilityPresentationResult(event);assert(count==1 and view.PendingUpgradeId=='')
            view.PendingUpgradeId='failed';event.PayloadJson={clientActionId='failed',ok=false,code='COST'}
            view:OnFacilityPresentationResult(event);assert(count==1 and view.PendingUpgradeId=='')
        ''')


if __name__ == '__main__':
    unittest.main()
