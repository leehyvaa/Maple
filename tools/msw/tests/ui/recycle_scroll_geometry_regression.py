"""Execute recycler geometry with authored methods and explicit UI/vector/spawn ports."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness


class RecycleScrollGeometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.h.lua.execute('''
            local vector={}
            local function v(x,y) return setmetatable({x=x,y=y},vector) end
            vector.__index={ToVector3=function(p) return {x=p.x,y=p.y,z=0} end}
            vector.__add=function(a,b) return v(a.x+b.x,a.y+b.y) end
            vector.__sub=function(a,b) return v(a.x-b.x,a.y-b.y) end
            vector.__unm=function(a) return v(-a.x,-a.y) end
            vector.__mul=function(a,b) return v(a.x*b.x,a.y*b.y) end
            vector.__div=function(a,b) return v(a.x/b.x,a.y/b.y) end
            Vector2=setmetatable({}, {__call=function(_,x,y) return v(x,y) end,
                __index=function(_,key) if key=='zero' then return v(0,0) end end})
            Vector4=function(x,y,z,w) return {x=x,y=y,z=z,w=w} end
            AlignmentType={}
            table.clear=function(t) for k in pairs(t) do t[k]=nil end end
        ''')
        cls.h.load_class('ScrollingType')
        cls.h.load_class('ScrollItem')
        cls.h.load_class('RecycleScrollView', {'Refresh', 'SetViewportBounds', 'CalculateRowIndex', 'CalculateRowCount'})
        cls.h.lua.execute('''
            ScrollItem=function() return setmetatable({}, {__index=_ScrollItem}) end
        ''')

    def setUp(self):
        self.h.lua.execute('''
            r=_RecycleScrollView; r.ActiveCells={}; r.TotalCount=7; r.CrossAxisItemCount=3
            r.ScrollingType=_ScrollingType.Vertical; r.ChildAlignmentType=0
            r.Padding=Vector4(0,0,0,0); r.Spacing=Vector2(0,0)
            r.ViewPort={UITransformComponent={RectSize=Vector2(250.5,250.5)}}
            r.Item={UITransformComponent={RectSize=Vector2(100.25,100.25),Pivot=Vector2(.5,.5)}}
            r.TotalContentSize=Vector2(100,100); r:SetViewportBounds()
            r.ScrolledContentBoundsMin=Vector2(0,0)
            r.HorizontalBar=nil; r.VerticalBar=nil; r.onUpdateCell=nil
            cells={}
            r.GetOrCreateItem=function(_,index)
                local e={Enable=false,UITransformComponent={
                    RectSize=r.Item.UITransformComponent.RectSize,Pivot=r.Item.UITransformComponent.Pivot}}
                function e:SetEnable(enabled) self.Enable=enabled end
                cells[index]=e; return e
            end
        ''')

    def test_row_indices_are_defined_for_every_column_and_partial_last_row(self):
        self.h.lua.execute('''
            assert(r:CalculateRowIndex(0)==0)
            for columns=1,8 do
                r.CrossAxisItemCount=columns
                for index=1,19 do
                    assert(r:CalculateRowIndex(index)==math.floor((index-1)/columns))
                end
            end
        ''')

    def test_alignment_division_selects_all_nine_alignment_cells(self):
        self.h.lua.execute('''
            for alignment=0,8 do
                r.ChildAlignmentType=alignment
                assert(r:GetStartOffset(100,_ScrollingType.Horizontal)==150.5*(alignment%3)*.5)
                assert(r:GetStartOffset(100,_ScrollingType.Vertical)==150.5*math.floor(alignment/3)*.5)
            end
        ''')

    def check_refresh(self, horizontal):
        self.h.lua.globals().horizontal = horizontal
        self.h.lua.execute('''
            r.ScrollingType=horizontal and _ScrollingType.Horizontal or _ScrollingType.Vertical
            r:Refresh(true)
            assert(#r.ActiveCells==9 and #cells==9)
            for index=1,9 do
                local row=math.floor((index-1)/3); local cross=(index-1)%3
                local p=cells[index].UITransformComponent.anchoredPosition
                local expectedX=(horizontal and row or cross)*100.25+50.125
                local expectedY=-(horizontal and cross or row)*100.25-50.125
                assert(p.x==expectedX and p.y==expectedY)
                assert(cells[index].Enable==(index<=7))
                assert(r.ActiveCells[index].CurrentIndex==index)
            end
            assert(r.ActiveContentAreaSize==300.75)
        ''')

    def test_vertical_refresh_keeps_partial_row_and_fractional_geometry(self):
        self.check_refresh(False)

    def test_horizontal_refresh_keeps_partial_row_and_fractional_geometry(self):
        self.check_refresh(True)

    def test_invalid_cell_extent_preserves_existing_cells(self):
        self.h.lua.execute('''
            local kept={Enable=true,SetEnable=function(self,value) self.Enable=value end}
            r.ActiveCells={{Entity=kept}}
            r.Item.UITransformComponent.RectSize.y=0
            r:Refresh(true)
            assert(#r.ActiveCells==1 and r.ActiveCells[1].Entity==kept and kept.Enable)
            assert(#cells==0)
        ''')

    def test_recycle_roundtrip_preserves_fractional_span_and_cell_indices(self):
        self.h.lua.execute('''
            r.TotalCount=40; r.Item.UITransformComponent.RectSize=Vector2(100.125,100.125)
            r:Refresh(true)
            assert(#r.ActiveCells==12 and r.ActiveContentAreaSize==400.5)
            local origin=cells[1].UITransformComponent.anchoredPosition.y
            assert(r:MoveContent(_ScrollingType.Vertical,Vector2(0,100.25)))
            assert(r.ActiveCells[1].CurrentIndex==13)
            assert(cells[1].UITransformComponent.anchoredPosition.y==origin+100.25-400.5)
            assert(r:MoveContent(_ScrollingType.Vertical,Vector2(0,-100.25)))
            assert(r.ActiveCells[1].CurrentIndex==1)
            assert(cells[1].UITransformComponent.anchoredPosition.y==origin)
        ''')

    def test_growing_an_exactly_fitting_list_keeps_finite_positions(self):
        # Dispatch roster (2026-10-11): two 222-high rows plus 8/8 padding fill the 460 viewport exactly, so the
        # previous scroll extent was 0. Scouting a ninth member then divided 0/0 and wrote NaN cell positions.
        self.h.lua.execute('''
            r.CrossAxisItemCount=4; r.TotalCount=8; r.Padding=Vector4(0,8,0,8)
            r.ViewPort.UITransformComponent.RectSize=Vector2(1033.9,460)
            r.Item.UITransformComponent.RectSize=Vector2(232,222)
            r:SetViewportBounds(); r:Refresh(true)
            r.TotalCount=12; r:Refresh(false)
            local function finite(value) return value==value and value~=math.huge and value~=-math.huge end
            assert(finite(r.ScrolledContentBoundsMin.y) and finite(r.ScrolledContentBoundsMax.y))
            for index, cell in pairs(cells) do
                local p=cell.UITransformComponent.anchoredPosition
                assert(finite(p.x) and finite(p.y), 'cell ' .. index .. ' y=' .. tostring(p.y))
            end
            assert(cells[1].UITransformComponent.anchoredPosition.y==-8-111)
        ''')

    def test_wheel_router_scrolls_the_list_under_the_cursor(self):
        # Playtest 2026-10-11: cards took the pointer, so the roster wheel worked only between cards, and engine
        # ScrollLayoutGroup/GridView lists never reacted to the wheel. ScrollLogic routes every notch to the list whose
        # rectangle holds the cursor (highest UIGroup, then the smallest list), UI_WHEEL_SCROLL_STEP units per notch.
        self.h.load_class('ScrollLogic', {'WheelTargetAt', 'ScrollAt', 'RegisterWheelRecycler'})
        self.h.lua.execute('''
            local s=_ScrollLogic
            s.WheelRecyclers=nil
            UITransformAxis={Horizontal=0,Vertical=1}
            GridViewFixedType={ColumnCountFixed=0,RowCountFixed=1}
            LayoutGroupType={Horizontal=0,Vertical=1,Grid=2}
            isvalid=function(v) return v~=nil end
            _UIPresentationRuleCatalogLogic={GetNumber=function(_,id) assert(id=='UI_WHEEL_SCROLL_STEP') return 480 end}
            _UILogic={ScreenToLocalUIPosition=function(_,p,t) return Vector2(p.x-t.center.x,p.y-t.center.y) end,
                GetSiblingIndex=function(_,t) return t.sibling end}
            local function children(list) return {ToTable=function() return list end} end
            local function rect(cx,cy,w,h) return {center=Vector2(cx,cy),RectSize=Vector2(w,h),Pivot=Vector2(.5,.5)} end
            local function group(order) return {UIGroupComponent={GroupOrder=order},UITransformComponent={sibling=order}} end
            local base, modal = group(1), group(5)
            dragged={}
            local recyclerEntity={Id='r',Path='/ui/Base/List',EnabledInHierarchy=true,Parent=base,UITransformComponent=rect(0,0,400,400),
                RecycleScrollView={IsScrollable=true,IsPressed=false,ScrollSensitivity=1,ScrollingType=_ScrollingType.Vertical,
                    OnDrag=function(_,dir) table.insert(dragged,dir.y) end}}
            normalized=0.25
            local function scroller() return {Enable=true,UseScroll=true,
                GetScrollNormalizedPosition=function() return normalized end,
                SetScrollNormalizedPosition=function(_,axis,value) assert(axis==UITransformAxis.Vertical) normalized=value end} end
            local grid=scroller(); grid.TotalCount=12; grid.FixedCount=2; grid.FixedType=GridViewFixedType.ColumnCountFixed
            grid.CellSize=Vector2(100,100); grid.Spacing=Vector2(0,0); grid.Padding={top=0,bottom=0,left=0,right=0}
            local gridEntity={Id='g',Path='/ui/Modal/Grid',EnabledInHierarchy=true,Parent=modal,UITransformComponent=rect(500,0,200,240),
                GridViewComponent=grid}
            local layout=scroller(); layout.Type=LayoutGroupType.Vertical; layout.Spacing=0; layout.Padding={top=0,bottom=0,left=0,right=0}
            local text={Enable=true,UITransformComponent={RectSize=Vector2(300,1000)}}
            local layoutEntity={Id='l',Path='/ui/Base/Info',EnabledInHierarchy=true,Parent=base,UITransformComponent=rect(0,0,300,200),
                ScrollLayoutGroupComponent=layout,Children=children({text})}
            _EntityService={GetEntityByPath=function() return {Children=children({{GetChildComponentsByTypeName=function(_,name)
                if name=='GridViewComponent' then return {{Entity=gridEntity}} end
                return {{Entity=layoutEntity}} end}})} end}
            s.WheelNatives=nil
            s:RegisterWheelRecycler(recyclerEntity)
            -- Over a card of the base list but inside the smaller native panel: the smaller list takes the notch.
            assert(s:ScrollAt(Vector2(0,0),-1)=='/ui/Base/Info')
            assert(math.abs(normalized-(0.25+480/800))<1e-9, tostring(normalized))
            -- Outside the native panel, the recycler under the cursor moves 480 units down.
            assert(s:ScrollAt(Vector2(0,150),-1)=='/ui/Base/List' and dragged[1]==480)
            -- The modal grid (higher UIGroup) wins wherever it overlaps; normalized clamps at the end.
            normalized=0.9
            assert(s:ScrollAt(Vector2(500,0),-1)=='/ui/Modal/Grid' and normalized==1)
            -- Native input locks apply to wheel routing too: a background screen must not scroll under a modal.
            base.CanvasGroupComponent={Enable=true,Interactable=false,BlocksRaycasts=true}
            local before=normalized
            assert(s:ScrollAt(Vector2(0,150),-1)=='', 'wheel bypassed parent input lock')
            assert(normalized==before and #dragged==1)
            base.CanvasGroupComponent.Interactable=true
            base.CanvasGroupComponent.BlocksRaycasts=false
            assert(s:ScrollAt(Vector2(0,150),-1)=='', 'wheel bypassed parent raycast gate')
            base.CanvasGroupComponent.BlocksRaycasts=true
            recyclerEntity.VisibleInHierarchy=false
            assert(s:ScrollAt(Vector2(0,150),-1)=='', 'invisible list consumed the wheel')
            recyclerEntity.VisibleInHierarchy=true
            recyclerEntity.RecycleScrollView.Enable=false
            assert(s:ScrollAt(Vector2(0,150),-1)=='', 'disabled recycler consumed the wheel')
            recyclerEntity.RecycleScrollView.Enable=true
            -- Maker can reorder UI groups without updating GroupOrder; never cache their visual rank.
            gridEntity.UITransformComponent.center=Vector2(0,150)
            assert(s:ScrollAt(Vector2(0,150),-1)=='/ui/Modal/Grid')
            base.UITransformComponent.sibling=6
            assert(s:ScrollAt(Vector2(0,150),-1)=='/ui/Base/List', 'wheel ignored live sibling order')
            gridEntity.UITransformComponent.center=Vector2(500,0)
            -- Hidden, non-overflowing or unpointed lists ignore the wheel.
            gridEntity.EnabledInHierarchy=false
            assert(s:ScrollAt(Vector2(500,0),-1)=='')
            text.UITransformComponent.RectSize=Vector2(300,150)
            recyclerEntity.RecycleScrollView.IsScrollable=false
            assert(s:ScrollAt(Vector2(0,0),-1)=='')
            assert(s:ScrollAt(Vector2(2000,0),-1)=='' and s:ScrollAt(Vector2(0,0),0)=='')
        ''')

    def test_cell_renderer_reentrant_refresh_owns_the_final_cell_set(self):
        self.h.lua.execute('''
            r.TotalCount=40; replaced=false
            r.onUpdateCell=function(index)
                if index==1 and not replaced then
                    replaced=true; r.TotalCount=1; r:Refresh(true)
                end
            end
            r:Refresh(true)
            assert(r.TotalCount==1 and #r.ActiveCells==3 and r.ActiveContentAreaSize==100.25)
            assert(r.ActiveCells[1].Entity==cells[1] and r.ActiveCells[1].CurrentIndex==1)
        ''')

    def test_recycling_aborts_when_cell_renderer_replaces_its_cell_set(self):
        self.h.lua.execute('''
            r.TotalCount=40; r:Refresh(true)
            r.onUpdateCell=function(index)
                if index==13 then r.TotalCount=1; r:Refresh(true) end
            end
            local moved=r:MoveContent(_ScrollingType.Vertical,Vector2(0,100.5))
            assert(not moved and r.TotalCount==1 and #r.ActiveCells==3)
            assert(r.ActiveContentAreaSize==100.25 and r.ActiveCells[1].CurrentIndex==1)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
