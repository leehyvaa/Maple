"""Security suite entry point; importing it never runs test scenarios."""
from mlua_test_harness import ROOT, create_harness
import csv
import json
import re

def main():
    harness = create_harness()
    lua, classes, load_class = harness.lua, harness.classes, harness.load_class
    # TransferMarket now delegates the value boundary to the character domain.
    # Exercise that production sanitizer, including its legacy-level conversion.
    load_class('CharacterDomainLogic', {'SanitizeTransferCharacter', 'ResolveDisplayName', 'ConvertLegacyLevel'})
    load_class('PlayerResourceMarketDomainLogic')
    load_class('CharacterMetaDomainLogic', {'CountActiveCharacters', 'ValidateRosterCapacityData'})
    generation = load_class('CharacterGenerationCatalogLogic', {'GetRosterBaseCapacity', 'GetRosterMaxExtraSlots'})
    with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/CharacterGenerationRuleData.csv').open(encoding='utf-8-sig', newline='') as rows:
        generation.Rules = lua.table_from({row['ruleId']: int(row['numberValue']) for row in csv.DictReader(rows)})
    generation.IsReady = True
    load_class('PlayerRequestBridgeBootstrapSupportLogic', {'ConfigureRateLimits', 'Release'})
    economy = load_class('ResourceEconomyCatalogLogic', {'GetNumber'})
    with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/PlayerResourceRuleData.csv').open(encoding='utf-8-sig', newline='') as rows:
        economy.NumberRules = lua.table_from({row['ruleId']: float(row['numberValue']) for row in csv.DictReader(rows)})
    economy.IsReady = True
    economy.WalletEntries = lua.table()
    economy.WalletOrder = lua.table()
    economy.SettlementReady = True
    with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/ShopProductData.csv').open(encoding='utf-8-sig', newline='') as rows:
        lua.globals().security_shop_rows = lua.table_from(list(csv.DictReader(rows)), recursive=True)
    lua.globals().security_resource_get_data = classes['PlayerResourceComponent'].GetData
    # Snapshot availability (ae92273ef) enumerates the registry's storage keys; use the authored enabled domains
    # so every core domain stays readable and the ordinary full projection is exercised.
    with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/PersistenceDomainData.csv').open(encoding='utf-8-sig', newline='') as rows:
        storage_keys = [row['domainKey'] for row in csv.DictReader(rows) if row['enabled'] == 'true']
    lua.globals()._PersistenceDomainRegistryLogic.GetStorageKeys = lambda _: lua.table_from(storage_keys)
    lua.execute((ROOT / 'tools/msw/security_hardening_cases.lua').read_text(encoding='utf-8'))
    rpc_boundary_checks = 0
    payload_boundary_checks = 0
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
            # A bridge-only Maker diagnostic has no client payload to corrupt; ownership checks still apply.
            if len(params) == 1:
                continue
            index = next((i for i,p in enumerate(params) if p[0] == 'string'), 1)
            values[index] = 'x' * 16385 if params[index][0] == 'string' else float('nan')
            obj[name](obj, *values)
            rpc_boundary_checks += 1
            payload_boundary_checks += 1
    with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/RequestRateLimitData.csv').open(encoding='utf-8-sig', newline='') as rows:
        expected_endpoints = {row['functionName'] for row in csv.DictReader(rows)}
    assert checked_endpoints == expected_endpoints, ('RPC coverage mismatch', checked_endpoints ^ expected_endpoints)
    assert rpc_boundary_checks == 2 * len(expected_endpoints) + payload_boundary_checks and not unexpected_dispatches, 'RPC ingress reached application with invalid caller/payload'
    support.RunRequest = original_runner
    print(json.dumps({'ok': True, 'compiledMethods': harness.compiled(), 'scenarios': lua.globals().security_tests,
                      'rpcBoundaryChecks': rpc_boundary_checks,
                      'runtime': 'Lua 5.4 method bodies; explicit native/storage doubles'}, ensure_ascii=False))

if __name__ == "__main__":
    main()
