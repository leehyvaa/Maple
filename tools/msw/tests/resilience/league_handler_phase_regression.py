"""League RPC -> authored queue/app/UoW/native RAM fault evidence.

Reuses the League ACK fixture's synthetic, expanded JSON profile. Native storage,
clock, identity/readiness, catalog/season projection and AddGoldOnce are explicit
ports; RPC/auth/queue, League state, UoW, coordinator and recovery execute source.
The separate release-compatibility class additionally executes a23/current
writers and cold loaders on one public13-domain seed. Neither suite proves SDK/
Maker execution, every gameplay validator, or all stored account shapes.
"""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.msw.tests.league import league_ack_persistence_regression as fixture
from mlua_test_harness import method_bodies, lower_continue, lower_compound_assignments
from tools.msw.tests.resilience import shop_native_recovery_regression as release_ports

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


class LeagueReleaseCompatibility(unittest.TestCase):
    """Public full-account codec/writer proof for a frozen GOLD chest and plain ACK.

    Actual RPC/app/UoW/Resources arithmetic/League validator and old/current
    persistence execute. Season rollover, display projection, identity, native
    storage/time and unrelated gameplay validators remain declared ports.
    """

    logical = release_ports.ShopReleaseCompatibility.logical

    @classmethod
    def setUpClass(cls):
        release_ports.ShopReleaseCompatibility.setUpClass.__func__(cls)
        cls.cold_measurements = []

    @classmethod
    def tearDownClass(cls):
        report = os.environ.get("DE_LEAGUE_RELEASE_REPORT")
        if report:
            Path(report).write_text(json.dumps({
                "release": LIVE_BASE, "nativeBillingMeasured": False,
                "normal": cls.measurements, "cold": cls.cold_measurements,
            }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        cls.old_tree.cleanup()

    def make_case(self, *, old=False, bundled=False, physical=None, kind="PICK", enabled=True):
        case = release_ports.ShopReleaseCompatibility.make_case(
            self, old=old, bundled=bundled, physical=physical)
        # The generic thirteen-domain fixture may attach its header validator to
        # an existing singleton; install the authored League type independently.
        case.h.classes.pop("PlayerLeagueComponent", None)
        for name in ("PlayerLeagueComponent", "LeagueTicketPolicyLogic", "LeagueRewardChestDomainLogic",
                     "LeagueSeasonRewardDomainLogic", "LeagueApplicationSupportLogic", "LeagueApplicationLogic",
                     "PlayerResourceComponent", "PlayerResourceSupportLogic", "GameRequestBridgeLeagueLogic"):
            case.h.load_class(name)
        case.h.load_class("GameRequestBridgeSupportLogic")
        case.h.load_class("GameRequestBridgeComponent", {"EncodeJsonSafe"})
        source = self.old_root if old else ROOT
        with (source / "RootDesk/MyDesk/Data/Catalogs/ResourceLedgerData.csv").open(
                encoding="utf-8-sig", newline="") as stream:
            stores = {row["itemId"]: row["store"] for row in release_ports.csv.DictReader(stream)}
        self.assertEqual(stores["gold"], "GOLD")
        case.lua.globals().leagueKind = kind
        case.lua.globals().leagueEnabled = enabled
        case.lua.execute("""
            local oldLeague=components['script.PlayerLeagueComponent']
            league=setmetatable({Entity=owner,_T={},CachedJson=''}, {__index=_PlayerLeagueComponent})
            league:Hydrate(oldLeague.PayloadJson);components['script.PlayerLeagueComponent']=league
            resources.AddGoldOnce=_PlayerResourceComponent.AddGoldOnce
            grantCalls=0;local grant=resources.AddGoldOnce
            resources.AddGoldOnce=function(self,...)
                grantCalls=grantCalls+1;return grant(self,...)
            end
            _LeagueApplicationLogic.ResolveDomains=function()return {league=league,resources=resources,inventory=inventory}end
            _LeagueApplicationLogic.ResolveProfile=function()return {}end
            _LeagueApplicationLogic.EnsureSeason=function()return {ok=true,mutated=false}end
            _LeagueCatalogLogic={EnsureLoaded=function()return true end,
                GetRuleInteger=function(_,key)return ({TICKET_MAX=10,TICKET_HOLD_MAX=20})[key] or 0 end}
            _ResourceLedgerCatalogLogic.GetStore=function(_,id)
                assert(id=='gold','this representative fixture accepts only the authored GOLD store')
                return 'GOLD'
            end
            _LeagueProjectionSupportLogic={BuildLeagueView=function()return {}end}
            _DiamondLeagueRegistrationLogic={FlushPublication=function()return {ok=true}end}
            _UtcSchedulePolicyLogic.NowUtcMs=function()return 1000 end
            if compat_physical==nil then
                local data=league:GetData()
                -- Reuse the C_USER_LEAVE_PENDING public pre-rolled chest shape.
                -- Season construction/rollover is explicitly outside this account-write comparison.
                data.pendingSettlement={schemaVersion=1,active=true,settlementId='released-league-settlement',
                    rewardChest={schemaVersion=1,grantOperationId='released-league-grant',pickedSlot=0,
                        slots={{slot=1,itemId='gold',amount=300},{slot=2,itemId='gold',amount=1000},
                            {slot=3,itemId='gold',amount=500}}}}
                league:Store(data)
                if leagueKind=='ACK'then
                    assert(resources:AddGoldOnce('released-league-grant',1000).ok)
                    local opened=league:GetData()
                    opened.pendingSettlement.rewardChest.pickedSlot=2
                    opened.pendingSettlement.rewardChest.pickedActionId='released-original-action'
                    opened.pendingSettlement.rewardChest.pickedAtUtcMs=1000
                    league:Store(opened)
                end
                assert(league:ValidatePayload())
                local raw={}
                for _,descriptor in ipairs(full_descriptors)do raw[descriptor.key]=components[descriptor.componentType].PayloadJson end
                local registry=_PersistenceDomainRegistryLogic
                local encoded=registry:EncodePayloads(raw);assert(encoded.ok,encoded.code)
                stored=copy(encoded.values)
                if compat_bundled then
                    local layout=_PersistenceAccountLayoutLogic;local previous=layout.EnableBundleMigrations
                    layout.EnableBundleMigrations=true
                    local packed=layout:Prepare({bundles={},confirmed=copy(stored),physicalConfirmed=copy(stored)},
                        encoded.values,registry:GetStorageKeys(),true)
                    layout.EnableBundleMigrations=previous;assert(packed.ok,packed.code);stored=packed.values
                end
                local expanded=_PersistenceAccountLayoutLogic:Expand(stored,registry:GetStorageKeys())
                assert(expanded.ok,expanded.code);coordinator._T.accountLayout=expanded.state
                compat_before=copy(stored)
            end
            coordinator.DomainGenerations.League=1;coordinator.SavedDomainGenerations.League=1
            coordinator.DomainGenerations.Resources=1;coordinator.SavedDomainGenerations.Resources=1
            for _,id in ipairs({'RESILIENCE_REQUEST_EXCEPTION_GUARD_ENABLED','RESILIENCE_RECHECK_ENABLED',
                'RESILIENCE_ROLLFORWARD_ENABLED','RESILIENCE_LIVE_RELOAD_ENABLED'})do flags[id]=leagueEnabled end
            leagueNativeMethods={}
            local transact=storage.TransactSetByInfoAndWait
            storage.TransactSetByInfoAndWait=function(self,values)
                table.insert(leagueNativeMethods,'TransactSetByInfoAndWait')
                return transact(self,values)
            end
            storage.BatchSetAndWait=function(_,values)
                table.insert(leagueNativeMethods,'BatchSetAndWait')
                writes=writes+1;local keys={}
                for key,raw in pairs(values)do
                    stored[key]=raw;table.insert(keys,key)
                    setBytes=setBytes+#raw;setCredits=setCredits+math.max(1,math.ceil(#raw/4000))
                end
                table.insert(submissions,copy(values));return 0,keys
            end
            tracked={};grantCalls=0
            bridge.EncodeJsonSafe=_GameRequestBridgeComponent.EncodeJsonSafe
            bridge.SendTrackedResult=function(_,operation,ok,code,message,raw,version,id,user)
                assert(user==owner.PlayerComponent.UserId and id=='released-original-action')
                table.insert(tracked,{operation=operation,ok=ok,code=code,raw=raw,id=id})
            end
            function leagueInvoke(kind)
                if kind=='PICK'then
                    _GameRequestBridgeLeagueLogic:RequestPickLeagueRewardChest(
                        bridge,'released-league-settlement',2,'released-original-action')
                else
                    _GameRequestBridgeLeagueLogic:RequestAcknowledgeLeagueSettlement(
                        bridge,'released-league-settlement','released-original-action')
                end
            end
        """)
        return case

    def metrics(self, case):
        measured = release_ports.ShopReleaseCompatibility.metrics(self, case)
        measured["nativeWriteCalls"] = measured.pop("nativeTransactions")
        measured["nativeMethods"] = list(case.lua.globals().leagueNativeMethods.values())
        return measured

    def assert_outcome(self, case, kind, before):
        stored = dict(case.lua.globals().stored.items())
        changed_keys = set(dict(case.lua.globals().submissions[1].items()))
        for key, raw in case.lua.globals().compat_before.items():
            if key not in changed_keys:
                self.assertTrue(stored[key] == raw, "unrelated physical original changed")
        after = self.logical(case, stored)
        expected = json.loads(json.dumps(before))
        league = expected["League"]
        league["dataVersion"] += 1
        if kind == "PICK":
            chest = league["pendingSettlement"]["rewardChest"]
            chest.update(pickedSlot=2, pickedAtUtcMs=1000, pickedActionId="released-original-action")
            expected["Resources"]["gold"] += 1000
            expected["Resources"]["appliedOps"]["released-league-grant"] = True
            expected["Resources"]["appliedOpOrder"].append("released-league-grant")
            expected["Resources"]["dataVersion"] += 1
        else:
            league["pendingSettlement"] = {"active": False}
            league["lastAcknowledgedSettlementId"] = "released-league-settlement"
        self.assertEqual(after, expected)
        self.assertTrue(case.lua.globals().league.ValidatePayload(case.lua.globals().league))
        return after

    def compare_normal(self, bundled):
        for kind in ("PICK", "ACK"):
            with self.subTest(kind=kind, bundled=bundled):
                old = self.make_case(old=True, bundled=bundled, kind=kind)
                physical = dict(old.lua.globals().compat_before.items())
                before = self.logical(old, physical)
                old.lua.execute("leagueInvoke(leagueKind);assert(tracked[#tracked].ok,tracked[#tracked].code)")
                expected = self.assert_outcome(old, kind, before)
                baseline = self.metrics(old)
                for enabled in (False, True):
                    current = self.make_case(physical=physical, kind=kind, enabled=enabled)
                    current.lua.execute("""
                        leagueInvoke(leagueKind);assert(tracked[#tracked].ok,tracked[#tracked].code)
                        assert(writes==1 and reads==0);assert_original_progress();assert_queue_clean()
                    """)
                    self.assertEqual(self.assert_outcome(current, kind, before), expected)
                    measured = self.metrics(current)
                    # Stable chest proof intentionally changes journal bytes; compare tiers/calls separately.
                    for field in ("nativeWriteCalls", "nativeMethods", "nativeReads", "setCredits", "getCredits"):
                        self.assertEqual(measured[field], baseline[field], field)
                    current.lua.execute("""
                        local calls=writes;local grants=grantCalls
                        leagueInvoke(leagueKind);assert(tracked[#tracked].ok)
                        assert(_HttpService:JSONDecode(tracked[#tracked].raw).duplicate==true)
                        assert(writes==calls and reads==0 and grantCalls==grants)
                    """)
                    self.measurements.append({"kind": kind, "layout": "bundle" if bundled else "split",
                        "flagsEnabled": enabled, "released": baseline, "candidate": measured,
                        "additionalSetCredits": measured["setCredits"]-baseline["setCredits"],
                        "additionalGetCredits": measured["getCredits"]-baseline["getCredits"],
                        "additionalValueBytes": measured["valueBytes"]-baseline["valueBytes"]})

    def test_pick_and_ack_same_split_input_match_a23_normal_credit_with_flags_off_on(self):
        self.compare_normal(False)

    def test_pick_and_ack_same_bundle_input_match_a23_normal_credit_with_flags_off_on(self):
        self.compare_normal(True)

    def cold_load(self, physical, *, old, kind, enabled, bundled=False, stage="AFTER_NEW_SAVE"):
        import checkpoint_decode_failure_regression as codec_fixture
        import presentation_repair_rollback_regression as rollback_fixture
        helper = rollback_fixture.PresentationRepairRollbackRegression()
        helper.old_root = self.old_root
        with release_ports.patch.object(codec_fixture, "ROOT", self.old_root if old else ROOT):
            case = helper.make_case(physical, old=old)
        case.h.classes.pop("PlayerLeagueComponent", None)
        for name in ("PlayerLeagueComponent", "LeagueTicketPolicyLogic", "LeagueApplicationLogic",
                     "LeagueApplicationSupportLogic", "LiveOpsJournalStorageLogic"):
            case.h.load_class(name)
        case.lua.globals().leagueColdEnabled = enabled
        case.lua.execute("""
            local create=rewrite_new_session
            rewrite_new_session=function()
                create()
                rewrite_components['script.PlayerLeagueComponent']=setmetatable(
                    {Entity=rewrite_owner,_T={},CachedJson='',PayloadJson=''}, {__index=_PlayerLeagueComponent})
                _LeagueApplicationLogic:OnBeginPlay()
            end
            leagueColdCalls={};leagueColdGetCredits=0;leagueColdGetBytes=0
            local storage=rewrite_storages['rewrite-profile']
            local read=storage.BatchGetAndWait
            storage.BatchGetAndWait=function(self,keys)
                local bytes,credits=0,0
                for _,key in ipairs(keys)do
                    local raw=rewrite_durable[key] or ''
                    bytes=bytes+#raw;credits=credits+math.max(1,math.ceil(#raw/4000))
                end
                leagueColdGetBytes=leagueColdGetBytes+bytes
                leagueColdGetCredits=leagueColdGetCredits+credits
                table.insert(leagueColdCalls,{requestedKeys=#keys,valueBytes=bytes,getCredits=credits})
                return read(self,keys)
            end
            _ResiliencePolicyLogic=_ResiliencePolicyLogic or {}
            _ResiliencePolicyLogic.IsEnabled=function()return leagueColdEnabled end
            rewrite_new_session()
            rewrite_manager:LoadAndBootstrap()
            assert(rewrite_manager.RequestReady and rewrite_manager.LoadSucceeded and rewrite_manager.LoadComplete)
            assert(rewrite_writes==0 and rewrite_kicks==0 and #rewrite_unexpected_io==0)
            assert(_PlayerResourceSupportLogic:SupportValidatePayload(
                rewrite_components['script.PlayerResourceComponent']:GetData()))
            assert(rewrite_components['script.PlayerLeagueComponent']:ValidatePayload())
            assert(not rewrite_components['script.PlayerLeagueComponent']._T.loadIsolation)
            assert(not rewrite_components['script.PlayerResourceComponent']._T.loadIsolation)
            if rewrite_coordinator.GetBlockedDomains~=nil then
                assert(next(rewrite_coordinator:GetBlockedDomains())==nil,'cold account remains blocked')
            end
        """)
        self.assertEqual(dict(case.lua.globals().rewrite_durable.items()), physical)
        report = {
            "old": old, "kind": kind, "flagsEnabled": enabled, "layout": "bundle" if bundled else "split",
            "stage": stage,
            "inputSha256": hashlib.sha256(json.dumps(physical, sort_keys=True).encode()).hexdigest(),
            "nativeGetCalls": int(case.lua.globals().rewrite_reads),
            "getCredits": int(case.lua.globals().leagueColdGetCredits),
            "getValueBytes": int(case.lua.globals().leagueColdGetBytes),
            "nativeWriteCalls": int(case.lua.globals().rewrite_writes),
        }
        self.cold_measurements.append(report)
        return case

    def test_new_pick_and_ack_a23_cold_read_save_and_new_cold_read_preserve_account_and_receipts(self):
        for bundled in (False, True):
            for kind in ("PICK", "ACK"):
                for enabled in (False, True):
                    with self.subTest(bundled=bundled, kind=kind, enabled=enabled):
                        current = self.make_case(bundled=bundled, kind=kind, enabled=enabled)
                        before = self.logical(current, dict(current.lua.globals().stored.items()))
                        current.lua.execute("leagueInvoke(leagueKind);assert(tracked[#tracked].ok)")
                        saved = dict(current.lua.globals().stored.items())
                        expected = self.assert_outcome(current, kind, before)
                        loaded = self.cold_load(saved, old=True, kind=kind, enabled=enabled, bundled=bundled)
                        self.assertEqual(self.logical(loaded, saved), expected)
                        same_input = self.cold_load(saved, old=False, kind=kind,
                                                    enabled=not enabled, bundled=bundled)
                        self.assertEqual(self.logical(same_input, saved), expected)
                        self.assertEqual(self.cold_measurements[-2]["inputSha256"],
                                         self.cold_measurements[-1]["inputSha256"])
                        old_writer = self.make_case(old=True, physical=saved, kind=kind)
                        old_writer.lua.execute("""
                            compat_guid=1000
                            leagueInvoke(leagueKind);assert(tracked[#tracked].ok)
                            assert(_HttpService:JSONDecode(tracked[#tracked].raw).duplicate==true)
                            assert(writes==0 and reads==0 and grantCalls==0)
                            local data=resources:CreateWorkingCopy()
                            data.audioSettings.bgmVolume=0.25;data.dataVersion=data.dataVersion+1
                            resources:ReplaceData(data);coordinator:MarkDomainDirty('Resources')
                            assert(coordinator:SaveAtomicKeysAndWait({'Resources'},'ROLLBACK_COMPAT_SAVE'))
                            assert(writes==1 and reads==0)
                        """)
                        old_saved = dict(old_writer.lua.globals().stored.items())
                        written_keys = set(dict(old_writer.lua.globals().submissions[1].items()))
                        for key, raw in saved.items():
                            if key not in written_keys or key.startswith("opsjournal:"):
                                self.assertTrue(old_saved[key] == raw, "old save changed an unrelated original")
                        expected["Resources"]["audioSettings"]["bgmVolume"] = 0.25
                        expected["Resources"]["dataVersion"] += 1
                        self.assertEqual(self.logical(old_writer, old_saved), expected)
                        reloaded = self.cold_load(old_saved, old=False, kind=kind, enabled=not enabled,
                                                 bundled=bundled, stage="AFTER_OLD_SAVE")
                        self.assertEqual(self.logical(reloaded, old_saved), expected)
                        replay = self.make_case(physical=old_saved, kind=kind, enabled=not enabled)
                        replay.lua.execute("""
                            compat_guid=2000;leagueInvoke(leagueKind)
                            assert(tracked[#tracked].ok and _HttpService:JSONDecode(tracked[#tracked].raw).duplicate)
                            assert(writes==0 and reads==0 and grantCalls==0)
                        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
