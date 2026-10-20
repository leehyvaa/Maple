"""Exercise authored popup methods with network/UI ports substituted (not an engine test)."""
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class PromotionPersonalityPopupTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class("PersonalityTagLogic")
        self.h.load_class("UIRequestWaitLogic")
        self.h.load_class("PromotionPersonalityUILogic")
        # Event delivery and native visibility are ports; execute the authored handler unchanged.
        source = (ROOT / "RootDesk/MyDesk/Character/UI/PromotionPersonalityUILogic.mlua").read_text(encoding="utf-8-sig")
        handler = re.search(r'^\thandler OnPresentation\(UIPresentationEvent event\)\s*\n(.*?)^\tend\s*$',
                            source, re.M | re.S)
        self.assertIsNotNone(handler, "Missing authored presentation handler")
        self.lua.globals()._PromotionPersonalityUILogic.OnPresentation = self.lua.eval(
            "function(self,event)\n" + handler.group(1) + "\nend")
        self.h.load_class("CharacterPersonalityDisplaySupportLogic", {
            "NormalizePersonalityTag", "PersonalityNameFromSnapshot", "PersonalityDescriptionFromSnapshot",
            "FormatPersonalityModifiersFromSnapshot", "CodeMessage",
        })
        self.lua.execute('''
            waiters = _UIRequestWaitLogic
            waiters:OnEndPlay();waiters:RegisterPolicyPort({enabled=function() return true end})
            p = _PromotionPersonalityUILogic
            p.PopupRoot = setmetatable({Enable=false}, {__index=function(t,k)
                if k == "EnabledInHierarchy" then return t.Enable end end})
            p.OwnerRoot = {EnabledInHierarchy=true}
            for _, key in ipairs({"TitleText", "StatusText", "PreviousName", "PreviousDetail", "CandidateName", "CandidateDetail"}) do p[key]={Text=""} end
            for _, key in ipairs({"KeepButton", "ApplyButton", "RetryButton", "CloseButton"}) do p[key]={Enable=true, Entity={Enable=true}} end
            p:ResetSession()
            requests, loads = {}, 0
            bridge = {RequestLoadCached=function() loads=loads+1 end}
            _ExpeditionMaintenanceUILogic = {Bridge=bridge, _T={}, SelectedCharacterId="OTHER"}
            ownerContext={bridge=bridge, currentVisit=function() return _ExpeditionMaintenanceUILogic._T.maintenanceOpenedAt or 0 end, refresh=function() bridge:RequestLoadCached() end}
            _UIScreenStateLogic = {CurrentScreen="MANAGEMENT"}
            _PresentationCopyCatalogLogic = {Text=function(self,key) return key end}
            _CharacterDetailUILogic = {CodeMessage=function(self,code) return code end}
            _GameRequestBridgeCharacterLogic = {
                RequestCharacterMetaSnapshot=function(self,b,id) table.insert(requests,{kind="Snapshot",id=id}) end,
                RequestCharacterMetaPersonality=function(self,b,id,apply,op) table.insert(requests,{kind="Personality",character=id,apply=apply,id=op}) end
            }
            decoded = nil
            _UIPresentationEventBusLogic = {DecodeObject=function() return decoded end}
            -- The promotion's own level-up runs before the comparison; these claims carry none.
            _PostSettlementGrowthQueueLogic = {Active=false, CountPendingOffers=function() return 0 end}
            function preview()
                p:TrackClaim("A", "claim-A", ownerContext)
                p:HandleClaimResult({ok=true,clientActionId="claim-A"})
                decoded={requestId=requests[#requests].id,characters={{characterId="A",baseName="Alice",personalityTag="BOLD",
                    pendingPersonalityChoice={state="PENDING",promotion=2,currentTag="BOLD",candidateTag="KEEN"}}},
                    personalityDefinitions={BOLD={modifiers={attackScoreFlat=3}},KEEN={modifiers={mobilityFlat=1}}}}
                p:HandleMetaResult("Snapshot", {ok=true,payloadJson="snapshot"})
            end
            function completeChoice()
                decoded={characters={{characterId=p.CharacterId,
                    pendingPersonalityChoice={state="RESOLVED",operationId=p.ResolveId,
                        appliedCandidate=p.ApplyCandidate}}}}
                p:HandleMetaResult("Personality", {ok=true,payloadJson="snapshot"})
            end
        ''')

    def check(self, code):
        self.lua.execute(code)

    def test_only_matching_successful_claim_opens_once(self):
        self.check('''
            assert(p:TrackClaim("A","claim-A", ownerContext))
            p:HandleClaimResult({ok=true,clientActionId="unrelated"})
            assert(not p.PopupRoot.Enable and #requests==0)
            p:HandleClaimResult({ok=true,clientActionId="claim-A"})
            assert(p.PopupRoot.Enable and #requests==1 and p.CharacterId=="A")
            p:HandleClaimResult({ok=true,clientActionId="claim-A"})
            assert(#requests==1)
        ''')

    def test_failure_and_late_claim_after_reset_do_not_open(self):
        self.check('''
            p:TrackClaim("A","failure", ownerContext)
            p:HandleClaimResult({ok=false,code="JOB_NOT_FOUND",clientActionId="failure"})
            assert(not p.PopupRoot.Enable)
            p:TrackClaim("A","old", ownerContext)
            p:ResetSession()
            p:TrackClaim("B","new", ownerContext)
            p:HandleClaimResult({ok=true,clientActionId="old"})
            assert(not p.PopupRoot.Enable and p.CharacterId=="B")
        ''')

    def test_comparison_keeps_original_member_and_names(self):
        self.check('''
            preview()
            assert(p.PreviousName.Text=="personality.bold.name")
            assert(p.CandidateName.Text=="personality.keen.name")
            assert(p.KeepButton.Enable and p.ApplyButton.Enable)
            p:Resolve(true)
            assert(requests[2].character=="A" and requests[2].apply==true)
            p:Resolve(false)
            assert(#requests==2 and not p.KeepButton.Enable and not p.ApplyButton.Enable)
        ''')

    def test_save_failure_preserves_candidate_and_observes_original_without_replay(self):
        self.check('''
            preview(); p:Resolve(false)
            local requestId=requests[2].id
            decoded={requestId=requestId}
            p:HandleMetaResult("Personality", {ok=false,code="SAVE_FAILED"})
            assert(not p.PopupRoot.Enable and p.Choice.state=="PENDING" and not p.RetryButton.Entity.Enable)
            p:Retry();waiters:Advance(2)
            assert(requests[3].kind=="Snapshot" and p.ResolveId==requestId and p.ApplyCandidate==false)
        ''')

    def test_only_our_resolution_closes_and_refreshes(self):
        self.check('''
            preview(); p:Resolve(true)
            local choice=decoded.characters[1].pendingPersonalityChoice
            choice.state="RESOLVED"; choice.operationId="unrelated"
            p:HandleMetaResult("Personality", {ok=true,payloadJson="snapshot"})
            assert(p.PopupRoot.Enable and loads==0)
            choice.operationId=p.ResolveId; choice.appliedCandidate=true
            p:HandleMetaResult("Personality", {ok=true,payloadJson="snapshot"})
            assert(not p.PopupRoot.Enable and loads==1)
            p:HandleMetaResult("Personality", {ok=true,payloadJson="snapshot"})
            assert(loads==1)
        ''')

    def test_timeout_hides_owner_but_preserves_same_choice_for_read_only_recovery(self):
        self.check('''
            preview(); p:Resolve(true)
            local op=p.ResolveId
            waiters:Advance(2);waiters:Advance(8)
            assert(not p.Busy and not p.PopupRoot.Enable and not p.RetryButton.Entity.Enable)
            assert(not p.KeepButton.Enable and not p.ApplyButton.Enable)
            p:Retry();waiters:Advance(2)
            assert(requests[3].kind=="Snapshot" and p.ResolveId==op)
        ''')

    def test_dismiss_closes_and_saves_previous_personality_once(self):
        self.check('''
            preview()
            p:Dismiss()
            assert(not p.PopupRoot.Enable and p.Dismissed and p.Busy and #requests==2)
            assert(requests[2].kind=="Personality" and requests[2].apply==false)
            assert(requests[2].character=="A" and requests[2].id==p.ResolveId)
            p:Dismiss()
            assert(#requests==2)
            assert(not p:TrackClaim("B","claim-B",ownerContext),
                'next promotion must not replace the outstanding close operation')
            completeChoice()
            assert(p.CharacterId=="" and not p.Dismissed and not p.PopupRoot.Enable and loads==0)
            assert(p:TrackClaim("B","claim-B",ownerContext))
        ''')

    def test_screen_departure_saves_keep_with_either_visibility_order(self):
        for hide_first in (True, False):
            with self.subTest(hide_first=hide_first):
                self.setUp()
                self.lua.globals().hideFirst = hide_first
                self.check('''
                    preview()
                    -- OpenExclusive hides modal roots before publishing SCREEN_STATE/CHANGED.
                    -- Closing must save KEEP regardless of that native visibility ordering.
                    if hideFirst then p.PopupRoot.Enable=false end
                    _UIScreenStateLogic.CurrentScreen="HOME"
                    p:OnPresentation({Topic="SCREEN_STATE",Action="CHANGED"})
                    assert(not p.PopupRoot.Enable and p.CharacterId=="A" and p.Dismissed)
                    assert(#requests==2 and requests[2].kind=="Personality" and requests[2].apply==false)
                    p:OnPresentation({Topic="SCREEN_STATE",Action="CHANGED"})
                    p:HandleMetaResult("Snapshot", {ok=true,payloadJson="snapshot"})
                    assert(not p.PopupRoot.Enable and #requests==2 and loads==0)
                    completeChoice()
                    assert(p.CharacterId=="" and not p.PopupRoot.Enable and #requests==2 and loads==0)
                ''')

    def test_departure_never_replaces_an_explicit_in_flight_choice(self):
        for apply_candidate in (True, False):
            with self.subTest(apply_candidate=apply_candidate):
                self.setUp()
                self.lua.globals().applyCandidate = apply_candidate
                self.check('''
                    preview(); p:Resolve(applyCandidate)
                    local sent=requests[2]
                    assert(#requests==2 and sent.kind=="Personality" and sent.apply==applyCandidate)
                    p:Dismiss()
                    assert(p.Busy and p.PopupRoot.Enable and #requests==2,
                        'dismiss must remain locked during an explicit save')
                    p.PopupRoot.Enable=false
                    _UIScreenStateLogic.CurrentScreen="HOME"
                    p:OnPresentation({Topic="SCREEN_STATE",Action="CHANGED"})
                    assert(p.ResolveId==sent.id and p.Dismissed and #requests==2 and requests[2]==sent)
                    local choice=decoded.characters[1].pendingPersonalityChoice
                    choice.state="RESOLVED"; choice.operationId=sent.id; choice.appliedCandidate=sent.apply
                    p:HandleMetaResult("Personality", {ok=true,payloadJson="snapshot"})
                    assert(not p.PopupRoot.Enable and loads==0 and #requests==2)
                ''')

    def test_invalid_snapshot_has_recovery(self):
        self.check('''
            p:TrackClaim("A","claim-A", ownerContext)
            p:HandleClaimResult({ok=true,clientActionId="claim-A"})
            decoded=nil
            p:HandleMetaResult("Snapshot", {ok=true,payloadJson="invalid"})
            waiters:Advance(2);waiters:Advance(8);waiters:Advance(2)
            assert(not p.PopupRoot.Enable and not p.RetryButton.Entity.Enable)
            assert(#requests==2 and requests[2].kind=="Snapshot")
        ''')

    def test_same_screen_reopen_rejects_previous_visit(self):
        self.check('''
            _ExpeditionMaintenanceUILogic._T.maintenanceOpenedAt=1
            p:TrackClaim("A","old-visit", ownerContext)
            _ExpeditionMaintenanceUILogic._T.maintenanceOpenedAt=2
            p:HandleClaimResult({ok=true,clientActionId="old-visit"})
            assert(not p.PopupRoot.Enable and #requests==0 and p.Dismissed and p.ResolveId=="")
            waiters:Advance(2)
            decoded={requestId=requests[1].id,characters={{characterId="A",pendingPersonalityChoice={state="PENDING",currentTag="BOLD",candidateTag="KEEN"}}}}
            p:HandleMetaResult("Snapshot",{ok=true,payloadJson="snapshot"})
            assert(requests[2].apply==false and p.Dismissed)
            completeChoice()
            preview()
            _ExpeditionMaintenanceUILogic._T.maintenanceOpenedAt=3
            p:OnUpdate(0.1)
            assert(not p.PopupRoot.Enable)
        ''')

    def test_dismissed_keep_retains_same_id_and_never_replays_or_reopens(self):
        self.check('''
            preview(); p:Dismiss()
            local first=requests[2]
            decoded={requestId=first.id}
            p:HandleMetaResult("Personality",{ok=false,code="SAVE_FAILED"})
            waiters:Advance(2)
            assert(#requests==3 and requests[3].kind=="Snapshot" and p.ResolveId==first.id)
            for i=1,8 do waiters:Advance(10);p:OnUpdate(10) end
            assert(#requests==4 and p.DismissRetries==0)
            for index=3,#requests do assert(requests[index].kind=="Snapshot") end
            assert(not p.PopupRoot.Enable and loads==0)
            completeChoice()
            assert(not p.PopupRoot.Enable and not p.Dismissed and loads==0)
        ''')

    def test_close_during_preview_and_late_claim_cannot_reopen_popup(self):
        self.check('''
            p:TrackClaim("A","claim-A",ownerContext)
            _UIScreenStateLogic.CurrentScreen="HOME"
            p:OnPresentation({Topic="SCREEN_STATE",Action="CHANGED"})
            assert(#requests==0 and p.ResolveId=="")
            p:HandleClaimResult({ok=true,clientActionId="claim-A"})
            waiters:Advance(2)
            decoded={requestId=requests[1].id,characters={{characterId="A",pendingPersonalityChoice={state="PENDING",currentTag="BOLD",candidateTag="KEEN"}}}}
            p:HandleMetaResult("Snapshot",{ok=true,payloadJson="snapshot"})
            assert(p.Dismissed and p.ResolveId~="" and not p.PopupRoot.Enable and #requests==2 and requests[2].apply==false)
            completeChoice()
            _UIScreenStateLogic.CurrentScreen="MEMBER_DETAIL"
            p:TrackClaim("A","claim-next",ownerContext)
            p:HandleClaimResult({ok=true,clientActionId="claim-next"})
            assert(p.PopupRoot.Enable and p.Busy and p.CloseButton.Enable)
            p:Dismiss()
            assert(not p.PopupRoot.Enable and p.Dismissed and requests[#requests].kind=="Snapshot")
            decoded={requestId=requests[#requests].id,characters={{characterId="A",pendingPersonalityChoice={state="PENDING",currentTag="BOLD",candidateTag="KEEN"}}}}
            p:HandleMetaResult("Snapshot",{ok=true,payloadJson="snapshot"})
            assert(requests[#requests].apply==false)
        ''')

    def test_member_detail_promotion_opens_comparison(self):
        self.check('''
            _UIScreenStateLogic.CurrentScreen="MEMBER_DETAIL"
            preview()
            assert(p.PopupRoot.Enable and p.Choice.candidateTag=="KEEN" and p.ApplyButton.Enable)
        ''')

    def test_navigation_between_gallery_and_detail_also_closes_original_comparison(self):
        for origin, destination in (("MANAGEMENT", "MEMBER_DETAIL"), ("MEMBER_DETAIL", "MANAGEMENT")):
            with self.subTest(origin=origin):
                self.setUp()
                self.lua.globals().origin = origin
                self.lua.globals().destination = destination
                self.check('''
                    _UIScreenStateLogic.CurrentScreen=origin
                    preview()
                    assert(p.OwnerScreen==origin and p.PopupRoot.Enable)
                    _UIScreenStateLogic.CurrentScreen=destination
                    p:OnPresentation({Topic="SCREEN_STATE",Action="CHANGED"})
                    assert(p.Dismissed and not p.PopupRoot.Enable and #requests==2)
                    assert(requests[2].apply==false)
                ''')

    def test_rejected_promotion_close_without_candidate_releases_request_owner(self):
        self.check('''
            p:TrackClaim("A","claim-A",ownerContext)
            p:CloseWithPrevious()
            p:HandleClaimResult({ok=false,clientActionId="claim-A",code="JOB_NOT_FOUND"})
            assert(not p.Dismissed and p.CharacterId=="" and p.ResolveId=="")
            assert(p:TrackClaim("B","claim-B",ownerContext))
        ''')

    def test_escape_uses_the_authored_dismiss_route_and_same_keep_request(self):
        self.h.load_class("UIScreenDismissLogic", {"DismissEntry", "IsActive", "GetActiveEntry"})
        self.check('''
            preview()
            local target=p.CloseButton.Entity
            target.ButtonComponent=p.CloseButton
            target.EnabledInHierarchy=true
            target.SendEvent=function(_,event) p:Dismiss() end -- Native button event delivery port.
            ButtonClickEvent=function(entity) return {Entity=entity} end
            _EntityService={GetEntityByPath=function() return target end}
            _UITransitionStatusLogic={IsIdle=function() return true end}
            local entry={screen="*",owner="popup",ownerEntity=p.PopupRoot,target="close",size="S",action=""}
            local dismiss=_UIScreenDismissLogic
            dismiss.Entries={entry}; dismiss.InputCooldown=0
            dismiss:DismissEntry(entry,"ESC")
            assert(not p.PopupRoot.Enable and p.Dismissed and #requests==2)
            assert(requests[2].kind=="Personality" and requests[2].apply==false)
        ''')

    def test_claim_is_tracked_before_synchronous_response(self):
        self.h.load_class("ExpeditionMaintenanceActionControllerLogic", {"RequestPromotionOperation", "Install", "GetContext"})
        self.lua.execute("savedMaintenance=_ExpeditionMaintenanceUILogic")
        self.h.load_class("ExpeditionMaintenanceUILogic", {"TrackPromotionClaim"})
        self.lua.execute("for k,v in pairs(savedMaintenance) do _ExpeditionMaintenanceUILogic[k]=v end")
        self.check('''
            _GameRequestBridgeFacilityLogic={RequestClaimLifecycleJob=function(self,b,job,id)
                assert(job=="job-A" and p.CharacterId=="A" and p.ClaimRequestId==id)
                p:HandleClaimResult({ok=true,clientActionId=id})
            end}
            -- The facade installs a context whose bridge and claim tracker forward to the view.
            local ctx = {
                GetBridge = function() return _ExpeditionMaintenanceUILogic.Bridge end,
                TrackPromotionClaim = function(characterId, requestId)
                    return _ExpeditionMaintenanceUILogic:TrackPromotionClaim(characterId, requestId)
                end,
            }
            _ExpeditionMaintenanceActionControllerLogic:Install("default", ctx)
            _ExpeditionMaintenanceActionControllerLogic:RequestPromotionOperation("default","A","CLAIM","job-A")
            assert(p.PopupRoot.Enable and #requests==1)
        ''')


if __name__ == "__main__":
    unittest.main()
