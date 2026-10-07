"""Shared skill-card content and authored UI contracts; native input/layout APIs are ports."""
import json
import subprocess
import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import skill_choice_tooltip_hover_regression as learning

ROOT = Path(__file__).resolve().parents[4]


class SharedSkillTooltip(unittest.TestCase):
    def setUp(self):
        learning.SkillChoiceTooltipHover.setUp(self)
        self.h.load_class('ExpeditionMaintenancePresenterLogic', {'ShowSkillTooltip'})
        self.h.load_class('SkillChoiceUILogic', {'ShowRetirementTooltip'})
        self.lua.execute('''
            _PresentationCopyCatalogLogic.FormatLegacy=function(_,key,args)return key..':'..table.concat(args,',')end
        ''')

    def test_monster_headers_and_reference_effect_match_in_maintenance_and_retirement(self):
        self.lua.execute('''
            local common=_MonsterInfoTooltipPresenterLogic
            common:ShowSkill(tip,'monster-roll','')
            local title=tip.children.Title.TextGUIRendererComponent.Text
            local grade=tip.children.Grade.TextGUIRendererComponent.Text
            local kind=tip.children.Level.TextGUIRendererComponent.Text
            local body=tip.children.Description.TextGUIRendererComponent.Text
            _ExpeditionMaintenancePresenterLogic:ShowSkillTooltip({skillId='monster-roll',name='Roll',masteryLevel=6},tip)
            assert(tip.children.Title.TextGUIRendererComponent.Text==title)
            assert(tip.children.Grade.TextGUIRendererComponent.Text==grade)
            assert(tip.children.Level.TextGUIRendererComponent.Text==kind)
            assert(tip.children.Description.TextGUIRendererComponent.Text:sub(1,#body)==body)
            assert(tip.children.Description.TextGUIRendererComponent.Text:find(':6',1,true))
            view.Mode='RETIREMENT';view.RetirementCandidates={{skillId='monster-roll',name='Roll',source='GENERAL',legacyLevel=4,allowed=false,reason='blocked'}}
            view:ShowRetirementTooltip(1)
            assert(tip.children.Grade.TextGUIRendererComponent.Text==grade,'inheritance rank cannot replace actual skill grade')
            assert(tip.children.Level.TextGUIRendererComponent.Text==kind)
            local detail=tip.children.Description.TextGUIRendererComponent.Text
            assert(detail:sub(1,#body)==body and detail:find('blocked',1,true))
        ''')

    def test_inherited_unique_keeps_actual_stage_kind_and_restriction(self):
        self.lua.execute('''
            view.Mode='RETIREMENT';view.RetirementCandidates={{skillId='legacy-unique',name='',source='UNIQUE',legacyLevel=4,allowed=false,reason='busy'}}
            view:ShowRetirementTooltip(1)
            assert(tip.children.Grade.TextGUIRendererComponent.Text:find('legendary',1,true))
            assert(tip.children.Level.TextGUIRendererComponent.Text=='ui.monster_info.kind_active')
            assert(tip.children.Description.TextGUIRendererComponent.Text:find('unique level 4',1,true))
            assert(tip.children.Description.TextGUIRendererComponent.Text:find('busy',1,true))
        ''')

    def test_empty_locked_and_missing_entries_clear_old_card(self):
        self.lua.execute('''
            local common=_MonsterInfoTooltipPresenterLogic
            common:ShowSkill(tip,'monster-roll','')
            _ExpeditionMaintenancePresenterLogic:ShowSkillTooltip({skillId='',name='Empty',detail='Empty slot'},tip)
            assert(tip.Enable and not tip.children.Icon.Enable)
            assert(tip.children.Grade.TextGUIRendererComponent.Text=='' and tip.children.Level.TextGUIRendererComponent.Text=='')
            _ExpeditionMaintenancePresenterLogic:ShowSkillTooltip({skillId='monster-roll',locked=true,detail='Locked slot'},tip)
            assert(tip.children.Description.TextGUIRendererComponent.Text=='Locked slot' and not tip.children.Icon.Enable)
            common:ShowSkillEntry(tip,nil,'');assert(not tip.Enable)
        ''')

    def test_old_dto_uses_truthful_base_level_in_every_context(self):
        self.lua.execute('''
            local common=_MonsterInfoTooltipPresenterLogic
            common.SkillReferenceDescriptions={}
            common:ShowSkillEntry(tip,{skillId='monster-roll'},'READY')
            local body=tip.children.Description.TextGUIRendererComponent.Text
            assert(body:find('base',1,true) and body:find(':1',1,true) and not body:find(':10',1,true))
            assert(body:find('READY',1,true))
        ''')

    def test_six_authored_cards_share_visuals_and_keep_input_ownership(self):
        script = '''
        const assert=require('node:assert/strict');
        const {UIBuilder}=require('./.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');
        const {cards}=require('./tools/msw/builders/patch_shared_skill_tooltips.cjs');
        let expected;
        for(const [group,p] of cards){
          const b=UIBuilder.read('ui/'+group+'.ui');
          const S='MOD.Core.SpriteGUIRendererComponent',T='MOD.Core.TextGUIRendererComponent';
          const fields=['ImageRUID','Type','Color','Outline','OutlineWidth'];
          const style={};for(const n of ['', '/IconFrame','/IconFrame/Inset','/Icon','/Divider']){
            const s=b.getComponent(p+n,S);style[n]=Object.fromEntries(fields.filter(k=>n!='/Icon'||k!='ImageRUID').map(k=>[k,s[k]]));
          }
          for(const n of ['Title','Grade','Level','Description']){
            const t=b.getComponent(p+'/'+n,T),u=b.getComponent(p+'/'+n,'MOD.Core.UITransformComponent');
            style[n]=[t.Font,t.FontSize,t.FontColor,t.HorizontalAlignment,t.VerticalAlignment,t.IsRichText,u.RectSize,u.anchoredPosition,u.Pivot];
            assert.equal(b.getComponent(p+'/'+n,S).RaycastTarget,false);
          }
          if(expected)assert.deepEqual(style,expected,group);else expected=style;
          assert.equal(b.getComponent(p,S).RaycastTarget,group==='ExpeditionDispatchUI');
          if(group==='ExpeditionDispatchUI')assert.ok(b.hasComponent(p,'MOD.Core.UITouchReceiveComponent'));
        }
        console.log(JSON.stringify({count:cards.length}));
        '''
        result = subprocess.run(['node', '-e', script], cwd=ROOT, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(json.loads(result.stdout.strip().splitlines()[-1])['count'], 6)

    def test_hub_and_dungeon_theme_rows_cannot_override_skill_cards(self):
        self.h.load_class('HubThemeLogic', {'ApplyShared', 'IsSharedSkillTooltipPath'})
        self.lua.execute('''
            local theme=_HubThemeLogic
            Color=function(r,g,b,a)return {r=r,g=g,b=b,a=a}end
            _SlicedButtonPresentationLogic={RestoreAll=function()end,InstallSharedGroups=function()end}
            _NoticePopupLogic={RefreshLayout=function()end}
            local title=tip.children.Title
            title.TextGUIRendererComponent.FontSize=28
            local ordinary={Enable=true,TextGUIRendererComponent={FontSize=20}}
            local path='/ui/SkillChoiceUI/ScreenRoot/SkillTooltip/Title'
            nodes[path]=title;nodes['/ui/SkillChoiceUI/ScreenRoot/Window/Title']=ordinary
            local style={t={font='Default',size=99,color={r=1,g=0,b=0,a=1}}}
            theme.Groups={{name='SkillChoiceUI',rows={{p=path,old=style,hub=style},
                {p='/ui/SkillChoiceUI/ScreenRoot/Window/Title',old=style,hub=style}}}}
            for _,dungeon in ipairs({false,true})do
                theme.DungeonContext=dungeon;theme:ApplyShared()
                assert(title.TextGUIRendererComponent.FontSize==28,'stale theme catalogs cannot change the shared card')
                assert(ordinary.TextGUIRendererComponent.FontSize==99,'other controls still receive their screen theme')
            end
            assert(not theme:IsSharedSkillTooltipPath('/ui/SkillChoiceUI/ScreenRoot/Window/Title'))
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
