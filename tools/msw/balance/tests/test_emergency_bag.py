"""Exercise authored bag operations and final settlement, including whole-type retention."""
import json
import unittest
from tools.msw.mlua_test_harness import create_harness


class EmergencyBagTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.bag = self.h.load_class('ManualProgressionCargoSupportLogic')
        self.h.load_class('ManualRewardSummaryDomainLogic', {'GetOrderedResourceIds'})
        self.h.load_class('TreasureChestDomainLogic', {'HasKey'})
        self.h.load_class('AsyncSnapshotLogic')
        # EnsureRecoveredItems canonicalizes legacy rows; these fixtures carry none.
        self.lua.globals()._InventoryOperationCatalogLogic = self.t({
            'CanonicalEngravingScrollId': lambda _, item_id: item_id,
            'IsRetiredUnusedMaterial': lambda _, item_id: False})
        self.party =self.t({'partyId': 'P01', 'state': 'ACTIVE',
            'recoveredResources': {'schemaVersion': 2, 'low_mana_stone': 12345},
            'recoveredItems': {'schemaVersion': 1, 'appliedDropKeys': {'drop-1': True}, 'rows': [
                {'kind': 'EQUIPMENT', 'templateId': f'eq{i}', 'itemKey': f'EQUIPMENT:eq{i}', 'quantity': i+1}
                for i in range(11)]},
            'dungeonExperience': {'schemaVersion': 1, 'total': 101, 'mining': 31, 'monster': 50, 'boss': 20}})
        self.manual = self.t({'playerPartyId': 'P01', 'turn': 5, 'elapsedTicks': 80, 'stopReason': 'USER_CHOICE'})
        self.manual['parties'] = self.t({})
        self.manual['parties']['P01'] = self.party

    def t(self, value):
        return self.lua.table_from(value, recursive=True)

    def command(self, command, **payload):
        return self.bag.ApplyBagCommand(self.bag, self.manual, command, json.dumps(payload))

    def test_ten_types_all_units_and_reorder(self):
        choice = self.bag.BuildEmergencyBagSelection(self.bag, self.party)
        self.assertEqual(choice['receipt']['keptTypeCount'], 10)
        self.assertEqual(choice['receipt']['discardedTypeCount'], 2)
        self.assertEqual(choice['receipt']['kept'][1]['quantity'], 12345)
        result = self.command('BAG_SWAP', sourceKey='I:EQUIPMENT:eq10', targetKey='R:low_mana_stone')
        self.assertTrue(result['ok'])
        choice = self.bag.BuildEmergencyBagSelection(self.bag, self.party)
        filtered = self.bag.FilterEmergencyBag(self.bag, self.party, choice['selected'])
        self.assertEqual(filtered['recoveredResources']['low_mana_stone'], 0)
        self.assertEqual(self.party['recoveredResources']['low_mana_stone'], 12345)
        self.assertEqual(sum(r['quantity'] for _, r in filtered['recoveredItems']['rows'].items()), sum(range(1,10))+11)
        self.assertEqual(filtered['dungeonExperience']['total'], 101)
        self.assertEqual(self.manual['turn'], 5)
        self.assertEqual(self.manual['elapsedTicks'], 80)

    def test_discard_whole_type_preserves_drop_fence_and_xp(self):
        result = self.command('BAG_DISCARD', sourceKey='I:EQUIPMENT:eq10')
        self.assertTrue(result['ok'])
        self.assertEqual(len(self.party['recoveredItems']['rows']), 10)
        self.assertTrue(self.party['recoveredItems']['appliedDropKeys']['drop-1'])
        self.assertEqual(self.party['dungeonExperience']['total'], 101)
        self.assertFalse(self.command('BAG_DISCARD', sourceKey='I:EQUIPMENT:eq10')['ok'])
        self.assertTrue(self.command('BAG_DISCARD', sourceKey='R:low_mana_stone')['ok'])
        self.assertEqual(self.party['recoveredResources']['low_mana_stone'], 0)

    def test_unknown_type_busy_and_closed_run_rejected(self):
        self.assertFalse(self.command('BAG_SWAP', sourceKey='I:EQUIPMENT:eq0', targetKey='fake')['ok'])
        self.party['pendingActivity'] = self.t({'kind': 'FARMING'})
        self.assertFalse(self.command('BAG_DISCARD', sourceKey='I:EQUIPMENT:eq0')['ok'])
        self.party['pendingActivity'] = None
        self.party['state'] = 'FINISHED_ESCAPE'
        self.assertFalse(self.command('BAG_DISCARD', sourceKey='I:EQUIPMENT:eq0')['ok'])

    def test_key_excluded_from_quota_and_order_survives_json(self):
        self.party['treasureKey'] = self.t({'held': True, 'spent': False})
        self.assertTrue(self.command('BAG_SWAP', sourceKey='I:EQUIPMENT:eq10', targetKey='R:low_mana_stone')['ok'])
        http = self.lua.globals()._HttpService
        restored = http.JSONDecode(http, http.JSONEncode(http, self.party))
        rows = self.bag.BuildOrderedBagRows(self.bag, restored)
        self.assertEqual(rows[1]['bagKey'], 'I:EQUIPMENT:eq10')
        choice = self.bag.BuildEmergencyBagSelection(self.bag, restored)
        self.assertEqual(choice['receipt']['keptTypeCount'], 10)
        self.assertEqual(choice['receipt']['discardedTypeCount'], 2)

    def test_settlement_xp_full_and_mana_conversion_only_selected_types(self):
        settlement = self.h.load_class('SettlementLogic')
        self.party['exitCause'] = 'EMERGENCY_ESCAPE'
        self.party['retainedRewardBp'] = 5000  # Upgrade an unsettled old run too.
        self.command('BAG_SWAP', sourceKey='I:EQUIPMENT:eq10', targetKey='R:low_mana_stone')
        self.lua.globals()._SettlementRewardPolicyLogic = self.t({'GetExplorationParty': lambda *_: self.party})
        self.lua.globals()._CharacterProgressionRepositoryLogic = self.t({'GetSettlementReward': lambda *_: self.t({
            'retainedBp': 10000, 'baseGold': 0, 'quantityBase': 2, 'quantityModulo': 1,
            'itemTemplateId': 'MAT_SLIME_GEL', 'itemKind': 'MATERIAL'})})
        self.lua.globals()._DimensionalInvasionDomainLogic = self.t({'ApplyFailureLoss': lambda *_: None})
        self.lua.globals()._ResourceEconomyCatalogLogic = self.t({'GetSettlementNumber': lambda *_: 10000,
            'GetSettlementGrade': lambda *_: self.t({'unused': True})})
        self.lua.globals()._PersonalityPolicyLogic = self.t({'GetDungeonPartyModifiers': lambda *_: self.t({'goldBonusBp': 0})})
        self.h.load_class('ManaStoneSettlementPolicyLogic')
        self.lua.globals()._ResourceEconomyCatalogLogic.GetSettlementJson = lambda *_: self.t({
            'low_mana_stone': 10, 'mid_mana_stone': 100, 'high_mana_stone': 1000})
        settlement.BuildProgressionDropItems = lambda _, run, party, bp: self.bag.BuildSettlementItems(self.bag, run, party, bp)
        run = self.t({'runId': 'test-bag', 'seed': 11, 'winner': 'PARTY', 'manual': {'state': 'FINISHED'}})
        cargo = settlement.BuildRewardCargo(settlement, run)
        self.assertEqual(cargo['expPerCharacter'], 101)
        self.assertEqual(cargo['retainedBp'], 10000)
        self.assertEqual(cargo['emergencyBag']['discardedTypeCount'], 2)
        self.assertEqual(cargo['manaSettlement']['totalMeso'], 0)
        self.assertEqual(len(cargo['items']), 10)

    def use_graded_bag(self):
        # The real identity -> grade rule (shared with the client stripe) over stub catalog rows.
        catalog = self.h.load_class('GrowthItemCatalogLogic', {'LevelGrade', 'ResolveItemGrade', 'GradeOrder'})
        g = self.lua.globals()
        g._PresentationAssetCatalogLogic = self.t({'GetEquipmentVisual': lambda _, tid: self.t({'equipmentLevel': 5}) if tid == 'eqA' else None})
        skills = {'fire': 'EPIC', 'ice': 'COMMON'}
        g._MonsterSkillCatalogLogic = self.t({'Get': lambda _, sid: self.t({'grade': skills[sid]}) if sid in skills else None})
        visual = {'mat_epic': 'EPIC', 'mat_common': 'COMMON', 'potion': 'LEGENDARY'}
        catalog.GetSnapshot = lambda _: self.t({})
        catalog.Resolve = lambda _, snap, iid: self.t({'visualGrade': visual[iid]}) if iid in visual else None
        self.party['recoveredResources'] = self.t({'schemaVersion': 2, 'low_mana_stone': 7, 'high_mana_stone': 3})
        rows = [
            {'kind': 'MATERIAL', 'templateId': 'mat_common', 'quantity': 4},
            {'kind': 'SKILL_STONE', 'templateId': 'skill_stone.ice', 'skillId': 'ice', 'grade': 'COMMON', 'quantity': 1},
            {'kind': 'MATERIAL', 'templateId': 'mat_epic', 'quantity': 2},
            {'kind': 'EQUIPMENT', 'templateId': 'eqA', 'quantity': 1},
            {'kind': 'SKILL_STONE', 'templateId': 'skill_stone.fire', 'skillId': 'fire', 'grade': 'EPIC', 'quantity': 1},
            {'kind': 'CONSUMABLE', 'templateId': 'potion', 'quantity': 5},
        ]
        for row in rows:
            row['itemKey'] = self.bag.BuildRecoveredItemKey(self.bag, self.t(row))
        self.party['recoveredItems'] = self.t({'schemaVersion': 1, 'appliedDropKeys': {'drop-1': True}, 'rows': rows})

    def bag_keys(self):
        rows = self.bag.BuildOrderedBagRows(self.bag, self.party)
        return [rows[i + 1]['bagKey'] for i in range(len(rows))]

    def test_sort_ranks_grade_then_skill_stone_first_and_keeps_swap(self):
        self.use_graded_bag()
        result = self.command('BAG_SORT')
        self.assertTrue(result['ok'])
        expected = ['I:CONSUMABLE:potion',
            'I:SKILL_STONE:skill_stone.fire:EPIC', 'I:EQUIPMENT:eqA', 'I:MATERIAL:mat_epic', 'R:high_mana_stone',
            'I:SKILL_STONE:skill_stone.ice:COMMON', 'I:MATERIAL:mat_common', 'R:low_mana_stone']
        self.assertEqual(self.bag_keys(), expected)
        order = self.party['cargoOrder']
        self.assertEqual([order[i + 1] for i in range(len(order))], expected)
        self.assertEqual(self.manual['turn'], 5)
        self.assertEqual(self.manual['elapsedTicks'], 80)
        # Sorting is a one-shot reorder: the player can still hand-pick escape slots afterwards.
        self.assertTrue(self.command('BAG_SWAP', sourceKey='R:low_mana_stone', targetKey='I:CONSUMABLE:potion')['ok'])
        self.assertEqual(self.bag_keys()[0], 'R:low_mana_stone')

    def test_sort_is_stable_and_keeps_run_scoped_key_out_of_quota(self):
        self.use_graded_bag()
        self.party['treasureKey'] = self.t({'held': True, 'spent': False})
        self.assertTrue(self.command('BAG_SWAP', sourceKey='I:MATERIAL:mat_epic', targetKey='I:EQUIPMENT:eqA')['ok'])
        self.assertTrue(self.command('BAG_SORT')['ok'])
        keys = self.bag_keys()
        # Same grade and kind priority never reshuffle; equipment still precedes materials by kind.
        self.assertLess(keys.index('I:EQUIPMENT:eqA'), keys.index('I:MATERIAL:mat_epic'))
        self.assertIn('R:treasure_key', keys)
        choice = self.bag.BuildEmergencyBagSelection(self.bag, self.party)
        self.assertEqual(choice['receipt']['keptTypeCount'], 8)
        self.assertTrue(self.command('BAG_SORT')['ok'])
        self.assertEqual(self.bag_keys(), keys)

    def test_sort_rejected_while_busy(self):
        self.use_graded_bag()
        self.party['pendingActivity'] = self.t({'kind': 'FARMING'})
        self.assertEqual(self.command('BAG_SORT')['code'], 'BAG_STATE_INVALID')
        self.assertIsNone(self.party['cargoOrder'])

    def test_command_owner_version_duplicate_and_encoded_order(self):
        support = self.h.load_class('PlayerRunStateSupportLogic', {
            'SupportApplyManualCommand', 'SupportRecoverPendingRivalBattle',
            'SupportBuildManualCommandResult', 'SupportAcknowledgeBattleReplay'})
        data = self.t({'version': 7, 'state': 'ACTIVE_WAITING_INPUT',
            'run': {'ownerProfileCode': 'owner', 'runId': 'bag-run', 'version': 7}})
        data['run']['manual'] = self.manual
        port = self.lua.eval('''function() return {
            Failure=function(_,code,version) return {ok=false,code=code,version=version} end,
            Success=function(_,run,version,changed) return {ok=true,version=version,changed=changed} end,
            EncodeData=function(_,data) return _HttpService:JSONEncode(data) end
        } end''')()
        payload = json.dumps({'sourceKey': 'I:EQUIPMENT:eq10', 'targetKey': 'R:low_mana_stone'})
        def call(owner='owner', version=7, action='swap-1'):
            return support.SupportApplyManualCommand(support, data, None, port, owner,
                'bag-run', 'BAG_SWAP', payload, version, action)
        self.assertEqual(call(owner='stranger')['code'], 'NOT_OWNER')
        self.assertEqual(call(version=6)['code'], 'VERSION_CONFLICT')
        result = call()
        self.assertTrue(result['ok'])
        self.assertEqual(result['version'], 8)
        saved = json.loads(result['payloadJson'])
        self.assertEqual(saved['run']['manual']['parties']['P01']['cargoOrder'][0], 'I:EQUIPMENT:eq10')
        self.assertFalse(call()['changed'])
        self.assertEqual(data['version'], 8)
        self.assertEqual(self.manual['turn'], 5)
        self.assertEqual(self.manual['elapsedTicks'], 80)


if __name__ == '__main__':
    unittest.main()
