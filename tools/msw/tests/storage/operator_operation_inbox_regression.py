"""Operator reclaim inbox keeps only open work and relinks an existing job.

Native storage, audit, auth, clock, and entity IO are in-memory ports.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness

h = create_harness()
h.load_class('MasterDataValueLogic', {'CopyJsonSafe'})
h.load_class('OperatorAccountFieldCatalogLogic')
h.load_class('OperatorOperationStorageLogic')
h.load_class('OperatorOperationLogic')
h.load_class('OperatorOperationRecoveryLogic', {'OnAccountLogin'})
h.lua.execute(r'''
store = {}
audits = {}
receipts = {}
initializer = {}
evaluated = 0
now = 1000000
setCalls = 0
resetCalls = 0
setHook = nil
readHook = nil
increaseHook = nil
_UtcSchedulePolicyLogic = {NowUtcMs=function() return now end}
allowedCapabilities = nil
_OperatorAuthorizationLogic = {HasCapability=function(_, _, capability)
  return allowedCapabilities == nil or allowedCapabilities[capability] == true
end,
ResolveCapability=function(_, user, capability)
  local capabilities = allowedCapabilities == nil and {ALL=true} or copy(allowedCapabilities)
  if capability ~= '' and capabilities.ALL ~= true and capabilities[capability] ~= true then
    return {ok=false,code='FORBIDDEN'}
  end
  return {ok=true,entry={capabilities=capabilities}}
end,
CapabilitiesForEntry=function(_, entry) return entry.capabilities end}
_OperatorRosterStorageLogic.Resolve=function(_, user, profile)
  assert(user=='actor-user' and profile=='review-actor')
  return {ok=true,entry={capabilities=allowedCapabilities == nil and {ALL=true} or copy(allowedCapabilities)}}
end
-- Operator feature switches moved from the field catalog to OperatorFeatureGateSupportLogic (f13b6055e).
_OperatorFeatureGateSupportLogic = {IsEnabled=function() return true end}
_OperatorPlayerDirectoryLogic = {ObservedUserId=function() return '' end}
_SharedStoragePolicyCatalogLogic = {WaitBeforeCasRetry=function() end}
_UserService = {UserEntities={Values={}}, GetUserByProfileCode=function() return nil end}
DataStorageKeyInfo = function(key, version, tag) return {Key=key, Tag=tag} end
_SharedStorageLogic = {
  Get=function(_, name, key)
    if readHook ~= nil then
      local handled, result = readHook(name, key)
      if handled then return result end
    end
    if failReads[key] then return {ok=false, code='STORAGE_READ_FAILED', stale=false} end
    return {ok=true, value=store[key] or '', stale=false}
  end,
  CompareAndSwap=function(_, name, key, expected, raw)
    if swapHook ~= nil then
      local hooked = swapHook(key, expected, raw)
      if hooked ~= nil then return hooked end
    end
    if (store[key] or '') ~= expected then return {ok=false, conflict=true} end
    store[key] = raw
    return {ok=true}
  end
}
failReads = {}
swapHook = nil
_DataStorageService = {
  GetGlobalDataStorage=function()
    return {SetByInfoAndWait=function(_, info, raw)
      setCalls = setCalls + 1
      if setHook ~= nil then
        local handled, code = setHook(info, raw)
        if handled then return code end
      end
      if failReads[info.Key] then return 1 end
      store[info.Key] = raw
      return 0
    end}
  end,
  GetSortableDataStorage=function()
    return {
      IncreaseAndWait=function(_, key, delta)
        if increaseHook ~= nil then
          local handled, code, value = increaseHook(key, delta)
          if handled then return code, value end
        end
        initializer[key] = (initializer[key] or 0) + delta
        return 0, initializer[key]
      end,
      SetAndWait=function(_, key, value)
        resetCalls = resetCalls + 1
        initializer[key] = value
        return 0
      end
    }
  end
}
_OperatorAccountAuditStorageLogic = {
  ResolveActor=function() return {ok=true, profileCode='review-actor', displayName='review'} end,
  EventKey=function(_, op, phase, suffix) return phase .. ':' .. op .. ':' .. suffix end,
  ReadKey=function(_, actor, key) return {ok=true, missing=audits[key]==nil, value=audits[key] or ''} end,
  Append=function(_, actor, key, record)
    if auditFails then lastAudit = 'forced' return {ok=false, code='AUDIT_UNAVAILABLE'} end
    local encoded, raw = pcall(function() return _HttpService:JSONEncode(record) end)
    if not encoded then lastAudit = 'encode' return {ok=false, code='ENCODE'} end
    if audits[key] and audits[key] ~= raw then lastAudit = 'replay ' .. key return {ok=true, duplicate=true} end
    audits[key] = raw
    lastAudit = 'ok ' .. key
    return {ok=true}
  end
}
_OperatorActorIdentitySupportLogic.ResolveActor = _OperatorAccountAuditStorageLogic.ResolveActor
_OperatorOperationReceiptLogic = {
  Key=function(_, id, kind) return kind .. ':' .. id end,
  Read=function(_, profile, key)
    local raw = receipts[profile .. ':' .. key]
    if raw == nil then return {ok=true, missing=true, value=''} end
    return {ok=true, missing=false, value=raw}
  end,
  Build=function(_, profile, id, kind, body)
    local key = kind .. ':' .. id
    body.kind = 'DE_OPERATOR_RECEIPT'
    body.schemaVersion = 1
    body.operationId = id
    body.effectKind = kind
    body.ownerProfileCode = profile
    local raw = _HttpService:JSONEncode(body)
    receipts[profile .. ':' .. key] = raw
    return {ok=true, raw=raw}
  end
}
_OperatorAssetMutationLogic = {
  Evaluate=function()
    evaluated = evaluated + 1
    return {ok=true, changes={}, domainKeys={'Resources'}, highRisk=false}
  end,
  BuildReclaimImpact=function() return {endedRunId='', wouldUnequip=false, wouldUnlock=false, endedJobs={}} end,
  ReleaseForReclaim=function() return {domainKeys={}} end,
  Apply=function() return {ok=true, changes={}, domainKeys={'Resources'}} end
}
_PersistenceUnitOfWorkLogic = {
  Begin=function() return {ok=true} end,
  Commit=function() return {ok=true} end,
  Rollback=function() end
}
ops = _OperatorOperationLogic
storage = _OperatorOperationStorageLogic
auditFails = false

function resetStore()
  store = {}
  audits = {}
  receipts = {}
  initializer = {}
  failReads = {}
  swapHook = nil
  setHook = nil
  readHook = nil
  increaseHook = nil
  setCalls = 0
  resetCalls = 0
  auditFails = false
  allowedCapabilities = nil
  ops.Previews = {}
end

function commitTo(profile, n)
  local id = profile .. '-op-' .. tostring(n)
  local preview = profile .. '-preview-' .. tostring(n)
  ops.Previews[preview] = {actorUserId='actor-user', expires=now+10000,
    plan={action='RECLAIM_ASSETS', targetProfileCode=profile, operationId=id,
      assets={{kind='GOLD', id='gold', quantity=1}}, reason='Controlled review only', caseId='review-case',
      changes={}, resetEpoch=0, highRisk=false, allowEquipped=false}}
  return ops:Commit('actor-user', {previewId=preview, clientActionId=profile .. '-client-' .. tostring(n)})
end

function inboxIds(profile)
  local loaded = storage:Read('inbox:' .. profile)
  if not loaded.ok or loaded.missing or loaded.data == nil or loaded.data.operationIds == nil then return {} end
  return loaded.data.operationIds
end

function contains(list, wanted)
  for _, id in ipairs(list) do if id == wanted then return true end end
  return false
end

function committedReceipt(job)
  -- This inbox-only port carries the producer envelope; effect/audit recovery has its own real-source suite.
  return _OperatorOperationReceiptLogic:Build(job.targetProfileCode, job.id, 'RECLAIM',
    {actorProfileCode=job.actorProfileCode, changes=job.plan.changes or {}, resetEpoch=job.plan.resetEpoch}).raw
end

resetStore()
for i=1,32 do
  local created = commitTo('review-cancel', i)
  assert(created.ok and created.code=='WAITING_TARGET', created.code)
  local canceled = ops:Cancel('actor-user', created.operationId, 'Review cancellation')
  assert(canceled.ok and canceled.code=='CANCELED', canceled.code)
  assert(storage:Read('op:' .. created.operationId).data.state=='CANCELED')
end
assert(#inboxIds('review-cancel')==0)
local linked = commitTo('review-cancel', 33)
assert(linked.ok and linked.code=='WAITING_TARGET', linked.code)
assert(contains(inboxIds('review-cancel'), linked.operationId))
assert(storage:Read('op:review-cancel-op-1').data.state=='CANCELED')
assert(audits['INTENT:review-cancel-op-1:'] ~= nil)
assert(audits['BIND::review-cancel-client-33'] ~= nil or audits['BIND::review-cancel-client-1'] ~= nil)

resetStore()
local guarded = commitTo('review-auth', 1)
assert(guarded.ok and guarded.code=='WAITING_TARGET', guarded.code)
allowedCapabilities = {}
local deniedRead = ops:GetOperation('actor-user', guarded.operationId)
local deniedCancel = ops:Cancel('actor-user', guarded.operationId, 'Revoked actor')
local deniedResume = ops:Resume('actor-user', guarded.operationId)
assert(not deniedRead.ok and deniedRead.code=='OPERATOR_FORBIDDEN')
assert(not deniedCancel.ok and deniedCancel.code=='OPERATOR_FORBIDDEN')
assert(not deniedResume.ok and deniedResume.code=='OPERATOR_FORBIDDEN')
assert(storage:Read('op:' .. guarded.operationId).data.state=='WAITING_TARGET')
allowedCapabilities = {OPERATOR_READ=true, OPERATOR_AUDIT_SELF_READ=true}
assert(ops:GetOperation('actor-user', guarded.operationId).ok)
local foreignRead = ops:GetOperation('other-user', guarded.operationId)
assert(not foreignRead.ok and foreignRead.code=='OPERATOR_FORBIDDEN')
allowedCapabilities.OPERATOR_AUDIT_ALL_READ = true
assert(ops:GetOperation('other-user', guarded.operationId).ok)
local readOnlyCancel = ops:Cancel('actor-user', guarded.operationId, 'Read-only actor')
assert(not readOnlyCancel.ok and readOnlyCancel.code=='OPERATOR_FORBIDDEN')
assert(storage:Read('op:' .. guarded.operationId).data.state=='WAITING_TARGET')
allowedCapabilities.ASSET_RECLAIM_CURRENCY = true
local authorizedCancel = ops:Cancel('actor-user', guarded.operationId, 'Authorized actor')
assert(authorizedCancel.ok and authorizedCancel.code=='CANCELED', authorizedCancel.code)

resetStore()
for i=1,32 do
  local created = commitTo('review-done', i)
  assert(created.ok, created.code)
  local job = storage:Read('op:' .. created.operationId)
  local copied = ops:CopyResult(job.data, job.raw, committedReceipt(job.data))
  assert(copied.ok and copied.code=='COMPLETED', copied.code)
  assert(storage:Read('op:' .. created.operationId).data.state=='COMPLETED')
end
assert(#inboxIds('review-done')==0)
local afterDone = commitTo('review-done', 33)
assert(afterDone.ok, afterDone.code)
assert(contains(inboxIds('review-done'), afterDone.operationId))
assert(audits['RESULT:review-done-op-1:RECLAIM'] ~= nil)

resetStore()
for i=1,32 do
  local created = commitTo('review-open', i)
  assert(created.ok, created.code)
end
assert(#inboxIds('review-open')==32)
local rejected = commitTo('review-open', 33)
assert(not rejected.ok and rejected.code=='AUDIT_CAPACITY_EXCEEDED', rejected.code)
assert(storage:Read('op:review-open-op-33').data.state=='READY')
assert(not contains(inboxIds('review-open'), 'review-open-op-33'))
local stillFull = commitTo('review-open', 33)
assert(not stillFull.ok and stillFull.code=='AUDIT_CAPACITY_EXCEEDED', stillFull.code)
assert(#inboxIds('review-open')==32)

resetStore()
local mixed = {}
local function put(id, state, audit)
  local job = {kind='DE_OPERATOR_OPERATION', schemaVersion=1, id=id, action='RECLAIM_ASSETS', state=state,
    actorUserId='actor-user', actorProfileCode='review-actor', targetProfileCode='review-mixed',
    plan={operationId=id, resetEpoch=0, assets={}, changes={}}, auditState=audit, revision=1}
  store['op:' .. id] = _HttpService:JSONEncode(job)
  table.insert(mixed, id)
end
put('keep-read-fail', 'CANCELED', 'RESULT_COMMITTED')
failReads['op:keep-read-fail'] = true
put('keep-review', 'REVIEW_REQUIRED', 'INTENT_COMMITTED')
put('keep-unknown', 'UNKNOWN', 'INTENT_COMMITTED')
put('keep-audit', 'EFFECT_COMMITTED_AUDIT_PENDING', 'RESULT_PENDING')
put('keep-partial', 'COMPLETED', 'RESULT_PENDING')
put('keep-ready', 'READY', 'INTENT_COMMITTED')
put('drop-complete', 'COMPLETED', 'RESULT_COMMITTED')
for i=1,25 do put('drop-cancel-' .. tostring(i), 'CANCELED', 'INTENT_COMMITTED') end
assert(#mixed==32)
store['inbox:review-mixed'] = _HttpService:JSONEncode({kind='DE_OPERATOR_INBOX', schemaVersion=1, profileCode='review-mixed', operationIds=mixed})
local added = storage:LinkInbox('review-mixed', 'review-mixed-new')
assert(added.ok, added.code)
local kept = inboxIds('review-mixed')
assert(contains(kept, 'keep-read-fail'))
assert(contains(kept, 'keep-review'))
assert(contains(kept, 'keep-unknown'))
assert(contains(kept, 'keep-audit'))
assert(contains(kept, 'keep-partial'))
assert(contains(kept, 'keep-ready'))
assert(contains(kept, 'review-mixed-new'))
assert(not contains(kept, 'drop-complete'))
assert(not contains(kept, 'drop-cancel-1'))
assert(kept[1]=='keep-read-fail' and kept[2]=='keep-review' and kept[#kept]=='review-mixed-new')
assert(store['op:drop-complete'] ~= nil)

resetStore()
local victim = {kind='DE_OPERATOR_OPERATION', schemaVersion=1, id='drop-race', action='RECLAIM_ASSETS', state='CANCELED',
  actorUserId='actor-user', actorProfileCode='review-actor', targetProfileCode='review-race',
  auditState='INTENT_COMMITTED', revision=1}
store['op:drop-race'] = _HttpService:JSONEncode(victim)
store['inbox:review-race'] = _HttpService:JSONEncode({kind='DE_OPERATOR_INBOX', schemaVersion=1, profileCode='review-race', operationIds={'drop-race'}})
local raced = false
swapHook = function(key, expected, raw)
  if raced or key ~= 'inbox:review-race' then return nil end
  raced = true
  local decoded = _HttpService:JSONDecode(store[key])
  table.insert(decoded.operationIds, 'concurrent-op')
  store[key] = _HttpService:JSONEncode(decoded)
  return {ok=false, conflict=true}
end
local unlinked = storage:UnlinkInbox('review-race', 'drop-race')
assert(unlinked.ok, unlinked.code)
swapHook = nil
local racedIds = inboxIds('review-race')
assert(#racedIds==1 and racedIds[1]=='concurrent-op')
local again = storage:UnlinkInbox('review-race', 'drop-race')
assert(again.ok and again.absent==true)
assert(store['op:drop-race'] ~= nil)

resetStore()
local orphan = commitTo('review-orphan', 1)
assert(orphan.ok, orphan.code)
-- A lost Commit response can be replayed after the accepted preview was forgotten.
local receiptReplay = ops:Commit('actor-user', {previewId='review-orphan-preview-1', clientActionId='review-orphan-client-1'})
assert(receiptReplay.ok and receiptReplay.operationId==orphan.operationId, receiptReplay.code)
local wrongPreviewId = ops:Commit('actor-user', {previewId='unrelated-preview', clientActionId='review-orphan-client-1'})
assert(not wrongPreviewId.ok and wrongPreviewId.code=='PREVIEW_STALE')
-- A fresh preview must not inherit that old action id's bind, even for the same target.
ops.Previews['review-orphan-preview-2'] = {actorUserId='actor-user', expires=now+10000,
  plan={action='RECLAIM_ASSETS', targetProfileCode='review-orphan', operationId='review-orphan-op-2',
    assets={{kind='GOLD', id='gold', quantity=2}}, reason='Second reviewed operation', caseId='review-case',
    changes={}, resetEpoch=0, highRisk=false, allowEquipped=false}}
local reusedId = ops:Commit('actor-user', {previewId='review-orphan-preview-2', clientActionId='review-orphan-client-1'})
assert(not reusedId.ok and reusedId.code=='PREVIEW_STALE')
assert(audits['INTENT:review-orphan-op-2:']==nil)
local without = {}
for _, id in ipairs(inboxIds('review-orphan')) do if id ~= orphan.operationId then table.insert(without, id) end end
store['inbox:review-orphan'] = _HttpService:JSONEncode({kind='DE_OPERATOR_INBOX', schemaVersion=1, profileCode='review-orphan', operationIds=without})
local beforeJobs = 0
for key, _ in pairs(store) do if string.sub(key, 1, 3)=='op:' then beforeJobs = beforeJobs + 1 end end
local resumed = commitTo('review-orphan', 1)
assert(resumed.ok, resumed.code)
assert(resumed.operationId==orphan.operationId)
local afterJobs = 0
for key, _ in pairs(store) do if string.sub(key, 1, 3)=='op:' then afterJobs = afterJobs + 1 end end
assert(afterJobs==beforeJobs)
assert(contains(inboxIds('review-orphan'), orphan.operationId))

local save = {Closing=false, WriteInProgress=false, OperationInProgress=false}
local manager = {RequestReady=false}
local owner = {PlayerComponent={ProfileCode='review-orphan'}, GetComponent=function(_, name)
  if name=='script.PlayerSaveCoordinatorComponent' then return save end
  if name=='script.PlayerDBManagerComponent' then return manager end
  if name=='script.PlayerCoreDataComponent' then return {GetData=function() return {resetEpoch=0} end} end
  if name=='script.PlayerResourceComponent' then return {CreateWorkingCopy=function() return {gold=1} end, RestorePayload=function() end} end
  if name=='script.PlayerInventoryComponent' then return {CreateWorkingCopy=function() return {items={}} end, RestorePayload=function() end} end
  return nil
end}
evaluated = 0
manager.RequestReady = true
_OperatorOperationRecoveryLogic:OnAccountLogin(owner)
assert(evaluated==0 and storage:Read('op:' .. orphan.operationId).data.state=='WAITING_TARGET')
manager.RequestReady = false
_OperatorOperationRecoveryLogic:OnAccountLogin(owner)
local finished = storage:Read('op:' .. orphan.operationId)
assert(finished.data.state=='COMPLETED', tostring(finished.data.state) .. ' ' .. tostring(lastAudit))
assert(evaluated==1)
assert(not contains(inboxIds('review-orphan'), orphan.operationId))
assert(receipts['review-orphan:RECLAIM:' .. orphan.operationId] ~= nil)
_OperatorOperationRecoveryLogic:OnAccountLogin(owner)
assert(evaluated==1)
local reopened = storage:Read('op:' .. orphan.operationId)
reopened.data.state = 'READY'
store['op:' .. orphan.operationId] = _HttpService:JSONEncode(reopened.data)
store['inbox:review-orphan'] = _HttpService:JSONEncode({kind='DE_OPERATOR_INBOX', schemaVersion=1, profileCode='review-orphan', operationIds={orphan.operationId}})
_OperatorOperationRecoveryLogic:OnAccountLogin(owner)
assert(evaluated==1)
assert(storage:Read('op:' .. orphan.operationId).data.state=='COMPLETED')

resetStore()
local pending = commitTo('review-audit', 1)
assert(pending.ok, pending.code)
local pendingJob = storage:Read('op:' .. pending.operationId)
auditFails = true
local unaudited = ops:CopyResult(pendingJob.data, pendingJob.raw, committedReceipt(pendingJob.data))
assert(not unaudited.ok and unaudited.code=='AUDIT_RESULT_PENDING', unaudited.code)
assert(contains(inboxIds('review-audit'), pending.operationId))
auditFails = false
local blocked = storage:Read('op:' .. pending.operationId)
swapHook = function(key, expected, raw)
  if string.sub(key, 1, 3)=='op:' then return {ok=false, conflict=false} end
  return nil
end
local unmoved = ops:CopyResult(blocked.data, blocked.raw, committedReceipt(blocked.data))
swapHook = nil
local stored = storage:Read('op:' .. pending.operationId)
assert(stored.data.state ~= 'COMPLETED', stored.data.state)
assert(contains(inboxIds('review-audit'), pending.operationId), tostring(unmoved.code))

-- A lost native Set response is reconciled from the fresh inbox and never causes
-- a second unconditional create.
resetStore()
setHook = function(info, raw)
  if info.Key == 'inbox:review-response-loss' then
    store[info.Key] = raw
    return true, 1
  end
  return false, 0
end
local responseLoss = storage:LinkInbox('review-response-loss', 'response-loss-op')
assert(responseLoss.ok, responseLoss.code)
assert(setCalls == 1)
assert(contains(inboxIds('review-response-loss'), 'response-loss-op'))
assert(initializer[storage:InboxInitializerKey('review-response-loss')] == 1)

-- Resource exhaustion plus a fresh missing read proves the create was rejected,
-- so this one definite failure may reopen election for a later retry.
resetStore()
setHook = function(info, raw)
  if info.Key == 'inbox:review-resource-exhausted' then return true, 1000005 end
  return false, 0
end
local exhausted = storage:LinkInbox('review-resource-exhausted', 'resource-op')
assert(not exhausted.ok and exhausted.resourceExhausted == true, tostring(exhausted.code))
assert(store['inbox:review-resource-exhausted'] == nil)
assert(initializer[storage:InboxInitializerKey('review-resource-exhausted')] == 0)
assert(resetCalls == 1)
setHook = nil
local exhaustedRetry = storage:LinkInbox('review-resource-exhausted', 'resource-op')
assert(exhaustedRetry.ok, exhaustedRetry.code)
assert(contains(inboxIds('review-resource-exhausted'), 'resource-op'))

-- If the winner writes but the confirmation read fails, report uncertainty. A
-- later fresh read sees the seed and converges through CAS without another Set.
resetStore()
local confirmReads = 0
readHook = function(name, key)
  if key == 'inbox:review-confirm-read-fail' then
    confirmReads = confirmReads + 1
    if confirmReads == 3 then return true, {ok=false, code='STORAGE_READ_FAILED', stale=false} end
  end
  return false, nil
end
local confirmFailed = storage:LinkInbox('review-confirm-read-fail', 'confirm-op')
assert(not confirmFailed.ok and confirmFailed.code == 'OPERATION_OUTCOME_UNKNOWN', tostring(confirmFailed.code))
assert(setCalls == 1 and store['inbox:review-confirm-read-fail'] ~= nil)
readHook = nil
local confirmRetry = storage:LinkInbox('review-confirm-read-fail', 'confirm-op')
assert(confirmRetry.ok, confirmRetry.code)
assert(setCalls == 1)
assert(contains(inboxIds('review-confirm-read-fail'), 'confirm-op'))

-- An ambiguous failed Set with no retained inbox stays fail-closed. Election is
-- deliberately not reset because another unconditional Set is not provably safe.
resetStore()
setHook = function(info, raw)
  if info.Key == 'inbox:review-ambiguous' then return true, 1 end
  return false, 0
end
local ambiguous = storage:LinkInbox('review-ambiguous', 'ambiguous-op')
assert(not ambiguous.ok and ambiguous.code == 'OPERATION_OUTCOME_UNKNOWN', tostring(ambiguous.code))
assert(store['inbox:review-ambiguous'] == nil)
assert(initializer[storage:InboxInitializerKey('review-ambiguous')] == 1)
local ambiguousRetry = storage:LinkInbox('review-ambiguous', 'ambiguous-op')
assert(not ambiguousRetry.ok)
assert(setCalls == 1 and store['inbox:review-ambiguous'] == nil)

-- Interleave two first links while the elected winner is yielding in Set. The
-- loser must stay pending, never Set, then converge through CAS after the seed exists.
resetStore()
setHook = function(info, raw)
  if info.Key == 'inbox:review-create-race' then
    coroutine.yield('winner-before-set')
    store[info.Key] = raw
    return true, 0
  end
  return false, 0
end
local raceA, raceB = nil, nil
local threadA = coroutine.create(function() raceA = storage:LinkInbox('review-create-race', 'race-op-a') end)
local okRaceA, phaseRaceA = coroutine.resume(threadA)
assert(okRaceA and phaseRaceA == 'winner-before-set')
raceB = storage:LinkInbox('review-create-race', 'race-op-b')
assert(not raceB.ok)
assert(setCalls == 1 and store['inbox:review-create-race'] == nil)
local okRaceA2, errRaceA = coroutine.resume(threadA)
assert(okRaceA2, tostring(errRaceA))
assert(raceA.ok, raceA.code)
setHook = nil
local raceBRetry = storage:LinkInbox('review-create-race', 'race-op-b')
assert(raceBRetry.ok, raceBRetry.code)
local raceIds = inboxIds('review-create-race')
assert(#raceIds == 2 and contains(raceIds, 'race-op-a') and contains(raceIds, 'race-op-b'))
assert(setCalls == 1)

-- A contender may have read missing before the winner exists and then stall just
-- before Increase. Keeping the successful election marker prevents it becoming a
-- second winner after the first link has already committed.
resetStore()
local delayIncrease = true
increaseHook = function(key, delta)
  if delayIncrease then
    delayIncrease = false
    coroutine.yield('loser-before-increase')
  end
  return false, 0, 0
end
local staleB = nil
local staleThread = coroutine.create(function() staleB = storage:LinkInbox('review-stale-reader', 'stale-op-b') end)
local okStale1, phaseStale = coroutine.resume(staleThread)
assert(okStale1 and phaseStale == 'loser-before-increase')
local staleA = storage:LinkInbox('review-stale-reader', 'stale-op-a')
assert(staleA.ok, staleA.code)
assert(initializer[storage:InboxInitializerKey('review-stale-reader')] == 1)
local okStale2, errStale = coroutine.resume(staleThread)
assert(okStale2, tostring(errStale))
assert(staleB.ok, staleB.code)
local staleIds = inboxIds('review-stale-reader')
assert(#staleIds == 2 and contains(staleIds, 'stale-op-a') and contains(staleIds, 'stale-op-b'))
assert(setCalls == 1)

-- The fixed inbox retains both durable READY jobs, so the authored login recovery
-- and ApplyReserved path completes both without a second recovery pass.
local function readyJob(id)
  return {kind='DE_OPERATOR_OPERATION', schemaVersion=1, id=id, action='RECLAIM_ASSETS', state='READY',
    actorUserId='actor-user', actorProfileCode='review-actor', targetProfileCode='review-stale-reader',
    plan={operationId=id, resetEpoch=0, assets={}, changes={}}, auditState='INTENT_COMMITTED', revision=1}
end
store['op:stale-op-a'] = _HttpService:JSONEncode(readyJob('stale-op-a'))
store['op:stale-op-b'] = _HttpService:JSONEncode(readyJob('stale-op-b'))
local recoverySave = {Closing=false, WriteInProgress=false, OperationInProgress=false}
local recoveryManager = {RequestReady=false}
local recoveryOwner = {PlayerComponent={ProfileCode='review-stale-reader'}, GetComponent=function(_, name)
  if name == 'script.PlayerSaveCoordinatorComponent' then return recoverySave end
  if name == 'script.PlayerDBManagerComponent' then return recoveryManager end
  if name == 'script.PlayerCoreDataComponent' then return {GetData=function() return {resetEpoch=0} end} end
  if name == 'script.PlayerResourceComponent' then return {CreateWorkingCopy=function() return {gold=1} end, RestorePayload=function() end} end
  if name == 'script.PlayerInventoryComponent' then return {CreateWorkingCopy=function() return {items={}} end, RestorePayload=function() end} end
  return nil
end}
evaluated = 0
_OperatorOperationRecoveryLogic:OnAccountLogin(recoveryOwner)
assert(evaluated == 2)
assert(storage:Read('op:stale-op-a').data.state == 'COMPLETED')
assert(storage:Read('op:stale-op-b').data.state == 'COMPLETED')
assert(#inboxIds('review-stale-reader') == 0)
''')
print('PASS')
