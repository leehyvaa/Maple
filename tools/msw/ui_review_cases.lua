review_checks = 0
local function check(value, label)
    assert(value, label)
    review_checks = review_checks + 1
end
local coordinatorClass = _PlayerSaveCoordinatorComponent
local function account()
    local owner = {Id='review-owner'}
    local manager = {LoadComplete=true, LoadSucceeded=true, RequestReady=true, _T={}}
    -- Each component instance owns its native transient table (_T), as in Maker.
    local coordinator = setmetatable({Entity=owner, Closing=false, OperationInProgress=false, WriteInProgress=false, _T={}}, {__index=coordinatorClass})
    owner.GetComponent=function(self,name)
        if name=='script.PlayerDBManagerComponent' then return manager end
        if name=='script.PlayerSaveCoordinatorComponent' then return coordinator end
        if name=='script.PlayerResourceComponent' then return self.resources end
    end
    manager.BlockUnsafeSaves=function() manager.RequestReady=false; manager.LoadSucceeded=false end
    return owner,manager,coordinator
end

-- A purchase waits until settlement rollback/success finishes. No early durable side effect.
for _, settlementSucceeds in ipairs({false,true}) do
    local owner, manager, coordinator = account()
    local target = {PayloadJson='100'}
    target.RestorePayload=function(self,payload) self.PayloadJson=payload end
    owner.resources=target -- The participant is the owner's actual Resources aggregate, not an unrelated table.
    manager.MarkDomainsDirty=function() end
    local durable, crystal, receipt = '100', 10, false
    manager.SaveDomainsAtomicAndWait=function() if settlementSucceeds then durable=target.PayloadJson end; return settlementSucceeds end
    local settlement=coroutine.create(function()
        coordinator:RunAccountOperation('settlement',true,function()
            local unit=_PersistenceUnitOfWorkLogic:Begin(owner,{{target=target,domainKey='Resources'}})
            check(unit.ok,'settlement begins')
            target.PayloadJson='150'
            coroutine.yield()
            return _PersistenceUnitOfWorkLogic:Commit(unit,{reason='settlement'})
        end)
    end)
    check(coroutine.resume(settlement),'start yielding settlement')
    local ranTimer=false
    local timer=coordinator:RunAccountOperation('monthly',false,function() ranTimer=true; return {ok=true} end)
    check(not timer.ok and not ranTimer,'timer cannot commit unfinished settlement')
    check(not coordinator:SaveDirtyAndWait('periodic'),'autosave cannot leak unfinished memory')
    wait=function() coroutine.yield() end
    local purchase=coroutine.create(function()
        coordinator:RunAccountOperation('purchase',true,function()
            crystal=crystal+2; receipt=true; durable=target.PayloadJson
            return {ok=true}
        end)
    end)
    check(coroutine.resume(purchase) and not receipt,'purchase waits before receipt lookup and benefit')
    check(coroutine.resume(settlement),'settlement finishes')
    check(coroutine.resume(purchase),'purchase finishes')
    check(receipt and crystal==12 and durable==target.PayloadJson and durable==(settlementSucceeds and '150' or '100'), 'rollback cannot erase later paid benefit')
    check(not coordinator.OperationInProgress,'ownership released')
end

-- Leave waits for all account work and the current write, then recollects remaining dirty keys.
do
    local owner,manager,c=account()
    c.OperationInProgress=true; c.WriteInProgress=true
    local flushed=false
    c.WriteDirtyAndWait=function() flushed=true; return true end
    wait=function() coroutine.yield() end
    local leaving=coroutine.create(function() check(c:FlushOnLeave(),'leave flush succeeds') end)
    check(coroutine.resume(leaving) and c.Closing and not flushed,'leave waits')
    local called=false
    check(not c:RunAccountOperation('late',false,function() called=true end).ok and not called,'leave blocks new work')
    c.OperationInProgress=false
    check(coroutine.resume(leaving) and not flushed,'leave also waits for write')
    c.WriteInProgress=false
    check(coroutine.resume(leaving) and flushed,'leave flushes after drain')
end
do
    local _,manager,c=account()
    manager.RequestReady=false
    check(not c:SaveDirtyAndWait('bootstrap'),'autosave cannot publish unfinished login hooks')
    check(not c:RunAccountOperation('early',false,function() error('must not execute') end).ok,'hydrated is not ready')
    manager.RequestReady=true
    check(not c:RunAccountOperation('exception',false,function() error('test') end).ok and not c.OperationInProgress and not manager.RequestReady,'exception releases ownership and blocks unsafe saves')
end

do
    local sessions=_UIScreenRequestSessionLogic
    local s=sessions:Begin()
    check(sessions:Track(s,'ApplyEngravingRefine','first'),'track mutation')
    check(not sessions:Accept(s,'ApplyEngravingRefine','old'),'reject old reply')
    check(sessions:AdvanceTimeout(s,13) and not sessions:CanRequest(s),'timeout requires recovery')
    check(not sessions:Track(s,'ApplyEngravingRefine','second'),'no automatic fresh mutation')
    check(sessions:Track(s,'GetEngravingData','read'),'recovery can query')
    check(not sessions:Accept(s,'ApplyEngravingRefine','first'),'late mutation cannot unlock recovery')
    check(sessions:Accept(s,'GetEngravingData','read'),'matching recovery reply')
    check(not sessions:CanRequest(s),'failed read does not unlock mutation')
    sessions:ConfirmRecovery(s)
    check(sessions:CanRequest(s),'successful snapshot unlocks mutation')
    sessions:Close(s)
    check(not sessions:Track(s,'GetEngravingData','next'),'closed visit ignores work')
end

do
    local view={SessionActive=true,RequestPhase='LOADING:REFRESH',_T={dispatchReadId='current',dispatchReadScope='DISPATCH_MEMBERS'},Snapshot={original=true},SelectedGrade='LOWER',SelectedDetailCharacterId=''}
    view._T.dispatchSession = _UIScreenRequestSessionLogic:Begin()
    view.LoadCatalog=function()return true end
    view.ApplyMutationConfigs=_ExpeditionDispatchUILogic.ApplyMutationConfigs
    view.RefreshDungeonSelection=function() end -- Rendering port only; mutation normalization/replacement is authored.
    view.MutationConfigs=_MutationDifficultyPolicyLogic:NormalizeConfigMap({FOREST={monsterAtk=1}})
    view.SetStep=function(self,step) self.CurrentStep=step end
    view.StatusText={}
    _PresentationCopyCatalogLogic={Text=function()return '' end}
    _UIPresentationEventBusLogic={DecodeObject=function(self,payload)return payload end}
    local lifecycle=_ExpeditionDispatchLifecycleSupportLogic
    setmetatable(view,{__index=_ExpeditionDispatchUILogic})
    local context=view:BuildDispatchContext()
    lifecycle:Install('dispatch-review',context)
    -- 0c64c4058: the members read is owned like RequestDispatchData does (recovery owner + session).
    local recovery=_ExpeditionDispatchRequestRecoveryLogic
    recovery:Install(context)
    check(recovery:Track('GetDispatchData','current','DISPATCH_MEMBERS'),'members read tracked')
    lifecycle:ApplyDispatchRequestResult('dispatch-review',{Action='GetDispatchData'},{ok=true,clientActionId='old',payloadJson={dispatchOverview=true}})
    check(view.Snapshot.original and view.RequestPhase=='LOADING:REFRESH','old visit cannot consume members read')
    check(view.MutationConfigs.FOREST.monsterAtk==1,'old visit cannot alter mutation config')
    lifecycle:ApplyDispatchRequestResult('dispatch-review',{Action='GetDispatchData'},{ok=true,clientActionId='current',payloadJson={dispatchOverview=true}})
    check(view.Snapshot.original and view._T.dispatchReadId=='current','wrong projection scope ignored')
    check(view.MutationConfigs.FOREST.monsterAtk==1,'wrong projection cannot alter mutation config')
    local ownedPayload={dispatchOverview=false,inventory={},characters={1,2,3},mutationConfigs={schemaVersion=1,RUINS={monsterAtk=2}}}
    lifecycle:ApplyDispatchRequestResult('dispatch-review',{Action='GetDispatchData'},{ok=true,clientActionId='current',payloadJson=ownedPayload})
    check(view.CurrentStep=='MEMBERS' and #view.Snapshot.characters==3 and view._T.dispatchReadId=='','correct projection accepted once')
    check(view.MutationConfigs.FOREST==nil and view.MutationConfigs.RUINS.monsterAtk==2,'owned snapshot authoritatively replaces mutation config')
    ownedPayload.mutationConfigs.RUINS.monsterAtk=3
    check(view.MutationConfigs.RUINS.monsterAtk==2,'authored normalization detaches mutation config from payload')
    view.RequestPhase='LOADING:REFRESH'; view._T.dispatchReadId='next'; view._T.dispatchReadScope='DISPATCH_MEMBERS'
    check(recovery:Track('GetDispatchData','next','DISPATCH_MEMBERS'),'next dispatch read tracked')
    lifecycle:ApplyDispatchRequestResult('dispatch-review',{Action='GetDispatchData'},{ok=true,clientActionId='next',payloadJson={dispatchOverview=false,inventory={},characters={1},mutationConfigs={schemaVersion=1}}})
    check(view.MutationConfigs.RUINS==nil and view.MutationConfigs.schemaVersion==1,'empty authoritative map clears prior mutation theme')
end

do
    local progress=_ObjectiveProgressLogic
    local definition={enabled=true,kind='ACHIEVEMENT',factType='DUNGEON_CLEAR',targetValue=1,conditions={{factType='DUNGEON_CLEAR',progressKey='DUNGEON_CLEAR',targetValue=1,operator='AT_LEAST',dimensionKey='dungeonId',dimensionValue='ruins'}},repeatable=false}
    check(not progress:IsCounterMilestone(definition),'filtered goal is event driven')
    _ObjectiveCatalogLogic={Objectives={filtered=definition}}
    local q={quests={},facts={}}
    local a={achievements={},facts={DUNGEON_CLEAR=10},counterSchema=1}
    local owner={GetComponent=function()return nil end}
    progress:RefreshMilestones(owner,q,a)
    check(a.achievements.filtered.state~='COMPLETABLE' and a.achievements.filtered.value==0,'global counter cannot complete filtered goal')
    definition.conditions[1].dimensionKey=''; definition.conditions[1].dimensionValue=''
    check(progress:IsCounterMilestone(definition),'plain cumulative goal uses counter')
    definition.repeatable=true
    check(not progress:IsCounterMilestone(definition),'repeatable progress cannot be restored from lifetime count')
end

do
    local fx=_UIFloatingIconFxLogic
    fx.ActiveByOwner={owner={{clone={destroyed=true},drop=false}}}
    fx:OnUpdate(0.1)
    check(fx.ActiveByOwner.owner==nil,'completed floating effects leave frame loop')
end
do
    local state={listings={},listingOrder={}}
    for i=1,250 do
        local id='daily:'..i
        state.listings[id]={sourceType='SYSTEM_DAILY',state='DELETED',currentBid=0}
        table.insert(state.listingOrder,id)
    end
    state.listings.awarded={sourceType='SYSTEM_DAILY',state='AWARDED',currentBid=10}
    state.listings.player={sourceType='USER_RELEASE',state='DELETED'}
    state.listings.receipt={sourceType='SYSTEM_DAILY',state='DELETED',appliedOps={paid='retained'}}
    for _,id in ipairs({'awarded','player','receipt'}) do table.insert(state.listingOrder,id) end
    check(_TransferMarketLogic:PruneUnbidSystemListings(state) and #state.listingOrder==3,'unbid system rows bounded')
    check(state.listings.awarded and state.listings.player and state.listings.receipt,'rights and receipts retained')
    check(not _TransferMarketLogic:PruneUnbidSystemListings(state),'cleanup idempotent')
end
