"""Reuse the authored level-up panel/radar for confirmed awakening responses; host UI ports only."""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness, lower_compound_assignments, lower_continue


class AwakeningGrowthPresentation(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('UIRequestWaitLogic')
        self.lua = self.h.lua
        for name, methods in (
            ('CharacterGrowthPresentationLogic', None),
            ('ExpeditionMaintenanceActionControllerLogic', {'ShowAwakeningResult'}),
            ('PostSettlementGrowthQueueLogic', {'FormatStatDifference'}),
            ('SkillChoiceUILogic', {'OpenLevelUpSummary', 'RenderLevelUpSummaryMode', 'Close'}),
            ('ExpeditionMaintenanceUILogic', {'TrackMaintenanceMutation', 'AcceptMaintenanceMutation'})):
            self.h.load_class(name, methods)
        path = ROOT / 'RootDesk/MyDesk/Expedition/UI/ExpeditionMaintenanceUILogic.mlua'
        body = re.search(r'\thandler OnMaintenanceRequestResult\([^\n]+\)\n(.*?)^\tend',
            path.read_text(encoding='utf-8'), re.M | re.S).group(1)
        self.lua.globals()._ExpeditionMaintenanceUILogic.OnMaintenanceRequestResult = self.lua.eval(
            'function(self,event)\n' + lower_continue(lower_compound_assignments(body)) + '\nend')
        self.lua.execute('''
            function Vector2(x,y)return {x=x,y=y}end
            function entity()
                local e={Enable=true,UITransformComponent={},children={}}
                e.Entity=e;e.TextGUIRendererComponent=e
                function e:GetChildByName(name)
                    self.children[name]=self.children[name] or entity();return self.children[name]
                end
                return e
            end
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
            _ClientDisplaySettingsLogic={StatLabel=function(_,key)return key end,IsReducedMotion=function()return false end}
            _ExpeditionMaintenancePresenterLogic={RenderRadarSurface=function(_,radar,stats,scale)
                drawn=stats;maximum=scale end}
            _ExpeditionMaintenanceRosterPolicyLogic={CharacterDisplayName=function(_,ch)return ch.name end}
            _UIPresentationEventBusLogic={DecodeObject=function(_,raw)return _HttpService:JSONDecode(raw)end,
                DecodePresentationEnvelope=function(_,topic,action,value)return value end}
            _UIScreenStateLogic={Navigate=function(_,action,payload)table.insert(routes,{action=action,payload=payload})end}
            routes={};summaryConfirmations=0;reloads=0
            _PostSettlementGrowthQueueLogic.OnSummaryConfirmed=function()summaryConfirmations=summaryConfirmations+1 end
            g=_CharacterGrowthPresentationLogic
            for _,key in ipairs({'PortraitPanel','Avatar','NameText','LevelRoll','StatsPanel','Radar','GainText'})do g[key]=entity()end
            s=_SkillChoiceUILogic
            for _,key in ipairs({'ScreenRoot','TitleText','GuideText','SelectedText','StatusText',
                'GeneralButton','InheritedButton','RejectButton'})do s[key]=entity()end
            s.InvalidatePendingRequest=function()end;s.CloseSkillConfirmPopup=function()end
            s.HideRetirementTooltip=function()end;s.HideLearningSkillTooltip=function()end
            s.GetSlotButtons=function()return {}end
            s.ConfigureGrowthLayout=function(self,on)self.GrowthLayout=on end
            s.Render=function(self)self:RenderLevelUpSummaryMode()end
            view=_ExpeditionMaintenanceUILogic
            view.ScreenRoot=entity();view.StatusText=entity()
            view.Bridge={RequestLoadCached=function()reloads=reloads+1 end}
            visit='same';view.MaintenanceMutationContextStamp=function()return visit end
            view.HandleChildSkillMutationResult=function()return false end
            _ExpeditionMaintenanceLifecycleSupportLogic={SupportHandleCharacterActionResult=function()return false end}
            _RandomConsumablePresentationLogic={NotifyFailure=function()return false end}
            response={characters={{characterId='C1',name='member',level=50}},
                awakeningResult={characterId='C1',previousStats={str=20,agi=13,int=15,vit=14,sense=10,luck=7},
                    stats={str=21,agi=13,int=15,vit=14,sense=10,luck=7},gainedStat='str'}}
            function deliver(id,ok,payload)
                view:OnMaintenanceRequestResult({Topic='REQUEST_RESULT',Action='UseAwakeningStone',
                    PayloadJson={clientActionId=id,ok=ok,code=ok and 'OK' or 'SAVE_FAILED',
                        payloadJson=ok and _HttpService:JSONEncode(payload) or ''}})
            end
        ''')

    def test_confirmed_use_routes_to_existing_panel_and_animates_only_the_gained_axis(self):
        self.lua.execute('''
            view:TrackMaintenanceMutation('UseAwakeningStone','one');deliver('one',true,response)
            assert(#routes==1 and routes[1].action=='OPEN_LEVEL_UP_SUMMARY' and reloads==0)
            local payload=_HttpService:JSONDecode(routes[1].payload)
            assert(payload.level==50 and payload.previousLevel==50 and not payload.hasSkillChoice)
            s:OpenLevelUpSummary(payload)
            assert(s.ScreenRoot.Enable and s.GrowthLayout and g.PortraitPanel.Enable and g.StatsPanel.Enable)
            assert(s.TitleText.Text=='ui.character.growth.awakening_title' and drawn.str==20 and maximum==30)
            g:Draw(0.6)
            assert(drawn.str>20 and drawn.str<21 and drawn.agi==13 and maximum==30)
            g:FinishAnimation()
            assert(drawn.str==21 and drawn.agi==13 and g.LevelRoll:GetChildByName('Current').Text=='Lv.50')
            assert(g.Radar:GetChildByName('Axis1').Text:find('+1',1,true))
        ''')

    def test_failure_duplicate_stale_visit_and_replayed_receipt_do_not_reopen_animation(self):
        self.lua.execute('''
            view:TrackMaintenanceMutation('UseAwakeningStone','failed');deliver('failed',false,response)
            assert(#routes==0)
            view:TrackMaintenanceMutation('UseAwakeningStone','one');deliver('one',true,response)
            deliver('one',true,response);assert(#routes==1)
            view:TrackMaintenanceMutation('UseAwakeningStone','stale');visit='another-member'
            deliver('stale',true,response);assert(#routes==1)
            view:TrackMaintenanceMutation('UseAwakeningStone','replay')
            deliver('replay',true,{characters=response.characters})
            assert(#routes==1 and reloads==1)
        ''')

    def test_awakening_confirm_finishes_animation_then_returns_without_advancing_growth_queue(self):
        self.lua.execute('''
            assert(_ExpeditionMaintenanceActionControllerLogic:ShowAwakeningResult(_HttpService:JSONEncode(response)))
            s:OpenLevelUpSummary(_HttpService:JSONDecode(routes[1].payload));routes={}
            s:Close();assert(not g.Animating and #routes==0 and summaryConfirmations==0)
            s.GrowthInputGuard=0;s:Close()
            assert(not s.ScreenRoot.Enable and g.Payload==nil and #routes==1)
            assert(routes[1].action=='RETURN_SKILL_PARENT' and routes[1].payload=='AWAKENING')
            assert(summaryConfirmations==0)
        ''')

    def test_regular_levelup_still_has_its_title_level_animation_and_growth_queue(self):
        self.lua.execute('''
            local payload={characterId='C1',displayName='member',previousLevel=49,level=50,
                previousStats=response.awakeningResult.previousStats,stats=response.awakeningResult.stats}
            s:OpenLevelUpSummary(payload)
            assert(s.ParentReturnMode=='LEVEL_UP_SUMMARY' and s.TitleText.Text=='ui.growthqueue.001')
            assert(g.LevelRoll:GetChildByName('Current').Text=='Lv.49')
            g:FinishAnimation();s.GrowthInputGuard=0;s:Close()
            assert(summaryConfirmations==1 and #routes==0)
        ''')


class InstructorBonusLevelUpText(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('PostSettlementGrowthQueueLogic',
            {'FormatStatDifference', 'InstructorBonusStat', 'FormatLevelUpGain'})
        self.h.lua.execute('''
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end,
                FormatLegacy=function(_,text,args)return text..'|'..table.concat(args,',')end}
            _ClientDisplaySettingsLogic={StatLabel=function(_,key)return key:upper() end}
            q=_PostSettlementGrowthQueueLogic
            before={str=10,agi=10,int=10,vit=10,sense=10,luck=10}
        ''')

    def test_instructor_point_is_called_out_separately_from_regular_gains(self):
        self.h.lua.execute('''
            local after={str=12,agi=10,int=10,vit=10,sense=10,luck=11}
            local stat=q:InstructorBonusStat({instructorBonus=true,gainedStats={'str','luck','str'}})
            assert(stat=='str')
            local text=q:FormatLevelUpGain(before,after,stat)
            assert(text=='STR +1  ·  LUCK +1  ·  <color=#167C63>ui.growthqueue.instructor_bonus|STR</color>',text)
        ''')

    def test_bonus_only_and_no_bonus_keep_existing_copy(self):
        self.h.lua.execute('''
            local text=q:FormatLevelUpGain(before,{str=10,agi=10,int=10,vit=11,sense=10,luck=10},'vit')
            assert(text=='<color=#167C63>ui.growthqueue.instructor_bonus|VIT</color>',text)
            assert(q:InstructorBonusStat({instructorBonus=false,gainedStats={'str'}})=='')
            assert(q:InstructorBonusStat({instructorBonus=true,gainedStats={'bogus'}})=='')
            assert(q:InstructorBonusStat(nil)=='')
            assert(q:FormatLevelUpGain(before,{str=11,agi=10,int=10,vit=10,sense=10,luck=10},'')=='STR +1')
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
