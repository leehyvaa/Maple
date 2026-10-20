"""League RPC -> authored queue/app/UoW/native RAM fault evidence.

Reuses the League ACK fixture's synthetic, expanded JSON profile. Native storage,
clock, identity/readiness, catalog/season projection and AddGoldOnce are explicit
ports; RPC/auth/queue, League state, UoW, coordinator and recovery execute source.
This is neither SDK/Maker execution nor a complete a23 account round trip.
"""
from pathlib import Path
import json
import os
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.msw.tests.league import league_ack_persistence_regression as fixture
from mlua_test_harness import method_bodies, lower_continue, lower_compound_assignments

LIVE_BASE = "a23a64a6a1805e506e95f4705924e4008c46e1fd"


class LeagueHandlerPhases(unittest.TestCase):
    def setUp(self):
        fixture.LeagueAckPersistenceRegression.setUp(self)
        self.h.load_class("LeagueApplicationLogic", {"PickRewardChest"})
        self.h.load_class("GameRequestBridgeLeagueLogic")
        self.h.load_class("GameRequestBridgeSupportLogic")
        self.h.load_class("GameRequestBridgeComponent", {
            "ValidateCaller", "EncodeJsonSafe", "SendTrackedResult",
            "StageObservedResult", "FinalizeObservedResult", "PublishObservedCandidate",
            "PruneObservedResults", "FindObservedResult"})
        self.lua.execute("""
            owner.Id='league-rpc-evidence';owner.PlayerComponent.UserId='fixture-user'
            manager.Entity=owner;manager.UnsafeSession=false;manager._T={}
            manager.BlockUnsafeSaves=function()blockedCalls=blockedCalls+1 end
            manager.CapturePersistenceFailure=function()end
            _UtilLogic.ElapsedSeconds=1;expectedErrors=0;blockedCalls=0;kicks=0
            _UserService.GetUserEntityByUserId=function(_,id)
                return id=='fixture-user' and not departed and owner or nil end
            _UserService.KickUser=function()kicks=kicks+1 end
            _ProjectReadinessLogic={EnsureReady=function()return true end}
            _OperationalRequestApplicationLogic={IsRequestAllowed=function()return not featureDisabled end}
            _OperatorRestrictionLogic={Check=function()return 'OK'end}
            _PersistenceDomainRegistryLogic.IsOperationUnavailable=function()return domainUnavailable end
            _PersistenceRuntimePolicyCatalogLogic.GetRequestRateLimitSpec=function()
                return {maxCalls=100,refillPerSecond=100}end
            _PersistenceRuntimePolicyCatalogLogic.GetClientLoadPollPolicy=function()return {}end
            flags={};_ResiliencePolicyLogic.IsEnabled=function(_,id)return flags[id]~=false end
            _ResilienceReportLogic={RecordCounter=function()end,ObserveResponse=function()end,Record=function()end}
            _PersistenceIncidentLogic={Begin=function()return 'league-rpc-incident'end,
                Finish=function()end,Notify=function()end,Record=function()end}
            _AccountMaintenanceOverlayLogic={ReceiveBackgroundRecovery=function()end}
            _ResourceLedgerCatalogLogic={GetStore=function()return 'GOLD'end}
            _LeagueRewardChestDomainLogic.MaxSlotCount=3
            bridge=setmetatable({Entity=owner,_T={},SecurityReady=true},{__index=_GameRequestBridgeComponent})
            identity={MatchesCurrentPlayer=function()return true end}
            local baseGet=owner.GetComponent
            owner.GetComponent=function(self,name)
                if name=='script.GameRequestBridgeComponent'then return bridge end
                if name=='script.PlayerIdentityComponent'then return identity end
                return baseGet(self,name)
            end
            resources.PayloadJson='{"gold":1000,"wallet":{},"appliedOps":{"old-receipt":true},"unknown":"keep"}'
            grantCalls=0
            resources.AddGoldOnce=function(self,id,amount)
                grantCalls=grantCalls+1
                if businessFault=='BEFORE_MEMORY'then error('synthetic grant preparation exception')end
                local data=self:GetData()
                assert(not data.appliedOps[id],'duplicate business grant')
                data.gold=data.gold+amount;data.appliedOps[id]=true
                self.PayloadJson=_HttpService:JSONEncode(data)
                if businessFault=='AFTER_MEMORY'then error('synthetic grant publication exception')end
                return {ok=true}
            end
            responses={};responseAttempts={};senderUserId='fixture-user'
            bridge.BuildSnapshotDomainStamp=function()return 'synthetic-domain-stamp'end
            bridge.ReceiveVersionedResult=function(_,op,ok,code,message,raw,version,id,stamp,user)
                assert(user=='fixture-user' and coordinator.OperationInProgress,
                    'response must execute inside actual account request')
                table.insert(responseAttempts,{operation=op,id=id,ok=ok,code=code})
                if replyFault=='THROW'then error('synthetic response exception')end
                if replyDelay then _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+replyDelay end
                local reply={operation=op,id=id,ok=ok,code=code,raw=raw,version=version}
                if replyFault=='DROP'then droppedReply=reply else table.insert(responses,reply)end
            end
            nativeCalls={};unexpectedNativeCalls=0;readCalls=0
            local nativeBatch,nativeAtomic=storage.BatchSetAndWait,storage.TransactSetByInfoAndWait
            local function record(method,plain)
                local count,bytes,credits=0,0,0
                for _,raw in pairs(plain)do
                    count=count+1;bytes=bytes+#raw;credits=credits+math.max(1,math.ceil(#raw/4000))
                end
                if method=='TransactSetByInfoAndWait'then credits=credits*2 end
                table.insert(nativeCalls,{method=method,keys=count,bytes=bytes,setCredits=credits,values=copy(plain)})
            end
            function submitNative(method,plain,apply)
                record(method,plain)
                if beforeNative then beforeNative()end
                if nativeFault=='REJECT'then return 1000005,{} end
                if nativeFault=='UNKNOWN'then return 1000001,{} end
                if nativeFault=='PARTIAL'then
                    local key=plain.Resources~=nil and 'Resources' or 'League'
                    stored[key]=plain[key]
                    return 1000006,{key}
                end
                local code,keys=apply()
                if nativeFault=='LOST_ACK'then return 1000001,{} end
                if nativeFault=='THROW_AFTER'then error('synthetic native exception after commit')end
                return code,keys
            end
            storage.BatchSetAndWait=function(self,plain)
                return submitNative('BatchSetAndWait',plain,function()return nativeBatch(self,plain)end)
            end
            storage.TransactSetByInfoAndWait=function(self,tagged)
                local plain={};for info,raw in pairs(tagged)do plain[info.Key]=raw end
                local code,keys=submitNative('TransactSetByInfoAndWait',plain,function()return nativeAtomic(self,tagged)end)
                if nativeFault=='PARTIAL'then
                    local infos={};for _,key in ipairs(keys)do table.insert(infos,{Key=key})end
                    return code,infos
                end
                return code,keys
            end
            storage.BatchGetAndWait=function(_,keys)
                readCalls=readCalls+1
                if readFault then return readFault,nil end
                local rows={}
                for _,key in ipairs(keys)do table.insert(rows,{KeyInfo={Key=key,
                    Version=stored[key]==nil and '*0' or 'stored'},Value=stored[key]})end
                return 0,{IsLastPage=true,GetCurrentPageDatas=function()return rows end}
            end
            setmetatable(storage,{__index=function(_,key)
                unexpectedNativeCalls=unexpectedNativeCalls+1;error('UNEXPECTED_STORAGE_API '..key)end})
            setmetatable(_DataStorageService,{__index=function(_,key)
                unexpectedNativeCalls=unexpectedNativeCalls+1;error('UNEXPECTED_SERVICE_API '..key)end})
            timers={};nextTimer=0
            _TimerService={SetTimerOnce=function(_,callback,delay)
                nextTimer=nextTimer+1;timers[nextTimer]={callback=callback,delay=delay};return nextTimer end,
                ClearTimer=function(_,id)timers[id]=nil end}
            wait=function(seconds)_UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+(seconds or 0)end
            function prepare(kind)
                local data=league:GetData()
                data.pendingSettlement.rewardChest.pickedSlot=kind=='PICK' and 0 or 2
                league:Store(data)
                coordinator:Initialize()
                stored.League=league.PayloadJson;stored.Resources=resources.PayloadJson;stored.Inventory=inventory.PayloadJson
                coordinator._T.accountLayout.physicalConfirmed=copy(stored)
                beforeLeague,beforeResources=league.PayloadJson,resources.PayloadJson
            end
            function invoke(kind,id)
                if kind=='PICK'then
                    _GameRequestBridgeLeagueLogic:RequestPickLeagueRewardChest(bridge,'after-chest',2,id)
                else _GameRequestBridgeLeagueLogic:RequestAcknowledgeLeagueSettlement(bridge,'after-chest',id)end
            end
            function recover()
                local timer=timers[coordinator.RecoveryTimerId]
                assert(timer~=nil,'recovery timer missing')
                timers[coordinator.RecoveryTimerId]=nil
                _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+timer.delay
                timer.callback()
            end
            function assertClean()
                assert(not coordinator.OperationInProgress and not coordinator.WriteInProgress)
                assert(next(_GameRequestBridgeSupportLogic._T.requestQueues or {})==nil)
                assert(bridge._T.authorizedRequestId=='' and bridge._T.activeOperation=='')
                assert(manager.RequestReady and manager.LoadSucceeded and blockedCalls==0 and kicks==0)
                assert(unexpectedNativeCalls==0)
                assert(#security_error_logs==expectedErrors,'unexpected error before fixture reset')
            end
        """)

    def tearDown(self):
        logs = list(self.lua.globals().security_error_logs.values())
        self.assertEqual(int(self.lua.globals().expectedErrors), len(logs), logs)
        self.assertTrue(all(message.startswith("DE-PERSIST ACCOUNT_OPERATION_EXCEPTION reason=Request")
                            or message.startswith("DE-PERSIST SAVE_EXCEPTION reason=LEAGUE_")
                            or message == "DE-PH3 PAYLOAD_CODEC_FAILED key=nil code=SYNTHETIC_PREFLIGHT_REJECTION"
                            for message in logs), logs)
        self.assertEqual(0, int(self.lua.globals().unexpectedNativeCalls))

    def test_actual_rpc_normal_and_duplicate_preserve_receipts_with_flags_on_and_off(self):
        for kind in ("PICK", "ACK"):
            for enabled in (False, True):
                with self.subTest(kind=kind, flags=enabled):
                    self.setUp()
                    self.lua.globals().kind = kind
                    self.lua.globals().enabled = enabled
                    self.lua.execute("""
                        for _,id in ipairs({'RESILIENCE_REQUEST_EXCEPTION_GUARD_ENABLED',
                            'RESILIENCE_RECHECK_ENABLED','RESILIENCE_ROLLFORWARD_ENABLED',
                            'RESILIENCE_LIVE_RELOAD_ENABLED'})do flags[id]=enabled end
                        prepare(kind);invoke(kind,'original-action')
                        assert(#responses==1 and responses[1].ok and responses[1].id=='original-action')
                        assert(#nativeCalls==1 and readCalls==0)
                        assert(nativeCalls[1].method==(kind=='PICK' and 'TransactSetByInfoAndWait' or 'BatchSetAndWait'))
                        assert(grantCalls==(kind=='PICK' and 1 or 0))
                        assert(league:GetData().unknown.keep=='legacy-value')
                        assert(resources:GetData().appliedOps['old-receipt'])
                        invoke(kind,'original-action')
                        assert(#nativeCalls==1 and readCalls==0 and responses[2].ok)
                        assert(_HttpService:JSONDecode(responses[2].raw).duplicate==true)
                        assertClean()
                    """)
                    report_path = os.environ.get("DE_LEAGUE_RPC_CREDIT_REPORT")
                    if report_path:
                        calls = json.loads(self.lua.eval("""_HttpService:JSONEncode((function()
                            local rows={}
                            for _,row in ipairs(nativeCalls)do table.insert(rows,{method=row.method,
                                keys=row.keys,valueBytes=row.bytes,setCredits=row.setCredits})end
                            return rows
                        end)())"""))
                        with Path(report_path).open("a", encoding="utf-8") as stream:
                            stream.write(json.dumps({"kind": kind, "flagsEnabled": enabled,
                                "candidateOnly": True, "creditUnitBytes": 4000, "nativeCalls": calls,
                                "getCalls": int(self.lua.globals().readCalls),
                                "unexpectedNativeCalls": int(self.lua.globals().unexpectedNativeCalls),
                                "scope": "synthetic expanded JSON; no season reward; same-ID duplicate included"
                            }, sort_keys=True) + "\n")

    def test_actual_rpc_validation_and_prewrite_rejection_do_not_change_originals(self):
        for kind in ("PICK", "ACK"):
            with self.subTest(kind=kind):
                self.setUp()
                self.lua.globals().kind = kind
                self.lua.execute("""
                    prepare(kind)
                    senderUserId='foreign';invoke(kind,'foreign-action');assert(#responses==0)
                    senderUserId='fixture-user';featureDisabled=true
                    invoke(kind,'disabled-action');assert(responses[1].code=='FEATURE_DISABLED')
                    featureDisabled=false;domainUnavailable=true
                    invoke(kind,'isolated-action');assert(responses[2].code=='PERSISTENCE_DOMAIN_UNAVAILABLE')
                    domainUnavailable=false
                    _PersistenceDomainRegistryLogic.CollectPayloadsResult=function()
                        return {ok=false,code='SYNTHETIC_PREFLIGHT_REJECTION'}end
                    expectedErrors=1;invoke(kind,'prewrite-action')
                    assert(#nativeCalls==0 and readCalls==0)
                    assert(stored.League==beforeLeague and stored.Resources==beforeResources)
                    assert(league.PayloadJson==beforeLeague and resources.PayloadJson==beforeResources)
                    assert(not responses[#responses].ok and responses[#responses].id=='prewrite-action')
                    assertClean()
                """)

    def test_actual_rpc_explicit_native_rejection_preserves_prior_same_domain_dirty(self):
        for kind in ("PICK", "ACK"):
            with self.subTest(kind=kind):
                self.setUp()
                self.lua.globals().kind = kind
                self.lua.execute("""
                    prepare(kind)
                    local data=league:GetData();data.unknown.priorDirty='earned-before-request';league:Store(data)
                    coordinator:MarkDomainDirty('League')
                    local memory=league.PayloadJson;local generation=coordinator.DomainGenerations.League
                    nativeFault='REJECT';invoke(kind,'rejected-action')
                    assert(#nativeCalls==1 and readCalls==0 and not responses[1].ok)
                    assert(stored.League==beforeLeague and stored.Resources==beforeResources)
                    assert(league.PayloadJson==memory and coordinator.DomainGenerations.League>=generation)
                    assert(coordinator.DomainGenerations.League>coordinator.SavedDomainGenerations.League)
                    nativeFault=nil;invoke(kind,'rejected-action')
                    assert(responses[2].ok and #nativeCalls==2)
                    assert(league:GetData().unknown.priorDirty=='earned-before-request')
                    assertClean()
                """)

    def test_actual_rpc_unknown_reconciles_frozen_transaction_without_business_replay(self):
        for kind in ("PICK", "ACK"):
            for fault in ("LOST_ACK", "UNKNOWN", "THROW_AFTER"):
                with self.subTest(kind=kind, fault=fault):
                    self.setUp()
                    self.lua.globals().kind = kind
                    self.lua.globals().nativeFault = fault
                    self.lua.execute("""
                        prepare(kind)
                        if nativeFault=='THROW_AFTER' and kind=='ACK'then expectedErrors=1 end
                        invoke(kind,'uncertain-action')
                        assert(#responses==1 and not responses[1].ok and responses[1].id=='uncertain-action')
                        assert(#nativeCalls==1 and readCalls==0)
                        assert(coordinator._T.pendingWriteRecovery~=nil)
                        assert(league.PayloadJson==beforeLeague and resources.PayloadJson==beforeResources)
                        assert(not bridge:FindObservedResult(kind=='PICK' and 'PickLeagueRewardChest'
                            or 'AcknowledgeLeagueSettlement','uncertain-action').known)
                        local grants=grantCalls;local fault=nativeFault
                        invoke(kind,'uncertain-action')
                        assert(#nativeCalls==1 and readCalls==0 and grantCalls==grants)
                        nativeFault=nil;recover()
                        assert(coordinator._T.pendingWriteRecovery==nil)
                        assert(readCalls==1 and #nativeCalls==(fault=='UNKNOWN' and 2 or 1))
                        if fault=='UNKNOWN'then
                            for key,raw in pairs(nativeCalls[1].values)do
                                assert(nativeCalls[2].values[key]==raw,'replay changed frozen bytes')
                            end
                            assert(nativeCalls[1].keys==nativeCalls[2].keys)
                        end
                        assert(grantCalls==grants)
                        if kind=='PICK'then
                            assert(resources:GetData().gold==2000 and resources:GetData().appliedOps['chest-original'])
                            assert(league:GetData().pendingSettlement.rewardChest.pickedActionId=='uncertain-action')
                        else assert(league:GetPendingSettlement()==nil)end
                        assert(resources:GetData().appliedOps['old-receipt'])
                        local count=#nativeCalls
                        invoke(kind,'uncertain-action')
                        assert(responses[#responses].ok and #nativeCalls==count and grantCalls==grants)
                        assert(_HttpService:JSONDecode(responses[#responses].raw).duplicate==true)
                        assertClean()
                    """)

    def test_actual_rpc_partial_ack_never_exposes_half_grant_or_replays_business(self):
        self.lua.execute("""
            prepare('PICK');nativeFault='PARTIAL';invoke('PICK','partial-action')
            assert(#nativeCalls==1 and readCalls==0 and grantCalls==1)
            assert(stored.Resources~=beforeResources and stored.League==beforeLeague)
            assert(resources.PayloadJson==beforeResources and league.PayloadJson==beforeLeague)
            local pending=coordinator._T.pendingWriteRecovery
            assert(pending~=nil and not responses[1].ok)
            nativeFault=nil;recover()
            assert(readCalls==1 and #nativeCalls==1 and grantCalls==1)
            assert(coordinator._T.pendingWriteRecovery==pending and manager.RequestReady)
            assert(not coordinator:CanWriteDomains({'League','Resources'}))
            invoke('PICK','partial-action')
            assert(not responses[#responses].ok and #nativeCalls==1 and grantCalls==1)
            assert(not bridge:FindObservedResult('PickLeagueRewardChest','partial-action').known)
            assertClean()
        """)
        self.setUp()
        self.lua.execute("""
            prepare('ACK');nativeFault='PARTIAL';invoke('ACK','partial-ack-action')
            assert(#nativeCalls==1 and readCalls==0 and grantCalls==0)
            assert(stored.League~=beforeLeague and league.PayloadJson==beforeLeague)
            assert(coordinator._T.pendingWriteRecovery~=nil and not responses[1].ok)
            nativeFault=nil;recover()
            assert(readCalls==1 and #nativeCalls==1 and coordinator._T.pendingWriteRecovery==nil)
            assert(league:GetPendingSettlement()==nil)
            invoke('ACK','partial-ack-action')
            assert(responses[#responses].ok and #nativeCalls==1 and grantCalls==0)
            assertClean()
        """)

    def test_actual_rpc_kill_switch_stops_new_rechecks_and_releases_after_verified_on(self):
        for kind in ("PICK", "ACK"):
            with self.subTest(kind=kind):
                self.setUp()
                self.lua.globals().kind = kind
                self.lua.execute("""
                    prepare(kind);nativeFault='LOST_ACK';invoke(kind,'switch-action')
                    local pending=coordinator._T.pendingWriteRecovery
                    local timer=timers[coordinator.RecoveryTimerId];assert(timer~=nil)
                    flags.RESILIENCE_RECHECK_ENABLED=false
                    _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+timer.delay;timer.callback()
                    assert(readCalls==0 and #nativeCalls==1 and coordinator._T.pendingWriteRecovery==pending)
                    assert(not coordinator:CanWriteDomains({'League'}))
                    flags.RESILIENCE_RECHECK_ENABLED=true
                    coordinator:ScheduleWriteRecovery();recover()
                    assert(readCalls==1 and #nativeCalls==1 and coordinator._T.pendingWriteRecovery==nil)
                    invoke(kind,'switch-action')
                    assert(responses[#responses].ok and #nativeCalls==1)
                    assertClean()
                """)

    def test_actual_rpc_business_exception_restores_pre_request_dirty_memory_without_write(self):
        for fault in ("BEFORE_MEMORY", "AFTER_MEMORY"):
            with self.subTest(fault=fault):
                self.setUp()
                self.lua.globals().businessFault = fault
                self.lua.execute("""
                    prepare('PICK')
                    local value=resources:GetData();value.gold=value.gold+30
                    resources.PayloadJson=_HttpService:JSONEncode(value)
                    coordinator:MarkDomainDirty('Resources')
                    inventory.PayloadJson='{"unrelatedProgress":4}'
                    coordinator:MarkDomainDirty('Inventory')
                    local resourceMemory,inventoryMemory=resources.PayloadJson,inventory.PayloadJson
                    local resourceGeneration=coordinator.DomainGenerations.Resources
                    local inventoryGeneration=coordinator.DomainGenerations.Inventory
                    expectedErrors=1;invoke('PICK','precommit-throw-action')
                    assert(#nativeCalls==0 and readCalls==0 and #responses==0)
                    assert(resources.PayloadJson==resourceMemory and inventory.PayloadJson==inventoryMemory)
                    assert(coordinator.DomainGenerations.Resources==resourceGeneration)
                    assert(coordinator.DomainGenerations.Inventory==inventoryGeneration)
                    assert(stored.Resources==beforeResources and stored.League==beforeLeague)
                    assert(not bridge:FindObservedResult('PickLeagueRewardChest','precommit-throw-action').known)
                    assertClean()
                """)

    def test_rpc_saved_league_record_survives_actual_a23_component_read_store_and_new_read(self):
        relative = "RootDesk/MyDesk/League/State/PlayerLeagueComponent.mlua"
        source = subprocess.check_output(["git", "show", f"{LIVE_BASE}:{relative}"], cwd=ROOT).decode("utf-8-sig")
        for kind in ("PICK", "ACK"):
            with self.subTest(kind=kind):
                self.setUp()
                self.lua.globals().kind = kind
                self.lua.execute("prepare(kind);invoke(kind,'rollback-action');assert(responses[1].ok)")
                expected = json.loads(self.lua.globals().stored["League"])
                self.lua.execute("oldLeagueType={}")
                for method, parameters, body in method_bodies(source):
                    args = [part.strip().split()[-1] for part in parameters.split(",") if part.strip()]
                    body = lower_continue(lower_compound_assignments(body))
                    self.lua.execute(f'function oldLeagueType:{method}({",".join(args)})\n{body}\nend')
                self.lua.execute("""
                    oldLeague=setmetatable({Entity=owner,CachedJson='',_T={}},{__index=oldLeagueType})
                    oldLeague:Hydrate(stored.League)
                    oldLeague:Store(oldLeague:GetData())
                    rollbackLeagueRaw=oldLeague.PayloadJson
                    league:Hydrate(rollbackLeagueRaw)
                    league:Store(league:GetData())
                    assertClean()
                """)
                old_saved = json.loads(self.lua.globals().rollbackLeagueRaw)
                new_saved = json.loads(self.lua.globals().league.PayloadJson)
                self.assertEqual(expected["dataVersion"] + 1, old_saved["dataVersion"])
                self.assertEqual(expected["dataVersion"] + 2, new_saved["dataVersion"])
                for value in (expected, old_saved, new_saved):
                    value.pop("dataVersion")
                self.assertEqual(expected, old_saved)
                self.assertEqual(expected, new_saved)
                self.assertEqual(1, len(self.lua.globals().nativeCalls))
                self.assertEqual(0, self.lua.globals().readCalls)

    def test_actual_rpc_post_commit_reply_exception_drop_and_delay_never_regrant(self):
        for kind in ("PICK", "ACK"):
            for fault in ("THROW", "DROP", "DELAY"):
                with self.subTest(kind=kind, reply=fault):
                    self.setUp()
                    self.lua.globals().kind = kind
                    self.lua.globals().replyFault = fault
                    self.lua.execute("""
                        prepare(kind)
                        if replyFault=='THROW'then expectedErrors=1 end
                        if replyFault=='DELAY'then replyDelay=30 end
                        invoke(kind,'reply-action')
                        assert(#nativeCalls==1 and readCalls==0)
                        assert(responseAttempts[1].id=='reply-action' and responseAttempts[1].ok)
                        assert(stored.League==league.PayloadJson and stored.Resources==resources.PayloadJson)
                        assert(coordinator._T.pendingWriteRecovery==nil)
                        local proof=bridge:FindObservedResult(kind=='PICK' and 'PickLeagueRewardChest'
                            or 'AcknowledgeLeagueSettlement','reply-action')
                        assert(proof.known==(replyFault~='THROW'),'a reply exception cannot publish optimistic proof')
                        local grants=grantCalls;replyFault=nil;replyDelay=nil
                        invoke(kind,'reply-action')
                        assert(responses[#responses].ok and responses[#responses].id=='reply-action')
                        assert(#nativeCalls==1 and readCalls==0 and grantCalls==grants)
                        assert(_HttpService:JSONDecode(responses[#responses].raw).duplicate==true)
                        assertClean()
                    """)

    def test_actual_rpc_native_yield_queues_same_id_and_foreign_caller_is_ignored(self):
        for kind in ("PICK", "ACK"):
            with self.subTest(kind=kind):
                self.setUp()
                self.lua.globals().kind = kind
                self.lua.execute("""
                    prepare(kind)
                    beforeNative=function()
                        beforeNative=nil
                        assert(coordinator.OperationInProgress and coordinator.WriteInProgress)
                        invoke(kind,'queued-action')
                        senderUserId='foreign';invoke(kind,'foreign-during-write');senderUserId='fixture-user'
                        assert(#responses==0)
                    end
                    invoke(kind,'queued-action')
                    assert(#nativeCalls==1 and readCalls==0 and #responses==2)
                    assert(responses[1].id=='queued-action' and responses[2].id=='queued-action')
                    assert(responses[1].ok and responses[2].ok)
                    assert(_HttpService:JSONDecode(responses[2].raw).duplicate==true)
                    assert(grantCalls==(kind=='PICK' and 1 or 0))
                    assertClean()
                """)

    def test_actual_rpc_pending_then_flush_on_leave_blocks_late_recovery_and_retransmission(self):
        for kind in ("PICK", "ACK"):
            with self.subTest(kind=kind):
                self.setUp()
                self.lua.globals().kind = kind
                self.lua.execute("""
                    prepare(kind);nativeFault='LOST_ACK';invoke(kind,'leave-action')
                    local pending=coordinator._T.pendingWriteRecovery
                    assert(pending~=nil)
                    local callback=timers[coordinator.RecoveryTimerId].callback
                    local savedLeague,savedResource=stored.League,stored.Resources
                    assert(not coordinator:FlushOnLeave({}) and coordinator.Closing)
                    _GameRequestBridgeSupportLogic:ReleaseRequestState(owner)
                    departed=true;invoke(kind,'leave-action')
                    _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+1000;callback()
                    assert(#nativeCalls==1 and readCalls==0)
                    assert(stored.League==savedLeague and stored.Resources==savedResource)
                    assert(coordinator._T.pendingWriteRecovery==pending)
                    assert(#responseAttempts==1 and blockedCalls==0 and kicks==0)
                    assert(next(_GameRequestBridgeSupportLogic._T.requestQueues or {})==nil)
                    assert(#security_error_logs==0 and unexpectedNativeCalls==0)
                """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
