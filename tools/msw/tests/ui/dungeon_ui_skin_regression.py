"""Dungeon UI skin binding, sibling order, reparent fallback and node token cache with native UI ports."""
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class DungeonUISkinRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.lua.execute('''
            function isvalid(e) return type(e)=='table' and not e.destroyed end
            function log() end
            function Vector2(x,y) return {x=x,y=y} end
            Color=setmetatable({white={r=1,g=1,b=1,a=1},FromHexCode=function(hex) return {hex=hex} end},
                {__call=function(_,r,g,b,a) return {r=r,g=g,b=b,a=a} end})
            function DataRef(ruid) return {ruid=ruid} end
            ImageType={Simple=0,Sliced=1,Tiled=2}
            function entity(name)
                local e={Id=name,Name=name,Enable=true,children={},
                    UITransformComponent={RectSize=Vector2(80,62)},
                    SpriteGUIRendererComponent={Color=Color.white},TextGUIRendererComponent={}}
                function e:GetChildByName(n) return self.children[n] end
                return e
            end
            entities={}
            _EntityService={GetEntityByPath=function(_,p) return entities[p] end}
            orders={}
            _UILogic={SetSiblingIndex=function(_,t,i) orders[#orders+1]={t,i} end}
            refreshed={party=0,bag=0}
            _PartyStatusHudUILogic={RefreshSkin=function() refreshed.party=refreshed.party+1 end}
            _ManualExplorationBagUILogic={ReskinInventory=function(_,key) assert(key=='default');refreshed.bag=refreshed.bag+1 end}
            ruidReads=0
            _PresentationAssetCatalogLogic={GetRuid=function(_,key) ruidReads=ruidReads+1;return 'R:'..key end}
            _DungeonUISkinCatalogLogic={
                GetPalettes=function() return {FOREST={text='#111111',outline='#000000'},SNOW={text='#eeeeee',outline='#000000'}} end,
                GetRoles=function() return {PANEL={type='Sliced'},NODE_REACHABLE={type='Simple',generic=true},
                    NODE_UNKNOWN={type='Simple',generic=true},NODE_BOSS={type='Simple',generic=true},NODE_VISITED={type='Simple'}} end,
                GetReadyThemes=function() return {'FOREST','SNOW'} end,
                IsGenericReady=function() return true end,
                GetFillRoles=function() return {} end,
                GetTextRoles=function() return {TEXT={'text','outline'}} end,
                GetBindings=function() return {
                    {p='/a/Status',s='PANEL',z='back'},
                    {p='/a/Header/Chip',s='PANEL',a='/b/Rail/Chip'},
                    {p='/a/Label',t='TEXT',z='front'},
                } end,
            }
        ''')
        self.h.load_class('DungeonUISkinLogic', {'ApplyTheme', 'ApplyForDungeon', 'ApplyNodeStates', 'ResolveThemeId'})
        self.h.load_class('ManualExplorationUILogic', {'ApplyDungeonTheme'})
        self.h.lua.execute('''
            _ManualExplorationMapViewPolicyLogic={BuildTheme=function() return {} end}
            _ManualExplorationMapPresenterLogic={ApplyTheme=function() end}
            _ExplorationJournalPresenterLogic={SetDungeonName=function(_,name) assert(name=='owned dungeon') end}
            _ManualExplorationUILogic.SelectedDungeonName='owned dungeon'
            _ManualExplorationUILogic.SelectedDungeonId=''
        ''')

    def test_bindings_pin_order_follow_reparent_and_refresh_recycled_views(self):
        self.h.lua.execute('''
            local v=_DungeonUISkinLogic
            local status,chip,label=entity('Status'),entity('Chip'),entity('Label')
            entities['/a/Status']=status;entities['/b/Rail/Chip']=chip;entities['/a/Label']=label
            v:ApplyTheme('SNOW')
            -- The chip only exists at its runtime home; the alternate path must still skin it.
            assert(chip.SpriteGUIRendererComponent.ImageRUID.ruid=='R:UI.DUNGEON_SKIN.SNOW.PANEL')
            assert(chip.SpriteGUIRendererComponent.Type==ImageType.Sliced)
            assert(status.SpriteGUIRendererComponent.ImageRUID.ruid=='R:UI.DUNGEON_SKIN.SNOW.PANEL')
            assert(label.TextGUIRendererComponent.FontColor.hex=='#eeeeee')
            assert(#orders==2 and orders[1][1]==status.UITransformComponent and orders[1][2]==0)
            assert(orders[2][1]==label.UITransformComponent and orders[2][2]==1000000)
            assert(refreshed.party==0 and refreshed.bag==0, 'Skin catalog must not own screen refresh')
            -- The owning manual screen applies the skin and refreshes both recycled surfaces.
            _ManualExplorationUILogic:ApplyDungeonTheme()
            assert(refreshed.party==1 and refreshed.bag==1)
            -- An unregistered theme falls back to the forest parts instead of blank sprites.
            v:ApplyTheme('LAVA')
            assert(v:ActiveTheme()=='FOREST')
            assert(status.SpriteGUIRendererComponent.ImageRUID.ruid=='R:UI.DUNGEON_SKIN.FOREST.PANEL')
            assert(v:ResolveThemeId('DUN_LOW_UNDERWATER')=='CANYON' and v:ResolveThemeId('DUN_TOP_VOLCANO')=='LAVA')
        ''')

    def test_node_tokens_resize_once_per_theme_and_boss_state(self):
        self.h.lua.execute('''
            local v=_DungeonUISkinLogic
            v:ApplyTheme('FOREST')
            local node=entity('NodePool_1')
            for _,n in ipairs({'Visual','Visited','Ready','Current'}) do node.children[n]=entity(n) end
            v:ApplyNodeStates(node,false)
            assert(node.children.Visual.SpriteGUIRendererComponent.ImageRUID.ruid=='R:UI.DUNGEON_SKIN.NODE_UNKNOWN')
            assert(node.children.Visited.SpriteGUIRendererComponent.ImageRUID.ruid=='R:UI.DUNGEON_SKIN.FOREST.NODE_VISITED')
            assert(node.children.Ready.UITransformComponent.RectSize.x==104 and node.children.Visual.UITransformComponent.RectSize.y==96)
            -- The current-position sprite keeps its authored art and size.
            assert(node.children.Current.SpriteGUIRendererComponent.ImageRUID==nil)
            assert(node.children.Current.UITransformComponent.RectSize.x==80)
            local reads=ruidReads
            v:ApplyNodeStates(node,false)
            assert(ruidReads==reads)
            v:ApplyNodeStates(node,true)
            assert(node.children.Visual.SpriteGUIRendererComponent.ImageRUID.ruid=='R:UI.DUNGEON_SKIN.NODE_BOSS')
            v:ApplyTheme('SNOW')
            v:ApplyNodeStates(node,true)
            assert(node.children.Visited.SpriteGUIRendererComponent.ImageRUID.ruid=='R:UI.DUNGEON_SKIN.SNOW.NODE_VISITED')
        ''')


if __name__ == '__main__':
    unittest.main()
