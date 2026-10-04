"""Authored debit gates, atomic refine rollback and explicit grant-source contracts.

Native policy permission, clock/JSON/storage and growth outcome are controlled ports.
No published PolicyService response or MSW transaction behavior is simulated.
"""
import csv
import json
import unittest
import engraving_refine_regression as refine_fixture

ROOT = refine_fixture.ROOT


def rows(name):
    with (ROOT / 'RootDesk/MyDesk/Data/Catalogs' / (name + '.csv')).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


class RandomConsumableOriginRegression(unittest.TestCase):
    def setUp(self):
        refine_fixture.EngravingRefineRegression.setUp(self)
        ledger = self.h.load_class('ResourceLedgerCatalogLogic', {'GetStore', 'AcceptsIntoStore'})
        ledger.EntriesById = self.lua.table_from({r['itemId']: {'store': r['store']} for r in rows('ResourceLedgerData')}, recursive=True)
        ledger.OrderedIds, ledger.IdsByStore = self.lua.table(), self.lua.table()
        ledger.IsReady = True
        self.h.load_class('InventoryOperationCatalogLogic', {'CanonicalEngravingScrollId'})
        self.h.load_class('ValidationResultLogic')
        self.lua.execute('''
            paidAllowed=false
            _PaidRandomPolicyLogic.GetView=function() return {paidAllowed=paidAllowed} end
            function freeStoneFixture()
                fixture()
                local d=inventory:CreateWorkingCopy()
                d.stackables.engraving_refine_stone_free=1
                inventory:ReplaceData(d)
                saved=payloads()
            end
        ''')

    def test_refine_free_first_replay_restriction_and_save_rollback(self):
        self.lua.execute('''
            freeStoneFixture()
            local before=payloads()
            saveFails=true
            assert(refine(false).code=='SAVE_FAILED')
            assertPayloads(before)
            saveFails=false
            assert(refine(false).ok)
            local d=inventory:GetData()
            assert(d.stackables.engraving_refine_stone_free==0 and d.stackables.engraving_refine_stone==3)
            before=payloads()
            assert(refine(false).ok);assertPayloads(before)
            local count=rolls
            local denied=app:ApplyEngravingRefine(owner,'blade',1,false,8,'next')
            assert(denied.code=='PAID_RANDOM_FREE_REQUIRED');assertPayloads(before)
            assert(rolls==count,'denied request rolled')
            paidAllowed=true
            assert(app:ApplyEngravingRefine(owner,'blade',1,false,8,'next').ok)
            assert(inventory:GetData().stackables.engraving_refine_stone==2)
        ''')

    def test_chaos_free_identity_survives_migration_and_pending_replay(self):
        self.h.load_class('PlayerInventoryComponent', {'PrepareChaosEngraving', 'ResolveChaosEngraving'})
        self.h.load_class('PlayerInventorySupportLogic', {'BuildPrepareChaosEngraving', 'BuildResolveChaosEngraving', 'ConsolidateEngravingScrolls'})
        self.h.load_class('SkillEconomyCatalogLogic', {'RollChaosOption'})
        self.lua.execute('''
            fixture()
            _SkillEconomyCatalogLogic.OptionPoolBySlot={WEAPON={{optionType='STAT_STR',chaosWeight=10000}}}
            local d=inventory:CreateWorkingCopy()
            d.stackables.engraving_scroll_chaos_free=1
            d.stackables.engraving_scroll_chaos=5
            d.stackables.engraving_scroll_low_str=2
            assert(_PlayerInventorySupportLogic:ConsolidateEngravingScrolls(d).ok)
            assert(d.stackables.engraving_scroll_chaos_free==1 and d.stackables.engraving_scroll_chaos==7)
            inventory:ReplaceData(d)
            local prepared=inventory:PrepareChaosEngraving('blade',1,7,'chaos-one')
            assert(prepared.ok,prepared.code)
            d=inventory:GetData()
            assert(d.pendingEngravingChoice.costSnapshot.engraving_scroll_chaos_free==1)
            assert(d.stackables.engraving_scroll_chaos_free==0 and d.stackables.engraving_scroll_chaos==7)
            local before=payloads();local count=rolls
            assert(inventory:PrepareChaosEngraving('blade',1,7,'chaos-one').ok)
            assertPayloads(before);assert(rolls==count)
            assert(inventory:ResolveChaosEngraving(d.pendingEngravingChoice.token,'KEEP_PREVIOUS',8,'choice').ok)
            before=payloads()
            local denied=inventory:PrepareChaosEngraving('blade',1,9,'chaos-two')
            assert(denied.code=='PAID_RANDOM_FREE_REQUIRED',denied.code)
            assertPayloads(before);assert(rolls==count)
        ''')

    def test_booster_uses_selected_identity_and_rollback_preserves_both(self):
        self.h.load_class('GrowthApplicationLogic', {'ResolveLevelUpMode_ValidateBooster', 'ResolveLevelUpMode_ApplyGrowth'})
        self.lua.execute('''
            fixture()
            _SkillSelectionPolicyLogic={ResolveInheritedSkillId=function(_,id) return id end}
            _GrowthLogic={HasInheritedSkill=function() return false end,
                ResolvePendingOfferWithInheritanceBonus=function(_,ch)
                    growthRolls=growthRolls+1
                    return {ok=true,result={inheritanceBoosterApplied=true}}
                end}
            _CharacterPersistencePolicyLogic={NormalizeResolvedOffers=function() end}
            _CommerceEntitlementLogic={StableOperationSeed=function() return 1 end}
            _MonetizationCatalogLogic={GetRuleInteger=function() return 1000 end}
            -- Equipment projection is irrelevant to the controlled growth outcome.
            _GrowthApplicationLogic.AttachEquipmentContext=function() end
            growthRolls=0
            local d=resources:CreateWorkingCopy()
            d.wallet.inheritance_booster_free=1;d.wallet.inheritance_booster=4
            resources:ReplaceData(d)
            local ch={characterId='hero',instructorId='teacher',pendingLevelUps={offersById={offer={state='PENDING'}}}}
            local life={instructors={teacher={inheritedSkillId='unique-test',inheritedSkillLevel=1}}}
            local g=_GrowthApplicationLogic
            local function attempt(op)
                local gate=g:ResolveLevelUpMode_ValidateBooster(owner,ch,'offer',op,life,{resources=resources})
                if not gate.ok or gate.duplicate then return gate end
                local u=_PersistenceUnitOfWorkLogic:Begin(owner,{
                    {target=resources,domainKey='Resources'},{target=characters,domainKey='Characters'}})
                return g:ResolveLevelUpMode_ApplyGrowth(u,owner,
                    {component=characters,resources=resources,boosterCosts=gate.costs},
                    characters:CreateWorkingCopy(),ch,life,'hero','offer','BALANCED',true,op)
            end
            local before=payloads();saveFails=true
            local failed=attempt('boost')
            assert(failed.code=='SAVE_FAILED',tostring(failed.code));assertPayloads(before)
            saveFails=false
            local result=attempt('boost');assert(result.ok,result.code)
            assert(result.result.inheritanceBoosterCosts.inheritance_booster_free==1)
            assert(resources:GetData().wallet.inheritance_booster_free==0)
            assert(resources:GetData().wallet.inheritance_booster==4)
            before=payloads();local count=growthRolls
            assert(attempt('boost').duplicate);assertPayloads(before)
            assert(attempt('boost-next').code=='PAID_RANDOM_FREE_REQUIRED')
            assertPayloads(before);assert(growthRolls==count)
            paidAllowed=true
            assert(attempt('boost-next').ok)
            assert(resources:GetData().wallet.inheritance_booster==3)
        ''')

    def test_all_pairs_and_authored_grant_sources(self):
        pairs = dict(self.lua.globals()._PaidRandomConsumablePolicyLogic.FreeIds.items())
        self.assertEqual(len(pairs), 5)
        policy = self.lua.globals()._PaidRandomConsumablePolicyLogic
        self.assertEqual(policy.StorageId(policy, 'scout_instant_ticket'), 'promotion_speed_ticket')
        self.assertEqual(policy.StorageId(policy, 'scout_instant_ticket_free'), 'promotion_speed_ticket_free')
        self.assertTrue(policy.IsPaid(policy, 'scout_instant_ticket'))
        self.assertTrue(policy.IsFree(policy, 'scout_instant_ticket_free'))
        self.lua.execute('''
            for base,free in pairs(_PaidRandomConsumablePolicyLogic.FreeIds) do
                local p=_PaidRandomConsumablePolicyLogic
                local b={[base]=4,[free]=1}
                assert(p:SelectCost(b,base,1,false).costs[free]==1)
                local restricted=p:SelectCost(b,base,2,false)
                if p:RequiresPaidRandomPolicy(base) then
                    assert(restricted.code=='PAID_RANDOM_FREE_REQUIRED')
                else assert(restricted.ok and restricted.costs[base]==1) end
                local mixed=p:SelectCost(b,base,2,true)
                assert(mixed.costs[free]==1 and mixed.costs[base]==1)
                assert(p:SelectCost(b,base,6,true).code=='RESOURCE_LOW_'..base)
            end
        ''')
        free_ids=set(pairs.values())
        for r in rows('ShopProductData'):
            if r['grantItemId'] in pairs or r['grantItemId'] in free_ids:
                self.assertEqual(r['grantItemId'] in free_ids, r['currencyKey']=='expedition_token',r['productId'])
        self.assertFalse(free_ids & {r['walletKey'] for r in rows('EntitlementProductData')})
        for name,column in [('MonsterDropData','itemTemplateId'),('LeagueSeasonRewardData','itemId')]:
            for r in rows(name):
                self.assertNotIn(r[column],pairs,(name,r))
        for r in rows('ObjectiveDefinitionData'):
            for value in r.values():
                if value and value.startswith('{'):
                    data=json.loads(value)
                    self.assertFalse(set(data.get('items',{})) & set(pairs),r)


if __name__=='__main__': unittest.main(verbosity=2)
