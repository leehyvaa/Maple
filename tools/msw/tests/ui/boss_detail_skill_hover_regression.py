"""In-dungeon boss detail panel: left-aligned skill icons and the shared skill tooltip on icon hover.

2026-10-11: the 3x2 icon grid was centered (58px right of the text) and hovering an icon showed nothing,
because the 88px TouchArea (topmost raycast graphic over the 56px slot) took the pointer while only the
slot's ButtonStateChangeEvent was wired. The slot and its TouchArea now both carry UITouchReceiveComponent
and UITouchEnter/Exit, like the dispatch preview skill slots and the maintenance skill boxes.
"""
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class BossDetailSkillHover(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class('BossStatusCardPresenterLogic')
        self.h.load_class('MonsterInfoTooltipPresenterLogic', {
            'ShowSkillEntry', 'ShowSkill', 'BaseSkillDescription', 'Apply', 'Show', 'Hide', 'GradeLine',
            'SkillIconRuid', 'PaintSkillRow', 'PaintSkillSlot', 'PhaseTwoNote', 'Percent', 'BossRoleLabel',
            'BossStatsText', 'ElementList'})
        self.h.load_class('ItemIconFitLogic')
        self.lua.execute('''
        ButtonStateChangeEvent,ButtonClickEvent='STATE','CLICK'
        UITouchEnterEvent,UITouchExitEvent,UITouchUpEvent='ENTER','EXIT','UP'
        ButtonState={Hover='HOVER_ENUM',Normal='NORMAL_ENUM',Pressed='PRESSED_ENUM'}
        DataRef=function(id)return {DataId=id}end
        Vector2=setmetatable({zero={x=0,y=0}},{__call=function(_,x,y)return {x=x,y=y}end})
        Color=function(r,g,b,a)return {r=r,g=g,b=b,a=a}end
        logs={};log=function(m)table.insert(logs,m)end
        timers={};_TimerService={SetTimerOnce=function(_,fn)table.insert(timers,fn)end}
        function runTimers() local pending=timers;timers={};for _,fn in ipairs(pending)do fn()end end
        disconnected=0
        nodes={}
        local base='/ui/PartyStatusHudUI/ScreenRoot/'
        local function entity(path,enabled)
            local e={Enable=enabled~=false,events={},children={},Name=path,
                UITransformComponent={RectSize=Vector2(10,10),Pivot=Vector2(0.5,0.5)},
                SpriteGUIRendererComponent={},TextGUIRendererComponent={Text='',GetPreferredHeight=function()return 40 end}}
            e.UITransformComponent.owner=e
            function e:GetChildByName(name)return self.children[name]end
            function e:ConnectEvent(kind,callback)
                self.events[kind]=self.events[kind] or {}
                table.insert(self.events[kind],callback);return callback
            end
            function e:DisconnectEvent(kind,callback)
                for i,fn in ipairs(self.events[kind] or {})do
                    if fn==callback then table.remove(self.events[kind],i);disconnected=disconnected+1;return end
                end
                error('disconnecting an unknown handler')
            end
            function e:fire(kind,event)for _,fn in ipairs(self.events[kind] or {})do fn(event or {})end end
            nodes[base..path]=e
            return e
        end
        local function child(parent,name,enabled)
            local e=entity(parent.Name..'/'..name,enabled);parent.children[name]=e;return e
        end
        card=entity('BossCard',false)
        for _,name in ipairs({'Name','Role','Hint','PortraitFrame','HPBar'})do child(card,name)end
        child(card.children.PortraitFrame,'Portrait')
        child(card.children.HPBar,'Fill');child(card.children.HPBar,'Text')
        panel=entity('BossDetail',false)
        for _,name in ipairs({'Title','Stats','SkillsLabel','Skills'})do child(panel,name)end
        slots,touches={},{}
        for i=1,6 do
            local slot=child(panel.children.Skills,'Slot'..i)
            child(slot,'Icon');child(slot,'Mark',false)
            slots[i]=slot;touches[i]=child(slot,'TouchArea')
        end
        tip=entity('BossSkillTooltip',false)
        for _,name in ipairs({'Icon','IconFrame','Title','Grade','Level','Description','Divider'})do child(tip,name)end
        _EntityService={GetEntityByPath=function(_,path)return nodes[path]end}
        -- The pointer is inside exactly the entities listed in `under`.
        under={}
        _InputService={GetCursorPosition=function()return Vector2(1,1)end}
        siblingTop=nil
        _UILogic={SetSiblingIndex=function(_,transform,index)siblingTop=transform.owner;assert(index>=1000000)end,
            ScreenToLocalUIPosition=function(_,point,transform)
                if under[transform.owner] then return Vector2(0,0) end
                return Vector2(1000,1000)
            end}
        function pointerOn(...)under={};for _,e in ipairs({...})do under[e]=true end end
        _MonsterInfoTooltipPresenterLogic.Layout=function()end
        _MonsterInfoTooltipPresenterLogic.Position=function()end
        _MonsterInfoTooltipPresenterLogic.SkillReferenceDescriptions={}
        _SkillStoneIconPresentationLogic={Clear=function()end}
        local rules={
            boss_slam={id='boss_slam',name='Slam',kind='ACTIVE',grade='EPIC',description='slam body'},
            boss_roar={id='boss_roar',name='Roar',kind='ACTIVE',grade='RARE',description='roar body'},
            boss_extra={id='boss_extra',name='Extra',kind='ACTIVE',grade='LEGENDARY',description='extra body'},
            skill_monster_mano={id='skill_monster_mano',name='Shell',kind='PASSIVE',grade='COMMON',description='shell body'}}
        _MonsterSkillCatalogLogic={Get=function(_,id)return rules[id]end}
        _UniqueSkillEvolutionCatalogLogic={Get=function()return nil end}
        _PresentationAssetCatalogLogic={GetSkillVisual=function(_,id)return {iconRuid=id..'-icon'}end,
            GetSkillDisplayName=function(_,id)return 'name:'..id end,GetMonsterVisual=function()return {stand='stand-ruid'}end}
        _PresentationCopyCatalogLogic={Text=function(_,key)return key end,ContentText=function(_,_,_,fallback)return fallback end}
        _SkillDescriptionPresenterLogic={Num=function(_,n)return string.format('%g',n)end,
            Fill=function(_,key,a,b)return key..':'..tostring(a)..(b~='' and ':'..tostring(b) or '')end,
            ColorizeName=function(_,name)return name end,ElementLabel=function(_,e)return e end,
            BuildDescription=function(_,rule,level)return 'shared builder '..rule.skillId..' Lv'..level end}
        boss=_BossStatusCardPresenterLogic
        boss:Present({boss=true,unitId='u-boss',monsterId='mano',displayName='Mano',currentHp=900,maxHp=1000,
            bossDetail={skillIds={'boss_slam','boss_roar','boss_extra','unique_x'},extraSkillId='boss_extra',
                phaseTwoHpBp=5000,encounterKind='BOSS',weakElements={}}})
        assert(card.Enable and not panel.Enable and not tip.Enable)
        function hoverCard()pointerOn(card);card:fire('STATE',{state=ButtonState.Hover})end
        function title()return tip.children.Title.TextGUIRendererComponent.Text end
        ''')

    def test_touch_area_hover_shows_shared_card_above_the_panel(self):
        self.lua.execute('''
        hoverCard();assert(panel.Enable,'card hover opens the detail panel')
        assert(slots[5].Enable and not slots[6].Enable and slots[5].children.Icon.SpriteGUIRendererComponent.ImageRUID.DataId
            =='skill_monster_mano-icon','carried skills plus the catalog passive fill the row')
        -- Only the topmost TouchArea receives the pointer; no ButtonStateChangeEvent reaches the slot.
        pointerOn(panel,slots[1],touches[1]);touches[1]:fire('ENTER')
        assert(tip.Enable and title()=='Slam','hovering the icon hit area opens the skill card')
        assert(siblingTop==tip,'the card is raised above the detail panel')
        assert(tip.children.Grade.TextGUIRendererComponent.Text:find('epic',1,true))
        assert(tip.children.Level.TextGUIRendererComponent.Text=='ui.monster_info.kind_active')
        assert(tip.children.Description.TextGUIRendererComponent.Text:find('slam body',1,true))
        assert(tip.children.Icon.SpriteGUIRendererComponent.ImageRUID.DataId=='boss_slam-icon')
        local found=false
        for _,line in ipairs(logs)do if line=='DE-HUD BOSS_SKILL_TOOLTIP index=1 skill=boss_slam shown=true' then found=true end end
        assert(found,'Maker probe evidence line')
        ''')

    def test_enter_exit_ordering_between_slot_and_touch_area_keeps_the_card(self):
        self.lua.execute('''
        hoverCard()
        pointerOn(panel,slots[1],touches[1])
        touches[1]:fire('ENTER');slots[1]:fire('EXIT');runTimers()
        assert(tip.Enable and title()=='Slam' and panel.Enable,'late slot exit while on its hit area keeps the card')
        local shows=#logs
        slots[1]:fire('ENTER');touches[1]:fire('ENTER')
        slots[1]:fire('STATE',{state=ButtonState.Hover})
        assert(#logs==shows,'duplicate hover of the same icon does not repaint or move the card')
        -- Crossing to the next icon: the new enter wins over the old exit.
        pointerOn(panel,slots[2],touches[2]);touches[2]:fire('ENTER');touches[1]:fire('EXIT');runTimers()
        assert(tip.Enable and title()=='Roar')
        ''')

    def test_leaving_an_icon_hides_the_card_and_panel_follows_the_pointer(self):
        self.lua.execute('''
        hoverCard()
        pointerOn(panel,slots[2],touches[2]);touches[2]:fire('ENTER')
        -- Some hosts report the panel button as Normal once a child takes the pointer.
        panel:fire('STATE',{state=ButtonState.Normal});runTimers()
        assert(panel.Enable and tip.Enable,'panel stays open while the pointer rests on its icon')
        pointerOn(panel);touches[2]:fire('EXIT');runTimers()
        assert(not tip.Enable and panel.Enable,'leaving the icon onto the panel hides only the card')
        pointerOn(panel,slots[3],touches[3]);touches[3]:fire('ENTER');assert(tip.Enable)
        pointerOn();touches[3]:fire('EXIT');runTimers()
        assert(not tip.Enable and not panel.Enable,'leaving the panel through an icon closes both')
        touches[3]:fire('ENTER');assert(not tip.Enable,'a stale enter cannot open the card for a closed panel')
        ''')

    def test_phase_two_note_non_monster_skill_and_close_paths(self):
        self.lua.execute('''
        hoverCard()
        pointerOn(panel,slots[3],touches[3]);touches[3]:fire('ENTER')
        local body=tip.children.Description.TextGUIRendererComponent.Text
        assert(title()=='Extra' and body:find('extra body',1,true) and body:find('ui.monster_info.phase_two_note:50%',1,true))
        touches[4]:fire('ENTER')
        assert(title()=='name:unique_x' and tip.children.Description.TextGUIRendererComponent.Text=='shared builder unique_x Lv1',
            'non-monster ids use the same shared ShowSkillEntry builder')
        boss:ToggleDetail();assert(not panel.Enable and not tip.Enable,'closing the panel hides the card')
        hoverCard();touches[1]:fire('ENTER');assert(tip.Enable)
        boss:Hide();assert(not tip.Enable and not panel.Enable and not card.Enable)
        ''')

    def test_touch_tap_opens_card_and_release_disconnects_everything(self):
        self.lua.execute('''
        hoverCard();pointerOn(panel)
        touches[2]:fire('UP',{TouchId=-1});assert(not tip.Enable,'mouse release is not a tap')
        touches[2]:fire('UP',{TouchId=1});assert(tip.Enable and title()=='Roar','mobile tap opens the card')
        local bound=#boss.Bindings
        assert(bound==2+1+6*(2+2+2+1),'card state+click, panel state, per slot state/click/enter/exit + touch enter/exit/up')
        boss:ReleaseBindings()
        assert(disconnected==bound and boss.Bindings==nil)
        ''')

    def test_authored_row_is_left_aligned_and_hit_areas_receive_hover(self):
        result = subprocess.run(['node', '-e', r'''
        const {UIBuilder}=require('./tools/msw/builders/lib/project_ui_builder.cjs');
        const b=UIBuilder.read('ui/PartyStatusHudUI'+String.fromCharCode(46)+'ui');
        const T='MOD.Core.UITransformComponent',S='MOD.Core.SpriteGUIRendererComponent',R='MOD.Core.UITouchReceiveComponent';
        const d='ScreenRoot/BossDetail';
        const out={panel:b.getComponent(d,T),row:b.getComponent(d+'/Skills',T),label:b.getComponent(d+'/SkillsLabel',T),
          title:b.getComponent(d+'/Title',T),
          detailOrder:b.find(d).jsonString.displayOrder,tipOrder:b.find('ScreenRoot/BossSkillTooltip').jsonString.displayOrder,
          tipRaycast:b.getComponent('ScreenRoot/BossSkillTooltip',S).RaycastTarget,slots:[]};
        for(let i=1;i<=6;i++){const p=`${d}/Skills/Slot${i}`;
          out.slots.push({t:b.getComponent(p,T),touch:b.hasComponent(p,R),button:b.hasComponent(p,'MOD.Core.ButtonComponent'),
            area:b.getComponent(p+'/TouchArea',T),areaTouch:b.hasComponent(p+'/TouchArea',R),
            areaRay:b.getComponent(p+'/TouchArea',S).RaycastTarget});}
        console.log(JSON.stringify(out));
        '''], cwd=ROOT, check=True, text=True, capture_output=True)
        out = json.loads(result.stdout.strip().splitlines()[-1])
        row, label = out['row'], out['label']
        self.assertEqual(row['AnchorsMin'], {'x': 0, 'y': 1})
        self.assertEqual(row['Pivot'], {'x': 0, 'y': 1})
        # Text block and icon row share the panel's left content edge.
        self.assertEqual(row['anchoredPosition']['x'], label['anchoredPosition']['x'])
        self.assertEqual(label['anchoredPosition']['x'], out['title']['anchoredPosition']['x'])
        width, height = row['RectSize']['x'], row['RectSize']['y']
        lefts, areas = [], []
        for index, slot in enumerate(out['slots'], start=1):
            t = slot['t']
            self.assertEqual(t['AnchorsMin'], {'x': 0.5, 'y': 0.5})
            self.assertTrue(slot['touch'] and slot['button'] and slot['areaTouch'] and slot['areaRay'], index)
            left = t['anchoredPosition']['x'] - t['RectSize']['x'] / 2 + width / 2
            lefts.append(round(left, 3))
            area = slot['area']['RectSize']
            self.assertGreaterEqual(area['x'], 88)
            cx, cy = t['anchoredPosition']['x'] + width / 2, t['anchoredPosition']['y']
            areas.append((cx - area['x'] / 2, cx + area['x'] / 2, cy - area['y'] / 2, cy + area['y'] / 2))
        self.assertEqual(lefts[0], 0, 'first icon starts at the content edge, not centered')
        self.assertEqual(lefts[3], 0, 'second row starts at the content edge too')
        self.assertEqual(lefts[:3], sorted(lefts[:3]))
        for i, a in enumerate(areas):
            for b in areas[i + 1:]:
                self.assertFalse(a[0] < b[1] and b[0] < a[1] and a[2] < b[3] and b[2] < a[3], 'hit areas overlap')
        # Hit areas stay inside the panel (row origin is 20px in from the panel's left edge).
        panel_w = out['panel']['RectSize']['x']
        row_x = row['anchoredPosition']['x']
        for a in areas:
            self.assertGreaterEqual(row_x + a[0], 0)
            self.assertLessEqual(row_x + a[1], panel_w)
            self.assertLessEqual(a[3], height / 2 + 44)
        self.assertGreater(out['tipOrder'], out['detailOrder'], 'skill card is drawn above the detail panel')
        self.assertFalse(out['tipRaycast'], 'the card never steals the hover it belongs to')


if __name__ == '__main__':
    unittest.main(verbosity=2)
