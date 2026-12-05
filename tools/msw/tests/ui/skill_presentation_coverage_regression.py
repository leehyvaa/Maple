"""Every imported source row must resolve a playable presentation through production mLua."""
import csv
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness

ROOT = Path(__file__).resolve().parents[4]
DATA = ROOT / 'RootDesk/MyDesk/Data/Catalogs'

def rows(name):
    with (DATA / (name + '.csv')).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

class PresentationCoverage(unittest.TestCase):
    def test_fallback_lookup_returns_detached_catalog_values(self):
        h = create_harness()
        h.load_class('SkillSourceCatalogLogic', only={'GetPresentationFallback', 'EnsurePresentationFallbacks'})
        entry = rows('SkillSourcePresentationFallbackData')[0]
        expected = {
            'ruid': entry['animationRuid'], 'reference': entry['presentationReference'],
            'slot': entry['slot'], 'frameCount': int(entry['frameCount'])}
        h.lua.globals().fallback_key = entry['fallbackKey']
        h.lua.globals().expected_fallback = h.lua.table_from(expected)
        h.lua.execute('''
            local catalog=_SkillSourceCatalogLogic
            catalog.PresentationFallbacks={[fallback_key]=expected_fallback}
            catalog.PresentationFallbacksChecked=true;catalog.PresentationFallbacksReady=true
            catalog.EnsureLoaded=function() return true end
            local first=catalog:GetPresentationFallback(fallback_key,'')
            local second=catalog:GetPresentationFallback('',fallback_key)
            assert(first.ruid==expected_fallback.ruid and second.ruid==first.ruid)
            first.ruid='caller-adapted';first.frameCount=-1
            assert(second.ruid==expected_fallback.ruid and second.frameCount>0,
                'one presentation consumer cannot change another lookup')
            local nextValue=catalog:GetPresentationFallback(fallback_key,'')
            assert(nextValue.ruid~='caller-adapted' and nextValue.frameCount>0,
                'presentation adaptation cannot change the catalog')
            assert(catalog:GetPresentationFallback('missing','')==nil)
            catalog.EnsureLoaded=function() return false end
            assert(catalog:GetPresentationFallback(fallback_key,'')==nil)
        ''')

    def test_all_source_rows_resolve_and_passive_kind_is_preserved(self):
        h = create_harness()
        h.load_class('SkillSourceCatalogLogic', only={
            'GetSourcePresentation', 'GetPresentationFallback', 'GetPresentationAnimations', 'EnsurePresentationFallbacks'})
        fallbacks = rows('SkillSourcePresentationFallbackData')
        fallback_map = {r['fallbackKey']: {
            'ruid': r['animationRuid'], 'reference': r['presentationReference'],
            'slot': r['slot'], 'frameCount': int(r['frameCount'])} for r in fallbacks}
        h.lua.globals().fallbacks = h.lua.table_from(fallback_map, recursive=True)
        h.lua.execute('''
            c=_SkillSourceCatalogLogic
            c.PresentationFallbacks=fallbacks
            c.PresentationFallbacksChecked=true;c.PresentationFallbacksReady=true
            c.EnsureLoaded=function() return true end
            c.Get=function() return source end
            c.GetAnimations=function()
                local copy={} for i,v in ipairs(clips) do copy[i]=v end return copy
            end
        ''')
        animations = rows('SkillSourceAnimationData')
        sources = rows('SkillSourceData')
        self.assertEqual(len(sources), 357)
        for source in sources:
            with self.subTest(key=source['sourceSkillKey']):
                clips = [a for a in animations if a['sourceSkillKey'] == source['sourceSkillKey']]
                h.lua.globals().source = h.lua.table_from(source)
                h.lua.globals().clips = h.lua.table_from(clips, recursive=True)
                visual = h.lua.eval("c:GetSourcePresentation(source.sourceSkillKey)")
                self.assertTrue(any(visual[k] for k in ['casterRuid', 'hitRuid', 'projectileRuid']))
                self.assertEqual(visual['sourceKind'], source['skillKind'])
                presentation = h.lua.eval("c:GetPresentationAnimations(source.sourceSkillKey)")
                self.assertGreater(len(presentation), 0)
                original = next((a for a in clips if a['relativePath'] == 'effect'), None)
                if original:
                    self.assertEqual(visual['casterRuid'], original['animationRuid'])

    def test_fallback_clips_are_distinct_and_have_source_references(self):
        entries = rows('SkillSourcePresentationFallbackData')
        self.assertEqual(len(entries), 172)
        self.assertEqual(len({r['animationRuid'] for r in entries}), len(entries))
        reserved = set()
        import re
        for name in ['UniqueSkillEvolutionData', 'SkillVisualData']:
            p = DATA / (name + '.csv')
            if p.exists():
                reserved.update(re.findall(r'\b[a-f0-9]{32}\b', p.read_text(encoding='utf-8')))
        for r in entries:
            self.assertRegex(r['animationRuid'], r'^[a-f0-9]{32}$')
            self.assertGreaterEqual(int(r['frameCount']), 2)
            self.assertNotIn(r['animationRuid'], reserved, r['fallbackKey'])
            self.assertTrue(r['presentationReference'].strip(), r['fallbackKey'])

    def test_public_visual_names_do_not_select_or_replace_shared_animation_resources(self):
        # DATA_EDIT_HERE defines visualName as public copy, not asset identity.
        # Imported source references belong to the RUID; a localized/game-specific
        # label must not replace the actual caster/hit binding or rewrite that copy.
        references = {r['animationRuid']: r['presentationReference']
                      for r in rows('SkillSourcePresentationFallbackData')}
        shared = [r for r in rows('MonsterSkillData')
                  if any(r[key] in references for key in ('casterRuid', 'hitRuid'))]
        self.assertTrue(shared)
        self.assertTrue(any(r['skillId'] == 'skill_monster_boss_normal_timer' for r in shared))
        h = create_harness()
        h.load_class('MonsterSkillCatalogLogic', only={'GetPresentation', 'Describe'})
        h.lua.execute('''
            _MonsterSkillCatalogLogic.Get=function(_,id) assert(id==rule.id);return rule end
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end,
                FormatLegacy=function(_,format,values)return table.concat(values,'|')end}
        ''')
        catalog = h.lua.globals()._MonsterSkillCatalogLogic
        for row in shared:
            rule = h.lua.table_from({**row, 'id': row['skillId'], 'name': row['displayName']})
            h.lua.globals().rule = rule
            original = catalog.GetPresentation(catalog, rule.id)
            before = {key: original[key] for key in ('skillId', 'name', 'casterRuid', 'hitRuid', 'iconRuid')}
            for label in (row['visualName'], 'localized public animation title'):
                rule.visualName = label
                shown = catalog.GetPresentation(catalog, rule.id)
                self.assertEqual({key: shown[key] for key in before}, before)
                self.assertIn(label, catalog.Describe(catalog, rule.id))
            self.assertEqual(before['casterRuid'], row['casterRuid'])
            self.assertEqual(before['hitRuid'], row['hitRuid'])

if __name__ == '__main__':
    unittest.main(verbosity=2)
