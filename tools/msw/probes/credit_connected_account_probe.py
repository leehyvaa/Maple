"""Generate a new connected account corpus through authored defaults and migration.

This is a pre-dispatch producer, not a way to reconstruct missing character data
from an already-finished synthetic expedition. All registered domains and complete
payloads are retained. Engine entity/catalog/JSON/clock services are host ports.
No native login, cross-server ownership or operational-capacity claim is made.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
for relative in ('tools/msw', 'tools/msw/probes'):
    sys.path.insert(0, str(ROOT / relative))

from mlua_test_harness import create_harness
from credit_authored_exploration_flow_probe import _restore_authored_scheduler, _reload
from credit_capacity_scenario import PRODUCER_MANIFEST_KIND, producer_hashes


ACCOUNT_CLASSES = (
    'CharacterProgressionRepositoryLogic', 'CharacterTemplateCatalogLogic',
    'StarterAppearanceCatalogLogic',
    'SquadRuleCatalogLogic', 'SpecialFormationRulesLogic',
    'CharacterDomainLogic', 'CharacterPersistencePolicyLogic',
    'CharacterMetaDomainLogic', 'EquipmentOptionContractLogic', 'EquipmentCatalogLogic',
    'EquipmentOptimizationLogic',
    'InventoryOperationCatalogLogic', 'PlayerInventorySupportLogic',
    'SkillProjectionDomainLogic', 'SkillCatalogCodecLogic', 'SkillCompatibilityCatalogLogic', 'FacilityLogic',
    'PendingJobMarketOutboxLogic', 'DurableOutboxPortLogic', 'LeagueTicketPolicyLogic',
    'FacilityStateDomainLogic', 'FacilityStatePolicyLogic',
    'PersistenceRuntimePolicyCatalogLogic', 'PersistenceDomainRegistrySupportLogic',
    'PersistenceDomainRegistryLogic', 'PersistencePayloadCodecLogic',
    'PersistenceTextKeyCodecLogic', 'PersistenceCodecAliasCatalogLogic',
    'PersistenceRecordShapeCodecLogic',
    'PersistenceAccountLayoutLogic',
    'ExplorationCheckpointCodecLogic',
    'PersistencePayloadCacheLogic', 'PaidCrystalLedgerLogic',
    # Resources normalization settles the paid/free crystal split (PlayerResourceComponent).
    'DimensionCrystalSplitLogic',
    'PlayerResourceMigrationSupportLogic', 'PlayerResourceSupportLogic',
    'MutationDifficultyPolicyLogic', 'CommerceEntitlementLogic',
    'EntitlementStateDomainLogic', 'CommerceEntitlementDomainLogic',
    'MonetizationCatalogLogic', 'ResourceLedgerSupportLogic', 'ResourceLedgerDomainLogic',
    'AccountInitializationLogic', 'AccountMigrationLogic',
)


def _plain(case: Any, value: Any) -> Any:
    g = case.lua.globals()
    return json.loads(str(g._HttpService.JSONEncode(g._HttpService, value)))


def account_case(existing_case: Any = None) -> Any:
    """Bind actual scripts to one explicit host entity; absent methods remain errors."""
    harness = create_harness() if existing_case is None else existing_case.h
    case = SimpleNamespace(h=harness, lua=harness.lua) if existing_case is None else existing_case
    _restore_authored_scheduler(case)
    for name in ACCOUNT_CLASSES:
        _reload(case, name)
    # This producer needs authored roster construction and its login revision, not the unrelated
    # snapshot methods whose multiline compound assignments are outside the shared
    # host loader grammar. No fake snapshot implementation is installed here.
    _reload(case, 'CharacterDataSupportLogic', {
        'BuildStarterRoster', 'ResolveStarterHighPotentialIndex', 'ApplyStarterRosterRevision',
        'ApplyStarterStatsRevision'})
    g = case.lua.globals()
    registry = g._PersistenceDomainRegistryLogic
    checked = registry.ValidateRegistry(registry)
    if not checked.ok:
        raise AssertionError('current account registry rejected: ' + str(checked.code))
    descriptors = _plain(case, registry.GetDescriptors(registry))
    case.descriptors = descriptors
    case.lua.execute('''
        accountComponents={}
        -- The engine supplies identity before component hydration. Reservation
        -- views bind to that identity; adding it after login loses the binding.
        accountOwner={Id='11111111-1111-4111-8111-111111111111',
            PlayerComponent={ProfileCode='host-connected-account'}}
        function accountOwner:GetComponent(name) return accountComponents[name] end
        function accountOwner:AddComponent(name) error('undeclared account component: '..name) end
    ''')
    for descriptor in descriptors:
        name = descriptor['componentType'].removeprefix('script.')
        cls = _reload(case, name)
        # IsServer is an engine base member, never an authored rule replacement.
        if cls.IsServer is None:
            cls.IsServer = lambda _: True
        cls.Entity = g.accountOwner
        g.accountComponents[descriptor['componentType']] = cls
    return case


def generate_account(*, profile: str = 'host-connected-account') -> dict:
    """Return all exact logical/stored values before any dispatch input exists."""
    if not isinstance(profile, str) or not profile or len(profile.encode('utf-8')) > 128:
        raise ValueError('bounded nonempty host profile is required')
    hashes = producer_hashes()
    case = account_case()
    g = case.lua.globals()
    g.accountOwner.PlayerComponent.ProfileCode = profile
    values = g._AccountInitializationLogic.BuildFirstLoginPayloads(
        g._AccountInitializationLogic, g.accountOwner, profile)
    expected = {row['key'] for row in case.descriptors}
    initial = _plain(case, values)
    if set(initial) != expected:
        raise AssertionError('authored first-login producer omitted registered domains: '
                             + repr(sorted(expected - set(initial))))
    migration = g._AccountMigrationLogic.MigrateDomainPayloads(
        g._AccountMigrationLogic, g.accountOwner, values)
    if not migration.ok:
        raise AssertionError('authored account migration rejected: ' + str(migration.code))
    # Lupa tables expose Python .values/.keys methods. Bracket access is required
    # for authored fields with those names; method attributes are not payloads.
    for key, raw in migration['values'].items():
        values[key] = raw
    registry = g._PersistenceDomainRegistryLogic
    if not registry.HydrateLogical(registry, g.accountOwner, values):
        raise AssertionError('authored 13-domain hydrate/schema validation rejected')
    encoded = registry.EncodePayloads(registry, values, registry.GetStorageKeys(registry))
    if not encoded.ok:
        raise AssertionError('authored account codec rejected: ' + str(encoded.code))
    decoded = registry.DecodePayloads(registry, encoded['values'], registry.GetStorageKeys(registry))
    if not decoded.ok:
        raise AssertionError('authored account codec cold decode rejected: ' + str(decoded.code))
    logical = _plain(case, values)
    stored = _plain(case, encoded['values'])
    decoded_logical = _plain(case, decoded['values'])
    for key in expected:
        if json.loads(logical[key]) != json.loads(decoded_logical[key]):
            raise AssertionError('whole-domain codec changed authored initial state: ' + key)
    after = producer_hashes()
    changed = sorted(name for name in hashes.keys() | after.keys() if hashes.get(name) != after.get(name))
    if changed:
        raise AssertionError('producer changed during account generation: ' + repr(changed))
    rows = [{
        'domain': key, 'logicalBytes': len(logical[key].encode('utf-8')),
        'storedBytes': len(stored[key].encode('utf-8')),
        'logicalSha256': hashlib.sha256(logical[key].encode('utf-8')).hexdigest(),
        'storedSha256': hashlib.sha256(stored[key].encode('utf-8')).hexdigest(),
    } for key in sorted(expected)]
    return {
        'scope': 'actual first-login defaults -> actual six-domain migration -> full registered hydrate and codec roundtrip, before dispatch',
        'corpusKind': 'AUTHORED_INITIAL_ACCOUNT_V1',
        'domainCount': len(expected), 'domains': rows,
        'migrationKeys': _plain(case, migration['keys']),
        'allRegisteredDomainsPreserved': True,
        'producerManifestKind': PRODUCER_MANIFEST_KIND, 'sourceHashes': hashes,
        'changedInputsDuringRun': changed,
        'nativeLoadExecuted': False, 'operationalPassClaimed': False,
        'excludedCosts': ['storage bootstrap reads/writes, recovery and login hooks are not yet executed by this pure corpus producer'],
        '_logical': logical, '_stored': stored, '_initial': initial,
        '_case': case,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profile', default='host-connected-account')
    args = parser.parse_args()
    result = generate_account(profile=args.profile)
    print(json.dumps({key: value for key, value in result.items() if not key.startswith('_')},
                     ensure_ascii=True, indent=2))


if __name__ == '__main__':
    main()
