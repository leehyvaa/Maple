"""NPC catalog integer admission precedes publication and native generator calls.

Production catalog methods read current CSV copies through explicit dataset and
foreign catalog ports. No Maker, live data or native generator cast is claimed.
"""
import csv
import json
import unittest
import market_pricing_regression as fixture


class MarketNpcCatalogRegression(unittest.TestCase):
    def setUp(self):
        self.fixture = fixture.MarketPricingRegression()
        self.fixture.setUp()
        self.h, self.lua = self.fixture.h, self.fixture.lua
        self.h.classes.pop('MarketCatalogLogic', None)
        self.h.load_class('MarketCatalogLogic', {'BuildRuleSpecs', 'ValidateRuleRelationships', 'LoadRules',
            'DecodeJson', 'ValidatePromotionMaps', 'LoadNpcArchetypes_ParseEntry',
            'LoadNpcArchetypes_ValidateEntry', 'LoadNpcArchetypes', 'EnsureLoaded', 'FailLoad'})
        self.h.load_class('MasterDataValueLogic')
        with (fixture.ROOT / 'RootDesk/MyDesk/Data/Catalogs/MarketNpcArchetypeData.csv').open(encoding='utf-8-sig') as source:
            rows = list(csv.DictReader(source))
        grades = {}
        for row in rows:
            for grade, skill in json.loads(row['uniqueSkillByGradeJson']).items():
                grades[skill] = {'generation_grade': grade}
        self.lua.globals().npcRows = self.lua.table_from(rows, recursive=True)
        self.lua.globals().knownUniqueSkills = self.lua.table_from(grades, recursive=True)
        self.lua.execute('''
            catalog = _MarketCatalogLogic
            _SkillDefinitionCatalogLogic = {EnsureLoaded=function() return true end,
                GetUniqueSkill=function(_, id) return knownUniqueSkills[id] end}
            _DataSetManifestCatalogLogic = {GetDeclaredMinimum=function(_, name)
                return name == 'MarketRuleData' and #priceRows or #npcRows end}
            _DataService = {GetTable=function(_, name)
                local rows = name == 'MarketRuleData' and priceRows or npcRows
                if name == 'AvatarVisualData' or name == 'GrowthPolicyData' then
                    return {FindRow=function() return {} end}
                end
                assert(name == 'MarketRuleData' or name == 'MarketNpcArchetypeData', name)
                return {GetRowCount=function() return #rows end,
                    GetCell=function(_, index, field) return rows[index][field] end}
            end}
        ''')

    def test_current_catalog_publishes_unchanged_integer_values(self):
        self.lua.execute('''
            assert(catalog:EnsureLoaded() and catalog.IsReady)
            assert(catalog.MarketNpcTotalWeight == 3 and #catalog.MarketNpcArchetypes == 3)
            assert(catalog.MarketNpcArchetypes[1].potentialMax == 95)
            assert(catalog.MarketNpcArchetypes[1].weight == 1)
        ''')

    def test_unrepresentable_weight_stops_atomic_catalog_publication(self):
        self.lua.execute('''
            npcRows[1].weight = '1e308'
            assert(not catalog:EnsureLoaded(), 'unrepresentable integer reached ready catalog')
            assert(not catalog.IsReady and catalog.RulesByKey == nil and catalog.MarketNpcArchetypes == nil)
            assert(catalog.LastErrorCode == 'MARKET_NPC_DATA_INVALID')
        ''')

    def test_individually_exact_weights_cannot_overflow_total(self):
        self.lua.execute('''
            npcRows[1].weight = '9007199254740991'
            assert(not catalog:EnsureLoaded(), 'selection total must remain an exact integer')
            assert(not catalog.IsReady and catalog.MarketNpcTotalWeight == 0)
        ''')


if __name__ == '__main__':
    unittest.main()
