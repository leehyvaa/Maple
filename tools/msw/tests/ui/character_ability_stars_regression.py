"""Run authored rating/recycled-card presenters against client entity ports."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class AbilityStarsTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('PresentationCopyCatalogLogic', {'FormatLegacy'})
        self.h.load_class('CharacterAbilityStarPresenterLogic')
        self.h.load_class('ExpeditionDispatchRosterPresenterLogic', {'ApplyRosterCard', 'ApplyCharacterDetail', 'ResolveColor'})
        self.lua = self.h.lua
        self.lua.execute('''
            function isvalid(e) return type(e)=='table' end
            function Color(r,g,b,a) return {r=r,g=g,b=b,a=a} end
            Color=setmetatable({white={r=1,g=1,b=1,a=1}}, {__call=function(_,...) return {r=select(1,...),g=select(2,...),b=select(3,...),a=select(4,...)} end})
            function DataRef(id) return {DataId=id} end
            ImageType={Simple=0,Filled=3};FillMethodType={Horizontal=0};PreserveSpriteType={None=0}
            _PresentationAssetCatalogLogic={GetRuid=function(_,key) return key end}
            _LocalizationService={SmartFormat=function(_,template,...)
                local args={...}
                return (template:gsub('{(%d+)}',function(index) return tostring(args[tonumber(index)+1]) end))
            end}
            _PresentationCopyCatalogLogic={FormatLegacy=_PresentationCopyCatalogLogic.FormatLegacy,FormatText=_PresentationCopyCatalogLogic.FormatText,Text=function(_,key)
                if key=='ui.character.rating.values' then return 'Ability %s / Potential %s' end
                if key=='ui.character.rating.promotion' then return 'Promotion %s' end
                return key
            end}
            _ExpeditionPresentationRuleCatalogLogic={GetColor=function() return {r=1,g=1,b=1,a=1} end}
            function entity()
                local e={Enable=true,children={},SpriteGUIRendererComponent={},TextGUIRendererComponent={},ButtonComponent={}}
                function e:GetChildByName(key) return self.children[key] end
                return e
            end
            function rating()
                local root=entity()
                for i=1,5 do
                    local star=entity();root.children['Star'..i]=star
                    star.children.Current=entity();star.children.Potential=entity();star.children.Unavailable=entity()
                end
                root.children.Values=entity();root.children.Label=entity()
                return root
            end
            root=rating();p=_CharacterAbilityStarPresenterLogic
            function canvasFill(i,kind) return root.children['Star'..i].children[kind].SpriteGUIRendererComponent.FillAmount end
            function fill(i,kind)
                local amount=canvasFill(i,kind)
                if amount==0 or amount==1 then return amount end
                return (amount*1254-87)/1080
            end
            function visible(i,kind) return root.children['Star'..i].children[kind].Enable end
            function near(a,b) return math.abs(a-b)<0.0000001 end
        ''')

    def test_example_50_90_has_two_and_half_gold_four_and_half_outline(self):
        self.lua.execute('''
            p:Render(root,{ability=50,potential=90})
            assert(fill(1,'Current')==1 and fill(2,'Current')==1 and near(fill(3,'Current'),.5))
            assert(not visible(4,'Current') and not visible(5,'Current'))
            assert(fill(4,'Potential')==1 and near(fill(5,'Potential'),.5))
            assert(root.children.Values.TextGUIRendererComponent.Text=='Ability 50 / Potential 90')
        ''')

    def test_one_point_growth_is_not_rounded_to_half_stars(self):
        self.lua.execute('''
            p:Render(root,{ability=58,potential=93});assert(near(fill(3,'Current'),.9))
            p:Render(root,{ability=59,potential=93});assert(near(fill(3,'Current'),.95))
            assert(near(fill(5,'Potential'),.65))
            assert(root.children.Values.TextGUIRendererComponent.Text=='Ability 59 / Potential 93')
        ''')

    def test_recycled_high_to_low_cell_clears_every_previous_fill(self):
        self.lua.execute('''
            p:Render(root,{ability=100,potential=100})
            p:Render(root,{ability=1,potential=10})
            assert(near(fill(1,'Current'),.05) and near(fill(1,'Potential'),.5))
            for i=2,5 do assert(fill(i,'Current')==0 and fill(i,'Potential')==0)
                assert(not visible(i,'Current') and not visible(i,'Potential')) end
        ''')

    def test_zero_values_retain_five_dark_silhouettes(self):
        self.lua.execute('''
            p:Render(root,{ability=0,potential=0});assert(root.Enable)
            for i=1,5 do local star=root.children['Star'..i]
                assert(star.Enable and not visible(i,'Current') and not visible(i,'Potential'))
                assert(visible(i,'Unavailable') and canvasFill(i,'Unavailable')==1) end
        ''')

    def test_missing_member_or_incomplete_snapshot_hides_rating(self):
        self.lua.execute('''
            p:Render(root,{ability=70,potential=90});p:Render(root,nil);assert(not root.Enable)
            p:Render(root,{potential=80});assert(not root.Enable)
            p:Render(root,{ability=20,potential=30});assert(root.Enable and near(fill(2,'Potential'),.5))
        ''')

    def test_presentation_clamps_only_the_fill_and_preserves_exact_values(self):
        self.lua.execute('''
            p:Render(root,{ability=110,potential=100})
            assert(fill(5,'Current')==1)
            assert(root.children.Values.TextGUIRendererComponent.Text=='Ability 110 / Potential 100')
            assert(p:FillForStar(-1,1)==0)
        ''')

    def test_art_is_horizontally_clipped_and_never_receives_input(self):
        self.lua.execute('''
            p:Render(root,{ability=59,potential=90})
            local current=root.children.Star3.children.Current.SpriteGUIRendererComponent
            assert(current.Type==ImageType.Filled and current.FillMethod==FillMethodType.Horizontal)
            assert(current.FillOrigin==0 and current.PreserveSprite==PreserveSpriteType.None)
            assert(current.RaycastTarget==false and current.ImageRUID.DataId=='UI.CHARACTER_ABILITY.GOLD')
        ''')

    def test_dispatch_selection_repaint_updates_stars_without_star_array(self):
        self.lua.execute('''
            local card=entity();card.children.AbilityRating=root;card.children.PromotionLabel=entity()
            local name,state=entity(),entity()
            for i=1,5 do card.children['Star'..i]=entity() end
            local entry={name='Member',level=12,promotion=4,selected=true,lock='',state='Selected',
                character={ability=59,potential=90}}
            _ExpeditionDispatchRosterPresenterLogic:ApplyRosterCard(entry,card,name,state,nil)
            assert(near(fill(3,'Current'),.95))
            assert(not card.children.PromotionLabel.Enable and name.TextGUIRendererComponent.Text=='Member  Lv.12', 'Level owns the promotion presentation')
            for i=1,5 do assert(not card.children['Star'..i].Enable) end
            _ExpeditionDispatchRosterPresenterLogic:ApplyRosterCard(nil,card,name,state,nil)
            assert(not card.Enable and not root.Enable)
        ''')

    def test_dispatch_detail_clear_hides_old_member_rating(self):
        self.lua.execute('''
            local panel=entity();panel.children.AbilityRating=root
            local name=entity();name.Parent=panel
            local view={detailNameEntity=name}
            local dto={hasCharacter=true,character={ability=50,potential=90},name='Member'}
            _ExpeditionDispatchRosterPresenterLogic:ApplyCharacterDetail(dto,view)
            assert(root.Enable and near(fill(3,'Current'),.5))
            _ExpeditionDispatchRosterPresenterLogic:ApplyCharacterDetail({hasCharacter=false,name='Empty'},view)
            assert(not root.Enable)
        ''')

    def test_transparent_margins_do_not_hide_one_point_or_finish_a_star_at_19(self):
        self.lua.execute('''
            p:Render(root,{ability=1,potential=90})
            assert(near(canvasFill(1,'Current'),141/1254) and canvasFill(1,'Current')>87/1254)
            p:Render(root,{ability=59,potential=90})
            assert(near(canvasFill(3,'Current'),1113/1254) and canvasFill(3,'Current')<1167/1254)
            p:Render(root,{ability=60,potential=90});assert(canvasFill(3,'Current')==1)
        ''')

    def test_asset_calibration_matches_registered_png_alpha_bounds(self):
        import json
        from PIL import Image
        base = ROOT / 'Assets/UI/AbilityStars'
        manifest = json.loads((base / 'manifest.json').read_text(encoding='utf-8'))
        self.assertEqual(manifest['display']['canvasWidth'], 1254)
        self.assertEqual(manifest['display']['artLeft'], 87)
        self.assertEqual(manifest['display']['artWidth'], 1080)
        for item in manifest['assets']:
            with Image.open(base / item['file']) as im:
                bounds = im.getchannel('A').point(lambda a: 255 if a >= 128 else 0).getbbox()
                self.assertEqual(im.width, 1254)
                self.assertEqual((bounds[0], bounds[2] - bounds[0]), (87, 1080))

    def test_potential_90_has_only_the_last_right_half_dark(self):
        self.lua.execute('''
            p:Render(root,{ability=50,potential=90})
            for i=1,4 do assert(not visible(i,'Unavailable')) end
            local dark=root.children.Star5.children.Unavailable.SpriteGUIRendererComponent
            assert(visible(5,'Unavailable') and near(dark.FillAmount,.5))
            assert(dark.FillOrigin==1 and dark.ImageRUID.DataId=='UI.CHARACTER_ABILITY.GOLD')
            assert(dark.Color.r==.24 and dark.Color.a==1 and dark.RaycastTarget==false)
        ''')

    def test_potential_77_has_dark_last_star_and_only_15_percent_of_fourth(self):
        self.lua.execute('''
            p:Render(root,{ability=43,potential=77})
            assert(near(fill(4,'Potential'),.85) and near(fill(3,'Current'),.15))
            assert(near(canvasFill(4,'Unavailable'),249/1254) and canvasFill(5,'Unavailable')==1)
            assert(near(canvasFill(4,'Potential')+canvasFill(4,'Unavailable'),1))
            p:Render(root,{ability=43,potential=100})
            for i=1,5 do assert(not visible(i,'Unavailable') and canvasFill(i,'Unavailable')==0) end
        ''')

    def test_remaining_growth_is_hollow_and_its_outline_has_light_theme_contrast(self):
        self.lua.execute('''
            p:Render(root,{ability=50,potential=90})
            assert(not visible(4,'Current') and not visible(4,'Unavailable'))
            local outline=root.children.Star4.children.Potential.SpriteGUIRendererComponent
            assert(outline.Color.r==.45 and outline.Color.g==.52 and outline.Color.b==.62 and outline.Color.a==1)
            assert(outline.FillOrigin==0)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
