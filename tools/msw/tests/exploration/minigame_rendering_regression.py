"""Pixel/animation equivalence and native-write budgets; explicit ports, no Maker claims."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness

FIXTURE = ROOT / "tools/msw/fixtures/minigame_rendering_golden.json"
ART = "ManualExplorationMiningArtLogic"
LOCK = "ManualExplorationLockPresenterLogic"
MINER = "ManualExplorationMiningPresenterLogic"
TIMING = "ManualExplorationMiniGameTimingLogic"
HAZARD = "ManualExplorationMiniGameHazardLogic"


def authored_shapes():
    """The UIBuilder remains the sole reader of structured UI files."""
    script = r"""
    const {UIBuilder}=require('./.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');
    const b=UIBuilder.read('ui/ManualExplorationUI.ui'), shapes=[];
    for(const e of b.listEntities()) {
      if(!e.path.includes('/MiniGamePopup/')||!b.hasComponent(e.path,'MOD.Core.PixelGUIRendererComponent'))continue;
      const path=e.path.slice(0,-7);
      shapes.push({path,polygon:b.getComponent(path,'MOD.Core.PolygonGUIRendererComponent'),
        line:b.getComponent(path,'MOD.Core.LineGUIRendererComponent')});
    }
    console.log('SHAPES='+JSON.stringify(shapes));
    """
    output = subprocess.check_output(["node", "-e", script], cwd=ROOT, text=True, encoding="utf-8")
    return json.loads(output.split("SHAPES=", 1)[1])


class RenderingPort:
    def __init__(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.lua.execute(r'''
            writes={}; atanCalls=0
            local atan=math.atan
            math.atan=function(...) atanCalls=atanCalls+1; return atan(...) end
            function tracked(values)
                return setmetatable({}, {__index=values,__newindex=function(_,key,value)
                    writes[key]=(writes[key] or 0)+1; values[key]=value
                end})
            end
            function Vector2(x,y) return {x=x,y=y} end
            function Vector3(x,y,z) return {x=x,y=y,z=z} end
            function Color(r,g,b,a) return {r=r,g=g,b=b,a=a} end
            function part()
                return tracked({Enable=true, UITransformComponent=tracked({
                    anchoredPosition=Vector2(0,0),RectSize=Vector2(1,1),
                    UIRotation=Vector3(0,0,0),UIScale=Vector3(1,1,1)}),
                    TextGUIRendererComponent=tracked({Text='',FontColor=Color(1,1,1,1)}),
                    AvatarGUIRendererComponent=tracked({FlipX=false})})
            end
            function rasterPart()
                local e=part()
                e.PixelGUIRendererComponent={resets=0,updates=0}
                local raster=e.PixelGUIRendererComponent
                function raster:SetPixels(pixels)
                    assert(#pixels==self.Width*self.Height, 'dense pixel dimensions')
                    self.updates=self.updates+1
                    -- Native rendering consumes the array; keep a copy to expose accidental buffer aliasing.
                    self.pixels={}; for i,v in ipairs(pixels) do self.pixels[i]=v end
                end
                function raster:ResetWithColors(w,h,pixels)
                    self.Width,self.Height=w,h; self.resets=self.resets+1
                    local count=self.updates; self:SetPixels(pixels); self.updates=count
                end
                return e
            end
            function shape(source)
                local e=part(); e.target=rasterPart()
                e.GetChildByName=function(self,name) assert(name=='Pixels'); return self.target end
                local p=source.polygon or source.line
                p.Points={ToTable=function() return p.vertices end}; p.vertices=source.vertices
                if source.polygon then e.PolygonGUIRendererComponent=p else e.LineGUIRendererComponent=p end
                return e
            end
            function pixelSnapshot(e)
                local r,t=e.PixelGUIRendererComponent,e.UITransformComponent
                local palette,ids,byObject,encoded={},{},{},{}
                for i,c in ipairs(r.pixels) do
                    local id=byObject[c]
                    if not id then
                        local key=string.format('%.17g,%.17g,%.17g,%.17g',c.r,c.g,c.b,c.a)
                        id=ids[key]
                        if not id then id=#palette+1; palette[id]=key; ids[key]=id end
                        byObject[c]=id
                    end
                    encoded[i]=string.char(32+id)
                end
                return string.format('%d,%d;%.17g,%.17g;%.17g,%.17g;',r.Width,r.Height,
                    t.anchoredPosition.x,t.anchoredPosition.y,t.RectSize.x,t.RectSize.y)
                    ..table.concat(palette,';')..'\n'..table.concat(encoded)
            end
            parts={}
            _EntityService={GetEntityByPath=function(_,path)
                if not parts[path] then parts[path]=part() end; return parts[path]
            end}
            _ManualExplorationMiniGameMotionLogic={
                FindPart=function(_,path)
                    if not parts[path] then parts[path]=part() end; return parts[path]
                end}
            _ManualExplorationMiniGameTimingLogic={GetTuning=function()return{blueHalf=1.5,greenEdge=8.5,yellowEdge=18.5}end}
            locale='ko'
            _PresentationCopyCatalogLogic={Text=function(_,key)return locale..':'..key end}
            _ManualExplorationMiniGameTimingLogic.Tuning=nil
            _UtilLogic.ElapsedSeconds=0
        ''')
        self.art = self.h.load_class(ART)
        self.lock = self.h.load_class(LOCK)
        self.miner = self.h.load_class(MINER)
        self.lua.execute('_ManualExplorationMiningPresenterLogic.Pose=function() end')

    def digest(self, target):
        text = self.lua.globals().pixelSnapshot(target)
        return hashlib.sha256(text.encode()).hexdigest()

    def static_snapshots(self, shapes):
        cache = self.lua.table()
        result = {}
        for source in shapes:
            source = dict(source)
            primitive = source["polygon"] or source["line"]
            if not primitive:
                continue
            primitive = dict(primitive)
            source["polygon" if source["polygon"] else "line"] = primitive
            source["vertices"] = primitive.pop("Points")
            e = self.lua.globals().shape(self.lua.table_from(source, recursive=True))
            self.art.Rasterize(self.art, e, cache)
            result[source["path"]] = self.digest(e.target)
        return result, len(list(cache.items()))

    def dynamic_snapshots(self):
        result = {}
        e = self.lua.globals().rasterPart()
        self.lua.globals().parts["LockPanel/Track/ZoneRed/Pixels"] = e
        for center in (0, 359.999, 0.001, 90, 180, 270, 17.123456, 66.6, 293.4, 0):
            round_ = self.lua.table_from({"center": center, "layout": {"radius": 146, "width": 60, "span": 360}}, recursive=True)
            self.lock.DrawDial(self.lock, round_, self.lua.eval("_ManualExplorationMiniGameTimingLogic:GetTuning()"))
            result[f"lock:{center}"] = self.digest(e)
        self.lua.execute('arc=part();arc.target=rasterPart();arc.GetChildByName=function(self)return self.target end')
        arc = self.lua.globals().arc
        # Same entity shrinks/grows and revisits targets, exercising buffer tails and cache invalidation.
        for width in (44, 60):
            for center, half in ((0, 45), (-28.35, 16.65), (28.35, 16.65), (0, 7.65),
                                 (-17.125, 1.35), (17.125, 1.35), (0, 45), (0, 45)):
                color = self.lua.globals().Color(.3, .62, 1, 1)
                self.art.DrawArc(self.art, arc, center, half, color, width, 105)
                result[f"arc:{width}:{center}:{half}"] = self.digest(arc.target)
        return result

    def mining_trace(self):
        return self.lua.execute(r'''
            local g=_ManualExplorationMiningPresenterLogic
            local r={phase='ACTIVE',angle=0};local trace={}
            local function snapshot(elapsed)
                g:Frame(r,elapsed)
                local m=g:Part('MiningPanel/Miner').UITransformComponent.anchoredPosition
                local p=g:Part('MiningPanel/Miner/Pickaxe').UITransformComponent
                local e=g:Part('MiningPanel/Arc');local a=e.UITransformComponent
                trace[#trace+1]=string.format('%.17g,%.17g;%.17g,%.17g,%.17g;%.17g,%.17g,%.17g,%.17g;%s;%s',
                    m.x,m.y,p.anchoredPosition.x,p.anchoredPosition.y,p.UIRotation.z,
                    a.anchoredPosition.x,a.anchoredPosition.y,a.UIRotation.z,a.UIScale.x,
                    tostring(e.Enable),tostring(g:Part('MiningPanel/Miner/Avatar').AvatarGUIRendererComponent.FlipX))
            end
            for _,orbit in ipairs({45,-45,-135,-225})do
                r.orbitAngle=orbit;r.phase='ACTIVE'
                for angle=-45,45,3 do r.angle=angle;snapshot(0) end
                r.phase='FEEDBACK';for frame=0,20 do snapshot(frame/60) end
                r.phase='MOVING';for frame=0,30 do
                    local p=math.min(1,frame/60/.48);r.orbitAngle=orbit-90*p*p*(3-2*p);snapshot(frame/60)
                end
            end
            return table.concat(trace,'\n')
        ''')


class MiniGameRenderingRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.shapes = authored_shapes()
        cls.expected = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def test_every_authored_static_raster_matches_preoptimization_pixels(self):
        port = RenderingPort()
        actual, unique = port.static_snapshots(self.shapes)
        self.assertEqual(actual, self.expected["static"])
        self.assertLess(unique, len(actual) - 15, "Repeated arrows and decorations must share preparation work")

    def test_dynamic_pixels_and_crops_match_preoptimization_across_seams(self):
        port = RenderingPort()
        self.assertEqual(port.dynamic_snapshots(), self.expected["dynamic"])
        target = port.lua.globals().parts["LockPanel/Track/ZoneRed/Pixels"]
        self.assertEqual(target.PixelGUIRendererComponent.resets, 1)
        self.assertGreater(target.PixelGUIRendererComponent.updates, 0)

    def test_mining_geometry_and_strike_animation_match_every_sample(self):
        port = RenderingPort()
        digest = hashlib.sha256(port.mining_trace().encode()).hexdigest()
        self.assertEqual(digest, self.expected["miningTrace"])

    def test_lock_cache_tracks_geometry_tuning_and_recreated_surface(self):
        port = RenderingPort()
        port.lua.execute('''
            local art=_ManualExplorationLockPresenterLogic
            local key='LockPanel/Track/ZoneRed/Pixels'
            parts[key]=rasterPart()
            local r={center=359.999,layout={radius=146,width=60,span=360}}
            art:DrawDial(r, _ManualExplorationMiniGameTimingLogic:GetTuning());local first=parts[key].PixelGUIRendererComponent
            art:DrawDial(r, _ManualExplorationMiniGameTimingLogic:GetTuning());assert(first.resets==1 and first.updates==0)
            parts[key]=rasterPart();art:DrawDial(r, _ManualExplorationMiniGameTimingLogic:GetTuning())
            assert(parts[key].PixelGUIRendererComponent.resets==1, 'new entity needs full initialization')
            r.layout.radius=120;art:DrawDial(r, _ManualExplorationMiniGameTimingLogic:GetTuning())
            assert(parts[key].PixelGUIRendererComponent.Width==302)
            local before=pixelSnapshot(parts[key])
            _ManualExplorationMiniGameTimingLogic.GetTuning=function()
                return{blueHalf=3,greenEdge=10,yellowEdge=20}
            end
            art:DrawDial(r, _ManualExplorationMiniGameTimingLogic:GetTuning());assert(pixelSnapshot(parts[key])~=before, 'tuning participates in the cache key')
            art:OnEndPlay()
            assert(art._T.pixels==nil and art._T.buckets==nil and art._T.target==nil)
        ''')

    def test_unchanged_arc_reuses_pixels_and_geometry_and_releases_on_end(self):
        port = RenderingPort()
        port.dynamic_snapshots()
        port.lua.execute('''
            local art=_ManualExplorationMiningArtLogic
            local raster=arc.target.PixelGUIRendererComponent
            local calls,angles=raster.resets+raster.updates,atanCalls
            for i=1,120 do art:DrawArc(arc,0,45,Color(.3,.62,1,1),60,105) end
            assert(raster.resets+raster.updates==calls and atanCalls==angles)
            art:DrawArc(arc,0,45,Color(.86,.3,.27,1),60,105)
            assert(raster.updates>0 and atanCalls==angles, 'color changes reuse angular geometry')
            art:OnEndPlay();assert(art._T.arcs==nil and art._T.arcGeometry==nil)
            art:DrawArc(arc,0,45,Color(.3,.62,1,1),60,105)
            assert(atanCalls>angles, 'new session must rebuild transient geometry')
        ''')

    def test_active_mining_only_updates_moving_pickaxe(self):
        port = RenderingPort()
        port.lua.execute('''
            writes={};local r={phase='ACTIVE',angle=-45,orbitAngle=45}
            local g=_ManualExplorationMiningPresenterLogic
            g:Frame(r,0);writes={}
            for i=1,120 do r.angle=-45+i*.5;g:Frame(r,0) end
            assert((writes.anchoredPosition or 0)==0 and (writes.FlipX or 0)==0)
            assert((writes.UIScale or 0)==0 and (writes.Enable or 0)==0)
            assert(writes.UIRotation==120, 'keep every visible pickaxe frame')
        ''')

    def test_arrow_hud_keeps_each_timer_frame_and_updates_score_on_change(self):
        port = RenderingPort()
        port.h.load_class(TIMING, {"SetLabel", "SetProgress", "Feedback"})
        port.h.load_class(HAZARD, {"Install", "GetContext", "UpdateArrowHud", "UpdateArrowWarning"})
        port.lua.execute('''
            local g=_ManualExplorationMiniGameHazardLogic
            g.Tuning={telegraph=.7}
            local score=tracked({Text=''});local hits=0
            g:Install('default',{MiniGameScore=score,GetMiniGameHits=function()return hits end,
                GetActiveActivity=function()return{displayUnits={minigameScoreMax=100}}end})
            local state={elapsed=0,round={duration=6,hitPenalty=20}}
            local timing=_ManualExplorationMiniGameTimingLogic
            local scoreWrites=0;local previous=score.Text
            for frame=0,120 do
                state.elapsed=frame/60;g:UpdateArrowHud('default',state)
                if score.Text~=previous then scoreWrites=scoreWrites+1;previous=score.Text end
                assert(_ManualExplorationMiniGameMotionLogic:FindPart('RoundText').TextGUIRendererComponent.Text==
                    'ko:ui.minigame.arrow_time  '..string.format('%.2f',6-state.elapsed)..'s')
            end
            assert(scoreWrites==1 and score.Text=='ko:ui.minigame.arrow_score  100')
            hits=1;g:UpdateArrowHud('default',state);assert(score.Text=='ko:ui.minigame.arrow_score  80')
            locale='en';g:UpdateArrowHud('default',state);assert(score.Text=='en:ui.minigame.arrow_score  80')
            local arrow={warning=part(),position=Vector2(123,45),rotation=37,delay=.7}
            for frame=0,120 do
                arrow.delay=math.max(0,.7-frame/60);g:UpdateArrowWarning(arrow,frame/60)
                local visible=arrow.delay>0 and math.floor(frame/60*10)%3~=2
                assert(arrow.warning.Enable==visible)
                if visible then assert(arrow.warning.UITransformComponent.UIRotation.z==37) end
            end
            writes={};for frame=121,180 do g:UpdateArrowWarning(arrow,frame/60) end
            assert(next(writes)==nil, 'invisible warning must not dirty the canvas')
        ''')


if __name__ == "__main__":
    unittest.main(verbosity=2)
