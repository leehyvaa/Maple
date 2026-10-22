"""Preserve Inventory boolean-once receipts through admission, publication and reload.

Runs the authored Inventory support/component, shared receipt judgment and catalog
value methods with isolated Lua/JSON ports and data-backed catalog cache hydration.
The shared harness supplies only its read-only source parser/lowering functions;
its world/composition setup is not used. No receipt judgment is mocked.
This does not verify Maker types/metadata, native DataStorage or published accounts.
"""
import csv
import hashlib
import json
import re
import sys
import unittest
from pathlib import Path
from lupa.lua54 import LuaRuntime, lua_type

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import (
    lower_compound_assignments, lower_continue, method_bodies, property_initializers,
)

READ_HASHES = {}

def read(path):
    raw = path.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    old = READ_HASHES.setdefault(str(path), sha)
    assert old == sha, 'Source changed during verification: ' + str(path)
    return raw.decode('utf-8-sig')


def harness():
    lua = LuaRuntime(unpack_returned_tuples=True)

    def load(name, only=None):
        path, = (ROOT / 'RootDesk/MyDesk').rglob(name + '.mlua')
        text = read(path)
        bodies = {n: (p, b) for n, p, b in method_bodies(text)}
        selected = set(bodies) if only is None else set(only)
        pending = list(selected)
        while pending:
            n = pending.pop()
            if n not in bodies:
                raise AssertionError('Missing authored method: ' + name + ':' + n)
            for helper in re.findall(r'\bself\s*:\s*(\w+)\s*\(', bodies[n][1]):
                if helper in bodies and helper not in selected:
                    selected.add(helper)
                    pending.append(helper)
        obj = lua.table()
        for key, expression in property_initializers(text):
            obj[key] = lua.eval(expression)
        for n in selected:
            params, body = bodies[n]
            args = [p.strip().split()[-1] for p in params.split(',') if p.strip()]
            body = lower_continue(lower_compound_assignments(body))
            obj[n] = lua.eval('function(self' + (', ' + ', '.join(args) if args else '') + ')\n' + body + '\nend')
        lua.globals()['_' + name] = obj
        return obj

    def to_python(value):
        if lua_type(value) != 'table':
            return value
        return {str(k): to_python(v) for k, v in value.items()}

    http = lua.table()
    http.JSONEncode = lambda _, value: json.dumps(to_python(value), sort_keys=True, separators=(',', ':'), allow_nan=False)
    http.JSONDecode = lambda _, raw: lua.table_from(json.loads(raw), recursive=True)
    lua.globals()._HttpService = http
    load('PlayerInventorySupportLogic', {'SupportSpendStackablesOnce', 'SupportAddStackablesOnce', 'GetPayloadCompatibilityCode'})
    load('ResourceLedgerDomainLogic', {'ReadBooleanReceipt'})
    catalog = load('InventoryOperationCatalogLogic', {'ContainsStackable', 'CanonicalEngravingScrollId', 'IsRetiredUnusedMaterial', 'IsDungeonOnlyItem'})
    load('ResourceLedgerCatalogLogic', {'IsDynamicStackable'})
    load('PaidRandomConsumablePolicyLogic')
    load('SkillProjectionDomainLogic', {'LegacyFragmentStoneRate'})
    load('PlayerInventoryComponent', {'SpendStackablesOnce', 'AddStackablesOnce', 'Hydrate', 'GetData', 'ValidatePayload'})
    load('PersistencePayloadCacheLogic', {'Resolve'})
    path = ROOT / 'RootDesk/MyDesk/Data/Catalogs/ResourceLedgerData.csv'
    rows = list(csv.DictReader(read(path).splitlines()))
    catalog.CatalogReady = True
    catalog.StackableOrder = lua.table()
    catalog.StackablesById = lua.table_from({r['itemId']: {'initialAmount': 0} for r in rows
                                          if r['enabled'] == 'true' and r['store'] == 'STACKABLE'}, recursive=True)
    # 32926403c: the shared compatibility gate resolves owned EQUIPMENT rows through the authored
    # EquipmentCatalogLogic:GetOwned before any receipt judgment. Hydrate its ready cache from the
    # authored catalog rows (ids only; these fixtures own no equipment instances).
    equipment = load('EquipmentCatalogLogic', {'GetOwned'})
    load('SkillCatalogCodecLogic', {'CopyValue'})
    path = ROOT / 'RootDesk/MyDesk/Data/Catalogs/EquipmentCatalogData.csv'
    equipment_rows = list(csv.DictReader(read(path).splitlines()))
    equipment.IsReady = True
    equipment.Templates = lua.table_from({r['templateId']: {'id': r['templateId'], 'slot': r['slot']}
                                          for r in equipment_rows if r['enabled'] == 'true'}, recursive=True)
    lua.execute('''
        logic = _PlayerInventorySupportLogic
        component = _PlayerInventoryComponent
        function fresh()
            return {schemaVersion=2, growthDataVersion=3, dataVersion=7, lastActionId='old',
                stackables={schemaVersion=1,mastery_stone=100}, items={schemaVersion=1},
                equippedByCharacter={schemaVersion=1},
                appliedOps={schemaVersion=1,equipment='existing-item',futureOther={schemaVersion=9,keep='yes'}},
                pendingEngravingChoice={schemaVersion=1,operationId='pending',keep='yes'}, unknown={keep='yes'}}
        end
        function invoke(data, spend, values)
            if spend then return logic:SupportSpendStackablesOnce(data,'op',values or {mastery_stone=10}) end
            return logic:SupportAddStackablesOnce(data,'op',values or {mastery_stone=10})
        end
        function raw(data) return _HttpService:JSONEncode(data) end
    ''')
    return lua


class InventoryBooleanReceiptPreservationRegression(unittest.TestCase):
    @classmethod
    def tearDownClass(cls):
        for path, digest in READ_HASHES.items():
            if hashlib.sha256(Path(path).read_bytes()).hexdigest() != digest:
                raise AssertionError('Authored source changed during this regression: ' + path)

    def setUp(self):
        self.lua = harness()

    def test_unknown_markers_preserve_evidence_balance_and_version(self):
        self.lua.execute('''
            for _,spend in ipairs({true,false}) do
                for _,marker in ipairs({false,0,123,'future-marker',{schemaVersion=2,keep='receipt'}}) do
                    local data=fresh();data.appliedOps.op=marker
                    local before=raw(data)
                    local result=invoke(data,spend)
                    assert(not result.ok and not result.mutated and result.code=='OPERATION_RECEIPT_UNSUPPORTED')
                    assert(raw(data)==before,'rejection cannot mutate any draft field')
                    assert(result.payloadJson==nil,'rejection cannot publish replacement bytes')
                end
            end
        ''')

    def test_unknown_receipts_stop_before_catalog_or_encoding(self):
        self.lua.execute('''
            _InventoryOperationCatalogLogic.ContainsStackable=function()error('catalog reached')end
            _HttpService.JSONEncode=function()error('encoding reached')end
            for _,spend in ipairs({true,false}) do
                local data=fresh();data.appliedOps.op={schemaVersion=2,keep='yes'}
                local result=invoke(data,spend)
                assert(not result.ok and not result.mutated and result.code=='OPERATION_RECEIPT_UNSUPPORTED')
                assert(data.appliedOps.op.keep=='yes' and data.stackables.mastery_stone==100 and data.dataVersion==7)
            end
        ''')

    def test_legacy_envelopes_new_and_completed_receipts_survive_reload(self):
        self.lua.execute('''
            for _,spend in ipairs({true,false}) do
                for _,header in ipairs({'absent',0,1}) do
                    for _,root in ipairs({1,2}) do
                        local data=fresh();data.schemaVersion=root
                        if header=='absent' then data.appliedOps.schemaVersion=nil else data.appliedOps.schemaVersion=header end
                        local result=invoke(data,spend)
                        assert(result.ok and result.mutated and result.payloadJson~=nil)
                        local cold=_HttpService:JSONDecode(result.payloadJson)
                        assert(cold.dataVersion==8 and cold.appliedOps.op==true and cold.lastActionId=='op')
                        assert(cold.stackables.mastery_stone==(spend and 90 or 110))
                        assert(cold.appliedOps.equipment=='existing-item' and cold.appliedOps.futureOther.keep=='yes')
                        assert(cold.unknown.keep=='yes' and cold.pendingEngravingChoice.operationId=='pending')
                        if header=='absent' then assert(cold.appliedOps.schemaVersion==nil)
                        else assert(cold.appliedOps.schemaVersion==header) end
                        local before=raw(cold)
                        local duplicate=invoke(cold,spend,{invalid=-1})
                        assert(duplicate.ok and not duplicate.mutated and duplicate.payloadJson==nil)
                        assert(raw(cold)==before,'completed receipt must precede newly invalid input')
                    end
                end
            end
        ''')

    def test_missing_legacy_map_created_only_after_success(self):
        self.lua.execute('''
            for _,spend in ipairs({true,false}) do
                local data=fresh();data.appliedOps=nil
                local before=raw(data)
                local denied=invoke(data,spend,{mastery_stone=-1})
                assert(not denied.ok and denied.code=='AMOUNT_INVALID' and not denied.mutated)
                assert(raw(data)==before,'invalid new work must not create receipt defaults')
                local result=invoke(data,spend)
                assert(result.ok and result.mutated)
                local cold=_HttpService:JSONDecode(result.payloadJson)
                assert(cold.appliedOps.schemaVersion==1 and cold.appliedOps.op==true)
                assert(invoke(cold,spend).mutated==false)
            end
        ''')

    def test_unsupported_envelopes_are_not_repaired(self):
        self.lua.execute('''
            for _,spend in ipairs({true,false}) do
                for _,envelope in ipairs({false,'unknown',3,{schemaVersion=2,op=true,keep='yes'}}) do
                    local data=fresh();data.appliedOps=envelope
                    local before=raw(data)
                    local result=invoke(data,spend)
                    assert(not result.ok and not result.mutated and result.payloadJson==nil)
                    assert(raw(data)==before)
                end
            end
        ''')

    def test_component_rejection_preserves_exact_raw_bytes_and_warm_cache(self):
        self.lua.execute('''
            for _,spend in ipairs({true,false}) do
                local data=fresh();data.appliedOps.op={schemaVersion=2,keep='future'}
                local bytes='  '..raw(data)..'  '
                component:Hydrate(bytes)
                local cached=component:GetData()
                assert(component:ValidatePayload(),'mixed receipt map remains readable')
                local result
                if spend then result=component:SpendStackablesOnce('op',{mastery_stone=10})
                else result=component:AddStackablesOnce('op',{mastery_stone=10}) end
                assert(not result.ok and not result.mutated)
                assert(component.PayloadJson==bytes and component:GetData()==cached)
                assert(cached.appliedOps.op.keep=='future' and cached.stackables.mastery_stone==100)
            end
        ''')

    def test_component_success_save_reload_and_retry_apply_once(self):
        self.lua.execute('''
            for _,spend in ipairs({true,false}) do
                component:Hydrate(raw(fresh()))
                local oldCache=component:GetData()
                local result
                if spend then result=component:SpendStackablesOnce('op',{mastery_stone=10})
                else result=component:AddStackablesOnce('op',{mastery_stone=10}) end
                assert(result.ok and result.mutated and component.CachedData==nil)
                assert(oldCache.stackables.mastery_stone==100 and oldCache.appliedOps.op==nil)
                local savedBytes=component.PayloadJson
                component:Hydrate(savedBytes)
                assert(component:ValidatePayload())
                local cold=component:GetData()
                if spend then result=component:SpendStackablesOnce('op',{mastery_stone=10})
                else result=component:AddStackablesOnce('op',{mastery_stone=10}) end
                assert(result.ok and not result.mutated and component.PayloadJson==savedBytes)
                assert(cold.dataVersion==8 and cold.appliedOps.op and cold.unknown.keep=='yes')
            end
        ''')

    def test_existing_alias_and_retired_material_rules_remain(self):
        self.lua.execute('''
            local data=fresh()
            local result=invoke(data,false,{skill_fragment_low=3,engraving_scroll_high_str=2,MAT_SLIME_GEL=5})
            assert(result.ok and result.mutated and data.stackables.mastery_stone==106)
            assert(data.stackables.engraving_scroll_chaos==2 and data.stackables.MAT_SLIME_GEL==nil)
            assert(data.appliedOps.equipment=='existing-item' and data.appliedOps.op==true)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
