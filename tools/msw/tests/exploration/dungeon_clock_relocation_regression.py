"""Dungeon clocks off the top-right header (2026-10-13 feedback).

- The closure clock chip sits at the top center of the map (help "?" row) and shows "던전 폐쇄까지 남은 시간"
  on hover/tap.
- The escape-port countdown lives on the bottom-right escape button on every node: "탈출 포트" over the clock
  icon + remaining ticks, "개방" after the ports open, the usual port/emergency/central-gate labels otherwise.
- The top-right status panel is 30% shorter and the bag grows upward into that space.
Actual policy/presenter/UI-logic methods on host Lua plus the authored .ui read through UIBuilder.
No Maker, accounts or storage.
"""
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


def policy_harness():
    h = create_harness()
    h.lua.execute("_PresentationCopyCatalogLogic = {Text=function(_,key) return key end}")
    h.load_class('ManualExplorationMapViewPolicyLogic', {'BuildContextActions', 'PortClock', 'IsPortOpened'})
    h.lua.execute('''
        policy=_ManualExplorationMapViewPolicyLogic
        function manualAt(nodeType, party, env)
            party=party or {}
            party.partyId='P';party.nodeId=party.nodeId or 'N1'
            return {playerPartyId='P',parties={P=party},currentNodeType=nodeType,turn=3,elapsedTicks=40,
                environment=env or {portsUsed={},portClockVersion=2,portOpenTick=999}}
        end
    ''')
    return h


class EscapeSlotPortClock(unittest.TestCase):
    def test_every_ordinary_node_shows_the_disabled_port_clock_card(self):
        h = policy_harness()
        h.lua.execute('''
            for _,nodeType in ipairs({'START','RANDOM','MONSTER','EVENT','TREASURE','FARMING','ALTAR','BOSS'}) do
                local dto=policy:BuildContextActions(manualAt(nodeType),nodeType)
                assert(dto.portEscapeVisible and not dto.portEscapeEnabled and dto.portEscapeStyle=='DEFAULT', nodeType)
                assert(dto.portStatusMode=='CLOCK' and dto.portStatusValue=='959' and dto.portStatusIcon, nodeType)
                assert(dto.portStatusTitle=='ui.manual.port_title', nodeType)
            end
            local manual=manualAt('RANDOM');manual.elapsedTicks=999
            local open=policy:BuildContextActions(manual,'RANDOM')
            assert(open.portStatusMode=='OPEN' and open.portStatusValue=='ui.manual.port_opened' and not open.portStatusIcon)
            assert(open.portEscapeVisible and not open.portEscapeEnabled,'opened ports still escape only on a port node')
        ''')

    def test_port_nodes_keep_their_escape_and_used_labels(self):
        h = policy_harness()
        h.lua.execute('''
            local manual=manualAt('PORT');manual.elapsedTicks=999
            local dto=policy:BuildContextActions(manual,'PORT')
            assert(dto.portEscapeEnabled and dto.portEscapeStyle=='PORT_ESCAPE' and dto.portEscapeText=='ui.manual.092')
            assert(dto.portStatusMode=='' and dto.portStatusTitle=='','the usable port keeps its own label')
            manual.environment.portsUsed.N1=true
            dto=policy:BuildContextActions(manual,'PORT')
            -- 2026-10-17: a spent port is single-use; it shows "used" and offers no emergency escape.
            assert(not dto.portEscapeEnabled and dto.portEscapeStyle=='DEFAULT'
                and dto.portEscapeText=='ui.manual.port_used' and dto.portStatusMode=='')
            local closed=policy:BuildContextActions(manualAt('PORT'),'PORT')
            assert(not closed.portEscapeEnabled and closed.portStatusMode=='CLOCK' and closed.portStatusValue=='959')
            local rest=manualAt('REST');rest.elapsedTicks=999
            assert(policy:BuildContextActions(rest,'REST').portStatusMode=='OPEN','a rest node reports the opened ports')
            local gate=manualAt('BOSS_GATE');gate.environment.centralGateOpen=true
            dto=policy:BuildContextActions(gate,'BOSS_GATE')
            assert(dto.portEscapeEnabled and dto.portEscapeText=='ui.manual.096' and dto.portStatusMode=='')
        ''')

    def test_legacy_action_clock_combat_and_recovery(self):
        h = policy_harness()
        h.lua.execute('''
            local legacy=manualAt('RANDOM',nil,{portsUsed={},portOpenTurn=5})
            local dto=policy:BuildContextActions(legacy,'RANDOM')
            assert(dto.portStatusMode=='CLOCK' and dto.portStatusValue=='2ui.manual.172' and not dto.portStatusIcon,
                'legacy action clocks keep their unit and show no tick clock icon')
            local engaged=policy:BuildContextActions(manualAt('BOSS',{bossEngaged=true}),'BOSS')
            assert(not engaged.portEscapeVisible and (engaged.portStatusMode or '')=='')
            local recovery=manualAt('RANDOM');recovery.layoutRecoveryRequired=true
            assert(not policy:BuildContextActions(recovery,'RANDOM').portEscapeVisible)
            local clock=policy:PortClock(manualAt('RANDOM'))
            assert(clock.tick and clock.remaining==959)
            assert(policy:PortClock(nil).remaining==0)
        ''')


class PresenterAndTooltip(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.lua.execute('''
            function isvalid(value) return value ~= nil end
            function Color(r,g,b,a) return {r=r,g=g,b=b,a=a} end
            function Vector2(x,y) return {x=x,y=y} end
            UITouchEnterEvent='enter';UITouchExitEvent='exit';UITouchDownEvent='down'
            _PresentationCopyCatalogLogic = {Text=function(_,key) return key end}
            colorIds={}
            _ManualExplorationPresentationCatalogLogic={GetColor=function(_,id) colorIds[id]=(colorIds[id] or 0)+1 return {r=1,g=1,b=1,a=1} end}
            local sequence=0
            function entity(name)
                sequence=sequence+1
                local e={Id=tostring(sequence),Name=name,Enable=true,children={},events={},
                    TextGUIRendererComponent={Text=''},SpriteGUIRendererComponent={}}
                function e:GetChildByName(n) if not self.children[n] then self.children[n]=entity(n);self.children[n].Parent=self end;return self.children[n] end
                function e:ConnectEvent(kind,fn) self.events[kind]=fn;return fn end
                function e:DisconnectEvent(kind) self.events[kind]=nil end
                return e
            end
        ''')
        self.h.load_class('ManualExplorationMapPresenterLogic', {'ApplyContextActions', 'ApplyPortStatus'})
        self.h.load_class('ManualExplorationUILogic', {'WireClosureTip', 'UnwireClosureTip', 'SetClosureTip'})

    def test_escape_button_swaps_its_label_for_the_port_card(self):
        self.h.lua.execute('''
            local p=_ManualExplorationMapPresenterLogic
            local e=entity('EscapeButton');local escape={Entity=e,Enable=true}
            local status=e:GetChildByName('PortStatus')
            p:ApplyContextActions({first='a',second='b',portEscapeVisible=true,portEscapeEnabled=false,portEscapeText='ui.manual.093',
                portStatusMode='CLOCK',portStatusTitle='탈출 포트',portStatusValue='959',portStatusIcon=true},nil,nil,escape,nil,nil)
            assert(e.Enable and not escape.Enable and e.TextGUIRendererComponent.Text=='','the card replaces the button label')
            assert(status.Enable and status:GetChildByName('Title').TextGUIRendererComponent.Text=='탈출 포트')
            assert(status:GetChildByName('Icon').Enable and status:GetChildByName('Value').Enable)
            assert(status:GetChildByName('Value').TextGUIRendererComponent.Text=='959' and not status:GetChildByName('State').Enable)
            assert(status:GetChildByName('Title').TextGUIRendererComponent.FontColor~=nil and colorIds.ESCAPE_DEFAULT_TEXT>=4,
                'card labels follow the button text style')
            p:ApplyContextActions({first='a',second='b',portEscapeVisible=true,portEscapeEnabled=false,
                portStatusMode='OPEN',portStatusTitle='탈출 포트',portStatusValue='개방',portStatusIcon=false},nil,nil,escape,nil,nil)
            assert(not status:GetChildByName('Icon').Enable and not status:GetChildByName('Value').Enable)
            assert(status:GetChildByName('State').Enable and status:GetChildByName('State').TextGUIRendererComponent.Text=='개방')
            p:ApplyContextActions({first='a',second='b',portEscapeVisible=true,portEscapeEnabled=true,portEscapeText='ui.manual.092',
                portEscapeStyle='PORT_ESCAPE',portStatusMode=''},nil,nil,escape,nil,nil)
            assert(escape.Enable and e.TextGUIRendererComponent.Text=='ui.manual.092' and not status.Enable)
        ''')

    def test_closure_clock_tooltip_hover_tap_and_release(self):
        self.h.lua.execute('''
            local ui=_ManualExplorationUILogic
            local chip=entity('ClosureChip');local hover=chip:GetChildByName('HoverArea');local tip=chip:GetChildByName('Tip')
            tip.Enable=false
            ui:WireClosureTip(chip);local first=hover.events.enter
            ui:WireClosureTip(chip);assert(hover.events.enter==first,'wired once per chip')
            hover.events.enter()
            assert(tip.Enable and tip:GetChildByName('Label').TextGUIRendererComponent.Text=='ui.manual.closure_tooltip')
            hover.events.exit();assert(not tip.Enable)
            hover.events.down();assert(tip.Enable,'a tap opens it on mobile')
            hover.events.down();assert(not tip.Enable,'a second tap closes it')
            ui:UnwireClosureTip()
            assert(hover.events.enter==nil and hover.events.exit==nil and hover.events.down==nil)
        ''')


class AuthoredLayout(unittest.TestCase):
    def test_clock_chip_port_card_status_panel_and_bag(self):
        script = r'''
            const assert=require('node:assert/strict');
            const fs=require('node:fs');
            const {UIBuilder}=require('./tools/msw/builders/lib/project_ui_builder.cjs');
            const b=UIBuilder.read('ui/ManualExplorationUI'+'.'+'ui');
            const W='ScreenRoot/Window', t=p=>b.getComponent(W+'/'+p,'MOD.Core.UITransformComponent');
            const enabled=p=>b.find(W+'/'+p).jsonString.enable!==false;
            const top=p=>t(p).anchoredPosition.y+t(p).RectSize.y/2, bottom=p=>t(p).anchoredPosition.y-t(p).RectSize.y/2;
            // Closure clock: map center column, help-button row, hover target + hidden tooltip below it.
            assert.equal(t('HeaderStatus/ClosureChip').anchoredPosition.x,t('MapPanel').anchoredPosition.x);
            assert.equal(t('HeaderStatus/ClosureChip').anchoredPosition.y,t('RuleCodexButton').anchoredPosition.y);
            assert.ok(b.getComponent(W+'/HeaderStatus/ClosureChip/HoverArea','MOD.Core.UITouchReceiveComponent'));
            assert.equal(enabled('HeaderStatus/ClosureChip/Tip'),false);
            assert.ok(t('HeaderStatus/ClosureChip/Tip').anchoredPosition.y<0,'tooltip opens below the chip');
            assert.equal(enabled('HeaderStatus/PortStatusBadge'),false,'the header port badge is retired');
            // Escape button port card with the D3vBO dungeon clock icon.
            const clock=JSON.parse(fs.readFileSync('Assets/UI/Exploration/dungeon-clock.json','utf8'));
            const card='CommandPanel/EscapeButton/PortStatus';
            assert.equal(enabled(card),false);
            for(const child of ['Title','Icon','Value','State'])assert.ok(b.find(W+'/'+card+'/'+child),child);
            assert.equal(b.getComponent(W+'/'+card+'/Icon','MOD.Core.SpriteGUIRendererComponent').ImageRUID.DataId,clock.ruid);
            assert.ok(t(card+'/Title').anchoredPosition.y>t(card+'/Value').anchoredPosition.y,'title above the clock line');
            // Status panel 30% shorter from the bottom; the bag starts 16 px below and ends with the journal.
            assert.equal(t('CommandPanel/StatusGroup').RectSize.y,154);
            assert.equal(top('CommandPanel/StatusGroup'),516);
            assert.equal(top('InventoryRoot'),bottom('CommandPanel/StatusGroup')-16);
            assert.equal(bottom('InventoryRoot'),bottom('Journal'));
            assert.equal(t('InventoryRoot/LossEffects').RectSize.y,t('InventoryRoot').RectSize.y);
            const status=t('CommandPanel/StatusText');
            assert.ok(status.anchoredPosition.y-status.RectSize.y/2>=bottom('CommandPanel/StatusGroup'),'incident line inside the panel');
            console.log(JSON.stringify({passed:true}));
        '''
        result = subprocess.run(['node', '-e', script], cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(result.returncode, 0, result.stdout[-1500:] + result.stderr[-1500:])
        self.assertTrue(json.loads(result.stdout.strip().splitlines()[-1])['passed'])

    def test_wiring(self):
        ui = (ROOT / 'RootDesk/MyDesk/Exploration/UI/ManualExplorationUILogic.mlua').read_text(encoding='utf-8')
        self.assertIn('self:WireClosureTip(self.HeaderClosureText.Entity.Parent)', ui)
        self.assertIn('self:UnwireClosureTip()', ui)
        replay = (ROOT / 'RootDesk/MyDesk/Exploration/UI/ManualExplorationEventPresentationSupportLogic.mlua').read_text(encoding='utf-8')
        self.assertIn('GetChildByName("PortStatus", false)', replay, 'auto replay hides the port card under its label')
        locale = (ROOT / 'RootDesk/MyDesk/Data/Catalogs/LocaleAdventureData.csv').read_text(encoding='utf-8-sig')
        for key in ('ui.manual.port_title,', 'ui.manual.port_opened,', 'ui.manual.closure_tooltip,'):
            self.assertIn('\n' + key, locale)


if __name__ == '__main__':
    unittest.main(verbosity=2)
