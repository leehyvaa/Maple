"""Released mLua reload of new presentation repairs. Native storage is an in-memory port.

No network or operational DB access. DE_RELEASED_SNAPSHOT is an existing private
backup file; only byte/credit measurements may be written to DE_ROLLBACK_REPORT.
"""
import csv
import io
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import mlua_test_harness as harness_module
import bootstrap_load_retry_regression as bootstrap_fixture

RELEASE = 'a23a64a6a1805e506e95f4705924e4008c46e1fd'


class PresentationRepairRollbackRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old_tree = tempfile.TemporaryDirectory(prefix='de-rollback-source-')
        cls.old_root = Path(cls.old_tree.name)
        archive = subprocess.check_output(
            ['git', 'archive', '--format=tar', RELEASE, 'RootDesk/MyDesk'], cwd=ROOT)
        with tarfile.open(fileobj=io.BytesIO(archive)) as source:
            for entry in source.getmembers():
                if not entry.isfile() or not entry.name.endswith(('.mlua', '.csv')):
                    continue
                target = cls.old_root / entry.name
                assert target.resolve().is_relative_to(cls.old_root.resolve())
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(source.extractfile(entry).read())
        cls.measurements = []

    @classmethod
    def tearDownClass(cls):
        report = os.environ.get('DE_ROLLBACK_REPORT')
        if report:
            Path(report).write_text(json.dumps({
                'rollbackRevision': RELEASE, 'nativeBillingMeasured': False,
                'creditModel': '2 * sum(max(1, ceil(value UTF-8 bytes / 4000))) for TransactSet',
                'cases': cls.measurements}, ensure_ascii=False, indent=2), encoding='utf-8')
        cls.old_tree.cleanup()

    def copied_domains(self):
        source = os.environ.get('DE_RELEASED_SNAPSHOT')
        if not source:
            self.skipTest('DE_RELEASED_SNAPSHOT must name an already-local private backup')
        docs = [json.loads(line)['document'] for line in Path(source).read_text(encoding='utf-8-sig').splitlines()]
        return next(d['domains'] for d in docs if d['kind'] == 'DE_ACCOUNT_RESET_BACKUP')

    def make_case(self, physical, *, old=False):
        case = bootstrap_fixture.BootstrapCodecRewriteRegressionTests()
        source = self.old_root if old else ROOT
        with patch.object(harness_module, 'ROOT', source), patch.object(bootstrap_fixture, 'ROOT', source):
            lua = case.make_case()
            case.h.load_class('PlayerResourceMigrationSupportLogic')
            case.h.load_class('PlayerResourceMarketDomainLogic')
            case.h.load_class('ResourceEconomyCatalogLogic')
            case.h.load_class('ResourceEconomyCatalogSupportLogic')
            lua.globals()._EntitlementStateDomainLogic = case.h.load_class('EntitlementStateDomainLogic')
        # Stable host JSON order makes byte/credit reports reproducible; this is a native JSON port.
        encode = lua.globals()._HttpService.JSONEncode
        lua.globals()._HttpService.JSONEncode = lambda receiver, value: json.dumps(
            json.loads(encode(receiver, value)), ensure_ascii=False, sort_keys=True, separators=(',', ':'))
        catalogs = source / 'RootDesk/MyDesk/Data/Catalogs'
        with (catalogs / 'ResourceLedgerData.csv').open(encoding='utf-8-sig', newline='') as stream:
            ledger = [r for r in csv.DictReader(stream) if r['enabled'] == 'true']
        with (catalogs / 'PlayerResourceRuleData.csv').open(encoding='utf-8-sig', newline='') as stream:
            rules = {r['ruleId']: float(r['numberValue']) for r in csv.DictReader(stream) if r['enabled'] == 'true'}
        lua.globals().rollback_wallet_order = lua.table_from([r['itemId'] for r in ledger if r['store'] == 'WALLET'])
        lua.globals().rollback_stores = lua.table_from({r['itemId']: r['store'] for r in ledger})
        lua.globals().rollback_rules = lua.table_from(rules)
        lua.globals().rollback_defaults = lua.table_from(dict(schemaVersion=1, **{
            r['itemId']: int(r['initialAmount']) for r in ledger if r['store'] == 'WALLET'}))
        lua.globals().rewrite_durable = lua.table_from(physical)
        lua.execute('''
            _UtilLogic.NewGuid=function() return '0123456789abcdef0123456789abcdef' end
            local registry=_PersistenceDomainRegistryLogic
            local layout=_PersistenceAccountLayoutLogic:Expand(rewrite_durable,registry:GetStorageKeys())
            assert(layout.ok,layout.code)
            local decoded=registry:DecodePayloads(layout.values)
            assert(decoded.ok,decoded.code)
            local resource=_HttpService:JSONDecode(decoded.values.Resources)
            rollback_wallet=copy(resource.wallet)
            rollback_energy=copy(resource.energy)
            _ResourceLedgerCatalogLogic={GetStore=function(_,key) return rollback_stores[key] end}
            _ResourceEconomyCatalogLogic=setmetatable({EnsureLoaded=function()return true end,
                WalletOrder=rollback_wallet_order,
                BuildInitialWallet=function()return copy(rollback_defaults)end,
                GetNumber=function(_,key)return rollback_rules[key]end},{__index=_ResourceEconomyCatalogLogic})
            -- Entitlement normalization is authored on both a23 and current code.
            -- Only catalog readiness/default lookup is a deterministic data-backed host port.
            _MonetizationCatalogLogic={EnsureLoaded=function()return true end,
                GetWalletDefaults=function()return copy(rollback_defaults)end}
            local create=rewrite_new_session
            rewrite_new_session=function()
                create()
                local resource=rewrite_components['script.PlayerResourceComponent']
                resource.MigrateToCurrent=function(self)
                    local result=_PlayerResourceMigrationSupportLogic:SupportMigrateToCurrent(self:CreateWorkingCopy(),{})
                    if result.payloadJson~=nil then self.PayloadJson=result.payloadJson end
                    return result
                end
                resource.ValidatePayload=function(self)
                    return _PlayerResourceSupportLogic:SupportValidatePayload(self:GetData())
                end
            end
            local storage=rewrite_storages['rewrite-profile']
            storage.TransactSetAndWait=function(_,values)
                assert(rewrite_manager.IsLoading and not rewrite_manager.RequestReady)
                rewrite_writes=rewrite_writes+1
                table.insert(rewrite_batches,copy(values))
                local keys={}
                for key,value in pairs(values)do rewrite_durable[key]=value;table.insert(keys,key)end
                return 0,keys
            end
            rewrite_new_session()
        ''')
        return case

    def logical(self, case, physical):
        lua = case.lua
        lua.globals().rollback_physical = lua.table_from(physical)
        return json.loads(lua.eval('''(function()
            local r=_PersistenceDomainRegistryLogic
            local expanded=_PersistenceAccountLayoutLogic:Expand(rollback_physical,r:GetStorageKeys())
            assert(expanded.ok,expanded.code)
            local decoded=r:DecodePayloads(expanded.values)
            assert(decoded.ok,decoded.code)
            return _HttpService:JSONEncode(decoded.values)
        end)()'''))

    def run_rollback(self, bundled):
        original = self.copied_domains()
        case = self.make_case(original)
        lua = case.lua
        before = self.logical(case, original)
        lua.globals().rollback_bundle = bundled
        lua.execute('''
            _ResiliencePolicyLogic={IsEnabled=function(_,flag)
                return flag=='RESILIENCE_REPAIR_AUDIO_V1_ENABLED' or flag=='RESILIENCE_REPAIR_DISPLAY_V1_ENABLED' end}
            local r=_PersistenceDomainRegistryLogic
            local expanded=_PersistenceAccountLayoutLogic:Expand(rewrite_durable,r:GetStorageKeys())
            local logical=r:DecodePayloads(expanded.values).values
            local data=_HttpService:JSONDecode(logical.Resources)
            assert(_PlayerResourceSupportLogic:SupportValidatePayload(data),'source resource invalid')
            data.audioSettings={schemaVersion=1,masterVolume='invalid',bgmVolume=0.25,sfxVolume=9,extra='keep'}
            data.displaySettings='invalid'
            logical.Resources=_HttpService:JSONEncode(data)
            local encoded=r:EncodePayloads(logical);assert(encoded.ok,encoded.code)
            _PersistenceAccountLayoutLogic.EnableBundleMigrations=rollback_bundle
            -- Generate both released physical formats from the same representative account.
            local legacy={bundles={},confirmed=encoded.values,physicalConfirmed=encoded.values}
            local physical=_PersistenceAccountLayoutLogic:Prepare(legacy,encoded.values,r:GetStorageKeys(),true)
            assert(physical.ok,physical.code)
            rewrite_durable=copy(physical.values)
            rollback_source=copy(rewrite_durable)
            _PersistenceAccountLayoutLogic.EnableBundleMigrations=false
            rewrite_new_session()
            rewrite_manager:LoadAndBootstrap()
            assert(rewrite_manager.RequestReady,'new repair bootstrap failed')
            assert(rewrite_writes==1 and rewrite_kicks==0,'repair must be one acknowledged transaction')
        ''')
        repaired = dict(lua.globals().rewrite_durable.items())
        quarantine = {k: v for k, v in repaired.items() if k.startswith('quarantine:presentation:')}
        self.assertEqual(len(quarantine), 1)
        qkey, qraw = next(iter(quarantine.items()))
        anchor = 'PlayerCore' if bundled else 'Resources'
        self.assertEqual(qraw, lua.globals().rollback_source[anchor])
        after = self.logical(case, repaired)
        for key, raw in before.items():
            a, b = json.loads(raw), json.loads(after[key])
            if key == 'Resources':
                for field in ('audioSettings', 'displaySettings', 'dataVersion'):
                    a.pop(field, None); b.pop(field, None)
            self.assertTrue(a == b, 'new repair changed domain '+key)
        old = self.make_case(repaired, old=True)
        old.lua.execute('''
            rewrite_manager:LoadAndBootstrap()
            assert(rewrite_manager.RequestReady and rewrite_manager.LoadSucceeded,'released bootstrap rejected repaired account')
            assert(rewrite_writes==0 and rewrite_kicks==0,'rollback must not rewrite already-current account')
            assert(rewrite_reads==1,'quarantine added a normal-login storage read')
            assert(_PlayerResourceSupportLogic:SupportValidatePayload(
                rewrite_components['script.PlayerResourceComponent']:GetData()),'released full resource validator rejected repair')
        ''')
        self.assertTrue(dict(old.lua.globals().rewrite_durable.items()) == repaired, 'released reload changed durable bytes')
        old_logical = self.logical(old, repaired)
        self.assertEqual(set(old_logical), set(after))
        for key in after:
            self.assertTrue(json.loads(old_logical[key]) == json.loads(after[key]), 'released decode changed domain '+key)
        # A later old-code save updates only its selected account keys; opaque quarantine survives.
        old.lua.execute('''
            local r=_PersistenceDomainRegistryLogic
            local state=_PersistenceAccountLayoutLogic:Expand(rewrite_durable,r:GetStorageKeys()).state
            local logical=r:DecodePayloads(state.confirmed).values
            local data=_HttpService:JSONDecode(logical.Resources)
            data.audioSettings.bgmVolume=0.5;data.dataVersion=data.dataVersion+1
            local encoded=r:EncodePayloads({Resources=_HttpService:JSONEncode(data)},{'Resources'})
            assert(encoded.ok)
            local saved=_PersistenceAccountLayoutLogic:Prepare(state,encoded.values,{'Resources'},false)
            assert(saved.ok,saved.code)
            for key,raw in pairs(saved.values)do rewrite_durable[key]=raw end
        ''')
        old_saved = dict(old.lua.globals().rewrite_durable.items())
        self.assertEqual(old_saved[qkey], qraw)
        new_again = self.make_case(old_saved)
        new_again.lua.execute('''rewrite_manager:LoadAndBootstrap()
            assert(rewrite_manager.RequestReady and rewrite_writes==0 and rewrite_kicks==0 and rewrite_reads==1)''')
        self.assertTrue(dict(new_again.lua.globals().rewrite_durable.items()) == old_saved, 'new reload changed old-save bytes')
        batch = dict(lua.globals().rewrite_batches[1].items())
        credits = lambda raw: max(1, math.ceil(len(raw.encode('utf-8')) / 4000))
        row = {'layout': 'bundled' if bundled else 'legacy', 'domains': len(after),
               'quarantineKeys': len(quarantine), 'keyBytes': len(qkey.encode('utf-8')),
               'quarantineValueBytes': len(qraw.encode('utf-8')),
               'additionalSetCredits': 2 * credits(qraw),
               'transactionKeys': len(batch),
               'transactionValueBytes': sum(len(raw.encode('utf-8')) for raw in batch.values()),
               'transactionSetCredits': 2 * sum(credits(raw) for raw in batch.values()),
               'normalReloadAdditionalReads': 0, 'normalReloadAdditionalWrites': 0,
               'oldReloadWrites': old.lua.globals().rewrite_writes}
        self.measurements.append(row)

    def test_released_code_reloads_repaired_legacy_account_and_keeps_quarantine(self):
        self.run_rollback(False)

    def test_released_code_reloads_repaired_bundled_account_and_keeps_quarantine(self):
        self.run_rollback(True)

    def test_quarantine_bounds_reject_before_mutating_batch(self):
        h = harness_module.create_harness()
        h.load_class('PersistenceBootstrapWriteBatchLogic')
        h.lua.execute('''
            local batch=_PersistenceBootstrapWriteBatchLogic
            local id='0123456789abcdef0123456789abcdef'
            for _,n in ipairs({4000,4001,300000})do
                local raw=string.rep('x',n)
                local physical={keys={'Resources'},values={Resources='corrected'}}
                local result=batch:AddQuarantineCopies(physical,{'Resources','Resources'},
                    {bundles={}},{Resources=raw},id)
                assert(result.ok and #result.copies==1 and #physical.keys==2)
                assert(physical.values[result.copies[1].key]==raw)
            end
            for _,reason in ipairs({'SIZE','KEY','COUNT','COLLISION','MISSING'})do
                local physical={keys={'Resources'},values={Resources='corrected'}}
                local raw=reason=='SIZE' and string.rep('x',300001) or 'source'
                local copyId=reason=='KEY' and string.rep('x',100) or id
                if reason=='COUNT' then for i=2,20 do
                    table.insert(physical.keys,'k'..i);physical.values['k'..i]='retained' end end
                if reason=='COLLISION' then physical.values['quarantine:presentation:'..id..':Resources']='retained' end
                local before=_HttpService:JSONEncode(physical)
                local result=batch:AddQuarantineCopies(physical,{'Resources'}, {bundles={}},
                    reason=='MISSING' and {} or {Resources=raw},copyId)
                assert(not result.ok and _HttpService:JSONEncode(physical)==before,reason)
            end
        ''')

    def test_released_reload_and_duplicate_pick_keep_stable_chest_journal_and_single_grant(self):
        case = self.make_case(self.copied_domains())
        lua = case.lua
        lua.execute('''
            rewrite_manager:LoadAndBootstrap();assert(rewrite_manager.RequestReady)
            local resource=setmetatable({Entity=rewrite_owner,PayloadJson=
                rewrite_components['script.PlayerResourceComponent'].PayloadJson,CachedJson=''},
                {__index=_PlayerResourceComponent})
            rewrite_components['script.PlayerResourceComponent']=resource
            local league=rewrite_components['script.PlayerLeagueComponent']
            local data=league:GetData()
            data.pendingSettlement={active=true,settlementId='rollback-chest-settlement',rewardChest={
                schemaVersion=1,grantOperationId='league-chest:rollback-one',pickedSlot=1,pickedAtUtcMs=1000,
                slots={{slot=1,itemId='gold',amount=25},{slot=2,itemId='gold',amount=50}}}}
            league.PayloadJson=_HttpService:JSONEncode(data)
            rollback_gold_before=resource:GetData().gold
            local granted=resource:AddGoldOnce('league-chest:rollback-one',25)
            assert(granted.ok and resource:GetData().gold==rollback_gold_before+25)
            DataStorageKeyInfo=function(key,version,tag)return {Key=key,Version=version,Tag=tag}end
            rewrite_storages['rewrite-profile'].TransactSetByInfoAndWait=function(_,tagged)
                local keys={}
                for info,raw in pairs(tagged)do
                    rewrite_durable[info.Key]=raw;table.insert(keys,info)
                end
                return 0,keys
            end
            rewrite_manager:MarkDomainsDirty({'Resources','League'})
            assert(rewrite_manager:SaveDomainsAtomicAndWait({'Resources','League'},'LEAGUE_REWARD_CHEST'))
            local raw=rewrite_durable['opsjournal:league-chest:rollback-one'];assert(type(raw)=='string')
            local journal=_HttpService:JSONDecode(raw)
            assert(journal.eventId=='league-chest:rollback-one' and journal.chestRecovery.pickedSlot==1)
        ''')
        committed = dict(lua.globals().rewrite_durable.items())
        old = self.make_case(committed, old=True)
        old.h.load_class('LeagueApplicationLogic', {'PickRewardChest', 'Failure'})
        old.h.load_class('PlayerLeagueComponent', {'ValidateStoredRecord'})
        old.lua.globals().rollback_expected_gold = lua.globals().rollback_gold_before + 25
        old.lua.execute('''
            rewrite_manager:LoadAndBootstrap();assert(rewrite_manager.RequestReady and rewrite_writes==0)
            local league=rewrite_components['script.PlayerLeagueComponent']
            local resource=rewrite_components['script.PlayerResourceComponent']
            assert(_PlayerLeagueComponent:ValidateStoredRecord(league:GetData()))
            league.RestorePayload=function(self,raw)self.PayloadJson=raw end
            resource.RestorePayload=function(self,raw)self.PayloadJson=raw end
            resource.AddGoldOnce=function()error('old duplicate pick attempted a second grant')end
            _LeagueRewardChestDomainLogic={MaxSlotCount=3}
            _LeagueApplicationLogic.ResolveDomains=function()return {league=league,resources=resource}end
            _LeagueApplicationLogic.ResolveProfile=function()return {}end
            _LeagueProjectionSupportLogic={BuildLeagueView=function()return {}end}
            local result=_LeagueApplicationLogic:PickRewardChest(rewrite_owner,'rollback-chest-settlement',2,'old-client')
            assert(result.ok and result.duplicate and resource:GetData().gold==rollback_expected_gold)
            assert(rewrite_writes==0,'duplicate pick rewrote the old account')
        ''')
        self.assertTrue(dict(old.lua.globals().rewrite_durable.items()) == committed,
                        'old client changed committed chest or stable journal bytes')


if __name__ == '__main__':
    unittest.main(verbosity=2)
