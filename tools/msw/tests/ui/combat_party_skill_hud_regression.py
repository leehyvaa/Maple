"""Authored replay HUD methods and builder structure; native ports are not Maker proof."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/tests'))
from native_localization_test_support import install_native_localization
import combat_status_icon_regression as status_icons


class PartySkillHud(unittest.TestCase):
    def setUp(self):
        status_icons.StatusIcons.setUp(self)
        install_native_localization(self.h)
        self.h.load_class('MonsterInfoTooltipPresenterLogic', only={'PaintCooldown'})
        self.lua = self.h.lua
        self.lua.execute('''
            ImageType.Filled=3;FillMethodType={Radial360=3}
            ButtonClickEvent='click'
            nodes={['']=entity(),['/PartySkills']=entity(),['/PartySkills/NextPage']=entity(),['/Tooltip']=entity()}
            nodes['/PartySkills'].children.NextPage=nodes['/PartySkills/NextPage']
            function p:Find(path) return nodes[path] end
            function p:Panel() end
            function p:CanInspect() return self.Active end
            _ExpeditionPresentationUILogic={PlayClick=function() end}
            _CombatReplayDirectorLogic={Speed=1,CursorTick=0}
            _ExpeditionPresentationRuleCatalogLogic={IsReplaySpeedSupported=function() return true end}
            _MonsterInfoTooltipPresenterLogic.Apply=function(_,panel,icon,name,kind,state,body)
                tooltip={icon=icon,name=name,kind=kind,state=state,body=body}
            end
            _MonsterInfoTooltipPresenterLogic.Show=function(_,panel) panel.Enable=true end
            p:Begin({stepSeconds=.05})
            function party(id,skills,effects)
                local record={team='PARTY',displayName='대원 '..id,dead=false,hpText=entity(),entity=entity()}
                p:Spawn({unitId=id,inspection={skills=skills or {},effects=effects or {},stats={}}},record)
                return record
            end
            function row(index) return nodes['/PartySkills']:GetChildByName('Member'..index) end
            function skillSlot(index) return row(index):GetChildByName('Skill1') end
            activeId='skill_monster_mon_evil_eye'
            passiveId='unique_v2_venom_s3'
        ''')

    def test_skill_cooldown_tracks_replay_ticks_projection_replacement_and_death(self):
        self.lua.execute('''
            actor=party('one',{{skillId=activeId,readyTick=100,durationTicks=100}})
            local slot=skillSlot(1)
            assert(slot.Enable and slot:GetChildByName('Icon').SpriteGUIRendererComponent.ImageRUID==skillRows[activeId].iconRuid)
            assert(slot:GetChildByName('CooldownText').TextGUIRendererComponent.Text=='5')
            _CombatReplayDirectorLogic.CursorTick=60;p:Update(.1,2)
            assert(slot:GetChildByName('Cooldown').SpriteGUIRendererComponent.FillAmount==.4)
            assert(slot:GetChildByName('CooldownText').TextGUIRendererComponent.Text=='2')
            p:Update(0,0)
            assert(slot:GetChildByName('CooldownText').TextGUIRendererComponent.Text=='2','pause keeps the replay deadline')
            p:Apply({type='INSPECTION',tick=60,unitId='one',inspection={skills={{skillId=activeId,readyTick=70,durationTicks=50}},effects={}}})
            assert(slot:GetChildByName('Cooldown').SpriteGUIRendererComponent.FillAmount==.2,'refund replaces deadline and duration')
            _CombatReplayDirectorLogic.CursorTick=70;p:Update(.1,1)
            assert(not slot:GetChildByName('Cooldown').Enable and slot:GetChildByName('CooldownText').TextGUIRendererComponent.Text=='')
            p:Apply({type='INSPECTION',tick=70,unitId='one',inspection={skills={{skillId=activeId,readyTick=170,durationTicks=100}},effects={}}})
            actor.dead=true;p:Refresh()
            assert(not slot:GetChildByName('Cooldown').Enable)
            assert(row(1):GetChildByName('Name').TextGUIRendererComponent.Text:find('사망'))
        ''')

    def test_hover_mobile_information_and_empty_slot_reuse(self):
        self.lua.execute('''
            actor=party('one',{{skillId=activeId,readyTick=100,durationTicks=100}})
            local slot=skillSlot(1)
            slot.events.enter({})
            assert(nodes['/Tooltip'].Enable and tooltip.name==skillRows[activeId].name)
            assert(tooltip.body==skillRows[activeId].description and tooltip.state:find('5'))
            assert(tooltip.kind:find('5s'),'actual total cooldown appears with skill kind')
            slot.events.exit({});assert(not nodes['/Tooltip'].Enable)
            slot.events.up({TouchId=1});assert(nodes['/Tooltip'].Enable)
            actor.dead=true;p:Refresh();assert(tooltip.state=='사망')
            actor.dead=false
            p:Apply({type='INSPECTION',tick=0,unitId='one',inspection={skills={},effects={}}})
            assert(not slot.Enable and not nodes['/Tooltip'].Enable)
            assert(p.Slots[slot.Id].skill==nil,'empty recycled slot must lose its old tooltip identity')
        ''')

    def test_shared_battle_pages_are_stable_and_stop_releases_handlers(self):
        self.lua.execute('''
            for i=1,7 do party(tostring(i),{{skillId=activeId,readyTick=0,durationTicks=100}}) end
            assert(#p.PartyOrder==7 and row(1):GetChildByName('Name').TextGUIRendererComponent.Text=='대원 1')
            party('1');assert(#p.PartyOrder==7,'duplicate spawn does not duplicate HUD row')
            local nextPage=nodes['/PartySkills/NextPage']
            assert(nextPage.Enable and nextPage.TextGUIRendererComponent.Text=='1 / 3 >')
            nextPage.events.click({})
            assert(p.PartyPage==2 and row(1):GetChildByName('Name').TextGUIRendererComponent.Text=='대원 4')
            skillSlot(1).events.enter({});assert(nodes['/Tooltip'].Enable)
            nextPage.events.click({})
            assert(p.PartyPage==3 and row(1):GetChildByName('Name').TextGUIRendererComponent.Text=='대원 7')
            assert(not row(2).Enable and not row(3).Enable and not nodes['/Tooltip'].Enable)
            assert(nodes['/PartySkills'].UITransformComponent.RectSize.y==256)
            nextPage.events.click({});assert(p.PartyPage==1)
            p:Stop()
            assert(next(nextPage.events)==nil and next(skillSlot(1).events)==nil)
            assert(#p.PartyOrder==0 and p.PartyPage==1 and not nodes[''].Enable)
            p:Begin({});p:Refresh();assert(not nodes['/PartySkills'].Enable)
        ''')

    def test_equipped_unique_passive_retains_exact_stage_icon_and_description(self):
        self.h.load_class('UniqueSkillEvolutionCatalogLogic', only={'Describe'})
        rule = dict(self.stages['unique_v2_venom_s3'])
        rule['parameters'] = json.loads(rule['parametersJson'])
        self.lua.globals().passiveRule = self.lua.table_from(rule, recursive=True)
        self.lua.execute('''
            function _UniqueSkillEvolutionCatalogLogic:Get(id) if id==passiveId then return passiveRule end end
            party('one',{{skillId=passiveId,readyTick=0,durationTicks=0}})
            local slot=skillSlot(1)
            slot.events.enter({})
            assert(tooltip.icon==passiveRule.iconRuid and tooltip.name==passiveRule.name)
            assert(tooltip.body:find('쇠약독') and tooltip.body:find('6'),'exact stage and normalized parameters reach description')
            assert(not tooltip.body:find('{') and tooltip.state=='패시브 스킬')
            assert(not slot:GetChildByName('Cooldown').Enable)
        ''')

    def test_selected_enemy_temporarily_owns_right_panel_then_restores_boss(self):
        self.lua.execute('''
            nodes['/Boss']=entity();nodes['/Selected']=entity();nodes['/Selected/Action']=entity()
            function p:Panel(name,id) nodes['/'..name].Enable=self.Records[id]~=nil end
            p:Begin({})
            local function enemy(id,boss)
                p:Spawn({unitId=id,inspection={skills={},effects={}}},
                    {team='MONSTER',boss=boss,dead=false,entity=entity(),hpText=entity()})
            end
            enemy('boss',true);enemy('monster',false)
            assert(nodes['/Boss'].Enable and not nodes['/Selected'].Enable)
            p:Select('monster')
            assert(p.BossId=='boss' and nodes['/Selected'].Enable and not nodes['/Boss'].Enable)
            nodes['/Selected/Action'].events.click({})
            assert(p.SelectedId=='' and nodes['/Boss'].Enable and not nodes['/Selected'].Enable)
        ''')

    def test_allied_effects_move_to_hud_and_old_projection_has_explicit_missing_state(self):
        self.lua.execute('''
            local effects={}
            for i=1,6 do effects[i]={key=tostring(i),skillId='POISON',sourceId='one',kind='DEBUFF',count=3,cap=5,expireTick=20,values={}} end
            actor=party('one',{},effects)
            assert(not actor.hpText:GetChildByName('InspectionStrip').Enable)
            local strip=row(1):GetChildByName('Effects')
            assert(strip.Enable and strip:GetChildByName('Slot1'):GetChildByName('Count').TextGUIRendererComponent.Text=='3')
            assert(strip:GetChildByName('Slot5'):GetChildByName('Count').TextGUIRendererComponent.Text=='+2')
            p.Tick=20;p:Refresh();assert(not strip.Enable)
            p.Records.one.data=nil;p:Refresh()
            assert(row(1):GetChildByName('Missing').Enable and not skillSlot(1).Enable)
            p.Records.one.data={skills={},effects={}};p:Refresh()
            assert(not row(1):GetChildByName('Missing').Enable)
        ''')

    def test_builder_fixed_hud_and_enemy_only_overhead_structure(self):
        script = '''
            const assert=require('node:assert/strict');
            const {UIBuilder}=require('./tools/msw/builders/lib/project_ui_builder.cjs');
            const b=UIBuilder.read('ui/ExpeditionPresentationUI.ui');
            const board='SafeArea/NodeScreen/BattlePanel/PlacementBoardRoot/BoardFrame';
            const root=board+'/Inspection',hud=root+'/PartySkills';
            const transform=p=>b.getComponent(p,'MOD.Core.UITransformComponent');
            assert.equal(transform(hud).AnchorsMin.x,0);assert.equal(transform(hud).AnchorsMin.y,1);
            assert.equal(transform(hud).RectSize.x,480);
            assert.equal(transform(root+'/Boss').AnchorsMin.x,1);
            assert.equal(transform(root+'/Selected').AnchorsMin.x,1);
            for(let i=1;i<=3;i++) for(let j=1;j<=6;j++) {
                const slot=hud+'/Member'+i+'/Skill'+j;
                assert.equal(transform(slot).RectSize.x,64);
                assert.ok(b.find(slot+'/Cooldown'));assert.ok(b.find(slot+'/CooldownText'));
                assert.equal(b.find(slot+'/Count'),null);
            }
            const next=transform(hud+'/NextPage');assert.ok(next.RectSize.x>=88 && next.RectSize.y>=88);
            assert.equal(b.find(board+'/GridSurface/PartyHPTemplate/InspectionStrip'),null);
            assert.ok(b.listEntities().some(e=>JSON.stringify(e).includes('MonsterHPTemplate/InspectionStrip')));
            console.log(JSON.stringify({passed:true}));
        '''
        result = subprocess.run(['node', '-e', script], cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(result.returncode, 0, result.stdout[-1500:] + result.stderr[-1500:])
        self.assertTrue(json.loads(result.stdout.strip().splitlines()[-1])['passed'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
