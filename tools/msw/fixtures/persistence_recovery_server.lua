-- LEGACY Resolve compatibility fixture (three-read confirmation), not the current C1 Step runner.
-- Current C1 uses ResilienceMakerFaultFixtureLogic; this file also has a separate real two-key read below.
-- Synthetic IO ports never write an account or replay a business command.
assert(Environment:IsMakerPlay() and not Environment:IsPublishedPlay(), 'Maker fixture only')
local recovery = _PersistenceWriteRecoveryLogic
local function scenario(label, code, mode)
    local expected = { PlayerCore = 'new immutable account', ['opsjournal:fixture'] = 'same immutable marker' }
    local before = { PlayerCore = 'previous confirmed account' }
    local reads, writes, alive = 0, 0, true
    local result = recovery:Resolve({ code = code, reason = 'TUTORIAL_PROGRESS', values = expected,
        before = before, journalKey = 'opsjournal:fixture' }, {
        alive = function() return alive end,
        pause = function(seconds) assert(seconds == 2); if mode == 'CLOSING' then alive = false end end,
        read = function(keys)
            reads = reads + 1
            assert(#keys == 2)
            if mode == 'FAILED' then return { code = 1000001 } end
            if mode == 'COMMITTED' then return { code = 0, values = expected } end
            if mode == 'CONFLICT' then return { code = 0, values = { ['opsjournal:fixture'] = 'different marker' } } end
            return { code = 0, values = before }
        end,
        write = function(values)
            writes = writes + 1
            assert(values.PlayerCore == expected.PlayerCore and values['opsjournal:fixture'] == expected['opsjournal:fixture'])
            return { code = 0, keys = { 'PlayerCore', 'opsjournal:fixture' } }
        end
    })
    if mode == 'RETRY' then assert(result.ok and reads == 1 and writes == 1)
    elseif mode == 'COMMITTED' then assert(result.ok and reads == 1 and writes == 0)
    elseif mode == 'FAILED' then assert(not result.ok and reads == 3 and writes == 0)
    elseif mode == 'CONFLICT' then assert(not result.ok and reads == 1 and writes == 0)
    else assert(not result.ok and reads == 0 and writes == 0) end
    log('[VRF] PERSIST_FIXTURE case=' .. label .. ' reads=' .. tostring(reads) .. ' writes=' .. tostring(writes) .. ' passed=true')
end
scenario('before_commit', 1000001, 'RETRY')
scenario('lost_ack', 1000004, 'COMMITTED')
scenario('ongoing_outage', 1000001, 'FAILED')
scenario('closing', 1000001, 'CLOSING')
scenario('credit_exhausted', 1000005, 'QUOTA')
scenario('conflicting_marker', 1000001, 'CONFLICT')
local owner = _UserService.UserEntities.Values[1]
assert(isvalid(owner), 'player missing')
local manager = owner:GetComponent('script.PlayerDBManagerComponent')
local save = owner:GetComponent('script.PlayerSaveCoordinatorComponent')
assert(manager.RequestReady and manager.LoadSucceeded and not save.Closing, 'account not ready')
local snapshot = _LiveOpsJournalStorageLogic:ReadRecoveryValues(owner, { 'PlayerCore', 'QuestProgress' })
assert(snapshot.code == 0 and type(snapshot.values.PlayerCore) == 'string' and type(snapshot.values.QuestProgress) == 'string', 'native read adapter failed')
assert(type(save._T.accountLayout.physicalConfirmed.PlayerCore) == 'string', 'confirmed physical baseline missing')
log('[VRF] PERSIST_NATIVE_READ keys=2 code=0 baseline=true ready=true')
_PersistenceIncidentLogic:Record(owner, 'maker-verify-' .. _UtilLogic:NewGuid(), 'MAKER_VERIFY', 0, 'WRITE', 'RECOVERED',
    { reads = 0, retries = 0, resolution = 'FIXTURE_NO_ACCOUNT_WRITE' })
log('[VRF] PERSIST_FIXTURE server_complete=true')
