"""Invalid resource schemas cannot enter a migration or publish new account data."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


def resource_harness():
    h = create_harness()
    # The authored component consults its owner's real recovery port even on refusal.
    h.lua.execute('''
        _PlayerResourceComponent.Entity={GetComponent=function()return nil end}
    ''')
    return h


class ResourceSchemaMigrationRegression(unittest.TestCase):
    def test_unsupported_paid_crystal_storage_is_rejected_before_migration_and_not_normalized(self):
        h = resource_harness()
        h.load_class('PlayerResourceMigrationSupportLogic')
        h.lua.execute('''
            _ResourceEconomyCatalogLogic={EnsureLoaded=function()error('invalid paid share reached defaults')end}
            for _,paid in ipairs({false,'4',-1,0.5,9007199254740992,{schemaVersion=2,keep='paid'}}) do
                local data={schemaVersion=4,dataVersion=7,wallet={schemaVersion=1,dimension_crystal=10},
                    paidDimensionCrystal=paid,appliedOps={schemaVersion=1,old=true},unknown={keep=true}}
                local original=_HttpService:JSONEncode(data)
                local checked=_PlayerResourceMigrationSupportLogic:SupportValidateStoredSettings(data)
                assert(not checked.ok and checked.code=='RESOURCE_PAID_CRYSTAL_INVALID')
                assert(not _DimensionCrystalSplitLogic:Settle(data))
                assert(_HttpService:JSONEncode(data)==original,'save preparation cannot replace unsupported paid evidence')
                _PlayerResourceComponent.PayloadJson=original
                local result=_PlayerResourceComponent:MigrateToCurrent({}, {})
                assert(not result.ok and result.code=='RESOURCE_PAID_CRYSTAL_INVALID')
                assert(_PlayerResourceComponent.PayloadJson==original,'migration refusal must preserve the exact original bytes')
            end
        ''')

    def test_optional_legacy_paid_field_and_numeric_free_first_settlement_keep_their_contract(self):
        h = resource_harness()
        h.load_class('PlayerResourceMigrationSupportLogic')
        h.lua.execute('''
            local legacy={schemaVersion=4,dataVersion=7,wallet={schemaVersion=1,dimension_crystal=10}}
            assert(_PlayerResourceMigrationSupportLogic:SupportValidateStoredSettings(legacy).ok)
            local original=_HttpService:JSONEncode(legacy)
            assert(not _DimensionCrystalSplitLogic:Settle(legacy) and legacy.paidDimensionCrystal==nil)
            assert(_HttpService:JSONEncode(legacy)==original)
            for _,paid in ipairs({0,4,10,9007199254740991}) do
                local data={wallet={schemaVersion=1,dimension_crystal=10},paidDimensionCrystal=paid}
                assert(_PlayerResourceMigrationSupportLogic:SupportValidateStoredSettings(data).ok)
                local changed=_DimensionCrystalSplitLogic:Settle(data)
                assert(changed==(paid>10) and data.paidDimensionCrystal==math.min(paid,10))
                local cold=_HttpService:JSONDecode(_HttpService:JSONEncode(data))
                assert(not _DimensionCrystalSplitLogic:Settle(cold))
            end
        ''')

    def test_accepted_legacy_map_headers_are_completed_without_replacing_receipt_records(self):
        h = resource_harness()
        h.load_class('PlayerResourceMigrationSupportLogic')
        h.lua.execute('''
            Environment.IsPublishedPlay=function()return true end
            _ResourceLedgerCatalogLogic={GetStore=function()return 'WALLET'end}
            _ResourceEconomyCatalogLogic={EnsureLoaded=function()return true end,
                BuildInitialWallet=function()return {schemaVersion=1,ore=0,
                    low_mana_stone=0,mid_mana_stone=0,high_mana_stone=0}end,
                GetNumber=function(_,key)return ({ENERGY_MAX=100,ENERGY_RECHARGE_INTERVAL_MS=1000,
                    ENERGY_COST_PER_EXPEDITION=10})[key]end}
            _EntitlementStateDomainLogic={EnsureData=function()return {ok=true,changed=false}end}
            local logic=_PlayerResourceMigrationSupportLogic
            local base={schemaVersion=4,dataVersion=7,gold=77,wallet={schemaVersion=1,ore=123},
                appliedOps={schemaVersion=1,old=true},
                financialOps={schemaVersion=1,pending={status='DEBITED',fingerprint='preserve'}},
                energySpendAmounts={schemaVersion=1,old=10},energyRefunds={schemaVersion=1,old='refund'},
                unknown={keep=true}}
            assert(logic:SupportMigrateToCurrent(base,{}).ok)
            local baseline=_HttpService:JSONEncode(base)
            for _,key in ipairs({'financialOps','appliedOps','energySpendAmounts','energyRefunds',
                'tutorialState','progressionPity'}) do
                local data=_HttpService:JSONDecode(baseline)
                data[key].schemaVersion=nil
                assert(logic:SupportValidateStoredSettings(data).ok,'fixture must use an accepted legacy map')
                local version=data.dataVersion
                local result=logic:SupportMigrateToCurrent(data,{})
                assert(result.ok and result.changed and data[key].schemaVersion==1,
                    'accepted unversioned legacy map must complete the stored header before save: '..key)
                assert(data.gold==77 and data.wallet.ore==123 and data.appliedOps.old)
                assert(data.financialOps.pending.status=='DEBITED' and data.financialOps.pending.fingerprint=='preserve')
                assert(data.energySpendAmounts.old==10 and data.energyRefunds.old=='refund' and data.unknown.keep)
                local cold=_HttpService:JSONDecode(result.payloadJson)
                assert(cold.dataVersion==version+1 and not logic:SupportMigrateToCurrent(cold,{}).changed)
            end
        ''')

    def test_nested_mutation_config_versions_are_checked_before_runtime_normalization(self):
        h = resource_harness()
        h.load_class('PlayerResourceMigrationSupportLogic')
        h.lua.execute('''
            local logic=_PlayerResourceMigrationSupportLogic
            for _,version in ipairs({2,0,0.5,'1',false}) do
                local data={schemaVersion=4,gold=77,wallet={schemaVersion=1,ore=123},
                    mutationConfigs={schemaVersion=1,FOREST={schemaVersion=version,monsterTier='UPPER',
                        future={receipt='preserve'}}}}
                local before=_HttpService:JSONEncode(data)
                local result=logic:SupportValidateStoredSettings(data)
                assert(not result.ok,'runtime DTO normalization cannot downgrade an unsupported stored config')
                assert(result.code==(version==2 and 'RESOURCE_NESTED_SCHEMA_FUTURE_FOREST'
                    or 'RESOURCE_NESTED_SCHEMA_INVALID_FOREST'))
                assert(_HttpService:JSONEncode(data)==before)
            end
            for _,config in ipairs({{schemaVersion=1,monsterTier='UPPER'},{monsterTier='UPPER'}}) do
                assert(logic:SupportValidateStoredSettings({mutationConfigs={schemaVersion=1,FOREST=config}}).ok)
            end
            local resource=_PlayerResourceComponent
            resource.PayloadJson='{"schemaVersion":4,"gold":77,"mutationConfigs":{"schemaVersion":1,"FOREST":{"schemaVersion":2,"future":{"keep":true}}}}'
            local before=resource.PayloadJson
            _ResourceEconomyCatalogLogic={EnsureLoaded=function()error('unsupported stored config reached defaults')end}
            local rejected=resource:MigrateToCurrent(nil,nil)
            assert(not rejected.ok and rejected.code=='RESOURCE_NESTED_SCHEMA_FUTURE_FOREST')
            assert(resource.PayloadJson==before,'migration refusal must preserve the exact stored bytes')
        ''')

    def test_optional_energy_receipt_maps_fill_without_an_unrelated_migration(self):
        h = resource_harness()
        h.load_class('PlayerResourceMigrationSupportLogic')
        h.lua.execute('''
            Environment.IsPublishedPlay=function()return true end -- no Maker minimums, no live engine
            _ResourceLedgerCatalogLogic={GetStore=function()return 'WALLET'end}
            _ResourceEconomyCatalogLogic={EnsureLoaded=function()return true end,
                BuildInitialWallet=function()return {schemaVersion=1,ore=0,
                    low_mana_stone=0,mid_mana_stone=0,high_mana_stone=0}end,
                GetNumber=function(_,key)return ({ENERGY_MAX=100,ENERGY_RECHARGE_INTERVAL_MS=1000,
                    ENERGY_COST_PER_EXPEDITION=10})[key]end}
            -- Entitlement readiness is an unrelated port; mutation normalization and receipt ledgers are authored.
            _EntitlementStateDomainLogic={EnsureData=function()return {ok=true,changed=false}end}
            local logic=_PlayerResourceMigrationSupportLogic
            for _,missing in ipairs({'energySpendAmounts','energyRefunds'}) do
                local data={schemaVersion=4,dataVersion=7,gold=77,
                    wallet={schemaVersion=1,ore=123,low_mana_stone=0,mid_mana_stone=0,high_mana_stone=0},
                    energy={current=100,max=100,rechargeIntervalMs=1000,nextRechargeAtUtcMs=0},
                    appliedOps={schemaVersion=1,old=true},appliedOpOrder={'__ORDER_SENTINEL__','old'},
                    financialOps={schemaVersion=1,pending={status='DEBITED',fingerprint='preserve'}},
                    financialOpOrder={'__ORDER_SENTINEL__','pending'},
                    energySpendAmounts={schemaVersion=1,old=10},energyRefunds={schemaVersion=1,old='refund'},
                    progressionPity={schemaVersion=1,midPromotionSealFailures=0,highAscensionCoreFailures=0},
                    tutorialState={schemaVersion=1,flowId='FLOW_MAIN',stepId='ENTER_EXPEDITION',completed=true,
                        skipped=false,grantGeneration=1,rewardGranted=true},
                    audioSettings={schemaVersion=1,masterVolume=1,bgmVolume=1,sfxVolume=1},
                    displaySettings={schemaVersion=1,reducedMotion=false},mutationConfigs={schemaVersion=1},
                    unknown={receiptId='preserve'}}
                data[missing]=nil
                local result=logic:SupportMigrateToCurrent(data,{})
                assert(result.ok and result.changed and data[missing].schemaVersion==1,
                    'a missing optional map must not depend on an unrelated balance or settings change')
                assert(data.gold==77 and data.wallet.ore==123 and data.appliedOps.old)
                assert(data.financialOps.pending.status=='DEBITED' and data.unknown.receiptId=='preserve')
                local retained=missing=='energySpendAmounts' and data.energyRefunds.old or data.energySpendAmounts.old
                assert(retained==(missing=='energySpendAmounts' and 'refund' or 10))
                local cold=_HttpService:JSONDecode(result.payloadJson)
                local again=logic:SupportMigrateToCurrent(cold,{})
                assert(again.ok and not again.changed and cold.dataVersion==8 and cold[missing].schemaVersion==1)
            end
        ''')

    def test_version_steps_fill_missing_fields_and_preserve_existing_balances_and_receipt_order(self):
        h = resource_harness()
        h.load_class('PlayerResourceMigrationSupportLogic')
        h.lua.execute('''
            _ResourceEconomyCatalogLogic={BuildInitialWallet=function()return {schemaVersion=1,ore=0}end}
            local logic=_PlayerResourceMigrationSupportLogic
            for version=1,4 do
                local energy={current=555,max=100,rechargeIntervalMs=1000,nextRechargeAtUtcMs=9000}
                local wallet={schemaVersion=1,ore=123}
                local appliedOrder={'__ORDER_SENTINEL__','mail:newer','mail:older'}
                local financialOrder={'__ORDER_SENTINEL__','market:newer','market:older'}
                local data={schemaVersion=version,dataVersion=7,gold=77,energy=energy,wallet=wallet,
                    appliedOps={schemaVersion=1,['mail:newer']=true,['mail:older']=true},
                    appliedOpOrder=appliedOrder,financialOpOrder=financialOrder,
                    financialOps={schemaVersion=1,['market:newer']={status='DEBITED',fingerprint='preserve'}},
                    future={keep=true}}
                logic:SupportMigrateResourceSchemaVersions(data,100,1000)
                assert(data.schemaVersion==4 and data.energy==energy and data.wallet==wallet)
                assert(data.energy.current==555 and data.wallet.ore==123 and data.gold==77)
                assert(data.appliedOpOrder==appliedOrder and data.financialOpOrder==financialOrder)
                local cold=_HttpService:JSONDecode(_HttpService:JSONEncode(data))
                assert(not logic:SupportMigrateResourceSchemaVersions(cold,100,1000).changed)
                assert(cold.energy.current==555 and cold.wallet.ore==123)
                assert(cold.appliedOpOrder[2]=='mail:newer' and cold.financialOpOrder[2]=='market:newer')
                assert(cold.financialOps['market:newer'].status=='DEBITED' and cold.future.keep)
            end
        ''')

    def test_present_malformed_nested_maps_fail_before_defaults_or_receipt_normalization(self):
        h = resource_harness()
        h.load_class('PlayerResourceMigrationSupportLogic')
        h.lua.execute('''
            local logic=_PlayerResourceMigrationSupportLogic
            for _,key in ipairs({'wallet','appliedOps','financialOps','energySpendAmounts','energyRefunds',
                'progressionPity','tutorialState','mutationConfigs'}) do
                for _,bad in ipairs({false,123,'invalid'}) do
                    local data={schemaVersion=4,gold=77,wallet={schemaVersion=1,ore=123}}
                    data[key]=bad
                    local before=_HttpService:JSONEncode(data)
                    local result=logic:SupportValidateStoredSettings(data)
                    assert(not result.ok and result.code=='RESOURCE_NESTED_SCHEMA_INVALID_'..key)
                    assert(_HttpService:JSONEncode(data)==before)
                end
                for _,version in ipairs({0,0.5,'1',false}) do
                    local data={[key]={schemaVersion=version,receipt={fingerprint='preserve'}}}
                    local before=_HttpService:JSONEncode(data)
                    local result=logic:SupportValidateStoredSettings(data)
                    assert(not result.ok and result.code=='RESOURCE_NESTED_SCHEMA_INVALID_'..key)
                    assert(_HttpService:JSONEncode(data)==before)
                end
            end
            -- Optional maps without a version still enter the existing legacy normalization.
            local legacy={appliedOps={['mail:claimed']=true},financialOps={receipt={status='DEBITED'}},
                energySpendAmounts={spend=10},energyRefunds={spend='refund'}}
            assert(logic:SupportValidateStoredSettings(legacy).ok)
            local resource=_PlayerResourceComponent
            resource.PayloadJson='{"schemaVersion":4,"gold":77,"wallet":{"schemaVersion":1,"ore":123},"appliedOps":false}'
            local before=resource.PayloadJson
            _ResourceEconomyCatalogLogic={EnsureLoaded=function()error('must reject before defaults')end}
            local result=resource:MigrateToCurrent(nil,nil)
            assert(not result.ok and resource.PayloadJson==before)
        ''')

    def test_invalid_schema_is_rejected_before_catalog_or_payload_changes(self):
        h = resource_harness()
        h.load_class('PlayerResourceMigrationSupportLogic')
        h.lua.execute('''
            _ResourceEconomyCatalogLogic={EnsureLoaded=function()error('invalid schema reached migration')end}
            local logic=_PlayerResourceMigrationSupportLogic
            for _,version in ipairs({0,-1,1.5,3.5,'4',false,math.huge,0/0,{}}) do
                local data={schemaVersion=version,gold=77,wallet={schemaVersion=1,ore=123},
                    financialOps={schemaVersion=1,receipt={status='DEBITED',fingerprint='preserve'}}}
                local success,result=pcall(function()return logic:SupportMigrateToCurrent(data,{})end)
                assert(success and not result.ok and result.code=='RESOURCE_SCHEMA_INVALID')
                assert(data.gold==77 and data.wallet.ore==123 and data.financialOps.receipt.status=='DEBITED')
                assert(data.schemaVersion==version or (version~=version and data.schemaVersion~=data.schemaVersion))
            end
            local missing=logic:SupportMigrateToCurrent({gold=77},{})
            assert(not missing.ok and missing.code=='RESOURCE_SCHEMA_MISSING')
            local future=logic:SupportMigrateToCurrent({schemaVersion=5,gold=77},{})
            assert(not future.ok and future.code=='RESOURCE_SCHEMA_FUTURE')
        ''')

    def test_released_integer_versions_continue_through_existing_migration_steps(self):
        h = resource_harness()
        h.load_class('PlayerResourceMigrationSupportLogic')
        h.lua.execute('''
            _ResourceEconomyCatalogLogic={BuildInitialWallet=function()return {schemaVersion=1,ore=0}end}
            local logic=_PlayerResourceMigrationSupportLogic
            for version=1,4 do
                local data={schemaVersion=version,dataVersion=7,gold=77,
                    appliedOps={schemaVersion=1,['mail:claimed']=true},
                    financialOps={schemaVersion=1,['market:pending']={status='DEBITED',fingerprint='preserve'}}}
                local result=logic:SupportMigrateResourceSchemaVersions(data,100,1000)
                assert(data.schemaVersion==4 and data.gold==77)
                assert(data.appliedOps['mail:claimed'] and data.financialOps['market:pending'].fingerprint=='preserve')
                assert(result.changed==(version<4))
            end
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
