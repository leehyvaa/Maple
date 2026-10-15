"""Appearance part rolls reuse filtered candidate lists without changing any generated appearance.

SelectEntry used to rebuild the recolor/style-filtered list from the whole catalog part list on every roll,
which dominated NPC rival generation (2026-10-13). The lists are now cached per catalog-owned list and style.
Installed host Lua through PowerHost; no Maker, accounts or storage.
"""
from pathlib import Path
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.msw.balance.power_host import PowerHost

# The pre-cache SelectEntry, kept verbatim as the reference roll.
REFERENCE = r"""
return function(self, source, selectionSeed, rollSalt, appearanceStyle, restrictStyle, rules)
  if source == nil or #source < 1 then return nil end
  local candidates = {}
  for _, entry in ipairs(source) do
    if entry.colorVariantOnly ~= true then table.insert(candidates, entry) end
  end
  if #candidates == 0 then return nil end
  if restrictStyle then
    local matched, neutral = {}, {}
    for _, entry in ipairs(candidates) do
      if entry.presentationTag == appearanceStyle then table.insert(matched, entry)
      elseif entry.presentationTag == "NEUTRAL" then table.insert(neutral, entry) end
    end
    if #matched > 0 and #neutral > 0 then
      local matchedWeight = rules.APPEARANCE_MATCHED_TAG_WEIGHT or 0
      local neutralWeight = rules.APPEARANCE_NEUTRAL_TAG_WEIGHT or 0
      local groupRoll = self:MixedRoll(selectionSeed, (rules.APPEARANCE_TAG_GROUP_ROLL_SALT or 1) + rollSalt,
        matchedWeight + neutralWeight)
      candidates = groupRoll < matchedWeight and matched or neutral
    elseif #matched > 0 then candidates = matched
    elseif #neutral > 0 then candidates = neutral
    else return nil end
  end
  return candidates[self:MixedRoll(selectionSeed, rollSalt, #candidates) + 1]
end
"""


class AppearanceCandidateCacheRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.host = PowerHost(ROOT, verify_each_snapshot=False, gates={})
        cls.catalog = cls.host.load("CharacterGenerationCatalogLogic")
        assert cls.catalog["EnsureLoaded"](cls.catalog)
        cls.support = cls.host.load("CharacterAppearanceGenerationSupportLogic")
        cls.cached = cls.support["SelectEntry"]
        cls.reference = cls.host.lua.execute(REFERENCE)

    def appearances(self):
        rows = []
        build = self.catalog["BuildAppearanceWithStyle"]
        for seed in range(1, 301):
            for style in ("", "MASCULINE", "FEMININE"):
                for hair, face, outfit in ((None, None, None), (seed % 7 + 1, seed % 5 + 1, None),
                                           (None, None, seed % 4 + 1)):
                    rows.append(self.host.plain(build(self.catalog, seed * 7919, hair, face, outfit, style, "")))
        return json.dumps(rows, sort_keys=True)

    def test_generated_appearances_match_the_uncached_roll(self):
        self.support["SelectEntry"] = self.reference
        try:
            expected = self.appearances()
        finally:
            self.support["SelectEntry"] = self.cached
        self.assertEqual(self.appearances(), expected)
        self.assertEqual(self.appearances(), expected, "a warm cache changed a roll")

    def test_every_style_and_salt_matches_on_the_real_part_lists(self):
        rules = self.catalog["Rules"]
        parts = self.catalog["PartEntries"]
        same = self.host.lua.eval("function(a, b) return rawequal(a, b) end")
        for category in sorted(str(k) for k in parts.keys()):
            source = parts[category]
            for style in ("MASCULINE", "FEMININE", "NEUTRAL", ""):
                for restrict in (True, False):
                    for seed in range(1, 41):
                        want = self.reference(self.support, source, seed * 131, seed % 9, style, restrict, rules)
                        got = self.cached(self.support, source, seed * 131, seed % 9, style, restrict, rules)
                        self.assertTrue(same(got, want), f"{category} style={style} restrict={restrict} seed={seed}")

    def test_mixed_style_tags_and_recolors_match_per_style(self):
        # Today's catalog is all NEUTRAL; this guards the per-style pools for tagged catalogs.
        tags = ["MASCULINE", "FEMININE", "NEUTRAL", "MASCULINE", "OTHER", "FEMININE", "NEUTRAL", "FEMININE"]
        source = self.host.lua.eval("""function(tags)
          local list = {}
          for i, tag in ipairs(tags) do list[i] = {poolIndex=i, presentationTag=tag, colorVariantOnly=(i % 5 == 0)} end
          return list end""")(self.host.table(tags))
        same = self.host.lua.eval("function(a, b) return rawequal(a, b) end")
        rules = self.host.table({"APPEARANCE_MATCHED_TAG_WEIGHT": 3, "APPEARANCE_NEUTRAL_TAG_WEIGHT": 2,
                                 "APPEARANCE_TAG_GROUP_ROLL_SALT": 7})
        for round_ in range(2):
            for style in ("MASCULINE", "FEMININE", "OTHER", "NEUTRAL", "NONE"):
                for restrict in (True, False):
                    for seed in range(1, 61):
                        want = self.reference(self.support, source, seed * 977, seed % 11, style, restrict, rules)
                        got = self.cached(self.support, source, seed * 977, seed % 11, style, restrict, rules)
                        self.assertTrue(same(got, want), f"round={round_} style={style} restrict={restrict} seed={seed}")

    def test_lists_changed_in_place_or_reloaded_are_rebuilt(self):
        lua = self.host.lua
        make = lua.eval("""function(tags)
          local list = {}
          for i, tag in ipairs(tags) do list[i] = {poolIndex=i, presentationTag=tag} end
          return list end""")
        rules = self.host.table({"APPEARANCE_MATCHED_TAG_WEIGHT": 1, "APPEARANCE_NEUTRAL_TAG_WEIGHT": 0})
        source = make(self.host.table(["MASCULINE", "MASCULINE"]))
        first = self.cached(self.support, source, 5, 1, "FEMININE", True, rules)
        self.assertIsNone(first, "no feminine or neutral entry yet")
        source[3] = self.host.table({"poolIndex": 3, "presentationTag": "FEMININE"})
        grown = self.cached(self.support, source, 5, 1, "FEMININE", True, rules)
        self.assertEqual(grown["poolIndex"], 3, "a list that grew in place must not reuse the stale pool")
        reloaded = make(self.host.table(["NEUTRAL"]))
        self.assertEqual(self.cached(self.support, reloaded, 5, 1, "FEMININE", True, rules)["poolIndex"], 1)


if __name__ == "__main__":
    unittest.main()
