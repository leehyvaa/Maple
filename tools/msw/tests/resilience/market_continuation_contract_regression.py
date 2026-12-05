"""Existing market business joined to real account UoW/native-boundary recovery.

Synthetic released-shaped inputs only. Market domain/CAS/parts and account
coordinator/recovery run authored methods. JSON, time, Entity, catalogs, payload
collection and peripheral roster/presentation ports are explicit host substitutes.
No live DB, Maker runtime, periodic-budget or all-handler PASS claim.
"""
from pathlib import Path
import csv
import json
import subprocess
import sys
import unittest

ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw/tests/economy'))
import market_transaction_invariants_regression as fixture
import mlua_test_harness as parser


class MarketContinuationContracts(unittest.TestCase):
    def setUp(self):
        fixture.MarketTransactionInvariantsRegression.setUp(self)
        for name in ("PlayerSaveCoordinatorComponent","PersistenceWriteRecoveryLogic",
                     "PersistenceRecoveryStepLogic","LiveOpsJournalStorageLogic",
                     "ResilienceRequestDomainPolicyLogic"):
            self.h.load_class(name)
        self.h.load_class("PlayerDBManagerComponent",{
            "SaveDomainsAtomicAndWait","HoldUnconfirmedWrite","ResumeConfirmedWriteRecovery",
            "CapturePersistenceFailure","BlockUnsafeSaves","HandleTerminalLoadFailure"})
        self.h.load_class("PersistenceCompositionLogic",{"InstallResilienceRecoveryPorts"})
        self.lua.execute("""
            _PersistenceCompositionLogic:InstallResilienceRecoveryPorts()
            _UtilLogic.ElapsedSeconds=0
            flags={};_ResiliencePolicyLogic={IsEnabled=function(_,id)return flags[id]~=false end}
            _PersistenceIncidentLogic={Begin=function()return 'synthetic-market-incident'end,Notify=function()end,Record=function()end}
            _ResilienceReportLogic={Record=function()end,RecordCounter=function()end}
            marketKeys={'Resources','Characters','PendingJobs','Inventory','Squads','GeneralMail'}
            _PersistenceDomainRegistryLogic.GetStorageKeys=function()return marketKeys end
            _PersistenceDomainRegistryLogic.CollectPayloadsResult=function(_,who,keys)
                assert(who==owner);local values={}
                for _,key in ipairs(keys)do
                    values[key]=who:GetComponent(_PersistenceDomainRegistryLogic:GetDescriptor(key).componentType).PayloadJson
                end
                return {ok=true,values=values}
            end
            _PersistenceDomainRegistryLogic.DecodePayloads=function(_,values,keys)
                local decoded={};for _,key in ipairs(keys)do
                    if values[key]~=nil then assert(type(_HttpService:JSONDecode(values[key]))=='table')end
                    decoded[key]=values[key]
                end
                return {ok=true,values=decoded}
            end
            coordinator=_PlayerSaveCoordinatorComponent;coordinator.Entity=owner;coordinator._T={}
            owner.components['script.PlayerSaveCoordinatorComponent']=coordinator
            manager.Entity=owner;manager._T={};manager.SaveDomainsAtomicAndWait=nil
            setmetatable(manager,{__index=_PlayerDBManagerComponent})
            manager.MarkDomainsDirty=function(_,keys)coordinator:MarkDomainsDirty(keys)end
            manager.EnsureAutosaveTimer=function()end
            manager.LoadComplete=true;manager.LoadSucceeded=true;manager.RequestReady=true;manager.UnsafeSession=false
            owner.components['script.GameRequestBridgeComponent']={_T={}}
            for _,comp in pairs(owner.components)do comp.Entity=owner;comp._T=comp._T or {} end
            flags.RESILIENCE_FAULT_INJECTION_ENABLED=false
            -- Recovery reads skip the Maker-only RAM fault fixture outside Maker play (be2e932d6).
            Environment.IsMakerPlay=function()return false end
            Environment.IsPublishedPlay=function()return true end
            accountWrites=0;accountReads=0;unexpectedNative=0;submissions={}
            nativeMode='ACK';commitNative=true;failReason='';confirmCode=0;kicks=0
            userArchive['owner-profile']={}
            for _,key in ipairs(marketKeys)do
                userArchive['owner-profile'][key]=owner:GetComponent(_PersistenceDomainRegistryLogic:GetDescriptor(key).componentType).PayloadJson
            end
            function stored()return userArchive['owner-profile']end
            DataStorageKeyInfo=function(key,version,tag)return {Key=key,Version=version,Tag=tag}end
            local function unexpected(method)
                unexpectedNative=unexpectedNative+1;error('UNEXPECTED_NATIVE:'..tostring(method))
            end
            local originalGetUser=_DataStorageService.GetUserDataStorage
            nativeUser=setmetatable({},{__index=function(_,name)return unexpected(name)end})
            nativeUser.GetAndWait=function(_,key)
                accountReads=accountReads+1
                if confirmCode~=0 then return confirmCode,'' end
                local value=stored()[key]
                return value~=nil and 0 or 1000002,value
            end
            nativeUser.BatchGetAndWait=function(_,keys)
                accountReads=accountReads+1
                if confirmCode~=0 then return confirmCode,nil end
                local rows={};for _,key in ipairs(keys)do
                    if stored()[key]~=nil then table.insert(rows,{KeyInfo={Key=key,Version='known'},Value=stored()[key]})end
                end
                return 0,{IsLastPage=true,GetCurrentPageDatas=function()return rows end}
            end
            nativeUser.TransactSetByInfoAndWait=function(_,tagged)
                accountWrites=accountWrites+1
                local values,keys={},{}
                local injecting=failReason=='' or manager._T.persistenceOperation==failReason
                for info,raw in pairs(tagged)do
                    values[info.Key]=raw;table.insert(keys,info)
                    if not injecting or commitNative then stored()[info.Key]=raw end
                end
                table.insert(submissions,values)
                if onAccountWrite then onAccountWrite(manager._T.persistenceOperation) end
                if injecting and nativeMode=='PARTIAL_ACK' then return 0,{}end
                if injecting and nativeMode~='ACK' then return tonumber(nativeMode),{}end
                return 0,keys
            end
            nativeUser.TransactSetAndWait=function(_,values)
                local tagged={};for key,raw in pairs(values)do tagged[DataStorageKeyInfo(key,'','')]=raw end
                return nativeUser:TransactSetByInfoAndWait(tagged)
            end
            _DataStorageService.GetUserDataStorage=function(_,profile)
                if profile=='owner-profile' then return nativeUser end
                return originalGetUser(nil,profile)
            end
            _UserService={UserEntities={Values={owner}},KickUser=function()kicks=kicks+1 end}
            timerSequence=0;scheduledTimers={}
            _TimerService={SetTimerOnce=function(_,callback,delay)
                timerSequence=timerSequence+1
                scheduledTimers[timerSequence]={callback=callback,delay=delay}
                return timerSequence
            end,ClearTimer=function(_,id)scheduledTimers[id]=nil end}
            coordinator._T.accountLayout={bundles={},confirmed=copy(stored()),physicalConfirmed=copy(stored())}
            coordinator:Initialize()
            function writeTick()
                local pendingWrite=coordinator._T.pendingWriteRecovery;assert(pendingWrite~=nil,'no pending account write')
                coordinator:ScheduleWriteRecovery()
                local id=coordinator.RecoveryTimerId;local timer=scheduledTimers[id]
                assert(timer~=nil,'no automatic write recovery timer')
                scheduledTimers[id]=nil
                _UtilLogic.ElapsedSeconds=math.max(pendingWrite.nextCheckAt,_UtilLogic.ElapsedSeconds+timer.delay)
                timer.callback()
            end
            function businessTick(family)
                local work=coordinator._T.pendingBusinessContinuations and coordinator._T.pendingBusinessContinuations[family]
                assert(work~=nil,'no automatic continuation:'..family)
                coordinator:ScheduleWriteRecovery()
                local id=coordinator.RecoveryTimerId;local timer=scheduledTimers[id]
                assert(timer~=nil,'no automatic business recovery timer')
                scheduledTimers[id]=nil
                _UtilLogic.ElapsedSeconds=math.max(work.nextCheckAt,_UtilLogic.ElapsedSeconds+timer.delay)
                timer.callback()
            end
            function invokeBid(id,amount)
                return coordinator:RunAccountOperation('RequestPlaceTransferBid',false,function()
                    return app:PlaceBid(owner,'listing:active',amount,id)
                end)
            end
            function invokeClaim(id)
                return coordinator:RunAccountOperation('RequestClaimMarketAcquisition',false,function()
                    return app:ClaimMarketAcquisition(owner,id)
                end)
            end
            function invokeRelease()
                return coordinator:RunAccountOperation('RequestReleaseCharacter',false,function()
                    return app:ReleaseCharacter(owner,'C1',characters:GetData().dataVersion,'original-release')
                end)
            end
            function assertReady()
                assert(manager.RequestReady and manager.LoadComplete and manager.LoadSucceeded and not manager.UnsafeSession)
                assert(not coordinator.OperationInProgress and not coordinator.WriteInProgress and kicks==0)
            end
            function seedBid()
                setGlobalState(market:CreateState());seedSystem('listing:active','LISTED')
                local data=resources:GetData();data.gold=100000
                resources:RestorePayload(_HttpService:JSONEncode(data));stored().Resources=resources.PayloadJson
                coordinator._T.accountLayout.confirmed.Resources=resources.PayloadJson
                coordinator._T.accountLayout.physicalConfirmed.Resources=resources.PayloadJson
                return intentFor(9001,'owner-profile','listing:active',500)
            end
        """)

    def tearDown(self):
        self.assertEqual(self.lua.globals().unexpectedNative,0)

    def test_unknown_bid_debit_resumes_account_and_shared_receipt_without_second_debit(self):
        for committed in (True,False):
            with self.subTest(committed=committed):
                self.setUp();self.lua.globals().commitNative=committed
                self.lua.globals().wasCommitted=committed
                self.lua.execute("""
                    local id=seedBid();nativeMode='1000001'
                    local before=resources:GetData().gold;local result=invokeBid(id,500)
                    assert(not result.ok and resources:GetData().gold==before)
                    assert(accountWrites==1 and coordinator._T.pendingWriteRecovery~=nil);assertReady()
                    local frozen=submissions[1]
                    nativeMode='ACK';commitNative=true;writeTick()
                    assert(accountWrites==(wasCommitted and 1 or 2))
                    if not wasCommitted then for key,raw in pairs(frozen)do assert(submissions[2][key]==raw)end end
                    assert(resources:GetData().gold==before-500)
                    businessTick('MARKET_BIDS')
                    assert(#_PlayerResourceMarketDomainLogic:PendingBids(resources:GetData())==0)
                    assert(readState().listings['listing:active'].currentBid==500)
                    assert(resources:GetData().gold==before-500 and coordinator._T.pendingBusinessContinuations.MARKET_BIDS==nil)
                    local writes=accountWrites
                    assert(invokeBid(id,500).ok and accountWrites==writes and resources:GetData().gold==before-500)
                    assertReady()
                """)
                self.tearDown()

    def test_unknown_refund_resumes_only_ack_after_exact_account_confirmation(self):
        self.lua.execute("""
            local before=resources:GetData().gold
            local foreign=readState().refunds['foreign-profile'][1].amount
            nativeMode='1000001'
            local result=invokeClaim(refundId)
            assert(not result.ok and resources:GetData().gold==before and accountWrites==1)
            assert(readState().refunds['owner-profile'][1].state=='PENDING');assertReady()
            nativeMode='ACK';writeTick();assert(resources:GetData().gold==before+3000)
            businessTick('MARKET_ENTITLEMENTS')
            assert(#(readState().refunds['owner-profile'] or {})==0)
            assert(readState().refunds['foreign-profile'][1].amount==foreign)
            assert(resources:GetData().gold==before+3000)
            local writes=accountWrites;assert(invokeClaim(refundId).ok)
            assert(resources:GetData().gold==before+3000 and accountWrites==writes);assertReady()
        """)

    def test_acknowledged_refund_with_shared_failure_registers_automatic_continuation(self):
        self.lua.execute("""
            local before=resources:GetData().gold
            local original=globalStorage.UpdateAndWait
            globalStorage.UpdateAndWait=function(self,key,expected,replacement)
                -- Defer only ACK_ENTITLEMENTS; the account grant is already confirmed.
                local incoming=_HttpService:JSONDecode(replacement)
                if failSharedAck and incoming~=nil then return 1000004,'' end
                return original(self,key,expected,replacement)
            end
            failSharedAck=true
            local result=invokeClaim(refundId)
            assert(resources:GetData().gold==before+3000 and coordinator._T.pendingWriteRecovery==nil)
            assert(readState().refunds['owner-profile'][1].state=='PENDING')
            assert(coordinator._T.pendingBusinessContinuations
                and coordinator._T.pendingBusinessContinuations.MARKET_ENTITLEMENTS~=nil,
                'confirmed account reward with failed shared ACK has no automatic continuation')
            failSharedAck=false;businessTick('MARKET_ENTITLEMENTS')
            assert(#(readState().refunds['owner-profile'] or {})==0 and resources:GetData().gold==before+3000)
            assertReady()
        """)

    def test_acknowledged_bid_then_shared_outage_resumes_original_bid_automatically(self):
        self.lua.execute("""
            local id=seedBid();local before=resources:GetData().gold
            onAccountWrite=function(reason)if reason=='MARKET_BID_DEBIT'then globalUpdateCode=1000004 end end
            local result=invokeBid(id,500)
            assert(not result.ok and resources:GetData().gold==before-500)
            assert(coordinator._T.pendingWriteRecovery==nil)
            assert(coordinator._T.pendingBusinessContinuations.MARKET_BIDS~=nil)
            local entry=resources:GetData().financialOps['market-bid:'..id]
            assert(entry.status=='DEBITED' and readState().listings['listing:active'].currentBid==0)
            onAccountWrite=nil;globalUpdateCode=0;businessTick('MARKET_BIDS')
            assert(resources:GetData().gold==before-500 and readState().listings['listing:active'].currentBid==500)
            assert(#_PlayerResourceMarketDomainLogic:PendingBids(resources:GetData())==0);assertReady()
        """)

    def test_release_unknown_account_write_and_shared_outage_keep_one_removal(self):
        # 2026-10-21: a release no longer lists the member, so a shared-market outage cannot affect it and an
        # unknown account write resumes the frozen save; a retry reports the saved release without paying again.
        for mode in ("UNKNOWN","SHARED_OUTAGE"):
            with self.subTest(mode=mode):
                self.setUp();self.lua.globals().releaseMode=mode
                self.lua.execute("""
                    setGlobalState(market:CreateState())
                    local before=resources:GetData().gold;local original=characters.PayloadJson
                    local shared=globalUpdates
                    if releaseMode=='UNKNOWN' then nativeMode='1000001'
                    else onAccountWrite=function(reason)if reason=='MARKET_RELEASE'then globalUpdateCode=1000004 end end end
                    local result=invokeRelease()
                    if releaseMode=='UNKNOWN' then
                        assert(not result.ok)
                        assert(characters.PayloadJson==original and resources:GetData().gold==before)
                        assert(coordinator._T.pendingWriteRecovery~=nil)
                        nativeMode='ACK';writeTick()
                    else
                        assert(result.ok,result.code)
                    end
                    assert(characters:FindCharacter('C1')==nil and resources:GetData().gold>before)
                    local paid=resources:GetData().gold
                    assert(#pending:GetMarketReleaseOutbox()==0 and globalUpdates==shared,'release never writes the market')
                    onAccountWrite=nil;globalUpdateCode=0
                    local continuation=coordinator._T.pendingBusinessContinuations
                    if continuation~=nil and continuation.MARKET_RELEASES~=nil then businessTick('MARKET_RELEASES') end
                    assert(characters:FindCharacter('C1')==nil and resources:GetData().gold==paid)
                    local writes=accountWrites
                    local retry=invokeRelease()
                    assert(retry.ok and accountWrites==writes and resources:GetData().gold==paid)
                    assertReady()
                """)
                self.tearDown()

    def install_real_acquisition(self):
        self.h.load_class("CharacterDomainLogic",{"SanitizeTransferCharacter","IsSupportedLevelVersion"})
        self.h.load_class("CharacterDataComponent",{"ImportFromMarket","ValidateCharacter",
            "FindMarketAcquisitionReceipt","FindMarketCharacterByAssetId","AcknowledgeMarketAcquisitions"})
        self.h.load_class("SkillGrowthRuleCatalogLogic",{"GetMaximumPowerScoreLevel"})
        with (ROOT/'RootDesk/MyDesk/Data/Catalogs/SkillPowerScoreData.csv').open(encoding='utf-8-sig',newline='') as stream:
            scores={r['sourceKind']+':'+r['sourceKey']:int(r['powerScore'])
                    for r in csv.DictReader(stream)if r['enabled']=='true'}
        self.lua.globals()._SkillGrowthRuleCatalogLogic.PowerScores=self.lua.table_from(scores)
        self.lua.execute("""
            _SkillGrowthRuleCatalogLogic.EnsureLoaded=function()return true end
            _CharacterDomainLogic.ResolveDisplayName=function(_,c)return c.displayName or 'fixture'end
            _CharacterLifecycleCatalogLogic={GetLifecycleRule=function()return {promotionPotentialCap=100}end}
            _UniqueSkillEvolutionCatalogLogic={ValidateOwnership=function()return 'OK'end}
            setmetatable(characters,{__index=_CharacterDataComponent})
            characters.FindMarketAcquisitionReceipt=nil;characters.FindMarketCharacterByAssetId=nil
            characters.AcknowledgeMarketAcquisitions=nil
            inventory.EnsureMarketCharacterSlots=function()return {ok=true,mutated=false}end
            local npc={schemaVersion=2,characterId='NPC_739897_1',templateId='CHAR_GUARDIAN',displayName='fixture',
                level=20,levelVersion=2,exp=0,overflowExp=0,promotion=1,potential=89,ability=6,
                stats={str=1,agi=1,int=1,vit=1,sense=1,luck=1},
                uniqueSkillId='unique_v2_flurry_s1',uniqueSkillLevel=2,
                skillSlots={slot1='',slot2='',slot3='',slot4='',slot5=''},growthPolicy={kind='BALANCED'},appearance={},
                injury={severity='NONE',healCompleteAtUtcMs=0},runLockId='',instructorId='',equipmentVersion=0,retired=false}
            local state=market:CreateState()
            state.acquisitions['owner-profile']={{entitlementId='acquire:winning',listingId='winning',
                state='PENDING',awardedAtUtcMs=1000,character=npc}}
            state.refunds['foreign-profile']={{entitlementId='refund:foreign',listingId='foreign',amount=7000,state='PENDING'}}
            setGlobalState(state)
            function acquisitionCount()
                local count=0;for _,c in ipairs(characters:GetData().characters)do if c.marketAssetId=='winning'then count=count+1 end end
                return count
            end
        """)

    def test_won_member_unknown_import_then_shared_ack_never_reimports_or_loses_foreign_refund(self):
        self.install_real_acquisition()
        self.lua.execute("""
            nativeMode='1000001';local result=invokeClaim('acquire:winning')
            assert(not result.ok and acquisitionCount()==0 and coordinator._T.pendingWriteRecovery~=nil)
            local saved=_HttpService:JSONDecode(stored().Characters)
            assert(saved.marketAcquisitionReceipts['acquire:winning']~=nil)
            nativeMode='ACK';writeTick();assert(acquisitionCount()==1)
            businessTick('MARKET_ENTITLEMENTS')
            assert(acquisitionCount()==1 and #(readState().acquisitions['owner-profile'] or {})==0)
            assert(readState().refunds['foreign-profile'][1].amount==7000)
            local writes=accountWrites;assert(invokeClaim('acquire:winning').ok and acquisitionCount()==1)
            assert(accountWrites==writes);assertReady()
        """)

    def fresh_hydrated_owner(self, real_acquisition=False):
        """A fresh host owner hydrated from confirmed strings, not full Maker login."""
        current=self.lua
        account=json.loads(current.eval("_HttpService:JSONEncode(stored())"))
        parts=json.loads(current.eval("_HttpService:JSONEncode(globalArchive)"))
        raw=current.globals().globalRaw
        cold=MarketContinuationContracts();cold.setUp()
        if real_acquisition:
            cold.install_real_acquisition()
        cold.lua.globals().recoveredAccount=cold.lua.table_from(account)
        cold.lua.globals().globalArchive=cold.lua.table_from(parts)
        cold.lua.globals().globalRaw=raw
        cold.lua.execute("""
            userArchive['owner-profile']=recoveredAccount
            for _,key in ipairs(marketKeys)do
                local comp=owner:GetComponent(_PersistenceDomainRegistryLogic:GetDescriptor(key).componentType)
                comp:RestorePayload(recoveredAccount[key])
            end
            coordinator._T={};coordinator.RecoveryTimerId=0;manager._T={}
            coordinator._T.accountLayout={bundles={},confirmed=copy(recoveredAccount),physicalConfirmed=copy(recoveredAccount)}
            coordinator:Initialize();scheduledTimers={}
        """)
        return cold

    def test_fresh_hydrated_owner_discovers_saved_bid_refund_and_release_without_native_scan(self):
        for kind in ("BID","REFUND","RELEASE","WIN"):
            with self.subTest(kind=kind):
                self.setUp();self.lua.globals().recoveryKind=kind
                if kind=="WIN":self.install_real_acquisition()
                self.lua.execute("""
                    if recoveryKind=='BID' then
                        local id=seedBid()
                        onAccountWrite=function(reason)if reason=='MARKET_BID_DEBIT'then globalUpdateCode=1000004 end end
                        assert(not invokeBid(id,500).ok)
                    elseif recoveryKind=='REFUND' then
                        onAccountWrite=function(reason)if reason=='MARKET_ENTITLEMENTS'then globalUpdateCode=1000004 end end
                        invokeClaim(refundId)
                    elseif recoveryKind=='WIN' then
                        onAccountWrite=function(reason)if reason=='MARKET_ENTITLEMENTS'then globalUpdateCode=1000004 end end
                        invokeClaim('acquire:winning')
                    else
                        -- 2026-10-21: a row the former release flow saved; the fresh owner acks it without publishing.
                        setGlobalState(market:CreateState());seedRelease('listing:legacy','owner-profile','RELEASE_PENDING')
                        assert(enqueue('listing:legacy','legacy-release').ok)
                        stored().PendingJobs=pending.PayloadJson
                        coordinator._T.accountLayout.confirmed.PendingJobs=pending.PayloadJson
                        coordinator._T.accountLayout.physicalConfirmed.PendingJobs=pending.PayloadJson
                    end
                    assert(coordinator._T.pendingWriteRecovery==nil);assertReady()
                """)
                gold=self.lua.eval("resources:GetData().gold")
                cold=self.fresh_hydrated_owner(real_acquisition=kind=="WIN")
                cold.lua.globals().recoveryKind=kind;cold.lua.globals().expectedGold=gold
                cold.lua.execute("""
                    local reads,writes=accountReads+globalReads,accountWrites+globalUpdates
                    coordinator:OnUpdate(1)
                    assert(accountReads+globalReads==reads and accountWrites+globalUpdates==writes,
                        'discovery must inspect hydrated memory without native scan')
                    local family=recoveryKind=='BID' and 'MARKET_BIDS'
                        or ((recoveryKind=='REFUND' or recoveryKind=='WIN') and 'MARKET_ENTITLEMENTS' or 'MARKET_RELEASES')
                    businessTick(family)
                    assert(resources:GetData().gold==expectedGold)
                    assert(coordinator._T.pendingBusinessContinuations[family]==nil)
                    if recoveryKind=='BID'then assert(#_PlayerResourceMarketDomainLogic:PendingBids(resources:GetData())==0)
                    elseif recoveryKind=='REFUND'then assert(#(readState().refunds['owner-profile'] or {})==0)
                    elseif recoveryKind=='WIN'then
                        assert(acquisitionCount()==1 and #(readState().acquisitions['owner-profile'] or {})==0)
                        assert(characters:GetData().marketAcquisitionReceipts['acquire:winning']==nil)
                    else
                        assert(#pending:GetMarketReleaseOutbox()==0 and characters:FindCharacter('C1')~=nil)
                        assert(readState().listings['listing:legacy'].state=='RELEASE_PENDING','the ack publishes nothing')
                    end
                    assertReady()
                """)
                cold.tearDown();self.tearDown()

    def test_healthy_discovery_and_repeated_frames_add_no_native_calls_or_recovery_work(self):
        self.lua.execute("""
            local reads,writes=accountReads+globalReads,accountWrites+globalUpdates
            local originals=copy(stored())
            for i=1,20 do coordinator:OnUpdate(1)end
            assert(accountReads+globalReads==reads and accountWrites+globalUpdates==writes)
            assert(coordinator.RecoveryTimerId==0 and next(coordinator._T.pendingBusinessContinuations or {})==nil)
            for key,raw in pairs(originals)do assert(stored()[key]==raw)end
            assertReady()
        """)

    def test_confirmation_read_failure_keeps_original_bid_and_blocks_shared_submission_until_proven(self):
        self.lua.execute("""
            local id=seedBid();local original=resources.PayloadJson
            nativeMode='1000001';assert(not invokeBid(id,500).ok)
            local frozen=coordinator._T.pendingWriteRecovery
            local writes,updates=accountWrites,globalUpdates
            confirmCode=1000006;writeTick()
            assert(coordinator._T.pendingWriteRecovery==frozen and resources.PayloadJson==original)
            assert(accountWrites==writes and globalUpdates==updates)
            assert(not coordinator._T.pendingBusinessContinuations or coordinator._T.pendingBusinessContinuations.MARKET_BIDS==nil)
            assertReady()
            confirmCode=0;nativeMode='ACK';writeTick();businessTick('MARKET_BIDS')
            assert(resources:GetData().gold==99500 and readState().listings['listing:active'].currentBid==500)
            assertReady()
        """)

    def test_discovery_skips_dirty_isolated_and_off_work_without_forgetting_existing_receipts(self):
        self.lua.execute("""
            onAccountWrite=function(reason)if reason=='MARKET_ENTITLEMENTS'then globalUpdateCode=1000004 end end
            invokeClaim(refundId);local receipt=resources:GetData().appliedOps[refundId]
            assert(type(receipt)=='table' and receipt.marketAckPending)
            coordinator._T.pendingBusinessContinuations={};coordinator.RecoveryTimerId=0;scheduledTimers={}
            coordinator._T.marketContinuationDiscovery=nil
            coordinator.DomainGenerations.Resources=coordinator.SavedDomainGenerations.Resources+1
            local reads=accountReads+globalReads
            coordinator:OnUpdate(1)
            assert(not coordinator._T.pendingBusinessContinuations.MARKET_ENTITLEMENTS)
            coordinator.DomainGenerations.Resources=coordinator.SavedDomainGenerations.Resources
            coordinator._T.isolatedDomains={Resources='synthetic-protection'};coordinator:OnUpdate(1)
            assert(not coordinator._T.pendingBusinessContinuations.MARKET_ENTITLEMENTS)
            coordinator._T.isolatedDomains={}
            flags.RESILIENCE_RECHECK_ENABLED=false;flags.RESILIENCE_ROLLFORWARD_ENABLED=false
            coordinator:OnUpdate(1)
            assert(coordinator._T.pendingBusinessContinuations.MARKET_ENTITLEMENTS~=nil)
            assert(coordinator.RecoveryTimerId==0 and accountReads+globalReads==reads)
            assert(resources:GetData().appliedOps[refundId].marketAckPending)
            onAccountWrite=nil;globalUpdateCode=0
            flags.RESILIENCE_RECHECK_ENABLED=true;flags.RESILIENCE_ROLLFORWARD_ENABLED=true
            coordinator:OnUpdate(1);businessTick('MARKET_ENTITLEMENTS')
            assert(resources:GetData().gold==4000 and #(readState().refunds['owner-profile'] or {})==0);assertReady()
        """)

    def test_released_a23_shared_writer_conflict_preserves_peer_right_during_current_refund_ack(self):
        path="RootDesk/MyDesk/Market/Storage/TransferMarketStorageLogic.mlua"
        source=subprocess.check_output(["git","show","a23a64a6:"+path],cwd=ROOT).decode("utf-8-sig")
        released=self.lua.table_from({"StorageName":self.lua.globals().storage.StorageName,
            "StateKey":self.lua.globals().storage.StateKey,"MaxCasRetries":3,"_T":self.lua.table()})
        for name,params,body in parser.method_bodies(source):
            names=[p.strip().split()[-1]for p in params.split(",")if p.strip()]
            lowered=parser.lower_continue(parser.lower_compound_assignments(body))
            released[name]=self.lua.eval("function(self"+(", "+", ".join(names)if names else "")+")\n"+lowered+"\nend")
        self.lua.globals().releasedMarketStorage=released
        self.lua.execute("""
            local oldLoad=releasedMarketStorage:LoadState(nil);assert(oldLoad.ok)
            local original=globalStorage.UpdateAndWait
            local injected=false
            globalStorage.UpdateAndWait=function(self,key,expected,replacement)
                if not injected then
                    injected=true
                    local peer=releasedMarketStorage:LoadState(nil);assert(peer.ok)
                    peer.state.refunds['mixed-old-peer']={{entitlementId='refund:mixed-old-peer',listingId='old-peer',
                        amount=8123,state='PENDING'}}
                    peer.state.version=peer.state.version+1
                    assert(releasedMarketStorage:CompareAndSwap(peer.token,peer.state).ok)
                end
                return original(self,key,expected,replacement)
            end
            nativeMode='1000001';assert(not invokeClaim(refundId).ok)
            nativeMode='ACK';writeTick();businessTick('MARKET_ENTITLEMENTS')
            local result=readState()
            assert(result.refunds['mixed-old-peer'][1].amount==8123)
            assert(#(result.refunds['owner-profile'] or {})==0 and resources:GetData().gold==4000)
            local again=releasedMarketStorage:LoadState(nil);assert(again.ok)
            assert(again.state.refunds['mixed-old-peer'][1].amount==8123)
            assert(#(again.state.refunds['owner-profile'] or {})==0)
            assert(injected and coordinator._T.pendingBusinessContinuations.MARKET_ENTITLEMENTS==nil);assertReady()
        """)


if __name__=="__main__":
    unittest.main()
