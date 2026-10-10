"""Restore authorization must follow the committed reclaim receipt asset kinds.

Uses the real OperatorOperationLogic restore body through the existing restore fixture.
Native account storage and save operations remain in-memory ports.
"""
import unittest

import operator_player_management_regression as player_management


class OperatorRestoreCapabilityRegression(unittest.TestCase):
    def fixture(self):
        case = player_management.OperatorAssetRestoreTests(
            methodName="test_restore_retries_failed_save_with_the_same_operation"
        )
        case.setUp()
        return case.h

    @staticmethod
    def set_caps(harness, *, item=False, currency=False):
        harness.lua.globals().allowItem = item
        harness.lua.globals().allowCurrency = currency
        harness.lua.execute(r'''
            _OperatorAuthorizationLogic.HasCapability = function(_, userId, capability)
                if capability == 'ASSET_RECLAIM_ITEM' then return allowItem end
                if capability == 'ASSET_RECLAIM_CURRENCY' then return allowCurrency end
                return false
            end
            _OperatorAuthorizationLogic.ResolveCapability = function()
                return {ok=true,entry={capabilities={
                    ASSET_RECLAIM_ITEM=allowItem, ASSET_RECLAIM_CURRENCY=allowCurrency}}}
            end
        ''')

    def test_item_only_cannot_restore_currency_from_committed_receipt(self):
        for label, change, unchanged in (
            (
                "gold",
                "{ kind = 'GOLD', id = 'gold', quantity = 5 }",
                "gold() == 10",
            ),
            (
                "wallet",
                "{ kind = 'WALLET', id = 'token', quantity = 1 }",
                "resources:CreateWorkingCopy().wallet.token == 2",
            ),
        ):
            with self.subTest(asset=label):
                h = self.fixture()
                self.set_caps(h, item=True)
                h.lua.execute(
                    f'''
                    seedReclaim({{{change}}})
                    local result = restore()
                    local bindKey = audit:EventKey('', 'BIND', 'restore-reclaim-source-1')
                    assert(not result.ok and result.code == 'OPERATOR_FORBIDDEN', result.code)
                    assert({unchanged})
                    assert(saveCalls == 0 and stores['actor-profile'][bindKey] == nil)
                    '''
                )

    def test_currency_only_cannot_restore_items_from_committed_receipt(self):
        for label, change, unchanged in (
            (
                "stackable",
                "{ kind = 'STACKABLE', id = 'ore', quantity = 1 }",
                "inventory:CreateWorkingCopy().stackables.ore == 3",
            ),
            (
                "equipment",
                "{ kind = 'EQUIPMENT', id = 'sword', quantity = 1, snapshot = { templateId = 'SWORD', locked = true } }",
                "inventory:CreateWorkingCopy().items.sword == nil",
            ),
        ):
            with self.subTest(asset=label):
                h = self.fixture()
                self.set_caps(h, currency=True)
                h.lua.execute(
                    f'''
                    seedReclaim({{{change}}})
                    local result = restore()
                    local bindKey = audit:EventKey('', 'BIND', 'restore-reclaim-source-1')
                    assert(not result.ok and result.code == 'OPERATOR_FORBIDDEN', result.code)
                    assert({unchanged})
                    assert(saveCalls == 0 and stores['actor-profile'][bindKey] == nil)
                    '''
                )

    def test_mixed_restore_requires_both_capabilities_before_any_write(self):
        h = self.fixture()
        self.set_caps(h, item=True)
        h.lua.execute(r'''
            seedReclaim({
                { kind = 'GOLD', id = 'gold', quantity = 5 },
                { kind = 'STACKABLE', id = 'ore', quantity = 1 }
            })
            local result = restore()
            local bindKey = audit:EventKey('', 'BIND', 'restore-reclaim-source-1')
            assert(not result.ok and result.code == 'OPERATOR_FORBIDDEN', result.code)
            assert(gold() == 10 and inventory:CreateWorkingCopy().stackables.ore == 3)
            assert(saveCalls == 0 and stores['actor-profile'][bindKey] == nil)
        ''')

        h = self.fixture()
        self.set_caps(h, item=True, currency=True)
        h.lua.execute(r'''
            seedReclaim({
                { kind = 'GOLD', id = 'gold', quantity = 5 },
                { kind = 'STACKABLE', id = 'ore', quantity = 1 }
            })
            local result = restore()
            assert(result.ok and result.code == 'COMPLETED', result.code)
            assert(gold() == 15 and inventory:CreateWorkingCopy().stackables.ore == 4)
            assert(saveCalls == 1)
        ''')

    def test_preview_commit_rechecks_committed_asset_capability(self):
        h = self.fixture()
        self.set_caps(h, item=True, currency=True)
        h.lua.execute(r'''
            seedReclaim({ { kind = 'GOLD', id = 'gold', quantity = 5 } })
            local preview = ops:PreviewRestore('actor-user', {
                sourceOperationId = 'reclaim-source-1', reason = 'controlled restoration' })
            assert(preview.ok, preview.code)
            allowCurrency = false
            local result = ops:CommitRestore('actor-user', {
                previewId = preview.previewId, clientActionId = 'restore-client-1' })
            local bindKey = audit:EventKey('', 'BIND', 'restore-reclaim-source-1')
            assert(not result.ok and result.code == 'OPERATOR_FORBIDDEN', result.code)
            assert(gold() == 10 and saveCalls == 0 and stores['actor-profile'][bindKey] == nil)
        ''')

    def test_authorization_uses_committed_receipt_instead_of_old_intent(self):
        h = self.fixture()
        self.set_caps(h, item=True)
        h.lua.execute(r'''
            seedReclaim(
                { { kind = 'GOLD', id = 'gold', quantity = 5 } },
                { { kind = 'EQUIPMENT', id = 'sword', quantity = 1,
                    snapshot = { templateId = 'SWORD', locked = true, upgrade = 7 } } }
            )
            local result = restore()
            local sword = inventory:CreateWorkingCopy().items.sword
            assert(result.ok and result.code == 'COMPLETED', result.code)
            assert(gold() == 10 and sword ~= nil and sword.upgrade == 7)
            assert(saveCalls == 1)
        ''')

    def test_completed_restore_reconciles_after_source_capability_is_lost(self):
        h = self.fixture()
        self.set_caps(h, currency=True)
        h.lua.execute(r'''
            seedReclaim({ { kind = 'GOLD', id = 'gold', quantity = 5 } })
            local first = restore()
            assert(first.ok and first.code == 'COMPLETED' and gold() == 15 and saveCalls == 1)
        ''')
        self.set_caps(h, item=True)
        h.lua.execute(r'''
            local second = restore()
            assert(second.ok and second.code == 'COMPLETED' and second.idempotent, second.code)
            assert(gold() == 15 and saveCalls == 1)
        ''')


if __name__ == "__main__":
    unittest.main()
