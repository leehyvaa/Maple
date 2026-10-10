"""Shared quest/achievement compatibility, using synthetic shipped V1 shapes.

Runs real readers and JSON roundtrips through local ports. No operating data,
native storage, Maker conversion or reconnect is exercised.
"""
import unittest

import objective_claim_cycle_regression as fixture


class ObjectiveProgressPayloadBoundaryRegression(unittest.TestCase):
    def setUp(self):
        fixture.ObjectiveClaimCycleRegression.setUp(self)

    def test_invalid_existing_collections_reject_without_defaults(self):
        self.lua.execute('''
            for _, target in ipairs({quests, achievements}) do
                local entryKey = target == quests and 'quests' or 'achievements'
                for _, key in ipairs({'facts', entryKey, 'claimed', 'cycleReset'}) do
                    for _, invalid in ipairs({false, {schemaVersion = 99}}) do
                        local data = _HttpService:JSONDecode(target:BuildDefaultPayload())
                        data[key] = invalid
                        local raw = _HttpService:JSONEncode(data)
                        target:Hydrate(raw)
                        local callOk, valid = pcall(function() return target:ValidatePayload() end)
                        assert(callOk and not valid, entryKey .. '/' .. key .. ' accepted or crashed')
                        assert(target:CreateWorkingCopy() == nil)
                        assert(target.PayloadJson == raw)
                    end
                end
            end
        ''')

    def test_invalid_clock_rejects_without_partial_normalization(self):
        self.lua.execute('''
            for _, target in ipairs({quests, achievements}) do
                for _, slot in ipairs({'resetAtUtcMs', 'DAY', 'WEEK'}) do
                    local data = _HttpService:JSONDecode(target:BuildDefaultPayload())
                    if slot == 'resetAtUtcMs' then data[slot] = false else data.cycleReset[slot] = false end
                    local raw = _HttpService:JSONEncode(data)
                    target:Hydrate(raw)
                    local callOk, valid = pcall(function() return target:ValidatePayload() end)
                    assert(callOk and not valid, 'invalid clock accepted or crashed')
                    assert(target.PayloadJson == raw and target:CreateWorkingCopy() == nil)
                end
            end
        ''')

    def test_legacy_defaults_and_epoch_are_identical_in_read_and_command_copy(self):
        self.lua.execute('''
            fixture(false, true, true)
            for _, target in ipairs({quests, achievements}) do
                local raw = target.PayloadJson
                local draft = target:CreateWorkingCopy()
                local view = target:GetData()
                assert(draft.resetAtUtcMs == day and draft.cycleReset.DAY == day and draft.cycleReset.WEEK == week)
                assert(_HttpService:JSONEncode(draft) == _HttpService:JSONEncode(view))
                draft.facts.LOGIN = 99
                assert(view.facts.LOGIN == 1 and target.PayloadJson == raw)
                target:Hydrate('{"schemaVersion":1,"resetAtUtcMs":123,"extra":{"flag":false}}')
                draft, view = target:CreateWorkingCopy(), target:GetData()
                assert(_HttpService:JSONEncode(draft) == _HttpService:JSONEncode(view))
                assert(draft.cycleReset.DAY == 123 and draft.cycleReset.WEEK == 0)
                target:Store(draft)
                target:Hydrate(target.PayloadJson)
                assert(target:ValidatePayload() and target:GetData().extra.flag == false)
            end
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
