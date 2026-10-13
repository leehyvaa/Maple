"""Map darkness cells never swap their sprite while the party walks (2026-10-14).

A UI renderer keeps drawing its previous sprite until a new ImageRUID loads. When fog cells were pooled by
index, a walk re-laid rows every few steps and a cell that had been a soft edge tile became a screen-wide
dark run (or the reverse): for a frame the soft tile was stretched across the row, and the dark flickered
with grey stripes until the walk ended. Cells are now pooled per shape, so a cell only moves.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness


class MapFogCellPoolRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.lua.execute('''
            Vector2=setmetatable({Distance=function(a,b) return math.sqrt((a.x-b.x)^2+(a.y-b.y)^2) end},
                {__call=function(_,x,y) return {x=x,y=y} end})
        ''')
        self.h.load_class('ManualExplorationFogPresenterLogic')
        self.h.lua.execute('''
            Vector3=function(x,y,z) return {x=x,y=y,z=z} end
            Color=function(r,g,b,a) return {r=r,g=g,b=b,a=a} end
            ImageType={Simple=0}
            swaps=0
            created={}
            -- A renderer counts an ImageRUID change once its entity has been shown.
            local function entity(name, ruid)
                local e={Name=name,Enable=true,shown=false,children={},valid=true}
                local sprite={}
                local raw={ImageRUID=ruid,Color=nil,Type=0}
                setmetatable(sprite,{__index=raw,__newindex=function(_,k,v)
                    if k=='ImageRUID' and e.shown and raw.ImageRUID~=v then swaps=swaps+1 end
                    raw[k]=v end})
                e.SpriteGUIRendererComponent=sprite
                e.UITransformComponent={anchoredPosition=Vector2(0,0),RectSize=Vector2(0,0),UIRotation=Vector3(0,0,0)}
                e.GetChildByName=function(self,n) return self.children[n] end
                e.Destroy=function(self) self.valid=false end
                e.Clone=function(self,n)
                    local c=entity(n,raw.ImageRUID)
                    table.insert(created,c)
                    return c
                end
                local proxy=setmetatable({},{__index=e,__newindex=function(_,k,v)
                    if k=='Enable' and v then e.shown=true end
                    e[k]=v end})
                e.proxy=proxy
                return proxy
            end
            isvalid=function(e) return e~=nil and e.valid~=false end
            log=function() end
            log_error=function(m) error(m) end
            local fog=entity('FogLayer')
            local light=entity('LightLayer')
            local cell=entity('Cell','solid')
            local shapes=entity('Shapes')
            fog.children.Cell=cell
            fog.children.Shapes=shapes
            for name,ruid in pairs({Solid='solid',One='one',Edge='edge',Diag='diag',Three='three'}) do
                shapes.children[name]=entity(name,ruid)
            end
            for _,name in ipairs({'Glow','Hole','Left','Right','Top','Bottom'}) do light.children[name]=entity(name,'x') end
            _EntityService={GetEntityByPath=function(_,path)
                if string.find(path,'FogLayer',1,true) then return fog end
                return light
            end}
            local numbers={MAP_FOG_CELL_SIZE=56,MAP_FOG_EXPLORED_RADIUS=320,MAP_FOG_CURRENT_RADIUS=240,
                MAP_FOG_LIGHT_RADIUS=250,MAP_FOG_WALK_STAMP_STEP=36,MAP_FOG_FAR_EXTENT=20000,
                MAP_FOG_LIGHT_BREATH=0.02,MAP_FOG_LIGHT_BREATH_SECONDS=3.2}
            _ManualExplorationPresentationCatalogLogic={GetNumber=function(_,k) return numbers[k] end,
                GetColor=function() return {r=0,g=0,b=0,a=1} end}
            _ClientDisplaySettingsLogic={IsReducedMotion=function() return true end}
        ''')

    def test_a_walk_into_the_dark_moves_cells_without_swapping_their_sprite(self):
        self.h.lua.execute('''
            local F=_ManualExplorationFogPresenterLogic
            local manual={graph={graphId='g',nodeLayout={A={x=0,y=0},B={x=-900,y=300}},edgeOrder={}}}
            F:Sync('run',manual,{nodeId='A',visited={A=true}})
            local before=0
            for _,c in ipairs(created) do if c.shown then before=before+1 end end
            assert(before>0, 'the opening sync lays fog cells')
            F:BeginWalk(Vector2(0,0))
            for step=1,60 do F:ApplyCamera(Vector2(-15*step,5*step)) end
            F:EndWalk()
            assert(F.CellCount>0)
            assert(swaps==0, 'fog cells swapped their sprite '..swaps..' times during the walk')
            -- Every shown cell still carries the art of the shape it was laid as.
            for j,pool in pairs(F.RowPools) do
                for shape,slots in pairs(pool) do
                    assert(type(shape)=='string', 'row '..j..' is pooled per shape')
                    for _,slot in ipairs(slots) do
                        assert(slot.entity.SpriteGUIRendererComponent.ImageRUID==F.ShapeRuids[shape])
                    end
                end
            end
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
