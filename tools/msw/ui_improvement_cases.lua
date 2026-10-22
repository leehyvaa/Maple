local function check(value, label)
    assert(value, label)
    review_checks = review_checks + 1
end
for _,key in ipairs({'QuestProgress','AchievementProgress','Squads','ActiveRun','PlayerCore'}) do _PersistenceDomainRegistryLogic[key..'Key']=key end
local function copy(value)
    if type(value) ~= 'table' then return value end
    local out={} for k,v in pairs(value) do out[k]=copy(v) end return out
end
-- Real claim and UoW methods: an individual reward failure preserves earlier successes;
-- one final failed write restores every staged reward, and a retry pays exactly once.
do
    local savedHttp=_HttpService
    local bank, nextId={},0
    _HttpService={JSONEncode=function(self,v) nextId=nextId+1;bank[tostring(nextId)]=copy(v);return tostring(nextId) end,
        JSONDecode=function(self,s)return copy(bank[s]) end}
    local function component(data)
        local c={}
        c.Store=function(self,v)self.data=copy(v); self.PayloadJson=_HttpService:JSONEncode(v) end
        c.GetData=function(self)return copy(self.data) end
        c.RestorePayload=function(self,s)self.PayloadJson=s;self.data=_HttpService:JSONDecode(s) end
        c:Store(data);return c
    end
    local q=component({quests={}})
    local a=component({achievements={a={state='COMPLETABLE'},b={state='COMPLETABLE'},c={state='COMPLETABLE'}}})
    local r=component({gold=0})
    -- Components own native transient tables (_T); request-unit tracking keeps its state there.
    local manager={LoadComplete=true,LoadSucceeded=true,_T={}}
    local saves,fail=0,false
    manager.MarkDomainsDirty=function()end
    manager.SaveDomainsAtomicAndWait=function()saves=saves+1;return not fail end
    local components={PlayerQuestProgressComponent=q,PlayerAchievementProgressComponent=a,PlayerResourceComponent=r,
        PlayerDBManagerComponent=manager,PlayerSaveCoordinatorComponent={WriteInProgress=false,_T={}}}
    local owner={GetComponent=function(self,name)return components[string.sub(name,8)] end}
    local p=setmetatable({},{__index=_ObjectiveProgressLogic})
    p.ApplyCycleReset=function()end;p.RefreshMilestones=function()end;p.IsAvailable=function()return true end
    p.BuildSnapshot=function()
        local rows={}
        for _,id in ipairs({'a','b','c'}) do table.insert(rows,{objectiveId=id,kind='ACHIEVEMENT',state=a.data.achievements[id].state}) end
        return rows
    end
    _OperationalFlagLogic={IsFeatureEnabled=function()return true end}
    _ObjectiveCatalogLogic={EnsureLoaded=function()return true end,Objectives={}}
    for _,id in ipairs({'a','b','c'}) do _ObjectiveCatalogLogic.Objectives[id]={kind='ACHIEVEMENT',rewardJson=_HttpService:JSONEncode({id=id})} end
    _UtcSchedulePolicyLogic={NowUtcMs=function()return 1 end}
    _ResourceLedgerDomainLogic={ReadAttachmentItems=function(self,v)return v end,Classify=function()return {ok=true} end}
    _ResourceLedgerSupportLogic={Grant=function(self,res,inv,key,items)
        local data=res:GetData();data.gold=data.gold+10;res:Store(data)
        return {ok=items.id~='b',code='TEST_REWARD_REJECTED'}
    end}
    local result=p:ClaimAll(owner,'ACHIEVEMENT','first')
    check(result.code=='PARTIAL_FAILURE' and saves==1 and r.data.gold==20,'successful subset saved once')
    check(a.data.achievements.b.state=='COMPLETABLE' and a.data.achievements.a.state=='CLAIMED','failed item rolled back independently')
    p:ClaimAll(owner,'ACHIEVEMENT','duplicate')
    check(saves==1 and r.data.gold==20,'repeat bulk does not repay claimed rewards')
    a:Store({achievements={a={state='COMPLETABLE'},b={state='COMPLETABLE'},c={state='COMPLETABLE'}}});r:Store({gold=0})
    fail=true;result=p:ClaimAll(owner,'ACHIEVEMENT','save-fail')
    check(not result.ok and result.code=='SAVE_FAILED' and r.data.gold==0,'failed final save restores all rewards')
    check(a.data.achievements.a.state=='COMPLETABLE' and a.data.achievements.c.state=='COMPLETABLE','failed final save restores claims')
    fail=false;p:ClaimAll(owner,'ACHIEVEMENT','retry')
    check(r.data.gold==20 and saves==3,'retry after failed save pays once with one write')
    _HttpService=savedHttp
end
do
    local c={DomainGenerations={}}
    local manager={RequestReady=true,LoadAttempt=1}
    local bridge={Entity={GetComponent=function(self,name)if name=='script.PlayerDBManagerComponent' then return manager else return c end end}}
    local f=_GameRequestBridgeComponent.BuildSnapshotDomainStamp
    local before=f(bridge)
    c.DomainGenerations[_PersistenceDomainRegistryLogic.QuestProgressKey]=1
    check(f(bridge)==before,'objective-only progress preserves full snapshot')
    c.DomainGenerations[_PersistenceDomainRegistryLogic.ResourcesKey]=1
    check(f(bridge)~=before,'actual resource mutation invalidates full snapshot')
    manager.RequestReady=false
    check(f(bridge)=='','unready owner cannot certify cache')
end
do
    local m=_TransferMarketLogic
    local state={version=1,listings={old={state='DELETED',sellerProfileCode='seller'},pending={state='AWARDED'},active={state='LISTED'}},
        listingOrder={'old','pending','active'},appliedOps={['release:seller:one']='old'},bidOperations={},
        refunds={buyer={{listingId='pending',state='PENDING',dueDateUtcMs=1}}},acquisitions={},mails={buyer={{dueDateUtcMs=1}}}}
    local retired=m:PlanRetiredListings(state)
    check(#retired==1 and retired[1].listingId=='old','pending and live listings excluded from cleanup')
    -- Archives always go to DataStorage now (no Maker in-memory branch, 2026-10-10); this port is that storage.
    local records={}
    local function port(scope) return {
        GetAndWait=function(self,key) local v=records[scope..'|'..key]; if v==nil then return 1000002,nil end; return 0,v end,
        BatchSetAndWait=function(self,values)
            local keys={}
            for k,v in pairs(values) do records[scope..'|'..k]=v; table.insert(keys,k) end
            return 0,keys
        end} end
    _DataStorageService={GetGlobalDataStorage=function() return port('') end,
        GetUserDataStorage=function(_,profile) return port(profile) end}
    local storage=setmetatable({},{__index=_TransferMarketStorageLogic})
    storage.EnsurePolicy=function()return true end
    check(storage:ArchiveRetiredRecords(retired).ok,'terminal receipts archived first')
    check(storage:ReadRetiredRecord('seller',storage:RetiredReleaseKey('seller','release:seller:one')).record.listingId=='old','owner operation survives aggregate cleanup')
    check(storage:ReadRetiredRecord('','retired:old').record.state=='DELETED','terminal listing evidence survives')
    check(m:CompactRetiredState(state,retired,100),'cleanup changes aggregate')
    check(state.listings.old==nil and state.appliedOps['release:seller:one']==nil,'heavy terminal listing and live operation compacted')
    check(#state.refunds.buyer==1 and state.refunds.buyer[1].state=='PENDING','pending refund never expires during cleanup')
    check(state.mails.buyer==nil and state.listings.active~=nil,'expired notice removed, active listing preserved')
    check(storage:ReadRetiredRecord('other','mr:one').missing,'archive scoped to owner')
    state.bidOperations.bad={fingerprint='{}'}
    check(#m:PlanRetiredListings(state)==0,'malformed bid receipt fails cleanup closed')
end
do
    local application=_TransferMarketApplicationLogic
    local domain=_TransferMarketLogic
    local saved={version=1,listings={old={state='DELETED'},fresh={state='LISTED'}},listingOrder={'old','fresh'},
        appliedOps={},refunds={},acquisitions={},mails={},bidOperations={}}
    local cas,archives,fail,conflict=0,0,true,false
    _TransferMarketLogic=setmetatable({CreateState=function()return {} end,NormalizeState=function(self,s)return s end,
        ApplyAction=function(self,s)s.listings.fresh.state='DELETED';return {ok=true,state=s,mutated=true} end},{__index=domain})
    _TransferMarketStorageLogic={GetMaxCasRetries=function()return 2 end,LoadState=function()return {ok=true,state=copy(saved),token='1'} end,
        CloneJsonTable=function(self,s)return copy(s) end,IsDurableRelease=function()return false end,
        ArchiveRetiredRecords=function(self,records)
            archives=archives+1
            check(#records==1 and records[1].listingId=='old','only previously committed terminal facts archived')
            return {ok=not fail,code='ARCHIVE_FAILED'}
        end,
        CompareAndSwap=function(self,token,s)
            cas=cas+1
            if conflict then conflict=false;return {ok=false,conflict=true} end
            saved=copy(s);return {ok=true}
        end}
    _SharedStoragePolicyCatalogLogic={WaitBeforeCasRetry=function()end}
    DateTime={UtcNow={Elapsed=100}}
    local result=application:ExecuteMarketCommand('REFRESH',{})
    check(not result.ok and cas==0 and saved.listings.old~=nil,'archive failure cannot delete live records')
    fail=false;conflict=true;result=application:ExecuteMarketCommand('REFRESH',{})
    check(result.ok and cas==2 and archives==3,'CAS conflict retries archive safely against fresh state')
    check(saved.listings.old==nil and saved.listings.fresh.state=='DELETED','new terminal result waits until next committed cleanup')
end
