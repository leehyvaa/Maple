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
        h.load_class('SkillSourceCatalogLogic', only={'GetPresentationFallback'})
        entry = rows('SkillSourcePresentationFallbackData')[0]
        expected = {
            'ruid': entry['animationRuid'], 'reference': entry['presentationReference'],
            'slot': entry['slot'], 'frameCount': int(entry['frameCount'])}
        h.lua.globals().fallback_key = entry['fallbackKey']
        h.lua.globals().expected_fallback = h.lua.table_from(expected)
        h.lua.execute('''
            local catalog=_SkillSourceCatalogLogic
            catalog.PresentationFallbacks={[fallback_key]=expected_fallback}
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
            'GetSourcePresentation', 'GetPresentationFallback', 'GetPresentationAnimations'})
        fallbacks = rows('SkillSourcePresentationFallbackData')
        fallback_map = {r['fallbackKey']: {
            'ruid': r['animationRuid'], 'reference': r['presentationReference'],
            'slot': r['slot'], 'frameCount': int(r['frameCount'])} for r in fallbacks}
        h.lua.globals().fallbacks = h.lua.table_from(fallback_map, recursive=True)
        h.lua.execute('''
            c=_SkillSourceCatalogLogic
            c.PresentationFallbacks=fallbacks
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

    def test_fallback_clips_are_distinct_and_shared_monster_art_keeps_its_reference(self):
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
            for monster in rows('MonsterSkillData'):
                if r['animationRuid'] in [monster['casterRuid'], monster['hitRuid']]:
                    # Monster definitions intentionally reuse named Maple art; this is
                    # presentation sharing, not two unrelated fallback rows colliding.
                    self.assertIn(r['presentationReference'], monster['visualName'])

if __name__ == '__main__':
    unittest.main(verbosity=2)
