"""Four-item rank reward presentation, older outbox aggregation and authored slot bounds; no Maker."""
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class LeagueSeasonRewardCapacity(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class('LeagueStandingsTransitionUILogic',
            {'RenderSeasonRewardStrip', 'ShowSeasonRewardPopup', 'CollectRewardItems'})
        self.lua.execute('''
            DataRef=function(id) return {DataId=id} end
            Vector2=function(x,y) return {x=x,y=y} end
            _PresentationCopyCatalogLogic={Text=function(_,key) return key end,
                ContentText=function(_,kind,id) return id end}
            function node(name,children)
                local n={Name=name,Enable=true,children=children or {},TextGUIRendererComponent={Text=''},
                    SpriteGUIRendererComponent={},UITransformComponent={RectSize={x=900,y=280}}}
                n.GetChildByName=function(self,key) return self.children[key] end
                return n
            end
            strip=node('Strip',{Title=node('Title'),Detail=node('Detail')})
            itemsRoot=node('Items')
            for i=1,4 do
                strip.children['Slot'..i]=node('Slot'..i,{Frame=node('Frame',{Icon=node('Icon')}),Amount=node('Amount')})
                itemsRoot.children['Slot'..i]=node('Slot'..i,{Icon=node('Icon'),Name=node('Name'),Amount=node('Amount')})
            end
            popup=node('Popup',{Panel=node('Panel',{Items=itemsRoot,Header=node('Header',{Title=node('Title')}),Detail=node('Detail')})})
            popup.Enable=false
            view=_LeagueStandingsTransitionUILogic
            view.ScreenRoot=node('Root');view.PopupConfirmEntity=node('Confirm')
            _EntityService={GetEntityByPath=function(_,path)
                if path==view.BasePath..'/SeasonRewardPopup' then return popup end
                if path==view.BasePath..'/Window/SeasonRewardStrip' then return strip end
            end}
            _UIMotionOverlayPresenterLogic={PresentReward=function() end}
            _UIMotionLogic={Cascade=function() end,CountUp=function(_,label,from,to) label.Text='x'..to end,
                Show=function(_,target) target.Enable=true end,Play=function() end,Cancel=function() end}
            function reward()
                return {available=true,tierId='GOLD',rank=1,items={
                    {itemId='awakening_stone_low',amount=1,iconRuid='stone',labelKey='stone'},
                    {itemId='engraving_refine_stone_free',amount=2,iconRuid='refine',labelKey='refine'},
                    {itemId='engraving_scroll_chaos_free',amount=1,iconRuid='scroll',labelKey='scroll'},
                    {itemId='expedition_token',amount=150,iconRuid='token',labelKey='token'}}}
            end
        ''')

    def test_strip_and_received_popup_render_all_four_then_hide_unused_slots(self):
        self.lua.execute('''
            local r=reward()
            view.CachedSettlement={seasonReward=r}
            view:RenderSeasonRewardStrip(view.CachedSettlement)
            assert(strip.children.Slot4.Enable)
            assert(strip.children.Slot4.children.Amount.TextGUIRendererComponent.Text=='x150')
            assert(view:ShowSeasonRewardPopup({r},function()end))
            assert(popup.Enable and itemsRoot.children.Slot4.Enable)
            assert(itemsRoot.children.Slot4.children.Icon.SpriteGUIRendererComponent.ImageRUID.DataId=='token')
            assert(itemsRoot.children.Slot4.children.Amount.TextGUIRendererComponent.Text=='x150')
            assert(itemsRoot.children.Slot1.UITransformComponent.anchoredPosition.x==-337.5)
            assert(itemsRoot.children.Slot4.UITransformComponent.anchoredPosition.x==337.5)
            r.items={r.items[1]}
            view:RenderSeasonRewardStrip(view.CachedSettlement)
            assert(not strip.children.Slot4.Enable)
            assert(view:ShowSeasonRewardPopup({r},function()end))
            assert(not itemsRoot.children.Slot4.Enable and itemsRoot.children.Slot1.UITransformComponent.anchoredPosition.x==0)
        ''')

    def test_multiple_old_seasons_merge_equal_items_without_mutating_granted_entries(self):
        self.lua.execute('''
            local first,second=reward(),reward()
            second.tierId='PLATINUM'
            local collected=view:CollectRewardItems({first,second})
            assert(#collected==4 and collected[1].amount==2 and collected[4].amount==300)
            assert(first.items[1].amount==1 and first.items[4].amount==150 and second.items[4].amount==150)
            assert(view:ShowSeasonRewardPopup({first,second},function()end))
            assert(itemsRoot.children.Slot4.children.Amount.TextGUIRendererComponent.Text=='x300')
        ''')

    def test_unexpected_historical_fifth_item_uses_existing_full_list_fallback(self):
        self.lua.execute('''
            local r=reward()
            table.insert(r.items,{itemId='legacy-item',amount=5,iconRuid='old',labelKey='old'})
            assert(#view:CollectRewardItems({r})==5)
            assert(not view:ShowSeasonRewardPopup({r},function()end))
            assert(not popup.Enable)
        ''')

    def test_authored_slots_fit_parents_and_capacity_patch_is_idempotent(self):
        code = r'''
            const assert=require('node:assert/strict');
            const {UIBuilder}=require('./tools/msw/builders/lib/project_ui_builder.cjs');
            const {applyLeagueRewardItemCapacity}=require('./tools/msw/builders/lib/league_reward_card_ui.cjs');
            const {applySettlementCapacity}=require('./tools/msw/builders/patch_league_season_reward_capacity.cjs');
            console.log=()=>{};
            const X='MOD.Core.UITransformComponent';
            // Maker refresh fills derived transform caches; compare authored layout and identities instead.
            function authoredState(builder) {
                return new Map(builder.listEntities().map(entity=>{
                    const value=structuredClone(builder.find(entity.path));
                    for(const component of value.jsonString['@components'])if(component['@type']===X){
                        delete component.Position;delete component.Rotation;delete component.ZRotation;
                    }
                    return [entity.path,value];
                }));
            }
            function assertAuthoredState(builder,before) {
                const after=authoredState(builder);
                assert.deepEqual([...after.keys()],[...before.keys()]);
                for(const [path,value] of after)assert.deepEqual(value,before.get(path),path);
            }
            const b=UIBuilder.read('ui/LeagueEntryUI.ui');
            const before=authoredState(b);
            applyLeagueRewardItemCapacity(b,'ScreenRoot/Window/RewardPopup');
            assertAuthoredState(b,before);
            for(let t=1;t<=5;t++)for(let band=1;band<=5;band++){
                const cell=`ScreenRoot/Window/RewardPopup/Tier${t}/Band${band}`;
                const width=b.getComponent(cell,X).RectSize.x;
                let right=0;
                for(let i=1;i<=4;i++){
                    const rect=b.getComponent(cell+'/Item'+i,X);
                    assert(rect.anchoredPosition.x>=right);
                    right=rect.anchoredPosition.x+rect.RectSize.x;
                    assert(right<=width);
                }
            }
            const c=UIBuilder.read('ui/LeagueStandingsTransitionUI.ui');
            const previous=authoredState(c);applySettlementCapacity(c);
            assertAuthoredState(c,previous);
            const strip='ScreenRoot/Window/SeasonRewardStrip';
            const items='ScreenRoot/SeasonRewardPopup/Panel/Items';
            for(let i=1;i<=4;i++){
                const compact=c.getComponent(strip+'/Slot'+i,X);
                assert(compact.anchoredPosition.x+compact.RectSize.x<=c.getComponent(strip,X).RectSize.x);
                const popup=c.getComponent(items+'/Slot'+i,X);
                assert(Math.abs(popup.anchoredPosition.x)+popup.RectSize.x/2<=c.getComponent(items,X).RectSize.x/2);
            }
        '''
        result = subprocess.run(['node', '-e', code], cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == '__main__':
    unittest.main(verbosity=2)
