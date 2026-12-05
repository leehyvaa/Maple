security_tests = 0
local function check(value, label)
    assert(value, label)
    security_tests = security_tests + 1
end
local core = _CoreSchemaLogic
check(core:IsFiniteInteger(3, 0, 10), 'valid integer')
for _, bad in ipairs({0/0, math.huge, -math.huge, 1.5, '2', {}, -1, 11}) do
    check(not core:IsFiniteInteger(bad, 0, 10), 'invalid integer rejected')
end
check(not core:IsOperationId('action-id\ninjected'), 'operation ID log injection')
check(core:IsOperationId('load-1234-5678'), 'existing operation IDs accepted')
for _, raw in ipairs({'{', '[1,', 'null', 'false', '7', '"object"', string.rep('[', 9)..string.rep(']',9), '{"x":"'..string.rep('x',16385)..'"}'}) do
    check(_GameRequestBridgeSupportLogic:DecodeRequestJson(raw) == nil, 'bad JSON is rejected without throwing')
end
check(_GameRequestBridgeSupportLogic:DecodeRequestJson('{"text":"[\\\"{}]","ok":true}') ~= nil, 'JSON nesting scan respects quoted escapes')
local cycle = {}; cycle.self = cycle
check(not _GameRequestBridgeSupportLogic:IsRequestEnvelope(cycle), 'cycle bounded')
check(not _GameRequestBridgeSupportLogic:IsRequestEnvelope({string.rep('x',16384),string.rep('x',16384),'x'}), 'aggregate bytes bounded')
check(not core:IsDenseArray({[1]='a',[3]='b'}, 5), 'sparse list rejected')
check(not core:IsDenseArray({[1]='a', extra=true}, 5), 'object list rejected')
_SkillGrowthRuleCatalogLogic = { GetMaximumSlotCount = function() return 5 end, GetMasteryMaxLevel = function() return 10 end }
local mastery = _SkillMasteryProgressPolicyLogic
mastery.GetStoneExp = function() return 100 end
local character = { skillSlotMetadata = {slot1={skillId='skill1',masteryLevel=1}}, skillSlots={slot1='skill1'} }
check(mastery:PlanStoneSpend(character, {{slot='slot1',count=2,expectedSkillId='skill1',expectedCharacterVersion=1}},1).total == 2, 'valid mastery spend preserved')
for _, bad in ipairs({{}, {slot='slot1',count=1.5}, {slot='slot1',count=0/0}, {slot='slot1',count=math.huge}, {slot='slot1',count='2'}, {slot='slot1',count={}}, {slot='slot1',count=-1}, {slot='slot1',count=9007199254740991}, {slot='slot1',count=1,extra=1}}) do
    check(not mastery:PlanStoneSpend(character, {bad}).ok, 'invalid mastery row rejected atomically')
end
check(not mastery:PlanStoneSpend(character, {[1]={slot='slot1',count=1},[3]={slot='slot1',count=1}}).ok, 'sparse mastery spend rejected')
local bridge = _GameRequestBridgeComponent
local owner = {Id='owner-entity',PlayerComponent={UserId='owner-user',ProfileCode='owner-profile'}}
bridge.Entity = owner
local blocked = 0
local manager = { BlockUnsafeSaves = function() blocked = blocked + 1 end }
owner.GetComponent = function(self, name) if name=='script.GameRequestBridgeComponent' then return bridge elseif name=='script.PlayerDBManagerComponent' then return manager end end
_UserService = { GetUserEntityByUserId = function(self, id) return id=='owner-user' and owner or nil end }
local support = _GameRequestBridgeSupportLogic
check(support:IsCallerBridge(bridge,'owner-user'), 'valid bridge ownership')
check(not support:IsCallerBridge(bridge,'other-user'), 'foreign bridge rejected')
check(not support:IsCallerBridge(nil,'owner-user'), 'nil bridge rejected')
_PersistenceRuntimePolicyCatalogLogic.GetRequestRateLimitSpec=function() return {maxCalls=100,refillPerSecond=100} end
_PersistenceRuntimePolicyCatalogLogic.GetInteger=function() return 100 end
-- Queue security cases do not issue bootstrap retries; no client-load policy is needed here.
_PersistenceRuntimePolicyCatalogLogic.GetClientLoadPollPolicy=function() return nil end
local order = {}
local running = coroutine.create(function()
    support:RunRequest(bridge,'owner-user','first',function() table.insert(order,'start'); coroutine.yield(); table.insert(order,'end') end)
end)
check(coroutine.resume(running), 'yielding request starts')
support:RunRequest(bridge,'owner-user','second',function() table.insert(order,'next') end)
check(#order==1, 'same account waits for current request')
check(coroutine.resume(running), 'yielding request resumes')
check(table.concat(order,',')=='start,end,next', 'FIFO across yield')
support:RunRequest(bridge,'owner-user','throws',function() error('private payload must not be logged') end)
check(blocked==1 and next(support._T.requestQueues)==nil, 'exception blocks unsafe save and releases queue')
check(not table.concat(security_error_logs, '|'):find('private payload',1,true), 'application exception log excludes raw payload')
local waiter = coroutine.create(function() support:RunRequest(bridge,'owner-user','blocked',function() coroutine.yield() end) end)
coroutine.resume(waiter)
for i=1,20 do support:RunRequest(bridge,'owner-user','queued',function() end) end
check(#support._T.requestQueues[owner.Id].items==16, 'waiting queue has a hard bound')
coroutine.resume(waiter)
local originalGet = nil
local rosterDocument = '{"schemaVersion":2,"entries":{"operator-profile":{"enabled":true,"roles":{"READ":true},"expiresAtUtcMs":0}},"pendingAdminGrants":{},"pendingAdminRevokes":{}}'
_SharedStorageLogic = {Get=function() return {ok=true,stale=true,value=rosterDocument} end}
check(_OperatorRosterStorageLogic:Load('operator-user','operator-profile')==nil, 'stale operator privilege rejected')
_SharedStorageLogic.Get=function() return {ok=true,value=rosterDocument} end
check(_OperatorRosterStorageLogic:Load('operator-user','operator-profile')~=nil, 'fresh operator privilege accepted')

local app, market, storage = _TransferMarketApplicationLogic, _TransferMarketLogic, _TransferMarketStorageLogic
local resource = _PlayerResourceComponent
local resourceSupport = _PlayerResourceSupportLogic
local resourceMarket = _PlayerResourceMarketDomainLogic
local policy = _PersistenceRuntimePolicyCatalogLogic
policy.GetInteger = function() return 64 end
_SharedStoragePolicyCatalogLogic = { WaitBeforeCasRetry=function() end }
market.EnsureReady = function() return true end
market.EnsureDailyListings = function() return false end
market.BidIncrement = function() return 1 end
market.Rule = function(self, key)
    local values = {BID_AMOUNT_MAX=1000000, PUBLIC_LISTING_MAX_ROWS=100, BID_INCREMENT_MIN=1, BID_INCREMENT_BP=1, MAILBOX_MAX_ROWS=10, MAIL_RETENTION_MS=100000}
    return values[key] or 100000
end
storage.EnsurePolicy = function() return true end
storage.MaxCasRetries = 3
local actualCAS = storage.CompareAndSwap
local actualSync = app.SyncEntitlements
local actualCommand = app.ExecuteMarketCommand
local savedPayload = ''
local failSaveReason = nil
local portMode = nil
local writes = 0
local commandCount = 0
-- The market has no Maker in-memory branch any more (2026-10-10): every play mode goes through the
-- GlobalDataStorage CAS. This port keeps the fixture shape the cases below were written against:
-- storage.MakerState is the stored aggregate and a conditional update compares its exact encoding.
local archivedRecords = {}
local function useMakerPort()
    local function recordPort(scope)
        return {
            GetAndWait=function(self,key)
                if scope=='' and key==storage.StateKey then
                    if storage.MakerState==nil then return 1000002,nil end
                    return 0,_HttpService:JSONEncode(storage.MakerState)
                end
                local value=archivedRecords[scope..'|'..key]
                if value==nil then return 1000002,nil end
                return 0,value
            end,
            UpdateAndWait=function(self,key,expected,value)
                local current=storage.MakerState~=nil and _HttpService:JSONEncode(storage.MakerState) or ''
                if expected~=current then return 2000000,current end
                storage.MakerState=_HttpService:JSONDecode(value)
                storage.MakerRevision=(storage.MakerRevision or 0)+1
                return 0,value
            end,
            BatchSetAndWait=function(self,values)
                local keys={}
                for key,value in pairs(values) do archivedRecords[scope..'|'..key]=value; table.insert(keys,key) end
                return 0,keys
            end,
        }
    end
    _DataStorageService={GetGlobalDataStorage=function() return recordPort('') end,
        GetUserDataStorage=function(_,profile) return recordPort(profile) end}
end
useMakerPort()
local function makeListing(id)
    return {listingId=id, sourceType='NPC', state='LISTED', sellerProfileCode='',sellerExpeditionName='',
        startPrice=100, currentBid=0, currentBidderProfileCode='',currentBidderExpeditionName='',
        acceptUntilUtcMs=100000, auctionEndsAtUtcMs=100000, version=1, appliedOps={schemaVersion=1},character={characterId='public-character',displayName='public'}}
end
local function resetMarket()
    portMode,failSaveReason,writes,commandCount=nil,nil,0,0
    owner.PlayerComponent.ProfileCode='owner-profile'
    owner.PlayerComponent.Nickname='public nickname'
    owner.destroyed=nil
    manager.LoadComplete,manager.LoadSucceeded,manager.RequestReady=true,true,true
    local initial={schemaVersion=4,dataVersion=1,gold=1000,wallet={},appliedOps={schemaVersion=1},appliedOpOrder={'__ORDER_SENTINEL__'},financialOps={schemaVersion=1},financialOpOrder={'__ORDER_SENTINEL__'}}
    resource:Hydrate(_HttpService:JSONEncode(initial))
    savedPayload=resource.PayloadJson
    resource.Entity=owner
    resource.GetData=function(self) return _HttpService:JSONDecode(self.PayloadJson) end
    local coordinator={WriteInProgress=false,_T={},
        QueueBusinessContinuation=function()end,ScheduleWriteRecovery=function()end}
    local pending={PayloadJson='{"jobs":"before"}',GetMarketReleaseOutbox=function() return {} end,
        GetData=function() return {jobs={schemaVersion=1}} end}
    local characters={GetData=function() return {characters={}} end,
        FindMarketAcquisitionReceipt=function() return nil end}
    owner.GetComponent=function(self,name)
        if name=='script.PlayerResourceComponent' then return resource end
        if name=='script.CharacterDataComponent' then return characters end
        if name=='script.PlayerDBManagerComponent' then return manager end
        if name=='script.PlayerSaveCoordinatorComponent' then return coordinator end
        if name=='script.PendingJobComponent' then return pending end
        if name=='script.GameRequestBridgeComponent' then return bridge end
    end
    manager.MarkDomainsDirty=function() end
    manager.SaveDomainsAtomicAndWait=function(self,keys,reason)
        writes=writes+1
        if failSaveReason==reason then failSaveReason=nil; return false end
        savedPayload=resource.PayloadJson
        return true
    end
    manager.SaveDirtyAndWait=manager.SaveDomainsAtomicAndWait
    storage.MakerState=market:NormalizeState(market:CreateState())
    storage.MakerState.listings['listing:one']=makeListing('listing:one')
    storage.MakerState.listings['listing:two']=makeListing('listing:two')
    storage.MakerState.listingOrder={'__ORDER_SENTINEL__','listing:one','listing:two'}
    storage.MakerRevision=1
    storage.CompareAndSwap=function(self,token,state)
        if portMode=='timeout-before' then portMode=nil; return {ok=false,uncertain=true,code='TIMEOUT'} end
        if portMode=='timeout-after' then
            portMode=nil
            actualCAS(self,token,state)
            return {ok=false,uncertain=true,code='TIMEOUT'}
        end
        if portMode=='conflict' then portMode=nil; return {ok=false,conflict=true,code='CONFLICT'} end
        return actualCAS(self,token,state)
    end
    app.ExecuteMarketCommand=function(self,action,args)
        commandCount=commandCount+1
        return actualCommand(self,action,args)
    end
    app.SyncEntitlements=function() return {ok=true,code='OK',claimedIds={}} end
    return pending
end
local function money() return resource:GetData().gold end
local function receipt(id) return resource:GetData().financialOps['market-bid:'..id] end
resetMarket()
check(app:PlaceBid(owner,'listing:one',100,'action-001').ok, 'first bid accepted')
check(money()==900 and storage.MakerState.listings['listing:one'].currentBid==100, 'bid has matching debit')
check(app:PlaceBid(owner,'listing:one',100,'action-001').ok and money()==900, 'exact bid retry does not debit twice')
check(not app:PlaceBid(owner,'listing:two',100,'action-001').ok and money()==900, 'same ID different listing rejected')
check(not app:PlaceBid(owner,'listing:one',101,'action-001').ok and money()==900, 'same ID different amount rejected')
check(storage.MakerState.listings['listing:two'].currentBid==0, 'reused ID cannot bid without paying')
check(app:PlaceBid(owner,'listing:one',150,'action-002').ok and money()==850, 'raising own bid debits only difference')
do
    resetMarket()
    local priorRule=market.Rule
    market.Rule=function(self,key) if key=='PUBLIC_LISTING_MAX_ROWS' then return 1 end return priorRule(self,key) end
    storage.MakerState.listings['listing:one'].acceptUntilUtcMs=5000
    local visible=market:BuildMarketView(storage.MakerState,'owner-profile',1000)
    check(#visible.listings==1 and visible.listings[1].listingId=='listing:one','released first-page response remains bounded')
    check(app:PlaceBid(owner,'listing:two',100,'later-page-bid').ok and money()==900,
        'a valid listing on a later server page can be bid without the legacy visibility cap')
    market.Rule=priorRule
end
local public=market:BuildPublicListing(storage.MakerState.listings['listing:one'],'stranger',1000)
check(public.currentBidderProfileCode==nil and public.appliedOps==nil and public.bidOperations==nil and public.releaseFingerprint==nil, 'private market data omitted from public projection')
resetMarket()
failSaveReason='MARKET_BID_DEBIT'
check(not app:PlaceBid(owner,'listing:one',100,'action-001').ok and money()==1000, 'failed debit save rolls back')
check(storage.MakerState.listings['listing:one'].currentBid==0, 'no bid is sent before durable debit')
for _, mode in ipairs({'timeout-before','timeout-after'}) do
    resetMarket(); portMode=mode
    check(not app:PlaceBid(owner,'listing:one',100,'action-001').ok and money()==900, 'uncertain result retains debit')
    check(receipt('action-001').status=='DEBITED', 'uncertain bid remains recoverable')
    resource:Hydrate(savedPayload)
    check(app:ReconcileBids(owner).ok, 'reconnect resumes persisted command')
    check(money()==900 and receipt('action-001').status=='COMMITTED', 'timeout recovery cannot create free bid')
    check(storage.MakerState.listings['listing:one'].currentBid==100, 'timeout retry settles one bid')
end
resetMarket(); portMode='conflict'
check(app:PlaceBid(owner,'listing:one',100,'action-001').ok and money()==900, 'CAS conflict retries against fresh state')
resetMarket()
local originalCommand=app.ExecuteMarketCommand
app.ExecuteMarketCommand=function(self,action,args)
    if action=='BID' then storage.MakerState.listings['listing:one'].state='DELETED' end
    return originalCommand(self,action,args)
end
check(not app:PlaceBid(owner,'listing:one',100,'action-001').ok, 'definitively rejected bid reports failure')
check(money()==1000 and receipt('action-001').status=='COMPENSATED', 'recorded rejection refunds exactly once')
local afterRefund=money()
check(not app:PlaceBid(owner,'listing:one',100,'action-001').ok and money()==afterRefund, 'refunded operation cannot be used as a free retry')
check(not app:PlaceBid(owner,'listing:two',100,'action-001').ok and money()==afterRefund, 'refunded key cannot target another listing')
resetMarket(); failSaveReason='MARKET_BID_RESOLVE'
check(not app:PlaceBid(owner,'listing:one',100,'action-001').ok, 'terminal local save fault leaves pending operation')
check(money()==900 and receipt('action-001').status=='DEBITED', 'debit survives terminal save failure')
storage.MakerState.listings['listing:one']=nil
resource:Hydrate(savedPayload)
check(app:ReconcileBids(owner).ok and money()==900, 'durable success remains provable after listing deletion')
check(receipt('action-001').status=='COMMITTED', 'listing deletion does not convert accepted bid into refund')
resetMarket(); failSaveReason='MARKET_BID_ACK'
check(not app:PlaceBid(owner,'listing:one',100,'action-001').ok, 'ACK local save fault is recoverable')
check(receipt('action-001').status=='COMMITTED' and receipt('action-001').marketAckPending, 'terminal receipt pinned across failed ACK save')
check(app:ReconcileBids(owner).ok and not receipt('action-001').marketAckPending and money()==900, 'ACK replay does not replay bid')
resetMarket()
local data=resource:GetData()
local intent={operationId='server-op-0001',profileCode='owner-profile',listingId='listing:one',amount=100,debit=100}
intent.fingerprint=_HttpService:JSONEncode({intent.profileCode,intent.listingId,intent.amount})
check(resourceMarket:BeginMarketBid(data,'action-001',intent).ok, 'persistable intent begins')
local changed=copy(intent);changed.listingId='listing:two';changed.fingerprint=_HttpService:JSONEncode({changed.profileCode,changed.listingId,changed.amount})
check(not resourceMarket:BeginMarketBid(data,'action-001',changed).ok and data.gold==900, 'resource boundary also enforces fingerprint')
check(not resourceMarket:BeginMarketBid(data,'action-002',changed).ok and data.gold==900, 'only one unresolved market operation per account')
for i=1,80 do data.financialOps['old-'..i]={status='COMMITTED'}; resourceSupport:SupportIndexFinancialOperation(data,'old-'..i) end
resourceSupport:SupportNormalizeFinancialLedger(data)
check(data.financialOps['market-bid:action-001']~=nil, 'pending debit survives receipt retention')
resourceMarket:ResolveMarketBid(data,'market-bid:action-001',intent.fingerprint,true,'OK')
resourceSupport:SupportNormalizeFinancialLedger(data)
check(data.financialOps['market-bid:action-001']~=nil, 'unacknowledged terminal receipt survives retention')
resetMarket(); data=resource:GetData()
check(resourceSupport:SupportAddGoldOnce(data,'refund:listing:one:abc',100).ok and data.gold==1100, 'refund grant recorded')
for i=1,80 do resourceSupport:SupportIndexAppliedOperation(data,'other-'..i,true,nil) end
resourceSupport:SupportNormalizeAppliedLedger(data,{})
check(data.appliedOps['refund:listing:one:abc']~=nil, 'unacknowledged refund survives general operation eviction')
check(resourceSupport:SupportAddGoldOnce(data,'refund:listing:one:abc',100).ok and data.gold==1100, 'refund redelivery after retention cannot re-credit')
check(not resourceSupport:SupportAddGoldOnce(data,'refund:listing:one:abc',101).ok, 'refund amount is bound to receipt')
resourceMarket:AcknowledgeMarketRefunds(data,{['refund:listing:one:abc']=true})
check(not data.appliedOps['refund:listing:one:abc'].marketAckPending, 'refund pin released only after acknowledgement')
-- 2026-10-21: a legacy release outbox row is acknowledged locally; nothing is published to the market.
local pending=resetMarket()
pending.GetMarketReleaseOutbox=function() return {{listingId='listing:one'}} end
pending.AckMarketRelease=function(self) self.PayloadJson='{"jobs":"acked"}'; return {ok=true} end
pending.Hydrate=function(self,raw) self.PayloadJson=raw end
pending.RestorePayload=pending.Hydrate
local legacyMarketCalls=0
app.ExecuteMarketCommand=function() legacyMarketCalls=legacyMarketCalls+1; return {ok=true} end
failSaveReason='MARKET_RELEASE_OUTBOX_RECONCILE'
check(not app:ReconcileReleaseOutbox(owner).ok, 'outbox save failure injected')
check(pending.PayloadJson=='{"jobs":"before"}' and legacyMarketCalls==0, 'failed legacy ack restores the row and never touches the market')
check(app:ReconcileReleaseOutbox(owner).ok and pending.PayloadJson=='{"jobs":"acked"}' and legacyMarketCalls==0, 'legacy outbox row acknowledged without publishing')


-- Review regressions: use actual published storage methods with an explicit native CAS double.
do
    local function fillState(state, ceiling)
        local i=0
        while true do
            i=i+1
            local id='bid:other-player-pending-'..i
            state.bidOperations[id]={fingerprint=_HttpService:JSONEncode({'other-profile-'..i,'listing:closed-'..i,100}),profileCode='other-profile-'..i,accepted=true,code='OK'}
            if #_HttpService:JSONEncode(state)>ceiling then state.bidOperations[id]=nil;return end
        end
    end
    local function publishedPort(ceiling)
        resetMarket()
        if ceiling then fillState(storage.MakerState,ceiling) end
        local port={raw=_HttpService:JSONEncode(storage.MakerState),updates=0,parts={}}
        function port:GetAndWait() return 0,self.raw end
        function port:BatchSetAndWait(values)
            local keys={};for key,value in pairs(values) do self.parts[key]=value;table.insert(keys,key) end
            return 0,keys
        end
        function port:BatchGetAndWait(keys)
            local items={}
            for _,key in ipairs(keys) do
                if self.parts[key]~=nil then table.insert(items,{KeyInfo={Key=key},Value=self.parts[key]}) end
            end
            return 0,{IsLastPage=true,GetCurrentPageDatas=function()return items end}
        end
        function port:BatchDeleteAndWait(keys)
            for _,key in ipairs(keys) do self.parts[key]=nil end
            return 0,keys
        end
        function port:UpdateAndWait(key,expected,value)
            self.updates=self.updates+1
            if self.hook then local f=self.hook;self.hook=nil;f(self,expected,value) end
            if expected~=self.raw then return 2000000,self.raw end
            if self.failure=='before' then
                self.failure=nil;self.delayed={expected=expected,value=value};return 1000004,''
            end
            self.raw=value
            if self.failure=='after' then self.failure=nil;return 1000004,'' end
            return 0,self.raw
        end
        _DataStorageService={GetGlobalDataStorage=function() return port end}
        Environment.IsPublishedPlay=function() return true end
        return port
    end
    local port=publishedPort(50000)
    local bytes=#port.raw
    check(bytes>49900 and bytes<=50000,'near-full published aggregate fixture')
    local bid=app:PlaceBid(owner,'listing:one',100,'capacity-action-001')
    check(bid.ok and money()==900,'full aggregate uses immutable parts and preserves the exact debit')
    check(receipt('capacity-action-001').status=='COMMITTED' and port.updates>0,'expanded market commits one bid')
    check(app:QueryMarket(owner).ok and app:QueryMailbox(owner).ok,'expanded aggregate remains queryable')
    resource:Hydrate(savedPayload)
    check(app:ReconcileBids(owner).ok and money()==900,'reconnect after fragment migration does not debit twice')

    port=publishedPort()
    port.failure='before'
    check(not app:PlaceBid(owner,'listing:one',100,'capacity-race-001').ok and money()==900,'hold one timed-out bid after durable debit')
    local delayed=port.delayed
    local changed=_HttpService:JSONDecode(port.raw)
    changed.version=changed.version+1
    fillState(changed,50000)
    port.raw=_HttpService:JSONEncode(changed)
    check(app:ReconcileBids(owner).ok and money()==900,'unrelated revision growth resumes the unchanged listing bid')
    check(receipt('capacity-race-001').status=='COMMITTED','listing revision preserves a valid prepared bid')
    local late=port:UpdateAndWait('',delayed.expected,delayed.value)
    check(late==2000000 and storage:LoadState(nil).state.listings['listing:one'].currentBid==100,'delayed obsolete CAS cannot replace the accepted bid')
    check(app:ReconcileBids(owner).ok and money()==900,'recovery replay cannot debit twice')

    port=publishedPort(50000)
    local legacy={operationId='bid:legacy-capacity-001',fingerprint=_HttpService:JSONEncode({'owner-profile','listing:one',100}),profileCode='owner-profile',listingId='listing:one',amount=100,debit=100,clientActionId='legacy-capacity-001',expeditionName='public nickname'}
    check(resource:BeginMarketBid(legacy.clientActionId,legacy).ok,'legacy debit without revision can still be loaded')
    savedPayload=resource.PayloadJson
    port.failure='after'
    check(not app:ReconcileBids(owner).ok and money()==900,'uncertain fragment-head result does not refund')
    resource:Hydrate(savedPayload)
    check(app:ReconcileBids(owner).ok and money()==900,'legacy full-state debit recovers the stored bid decision')
    check(receipt(legacy.clientActionId).status=='COMMITTED','legacy intent remains payable after physical migration')

    port=publishedPort()
    port.failure='after'
    check(not app:PlaceBid(owner,'listing:one',100,'accepted-full-001').ok,'accepted bid with lost acknowledgement is pending locally')
    local accepted=_HttpService:JSONDecode(port.raw)
    fillState(accepted,50000)
    accepted.version=accepted.version+1
    accepted.listings['listing:one'].auctionEndsAtUtcMs=0
    port.raw=_HttpService:JSONEncode(accepted)
    check(app:ReconcileBids(owner).ok and money()==900,'existing accepted receipt wins before revision or unrelated expiry checks')
    check(receipt('accepted-full-001').status=='COMMITTED','accepted bid is never compensated on a full market')


    port=publishedPort()
    local priorSave=manager.SaveDomainsAtomicAndWait
    manager.SaveDomainsAtomicAndWait=function(self,keys,reason)
        local saved=priorSave(self,keys,reason)
        if saved and reason=='MARKET_BID_DEBIT' then
            local state=_HttpService:JSONDecode(port.raw);state.version=state.version+1;fillState(state,50000)
            port.raw=_HttpService:JSONEncode(state)
        end
        return saved
    end
    local raced=app:PlaceBid(owner,'listing:one',100,'preflight-race-001')
    check(raced.ok and money()==900 and receipt('preflight-race-001').status=='COMMITTED','unrelated capacity growth during debit save cannot reject a valid listing bid')
    check(port.updates>0,'fragmented head commits after the unrelated mutation')

    port=publishedPort()
    local higher=_HttpService:JSONDecode(port.raw);higher.version=5;port.raw=_HttpService:JSONEncode(higher)
    port.failure='before'
    app:PlaceBid(owner,'listing:one',100,'regressed-version-001')
    local original=port.raw
    local regressed=_HttpService:JSONDecode(original);regressed.version=4;port.raw=_HttpService:JSONEncode(regressed)
    check(not app:ReconcileBids(owner).ok and money()==900,'regressed global revision cannot authorize compensation')
    port.raw=original
    check(app:ReconcileBids(owner).ok and money()==900,'pending bid recovers after restoring the correct global revision')

    Environment.IsPublishedPlay=function() return false end; useMakerPort()
    local function releaseOwner()
        resetMarket()
        local pending={PayloadJson='{"outbox":[]}',Hydrate=function(self,p)self.PayloadJson=p end,
            RestorePayload=function(self,p)self.PayloadJson=p end,
            GetMarketReleaseOutbox=function(self)return _HttpService:JSONDecode(self.PayloadJson).outbox end,
            ReleaseCharacterLinks=function()return{ok=true}end,
            AckMarketRelease=function(self)self.PayloadJson='{"outbox":[]}';return{ok=true}end}
        -- Real Characters row shape: the owned-write policy checked by Commit (a68c9f651) decodes characterId rows.
        local characters={PayloadJson='{"characters":[{"characterId":"character-one"}]}',Hydrate=function(self,p)self.PayloadJson=p end,
            RestorePayload=function(self,p)self.PayloadJson=p end,
            RemoveForMarket=function(self)self.PayloadJson='{"characters":[]}';return{ok=true,mutated=true}end,
            FindCharacter=function(self)return _HttpService:JSONDecode(self.PayloadJson).characters[1]end}
        -- Release also leaves squads and returns/sells gear in the same save (2026-10-09); this member has none.
        local squads={PayloadJson='{"squads":[]}',Hydrate=function(self,p)self.PayloadJson=p end,
            RestorePayload=function(self,p)self.PayloadJson=p end,
            RemoveCharacterFromAllSquads=function()return{ok=true,mutated=false}end}
        local inventory={PayloadJson='{"items":{}}',Hydrate=function(self,p)self.PayloadJson=p end,
            RestorePayload=function(self,p)self.PayloadJson=p end,
            DetachCharacterForMarket=function()return{ok=true,mutated=false}end,
            SellOptimizedForCharacter=function()return{ok=true,mutated=false,sold={},saleGold=0}end}
        local originalGet=owner.GetComponent
        owner.GetComponent=function(self,name)
            if name=='script.PendingJobComponent' then return pending end
            if name=='script.CharacterDataComponent' then return characters end
            if name=='script.SquadDataComponent' then return squads end
            if name=='script.PlayerInventoryComponent' then return inventory end
            return originalGet(self,name)
        end
        local id='release:orphan-one'
        local listing=makeListing(id)
        listing.sourceType='USER_RELEASE';listing.state='RELEASE_PENDING';listing.sellerProfileCode='owner-profile';listing.releasePayout=25
        storage.MakerState.listings[id]=listing;table.insert(storage.MakerState.listingOrder,id)
        storage.MakerState.appliedOps['release:owner-profile:release-action-001']=id
        return pending,characters,id,listing
    end
    -- 2026-10-21: a release removes the member and pays once; it never lists the member on the market.
    local payout=market:ReleasePayout({})
    local releaseId='release:release-action-001'
    local function listingCount()
        local count=0;for key,_ in pairs(storage.MakerState.listings)do if key~='schemaVersion' then count=count+1 end end;return count
    end
    local pending,characters,id,listing=releaseOwner()
    local foreign=makeListing('release:foreign')
    foreign.sourceType='USER_RELEASE';foreign.state='RELEASE_PENDING';foreign.sellerProfileCode='foreign-profile'
    storage.MakerState.listings[foreign.listingId]=foreign;table.insert(storage.MakerState.listingOrder,foreign.listingId)
    local active=copy(listing);active.listingId='release:active';active.state='LISTED'
    storage.MakerState.listings[active.listingId]=active;table.insert(storage.MakerState.listingOrder,active.listingId)
    local running=copy(listing);running.listingId='release:running';running.state='BIDDING';running.currentBid=60
    running.currentBidderProfileCode='bidder-profile';running.auctionEndsAtUtcMs=DateTime.UtcNow.Elapsed+3600000
    storage.MakerState.listings[running.listingId]=running;table.insert(storage.MakerState.listingOrder,running.listingId)
    local before=listingCount()
    failSaveReason='MARKET_RELEASE'
    check(not app:ReleaseCharacter_CommitLocal(owner,'character-one',1,'release-action-001',releaseId,{}).ok,'release local commit failure injected')
    check(characters.PayloadJson=='{"characters":[{"characterId":"character-one"}]}' and money()==1000 and #pending:GetMarketReleaseOutbox()==0,'failed release leaves original character and balance')
    check(app:ReleaseCharacter_CommitLocal(owner,'character-one',1,'release-action-001',releaseId,{}).ok,'release commits locally')
    check(characters.PayloadJson=='{"characters":[]}' and money()==1000+payout and #pending:GetMarketReleaseOutbox()==0,'release removes the member and pays once without an outbox')
    check(listingCount()==before,'release creates no market listing')
    local duplicate=app:ReleaseCharacter(owner,'character-one',1,'release-action-001')
    check(duplicate.ok and money()==1000+payout and string.find(duplicate.payloadJson,'"duplicate":true',1,true)~=nil,'retried release reports success without paying again')
    check(app:ExecuteMarketCommand('REFRESH',{profileCode='owner-profile'}).ok,'market refresh closes legacy user listings')
    local function closed(key) local row=storage.MakerState.listings[key];return row==nil or (row.state=='DELETED' and row.character==nil) end
    check(closed(id) and closed(foreign.listingId) and closed(active.listingId),'legacy pending and unbid user listings close without a right')
    check(storage.MakerState.listings[running.listingId].state=='BIDDING','legacy running auction keeps settling')
    local acquisitions=storage.MakerState.acquisitions['bidder-profile'] or {}
    check(#acquisitions==0,'closing legacy listings creates no acquisition')

    pending,characters,id,listing=releaseOwner()
    local committed=nil
    manager.SaveDomainsAtomicAndWait=function(self,keys,reason)
        if reason=='MARKET_RELEASE' then
            committed={pending=pending.PayloadJson,characters=characters.PayloadJson,resources=resource.PayloadJson}
            self.LoadSucceeded=false
            return false
        end
        savedPayload=resource.PayloadJson;return true
    end
    check(not app:ReleaseCharacter_CommitLocal(owner,'character-one',1,'release-action-001',releaseId,{}).ok,'lost local release acknowledgement injected')
    pending:Hydrate(committed.pending);characters:Hydrate(committed.characters);resource:Hydrate(committed.resources);manager.LoadSucceeded=true
    check(characters.PayloadJson=='{"characters":[]}' and money()==1000+payout,'release that landed despite the lost acknowledgement is preserved')
    check(app:ReleaseCharacter(owner,'character-one',1,'release-action-001').ok and money()==1000+payout,'reconnect retry never restores or pays twice')

    pending,characters,id,listing=releaseOwner()
    pending.PayloadJson=_HttpService:JSONEncode({outbox={{listingId=id}}})
    local coordinator=owner:GetComponent('script.PlayerSaveCoordinatorComponent')
    local legacyCalls=commandCount
    coordinator.WriteInProgress=true
    check(not app:ReconcileReleaseOutbox(owner).ok and #pending:GetMarketReleaseOutbox()==1,'outbox reconciliation waits for active local writes')
    coordinator.WriteInProgress=false
    check(app:ReconcileReleaseOutbox(owner).ok and #pending:GetMarketReleaseOutbox()==0,'legacy outbox row is acknowledged')
    check(commandCount==legacyCalls and storage.MakerState.listings[id].state=='RELEASE_PENDING','legacy outbox ack publishes nothing')
    Environment.IsPublishedPlay=function() return false end; useMakerPort()
    resetMarket()
end

-- Load the real authored product rows, retaining a disabled paid SKU without listing it for sale.
local monetization = _MonetizationCatalogLogic
_ResourceLedgerCatalogLogic = { Contains=function() return true end, GetStore=function() return 'WALLET' end }
local disabledId = nil
for _,row in ipairs(security_shop_rows) do
    if row.category=='CHARGE' then row.enabled='false'; disabledId=row.productId; break end
end
local dataSet = {GetRowCount=function() return #security_shop_rows end, GetCell=function(self,i,key) return security_shop_rows[i][key] end}
local products = monetization:LoadShopProductCatalog(dataSet)
check(products.ok, 'catalog still loads with disabled paid SKU')
check(products.shopProductById[disabledId]==nil and products.paidShopProductById[disabledId]~=nil, 'disabled SKU hidden from sale but retained for fulfillment')
monetization.CatalogReady=true
monetization.ShopProductById=products.shopProductById
monetization.PaidShopProductById=products.paidShopProductById
monetization.GetEntitlementPolicy=function() return {entitlementIdMinLength=1,entitlementIdMaxLength=120} end
local ledger = _PaidCrystalLedgerLogic
ledger.ValidateLedger=function(self,value) return type(value)=='table' and value.schemaVersion==1 end
ledger.IsFirstPurchaseAvailable=function(self,data,id) return data.paidCrystalLedger.firstPurchaseClaims['product:'..id] == nil end
_EntitlementStateDomainLogic = {EnsureData=function() return {ok=true} end}
local paidCore={ownerProfileCode='owner-profile',resetEpoch=0,dataVersion=1,paidCrystalLedger=ledger:NewLedger(true,1000)}
local paidResources={wallet={dimension_crystal=0},dataVersion=1}
local grant = _WorldShopCrystalDomainLogic:ApplyPurchaseState(paidResources,paidCore,nil,'purchase-one',disabledId,1000)
check(grant.ok and grant.mutated and paidResources.wallet.dimension_crystal==grant.grantedQuantity, 'first delivery for a disabled SKU is fulfilled')
local paidBalance=paidResources.wallet.dimension_crystal
local replay = _WorldShopCrystalDomainLogic:ApplyPurchaseState(paidResources,paidCore,grant.receipt,'purchase-one',disabledId,1000)
check(replay.ok and replay.duplicate and paidResources.wallet.dimension_crystal==paidBalance, 'paid receipt replay never grants twice')
check(not _WorldShopCrystalDomainLogic:ApplyPurchaseState(paidResources,paidCore,grant.receipt,'purchase-one','wrong-product',1000).ok, 'receipt lookup cannot swap product')
paidCore.ownerProfileCode='foreign-owner'
check(not _WorldShopCrystalDomainLogic:ApplyPurchaseState(paidResources,paidCore,grant.receipt,'purchase-one',disabledId,1000).ok, 'receipt cannot be claimed by another owner')
paidCore.ownerProfileCode='owner-profile'
monetization.PaidShopProductById[disabledId]=nil
check(_WorldShopCrystalDomainLogic:ApplyPurchaseState(paidResources,paidCore,grant.receipt,'purchase-one',disabledId,1000).ok, 'receipt replay precedes current product catalog')
check(not _WorldShopCrystalDomainLogic:ApplyPurchaseState(paidResources,paidCore,nil,'new-purchase',disabledId,1000).ok, 'unknown unfulfilled SKU fails closed')
monetization.PaidShopProductById=products.paidShopProductById
paidResources.wallet.dimension_crystal=9007199254740991
local overflowPaidSkuCount=0
-- Monthly products require their own entitlement-state fixture; this boundary covers paid crystal grants.
for id,product in pairs(products.paidShopProductById) do
    if product.category=='CHARGE' and product.grantKind=='ITEM' then
        overflowPaidSkuCount=overflowPaidSkuCount+1
        check(not _WorldShopCrystalDomainLogic:ApplyPurchaseState(paidResources,paidCore,nil,
            'overflow-purchase-'..tostring(overflowPaidSkuCount),id,1000).ok, 'paid balance overflow rejected')
    end
end
check(overflowPaidSkuCount>0, 'paid crystal SKU coverage exists')
resetMarket()
local applied = 0
local nativeSaleReads = 0
_WorldShopService = {GetProductAndWait=function() nativeSaleReads=nativeSaleReads+1;return {Status='End'} end}
_LogStorageService = {LogPurchaseInfo=function() end}
_CommerceApplicationLogic.ApplyWorldShopCrystalPurchase=function(self,entity,purchaseId,productId)
    applied=applied+1
    return {ok=true,duplicate=true,mutated=false}
end
check(_WorldShopEntitlementAdapterLogic:ProcessPurchase({UserId='owner-user',ProductId=disabledId,PurchaseId='purchase-one'}), 'trusted callback reaches receipt reconciliation after sale ends')
check(applied==1 and nativeSaleReads==0, 'sale availability is not used to reject paid delivery')
_CommerceApplicationLogic.ApplyWorldShopCrystalPurchase=function() return {ok=false,code='SAVE_FAILED'} end
check(not _WorldShopEntitlementAdapterLogic:ProcessPurchase({UserId='owner-user',ProductId=disabledId,PurchaseId='purchase-one'}), 'failed fulfillment is not acknowledged to platform')

-- Registration errors keep player bridges closed; joins do not reset established token buckets.
policy.CatalogReady=true
policy.ValuesByKey={}
policy.RequestRateLimitSpecsByFunction={RequestPlacement={logicName='GameRequestBridgeExplorationLogic'}}
policy.RequestRateLimitOrderedFunctions={'RequestPlacement'}
local bootstrap = _PlayerRequestBridgeBootstrapSupportLogic
local registrations,totalLimits=0,0
policy.GetRequestRateLimitSpecs=function() return {{functionName='RequestPlacement',maxCalls=6,refillPerSecond=3}} end
_RateLimitService={SetServerFunctionRateLimitForLogic=function() registrations=registrations+1 end,
    SetTotalServerFunctionRateLimit=function() totalLimits=totalLimits+1 end}
bootstrap._T.rateLimitsReady=nil
check(bootstrap:ConfigureRateLimits(owner), 'rate limits register')
check(bootstrap:ConfigureRateLimits(owner) and registrations==1 and totalLimits==1, 'subsequent joins do not refill/reset room token buckets')
bootstrap._T.rateLimitsReady=nil
_RateLimitService.SetServerFunctionRateLimitForLogic=function() error('registration failed') end
check(not bootstrap:ConfigureRateLimits(owner) and bootstrap._T.rateLimitsReady~=true, 'rate registration exception fails closed')
bridge.SecurityReady=false
check(bridge:ValidateCaller('owner-user','action-001',true)=='SECURITY_NOT_READY', 'RPC blocked before security initialization')
bridge.SecurityReady=true
_ProjectReadinessLogic={EnsureReady=function() return true end}
local previousComponentLookup=owner.GetComponent
owner.GetComponent=function(self,name)
    if name=='script.PlayerIdentityComponent' then return {MatchesCurrentPlayer=function() return true end} end
    return previousComponentLookup(self,name)
end
manager.LoadSucceeded=false
check(bridge:ValidateCaller('owner-user','action-001',true)=='LOAD_NOT_READY', 'failed hydration cannot pass load authorization')

local bucket={}
check(support:ConsumeRequestToken(bucket,2,1,1000), 'fallback first token')
check(support:ConsumeRequestToken(bucket,2,1,1000), 'fallback burst capacity')
check(not support:ConsumeRequestToken(bucket,2,1,1000), 'fallback blocks flood even without native limiter')
check(not support:ConsumeRequestToken(bucket,2,1,500), 'clock rollback cannot add tokens')
check(support:ConsumeRequestToken(bucket,2,1,2000), 'fallback refills from server time')
policy.GetRequestRateLimitSpec=function() return nil end
check(not support:AdmitRequest(owner,'unregistered'), 'unregistered request has no fallback admission')
support:ReleaseRequestState(owner)
check(support._T.requestRateBuckets[owner.Id]==nil, 'account leave releases rate bucket memory')

-- The published storage port never uses an unconditional initializer, including a racing first writer.
Environment.IsPublishedPlay=function() return true end
storage.StateKey='market'
local seeded=_HttpService:JSONEncode({schemaVersion=1,version=9,winningServer='other'})
-- Creation is elected through an atomic counter (2026-10-10): only ticket 1 may Set, and only after a
-- second read still finds nothing, so a losing or late initializer never overwrites a stored market.
local function racingPort(ticket)
    local port={reads=0,sets=0,conditional=0,resets=0}
    _DataStorageService={
        GetGlobalDataStorage=function() return {
            GetAndWait=function() port.reads=port.reads+1; if port.reads==1 then return 1000002,nil end; return 0,seeded end,
            SetAndWait=function() port.sets=port.sets+1; return 0 end,
            UpdateAndWait=function() port.conditional=port.conditional+1; return 2000000,seeded end
        } end,
        GetSortableDataStorage=function() return {
            IncreaseAndWait=function() return 0,ticket end,
            SetAndWait=function() port.resets=port.resets+1; return 0 end
        } end}
    return port
end
for _,ticket in ipairs({2,1}) do
    local port=racingPort(ticket)
    local initialized=storage:LoadState(market:CreateState())
    check(initialized.ok and initialized.state.winningServer=='other' and port.sets==0 and port.conditional==0 and port.resets==0,
        'racing initializer preserves other server state (ticket '..ticket..')')
end
check(not actualCAS(storage,'expected',{blob=string.rep('x',50001)}).ok, 'oversized conditional update rejected before native call')
Environment.IsPublishedPlay=function() return false end; useMakerPort()

-- Execute the authored screen/full snapshot selection with explicit unrelated domain fixtures.
local projector = _PlayerClientSnapshotProjectorLogic
_MasterDataValueLogic.CopyJsonSafe = function(self, value) return copy(value) end
_FacilityScoutPolicyLogic = {BuildClientScoutRuleSnapshot=function() return {} end}
_CombatDefinitionRepositoryLogic = {GetCombatInteger=function() return 0 end}
-- Full snapshot also publishes the instructor capacity rule (ed663d9be); unrelated catalog port.
_CharacterLifecycleCatalogLogic = _CharacterLifecycleCatalogLogic or {GetInstructorCapacity=function() return 0 end}
projector.SupportProjectCharacterRoster = function(self, domains, data) return copy(data.characters) end
local confidential = "CONFIDENTIAL_PERSISTENCE_MARKER"
local privateResources = {gold=123, wallet={dimension_crystal=7},
    energy={current=2,max=2,nextRechargeAtUtcMs=0,rechargeIntervalMs=1000},
    financialOps={fingerprint=confidential},appliedOps={receipt=confidential}}
local privateInventory = {items={},appliedOps={receipt=confidential}}
local privateJobs = {jobs={},lifecycle={appliedOps={receipt=confidential}},marketReleaseOutbox={confidential}}
local components = {
    ["script.CharacterDataComponent"]={GetData=function() return {characters={},dataVersion=1} end},
    ["script.SquadDataComponent"]={GetData=function() return {squads={},dataVersion=1} end},
    ["script.PlayerRunStateComponent"]={BuildClientSummaryData=function() return {} end},
    ["script.PlayerResourceComponent"]={GetData=function() return privateResources end,
        CreateWorkingCopy=function() return copy(privateResources) end},
    ["script.PlayerInventoryComponent"]={GetData=function() return privateInventory end},
    ["script.PendingJobComponent"]={GetData=function() return privateJobs end}
}
local privateOwner = {GetComponent=function(self,name) return components[name] end}
local hud = projector:BuildScreenDataJson(privateOwner,"RESOURCE_HUD")
check(#hud>0 and not hud:find(confidential,1,true), "resource HUD omits financial operations and receipts")
local full = projector:BuildJson(privateOwner,false)
check(#full>0 and not full:find(confidential,1,true), "full snapshot omits financial ledger, refund receipts and release outbox")
check(_HttpService:JSONDecode(full).gold==123, "snapshot preserves permitted balance")
check(privateInventory.appliedOps.receipt==confidential and privateJobs.lifecycle.appliedOps.receipt==confidential, "projection does not strip persisted receipts in place")

-- Integration: actual aggregate cache must survive an abandoned or throwing support mutation.
do
    local resource = _PlayerResourceComponent
    local support = _PlayerResourceSupportLogic
    local savedGetter, savedAdd = resource.GetData, support.SupportAddWalletOnce
    resource.GetData = security_resource_get_data
    resource:Hydrate('{"dataVersion":1,"gold":100,"wallet":{"coin":20}}')
    local before = resource.PayloadJson
    local cached = resource:GetData()
    support.SupportAddWalletOnce = function(self, data) data.wallet.coin=999; return {ok=false,code='INJECTED_REJECTION'} end
    check(not resource:AddWalletOnce('cache-reject',{}).ok, 'support rejection is returned')
    check(resource.PayloadJson==before and resource:GetData().wallet.coin==20 and cached.wallet.coin==20, 'rejected draft never mutates shared cache')
    support.SupportAddWalletOnce = function(self, data) data.wallet.coin=888; error('INJECTED_THROW') end
    check(not pcall(function() resource:AddWalletOnce('cache-throw',{}) end), 'support exception is propagated')
    check(resource.PayloadJson==before and resource:GetData().wallet.coin==20 and cached.wallet.coin==20, 'throwing draft never mutates shared cache')
    support.SupportAddWalletOnce = function(self, data) data.wallet.coin=30; return {ok=true,payloadJson=_HttpService:JSONEncode(data)} end
    check(resource:AddWalletOnce('cache-success',{}).ok and resource:GetData().wallet.coin==30 and cached.wallet.coin==20, 'successful payload publishes without changing previous readers')
    resource.GetData, support.SupportAddWalletOnce = savedGetter, savedAdd
end

-- A bounded receipt ledger must retain the newest operation so a retry cannot pay twice.
do
    local support = _PlayerResourceSupportLogic
    local getLimit = support.SupportGetResourceOperationLimit
    support.SupportGetResourceOperationLimit = function() return 2 end
    local data={appliedOps={schemaVersion=1},appliedOpOrder={'__ORDER_SENTINEL__'},energySpendAmounts={},energyRefunds={}}
    support:SupportIndexAppliedOperation(data,'old',true,nil)
    support:SupportIndexAppliedOperation(data,'recent',true,nil)
    data.energySpendAmounts.old=1; data.energyRefunds.old='refunded'
    support:SupportIndexAppliedOperation(data,'newest',true,nil)
    -- Persistence preparation supplies the owner's complete pin set; this unit has no run/job pins.
    support:SupportNormalizeAppliedLedger(data,{})
    check(data.appliedOps.old==nil and data.appliedOps.recent==true and data.appliedOps.newest==true, 'receipt limit evicts oldest and retains retry guard for newest operation')
    check(data.energySpendAmounts.old==nil and data.energyRefunds.old==nil, 'receipt eviction removes auxiliary rows')
    support:SupportIndexAppliedOperation(data,'refund:pinned',{marketAckPending=true},nil)
    support:SupportIndexAppliedOperation(data,'fourth',true,nil)
    support:SupportNormalizeAppliedLedger(data,{})
    check(data.appliedOps['refund:pinned']~=nil and data.appliedOps.newest and data.appliedOps.fourth, 'unacknowledged market refunds remain pinned while latest ordinary receipts rotate')
    data.appliedOpOrder={'__ORDER_SENTINEL__','newest','newest','refund:pinned','fourth'}
    check(support:SupportNormalizeAppliedLedger(data,nil).changed and #data.appliedOpOrder==4, 'ledger normalization removes duplicate order entries')
    check(not support:SupportNormalizeAppliedLedger(data,nil).changed, 'normalization reaches a stable order')
    data.appliedOpOrder=nil
    check(support:SupportNormalizeAppliedLedger(data,nil).changed, 'missing legacy order is rebuilt without nil access')
    support.SupportGetResourceOperationLimit=getLimit
end

-- Logout calls the attached Bridge before saving, preserving the active operation but dropping queued work.
do
    local bridge, support = _GameRequestBridgeComponent, _GameRequestBridgeSupportLogic
    local oldEntity, oldUsers = bridge.Entity, _UserService
    local leaveOwner = {Id='leave-owner'}
    local saved = false
    local queue = {items={{id='waiting'}},processing=true}
    support._T.requestQueues = {['leave-owner']=queue}
    support._T.requestRateBuckets = {['leave-owner']={total={tokens=0}}}
    local coordinator = {FlushOnLeave=function(self)
        local reason = 'USER_LEAVE'
        check(reason=='USER_LEAVE' and #queue.items==0 and support._T.requestRateBuckets['leave-owner']==nil, 'logout releases queued work and tokens before save')
        saved=true
    end}
    leaveOwner.GetComponent=function(self,name)
        if name=='script.GameRequestBridgeComponent' then return bridge end
        if name=='script.PlayerSaveCoordinatorComponent' then return coordinator end
    end
    bridge.Entity=leaveOwner
    _UserService={GetUserEntityByUserId=function()return leaveOwner end}
    _PlayerBootstrapLogic:OnUserLeave({UserId='leaving-user'})
    check(saved and queue.processing==true, 'logout does not pretend to cancel an active persisted operation')
    bridge.Entity, _UserService=oldEntity, oldUsers
end
