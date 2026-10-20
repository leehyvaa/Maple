"""Pending League RPC -> actual UserLeave -> new owner/bootstrap -> receipt replay.

Public B2 synthetic 13-domain input only. Current validators, migration, physical
codecs, resource ledger/receipts and login hooks execute source. Engine/native
storage, authenticated identity, policy decisions and final UI projection are
explicit host ports. No lease, server handoff, SDK ordering or a23 claim.
"""
from pathlib import Path
import copy
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw/probes"))
import resilience_corpus as corpus
import credit_connected_bootstrap_probe as bootstrap


class LeagueLeaveRecoveryRegression(unittest.TestCase):
    def make_case(self, stores):
        case = corpus.deterministic_case(stores)
        self.session_serial = getattr(self, "session_serial", 0) + 1
        case.lua.globals().syntheticGuidBase = self.session_serial * 1000
        # Native GUID uniqueness crosses the fresh host VMs; no account/session token is authored.
        case.lua.execute("""
            local serial=0
            _UtilLogic.NewGuid=function()
                serial=serial+1
                return string.format('abababab-0000-4000-8000-%012d',syntheticGuidBase+serial)
            end
        """)
        for name in (
            "LeagueApplicationLogic", "LeagueApplicationSupportLogic",
            "LeagueRewardChestDomainLogic", "LeagueProjectionSupportLogic",
            "ExpeditionProfileDomainLogic",
            "PlayerBootstrapLogic", "PlayerRequestBridgeBootstrapSupportLogic", "PendingJobSupportLogic",
            "OperatorAccountAuditStorageLogic", "PersistenceWriteRecoveryLogic", "PersistenceRecoveryStepLogic",
            "GameRequestBridgeLeagueLogic", "GameRequestBridgeSupportLogic", "GameRequestBridgeComponent",
        ):
            case.h.load_class(name)
        # Native OnBeginPlay registers the real fifth login hook before any account load.
        case.lua.execute("_LeagueApplicationLogic:OnBeginPlay()")
        loaded = bootstrap.load_once(case)
        corpus.assert_ready(case, loaded)
        case.lua.execute("""
            league=owner:GetComponent('script.PlayerLeagueComponent')
            resource=owner:GetComponent('script.PlayerResourceComponent')
            -- Neither the validator nor ledger is replaced. This projection is display-only.
            _LeagueProjectionSupportLogic.BuildLeagueView=function()return {}end
            _ResiliencePolicyLogic.IsEnabled=function()return true end
            _OperatorRestrictionLogic={Check=function()return 'OK'end}
            bridge=setmetatable({Entity=owner,_T={},SecurityReady=true},{__index=_GameRequestBridgeComponent})
            identity={MatchesCurrentPlayer=function()return true end}
            local resolve=owner.GetComponent
            owner.GetComponent=function(self,name)
                if name=='script.GameRequestBridgeComponent'then return bridge end
                if name=='script.PlayerIdentityComponent'then return identity end
                return resolve(self,name)
            end
            bridge.BuildSnapshotDomainStamp=function()return 'synthetic-stamp'end
            replies={}
            bridge.ReceiveVersionedResult=function(_,operation,ok,code,message,raw,version,id,stamp,user)
                assert(coordinator.OperationInProgress)
                assert(user==owner.PlayerComponent.UserId and id=='synthetic-pick-id')
                table.insert(replies,{operation=operation,ok=ok,code=code,raw=raw,id=id})
            end
            senderUserId=owner.PlayerComponent.UserId
            grantCalls=0
            local add=resource.AddGoldOnce
            resource.AddGoldOnce=function(self,...)
                grantCalls=grantCalls+1
                return add(self,...)
            end
            function pick()
                _GameRequestBridgeLeagueLogic:RequestPickLeagueRewardChest(
                    bridge,'synthetic-pending-settlement',2,'synthetic-pick-id')
            end
            function assertAccountReady()
                assert(manager.LoadSucceeded and manager.LoadComplete and manager.RequestReady and bootKickCount==0)
                assert(not coordinator.Closing and not coordinator.OperationInProgress and not coordinator.WriteInProgress)
                assert(next(coordinator:GetBlockedDomains())==nil)
            end
        """)
        return case

    def stores(self, case):
        return bootstrap.plain(case, case.lua.globals().bootStores)

    def profile(self, stores):
        return stores["USER:" + corpus.PROFILE]

    def assert_receipts(self, case, before, has_grant):
        value = bootstrap.plain(case, case.lua.globals().resource.GetData(case.lua.globals().resource))
        expected_receipts = dict(before["appliedOps"])
        if has_grant:
            # The actual ledger persists a boolean receipt for AddGoldOnce.
            expected_receipts["synthetic-league-grant"] = True
        self.assertEqual(expected_receipts, value["appliedOps"])
        self.assertEqual(before["gold"] + (1000 if has_grant else 0), value["gold"])
        self.assertEqual(before["wallet"], value["wallet"])
        return value

    def exercise(self, after_commit):
        fixture = json.loads(corpus.FIXTURE.read_text(encoding="utf-8"))
        seed = next(row for row in fixture["cases"] if row["id"] == "STARTER_BUNDLED_V1")
        first = self.make_case(copy.deepcopy(seed["stores"]))
        initial_stores = self.stores(first)
        first.lua.execute("""
            local data=league:GetData()
            data.pendingSettlement={schemaVersion=1,active=true,settlementId='synthetic-pending-settlement',
                rewardChest={schemaVersion=1,grantOperationId='synthetic-league-grant',pickedSlot=0,
                    slots={{slot=1,itemId='gold',amount=300},{slot=2,itemId='gold',amount=1000},
                        {slot=3,itemId='gold',amount=500}}}}
            league:Store(data)
            assert(league:ValidatePayload(),'synthetic chest must satisfy actual validator')
            local prepared=coordinator:RunAccountOperation('SYNTHETIC_PREPARE_CHEST',false,function()
                return {ok=coordinator:SaveAtomicKeysAndWait({'League'},'SYNTHETIC_PREPARE_CHEST')}
            end)
            assert(prepared.ok)
            assertAccountReady()
        """)
        before_stores = self.stores(first)
        for key, raw in self.profile(initial_stores).items():
            if key.startswith("opsjournal:"):
                self.assertEqual(raw, self.profile(before_stores)[key], "fixture setup overwrote earlier journal")
        before_logical = corpus.logical(first)
        before_resource = bootstrap.plain(first, first.lua.globals().resource.GetData(first.lua.globals().resource))
        first.lua.globals().commitBeforeAckLoss = after_commit
        first.lua.execute("""
            bootPhase='LEAGUE_PENDING'
            bootFailure={method='TransactSetByInfoAndWait',code=1000001,afterCommit=commitBeforeAckLoss}
            pick()
            assert(#replies==1 and not replies[1].ok and replies[1].code=='LEAGUE_REWARD_PENDING',
                'pending RPC result '..tostring(replies[1]~=nil and replies[1].code or 'NO_REPLY'))
            assert(grantCalls==1 and coordinator._T.pendingWriteRecovery~=nil)
            pending=coordinator._T.pendingWriteRecovery
            lateRecovery=bootTimers[coordinator.RecoveryTimerId].callback
            assert(not coordinator:CanWriteDomains({'Resources','League'}))
            assert(manager.RequestReady and bootKickCount==0)
            bootFailure=nil
        """)
        self.assert_receipts(first, before_resource, False)  # Optimistic memory was restored.
        self.assertEqual(before_logical, corpus.logical(first), "pending write changed pre-request memory")
        pending_stores = self.stores(first)
        journals_before = {key: value for key, value in self.profile(before_stores).items() if key.startswith("opsjournal:")}
        journals_pending = {key: value for key, value in self.profile(pending_stores).items() if key.startswith("opsjournal:")}
        new_journals = set(journals_pending) - set(journals_before)
        self.assertEqual(1 if after_commit else 0, len(new_journals))
        for key in journals_before:
            self.assertEqual(journals_before[key], journals_pending[key])
        first.lua.execute("""
            bootPhase='USER_LEAVE'
            _PlayerBootstrapLogic:OnUserLeave({UserId=owner.PlayerComponent.UserId})
            assert(coordinator.Closing and coordinator._T.pendingWriteRecovery==pending)
            assert(not manager.RequestReady and bootKickCount==0)
            leaveIoCount=#bootIo
            _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+1000
            lateRecovery()
            assert(#bootIo==leaveIoCount,'old owner recovery performed native I/O after leave')
        """)
        after_leave = self.stores(first)
        self.assertEqual(pending_stores, after_leave, "leave must not overwrite pending physical records")

        # A fresh Lua VM/entity owns only durable records, never the old pending descriptor.
        second = self.make_case(after_leave)
        self.assertIsNot(first.lua, second.lua)
        first.lua.execute("""
            local calls=#bootIo;local grants=grantCalls
            lateRecovery();pick()
            assert(#bootIo==calls and grantCalls==grants,'departed owner resumed after new owner load')
        """)
        self.assert_receipts(second, before_resource, after_commit)
        resolution = "JOURNAL_CONFIRMED" if after_commit else "UNOPENED_IN_FRESH_ACCOUNT"
        reconciliation = [row["message"] for row in bootstrap.plain(second, second.lua.globals().bootLogs)
                          if "LEAGUE_CHEST_RECONCILED" in row["message"]]
        self.assertEqual([f"[VRF] LEAGUE_CHEST_RECONCILED resolution={resolution} grantReplayed=false"],
                         reconciliation)
        second.lua.globals().wasCommitted = after_commit
        second.lua.execute("""
            assert(coordinator._T.pendingWriteRecovery==nil)
            assertAccountReady()
            local chest=league:GetData().pendingSettlement.rewardChest
            assert(chest.grantOperationId=='synthetic-league-grant')
            assert(chest.pickedSlot==(wasCommitted and 2 or 0))
            assert(chest.slots[2].amount==1000)
            coldIoCount=#bootIo
            bootPhase='COLD_PICK'
            pick()
            assert(#replies==1 and replies[1].ok and replies[1].id=='synthetic-pick-id',
                'cold RPC result '..tostring(replies[1]~=nil and replies[1].code or 'NO_REPLY'))
            local response=_HttpService:JSONDecode(replies[1].raw)
            assert((response.duplicate==true)==wasCommitted)
            assert(grantCalls==(wasCommitted and 0 or 1))
            if wasCommitted then assert(#bootIo==coldIoCount,'committed replay performed native I/O')end
            local after=#bootIo
            pick()
            assert(replies[2].ok and _HttpService:JSONDecode(replies[2].raw).duplicate==true)
            assert(#bootIo==after and grantCalls==(wasCommitted and 0 or 1))
            assertAccountReady()
        """)
        self.assert_receipts(second, before_resource, True)
        final = self.stores(second)
        final_journals = {key: raw for key, raw in self.profile(final).items() if key.startswith("opsjournal:")}
        self.assertEqual(1, len(set(final_journals) - set(journals_before)))
        journal = json.loads(final_journals["opsjournal:synthetic-league-grant"])
        self.assertEqual("LEAGUE_REWARD_CHEST", journal["reason"])
        self.assertEqual("synthetic-league-grant", journal["eventId"])
        self.assertEqual("synthetic-pending-settlement", journal["chestRecovery"]["settlementId"])
        self.assertEqual(2, journal["chestRecovery"]["pickedSlot"])
        for key, raw in journals_pending.items():
            self.assertEqual(raw, final_journals[key], "cold load/replay changed an existing journal")
        # Both outcomes end with exactly one durable grant and the same frozen entitlement.
        third = self.make_case(final)
        self.assert_receipts(third, before_resource, True)
        third.lua.execute("""
            local count=#bootIo;pick()
            assert(replies[1].ok and _HttpService:JSONDecode(replies[1].raw).duplicate==true)
            assert(#bootIo==count and grantCalls==0)
            assertAccountReady()
        """)
        final_logical = corpus.logical(third)
        for domain, original in before_logical.items():
            if domain not in ("League", "Resources"):
                self.assertEqual(original, final_logical[domain], "unrelated domain changed: " + domain)
        for case in (first, second, third):
            errors = [row for row in bootstrap.plain(case, case.lua.globals().bootLogs) if row["kind"] == "error"]
            self.assertEqual([], errors)

    def test_committed_pending_userleave_new_entity_bootstrap_preserves_receipt_and_never_regrants(self):
        self.exercise(True)

    def test_uncommitted_pending_userleave_new_entity_bootstrap_preserves_unopened_chest_then_grants_once(self):
        self.exercise(False)


if __name__ == "__main__":
    unittest.main(verbosity=2)
