"""Selection toggles preserve native cell identity, order and avatar bindings."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness


class ClinicSelectionStability(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('FacilityClinicUILogic', {
            'SelectCandidate', 'SelectionIndex', 'RenderCandidate', 'RefreshCandidateSelection',
            'RebuildCandidates', 'RenderDialog', 'Character', 'FreeSlots', 'Eligible', 'Affordable',
            'Confirm', 'SendNextBatch', 'OnResult', 'CloseDialog', 'OpenPicker', 'Render', 'RenderPickerButton',
            'OnUpdate', 'RecoverSnapshot', 'RetryRecoveryRequest', 'OwnsResult'})
        self.h.load_class('UIScreenRequestSessionLogic')
        self.h.lua.execute('''
            v=_FacilityClinicUILogic
            function isvalid(e) return e~=nil end
            Vector2=function(x,y)return {x=x,y=y} end
            Color=setmetatable({FromHexCode=function(s)return s end},{__call=function(_,r,g,b,a)return {r=r,g=g,b=b,a=a} end})
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
            _FacilityManagementPresentationPolicyLogic={CharacterDisplayName=function(_,c)return c.characterId end,
                InjuryLabel=function(_,s)return s end,BuildFacilitySummary=function()return {} end}
            _ClinicSlotPolicyLogic={BuildSlots=function(_,l)return l.jobs end}
            appearances=0;clicks={};refreshes=0
            _AvatarAppearanceUILogic={ApplyVisible=function(_,portrait,appearance)
                appearances=appearances+1;portrait.appearance=appearance end}
            _UIScreenStateLogic={BindClick=function(_,handlers,card,fn) clicks[card.Id]=fn end}
            function node(name)
                local e={Id=name,Enable=true,TextGUIRendererComponent={},ButtonComponent={},
                    SpriteGUIRendererComponent={},CanvasGroupComponent={},UITransformComponent={},children={}}
                function e:GetChildByName(n)
                    if not self.children[n] then self.children[n]=node(self.Id..'/'..n) end
                    return self.children[n]
                end
                return e
            end
            root=node('root');grid=node('grid');cards={node('cell1'),node('cell2'),node('cell3')}
            grid.GridViewComponent={Refresh=function()
                refreshes=refreshes+1
                for i,c in ipairs(cards)do v:RenderCandidate(i,c) end
            end}
            v.Node=function(_,p) if p=='FacilityDialog/Panel/RosterGrid' then return grid end;return root:GetChildByName(p) end
            shown={FacilityDialog=true};v.Show=function(_,p,enabled)shown[p]=enabled end;v.Text=function(_,p,t)root:GetChildByName(p).TextGUIRendererComponent.Text=t end
            v.T=function(_,key)return key=='free_summary' and '%s' or key end
            snapshot={characters={},lifecycle={facilities={clinic=1},jobs={}},
                facilityRules={clinicSlots=2,clinicRules={['1']={heavy={durationMs=100,costs={}}}}}}
            for i=1,3 do snapshot.characters[i]={characterId='member'..i,level=2,
                injury={severity=i==3 and 'LIGHT' or 'HEAVY'},appearance={hair='hair'..i}} end
            v.Context={GetSnapshot=function()return snapshot end,GetHandlers=function()return {} end,
                FormatReduction=function()return '2h' end,FormatScoutRemaining=function()return '2h' end,
                GetOpenMode=function()return 'ALL' end,GetBridge=function()return bridge end,
                TrackRequest=function(op,id)tracked=id end,
                QueryRecovery=function()reads=reads+1;return 'read-'..reads end}
            DateTime={UtcNow={Elapsed=0}}
            bridge={};requests={};reads=0;local guid=0
            _UtilLogic={NewGuid=function()guid=guid+1;return tostring(guid) end}
            _OperationsPolicyCatalogLogic={GetRules=function()return {UI_REQUEST_TIMEOUT_SECONDS=10} end}
            _GameRequestBridgeFacilityLogic={RequestStartLifecycleJob=function(_,b,kind,characterId,id)
                assert(shown.FacilityDialog==false and v.DialogMode=='','request left the picker visible')
                table.insert(requests,{kind=kind,characterId=characterId,id=id})
            end}
            v.DialogMode='SELECT';v.Busy=false;v.SelectedCharacters={};v.CellBindings={};v.Candidates=nil
            v:RenderDialog()
        ''')

    def test_repeated_select_changes_only_tint_and_summary(self):
        self.h.lua.execute('''
            local candidates=v.Candidates
            local appearance=cards[1]:GetChildByName('Avatar'):GetChildByName('Portrait').appearance
            for i=1,20 do clicks.cell1();clicks.cell2();clicks.cell1();clicks.cell2() end
            assert(refreshes==1 and appearances==3,'selection rebound the grid or avatars')
            assert(v.Candidates==candidates and #v.SelectedCharacters==0)
            assert(cards[1]:GetChildByName('Avatar'):GetChildByName('Portrait').appearance==appearance)
            clicks.cell1();assert(cards[1].SpriteGUIRendererComponent.Color=='#FFD45A')
            assert(cards[2].SpriteGUIRendererComponent.Color=='#FFFFFF')
            assert(not cards[3].ButtonComponent.Enable,'light injury became selectable')
        ''')

    def test_real_snapshot_change_rebuilds_and_removes_invalid_selection(self):
        self.h.lua.execute('''
            clicks.cell1()
            snapshot={characters={snapshot.characters[2],snapshot.characters[3]},
                lifecycle=snapshot.lifecycle,facilityRules=snapshot.facilityRules}
            v:RenderDialog()
            assert(refreshes==2 and #v.SelectedCharacters==0 and #v.Candidates==2)
            assert(v.CellBindings.cell1.characterId=='member2')
        ''')

    def test_selection_limit_and_busy_stay_authoritative(self):
        self.h.lua.execute('''
            snapshot.facilityRules.clinicSlots=1
            clicks.cell1();clicks.cell2()
            assert(#v.SelectedCharacters==1 and v.SelectedCharacters[1]=='member1')
            v.Busy=true;v:RenderDialog();clicks.cell1()
            assert(#v.SelectedCharacters==1 and not cards[1].ButtonComponent.Enable)
            assert(refreshes==1 and appearances==3)
        ''')

    def test_confirm_dismisses_before_send_and_all_patients_register_while_hidden(self):
        self.h.lua.execute('''
            clicks.cell1();clicks.cell2();v:Confirm()
            assert(shown.FacilityDialog==false and v.DialogMode=='' and v.Busy)
            assert(#requests==1 and requests[1].characterId=='member1')
            v:Confirm();v:OpenPicker();assert(#requests==1 and shown.FacilityDialog==false)
            -- ACK snapshots and the clinic's periodic paint must never rebuild the closed picker.
            local original=snapshot
            snapshot={characters=original.characters,lifecycle=original.lifecycle,facilityRules=original.facilityRules}
            v:Render();v:RenderDialog()
            assert(refreshes==1 and #v.SelectedCharacters==2)
            assert(v:OwnsResult('StartLifecycleJob',{clientActionId=requests[1].id}))
            v:OnResult(true)
            assert(#requests==2 and requests[2].characterId=='member2' and requests[2].kind=='HEAL_HEAVY:2')
            assert(not v:OwnsResult('StartLifecycleJob',{clientActionId=requests[1].id}),'late ACK owns the next patient')
            v:OnResult(true)
            assert(not v.Busy and v._T.batch==nil and shown.FacilityDialog==false)
            v:Confirm();assert(#requests==2 and refreshes==1)
        ''')

    def test_failure_stops_remaining_patients_without_reopening_or_rebinding(self):
        self.h.lua.execute('''
            clicks.cell1();clicks.cell2();v:Confirm();v:OnResult(false)
            assert(#requests==1 and not v.Busy and v._T.batch==nil)
            assert(shown.FacilityDialog==false and v.DialogMode=='' and refreshes==1)
            assert(root:GetChildByName('Clinic/SelectPatients').ButtonComponent.Enable)
        ''')

    def test_lost_ack_can_recheck_exact_request_from_clinic_without_opening_picker(self):
        self.h.lua.execute('''
            clicks.cell1();clicks.cell2();v:Confirm()
            local original=requests[1].id
            for i=1,100 do v:OnUpdate(16) end
            assert(reads==2 and v.Busy and v._T.recoveryRetryReady)
            local button=root:GetChildByName('Clinic/SelectPatients')
            assert(button.ButtonComponent.Enable and button.TextGUIRendererComponent.Text=='ui.skillchoice.retry_request')
            v:OpenPicker()
            assert(#requests==2 and requests[2].id==original and v.Busy)
            assert(not button.ButtonComponent.Enable and shown.FacilityDialog==false and refreshes==1)
            v:OpenPicker();assert(#requests==2)
            v:OnResult(true);assert(#requests==3 and requests[3].characterId=='member2')
            v:OnResult(true);assert(v._T.batch==nil and not v.Busy)
        ''')

    def test_recovery_receipt_continues_batch_once_and_ignores_old_snapshot(self):
        self.h.lua.execute('''
            clicks.cell1();clicks.cell2();v:Confirm();v:OnUpdate(16)
            local id=requests[1].id
            local result={lifecycle={jobs={},appliedOps={[id]=true}}}
            v:RecoverSnapshot({clientActionId='read-1'},result)
            assert(#requests==2 and requests[2].characterId=='member2')
            v:RecoverSnapshot({clientActionId='read-1'},result)
            assert(#requests==2 and v.Busy and shown.FacilityDialog==false)
            v:OnResult(true);assert(not v.Busy and refreshes==1)
        ''')

    def test_unapplied_recovery_snapshot_preserves_batch_and_same_id_retry(self):
        self.h.lua.execute('''
            clicks.cell1();clicks.cell2();v:Confirm();v:OnUpdate(16)
            v:RecoverSnapshot({clientActionId='read-1'},{lifecycle={jobs={},appliedOps={}}})
            assert(v.Busy and v._T.recoveryRetryReady and #v._T.batch==1)
            v:OpenPicker();assert(#requests==2 and requests[1].id==requests[2].id)
            assert(shown.FacilityDialog==false and refreshes==1)
        ''')

    def test_leave_clears_hidden_queue_and_invalidates_late_response(self):
        self.h.lua.execute('''
            clicks.cell1();clicks.cell2();v:Confirm()
            local id=requests[1].id
            assert(not v:CloseDialog(),'a dismissed picker must not consume an extra Back')
            assert(v._T.batch==nil and not v.Busy)
            assert(not v:OwnsResult('StartLifecycleJob',{clientActionId=id}))
        ''')


if __name__ == '__main__':
    unittest.main()
