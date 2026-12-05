"""Character leaf validation plus authored domain isolation; native IO is forbidden.

Level conversion, compatibility and aggregate validation are authored. Skill
definition readiness/backfill are explicit ports of the existing level fixture.
This suite does not claim full CharacterDomain normalization or Maker coverage.
"""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/tests/lifecycle'))
import character_level_version_regression as character


class CharacterLoadRows(unittest.TestCase):
    def setUp(self):
        self.base = character.CharacterLevelVersionRegression()
        self.base.setUp()
        self.lua = self.base.lua
        self.base.fixture(2)
        self.original = json.loads(self.base.original)
        for name in ('MasterDataValueLogic', 'PersistenceDomainRegistryLogic', 'PersistencePayloadCacheLogic'):
            path = next((ROOT / 'RootDesk/MyDesk').rglob(name + '.mlua'))
            text = path.read_text(encoding='utf-8-sig')
            obj = self.lua.table_from({'_T': self.lua.table()})
            self.lua.globals()['_' + name] = obj
            for field, value in character.property_initializers(text):
                obj[field] = self.lua.eval(value)
            for method, params, body in character.method_bodies(text):
                names = [p.strip().split()[-1] for p in params.split(',') if p.strip()]
                obj[method] = self.lua.eval('function(self' + (',' + ','.join(names) if names else '') +
                    ')\n' + character.lower_continue(character.lower_compound_assignments(body)) + '\nend')
        # Add the actual hydrate entry; the base fixture already owns its raw JSON read port.
        source = next((ROOT / 'RootDesk/MyDesk').rglob('CharacterDataComponent.mlua')).read_text(encoding='utf-8')
        method, params, body = next(entry for entry in character.method_bodies(source) if entry[0] == 'Hydrate')
        self.lua.globals().component.Hydrate = self.lua.eval(
            'function(self,payloadJson)\n' + character.lower_compound_assignments(body) + '\nend')
        self.lua.execute('''
            log_error=function()end
            _DataStorageService=setmetatable({},{__index=function()error('validator must not access native storage')end})
            row_registry=_PersistenceDomainRegistryLogic
            local descriptor={key='Characters',componentType='script.CharacterDataComponent',schemaVersion=2,validate=true}
            row_registry.EnsureLoaded=function()return true end
            row_registry.CachedDescriptors={descriptor}
            row_registry.CachedDescriptorsByKey={Characters=descriptor}
            row_owner={state={blockedDomains={},loadIsolatedDomains={}},
                GetComponent=function(_,name)if name=='script.CharacterDataComponent'then return component end end}
            component.Entity=row_owner
            row_registry:RegisterLoadIsolationStatePort(function(owner)return owner.state end)
            row_registry:RegisterLoadIsolationPort(function(owner,group,blocked,reason)
                for _,key in ipairs(group)do owner.state.loadIsolatedDomains[key]=reason end
                for _,key in ipairs(blocked)do owner.state.blockedDomains[key]=reason end
                return true
            end)
            assert(component:ValidatePayload(),'baseline must pass the actual character validator')
        ''')

    def assert_leaf_isolated(self, data):
        raw = json.dumps(data, sort_keys=True, separators=(',', ':'))
        self.lua.globals().row_raw = raw
        self.lua.execute('''
            row_owner.state={blockedDomains={},loadIsolatedDomains={}};component._T={}
            component:Hydrate(row_raw)
            assert(not component:ValidatePayload(),'fault did not reach aggregate leaf rejection')
            assert(component.PayloadJson==row_raw)
            assert(row_registry:HydrateLogical(row_owner,{Characters=row_raw}))
            assert(row_registry:IsLoadIsolated(row_owner,'Characters'))
            assert(row_owner.state.blockedDomains.Characters~=nil
                and row_owner.state.blockedDomains.Inventory~=nil
                and row_owner.state.blockedDomains.Squads~=nil)
            assert(not row_registry:CollectPayloadsResult(row_owner,{'Characters'}).ok)
            assert(component.PayloadJson==row_raw,'isolation rewrote original holdings/receipts')
        ''')

    def test_row_42_missing_and_unsupported_root_are_not_new_rosters(self):
        for value in (None, 0, 3):
            with self.subTest(version=value):
                data = json.loads(json.dumps(self.original))
                if value is None:
                    data.pop('schemaVersion')
                else:
                    data['schemaVersion'] = value
                self.assert_leaf_isolated(data)
                # Schema 0 reaches the aggregate schema gate; the current migrator
                # only has explicit missing/future root refusal, not a 0 refusal.
                if value is None or value > 2:
                    self.lua.execute('''
                        local result=component:MigrateToCurrent()
                        assert(not result.ok and component.PayloadJson==row_raw)
                    ''')

    def test_row_45_numeric_invariants_preserve_every_owned_record(self):
        for key, value in (('level', -1), ('exp', .5), ('potential', -1), ('ability', 99),
                           ('equipmentVersion', -1), ('skillFragments', '1')):
            with self.subTest(field=key):
                data = json.loads(json.dumps(self.original))
                data['characters'][0][key] = value
                self.assert_leaf_isolated(data)

    def test_row_49_identity_and_appearance_types_are_not_recreated(self):
        for key, value in (('displayName', False), ('identityVersion', -1),
                           ('marketAssetId', 17), ('personalityTag', False), ('appearance', False)):
            with self.subTest(field=key):
                data = json.loads(json.dumps(self.original))
                data['characters'][0][key] = value
                self.assert_leaf_isolated(data)

    def test_row_50_all_duplicate_character_or_market_asset_candidates_stay_raw(self):
        for field in ('characterId', 'marketAssetId'):
            with self.subTest(collision=field):
                data = json.loads(json.dumps(self.original))
                first = data['characters'][0]
                second = json.loads(json.dumps(first))
                second['characterId'] = 'second-character'
                first[field] = second[field] = 'duplicate'
                data['characters'].append(second)
                self.assert_leaf_isolated(data)

    def test_row_51_market_import_receipt_identity_and_schema_are_not_omitted(self):
        for receipt in (False, {'schemaVersion': 2},
                        {'schemaVersion': 1, 'acquire:one': {'listingId': 'other', 'characterId': 'hero-old'}},
                        {'schemaVersion': 1, 'acquire:one': {'listingId': 'one', 'characterId': ''}}):
            with self.subTest(shape=type(receipt).__name__):
                data = json.loads(json.dumps(self.original))
                data['marketAcquisitionReceipts'] = receipt
                self.assert_leaf_isolated(data)


if __name__ == '__main__':
    unittest.main(verbosity=2)
