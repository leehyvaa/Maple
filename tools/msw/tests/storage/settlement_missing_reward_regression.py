"""Actual cargo freeze/resume bodies; reward catalog and downstream grant stages are ports.

Saved V1 cargo is reused unchanged. This does not exercise Maker or live DB.
"""
import sys
import unittest
from pathlib import Path
from lupa.lua54 import LuaRuntime

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import method_bodies, lower_compound_assignments, lower_continue


class SettlementMissingRewardRegression(unittest.TestCase):
    def setUp(self):
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        obj = self.lua.table()
        self.lua.globals()._SettlementLogic = obj
        source = ROOT / 'RootDesk/MyDesk/Settlement/SettlementLogic.mlua'
        for name, params, body in method_bodies(source.read_text(encoding='utf-8-sig')):
            if name in {'BuildRewardCargo', 'BuildProgressionDropItems', 'BuildRecoveredWallet', 'EnsureSettlement', 'ResumeAll',
                        'BuildLostLootRows', 'IsCarriedItemRun', 'AttachLostLootRows',
                        'UsesTopSlotFailureCargo'}:  # 497ed87bc top-slot failure bag gate
                names = [p.strip().split()[-1] for p in params.split(',') if p.strip()]
                obj[name] = self.lua.eval('function(self' + (', ' + ', '.join(names) if names else '') + ')\n'
                    + lower_continue(lower_compound_assignments(body)) + '\nend')
        support = self.lua.table()
        self.lua.globals()._SettlementRewardSupportLogic = support
        source = ROOT / 'RootDesk/MyDesk/Settlement/SettlementRewardSupportLogic.mlua'
        for name, params, body in method_bodies(source.read_text(encoding='utf-8-sig')):
            if name == 'SupportBuildProgressionDropItems':
                names = [p.strip().split()[-1] for p in params.split(',') if p.strip()]
                support[name] = self.lua.eval('function(self, ' + ', '.join(names) + ')\n'
                    + lower_continue(lower_compound_assignments(body)) + '\nend')
        policy = self.lua.table()
        self.lua.globals()._SettlementRewardPolicyLogic = policy
        source = ROOT / 'RootDesk/MyDesk/Settlement/Policy/SettlementRewardPolicyLogic.mlua'
        for name, params, body in method_bodies(source.read_text(encoding='utf-8-sig')):
            if name == 'BuildRecoveredWallet':
                names = [p.strip().split()[-1] for p in params.split(',') if p.strip()]
                policy[name] = self.lua.eval('function(self, ' + ', '.join(names) + ')\n'
                    + lower_continue(lower_compound_assignments(body)) + '\nend')
        self.lua.execute('''
            function log() end
            function log_error() end
            lostRowWarnings=0
            function log_warning() lostRowWarnings=lostRowWarnings+1 end
            function copy(value)
                if type(value)~='table' then return value end
                local result={} for key,item in pairs(value) do result[key]=copy(item) end return result
            end
            reward=nil;lookups=0;stages=0;now=1000;grade=nil;gradeLookups=0
            _SettlementLogic.SettlementRuleVersion='settlement-v9-emergency-bag'
            _CharacterProgressionRepositoryLogic={GetSettlementReward=function(_,outcome)
                lookups=lookups+1;assert(outcome=='PARTY' or outcome=='DEFEAT');return reward end}
            _UtcSchedulePolicyLogic={NowUtcMs=function()return now end}
            _ResourceEconomyCatalogLogic={GetSettlementNumber=function(_,key)
                return key=='BASIS_POINTS' and 10000 or 64 end,
                GetSettlementGrade=function()gradeLookups=gradeLookups+1;return grade end}
            _SettlementRewardPolicyLogic.GetExplorationParty=function()return nil end
            _ManaStoneSettlementPolicyLogic={BuildConversionReceipt=function()return {totalMeso=0}end,
                RemoveConvertedManaStones=function(_,wallet)return wallet end}
            _DungeonExperienceLogic={BuildSettlementReceipt=function()return {granted=0}end}
            -- Parties without memberEquipment (pre node-loot runs) freeze no worn-equipment receipt.
            _DungeonEquipmentDomainLogic={BuildSettlementReceipt=function(_,party)
                assert(party==nil or party.memberEquipment==nil);return nil end}
            authoredProgression=_SettlementLogic.BuildProgressionDropItems
            _SettlementLogic.BuildProgressionDropItems=function()return {}end
            _SettlementLogic.ComputeCargoExperience=function()return 0 end
            _SettlementLogic.ApplyCurrentStage=function(_,run,settlement)
                stages=stages+1;settlement.state='COMPLETE';return {ok=true,settlement=settlement}end
            run={schemaVersion=1,runId='saved-terminal',seed=5,winner='PARTY',
                state='FINISHED_UNCLAIMED',rewardMode='STANDARD',terminalMarker='preserve'}
            function restoreCatalog()
                reward={retainedBp=10000,baseGold=25,quantityBase=0,quantityModulo=1,itemTemplateId='',itemKind=''}
            end
        ''')

    def test_missing_reward_cannot_freeze_zero_cargo_or_execute_grant_stages(self):
        self.lua.execute('''
            for _,winner in ipairs({'PARTY','MONSTER'}) do
                run.winner=winner
                local result=_SettlementLogic:ResumeAll(run,{})
                assert(not result.ok and result.code=='SETTLEMENT_REWARD_MISSING')
                assert(run.settlement==nil and run.state=='FINISHED_UNCLAIMED' and run.terminalMarker=='preserve')
                assert(stages==0)
            end
        ''')

    def test_catalog_recovery_freezes_original_reward_once(self):
        self.lua.execute('''
            assert(not _SettlementLogic:ResumeAll(run,{}).ok)
            now=2000;restoreCatalog()
            local result=_SettlementLogic:ResumeAll(run,{})
            assert(result.ok and result.settlement.cargo.gold==25 and result.settlement.settlementAtUtcMs==2000)
            local frozen=run.settlement;reward=nil;now=3000
            assert(_SettlementLogic:ResumeAll(run,{}).ok and run.settlement==frozen)
            assert(stages==1 and frozen.cargo.gold==25 and frozen.settlementAtUtcMs==2000)
        ''')

    def test_released_pending_and_completed_cargo_never_require_current_catalog(self):
        self.lua.execute('''
            for _,state in ipairs({'APPLY_INJURIES','COMPLETE'}) do
                local cargo={schemaVersion=1,gold=91,items={{templateId='owned-item',quantity=2}}}
                local old={schemaVersion=1,settlementId='legacy-id',state=state,cargo=cargo,
                    settlementAtUtcMs=500,appliedStages={GRANT_RESOURCES=true}}
                run.settlement=old
                assert(_SettlementLogic:ResumeAll(run,{}).ok and run.settlement==old)
                assert(old.cargo==cargo and cargo.gold==91 and cargo.items[1].quantity==2)
                assert(old.appliedStages.GRANT_RESOURCES and old.settlementAtUtcMs==500)
            end
            assert(lookups==0)
        ''')

    def test_practice_keeps_explicit_zero_reward_contract_without_catalog(self):
        self.lua.execute('''
            run.rewardMode='PRACTICE'
            local result=_SettlementLogic:ResumeAll(run,{})
            assert(result.ok and result.settlement.cargo.practice and result.settlement.cargo.gold==0)
            assert(lookups==0 and stages==1)
        ''')

    def test_recorded_resource_balances_do_not_depend_on_grade_catalog(self):
        self.lua.execute('''
            for _,schema in ipairs({1,2}) do
                local party={resourceScore=83,recoveredResources={schemaVersion=schema,
                    low_mana_stone=3,mid_mana_stone=4,high_mana_stone=5,low_ore=9,high_ore=7,rare_resource=2}}
                local wallet=_SettlementLogic:BuildRecoveredWallet(run,party,5000)
                assert(wallet.low_ore==4 and wallet.high_ore==3 and wallet.rare_resource==1)
                if schema==2 then
                    assert(wallet.low_mana_stone==1 and wallet.mid_mana_stone==2 and wallet.high_mana_stone==2)
                end
                assert(party.recoveredResources.low_ore==9 and party.recoveredResources.high_ore==7)
            end
            assert(gradeLookups==0)
        ''')

    def test_legacy_derivation_failure_cannot_freeze_empty_wallet_then_retries(self):
        self.lua.execute('''
            restoreCatalog();run.winner='MONSTER'
            local party={resourceScore=83,recoveredResources={schemaVersion=1,rare_resource=7}}
            _SettlementRewardPolicyLogic.GetExplorationParty=function()return party end
            local result=_SettlementLogic:ResumeAll(run,{})
            assert(not result.ok and result.code=='SETTLEMENT_REWARD_MISSING')
            assert(run.settlement==nil and stages==0 and party.recoveredResources.rare_resource==7)
            assert(party.recoveredResources.low_ore==nil and party.recoveredResources.high_ore==nil)
            grade={lowOreNumerator=1,lowOreDenominator=2,highOreNumerator=1,highOreDenominator=10}
            now=2000;result=_SettlementLogic:ResumeAll(run,{})
            assert(result.ok and result.settlement.cargo.walletRewards.low_ore==41)
            assert(result.settlement.cargo.walletRewards.high_ore==8 and result.settlement.cargo.walletRewards.rare_resource==7)
            assert(result.settlement.settlementAtUtcMs==2000 and stages==1)
            grade=nil;now=3000
            assert(_SettlementLogic:ResumeAll(run,{}).ok and stages==1)
            assert(result.settlement.cargo.walletRewards.low_ore==41)
        ''')

    def test_legacy_defaults_fill_only_missing_ore_balance(self):
        self.lua.execute('''
            grade={lowOreNumerator=1,lowOreDenominator=2,highOreNumerator=1,highOreDenominator=10}
            local lowKnown={resourceScore=83,recoveredResources={schemaVersion=1,low_ore=113}}
            local highKnown={resourceScore=83,recoveredResources={schemaVersion=1,high_ore=17}}
            local lowWallet=_SettlementLogic:BuildRecoveredWallet(run,lowKnown,10000)
            local highWallet=_SettlementLogic:BuildRecoveredWallet(run,highKnown,10000)
            assert(lowWallet.low_ore==113 and lowWallet.high_ore==8)
            assert(highWallet.low_ore==41 and highWallet.high_ore==17)
            assert(lowKnown.recoveredResources.low_ore==113 and lowKnown.recoveredResources.high_ore==nil)
            assert(highKnown.recoveredResources.high_ore==17 and highKnown.recoveredResources.low_ore==nil)
        ''')

    def test_legacy_item_generation_failure_cannot_freeze_missing_promised_items(self):
        self.lua.execute('''
            restoreCatalog();run.winner='MONSTER'
            local party={pendingSkillStoneRewards=1,recoveredResources={schemaVersion=2,low_ore=9,high_ore=7}}
            _SettlementLogic.BuildProgressionDropItems=authoredProgression
            _SettlementRewardPolicyLogic.GetExplorationParty=function()return party end
            _SettlementRewardPolicyLogic.NormalizeProgressionGrade=function(_,value)return value end
            _SettlementRewardPolicyLogic.ApplyThemeDropRateBp=function(_,value)return value end
            generatedItems=0
            _SettlementRewardPolicyLogic.AppendSkillStoneDrop=function(_,request)
                generatedItems=generatedItems+1
                table.insert(request.items,{kind='SKILL_STONE',templateId='skill_stone.promised',quantity=1})
                return true
            end
            _ManualProgressionCargoSupportLogic={AppendAuthoredMonsterDrops=function()end,
                ResolveRunThemeId=function()return ''end,AppendPendingEventEquipment=function()return {ok=true}end,
                ApplyMutationDropRateBonusBp=function(_,_,chance)return chance end}
            _DungeonExplorationRulesLogic={GetRareRewardChanceBp=function(_,_,chance)return chance end}
            local result=_SettlementLogic:ResumeAll(run,{})
            assert(not result.ok and result.code=='SETTLEMENT_REWARD_MISSING')
            assert(run.settlement==nil and stages==0 and generatedItems==0)
            assert(party.pendingSkillStoneRewards==1 and party.recoveredResources.low_ore==9)
            grade={normalEquipmentChanceBp=0};now=2000
            result=_SettlementLogic:ResumeAll(run,{})
            assert(result.ok and generatedItems==1 and stages==1)
            assert(result.settlement.cargo.items[1].templateId=='skill_stone.promised')
            grade=nil;now=3000
            assert(_SettlementLogic:ResumeAll(run,{}).ok and generatedItems==1 and stages==1)
            assert(result.settlement.cargo.items[1].quantity==1)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
