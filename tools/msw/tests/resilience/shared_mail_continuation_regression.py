"""Mail business + actual UoW/coordinator/native-boundary recovery, offline only.

Reuses the campaign fixture's public mailbox/resource seed and native JSON,
clock, entity/catalog/collection ports. Account writes and confirmation reads
execute the authored coordinator/pipeline; shared queue CAS compares exact bytes.
No external storage, live account, Maker, or remote transport is accessed.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.msw.tests.economy import campaign_revoke_regression as campaign_fixture


class SharedMailContinuationTests(unittest.TestCase):
    def setUp(self):
        campaign_fixture.CampaignRevokeRegression.setUp(self)
        for name in ("PersonalMailDeliveryLogic", "PersonalMailQueueStorageLogic",
                     "PersistenceWriteRecoveryLogic", "PersistenceRecoveryStepLogic",
                     "LiveOpsJournalStorageLogic", "ResilienceRequestDomainPolicyLogic"):
            self.h.load_class(name)
        self.h.load_class("PlayerDBManagerComponent", {
            "HoldUnconfirmedWrite", "ResumeConfirmedWriteRecovery", "CapturePersistenceFailure",
            "SaveOperatorReceiptAndWait"})
        self.lua.execute("""
            personal=_PersonalMailDeliveryLogic
            components['script.GameRequestBridgeComponent']._T={}
            flags={};_ResiliencePolicyLogic={IsEnabled=function(_,id)return flags[id]~=false end}
            _PersistenceIncidentLogic={Begin=function()return 'synthetic-mail-incident'end,Notify=function()end,Record=function()end}
            _PersistenceDomainRegistryLogic.DecodePayloads=function(_,values,keys)
                local decoded={}
                for _,key in ipairs(keys)do
                    if values[key]~=nil then assert(type(_HttpService:JSONDecode(values[key]))=='table')end
                    decoded[key]=values[key]
                end
                return {ok=true,values=decoded}
            end
            resources.PrepareForPersistence=function()end -- Flush/catalog normalization is a fixture boundary.
            mail:Hydrate(mail:BuildDefaultPayload())
            persisted={GeneralMail=mail.PayloadJson,Resources=resources.PayloadJson}
            accountWrites=0;accountReads=0;queueReads=0;queueWrites=0;unexpectedNative=0
            nativeMode='ACK';commitNative=true;confirmCode=0;queueReadCode=0;queueWriteCode=0
            submissions={};confirmedKeys={};peerAppend=false;loseQueueAck=false;kicks=0
            _UserService.KickUser=function()kicks=kicks+1 end
            queueRaw=_HttpService:JSONEncode({schemaVersion=2,revision=1,deliveries={
                {deliveryId='first',templateId='TEST',deliverAtUtcMs=now}},receipts={schemaVersion=1}})
            originalQueue=queueRaw
            local function unexpected(name)
                unexpectedNative=unexpectedNative+1;error('UNEXPECTED_NATIVE:'..tostring(name))
            end
            userStore=setmetatable({},{__index=function(_,name)return unexpected(name)end})
            userStore.TransactSetByInfoAndWait=function(_,values)
                accountWrites=accountWrites+1
                local submitted,keys={},{}
                for info,raw in pairs(values)do
                    submitted[info.Key]=raw;table.insert(keys,info)
                    if commitNative then persisted[info.Key]=raw end
                end
                table.insert(submissions,submitted)
                if nativeMode=='PARTIAL_ACK' then return 0,{{Key='GeneralMail'}}end
                if nativeMode~='ACK' then return tonumber(nativeMode),{}end
                return 0,keys
            end
            userStore.TransactSetAndWait=function(_,values)
                local tagged={};for key,raw in pairs(values)do tagged[DataStorageKeyInfo(key,'','')]=raw end
                return userStore:TransactSetByInfoAndWait(tagged)
            end
            userStore.BatchGetAndWait=function(_,keys)
                accountReads=accountReads+1;confirmedKeys[#confirmedKeys+1]=keys
                if confirmCode~=0 then return confirmCode,nil end
                local rows={}
                for _,key in ipairs(keys)do
                    if persisted[key]~=nil then table.insert(rows,{KeyInfo={Key=key,Version='known'},Value=persisted[key]})end
                end
                return 0,{IsLastPage=true,GetCurrentPageDatas=function()return rows end}
            end
            queueStore=setmetatable({},{__index=function(_,name)return unexpected(name)end})
            queueStore.GetAndWait=function(_,key)
                assert(key=='recipient:recipient');queueReads=queueReads+1
                return queueReadCode,queueReadCode==0 and queueRaw or ''
            end
            queueStore.UpdateAndWait=function(_,key,expected,replacement)
                assert(key=='recipient:recipient');queueWrites=queueWrites+1
                local nextState=_HttpService:JSONDecode(replacement)
                local previous=_HttpService:JSONDecode(expected)
                local durable=_HttpService:JSONDecode(persisted.GeneralMail)
                for id in pairs(nextState.receipts)do
                    if id~='schemaVersion' and previous.receipts[id]==nil then
                        local receiptId=frozenIds and frozenIds[id] and id or 'personal:'..id
                        assert(durable.delivered[receiptId]~=nil,'shared ACK preceded durable delivery')
                    end
                end
                if peerAppend then
                    peerAppend=false
                    local peer=_HttpService:JSONDecode(queueRaw)
                    table.insert(peer.deliveries,{deliveryId='peer',templateId='TEST',deliverAtUtcMs=now+500000})
                    peer.revision=peer.revision+1;queueRaw=_HttpService:JSONEncode(peer)
                end
                if queueWriteCode~=0 then return queueWriteCode,'' end
                if expected~=queueRaw then return 2000000,queueRaw end
                queueRaw=replacement
                if loseQueueAck then loseQueueAck=false;return 1000004,'' end
                return 0,replacement
            end
            _DataStorageService=setmetatable({
                GetUserDataStorage=function(_,profile)assert(profile=='profile');return userStore end,
                GetGlobalDataStorage=function(_,name)
                    assert(name==personal.StorageName,'unexpected shared storage');return queueStore
                end
            },{__index=function(_,name)return unexpected(name)end})
            manager._T={};coordinator._T={};manager.UnsafeSession=false
            manager.EnsureAutosaveTimer=function()end
            _TimerService={SetTimerOnce=function(_,callback,delay)
                scheduled={callback=callback,delay=delay};return 1 end,ClearTimer=function()end}
            coordinator._T.accountLayout={bundles={},confirmed=copy(persisted),physicalConfirmed=copy(persisted)}
            coordinator:Initialize()
            function recoveryTick()
                local pending=coordinator._T.pendingWriteRecovery;assert(pending~=nil)
                _UtilLogic.ElapsedSeconds=pending.nextCheckAt;pending.rounds=pending.rounds+1
                coordinator:ResumeWriteRecovery(pending.incidentId)
            end
            function onlinePoll()
                _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+300
                personal:OnUpdate(300)
            end
            function ingest()
                return coordinator:RunAccountOperation('PERSONAL_MAIL_INGEST',false,function()
                    return personal:Ingest(owner,'recipient')
                end)
            end
            function claim(id)
                return coordinator:RunAccountOperation('RequestClaimGeneralMail',false,function()
                    return _GeneralMailLogic:Claim(owner,'mail:personal:first',id)
                end)
            end
            function assertReady()
                assert(manager.RequestReady and manager.LoadComplete and manager.LoadSucceeded and not manager.UnsafeSession)
                assert(not coordinator.WriteInProgress and not coordinator.OperationInProgress and kicks==0)
            end
            function assertDeliveredOnce()
                local box=_HttpService:JSONDecode(persisted.GeneralMail)
                assert(box.mails['mail:personal:first']~=nil)
                local count=0;for id in pairs(box.mails)do if id~='schemaVersion'then count=count+1 end end
                assert(count==1);assertReady()
            end
        """)

    def tearDown(self):
        self.assertEqual(self.lua.globals().unexpectedNative, 0,
                         "unexpected native IO was attempted inside a swallowed exception")

    def test_unknown_delivery_then_claim_recover_in_same_session_without_regrant(self):
        self.lua.execute("""
            local originalMailbox=mail.PayloadJson
            nativeMode='1000001';local result=ingest()
            assert(not result.ok and accountWrites==1 and accountReads==0 and queueWrites==0)
            assert(mail.PayloadJson==originalMailbox and queueRaw==originalQueue)
            assert(coordinator._T.pendingWriteRecovery~=nil);assertReady()
            assert(coordinator:CanWriteDomains({'Resources'}) and not coordinator:CanWriteDomains({'GeneralMail'}))
            local independent=coordinator:RunAccountOperation('RequestSetAudioSettings',false,function()
                return {ok=true,code='INDEPENDENT_GATE_PROBE'}
            end)
            assert(independent.ok and accountWrites==1 and accountReads==0)
            nativeMode='ACK';recoveryTick()
            assert(accountWrites==1 and accountReads==1);assertDeliveredOnce()
            peerAppend=true;onlinePoll()
            local q=_HttpService:JSONDecode(queueRaw)
            assert(q.receipts.first~=nil and #q.deliveries==1 and q.deliveries[1].deliveryId=='peer')
            assert(q.receipts.peer==nil);assertDeliveredOnce()
            local oldGold=resources:GetData().gold
            nativeMode='1000001';result=claim('original-claim')
            assert(not result.ok and resources:GetData().gold==oldGold)
            local pending=coordinator._T.pendingWriteRecovery;assert(pending~=nil)
            local writes=accountWrites
            result=claim('original-claim');assert(not result.ok and accountWrites==writes)
            nativeMode='ACK';recoveryTick()
            assert(resources:GetData().gold==oldGold+25)
            local durable=_HttpService:JSONDecode(persisted.GeneralMail)
            assert(durable.mails['mail:personal:first'].claimed and durable.claimed['mail:personal:first']~=nil)
            local journal
            for key,raw in pairs(persisted)do if string.sub(key,1,11)=='opsjournal:' then journal=journal or raw end end
            assert(journal~=nil)
            writes=accountWrites;local reads=accountReads
            assert(claim('original-claim').ok and claim('different-client-id').ok)
            assert(accountWrites==writes and accountReads==reads and resources:GetData().gold==oldGold+25)
            onlinePoll();assert(resources:GetData().gold==oldGold+25);assertDeliveredOnce()
        """)

    def test_uncommitted_delivery_replays_same_bytes_and_lost_shared_ack_never_redelivers(self):
        self.lua.execute("""
            nativeMode='1000001';commitNative=false
            assert(not ingest().ok and accountWrites==1 and queueWrites==0)
            assert(queueRaw==originalQueue)
            local original=submissions[1]
            nativeMode='ACK';commitNative=true;recoveryTick()
            assert(accountWrites==2 and accountReads==1)
            for key,raw in pairs(original)do assert(submissions[2][key]==raw)end
            loseQueueAck=true;onlinePoll()
            local q=_HttpService:JSONDecode(queueRaw)
            assert(q.receipts.first~=nil and #q.deliveries==0);assertDeliveredOnce()
            onlinePoll() -- Existing acknowledged-receipt compaction may persist once.
            local writes=accountWrites;local raw=persisted.GeneralMail
            onlinePoll();assert(accountWrites==writes and persisted.GeneralMail==raw);assertDeliveredOnce()
        """)

    def test_unknown_claim_not_committed_or_incomplete_ack_preserves_frozen_reward(self):
        for mode in ("UNCOMMITTED", "PARTIAL_ACK"):
            with self.subTest(mode=mode):
                self.setUp()
                self.lua.globals().claimMode=mode
                self.lua.execute("""
                    assert(ingest().ok);local before=resources:GetData().gold
                    nativeMode=claimMode=='PARTIAL_ACK' and 'PARTIAL_ACK' or '1000001'
                    commitNative=claimMode~='UNCOMMITTED'
                    local writes=accountWrites
                    assert(not claim('frozen-claim').ok and resources:GetData().gold==before)
                    local original=submissions[#submissions]
                    assert(coordinator._T.pendingWriteRecovery~=nil);assertReady()
                    nativeMode='ACK';commitNative=true;recoveryTick()
                    assert(resources:GetData().gold==before+25)
                    assert(accountWrites==writes+(claimMode=='UNCOMMITTED' and 2 or 1))
                    if claimMode=='UNCOMMITTED' then
                        for key,raw in pairs(original)do assert(submissions[#submissions][key]==raw)end
                    end
                    writes=accountWrites
                    assert(claim('frozen-claim').ok and claim('new-id').ok)
                    assert(accountWrites==writes and resources:GetData().gold==before+25)
                    assert(_HttpService:JSONDecode(persisted.GeneralMail).mails['mail:personal:first'].claimed)
                    assertReady()
                """)
                self.tearDown()

    def test_shared_inbox_failure_preserves_raw_and_recovers_by_existing_online_poll(self):
        for mode in ("TRANSIENT", "CORRUPT"):
            with self.subTest(mode=mode):
                self.setUp()
                self.lua.globals().inboxMode=mode
                self.lua.execute("""
                    local original=queueRaw;local box=persisted.GeneralMail;local wallet=persisted.Resources
                    if inboxMode=='TRANSIENT' then queueReadCode=1000005
                    else queueRaw='{"schemaVersion":999,"deliveries":[]}'end
                    local faulty=queueRaw
                    local result=ingest();assert(not result.ok)
                    assert(queueRaw==faulty and persisted.GeneralMail==box and persisted.Resources==wallet)
                    assert(accountWrites==0 and queueWrites==0 and coordinator._T.pendingWriteRecovery==nil)
                    assertReady()
                    assert(coordinator:CanWriteDomains({'Resources'}) and coordinator:CanWriteDomains({'GeneralMail'}))
                    queueReadCode=0;queueRaw=original;onlinePoll()
                    assertDeliveredOnce()
                    assert(_HttpService:JSONDecode(queueRaw).receipts.first~=nil)
                    onlinePoll() -- Existing ACK compaction is allowed; no delivered mail is removed.
                    local writes=accountWrites;onlinePoll()
                    assert(accountWrites==writes);assertDeliveredOnce()
                """)
                self.tearDown()

    def test_off_pending_confirmation_keeps_barrier_and_resumes_without_another_grant(self):
        self.lua.execute("""
            nativeMode='1000001';assert(not ingest().ok)
            local pending=coordinator._T.pendingWriteRecovery
            flags.RESILIENCE_RECHECK_ENABLED=false;flags.RESILIENCE_ROLLFORWARD_ENABLED=false
            assert(scheduled~=nil)
            _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+scheduled.delay
            scheduled.callback();onlinePoll()
            assert(coordinator._T.pendingWriteRecovery==pending and accountWrites==1 and accountReads==0 and queueWrites==0)
            assert(not coordinator:CanWriteDomains({'GeneralMail'}));assertReady()
            flags.RESILIENCE_RECHECK_ENABLED=true;flags.RESILIENCE_ROLLFORWARD_ENABLED=true
            nativeMode='ACK';coordinator:ScheduleWriteRecovery()
            _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+scheduled.delay
            scheduled.callback();onlinePoll()
            assert(coordinator._T.pendingWriteRecovery==nil and accountReads==1)
            assert(_HttpService:JSONDecode(queueRaw).receipts.first~=nil);assertDeliveredOnce()
        """)

    def test_failed_confirmation_and_closing_never_ack_or_replace_the_pending_delivery(self):
        self.lua.execute("""
            nativeMode='1000001';assert(not ingest().ok)
            local pending=coordinator._T.pendingWriteRecovery
            local old=mail.PayloadJson;confirmCode=1000006;recoveryTick();onlinePoll()
            assert(accountWrites==1 and accountReads==1 and queueWrites==0)
            assert(coordinator._T.pendingWriteRecovery==pending and mail.PayloadJson==old and queueRaw==originalQueue)
            assertReady()
            coordinator.Closing=true;confirmCode=0;recoveryTick();onlinePoll()
            assert(accountWrites==1 and accountReads==1 and queueWrites==0)
            assert(coordinator._T.pendingWriteRecovery==pending and mail.PayloadJson==old)
            coordinator.Closing=false;nativeMode='ACK';recoveryTick();onlinePoll()
            assert(accountReads==2 and _HttpService:JSONDecode(queueRaw).receipts.first~=nil)
            assertDeliveredOnce()
        """)

    def test_frozen_operator_delivery_and_claim_keep_native_target_receipts_through_unknown(self):
        for name in ("OperatorOperationStorageLogic", "OperatorOperationReceiptLogic",
                     "OperatorAccountFieldCatalogLogic"):
            self.h.load_class(name)
        self.lua.execute("""
            frozenIds={['frozen-first']=true};frozenBodyReads=0
            frozenBody=_HttpService:JSONEncode({kind='DE_OPERATOR_MAIL_PAYLOAD',schemaVersion=1,
                operationId='frozen-operation',targetUserId='recipient',targetProfileCode='profile',
                actorProfileCode='synthetic-operator',title='Public synthetic mail',message='Fixture',
                sender='Operator',retentionDays=7,sourceTemplateId='TEST',attachmentJson='{"items":{"gold":25}}'})
            queueRaw=_HttpService:JSONEncode({schemaVersion=2,revision=1,deliveries={
                {deliveryId='frozen-first',operationId='frozen-operation',payloadKind='FROZEN',
                 targetProfileCode='profile',deliverAtUtcMs=now}},receipts={schemaVersion=1}})
            originalQueue=queueRaw
            local queueHandle=_DataStorageService.GetGlobalDataStorage
            local operationName=_OperatorOperationStorageLogic:Name()
            _DataStorageService.GetGlobalDataStorage=function(self,name)
                if name==operationName then return {GetAndWait=function(_,key)
                    assert(key=='opmail:frozen-operation');frozenBodyReads=frozenBodyReads+1;return 0,frozenBody
                end} end
                return queueHandle(self,name)
            end
            _OperatorAccountAuditStorageLogic={Append=function()return {ok=true,code='OK'}end,
                EventKey=function()return 'synthetic-audit-event'end} -- Audit is outside this target/shared ACK test.
            nativeMode='1000001'
            assert(not ingest().ok and accountWrites==1 and queueWrites==0)
            local receiptKey='opsreceipt:v1:frozen-operation:MAIL_DELIVERED'
            assert(persisted[receiptKey]~=nil and coordinator._T.pendingWriteRecovery~=nil)
            assert(mail:GetData().mails['mail:frozen-first']==nil and queueRaw==originalQueue);assertReady()
            local receipt=persisted[receiptKey]
            nativeMode='ACK';recoveryTick();onlinePoll()
            assert(_HttpService:JSONDecode(queueRaw).receipts['frozen-first']~=nil)
            assert(persisted[receiptKey]==receipt and mail:GetData().mails['mail:frozen-first']~=nil)
            local before=resources:GetData().gold
            local function frozenClaim()
                return coordinator:RunAccountOperation('RequestClaimGeneralMail',false,function()
                    return _GeneralMailLogic:Claim(owner,'mail:frozen-first','original-frozen-claim')
                end)
            end
            nativeMode='1000001';assert(not frozenClaim().ok and resources:GetData().gold==before)
            local claimedKey='opsreceipt:v1:frozen-operation:CLAIMED'
            assert(persisted[claimedKey]~=nil);local claimed=persisted[claimedKey]
            nativeMode='ACK';recoveryTick()
            assert(resources:GetData().gold==before+25 and frozenClaim().ok)
            local writes=accountWrites;onlinePoll();local afterCompaction=accountWrites
            assert(frozenClaim().ok and accountWrites==afterCompaction)
            assert(persisted[receiptKey]==receipt and persisted[claimedKey]==claimed)
            assert(resources:GetData().gold==before+25 and afterCompaction>=writes);assertReady()
        """)


if __name__ == "__main__":
    unittest.main()
