"""Fixed-column roster grids fill the live panel width (2026-10-13); native GridView doubles, not Maker proof.

The common safe-content pass used to spend extra width on extra columns and split the rest into equal side
gutters, so a resolution change turned the five-card maintenance roster into six cards that started away from
the panel edge. Grids named in a profile's fitGrids now keep their authored column count and padding and scale
their cells instead; other grids keep the column-adding behaviour.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness

SAFE = ROOT / 'RootDesk/MyDesk/Shared/UIShell/Screen/UISafeContentLayoutLogic.mlua'
PORTS = ROOT / 'RootDesk/MyDesk/Shared/UIShell/Screen/UIScreenShellPortsLogic.mlua'
PORT_TABLE = ROOT / 'tools/msw/ui_composition_ports.csv'


class FixedColumnGridFit(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('UISafeContentLayoutLogic', {'ResizeTree', 'FitFixedColumnGrid'})
        self.h.lua.execute('''
            Vector2=function(x,y) return {x=x,y=y} end
            Vector3=function(x,y,z) return {x=x,y=y,z=z} end
            RectOffset=function(l,r,t,b) return {left=l,right=r,top=t,bottom=b} end
            GridViewFixedType={ColumnCountFixed=0,RowCountFixed=1}
            isvalid=function(v) return v~=nil end
            logs={}
            log=function(s) table.insert(logs,s) end
            _SlicedButtonPresentationLogic={FrozenEntities={},IsTransitionRetained=function() return false end}
            logic=_UISafeContentLayoutLogic
            logic.Geometry={}
            function cellEntity(name)
                return {Name=name,UITransformComponent={RectSize=Vector2(180,224),UIScale=Vector3(1,1,1)}}
            end
            function gridEntity(name)
                local template=cellEntity('Template')
                local pooled={cellEntity('Template_0'),cellEntity('Template_1')}
                local grid={ItemEntity=template,CellSize=Vector2(180,224),FixedCount=5,FixedType=0,
                    Spacing=Vector2(16,16),Padding=RectOffset(10,10,10,10)}
                local e={Id=name,Name=name,Parent={Name='Gallery'},GridViewComponent=grid,
                    UITransformComponent={anchoredPosition=Vector2(-290,-54),RectSize=Vector2(1000,656),
                        AnchorsMin=Vector2(0.5,0.5),AnchorsMax=Vector2(0.5,0.5)},
                    Children={ToTable=function() return {template,pooled[1],pooled[2]} end}}
                return e,grid,template,pooled
            end
            function near(a,b) return math.abs(a-b)<0.01 end
        ''')

    def test_listed_grid_keeps_authored_columns_and_scales_cells_with_the_panel(self):
        self.h.lua.execute('''
            logic.FitGridNames={RosterGrid=true}
            local e,grid,template,pooled=gridEntity('RosterGrid')
            for _,factor in ipairs({1.2649,1.6,0.8,1.2649}) do
                local grids={}
                logic:ResizeTree(e,factor,grids,false)
                local width=1000*factor
                local cell=(width-20-16*4)/5
                assert(near(e.UITransformComponent.RectSize.x,width),'panel width follows the factor')
                assert(grid.FixedCount==5,'column count stays authored at factor '..factor..': '..grid.FixedCount)
                assert(grid.Padding.left==10 and grid.Padding.right==10,'cards start at the authored inset, no centred gutter')
                assert(near(grid.CellSize.x,cell) and near(grid.CellSize.y,224*cell/180),'cell keeps the card aspect')
                -- Five cells and four gaps fill the panel exactly.
                assert(near(10+5*grid.CellSize.x+4*16+10,width))
                for _,c in ipairs({template,pooled[1],pooled[2]}) do
                    local s=c.UITransformComponent.UIScale
                    assert(near(s.x,cell/180) and near(s.y,cell/180),'template and pooled cells scale onto the slot')
                    assert(c.UITransformComponent.RectSize.x==180,'artwork keeps its authored rectangle')
                end
            end
            -- An unchanged width is not re-fitted or re-refreshed.
            local grids={}
            logic:ResizeTree(e,1.2649,grids,false)
            assert(#grids==0)
        ''')

    def test_unlisted_grids_still_add_columns_and_centre_them(self):
        self.h.lua.execute('''
            logic.FitGridNames={RosterGrid=true}
            local e,grid=gridEntity('Grid')
            logic:ResizeTree(e,1.2649,{},false)
            assert(grid.FixedCount==6,'unlisted grids keep the column-adding behaviour: '..grid.FixedCount)
            assert(grid.CellSize.x==180 and grid.Padding.left==grid.Padding.right and grid.Padding.left>10)
            -- With no profile list at all (shared helpers, older call sites) nothing is fitted.
            logic.FitGridNames=nil
            local e2,grid2=gridEntity('RosterGrid')
            logic:ResizeTree(e2,1.2649,{},false)
            assert(grid2.FixedCount==6 and grid2.CellSize.x==180)
        ''')

    def test_management_profile_lists_both_roster_grids_and_warehouse_refits_after_viewport(self):
        source = SAFE.read_text(encoding='utf-8')
        self.assertIn('fitGrids="RosterGrid"', source)
        self.assertIn('string.gmatch(profile.fitGrids or ""', source)
        ports = PORTS.read_text(encoding='utf-8')
        self.assertIn('RegisterLayoutPort("prepare.MANAGEMENT"', ports)
        self.assertIn('_WarehousePresentationLogic:ApplyWarehouseGeometry()', ports)
        self.assertIn('UILargeScreenLayoutLogic,prepare.MANAGEMENT,WarehousePresentationLogic',
                      PORT_TABLE.read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
