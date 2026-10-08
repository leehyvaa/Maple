"""Execute icon binding/recycling and check measured art remains inside its rect."""
import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness

spec = importlib.util.spec_from_file_location('icon_fit_generator', ROOT / 'tools/msw/builders/generate_item_icon_fit.py')
generator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(generator)


class ItemIconFitRegression(unittest.TestCase):
    def test_generated_profiles_match_the_current_sources(self):
        self.assertEqual(generator.OUTPUT.read_text(encoding='utf-8'), generator.generate())
        data = generator.profiles()
        self.assertGreater(len(data), 0)
        for scale, item in data.values():
            self.assertGreater(scale, 1)
            self.assertLessEqual(scale, 2.5)
        self.assertNotIn('c130376b92de47fbb51719e7f2c3d733', data)  # official low ore

    def test_real_generic_binder_grows_lava_and_resets_a_recycled_ore(self):
        h = create_harness()
        h.load_class('ItemIconFitLogic')
        h.load_class('SkillStoneIconPresentationLogic', {'Clear', 'Apply'})
        h.lua.execute('''
            Vector2=function(x,y)return {x=x,y=y}end
            isvalid=function(v)return type(v)=='table' end
            _GrowthItemCatalogLogic={GetSkillStoneVisual=function()return nil end}
            local renderer={ImageRUID={DataId='ae38bb2e6972482581967a1335bb317d'},LocalScale=Vector2(1,1)}
            local icon={SpriteGUIRendererComponent=renderer,UITransformComponent={RectSize=Vector2(84,84)},
                GetChildByName=function()return nil end}
            assert(not _SkillStoneIconPresentationLogic:Apply(icon,'MAT_LAVA_ESSENCE'))
            assert(math.abs(renderer.LocalScale.x-1.452)<0.000001)
            assert(renderer.LocalScale.x==renderer.LocalScale.y)
            assert(icon.UITransformComponent.RectSize.x==84 and renderer.ImageRUID.DataId=='ae38bb2e6972482581967a1335bb317d')
            renderer.ImageRUID.DataId='c130376b92de47fbb51719e7f2c3d733'
            assert(not _SkillStoneIconPresentationLogic:Apply(icon,'low_ore'))
            assert(renderer.LocalScale.x==1 and renderer.LocalScale.y==1)
            renderer.ImageRUID.DataId='';_ItemIconFitLogic:Apply(renderer)
            assert(renderer.LocalScale.x==1)
        ''')

    def test_lava_visible_edges_keep_six_percent_margin(self):
        from PIL import Image
        with Image.open(ROOT / 'Assets/UI/ItemIcons/MAT_LAVA_ESSENCE.png') as image:
            width, height = image.size
            left, top, right, bottom = image.convert('RGBA').getchannel('A').point(lambda a: 255 if a >= 2 else 0).getbbox()
        scale = generator.profiles()['ae38bb2e6972482581967a1335bb317d'][0]
        for edge in [left / width - .5, right / width - .5, top / height - .5, bottom / height - .5]:
            self.assertLessEqual(abs(edge * scale), .440001)
        self.assertGreater((bottom-top)/height*scale, .85)


if __name__ == '__main__':
    unittest.main(verbosity=2)
