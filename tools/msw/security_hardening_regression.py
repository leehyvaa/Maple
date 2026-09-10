"""Execute actual authored mLua method bodies with Lua 5.4; native/storage ports are explicit test doubles.
Install: python -m pip install -r tools/msw/security_test_requirements.txt
This is not the Maker type checker or a published DataStorage integration test.
"""
import json
import csv
import re
from pathlib import Path
from lupa.lua54 import LuaRuntime, lua_type

ROOT = Path(__file__).resolve().parents[2]
lua = LuaRuntime(unpack_returned_tuples=True, max_memory=128 * 1024 * 1024)
classes = {}
compiled = 0

def load_class(name, only=None):
    global compiled
    if name in classes:
        return classes[name]
    matches = list((ROOT / 'RootDesk/MyDesk').rglob(name + '.mlua'))
    assert len(matches) == 1, (name, matches)
    text = matches[0].read_text(encoding='utf-8-sig')
    obj = lua.table_from({'_T': lua.table()})
    lua.globals()['_' + name] = obj
    classes[name] = obj
    for field, expression in re.findall(r'^\s*property\s+\w+\s+(\w+)\s*=\s*([^\n]+)', text, re.M):
        obj[field] = lua.eval(expression.strip())
    for method, params, body in re.findall(r'^\tmethod\s+\w+\s+(\w+)\((.*?)\)\s*\n(.*?)^\tend\s*$', text, re.M | re.S):
        if only is not None and method not in only:
            continue
        names = [p.strip().split()[-1] for p in params.split(',') if p.strip()]
        # mLua compound assignments in these files use an ordinary Lua lvalue and expression.
        def assignment(match):
            lhs, op, rhs = match.groups()
            expression, sep, comment = rhs.partition('--')
            ending = ''
            if expression.rstrip().endswith(' end'):
                expression = expression.rstrip()[:-4]
                ending = ' end'
            return lhs + ' = ' + lhs + ' ' + op + ' (' + expression.rstrip() + ')' + ending + (' --' + comment if sep else '')
        body = re.sub(r'([A-Za-z_]\w*(?:\.[A-Za-z_]\w*|\[(?:[^\[\]\n]|\[[^\[\]\n]*\])*\])*)\s*([+*/-])=\s*([^\n]+)', assignment, body)
        assert not re.search(r'^\s*continue\b', body, re.M), 'Unsupported continue in ' + name + ':' + method
        try:
            obj[method] = lua.eval('function(self' + (', ' + ', '.join(names) if names else '') + ')\n' + body + '\nend')
        except Exception as exc:
            raise AssertionError(name + ':' + method + ': ' + str(exc)) from exc
        compiled += 1
    return obj

def to_python(value):
    if lua_type(value) != 'table':
        return value
    entries = dict(value.items())
    if entries and set(entries) == set(range(1, len(entries) + 1)):
        return [to_python(entries[i]) for i in range(1, len(entries) + 1)]
    return {str(k): to_python(v) for k, v in entries.items()}

http = lua.table()
http.JSONEncode = lambda _, value: json.dumps(to_python(value), ensure_ascii=False, separators=(',', ':'), allow_nan=False)
http.JSONDecode = lambda _, raw: lua.table_from(json.loads(raw), recursive=True) if raw.lstrip().startswith(('{', '[')) else json.loads(raw)
lua.globals()._HttpService = http
lua.execute('''
function isvalid(value) return value ~= nil and value.destroyed ~= true end
function log(...) end
function log_warning(...) end
security_error_logs = {}
function log_error(message) table.insert(security_error_logs, tostring(message)) end
function copy(value)
    if type(value) ~= 'table' then return value end
    local result = {}
    for k,v in pairs(value) do result[k] = copy(v) end
    return result
end
_MasterDataValueLogic = { CopyValue = function(self, value) return copy(value) end }
DateTime = { UtcNow = { Elapsed = 1000 } }
Environment = { IsPublishedPlay = function() return false end }
local sequence = 0
_UtilLogic = { NewGuid = function() sequence = sequence + 1; return 'server-guid-' .. sequence end }
_PersistenceDomainRegistryLogic = { ResourcesKey = 'Resources', PendingJobsKey = 'PendingJobs', CharactersKey = 'Characters', InventoryKey = 'Inventory' }
_PersistenceRuntimePolicyCatalogLogic = { GetInteger = function() return 64 end }
''')
for name in ['DiagnosticLogLogic', 'CoreSchemaLogic', 'RequestPayloadCodecLogic', 'SkillMasteryProgressPolicyLogic', 'GameRequestBridgeSupportLogic',
             'GameRequestBridgeComponent', 'PlayerBootstrapLogic', 'PersistenceRuntimePolicyCatalogLogic',
             'OperatorRosterStorageLogic', 'TransferMarketLogic', 'TransferMarketStorageLogic',
             'TransferMarketApplicationLogic', 'PlayerResourceSupportLogic', 'PlayerResourceComponent',
             'PersistenceUnitOfWorkLogic', 'PersistencePayloadCacheLogic', 'WorldShopEntitlementAdapterLogic', 'WorldShopCrystalDomainLogic',
             'MonetizationCatalogLogic', 'CommerceApplicationLogic', 'LeagueProjectionSupportLogic',
             'EndgameApplicationSupportLogic', 'EndgameApplicationLogic']:
    load_class(name)
for path in (ROOT / 'RootDesk/MyDesk/Shared/Networking').glob('GameRequestBridge*Logic.mlua'):
    load_class(path.stem)
load_class('PaidCrystalLedgerLogic', {'IsCount', 'NewLedger', 'ValidateReceipt', 'AddReceipt', 'CheckReceipt'})
load_class('PlayerClientSnapshotProjectorLogic', {'CopyValue', 'ProjectInventory', 'ProjectPendingJobs', 'BuildScreenDataJson', 'BuildJson', 'BuildExpeditionHeader'})
with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/ShopProductData.csv').open(encoding='utf-8-sig', newline='') as rows:
    lua.globals().security_shop_rows = lua.table_from(list(csv.DictReader(rows)), recursive=True)
lua.globals().security_resource_get_data = classes['PlayerResourceComponent'].GetData
lua.execute((ROOT / 'tools/msw/security_hardening_cases.lua').read_text(encoding='utf-8'))
rpc_boundary_checks = 0
checked_endpoints = set()
support = classes['GameRequestBridgeSupportLogic']
original_runner = support.RunRequest
unexpected_dispatches = []
support.RunRequest = lambda *args: unexpected_dispatches.append(True)
for file in (ROOT / 'RootDesk/MyDesk/Shared/Networking').glob('GameRequestBridge*Logic.mlua'):
    source = file.read_text(encoding='utf-8-sig')
    for name, raw_params in re.findall(r'@ExecSpace\("Server"\)\s*method void (\w+)\((.*?)\)', source, re.S):
        assert name not in checked_endpoints, ('Duplicate RPC', name)
        checked_endpoints.add(name)
        params = [p.strip().split() for p in raw_params.split(',')]
        values = [classes['GameRequestBridgeComponent']]
        defaults = {'string': 'action-001', 'integer': 1, 'number': 0.5, 'boolean': True}
        values.extend(lua.table() if p[0] == 'table' else defaults[p[0]] for p in params[1:])
        obj = classes[file.stem]
        lua.globals().senderUserId = 'owner-user'
        obj[name](obj, None, *values[1:])
        rpc_boundary_checks += 1
        lua.globals().senderUserId = 'foreign-user'
        obj[name](obj, *values)
        rpc_boundary_checks += 1
        lua.globals().senderUserId = 'owner-user'
        index = next((i for i,p in enumerate(params) if p[0] == 'string'), 1)
        values[index] = 'x' * 16385 if params[index][0] == 'string' else float('nan')
        obj[name](obj, *values)
        rpc_boundary_checks += 1
with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/RequestRateLimitData.csv').open(encoding='utf-8-sig', newline='') as rows:
    expected_endpoints = {row['functionName'] for row in csv.DictReader(rows)}
assert checked_endpoints == expected_endpoints, ('RPC coverage mismatch', checked_endpoints ^ expected_endpoints)
assert rpc_boundary_checks == 3 * len(expected_endpoints) and not unexpected_dispatches, 'RPC ingress reached application with invalid caller/payload'
support.RunRequest = original_runner
print(json.dumps({'ok': True, 'compiledMethods': compiled, 'scenarios': lua.globals().security_tests,
                  'rpcBoundaryChecks': rpc_boundary_checks,
                  'runtime': 'Lua 5.4 method bodies; explicit native/storage doubles'}, ensure_ascii=False))
