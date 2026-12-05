"""Exercise learning-icon hover with authored mLua; native UI/event APIs are ports."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class SkillChoiceTooltipHover(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class('SkillChoiceUILogic', {
            'BindLearningSkillTooltips', 'UnbindLearningSkillTooltips',
            'ShowLearningSkillTooltip', 'HideLearningSkillTooltip', 'Close', 'ResetSession'})
        self.h.load_class('MonsterInfoTooltipPresenterLogic', {
            'ShowSkillEntry', 'ShowSkill', 'BaseSkillDescription', 'Apply', 'Show', 'Hide', 'GradeLine', 'SkillIconRuid'})
        # Tooltip icons are fitted by the shared item-icon profile since c88beb9d.
        self.h.load_class('ItemIconFitLogic')
        self.lua.execute('''
        UITouchEnterEvent,UITouchExitEvent,ButtonClickEvent='ENTER','EXIT','CLICK'
        DataRef=function(id)return {DataId=id}end
        Vector2=function(x,y)return {x=x,y=y}end
        local function entity()
            local e={Enable=true,events={},children={},UITransformComponent={},
                SpriteGUIRendererComponent={},TextGUIRendererComponent={Text=''}}
            function e:GetChildByName(name)return self.children[name]end
            function e:ConnectEvent(kind,callback)self.events[kind]=callback;return callback end
            function e:DisconnectEvent(kind,callback)
                assert(self.events[kind]==callback,'disconnecting a different handler')
                self.events[kind]=nil;disconnected=disconnected+1
            end
            return e
        end
        disconnected=0;submits={};nodes={};view=_SkillChoiceUILogic
        view.ScreenRoot=entity();view.SkillConfirmPopup=entity();view.SkillConfirmPopup.Enable=false
        view.Mode='SKILL';view.UnlockedSlotCount=2;view.SelectedSkillId='monster-roll'
        view.CharacterSkillSlots={slot1='monster-roll'};view.CharacterSkillMastery={}
        view.SkillRules={skillStoneOptions={}};view._T.inheritedSkillLevel=4
        local base='/ui/SkillChoiceUI/ScreenRoot/'
        nodes[base..'Window/Body/NewSkillCard/Icon']=entity()
        buttons={}
        for i=1,5 do
            local e=entity();local button={Enable=false,Entity=e};buttons[i]=button
            e.children.SkillIcon=entity()
            nodes[base..'Window/Body/Slot'..i..'Button/SkillIcon']=e.children.SkillIcon
        end
        tip=entity();tip.Enable=false;nodes[base..'SkillTooltip']=tip
        for _,name in ipairs({'Icon','Title','Grade','Level','Description'})do tip.children[name]=entity()end
        _EntityService={GetEntityByPath=function(_,path)return nodes[path]end}
        view.GetSlotButtons=function()return buttons end
        view.Submit=function(_,slot)table.insert(submits,slot)end
        view.HideRetirementTooltip=function()end
        view.CloseSkillConfirmPopup=function()view.SkillConfirmPopup.Enable=false end
        view.InvalidatePendingRequest=function()end
        view.ConfigureGrowthLayout=function()end
        _CharacterGrowthPresentationLogic={Clear=function()end}
        _UIScreenStateLogic={Navigate=function(_,action,payload)lastRoute=action end}
        _SkillStoneIconPresentationLogic={Clear=function()end}
        _UILogic={SetSiblingIndex=function()end}
        _InputService={GetCursorPosition=function()return {}end}
        _MonsterInfoTooltipPresenterLogic.Layout=function()end
        _MonsterInfoTooltipPresenterLogic.Position=function()end
        _MonsterInfoTooltipPresenterLogic.SkillReferenceDescriptions={['monster-roll']={
            description='Attack 89.37%; push and roll.',cooldownSec=7.4,level=10}}
        _MonsterSkillCatalogLogic={Get=function(_,id)
            if id=='monster-roll' then return {id=id,name='Roll',kind='ACTIVE',grade='COMMON',description='base'}end
        end}
        _UniqueSkillEvolutionCatalogLogic={GetOwned=function(self,...) return self:Get(...) end,Get=function(_,id,level)
            if id=='legacy-unique' or string.match(id,'^unique_stage_') then
                local n=tonumber(string.match(id,'_(%d)$')) or level
                return {stageSkillId='unique_stage_'..n,activationMode=n==1 and 'PASSIVE' or 'ACTIVE'}
            end
        end}
        _SkillRulePresentationLogic={ProjectedSkillId=function(_,rules,id)return id end}
        _PresentationAssetCatalogLogic={GetSkillVisual=function(_,id)return {iconRuid=id..'-icon'}end,
            GetSkillDisplayName=function(_,id)return id end}
        _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
        _SkillDescriptionPresenterLogic={Num=function(_,n)return tostring(n)end,
            Fill=function(_,key,value)return key..':'..value end,
            ColorizeName=function(_,name)return name end,
            BuildDescription=function(_,rule,level)return 'unique level '..level end}
        function icon(source)
            if source=='NEW' then return nodes[base..'Window/Body/NewSkillCard/Icon']end
            return buttons[tonumber(string.match(source,'%d'))].Entity.children.SkillIcon
        end
        view:BindLearningSkillTooltips()
        ''')

    def test_new_skill_uses_the_same_monster_tooltip_description_and_cooldown(self):
        self.lua.execute('''
        icon('NEW').events.ENTER()
        assert(tip.Enable and tip.children.Title.TextGUIRendererComponent.Text=='Roll')
        assert(tip.children.Grade.TextGUIRendererComponent.Text:find('common'))
        assert(tip.children.Level.TextGUIRendererComponent.Text=='ui.monster_info.kind_active')
        local body=tip.children.Description.TextGUIRendererComponent.Text
        assert(body:find('89.37',1,true) and body:find('7.4',1,true) and body:find(':10',1,true))
        local art=tip.children.Icon.SpriteGUIRendererComponent
        assert(tip.children.Icon.Enable and art.ImageRUID.DataId=='monster-roll-icon')
        assert(art.LocalScale.x==1 and art.LocalScale.y==1,'unprofiled skill art keeps its authored scale')
        icon('NEW').events.EXIT();assert(not tip.Enable)
        ''')

    def test_equipped_unique_uses_its_own_stage_not_the_new_inherited_stage(self):
        self.lua.execute('''
        view.InheritedSkillId='legacy-unique';view.SelectedSkillId='legacy-unique'
        view.CharacterSkillSlots.slot1='legacy-unique'
        view.CharacterSkillMastery.slot1={inheritedLevel=1}
        icon('slot1').events.ENTER()
        assert(tip.children.Title.TextGUIRendererComponent.Text=='unique_stage_1')
        assert(tip.children.Level.TextGUIRendererComponent.Text=='ui.monster_info.kind_passive')
        assert(tip.children.Description.TextGUIRendererComponent.Text=='unique level 1')
        icon('NEW').events.ENTER()
        assert(tip.children.Title.TextGUIRendererComponent.Text=='unique_stage_4')
        assert(tip.children.Description.TextGUIRendererComponent.Text=='unique level 4')
        ''')

    def test_late_exit_does_not_hide_another_icon_and_empty_locked_slots_do_not_show(self):
        self.lua.execute('''
        icon('NEW').events.ENTER();icon('slot1').events.ENTER()
        icon('NEW').events.EXIT();assert(tip.Enable)
        icon('slot1').events.EXIT();assert(not tip.Enable)
        icon('slot2').events.ENTER();assert(not tip.Enable)
        view.CharacterSkillSlots.slot3='monster-roll'
        icon('slot3').events.ENTER();assert(not tip.Enable)
        view.Mode='RETIREMENT';icon('NEW').events.ENTER();assert(not tip.Enable)
        view.Mode='SKILL';view.SkillConfirmPopup.Enable=true
        icon('NEW').events.ENTER();assert(not tip.Enable)
        ''')

    def test_disabled_parent_keeps_hover_without_allowing_a_slot_submission(self):
        self.lua.execute('''
        icon('slot1').events.ENTER();assert(tip.Enable)
        icon('slot1').events.CLICK();assert(#submits==0)
        buttons[1].Enable=true;icon('slot1').events.CLICK()
        assert(#submits==1 and submits[1]=='slot1')
        view.Mode='RETIREMENT';icon('slot1').events.CLICK();assert(#submits==1)
        view.Mode='SKILL';view.ScreenRoot.Enable=false;icon('slot1').events.CLICK();assert(#submits==1)
        ''')

    def test_close_reset_and_rebind_hide_and_release_owned_hover(self):
        self.lua.execute('''
        icon('NEW').events.ENTER();view:ResetSession();assert(not tip.Enable)
        icon('NEW').events.ENTER();view:Close()
        assert(not tip.Enable and not view.ScreenRoot.Enable and lastRoute=='RETURN_SKILL_PARENT')
        view.ScreenRoot.Enable=true;view:BindLearningSkillTooltips()
        assert(disconnected==17 and #view.LearningTooltipHandlers==17)
        icon('NEW').events.ENTER();view:UnbindLearningSkillTooltips()
        assert(disconnected==34 and #view.LearningTooltipHandlers==0 and not tip.Enable)
        ''')

    def test_authored_icons_receive_hover_and_preserve_existing_geometry(self):
        result = subprocess.run(['node', '-e', '''
        const {UIBuilder}=require('./.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');
        const b=UIBuilder.read('ui/SkillChoiceUI.ui');
        const paths=['ScreenRoot/Window/Body/NewSkillCard/Icon',...Array.from({length:5},(_,i)=>`ScreenRoot/Window/Body/Slot${i+1}Button/SkillIcon`)];
        console.log(JSON.stringify(paths.map(p=>({path:p,
          touch:b.hasComponent(p,'MOD.Core.UITouchReceiveComponent'),
          click:b.hasComponent(p,'MOD.Core.ButtonComponent'),
          sprite:b.getComponent(p,'MOD.Core.SpriteGUIRendererComponent'),
          transform:b.getComponent(p,'MOD.Core.UITransformComponent')}))));
        '''], cwd=ROOT, check=True, text=True, capture_output=True)
        rows = json.loads(result.stdout.strip().splitlines()[-1])
        self.assertEqual(len(rows), 6)
        for row in rows:
            self.assertTrue(row['touch'] and row['sprite']['RaycastTarget'])
            self.assertEqual(row['sprite']['Type'], 0)
            if row['path'].endswith('/SkillIcon'):
                self.assertTrue(row['click'])
                self.assertEqual(row['transform']['RectSize'], {'x': 58, 'y': 58})
            else:
                self.assertEqual(row['transform']['RectSize'], {'x': 108, 'y': 108})


class SkillChoiceSubmitHidden(unittest.TestCase):
    """2026-10-11: after the ask and slot steps the level-up window no longer lingers while the server confirms."""

    def test_window_hides_while_confirming_and_returns_on_retry(self):
        h = create_harness()
        h.load_class('SkillChoiceUILogic', {'ApplySubmittingVisibility'})
        h.lua.execute('''
            Color=function(r,g,b,a)return {r=r,g=g,b=b,a=a}end
            isvalid=function(v)return v~=nil end
            local logs={};log=function(m)table.insert(logs,m)end
            local window={Enable=true}
            local dim={Enable=true,SpriteGUIRendererComponent={Color=Color(0,0,0,0.6)}}
            local view=_SkillChoiceUILogic
            view.ScreenRoot={Enable=true,GetChildByName=function(_,name)return ({Window=window,Dim=dim})[name]end}
            view.Mode='SKILL';view.PendingOperation='ResolveSkillChoice';view.PendingRequestId='req-1'
            view.PendingRetryReady=false
            view:ApplySubmittingVisibility()
            assert(not window.Enable and dim.Enable and dim.SpriteGUIRendererComponent.Color.a==0,
                'the confirming window must hide while the dim keeps blocking input')
            assert(view.ScreenRoot.Enable,'the result handler needs the screen root enabled')
            view:ApplySubmittingVisibility()
            assert(not window.Enable and #logs==1,'a repeated render must not re-capture the hidden alpha')
            view.PendingRetryReady=true
            view:ApplySubmittingVisibility()
            assert(window.Enable and dim.SpriteGUIRendererComponent.Color.a==0.6 and #logs==2)
            -- Other operations (decline, retirement) never hide the window.
            for _,state in ipairs({{Mode='RETIREMENT',op='ResolveSkillChoice'},{Mode='SKILL',op='DeclineSkillChoice'},
                    {Mode='SKILL',op='ResolveSkillChoice',id=''}}) do
                view.Mode=state.Mode;view.PendingOperation=state.op;view.PendingRequestId=state.id or 'req-2'
                view.PendingRetryReady=false
                view:ApplySubmittingVisibility()
                assert(window.Enable,state.Mode .. state.op)
            end
            -- A theme pass that repainted the dim while hidden keeps its own alpha on restore.
            view.Mode='SKILL';view.PendingOperation='ResolveSkillChoice';view.PendingRequestId='req-3'
            view:ApplySubmittingVisibility()
            dim.SpriteGUIRendererComponent.Color=Color(0,0,0,0.75)
            view.PendingRequestId=''
            view:ApplySubmittingVisibility()
            assert(window.Enable and dim.SpriteGUIRendererComponent.Color.a==0.75)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
