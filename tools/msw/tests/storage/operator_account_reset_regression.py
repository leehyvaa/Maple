"""Operator account reset: scope resolution, per-scope transforms, shared market purge,
preview/commit gating, and the login-hook fences.

Native storage, audit, auth, clock, and entity IO are in-memory ports.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness

h = create_harness()
h.load_class('MasterDataValueLogic', {'CopyValue', 'CopyJsonSafe'})
h.load_class('OperatorAccountFieldCatalogLogic')
h.load_class('OperatorOperationStorageLogic')
h.load_class('OperatorAccountResetScopeLogic')
h.load_class('PlayerResourceMarketDomainLogic', {'PendingBids'})
h.load_class('OperatorAccountResetLogic', {'Preview', 'Commit', 'Cancel', 'OnAccountLogin', 'BuildImpact', 'NotifyOtherInstances',
    'PurgeMarket','PurgeMailQueue','RetireDiamondRoster'})
h.load_class('OperatorAccountResetPreparationLogic')
h.load_class('OperatorOperationRecoveryLogic', {'OnAccountLogin'})
h.lua.execute(r'''
local function contains(list, value)
  for _, item in ipairs(list or {}) do if item == value then return true end end
  return false
end
local function same(list, expected)
  if #list ~= #expected then return false end
  for index, value in ipairs(expected) do if list[index] ~= value then return false end end
  return true
end

-- In-memory ports -------------------------------------------------------------
store = {}
audits = {}
receipts = {}
initializer = {}
now = 1000000
flags = {OPERATOR_ACCOUNT_RESET_ENABLED=true, OPERATOR_RESERVED_ACTION_ENABLED=true}
capabilities = {ACCOUNT_RESET=true, ACCOUNT_READ=true}
transportEnabled = false
refunds = {}
_UtcSchedulePolicyLogic = {NowUtcMs=function() return now end}
_OperatorFeatureGateSupportLogic = {IsEnabled=function(_, key) return flags[key] == true end}
authFailure, flagVerified = '', true
_OperationalFlagLogic = {LastVerifiedAt=1, IsSnapshotVerified=function() return flagVerified end}
_OperatorAuthorizationLogic = {HasCapability=function(_, _, capability) return capabilities[capability] == true end}
_OperatorAuthorizationLogic.ResolveCapability=function(_, _, capability)
  if authFailure == 'ALL' or authFailure == capability then return {ok=false,code='OPERATOR_AUTH_UNAVAILABLE'} end
  return {ok=capabilities[capability] == true,code='FORBIDDEN'}
end
_OperatorAuthorizationLogic.CapabilitiesForEntry=function(_,entry)return entry.capabilities end
_OperatorRosterStorageLogic={Resolve=function()return {ok=true,entry={capabilities=capabilities}}end}
_OperatorAccountFieldCatalogLogic.FeatureOn = function() return true end
_OperatorActorIdentitySupportLogic = {ResolveActor=function() return {ok=true, profileCode='ops-actor', displayName='ops'} end}
_OperatorInspectionPolicyLogic = {IsProfileCode=function(_, code) return type(code) == 'string' and string.match(code, '^[%w]+$') ~= nil and #code >= 4 end}
_OperatorPlayerDirectoryLogic = {ObservedUserId=function() return '' end}
_SharedStoragePolicyCatalogLogic = {WaitBeforeCasRetry=function() end}
_UserService = {UserEntities={Values={}}, GetUserByProfileCode=function() return nil end, GetUserEntityByUserId=function() return nil end}
_LiveOpsTransportStorageLogic = {Configuration=function() return {enabled=transportEnabled} end}
_TransferMarketStorageLogic = {LoadState=function() return {ok=false, code='MARKET_STORAGE_MISSING'} end}
_TransferMarketLogic = {AddRefund=function(_, state, profile, listingId, amount)
  state.refunds = state.refunds or {}
  state.refunds[profile] = state.refunds[profile] or {}
  table.insert(state.refunds[profile], {listingId=listingId, amount=amount})
  table.insert(refunds, profile .. ':' .. listingId .. ':' .. tostring(amount))
end}
_DimensionCrystalSplitLogic = {Total=function(_, r) return (r.dimensionCrystal or 0) end, Paid=function(_, r) return r.paidDimensionCrystal or 0 end}
_ExpeditionProgressionDomainLogic = {Project=function() return {level=7} end}
_PersonalMailQueueStorageLogic = {LoadState=function() return {ok=true, data={deliveries={}}} end}
DataStorageKeyInfo = function(key, version, tag) return {Key=key, Tag=tag} end
_SharedStorageLogic = {
  Get=function(_, name, key) return {ok=true, value=store[key] or '', stale=false} end,
  CompareAndSwap=function(_, name, key, expected, raw)
    if (store[key] or '') ~= expected then return {ok=false, conflict=true} end
    store[key] = raw
    return {ok=true}
  end
}
_DataStorageService = {
  GetGlobalDataStorage=function()
    return {SetByInfoAndWait=function(_, info, raw) store[info.Key] = raw return 0 end}
  end,
  GetSortableDataStorage=function()
    return {
      IncreaseAndWait=function(_, key, delta) initializer[key] = (initializer[key] or 0) + delta return 0, initializer[key] end,
      SetAndWait=function(_, key, value) initializer[key] = value return 0 end
    }
  end
}
_OperatorAccountAuditStorageLogic = {
  EventKey=function(_, op, phase, suffix) return phase .. ':' .. op .. ':' .. suffix end,
  ReadKey=function(_, actor, key) return {ok=true, missing=audits[key]==nil, value=audits[key] or ''} end,
  Append=function(_, actor, key, record) audits[key] = _HttpService:JSONEncode(record) return {ok=true} end
}
_OperatorOperationReceiptLogic = {
  Key=function(_, id, kind) return kind .. ':' .. id end,
  Read=function(_, profile, key)
    local raw = receipts[profile .. ':' .. key]
    return {ok=true, missing=raw == nil, value=raw or ''}
  end
}
domains = {
  PlayerCore={status='READABLE', data={resetEpoch=2, expeditionName='Tester', publicOwnerId='pub-1',
    paidCrystalLedger={receiptCount=0, benefitEpoch=0, firstPurchaseClaims={}}}},
  Resources={status='READABLE', data={gold=500, tutorialState={stepId='S3'}}},
}
accountReads = 0
_OperatorAccountReadAdapterLogic = {ReadResetDomainKeys=function(_, code, keys)
  accountReads = accountReads + 1
  lastReadKeys = keys
  if code == 'missing1' then return {ok=false, code='ACCOUNT_NOT_FOUND'} end
  if code == 'unverified1' then return {ok=false, code='TARGET_NOT_VERIFIED', domains={PlayerCore={status='MISSING'}}} end
  return {ok=true, domains=domains}
end}

local scope = _OperatorAccountResetScopeLogic
local reset = _OperatorAccountResetLogic

-- 1. Scope resolution: dependencies are added and reported, never dropped ------
local only = scope:Resolve({'TUTORIAL'})
assert(only.ok and same(only.scopes, {'TUTORIAL'}) and #only.added == 0 and only.all == false)
local roster = scope:Resolve({'ROSTER'})
assert(roster.ok and same(roster.scopes, {'ROSTER', 'FACILITY', 'RUNS'}), table.concat(roster.scopes, ','))
assert(contains(roster.added, 'RUNS') and contains(roster.added, 'FACILITY'))
local all = scope:Resolve({'ALL'})
assert(all.ok and all.all == true and #all.scopes == 12)
assert(scope:Resolve({'TUTORIAL', 'NOPE'}).code == 'RESET_SCOPE_INVALID')
assert(scope:Resolve({}).code == 'RESET_SCOPE_EMPTY')
-- A tutorial-only reset touches only PlayerCore (fence) and Resources.
assert(same(scope:DomainKeys({'TUTORIAL'}), {'PlayerCore', 'Resources'}))

-- 2. Core: epoch always advances, profile and purchase are opt-in ------------------
local core = {resetEpoch=2, dataVersion=5, expeditionName='Tester', emblemId='e1', ownedEmblemIds={'e1'},
  paidCrystalLedger={receiptCount=3, benefitEpoch=1, firstPurchaseClaims={a=true}}, profileCode='P1'}
local tutorialCore = scope:ApplyCore(core, {'TUTORIAL'})
assert(tutorialCore.resetEpoch == 3 and tutorialCore.expeditionName == 'Tester' and tutorialCore.paidCrystalLedger.benefitEpoch == 1)
local profileCore = scope:ApplyCore(core, {'PROFILE', 'PURCHASE'})
assert(profileCore.expeditionName == nil and profileCore.ownedEmblemIds == nil)
assert(profileCore.paidCrystalLedger.benefitEpoch == 2 and profileCore.paidCrystalLedger.receiptCount == 3)
assert(core.resetEpoch == 2 and core.expeditionName == 'Tester', 'source must not be mutated')

-- 3. Resources: tutorial-only keeps assets and does not re-grant the tutorial reward --
local oldResources = {gold=900, wallet={TOKEN=4}, dimensionCrystal=50, paidDimensionCrystal=10, dataVersion=3,
  tutorialState={stepId='DONE', completed=true, grantGeneration=2, rewardGranted=true}, appliedOps={op1=true}, settings={bgm=0.4}}
local freshResources = {gold=100, wallet={}, energy={current=5}, progressionPity={}, tutorialState={stepId='S1', completed=false, grantGeneration=1}}
local tutorialOnly = scope:ApplyResources(oldResources, freshResources, {'TUTORIAL'})
assert(tutorialOnly.gold == 900 and tutorialOnly.wallet.TOKEN == 4 and tutorialOnly.paidDimensionCrystal == 10)
assert(tutorialOnly.tutorialState.stepId == 'S1' and tutorialOnly.tutorialState.completed == false)
assert(tutorialOnly.tutorialState.grantGeneration == 3 and tutorialOnly.tutorialState.rewardGranted == true)
assert(tutorialOnly.introPending == true and tutorialOnly.appliedOps.op1 == true and tutorialOnly.settings.bgm == 0.4)
local assetsToo = scope:ApplyResources(oldResources, freshResources, {'TUTORIAL', 'CURRENCY', 'INVENTORY'})
assert(assetsToo.gold == 100 and assetsToo.paidDimensionCrystal == nil and assetsToo.tutorialState.rewardGranted == false)
assert(assetsToo.appliedOps.op1 == true, 'duplicate-grant receipts survive a currency reset')
-- The first-expedition claim reopens only when every asset it paid was reset: the stone becomes a learned
-- skill and the instant ticket a recruit, so ROSTER is required alongside PROGRESS, CURRENCY and INVENTORY.
local claimed = {gold=900, dataVersion=3, rewardClaims={FIRST_NORMAL_ESCAPE=true, firstNormalEscapeSkillId='stone-a', OTHER=true},
  objectiveEligibility={FIRST_NORMAL_ESCAPE=true}}
local withoutRoster = scope:ApplyResources(claimed, freshResources, {'PROGRESS', 'CURRENCY', 'INVENTORY', 'RUNS'})
assert(withoutRoster.rewardClaims.FIRST_NORMAL_ESCAPE == true and withoutRoster.objectiveEligibility.FIRST_NORMAL_ESCAPE == true,
  'a reset that kept the roster reopened the first-expedition reward')
local allAssets = scope:ApplyResources(claimed, freshResources, {'PROGRESS', 'CURRENCY', 'INVENTORY', 'ROSTER', 'RUNS', 'FACILITY'})
assert(allAssets.rewardClaims.FIRST_NORMAL_ESCAPE == nil and allAssets.rewardClaims.firstNormalEscapeSkillId == nil)
assert(allAssets.rewardClaims.OTHER == true and allAssets.objectiveEligibility.FIRST_NORMAL_ESCAPE == nil)
assert(claimed.rewardClaims.FIRST_NORMAL_ESCAPE == true, 'source must not be mutated')
-- 2026-10-18: PROGRESS also clears dungeon boss clears (unlock chain + auto gate); other scopes keep them.
local cleared = {gold=900, dataVersion=3, dungeonProgress={schemaVersion=1, bossClears={schemaVersion=1, DUN_LOW_FOREST={atUtcMs=1}}}}
local progressReset = scope:ApplyResources(cleared, freshResources, {'PROGRESS'})
assert(progressReset.dungeonProgress.bossClears.DUN_LOW_FOREST == nil and progressReset.gold == 900, 'PROGRESS must clear boss clears only')
assert(cleared.dungeonProgress.bossClears.DUN_LOW_FOREST ~= nil, 'source must not be mutated')
local tutorialKeeps = scope:ApplyResources(cleared, freshResources, {'TUTORIAL', 'CURRENCY'})
assert(tutorialKeeps.dungeonProgress.bossClears.DUN_LOW_FOREST ~= nil, 'non-progress scopes keep boss clears')
local progressKeys = scope:DomainKeys({'PROGRESS'})
local hasResources = false
for _, key in ipairs(progressKeys) do if key == 'Resources' then hasResources = true end end
assert(hasResources, 'PROGRESS reset must stage Resources')

-- 4. Inventory: roster-only keeps items, adds starter gear, clears equips -------------
local oldInventory = {items={old1={itemId='sword'}}, equippedByCharacter={c9={weapon='old1'}}, appliedOps={g1=true}, dataVersion=4}
local freshInventory = {items={starter1={itemId='stick'}}, equippedByCharacter={c1={weapon='starter1'}}, appliedOps={}}
local rosterInventory = scope:ApplyInventory(oldInventory, freshInventory, {'ROSTER', 'FACILITY', 'RUNS'})
assert(rosterInventory.items.old1 ~= nil and rosterInventory.items.starter1 ~= nil)
assert(rosterInventory.equippedByCharacter.c9 == nil and rosterInventory.equippedByCharacter.c1.weapon == 'starter1')
local freshItems = scope:ApplyInventory(oldInventory, freshInventory, {'INVENTORY', 'RUNS'})
assert(freshItems.items.old1 == nil and freshItems.appliedOps.g1 == true)

-- 5. PendingJobs: facility-only resets the lifecycle, keeps jobs and settlement guards --
local oldPending = {jobs={j1={}}, lifecycle={facilities={scout=4}}, appliedOps={s1=true}, marketReleaseOutbox={m1={}}}
local freshPending = {jobs={}, lifecycle={facilities={scout=1}}, marketReleaseOutbox={}}
local facility = scope:ApplyPendingJobs(oldPending, freshPending, {'FACILITY'})
assert(facility.lifecycle.facilities.scout == 1 and facility.jobs.j1 ~= nil and facility.appliedOps.s1 == true)
assert(facility.marketReleaseOutbox.m1 ~= nil)

-- 6. Market purge: other players are made whole ------------------------------------
local market = {version=10, listings={
  L1={state='BIDDING', sellerProfileCode='TARGET', currentBid=300, currentBidderProfileCode='OTHER', character={id='c'}, version=1},
  L2={state='BIDDING', sellerProfileCode='SELLER', currentBid=200, currentBidderProfileCode='TARGET', version=4},
  L3={state='SOLD', sellerProfileCode='TARGET', currentBid=50, currentBidderProfileCode='OTHER2', version=2},
}, refunds={TARGET={{listingId='old', amount=7}}}, acquisitions={TARGET={{listingId='L9'}}}, mails={TARGET={{id='m'}}}}
local footprint = scope:MarketFootprint(market, 'TARGET')
assert(footprint.listings == 1 and footprint.bids == 1 and footprint.refunds == 1 and footprint.acquisitions == 1)
refunds = {}
local purged = scope:PurgeMarket(market, 'TARGET', {'MARKET'}, now)
assert(purged.changed and purged.removedListings == 1 and purged.voidedBids == 1 and purged.refundedBidders == 1)
assert(market.listings.L1.state == 'DELETED' and market.listings.L1.character == nil and market.listings.L1.deletedReason == 'OPERATOR_ACCOUNT_RESET')
assert(market.listings.L2.state == 'LISTED' and market.listings.L2.currentBid == 0 and market.listings.L2.currentBidderProfileCode == '')
assert(market.listings.L3.state == 'SOLD', 'settled sales are history, not open work')
assert(contains(refunds, 'OTHER:L1:300') and contains(refunds, 'TARGET:L2:200'))
assert(market.mails.TARGET == nil and market.acquisitions.TARGET ~= nil and market.version == 11)
local currencyMarket = {version=1, listings={
  L2={state='LISTED', sellerProfileCode='SELLER', currentBid=200, currentBidderProfileCode='TARGET', version=1}},
  refunds={TARGET={{listingId='old', amount=7}}}, acquisitions={TARGET={{listingId='L9'}}}}
refunds = {}
scope:PurgeMarket(currencyMarket, 'TARGET', {'MARKET', 'CURRENCY', 'ROSTER'}, now)
assert(#refunds == 0, 'a reset currency gets no bid refund')
assert(currencyMarket.refunds.TARGET == nil and currencyMarket.acquisitions.TARGET == nil)

-- 7. Preview / commit gating ---------------------------------------------------------
local request = {targetProfileCode='TARGET1', scopes={'TUTORIAL'}, reason='retest from tutorial', caseId=''}
flagVerified = false
assert(reset:Preview('actor-user', request).code == 'OPERATOR_AUTH_UNAVAILABLE')
flagVerified = true
authFailure = 'ALL'
assert(reset:Preview('actor-user', request).code == 'OPERATOR_AUTH_UNAVAILABLE', 'roster I/O is not revoked access')
authFailure = ''
flags.OPERATOR_ACCOUNT_RESET_ENABLED = false
assert(reset:Preview('actor-user', request).code == 'FEATURE_DISABLED')
flags.OPERATOR_ACCOUNT_RESET_ENABLED = true
capabilities.ACCOUNT_RESET = nil
assert(reset:Preview('actor-user', request).code == 'OPERATOR_FORBIDDEN', 'PLAYER_OPS-level access cannot reset')
capabilities.ACCOUNT_RESET = true
assert(reset:Preview('actor-user', {targetProfileCode='TARGET1', scopes={'TUTORIAL'}, reason='x'}).code == 'RESET_REASON_TOO_SHORT')
assert(reset:Preview('actor-user', {targetProfileCode='TARGET1', scopes={}, reason='retest'}).code == 'RESET_SCOPE_EMPTY')
Environment.IsPublishedPlay = function() return true end
assert(reset:Preview('actor-user', request).code == 'BACKUP_TRANSPORT_DISABLED', 'published reset needs the collector backup')
Environment.IsPublishedPlay = function() return false end
assert(reset:Preview('actor-user', request).code == 'BACKUP_TRANSPORT_DISABLED', 'Maker also needs a verified backup')
transportEnabled = true
authFailure = 'ACCOUNT_READ'
assert(reset:Preview('actor-user', request).code == 'OPERATOR_AUTH_UNAVAILABLE', 'post-read authority failure stays unknown')
authFailure = ''
capabilities.ACCOUNT_READ = false
assert(reset:Preview('actor-user', request).code == 'OPERATOR_FORBIDDEN', 'confirmed denial still fails closed')
capabilities.ACCOUNT_READ = true
assert(reset:Preview('actor-user', {targetProfileCode='unverified1', scopes={'ALL'}, reason='full reset'}).code == 'RESET_ACCOUNT_NOT_VERIFIED',
  'account preview failure must not be reported as a missing operation')
local preview = reset:Preview('actor-user', request)
assert(preview.ok, preview.code)
assert(same(lastReadKeys, {'PlayerCore','Resources'}), 'tutorial review must not decode roster/history/inventory')
assert(preview.backupMode == 'COLLECTOR' and preview.highRisk == false and same(preview.scopes, {'TUTORIAL'}))
assert(preview.impact.tutorial.stepId == 'S3' and preview.impact.currency == nil)
assert(next(store) == nil, 'preview writes nothing')

local mismatch = reset:Commit('actor-user', {previewId=preview.previewId, clientActionId='reset-commit-0001', confirmProfileCode='TARGET2'})
assert(mismatch.code == 'RESET_CONFIRM_MISMATCH' and next(store) == nil)
assert(reset:Commit('other-user', {previewId=preview.previewId, clientActionId='reset-commit-0002', confirmProfileCode='TARGET1'}).code == 'PREVIEW_STALE')
assert(reset:Commit('actor-user', {previewId=preview.previewId, clientActionId='bad:id', confirmProfileCode='TARGET1'}).code == 'ARGUMENT_INVALID')
local committed = reset:Commit('actor-user', {previewId=preview.previewId, clientActionId='reset-commit-0003', confirmProfileCode=' TARGET1 '})
assert(committed.ok and committed.code == 'BACKUP_PENDING' and committed.delivery == 'NEXT_LOGIN', committed.code)
local job = _OperatorOperationStorageLogic:Read('op:' .. committed.operationId)
assert(job.ok and job.data.action == 'RESET_ACCOUNT' and job.data.state == 'BACKUP_PENDING' and job.data.plan.resetEpoch == 2)
-- The same client action id replays the bound operation instead of creating a second job.
local replay = reset:Commit('actor-user', {previewId=preview.previewId, clientActionId='reset-commit-0003', confirmProfileCode='TARGET1'})
assert(replay.operationId == committed.operationId, tostring(replay.code))
-- A second reset for the same target is refused while the first waits.
local beforePendingRead = accountReads
local second = reset:Preview('actor-user', request)
assert(second.code == 'RESET_ALREADY_PENDING' and second.operationId == committed.operationId)
assert(accountReads == beforePendingRead, 'pending work must bypass the full account read')

-- 8. High-risk plans need the extra acknowledgement ----------------------------------
local risky = reset:Preview('actor-user', {targetProfileCode='TARGET9', scopes={'ALL'}, reason='full reset'})
assert(risky.ok and risky.highRisk == true)
assert(reset:Commit('actor-user', {previewId=risky.previewId, clientActionId='reset-commit-0004', confirmProfileCode='TARGET9'}).code == 'RESET_RISK_NOT_ACKNOWLEDGED')

-- 9. Login: the reserved-action recovery leaves reset jobs to the reset hook ---------
local save = {_T={}, Closing=false, WriteInProgress=false, OperationInProgress=false}
local manager = {_T={}, RequestReady=false}
local currentEpoch = 5
local owner = {PlayerComponent={ProfileCode='TARGET1', UserId='target-user'}, GetComponent=function(_, name)
  if name == 'script.PlayerSaveCoordinatorComponent' then return save end
  if name == 'script.PlayerDBManagerComponent' then return manager end
  if name == 'script.PlayerCoreDataComponent' then return {GetData=function() return {resetEpoch=currentEpoch} end} end
  if name == 'script.PlayerResourceComponent' then return {GetData=function() return {financialOps={schemaVersion=1}} end} end
  return nil
end}
applyReservedCalls = 0
_OperatorOperationLogic = {ApplyReserved=function() applyReservedCalls = applyReservedCalls + 1 end}
_OperatorOperationRecoveryLogic:OnAccountLogin(owner)
assert(applyReservedCalls == 0 and _OperatorOperationStorageLogic:Read('op:' .. committed.operationId).data.state == 'BACKUP_PENDING')

-- 10. Login: a reset planned before another epoch change is fenced and unlinked -------
reset:OnAccountLogin(owner)
local fenced = _OperatorOperationStorageLogic:Read('op:' .. committed.operationId).data
assert(fenced.state == 'REVIEW_REQUIRED' and fenced.lastError == 'TARGET_RESET_EPOCH_CHANGED', fenced.state)
assert(save.OperationInProgress == false)
reset:OnAccountLogin(owner)
local inbox = _OperatorOperationStorageLogic:Read(_OperatorOperationStorageLogic:InboxKey('TARGET1'))
assert(inbox.missing or not contains(inbox.data.operationIds, committed.operationId), 'fenced reset is unlinked')

-- 11. Cancel only before execution ---------------------------------------------------
local again = reset:Preview('actor-user', request)
assert(again.ok, again.code)
local queued = reset:Commit('actor-user', {previewId=again.previewId, clientActionId='reset-commit-0005', confirmProfileCode='TARGET1'})
assert(queued.ok, queued.code)
local canceled = reset:Cancel('actor-user', queued.operationId, 'not needed')
assert(canceled.ok and canceled.code == 'CANCELED')
assert(_OperatorOperationStorageLogic:Read('op:' .. queued.operationId).data.state == 'CANCELED')
assert(reset:Cancel('actor-user', fenced.id, 'late').code == 'OPERATION_OUTCOME_UNKNOWN')

-- 12. A published login without the collector parks the job; nothing is applied -------
local parkedPreview = reset:Preview('actor-user', request)
local parked = reset:Commit('actor-user', {previewId=parkedPreview.previewId, clientActionId='reset-commit-0006', confirmProfileCode='TARGET1'})
assert(parked.ok, parked.code)
currentEpoch = 2
Environment.IsPublishedPlay = function() return true end
transportEnabled = false
reset:OnAccountLogin(owner)
Environment.IsPublishedPlay = function() return false end
local waiting = _OperatorOperationStorageLogic:Read('op:' .. parked.operationId).data
assert(waiting.state == 'BACKUP_FAILED' and waiting.lastError == 'BACKUP_TRANSPORT_DISABLED', waiting.state .. ':' .. tostring(waiting.lastError))

-- 13. A bound job whose first inbox link failed is re-linked by the same action, not duplicated --
transportEnabled = true
local linkRequest = {targetProfileCode='TARGET8', scopes={'TUTORIAL'}, reason='restore link after storage failure', caseId=''}
local linkPreview = reset:Preview('actor-user', linkRequest)
assert(linkPreview.ok, linkPreview.code)
local linkAction = {previewId=linkPreview.previewId, clientActionId='reset-link-retry-0001', confirmProfileCode='TARGET8'}
local originalLinkInbox = _OperatorOperationStorageLogic.LinkInbox
local linkAttempts = 0
_OperatorOperationStorageLogic.LinkInbox = function(_, profile, operationId)
  linkAttempts = linkAttempts + 1
  if linkAttempts == 1 then return {ok=false, code='STORAGE_CONFLICT'} end
  return originalLinkInbox(_OperatorOperationStorageLogic, profile, operationId)
end
local unlinked = reset:Commit('actor-user', linkAction)
assert(not unlinked.ok and unlinked.code == 'INBOX_LINK_PENDING')
local unlinkedJob = _OperatorOperationStorageLogic:Read(_OperatorOperationStorageLogic:JobKey(unlinked.operationId))
assert(unlinkedJob.ok and not unlinkedJob.missing and unlinkedJob.data.state == 'BACKUP_PENDING')
local relinked = reset:Commit('actor-user', linkAction)
assert(relinked.ok and relinked.operationId == unlinked.operationId and linkAttempts == 2)
local linkedInbox = _OperatorOperationStorageLogic:Read(_OperatorOperationStorageLogic:InboxKey('TARGET8'))
assert(linkedInbox.ok and contains(linkedInbox.data.operationIds, unlinked.operationId))
local discovered = ''
local normalExecute = reset.Execute
reset.Execute = function(_, target, job) discovered = job.id return {ok=true} end
local linkSave = {_T={}, Closing=false, WriteInProgress=false, OperationInProgress=false}
local linkManager = {_T={},RequestReady=false}
local linkOwner = {PlayerComponent={ProfileCode='TARGET8', UserId='target-user-8'}, GetComponent=function(_, name)
  if name == 'script.PlayerSaveCoordinatorComponent' then return linkSave end
  if name == 'script.PlayerDBManagerComponent' then return linkManager end
  return nil
end}
reset:OnAccountLogin(linkOwner)
assert(discovered == unlinked.operationId and linkSave.OperationInProgress == false,
  'target login must discover the original BACKUP_PENDING job')
reset.Execute = normalExecute
_OperatorOperationStorageLogic.LinkInbox = originalLinkInbox

-- 14. Selected shared reads must be known current before the account backup ACK --
transportEnabled = true
local backupJob = {id='reset-backup-1', action='RESET_ACCOUNT', targetProfileCode='TARGET1', actorProfileCode='ops-actor', actorUserId='actor-user',
  plan={scopes={'MARKET'}, resetEpoch=2}, shared={userId='target-user', publicOwnerId='pub-1', diamondVersion=0},
  backup={id='initial-backup', mode='COLLECTOR'}}
_PersistenceDomainRegistryLogic = {GetDescriptors=function() return {{key='PlayerCore', componentType='script.PlayerCoreDataComponent'}} end}
local backupDocs = {}
local allowArchive = true
_LiveOpsTransportStorageLogic.Request = function(_, route, document)
  assert(route == 'ingest')
  table.insert(backupDocs, _MasterDataValueLogic:CopyValue(document))
  return allowArchive and {ok=true, ackId=document.backupId} or {ok=false, code='ARCHIVE_DEFERRED'}
end
_TransferMarketStorageLogic.LoadState = function() return {ok=false, code='MARKET_STORAGE_LOAD_FAILED'} end
assert(reset:Backup(owner, backupJob).code == 'MARKET_STORAGE_LOAD_FAILED' and #backupDocs == 0)
local originalTransition = _OperatorOperationStorageLogic.Transition
local originalApplyAccount = reset.ApplyAccount
local accountSaves = 0
backupJob.state = 'WAITING_TARGET'
backupJob.revision = 1
_OperatorOperationStorageLogic.Transition = function() return {ok=true, raw='reserved'} end
reset.ApplyAccount = function() accountSaves = accountSaves + 1 return {ok=true} end
assert(reset:Execute(owner, backupJob, 'job-raw').code == 'MARKET_STORAGE_LOAD_FAILED' and accountSaves == 0)
reset.ApplyAccount = originalApplyAccount
_OperatorOperationStorageLogic.Transition = originalTransition
_TransferMarketStorageLogic.LoadState = function() return {ok=false, code='MARKET_STORAGE_MISSING'} end
assert(reset:Backup(owner, backupJob).ok and #backupDocs == 1, 'verified empty market can be archived')
local marketState = {version=1, listings={L1={state='LISTED', sellerProfileCode='TARGET1', character={id='c1'}, version=1}},
  refunds={}, acquisitions={}, mails={TARGET1={{id='market-mail-1'}}}}
_TransferMarketStorageLogic.LoadState = function() return {ok=true, state=marketState, token='market-token'} end
local full = reset:Backup(owner, backupJob)
assert(full.ok and backupDocs[#backupDocs].shared.market.mails[1].id == 'market-mail-1', 'market mails are reset targets')
local normalRequest = _LiveOpsTransportStorageLogic.Request
local normalTransition = _OperatorOperationStorageLogic.Transition
local normalApplyAccount = reset.ApplyAccount
local accountApplyCalls = 0
local resetTransitions = 0
reset.ApplyAccount = function() accountApplyCalls = accountApplyCalls + 1 return {ok=true} end
_OperatorOperationStorageLogic.Transition = function(_, key, raw, job)
  resetTransitions = resetTransitions + 1
  return {ok=true, raw='reset-transition-' .. tostring(resetTransitions)}
end
local function rejectedAckJob(id)
  return {id=id, action='RESET_ACCOUNT', targetProfileCode='TARGET1', actorProfileCode='ops-actor', actorUserId='actor-user',
    state='WAITING_TARGET', revision=1, plan={scopes={'MARKET'}, resetEpoch=2}}
end
_LiveOpsTransportStorageLogic.Request = function() return {ok=false, code='ARCHIVE_DEFERRED'} end
local failedAck = rejectedAckJob('reset-collector-failure')
assert(reset:Execute(owner, failedAck, 'job-raw').code == 'BACKUP_DEFERRED')
assert(accountApplyCalls == 0 and resetTransitions == 2 and failedAck.state == 'WAITING_TARGET',
  'collector failure cannot reach the account write')
_LiveOpsTransportStorageLogic.Request = function() return {ok=true, ackId='wrong-backup-id'} end
local wrongAck = rejectedAckJob('reset-wrong-ack')
assert(reset:Execute(owner, wrongAck, 'job-raw').code == 'BACKUP_DEFERRED')
assert(accountApplyCalls == 0 and resetTransitions == 4 and wrongAck.state == 'WAITING_TARGET',
  'wrong backup ack cannot reach the account write')
_LiveOpsTransportStorageLogic.Request = normalRequest
_OperatorOperationStorageLogic.Transition = normalTransition
reset.ApplyAccount = normalApplyAccount
backupJob.plan.scopes = {'MAIL'}
_PersonalMailQueueStorageLogic.LoadState = function() return {ok=true, stale=true, data={deliveries={{id='old'}}}} end
local beforeStale = #backupDocs
assert(reset:Backup(owner, backupJob).code == 'PERSONAL_MAIL_STALE' and #backupDocs == beforeStale)

-- 14. Every fresh market CAS attempt archives the exact rows, including arrivals after a conflict --
backupJob.plan.scopes = {'MARKET'}
_TransferMarketLogic.NormalizeState = function(_, state) return state end
local marketCas = 0
_TransferMarketStorageLogic.CompareAndSwapRecovery = function(_, token, state)
  marketCas = marketCas + 1
  if marketCas == 1 then
    marketState.listings.L2 = {state='LISTED', sellerProfileCode='TARGET1', character={id='c2'}, version=1}
    return {ok=false, conflict=true}
  end
  assert(state.listings.L1.state == 'DELETED' and state.listings.L2.state == 'DELETED')
  marketState = state
  return {ok=true}
end
allowArchive = false
local beforeRejected = marketCas
assert(reset:PurgeMarket(backupJob, 'TARGET1', {'MARKET'}) == 'BACKUP_DEFERRED' and marketCas == beforeRejected)
allowArchive = true
local startDocs = #backupDocs
assert(reset:PurgeMarket(backupJob, 'TARGET1', {'MARKET'}) == 'OK' and marketCas == 2)
assert(backupDocs[startDocs + 1].shared.market.listings.L2 == nil)
assert(backupDocs[startDocs + 2].shared.market.listings.L2.character.id == 'c2', 'conflict arrival archived before second CAS')

-- 15. Queue conflict follows the same archive-before-CAS rule --
local queueData = {revision=1, deliveries={{id='q1'}}}
_PersonalMailQueueStorageLogic.LoadState = function() return {ok=true, stale=false, raw='queue-raw', key='target-user', data=queueData} end
_PersonalMailQueueStorageLogic.EncodeState = function() return 'encoded-empty-queue' end
local queueCas = 0
_SharedStorageLogic.CompareAndSwap = function(_, storageName, key, expected, raw)
  queueCas = queueCas + 1
  if queueCas == 1 then table.insert(queueData.deliveries, {id='q2'}) return {ok=false, retryable=true,conflict=true} end
  return {ok=true}
end
allowArchive = false
assert(reset:PurgeMailQueue(backupJob, 'target-user') == 'BACKUP_DEFERRED' and queueCas == 0)
allowArchive = true
startDocs = #backupDocs
assert(reset:PurgeMailQueue(backupJob, 'target-user') == 'OK' and queueCas == 2)
assert(#backupDocs[startDocs + 1].shared.mailQueue == 1 and #backupDocs[startDocs + 2].shared.mailQueue == 2)

-- 16. An account receipt proves its backup; a failed durable job transition cannot report COMPLETE --
backupJob.plan.scopes = {'TUTORIAL'}
backupJob.shared = {}
local receiptRaw = _HttpService:JSONEncode({kind='DE_OPERATOR_RECEIPT', operationId=backupJob.id,
  effectKind=reset.EffectKind, ownerProfileCode='TARGET1', actorProfileCode='ops-actor', backupId='initial-backup',
  backupMode='COLLECTOR', resetEpoch=3})
local transition = _OperatorOperationStorageLogic.Transition
_OperatorOperationStorageLogic.Transition = function() return {ok=false, code='STORAGE_CONFLICT'} end
assert(reset:Finish(nil, backupJob, 'job-raw', receiptRaw).code == 'STORAGE_CONFLICT')
_OperatorOperationStorageLogic.Transition = function() return {ok=true, raw='new-job-raw'} end
assert(reset:Finish(nil, backupJob, 'job-raw', receiptRaw).ok)
backupJob.plan.scopes = {'MARKET'}
backupJob.shared = {}
backupJob.backup = nil
marketState.listings.Lreceipt = {state='LISTED', sellerProfileCode='TARGET1', character={id='receipt'}, version=1}
startDocs = #backupDocs
assert(reset:Finish(nil, backupJob, 'job-raw', receiptRaw).ok, 'receipt retry must finish shared purge')
assert(backupDocs[startDocs + 1].parentBackupId == 'initial-backup', 'receipt restores the backup lineage')
_OperatorOperationStorageLogic.Transition = transition
assert(reset:Finish(nil, backupJob, 'job-raw', string.gsub(receiptRaw, 'COLLECTOR', 'SKIPPED_MAKER')).code == 'RECEIPT_INVALID')

-- 17. Diamond retirement archives the current public body before publishing inactive --
backupJob.plan.scopes = {'LEAGUE'}
backupJob.shared = {publicOwnerId='pub-1', diamondVersion=4}
local diamondKey = 'snapshot:diamond:pub-1'
_DiamondLeagueRosterStorageLogic = {StorageName='DE_DiamondLeagueRoster_V1', MakerRosters={
  [diamondKey]={snapshotId=diamondKey, publicOwnerId='pub-1', version=4, active=true, leagueTierId='DIAMOND'}}}
_SharedEndgameStorageLogic = {IsDurableRelease=function() return false end}
local diamondBackup = reset:Backup(owner, backupJob)
assert(diamondBackup.ok and backupDocs[#backupDocs].shared.diamondRoster ~= '')
local published = 0
_AsyncSnapshotLogic = {Publish=function(_, facts, at, duration, version)
  return {snapshotId=diamondKey, publicOwnerId=facts.publicOwnerId, version=version}
end}
_DiamondLeagueRosterStorageLogic.Publish = function(_, snapshot)
  published = published + 1
  _DiamondLeagueRosterStorageLogic.MakerRosters[snapshot.snapshotId] = snapshot
  return {ok=true}
end
DateTime = {UtcNow={Elapsed=1000}}
allowArchive = false
assert(reset:RetireDiamondRoster(backupJob, 'pub-1', 4) == 'BACKUP_DEFERRED' and published == 0)
allowArchive = true
assert(reset:RetireDiamondRoster(backupJob, 'pub-1', 4) == 'OK' and published == 1)
_SharedEndgameStorageLogic.IsDurableRelease = function() return true end
_SharedStorageLogic.Get = function() return {ok=true, stale=true, code='LAST_KNOWN_GOOD', value='{}'} end
assert(reset:ReadDiamondForBackup('pub-1').ok == false, 'stale public roster cannot be archived as current')

-- 18. A crash after the account receipt can rebuild shared cleanup identity from durable evidence --
_SharedEndgameStorageLogic.IsDurableRelease = function() return false end
local preparedJob = {id='reset-prepared-1', action='RESET_ACCOUNT', targetProfileCode='TARGET1', actorProfileCode='ops-actor', actorUserId='actor-user',
  state='WAITING_TARGET', revision=1, plan={scopes={'LEAGUE'}, resetEpoch=2}}
local preparedOwner = {PlayerComponent={ProfileCode='TARGET1', UserId='target-user'}, GetComponent=function(_, name)
  if name == 'script.PlayerCoreDataComponent' then return {GetData=function() return {resetEpoch=2, publicOwnerId='pub-1'} end} end
  if name == 'script.PlayerLeagueComponent' then return {GetData=function() return {diamondRoster={version=7}} end} end
  return nil
end}
local preparedWrites = {}
local savedTransition = _OperatorOperationStorageLogic.Transition
local savedBackup = reset.Backup
local savedApply = reset.ApplyAccount
_OperatorOperationStorageLogic.Transition = function(_, key, raw, job)
  table.insert(preparedWrites, _MasterDataValueLogic:CopyValue(job))
  return {ok=true, raw='stored-' .. tostring(#preparedWrites)}
end
reset.Backup = function() return {ok=true, mode='COLLECTOR', backupId='b-prepared'} end
reset.ApplyAccount = function(_, target, job)
  assert(#preparedWrites >= 2 and preparedWrites[2].shared.diamondVersion == 7)
  assert(preparedWrites[2].shared.publicOwnerId == 'pub-1' and preparedWrites[2].backup.id == 'b-prepared')
  return {ok=false, code='STOP_AFTER_PREPARE'}
end
assert(reset:Execute(preparedOwner, preparedJob, 'job-raw').code == 'STOP_AFTER_PREPARE')
reset.Backup, reset.ApplyAccount = savedBackup, savedApply
local recoveredJob = {id=preparedJob.id, action='RESET_ACCOUNT', targetProfileCode='TARGET1', actorProfileCode='ops-actor',
  plan={scopes={'LEAGUE'}, resetEpoch=2}, shared=nil, revision=3}
local recoveredReceipt = _HttpService:JSONEncode({kind='DE_OPERATOR_RECEIPT', operationId=recoveredJob.id,
  effectKind=reset.EffectKind, ownerProfileCode='TARGET1', actorProfileCode='ops-actor', backupId='b-prepared',
  backupMode='COLLECTOR', resetEpoch=3, sharedUserId='target-user', sharedPublicOwnerId='pub-1', sharedDiamondVersion=7})
_OperatorOperationStorageLogic.Transition = function() return {ok=true, raw='recovered'} end
assert(reset:Finish(nil, recoveredJob, 'old-job-raw', recoveredReceipt).ok, 'receipt retry must retire Diamond')
assert(recoveredJob.shared.diamondVersion == 7 and _DiamondLeagueRosterStorageLogic.MakerRosters[diamondKey].active == false)
assert(_DiamondLeagueRosterStorageLogic.MakerRosters[diamondKey].version > 7)
_OperatorOperationStorageLogic.Transition = savedTransition

-- 19. A row arriving while audit storage yields prevents a premature COMPLETE --
marketState = {version=1, listings={}, refunds={}, acquisitions={}, mails={}}
backupJob.plan.scopes = {'MARKET'}
backupJob.shared = {}
local savedPurge = reset.PurgeMarket
local savedAudit = _OperatorAccountAuditStorageLogic.Append
local insertedLate = false
reset.PurgeMarket = function() return 'OK' end
_OperatorAccountAuditStorageLogic.Append = function(_, actor, key, record)
  if not insertedLate then
    marketState.listings.Llate = {state='LISTED', sellerProfileCode='TARGET1', character={id='late'}, version=1}
    insertedLate = true
  end
  return {ok=true}
end
_OperatorOperationStorageLogic.Transition = function() return {ok=true, raw='pending'} end
local pendingResult = reset:Finish(nil, backupJob, 'old-job-raw', receiptRaw)
assert(not pendingResult.ok and pendingResult.code == 'SHARED_CLEANUP_PENDING')
assert(backupJob.shared.market == 'MARKET_RECHECK_REQUIRED')
reset.PurgeMarket = savedPurge
_OperatorAccountAuditStorageLogic.Append = savedAudit
_TransferMarketStorageLogic.CompareAndSwapRecovery = function(_, token, nextState)
  marketState = nextState
  return {ok=true}
end
assert(reset:Finish(nil, backupJob, 'pending', receiptRaw).ok, 'retry must purge the late listing')
assert(marketState.listings.Llate.state == 'DELETED')
_OperatorOperationStorageLogic.Transition = savedTransition

-- 20. Disabled new work still recovers receipts; inbox and job read failures block readiness --
flags.OPERATOR_ACCOUNT_RESET_ENABLED = false
local savedRead = _OperatorOperationStorageLogic.Read
local savedReceiptRead = _OperatorOperationReceiptLogic.Read
local savedFinish = reset.Finish
local loginFailure = ''
manager.FailLoad = function(_, code) loginFailure = code end
_OperatorOperationStorageLogic.Read = function() return {ok=false, code='STORAGE_READ_FAILED'} end
reset:OnAccountLogin(owner)
assert(loginFailure == 'ACCOUNT_RESET_INBOX_UNAVAILABLE')
loginFailure = ''
local inboxKey = _OperatorOperationStorageLogic:InboxKey('TARGET1')
_OperatorOperationStorageLogic.Read = function(_, key)
  if key == inboxKey then return {ok=true, missing=false, data={kind='DE_OPERATOR_INBOX',schemaVersion=1,profileCode='TARGET1',operationIds={'reset-prepared-1'}}} end
  return {ok=false, code='STORAGE_READ_FAILED'}
end
reset:OnAccountLogin(owner)
assert(loginFailure == 'ACCOUNT_RESET_INCOMPLETE')
loginFailure = ''
-- CopyJsonSafe drops the emptied operationIds array once the last job is unlinked; that is an empty inbox.
_OperatorOperationStorageLogic.Read = function(_, key)
  if key == inboxKey then return {ok=true, missing=false, data={kind='DE_OPERATOR_INBOX', schemaVersion=1, profileCode='TARGET1'}} end
  return {ok=false, code='STORAGE_READ_FAILED'}
end
reset:OnAccountLogin(owner)
assert(loginFailure == '', 'emptied inbox must not block login: ' .. loginFailure)
_OperatorOperationStorageLogic.Read = function(_, key)
  if key == inboxKey then return {ok=true, missing=false, data={kind='DE_OPERATOR_INBOX',schemaVersion=1,profileCode='TARGET1',operationIds='broken'}} end
  return {ok=false, code='STORAGE_READ_FAILED'}
end
reset:OnAccountLogin(owner)
assert(loginFailure == 'ACCOUNT_RESET_INBOX_INVALID')
loginFailure = ''
local resumed = 0
_OperatorOperationStorageLogic.Read = function(_, key)
  if key == inboxKey then return {ok=true, missing=false, data={kind='DE_OPERATOR_INBOX',schemaVersion=1,profileCode='TARGET1',operationIds={'reset-prepared-1'}}} end
  return {ok=true, missing=false, raw='job-raw', data={id='reset-prepared-1', action='RESET_ACCOUNT',
    targetProfileCode='TARGET1', state='SHARED_CLEANUP_PENDING'}}
end
_OperatorOperationReceiptLogic.Read = function() return {ok=true, missing=false, value=recoveredReceipt} end
reset.Finish = function() resumed = resumed + 1 return {ok=true} end
reset:OnAccountLogin(owner)
assert(resumed == 1 and loginFailure == '', 'disabled flag cannot strand an already committed reset')
reset.Finish = savedFinish
_OperatorOperationReceiptLogic.Read = savedReceiptRead
_OperatorOperationStorageLogic.Read = savedRead
flags.OPERATOR_ACCOUNT_RESET_ENABLED = true
''')
print('PASS')
