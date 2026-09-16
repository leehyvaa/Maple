"""Exercise authored popup methods with network/UI ports substituted (not an engine test)."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class PromotionPersonalityPopupTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class("PromotionPersonalityUILogic", {
            "TrackClaim", "ResetSession", "Dismiss", "SetBusy", "Retry", "Resolve",
            "FindCharacter", "RenderComparison", "HandleClaimResult", "HandleMetaResult", "OnUpdate",
        })
        self.h.load_class("CharacterPersonalityDisplaySupportLogic", {
            "NormalizePersonalityTag", "PersonalityNameFromSnapshot", "PersonalityDescriptionFromSnapshot",
            "FormatPersonalityModifiersFromSnapshot",
        })
        self.lua.execute('''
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
            function preview()
                p:TrackClaim("A", "claim-A", ownerContext)
                p:HandleClaimResult({ok=true,clientActionId="claim-A"})
                decoded={characters={{characterId="A",baseName="Alice",personalityTag="BOLD",
                    pendingPersonalityChoice={state="PENDING",promotion=2,currentTag="BOLD",candidateTag="KEEN"}}},
                    personalityDefinitions={BOLD={modifiers={attackScoreFlat=3}},KEEN={modifiers={mobilityFlat=1}}}}
                p:HandleMetaResult("Snapshot", {ok=true,payloadJson="snapshot"})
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
            p:HandleClaimResult({ok=false,clientActionId="failure"})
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

    def test_save_failure_preserves_candidate_and_retry_identity(self):
        self.check('''
            preview(); p:Resolve(false)
            local requestId=requests[2].id
            p:HandleMetaResult("Personality", {ok=false,code="SAVE_FAILED"})
            assert(p.PopupRoot.Enable and p.Choice.state=="PENDING" and p.RetryButton.Entity.Enable)
            p:Retry()
            assert(requests[3].id==requestId and requests[3].apply==false)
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

    def test_timeout_exposes_same_operation_retry(self):
        self.check('''
            preview(); p:Resolve(true)
            local op=p.ResolveId
            p:OnUpdate(31)
            assert(not p.Busy and p.PopupRoot.Enable and p.RetryButton.Entity.Enable)
            assert(not p.KeepButton.Enable and not p.ApplyButton.Enable)
            p:Retry()
            assert(requests[3].id==op)
        ''')

    def test_dismiss_does_not_submit_or_consume_choice(self):
        self.check('''
            preview()
            local choice=p.Choice
            p:Dismiss()
            assert(not p.PopupRoot.Enable and choice.state=="PENDING" and #requests==1)
        ''')

    def test_invalid_snapshot_has_recovery(self):
        self.check('''
            p:TrackClaim("A","claim-A", ownerContext)
            p:HandleClaimResult({ok=true,clientActionId="claim-A"})
            decoded=nil
            p:HandleMetaResult("Snapshot", {ok=true,payloadJson="invalid"})
            assert(p.PopupRoot.Enable and not p.Busy and p.RetryButton.Entity.Enable)
            p:Retry()
            assert(#requests==2 and requests[2].kind=="Snapshot")
        ''')

    def test_same_screen_reopen_rejects_previous_visit(self):
        self.check('''
            _ExpeditionMaintenanceUILogic._T.maintenanceOpenedAt=1
            p:TrackClaim("A","old-visit", ownerContext)
            _ExpeditionMaintenanceUILogic._T.maintenanceOpenedAt=2
            p:HandleClaimResult({ok=true,clientActionId="old-visit"})
            assert(not p.PopupRoot.Enable and #requests==0)
            preview()
            _ExpeditionMaintenanceUILogic._T.maintenanceOpenedAt=3
            p:OnUpdate(0.1)
            assert(not p.PopupRoot.Enable)
        ''')

    def test_claim_is_tracked_before_synchronous_response(self):
        self.h.load_class("ExpeditionMaintenanceActionControllerLogic", {"RequestPromotionOperation"})
        self.lua.execute("savedMaintenance=_ExpeditionMaintenanceUILogic")
        self.h.load_class("ExpeditionMaintenanceUILogic", {"TrackPromotionClaim"})
        self.lua.execute("for k,v in pairs(savedMaintenance) do _ExpeditionMaintenanceUILogic[k]=v end")
        self.check('''
            _GameRequestBridgeFacilityLogic={RequestClaimLifecycleJob=function(self,b,job,id)
                assert(job=="job-A" and p.CharacterId=="A" and p.ClaimRequestId==id)
                p:HandleClaimResult({ok=true,clientActionId=id})
            end}
            _ExpeditionMaintenanceActionControllerLogic:RequestPromotionOperation(_ExpeditionMaintenanceUILogic,"A","CLAIM","job-A")
            assert(p.PopupRoot.Enable and #requests==1)
        ''')


if __name__ == "__main__":
    unittest.main()
