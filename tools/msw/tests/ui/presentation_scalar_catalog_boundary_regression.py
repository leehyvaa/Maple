"""Validate presentation scalar publication against actual CSV string cells."""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / '.builder-work/ui-review-deps'))
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class PresentationScalarCatalogBoundaryRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.catalogs = {}
        for name in ('UIPresentationRuleCatalogLogic', 'PartyStatusHudPresentationCatalogLogic'):
            self.h.classes.pop(name, None)
            self.catalogs[name] = self.h.load_class(name)
        self.h.load_class('ValidationResultLogic')
        self.records = {}
        tables = {}
        for name in ('UIPresentationRuleData', 'PartyStatusHudPresentationRuleData',
                     'CombatStatusPresentationData'):
            with (ROOT / 'RootDesk/MyDesk/Data/Catalogs' / (name + '.csv')).open(
                    encoding='utf-8-sig', newline='') as source:
                rows = self.records[name] = list(csv.DictReader(source))
            tables[name] = self.lua.table_from({
                'GetRowCount': lambda _, rows=rows: len(rows),
                'GetCell': lambda _, index, column, rows=rows: rows[int(index) - 1].get(column),
            })
        self.lua.globals()._DataService = self.lua.table_from({
            'GetTable': lambda _, name: tables.get(name),
        })

    def reset_catalogs(self):
        for catalog in self.catalogs.values():
            catalog.IsReady = False
            catalog.Rules = None
            catalog.NumberRules = None
            catalog.StatusById = None

    def test_authored_rules_publish_without_changing_tunings_or_status_copy_ownership(self):
        for catalog in self.catalogs.values():
            self.assertTrue(catalog.EnsureLoaded(catalog))
        self.lua.execute('''
            assert(_UIPresentationRuleCatalogLogic:GetNumber('UI_TRANSITION_TIMEOUT_SECONDS')==5)
            local catalog=_PartyStatusHudPresentationCatalogLogic
            for key,row in pairs(catalog.StatusById) do
                local copy=catalog:GetStatus(key)
                copy.sortOrder=-99
                assert(catalog:GetStatus(key).sortOrder==row.sortOrder)
            end
        ''')

    def test_overflowed_scalar_or_bounds_refuse_atomic_publication(self):
        for name, table_name, field in (
                ('UIPresentationRuleCatalogLogic', 'UIPresentationRuleData', 'Rules'),
                ('PartyStatusHudPresentationCatalogLogic', 'PartyStatusHudPresentationRuleData', 'NumberRules')):
            row = next(row for row in self.records[table_name] if row['enabled'] == 'true')
            original = dict(row)
            for changes in ({'minValue': '-1e309'}, {'maxValue': '1e309'},
                            {'value': '1e309', 'maxValue': '1e309'}):
                with self.subTest(catalog=name, changes=changes):
                    self.reset_catalogs()
                    row.update(changes)
                    catalog = self.catalogs[name]
                    self.assertFalse(catalog.EnsureLoaded(catalog))
                    self.assertFalse(catalog.IsReady)
                    self.assertIsNone(catalog[field])
                row.clear()
                row.update(original)

    def test_overflowed_status_order_refuses_both_hud_catalog_publications(self):
        row = next(row for row in self.records['CombatStatusPresentationData'] if row['enabled'] == 'true')
        row['sortOrder'] = '1e309'
        catalog = self.catalogs['PartyStatusHudPresentationCatalogLogic']
        self.assertFalse(catalog.EnsureLoaded(catalog))
        self.assertIsNone(catalog.StatusById)
        self.assertIsNone(catalog.NumberRules)

    def install_integer_execution_boundary(self):
        # The common harness executes bodies locally; model the actual ServerOnly
        # helper boundary explicitly so a client call cannot receive a boolean.
        self.lua.execute('''
            hudCatalog=_PartyStatusHudPresentationCatalogLogic
            hudServer=false
            hudCatalog.IsServer=function() return hudServer end
            hudCatalog.IsClient=function() return not hudServer end
            authoredIsInteger=_MasterDataValueLogic.IsInteger
            integerHelperCalls=0
            _MasterDataValueLogic.IsInteger=function(self,value)
                integerHelperCalls=integerHelperCalls+1
                if not hudServer then return nil end
                return authoredIsInteger(self,value)
            end
        ''')

    def test_status_orders_use_identical_finite_integer_guard_on_client_and_server(self):
        self.install_integer_execution_boundary()
        self.lua.execute('''
            local row={enabled='true',statusId='FIXTURE',polarity='BUFF',
                iconAssetKey='fixture',titleLocaleKey='fixture.title',descriptionLocaleKey='fixture.description'}
            local data={GetRowCount=function() return 1 end,
                GetCell=function(_,index,column) assert(index==1); return row[column] end}
            for _,server in ipairs({false,true}) do
                hudServer=server
                assert(hudCatalog:IsClient()~=hudCatalog:IsServer())
                for _,value in ipairs({0,-1,1,7.0,math.mininteger,math.maxinteger,'0','-1','7'}) do
                    row.sortOrder=value
                    local result=hudCatalog:LoadStatuses(data)
                    assert(authoredIsInteger(_MasterDataValueLogic,tonumber(value)))
                    assert(result.ok, 'finite integer refused on '..(server and 'SERVER' or 'CLIENT'))
                    assert(result.statusById.FIXTURE.sortOrder==tonumber(value))
                end
                for _,value in ipairs({0/0,math.huge,-math.huge,1.5,'1e309','-1e309','1.5','','bad'}) do
                    row.sortOrder=value
                    assert(not authoredIsInteger(_MasterDataValueLogic,tonumber(value)))
                    local result=hudCatalog:LoadStatuses(data)
                    assert(not result.ok and result.statusById==nil, 'invalid sort order published')
                end
                row.sortOrder=nil
                assert(not hudCatalog:LoadStatuses(data).ok, 'nil sort order published')
            end
            assert(integerHelperCalls==0, 'shared catalog still calls a ServerOnly validator')
        ''')

    def test_hud_startup_publishes_actual_csv_on_both_sides_without_server_helper(self):
        self.install_integer_execution_boundary()
        self.lua.execute('''
            hudLogs={}
            log=function(value) table.insert(hudLogs,value) end
            for _,server in ipairs({false,true}) do
                hudServer=server
                hudCatalog.IsReady=false; hudCatalog.NumberRules=nil; hudCatalog.StatusById=nil
                security_error_logs={}
                hudCatalog:OnBeginPlay()
                assert(hudCatalog.IsReady and #security_error_logs==0)
                assert(hudCatalog:Count(hudCatalog.NumberRules)==26)
                assert(hudCatalog:Count(hudCatalog.StatusById)==21)
                local side=server and 'SERVER' or 'CLIENT'
                assert(hudLogs[#hudLogs]=='DE-DATA PARTY_STATUS_HUD_RULES_OK side='..side..' rules=26 statuses=21')
            end
            assert(integerHelperCalls==0)
        ''')

    def test_invalid_status_orders_never_publish_either_catalog_on_either_side(self):
        self.install_integer_execution_boundary()
        row = next(row for row in self.records['CombatStatusPresentationData'] if row['enabled'] == 'true')
        catalog = self.catalogs['PartyStatusHudPresentationCatalogLogic']
        for server in (False, True):
            self.lua.globals().hudServer = server
            for invalid in (float('nan'), float('inf'), float('-inf'), 1.5, None,
                            '1e309', '-1e309', '1.5', '', 'bad'):
                with self.subTest(server=server, sort_order=invalid):
                    self.reset_catalogs()
                    row['sortOrder'] = invalid
                    self.assertFalse(catalog.EnsureLoaded(catalog))
                    self.assertFalse(catalog.IsReady)
                    self.assertIsNone(catalog.StatusById)
                    self.assertIsNone(catalog.NumberRules)
        self.assertEqual(self.lua.globals().integerHelperCalls, 0)


if __name__ == '__main__':
    unittest.main(verbosity=2)
