"""Coverage at solid fog row boundaries, reproduced in Maker with a 0.13px downward sweep.

This checks the geometry contract, not a simulated MSW renderer. Maker A/B/A capture separately
established that touching solid rectangles flash at fractional camera positions and vertical overlap
removes the flash. Soft marching-square tiles must retain their authored size and alpha profile.
"""
import unittest

import map_fog_cell_pool_regression as pool_fixture


class MapFogRowSeamRegression(unittest.TestCase):
    def setUp(self):
        pool_fixture.MapFogCellPoolRegression.setUp(self)
        self.h.lua.execute('''
            local F=_ManualExplorationFogPresenterLogic
            F:Sync('row-seam', {graph={graphId='vertical',
                nodeLayout={A={x=0,y=-500}},edgeOrder={}}}, {nodeId='A',visited={A=true}})
        ''')

    def test_solid_rows_and_bands_overlap_through_fractional_downward_walk(self):
        self.h.lua.execute('''
            local F=_ManualExplorationFogPresenterLogic
            local bleed=fogNumbers.MAP_FOG_ROW_BLEED
            assert(bleed>0, 'authored solid-row bleed must cover rasterization rounding')
            local function checkCoverage()
                local intervals={}
                local probeX=fogNumbers.MAP_FOG_FAR_EXTENT/2
                local function add(e)
                    if not e.Enable then return end
                    local tr=e.UITransformComponent
                    local p,s=tr.anchoredPosition,tr.RectSize
                    if p.x-s.x/2<=probeX and probeX<=p.x+s.x/2 then
                        intervals[#intervals+1]={lo=p.y-s.y/2-F.CameraFocus.y,
                            hi=p.y+s.y/2-F.CameraFocus.y}
                    end
                end
                for _,pool in pairs(F.RowPools) do
                    for _,slot in ipairs(pool.Solid or {}) do add(slot.entity) end
                end
                for _,slot in pairs(F.Bands) do add(slot.entity) end
                table.sort(intervals,function(a,b) return a.lo<b.lo end)
                assert(#intervals==F.MaxJ-F.MinJ+4, 'every grid row plus two bands is covered')
                for i=2,#intervals do
                    assert(intervals[i-1].hi-intervals[i].lo>=2*bleed-0.000001,
                        'adjacent solid rows/bands merely touch and may expose the terrain')
                end
            end
            F:BeginWalk(Vector2(0,-500))
            local firstMin=F.MinJ
            for n=1,480 do
                F:ApplyCamera(Vector2(0,-500-n*0.13))
                checkCoverage()
            end
            for n=1,180 do
                F:ApplyCamera(Vector2(0,-562.4-n*4.7))
                checkCoverage()
            end
            assert(F.MinJ<firstMin, 'the walk must generate new lower rows and move the lower band')
            F:EndWalk()
        ''')

    def test_soft_tiles_and_fractional_camera_keep_their_original_geometry(self):
        self.h.lua.execute('''
            local F=_ManualExplorationFogPresenterLogic
            F:ApplyCamera(Vector2(0.37,-521.06))
            local offset=F.FogLayer.UITransformComponent.anchoredPosition
            assert(offset.x==-0.37 and offset.y==521.06, 'camera must not snap to pixels')
            local soft=0
            for _,pool in pairs(F.RowPools) do
                for shape,slots in pairs(pool) do
                    if shape~='Solid' then
                        for _,slot in ipairs(slots) do
                            local tr=slot.entity.UITransformComponent
                            assert(tr.RectSize.x==F.CellSize and tr.RectSize.y==F.CellSize,
                                'soft tiles must not overlap or stretch their alpha gradients')
                            soft=soft+1
                        end
                    end
                end
            end
            assert(soft>0)
        ''')

    def test_light_breath_scales_one_layer_and_bands_meet_the_hole_exactly(self):
        # 2026-10-25: resizing the six parts every frame let the hole and its bands land a radius step apart, which
        # flashed a line the width of the circle; a 0.5px overlap then doubled the translucent shadow into dark
        # stacked boxes. The parts are laid out once with edge pivots (shared edges exactly r, no overlap) and the
        # breath only scales their common layer.
        self.h.lua.execute('''
            local F=_ManualExplorationFogPresenterLogic
            _ClientDisplaySettingsLogic.IsReducedMotion=function() return false end
            fogNumbers.MAP_FOG_LIGHT_BREATH=0.02;fogNumbers.MAP_FOG_LIGHT_BREATH_SECONDS=3.2
            local radii={}
            local function lo(tr,axis) return tr.anchoredPosition[axis]-tr.Pivot[axis]*tr.RectSize[axis] end
            local function hi(tr,axis) return lo(tr,axis)+tr.RectSize[axis] end
            local base=math.floor(fogNumbers.MAP_FOG_LIGHT_RADIUS+0.5)
            local layer=F.LightLayer.UITransformComponent
            for n=1,400 do
                F.LightElapsed=n*0.016
                F:ApplyLight(true)
                local p=F.LightParts
                local hole=p.Hole.UITransformComponent
                local r=hole.RectSize.x/2
                assert(r==base, 'the breath must not resize the parts')
                assert(layer.UIScale.x==layer.UIScale.y and math.abs(layer.UIScale.x-1)<=0.02+1e-9)
                radii[layer.UIScale.x]=true
                local top,bottom=p.Top.UITransformComponent,p.Bottom.UITransformComponent
                local left,right=p.Left.UITransformComponent,p.Right.UITransformComponent
                assert(lo(top,'y')==hi(hole,'y') and hi(bottom,'y')==lo(hole,'y'), 'top/bottom bands must meet the hole exactly')
                assert(hi(left,'x')==lo(hole,'x') and lo(right,'x')==hi(hole,'x'), 'side bands must meet the hole exactly')
                assert(lo(top,'x')==hi(left,'x') and hi(top,'x')==lo(right,'x'), 'top band must fill the column between the sides')
                assert(lo(bottom,'x')==hi(left,'x') and hi(bottom,'x')==lo(right,'x'), 'bottom band must fill the column between the sides')
                assert(p.Glow.UITransformComponent.RectSize.x==2*r)
            end
            local count=0
            for _ in pairs(radii) do count=count+1 end
            assert(count>3, 'the breath must actually change the layer scale in this sweep')
        ''')

    def test_reused_rectangle_tracks_the_authored_bleed(self):
        self.h.lua.execute('''
            local F=_ManualExplorationFogPresenterLogic
            local slot={entity=F:NewCell('Solid','coverage-cache')}
            local op={shape='Solid',x0=-300,x1=300,turn=0}
            F:ApplyCell(slot,op,0,F.CellSize)
            local height=slot.entity.UITransformComponent.RectSize.y
            fogNumbers.MAP_FOG_ROW_BLEED=fogNumbers.MAP_FOG_ROW_BLEED/2
            F:ApplyCell(slot,op,0,F.CellSize)
            local changed=slot.entity.UITransformComponent.RectSize.y
            assert(changed==F.CellSize+2*fogNumbers.MAP_FOG_ROW_BLEED)
            assert(changed<height, 'cached signature must include the rendered rectangle height')
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
