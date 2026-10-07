"""Authored resource migration/load gate with isolated copy and component ports; no DB or Maker."""
import json
import sys
import unittest
from pathlib import Path
from lupa.lua54 import LuaRuntime, lua_type

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import method_bodies, lower_compound_assignments, lower_continue


class RecoveredResourceMigrationRegression(unittest.TestCase):
    def setUp(self):
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        sources = {
            'Exploration/Domain/ManualProgressionCargoSupportLogic': {'GetOrderedResourceIds'},
            'Exploration/Domain/ManualRewardSummaryDomainLogic': {'GetOrderedResourceIds',
                'CreateRecoveredResources', 'ValidateRecoveredResources', 'EnsureRecoveredResources',
                'EnsureRunRecoveredResources', 'ValidateRunRecoveredResources', 'EnsureRunRecoveredResourcesForRun', 'AddRecoveredResources'},
            'Exploration/State/PlayerRunStateComponent': {'MigrateToCurrent'},
            'Settlement/SettlementLogic': {'BuildRecoveredWallet'},
            'Settlement/Policy/SettlementRewardPolicyLogic': {'BuildRecoveredWallet'},
        }
        for relative, selected in sources.items():
            path = ROOT / 'RootDesk/MyDesk' / (relative + '.mlua')
            obj = self.lua.table()
            self.lua.globals()['_' + path.stem] = obj
            for name, params, body in method_bodies(path.read_text(encoding='utf-8-sig')):
                if name in selected:
                    names = [p.strip().split()[-1] for p in params.split(',') if p.strip()]
                    obj[name] = self.lua.eval('function(self' + (', ' + ', '.join(names) if names else '') + ')\n'
                        + lower_continue(lower_compound_assignments(body)) + '\nend')
        self.lua.execute('''
            function log() end
            function log_error() end
            function copy(value)
                if type(value)~='table' then return value end
                local result={} for key,item in pairs(value)do result[key]=copy(item)end return result
            end
            _MasterDataValueLogic={CopyValue=function(_,value)return copy(value)end}
            gradeReads=0
            _ResourceEconomyCatalogLogic={GetSettlementNumber=function()return 10000 end,
                GetSettlementGrade=function()gradeReads=gradeReads+1
                    return {lowOreNumerator=1,lowOreDenominator=2,highOreNumerator=1,highOreDenominator=10}end}
            resources=_ManualRewardSummaryDomainLogic
            old={schemaVersion=1,low_ore=113,high_ore=17,mid_mana_stone=4,
                legacyMarker='preserve',future_resource=51,receipt={operationId='old-drop',applied=true}}
            party={partyId='p',recoveredResources=old}
            manual={parties={p=party,other={partyId='other',recoveredResources={schemaVersion=2,low_ore=7}}}}
            data={schemaVersion=1,dataVersion=9,version=7,run={schemaVersion=1,manual=manual}}
            _PlayerRunStateComponent.CreateWorkingCopy=function()return copy(data)end
            _ContentBuildCatalogLogic={IsSupportedStoredPatchPolicy=function()return true end}
            _ExplorationCombatDefeatDomainLogic={MigrateLegacyCombatDefeatState=function()return {ok=true,changed=false}end}
            _ManualExplorationRivalPlunderPolicyLogic={EnsureRivalPlunderPolicy=function()return {ok=true,changed=false}end}
            _PlayerRunStateComponent.RestorePayload=function()error('failed migration must not publish')end
        ''')

    def snapshot(self, value):
        def decode(item):
            if lua_type(item) != 'table':
                return item
            return {str(k): decode(v) for k, v in item.items()}
        return json.dumps(decode(value), sort_keys=True)

    def test_v1_and_unversioned_migration_preserve_old_fields_source_and_retry(self):
        for version in ('1', 'nil'):
            with self.subTest(version=version):
                self.setUp()
                self.lua.execute('old.schemaVersion=' + version)
                before = self.snapshot(self.lua.globals().old)
                self.lua.execute('''
                    local converted=resources:EnsureRecoveredResources(party)
                    assert(converted.schemaVersion==2 and converted~=old)
                    assert(converted.low_ore==113 and converted.high_ore==17 and converted.mid_mana_stone==4)
                    assert(converted.future_resource==51 and converted.legacyMarker=='preserve')
                    assert(converted.receipt.operationId=='old-drop' and converted.receipt.applied)
                    assert(converted.low_mana_stone==0 and converted.high_mana_stone==0)
                    assert(resources:EnsureRecoveredResources(party)==converted)
                    assert(resources:EnsureRunRecoveredResources(manual).ok)
                    assert(resources:EnsureRunRecoveredResources(manual).changed==false)
                ''')
                self.assertEqual(before, self.snapshot(self.lua.globals().old))
                saved = self.snapshot(self.lua.globals().party.recoveredResources)
                self.lua.globals().reloaded = self.lua.table_from(json.loads(saved), recursive=True)
                self.lua.execute('''
                    local restored=resources:EnsureRecoveredResources({recoveredResources=reloaded})
                    assert(restored==reloaded and restored.low_ore==113 and restored.high_ore==17)
                    assert(restored.future_resource==51 and restored.receipt.operationId=='old-drop')
                ''')
                self.assertEqual(saved, self.snapshot(self.lua.globals().reloaded))

    def test_absent_map_is_initialized_without_replacing_existing_v2_balances(self):
        self.lua.execute('''
            party.recoveredResources=nil
            local fresh=resources:EnsureRecoveredResources(party)
            assert(fresh.schemaVersion==2 and fresh.low_ore==0)
            local other=manual.parties.other
            local previous=other.recoveredResources
            assert(resources:EnsureRecoveredResources(other)==previous and previous.low_ore==7)
        ''')

    def test_v2_missing_field_backfill_is_reported_once_without_overwriting_balance(self):
        self.lua.execute('''
            manual={parties={other=manual.parties.other}}
            local first=resources:EnsureRunRecoveredResources(manual)
            assert(first.ok and first.changed)
            assert(manual.parties.other.recoveredResources.low_ore==7)
            assert(manual.parties.other.recoveredResources.high_ore==0)
            assert(resources:EnsureRunRecoveredResources(manual).changed==false)
        ''')

    def test_unknown_or_corrupt_map_blocks_migration_and_mutation_without_partial_changes(self):
        for change in ('party.recoveredResources.schemaVersion=3', "party.recoveredResources.schemaVersion='2'",
                       "party.recoveredResources='corrupt'", 'party.recoveredResources=false',
                       "party.recoveredResources.low_ore='113'", 'party.recoveredResources.low_ore=false',
                       'party.recoveredResources.low_ore=-1', "party.resourceScore='83'",
                       'party.rareResourceCount=false'):
            with self.subTest(change=change):
                self.setUp()
                self.lua.execute(change)
                before = self.snapshot(self.lua.globals().manual)
                self.lua.execute('''
                    local gated=resources:EnsureRunRecoveredResources(manual)
                    assert(not gated.ok and gated.changed==false)
                    assert(not pcall(function()resources:EnsureRecoveredResources(party)end))
                    assert(not pcall(function()resources:AddRecoveredResources(party,{low_ore=2})end))
                    local migrated=_PlayerRunStateComponent:MigrateToCurrent()
                    assert(not migrated.ok and migrated.code==gated.code)
                    assert(data.dataVersion==9 and data.version==7)
                ''')
                self.assertEqual(before, self.snapshot(self.lua.globals().manual))

    def test_legacy_score_and_rare_counts_keep_the_same_reward_through_migration(self):
        self.lua.execute('''
            party.resourceScore=83;party.rareResourceCount=7
            old={schemaVersion=1,receipt={operationId='legacy-earned'}};party.recoveredResources=old
            manual.dungeonGrade='LOW'
            local expected=_SettlementLogic:BuildRecoveredWallet({manual=manual},party,5000)
            assert(expected.low_ore==20 and expected.high_ore==4 and expected.rare_resource==3)
            assert(resources:EnsureRunRecoveredResources(manual).ok)
            local actual=_SettlementLogic:BuildRecoveredWallet({manual=manual},party,5000)
            assert(actual.low_ore==expected.low_ore and actual.high_ore==expected.high_ore)
            assert(actual.rare_resource==expected.rare_resource)
            assert(old.schemaVersion==1 and old.low_ore==nil and old.rare_resource==nil)
            assert(party.recoveredResources.receipt.operationId=='legacy-earned')
            local reads=gradeReads
            assert(resources:EnsureRunRecoveredResources(manual).changed==false and gradeReads==reads)
        ''')

    def test_missing_legacy_grade_rule_preserves_whole_migration_unit_then_retries(self):
        self.lua.execute('''
            party.resourceScore=83;party.recoveredResources={schemaVersion=1,receipt={operationId='earned'}}
            _ResourceEconomyCatalogLogic.GetSettlementGrade=function()return nil end
        ''')

        before = self.snapshot(self.lua.globals().manual)
        self.lua.execute('''
            local result=resources:EnsureRunRecoveredResources(manual)
            assert(not result.ok and not result.changed and result.code=='SETTLEMENT_GRADE_MISSING')
        ''')
        self.assertEqual(before, self.snapshot(self.lua.globals().manual))
        self.lua.execute('''
            _ResourceEconomyCatalogLogic.GetSettlementGrade=function()
                return {lowOreNumerator=1,lowOreDenominator=2,highOreNumerator=1,highOreDenominator=10}end
            assert(resources:EnsureRunRecoveredResources(manual).changed)
            assert(party.recoveredResources.low_ore==41 and party.recoveredResources.high_ore==8)
            assert(party.recoveredResources.receipt.operationId=='earned')
            assert(manual.parties.other.recoveredResources.low_ore==7)
            assert(resources:EnsureRunRecoveredResources(manual).changed==false)
        ''')

    def test_root_dungeon_grade_is_used_when_legacy_manual_metadata_is_absent(self):
        self.lua.execute('''
            party.resourceScore=83;party.recoveredResources={schemaVersion=1,receipt={operationId='earned'}}
            manual.dungeonGrade=nil
            _ResourceEconomyCatalogLogic.GetSettlementGrade=function(_,grade)
                assert(grade=='TOP','outer run grade must not become LOWER')
                return {lowOreNumerator=2,lowOreDenominator=1,highOreNumerator=1,highOreDenominator=1}end
            local result=resources:EnsureRunRecoveredResourcesForRun(manual,{manual=manual,dungeonGrade='TOP'})
            assert(result.ok and result.changed)
            assert(party.recoveredResources.low_ore==166 and party.recoveredResources.high_ore==83)
            assert(party.recoveredResources.receipt.operationId=='earned')
        ''')


    def test_non_table_party_blocks_whole_resource_migration(self):
        self.lua.execute("manual.parties.other='corrupt party'")
        before = self.snapshot(self.lua.globals().manual)
        self.lua.execute('''
            local result=resources:EnsureRunRecoveredResources(manual)
            assert(not result.ok and not result.changed and result.code=='RECOVERED_RESOURCE_PARTY_INVALID')
        ''')
        self.assertEqual(before, self.snapshot(self.lua.globals().manual))


if __name__ == '__main__':
    unittest.main(verbosity=2)
