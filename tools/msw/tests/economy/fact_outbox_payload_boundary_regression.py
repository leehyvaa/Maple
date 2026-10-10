"""Outbox compatibility must validate before legacy normalization/publication.

Executes authored outbox and application methods through the existing local
JSON/entity/UoW ports. Synthetic V1 maps and legacy arrays are not live exports;
native storage, Maker conversion and reconnect remain outside this test.
"""
import unittest

import fact_outbox_working_copy_regression as fixture


class FactOutboxPayloadBoundaryRegression(unittest.TestCase):
    def setUp(self):
        fixture.FactOutboxWorkingCopyRegression.setUp(self)

    def test_invalid_collections_fail_before_read_or_stage_changes(self):
        self.lua.execute('''
            seedOutbox(false)
            local original = outbox:CreateWorkingCopy()
            local variants = {
                function(d) d.schemaVersion = 99 end,
                function(d) d.pending = false end,
                function(d) d.receipts = false end,
                function(d) d.pending.schemaVersion = 99 end,
                function(d) d.receipts.schemaVersion = 99 end,
                function(d) d.pending.old.factId = 'different' end,
                function(d) d.pending.old = false end,
                function(d) d.receipts.seen = 'not-a-timestamp' end
            }
            for index, corrupt in ipairs(variants) do
                local data = _MasterDataValueLogic:CopyValue(original)
                corrupt(data)
                local raw = _HttpService:JSONEncode(data)
                outbox:Hydrate(raw)
                local readOk, valid = pcall(function() return outbox:ValidatePayload() end)
                assert(readOk and not valid, 'invalid collection accepted/crashed: ' .. index)
                assert(outbox.PayloadJson == raw)
                assert(outbox:CreateWorkingCopy() == nil)
                local stageOk, staged = pcall(function()
                    return _GameplayFactOutboxLogic:Stage(owner, 'new', 'DUNGEON_CLEAR', 1, '')
                end)
                assert(stageOk and not staged, 'invalid source was staged/crashed: ' .. index)
                assert(outbox.PayloadJson == raw and saveAttempts == 0)
            end
        ''')

    def test_ambiguous_legacy_array_is_not_collapsed_or_partially_normalized(self):
        self.lua.execute('''
            seedOutbox(false)
            local fact = outbox:CreateWorkingCopy().pending.old
            for _, pending in ipairs({
                {fact, _MasterDataValueLogic:CopyValue(fact)},
                {fact, {factType = 'DUNGEON_CLEAR', amount = 1}},
                {[1] = fact, extra = _MasterDataValueLogic:CopyValue(fact)},
                {[1] = fact, [3] = _MasterDataValueLogic:CopyValue(fact)}
            }) do
                local data = {schemaVersion = 1, pending = pending, receipts = {seen = now}}
                local before = _HttpService:JSONEncode(data)
                assert(outbox:NormalizeData(data) == nil, 'ambiguous legacy input accepted')
                assert(_HttpService:JSONEncode(data) == before, 'rejection mutated the source')
            end
        ''')

    def test_prepare_invalid_source_does_not_change_progress_or_receipts(self):
        self.lua.execute('''
            seedOutbox(false)
            local data = outbox:CreateWorkingCopy()
            data.receipts = false
            outbox:Hydrate(_HttpService:JSONEncode(data))
            local q, a, o = quests.PayloadJson, achievements.PayloadJson, outbox.PayloadJson
            local unit = _PersistenceUnitOfWorkLogic:Begin(owner, {
                {target = quests, domainKey = 'QuestProgress'},
                {target = achievements, domainKey = 'AchievementProgress'},
                {target = outbox, domainKey = 'GameplayFactOutbox'}})
            local callOk, result = pcall(function() return _GameplayFactOutboxLogic:PrepareDrain(unit) end)
            assert(callOk and not result.ok and result.code == 'FACT_OUTBOX_INVALID')
            assert(quests.PayloadJson == q and achievements.PayloadJson == a and outbox.PayloadJson == o)
            assert(saveAttempts == 0)
        ''')

    def test_valid_legacy_map_and_array_roundtrip_preserve_unknown_fields(self):
        self.lua.execute('''
            for _, array in ipairs({true, false}) do
                seedOutbox(array)
                local data = _HttpService:JSONDecode(outbox.PayloadJson)
                data.extra = {futureNote = 'keep', flag = false}
                if array then data.pending[1].extra = 'original fact' end
                outbox:Hydrate(_HttpService:JSONEncode(data))
                local raw = outbox.PayloadJson
                assert(outbox:ValidatePayload())
                local draft = outbox:CreateWorkingCopy()
                assert(draft.pending.old ~= nil and draft.receipts.seen == now)
                assert(draft.extra.futureNote == 'keep' and draft.extra.flag == false)
                if array then assert(draft.pending.old.extra == 'original fact') end
                assert(outbox.PayloadJson == raw)
                assert(stageAndCommit().ok)
                reload()
                assertBothPending()
                assert(outbox:GetData().extra.futureNote == 'keep' and outbox:GetData().extra.flag == false)
            end
            outbox:Hydrate('{"schemaVersion":1,"note":"legacy missing collections"}')
            assert(outbox:ValidatePayload())
            assert(_GameplayFactOutboxLogic:Stage(owner, 'new', 'DUNGEON_CLEAR', 1, ''))
            assert(outbox:GetData().note == 'legacy missing collections')
        ''')

    def test_serialization_failure_reaches_source_and_drain_rollback(self):
        self.lua.execute('''
            seedOutbox(false)
            local q, a, o = quests.PayloadJson, achievements.PayloadJson, outbox.PayloadJson
            local encode = _HttpService.JSONEncode
            _HttpService.JSONEncode = function(self, data)
                if data.pending ~= nil and data.receipts ~= nil then error('outbox encode unavailable') end
                return encode(self, data)
            end
            assert(not _GameplayFactOutboxLogic:Stage(owner, 'new', 'DUNGEON_CLEAR', 1, ''))
            assert(outbox.PayloadJson == o)
            local unit = _PersistenceUnitOfWorkLogic:Begin(owner, {
                {target = quests, domainKey = 'QuestProgress'},
                {target = achievements, domainKey = 'AchievementProgress'},
                {target = outbox, domainKey = 'GameplayFactOutbox'}})
            local result = _GameplayFactOutboxLogic:PrepareDrain(unit)
            assert(not result.ok and result.code == 'FACT_OUTBOX_STORE_FAILED')
            _PersistenceUnitOfWorkLogic:Rollback(unit)
            assert(quests.PayloadJson == q and achievements.PayloadJson == a and outbox.PayloadJson == o)
            assert(outbox:GetData().receipts.old == nil and outbox:GetData().pending.old ~= nil)
            assert(saveAttempts == 0)
            _HttpService.JSONEncode = encode
            _GameplayFactOutboxLogic:Drain(owner)
            assert(quests:GetData().facts.DUNGEON_CLEAR == 4)
            assert(achievements:GetData().facts.DUNGEON_CLEAR == 4)
            assert(outbox:GetData().receipts.old == now and outbox:GetData().pending.old == nil)
            _GameplayFactOutboxLogic:Drain(owner)
            assert(quests:GetData().facts.DUNGEON_CLEAR == 4)
        ''')

    def test_reserved_fact_id_and_invalid_store_do_not_publish(self):
        self.lua.execute('''
            seedOutbox(false)
            local raw = outbox.PayloadJson
            assert(not _GameplayFactOutboxLogic:Stage(owner, 'schemaVersion', 'DUNGEON_CLEAR', 1, ''))
            local invalid = outbox:CreateWorkingCopy()
            invalid.receipts = false
            assert(not outbox:Store(invalid))
            assert(outbox.PayloadJson == raw and saveAttempts == 0)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
