"""Exercise the authored adaptive loading methods with controlled viewport/preload timing."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools" / "msw"))
from mlua_test_harness import create_harness


class LoadingResolutionRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class("IllustratedLoadingLogic")
        self.lua = self.h.lua
        self.lua.execute('''
            function DataRef(id) return {DataId=id} end
            function Vector2(x,y) return {x=x,y=y} end
            PreloadResultStatus={Success=1,Failure=2}
            _UILogic={ScreenWidth=960,ScreenHeight=540}
            loads={}
            _ResourceService={PreloadAsync=function(self,ids,done)
                table.insert(loads,{ids=ids,done=done})
            end}
            _UITransitionStatusLogic={SetBusy=function() end,IsBusy=function() return false end}
            _PresentationCopyCatalogLogic={Text=function(self,key) return key end}
            a=_IllustratedLoadingLogic
            a.Themes={FOREST={ruid='original',phoneRuid='phone',tabletRuid='tablet',nameKey='forest'}}
            a.TipPools={FOREST={'forest-tip'},COMMON={'common-tip'}}
            a.Artwork={Enable=true,ImageRUID=DataRef('old')}
            a.Canvas={};a.Root={};a.Caption={};a.Tip={};a.Percent={};a.BarTransform={}
            -- Native startup-overlay components are separate from the artwork under test.
            a.StartupBlackout={Enable=false};a.StartupBlackoutCanvas={GroupAlpha=0}
            function finish(index,success)
                local values={}
                for i=1,#loads[index].ids do values[i]=success and 1 or 2 end
                loads[index].done(values)
            end
            function begin(width,height)
                _UILogic.ScreenWidth=width;_UILogic.ScreenHeight=height
                a:Begin('MANUAL','FOREST','ticket')
            end
            function tick(width,height,delta)
                _UILogic.ScreenWidth=width;_UILogic.ScreenHeight=height
                a:TickArtworkResolution(delta or 0.2,width,height)
            end
        ''')

    def test_lower_resolution_preference_hysteresis_and_minimized_window(self):
        self.lua.execute('''
            assert(a:ResolveArtworkTier(1440,900,'')=='PHONE')
            assert(a:ResolveArtworkTier(1600,900,'')=='TABLET')
            assert(a:ResolveArtworkTier(3840,2160,'')=='ORIGINAL')
            assert(a:ResolveArtworkTier(1920,1080,'')=='ORIGINAL')
            assert(a:ResolveArtworkTier(1920,1000,'')=='TABLET')
            assert(a:ResolveArtworkTier(1800,1100,'TABLET')=='TABLET')
            assert(a:ResolveArtworkTier(1800,1100,'ORIGINAL')=='ORIGINAL')
            assert(a:ResolveArtworkTier(1600,900,'ORIGINAL')=='TABLET')
            assert(a:ResolveArtworkTier(960,540,'ORIGINAL')=='PHONE')
            assert(a:ResolveArtworkTier(2560,600,'')=='PHONE')
            assert(a:ResolveArtworkTier(1500,1000,'PHONE')=='PHONE')
            assert(a:ResolveArtworkTier(1400,1000,'TABLET')=='TABLET')
            assert(a:ResolveArtworkTier(1200,800,'TABLET')=='PHONE')
            assert(a:ResolveArtworkTier(0,0,'TABLET')=='TABLET')
        ''')

    def test_fullscreen_original_and_resize_between_all_three_tiers(self):
        self.lua.execute('''
            begin(1920,1080);finish(1,true)
            assert(a.ArtworkTier=='ORIGINAL' and a.Artwork.ImageRUID.DataId=='original')
            tick(1600,900);tick(1600,900);tick(1600,900)
            assert(a.Artwork.ImageRUID.DataId=='original')
            finish(2,true);assert(a.ArtworkTier=='TABLET')
            tick(960,540);tick(960,540);tick(960,540);finish(3,true)
            assert(a.ArtworkTier=='PHONE')
            tick(1920,1080);tick(1920,1080);tick(1920,1080);finish(4,true)
            assert(a.ArtworkTier=='ORIGINAL' and a.Artwork.ImageRUID.DataId=='original')
        ''')

    def test_initial_image_waits_for_preload_and_uses_selected_copy(self):
        self.lua.execute('''
            begin(1600,900)
            assert(loads[1].ids[1]=='tablet' and not a.Artwork.Enable)
            assert(not a.AssetsReady)
            finish(1,true)
            assert(a.AssetsReady and a.Artwork.Enable)
            assert(a.Artwork.ImageRUID.DataId=='tablet')
        ''')

    def test_drag_debounce_and_preload_preserve_image_and_progress(self):
        self.lua.execute('''
            begin(1600,900);finish(1,true)
            a.VisibleElapsed=2.75;a.TipKey='chosen';a.Percent.Text='60%'
            tick(1200,700);tick(1100,650);tick(960,540)
            tick(960,540)
            assert(#loads==1)
            tick(960,540)
            assert(#loads==2 and a.Artwork.ImageRUID.DataId=='tablet')
            finish(2,true)
            assert(a.Artwork.ImageRUID.DataId=='phone' and a.ArtworkTier=='PHONE')
            assert(a.VisibleElapsed==2.75 and a.TipKey=='chosen' and a.Percent.Text=='60%')
        ''')

    def test_stale_resize_callback_and_new_session_do_not_overwrite(self):
        self.lua.execute('''
            begin(960,540);finish(1,true)
            tick(1600,900);tick(1600,900);tick(1600,900)
            assert(#loads==2)
            tick(960,540);finish(2,true)
            assert(a.Artwork.ImageRUID.DataId=='phone')
            tick(1600,900);tick(1600,900);tick(1600,900)
            assert(#loads==3)
            a:Cancel('TEST');begin(960,540);finish(4,true);finish(3,true)
            assert(a.Artwork.ImageRUID.DataId=='phone')
        ''')

    def test_viewport_change_before_poll_and_reveal_reject_swap(self):
        self.lua.execute('''
            begin(960,540);finish(1,true)
            tick(1600,900);tick(1600,900);tick(1600,900)
            _UILogic.ScreenWidth=960;finish(2,true)
            assert(a.Artwork.ImageRUID.DataId=='phone')
            tick(1600,900)
            a.Revealing=true;finish(3,true)
            assert(a.Artwork.ImageRUID.DataId=='phone')
        ''')

    def test_failure_keeps_image_and_throttles_retries(self):
        self.lua.execute('''
            begin(960,540);finish(1,true)
            tick(1600,900);tick(1600,900);tick(1600,900);finish(2,false)
            assert(a.Artwork.ImageRUID.DataId=='phone' and a.AssetsReady)
            for i=1,5 do tick(1600,900) end
            assert(#loads==2)
            tick(1600,900,1.1)
            assert(#loads==3)
            finish(3,true);assert(a.Artwork.ImageRUID.DataId=='tablet')
        ''')

    def test_inactive_or_unready_loading_does_not_request_variants(self):
        self.lua.execute('''
            begin(960,540)
            for i=1,4 do tick(1600,900) end
            assert(#loads==1)
            finish(1,true);a:Cancel('TEST')
            for i=1,4 do tick(1600,900) end
            assert(#loads==1)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
