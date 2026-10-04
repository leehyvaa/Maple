"""Scout button callbacks ask before dispatching existing requests; native UI and RPCs are ports."""
import csv
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class ScoutConfirmation(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('FacilityManagementUILogic', {
            'OpenScoutSlotAction', 'OpenScoutSlotInstant', 'CanConfirmScoutAction',
            'ConfirmScoutAction', 'StartJob', 'HandleScoutSlotInstant'})
        self.h.load_class('FacilityClinicUILogic', {
            'OpenScoutConfirmation', 'RenderScoutConfirmation', 'RenderDialog',
            'Confirm', 'CloseDialog', 'ClearRequestOwnership'})
        self.h.load_class('FacilityManagementLifecycleSupportLogic', {'SupportRenderScoutSlot', 'SupportArrangeScoutButtons'})
        labels = {}
        for name in ['LocaleHeadquartersData.csv', 'LocaleEconomyData.csv']:
            with (ROOT / 'RootDesk/MyDesk/Data/Catalogs' / name).open(encoding='utf-8-sig', newline='') as source:
                labels.update({row['Key']: row['ko'] for row in csv.DictReader(source)})
        self.h.lua.globals().labels = self.h.lua.table_from(labels)
        self.h.lua.execute('''
            view,dialog=_FacilityManagementUILogic,_FacilityClinicUILogic
            DataRef=function(value)return value end
            Vector2=function(x,y)return {x=x,y=y} end
            Color={white={r=1,g=1,b=1,a=1}};ImageType={Simple=0}
            now=1000;DateTime={UtcNow={Elapsed=now}}
            requests={};nodes={};shown={};restricted=false
            _PresentationCopyCatalogLogic={Text=function(_,key)return labels[key] or key end}
            _PresentationAssetCatalogLogic={GetRuid=function(_,key)return key end}
            _RandomConsumablePresentationLogic={IsRestricted=function()return restricted end,
                NotifyBlocked=function()return false end,NotifyPolicy=function()end,CanExplainRestriction=function()return false end}
            _PaidRandomConsumablePolicyLogic={Available=function(_,snapshot,key)
                local w=snapshot.wallet or {};return (w[key..'_free'] or 0)+(not restricted and (w[key] or 0) or 0) end,
                Counts=function(_,wallet,key)return {total=(wallet[key] or 0)+(wallet[key..'_free'] or 0)}end}
            _ScoutTicketPolicyLogic={IsFreeJob=function(_,job)return (job.costSnapshot or {}).scout_ticket_free==1 end}
            local serial=0
            _UtilLogic={NewGuid=function()serial=serial+1;return 'guid-'..serial end}
            _GameRequestBridgeFacilityLogic={RequestStartLifecycleJob=function(_,bridge,kind,slot,id)
                requests[#requests+1]={kind=kind,slot=slot,id=id} end}
            _GameRequestBridgeCharacterLogic={RequestCharacterMetaInstantScout=function(_,bridge,job,id)
                requests[#requests+1]={kind='INSTANT',job=job,id=id}end}
            view.ScreenRoot={Enable=true};view.OpenMode='SCOUT';view.StatusText={Text=''}
            view.Snapshot={wallet={scout_ticket_free=2,promotion_speed_ticket_free=2},facilityRules={profile={slots=2}}}
            view.ScoutJobsBySlot={};view.PendingInstantScoutJobId='';view._T.scoutStarts={}
            view.GetBridge=function()return {} end
            view.NewFacilityRequest=function()serial=serial+1;return 'request-'..serial end
            view.TrackFacilityRequest=function()end
            view.HandleScoutSlotAction=function()error('unexpected claim path')end
            dialog.Context={GetBridge=function()return {} end,
                CanConfirmScoutAction=function(action,slot,job)return view:CanConfirmScoutAction(action,slot,job)end,
                ConfirmScoutAction=function(action,slot,job)return view:ConfirmScoutAction(action,slot,job)end}
            dialog.Show=function(_,path,visible)shown[path]=visible end
            dialog.Node=function(_,path)
                if not nodes[path] then nodes[path]={Enable=true,TextGUIRendererComponent={Text=''},
                    SpriteGUIRendererComponent={ImageRUID=path},ButtonComponent={Enable=true}}end
                return nodes[path] end
            dialog.Text=function(self,path,text)self:Node(path).TextGUIRendererComponent.Text=text end
            function running(id)
                return {jobId=id,state='RUNNING',completeAtUtcMs=10000,costSnapshot={scout_ticket_free=1}}end
        ''')

    def test_send_popup_and_cancel_do_not_dispatch_and_yes_dispatches_once(self):
        self.h.lua.execute('''
            view:OpenScoutSlotAction(1)
            assert(dialog.DialogMode=='SCOUT_CONFIRM' and #requests==0)
            assert(nodes['FacilityDialog/ScoutPanel/Title'].TextGUIRendererComponent.Text==labels['ui.scout.confirm.start'])
            assert(nodes['FacilityDialog/ScoutPanel/Cost/Amount'].TextGUIRendererComponent.Text==labels['ui.scout.confirm.cost'])
            assert(nodes['FacilityDialog/ScoutPanel/Cost/Icon'].SpriteGUIRendererComponent.ImageRUID=='ScoutTicketChip/ThemeIcon')
            dialog:CloseDialog();assert(#requests==0 and dialog._T.scoutConfirmation==nil)
            view:OpenScoutSlotAction(1);dialog:Confirm()
            assert(#requests==1 and requests[1].kind=='SCOUT' and requests[1].slot=='1')
            assert(dialog.DialogMode=='' and view._T.scoutStarts[1]~=nil)
            view:OpenScoutSlotAction(1);assert(dialog.DialogMode=='' and #requests==1,'pending request cannot start another confirmation')
        ''')

    def test_instant_yes_rechecks_job_identity_deadline_and_ticket_balance(self):
        self.h.lua.execute('''
            view.ScoutJobsBySlot[1]=running('A');view:OpenScoutSlotInstant(1)
            assert(#requests==0 and dialog.DialogMode=='SCOUT_CONFIRM')
            assert(nodes['FacilityDialog/ScoutPanel/Cost/Icon'].SpriteGUIRendererComponent.ImageRUID=='ScoutInstantChip/ThemeIcon')
            view.ScoutJobsBySlot[1]=running('B');dialog:Confirm();assert(#requests==0,'never spend on a replacement job')
            dialog:CloseDialog();view:OpenScoutSlotInstant(1)
            DateTime.UtcNow.Elapsed=10000;dialog:Confirm();assert(#requests==0,'natural completion does not consume a ticket')
            DateTime.UtcNow.Elapsed=1000;dialog:CloseDialog();view:OpenScoutSlotInstant(1)
            view.Snapshot.wallet.promotion_speed_ticket_free=0;dialog:Confirm();assert(#requests==0)
            view.Snapshot.wallet.promotion_speed_ticket_free=2;dialog:Confirm()
            assert(#requests==1 and requests[1].job=='B' and dialog.DialogMode=='')
            view.ScoutJobsBySlot[2]=running('C');view:OpenScoutSlotInstant(2)
            assert(dialog.DialogMode=='' and #requests==1,'one pending instant request retains its exact job')
        ''')

    def test_slot_content_and_single_centered_red_instant_button_follow_state(self):
        self.h.lua.execute('''
            local icon={Enable=true,SpriteGUIRendererComponent={}}
            local parent={GetChildByName=function()return icon end}
            local function control()return {Enable=true,Parent=parent,TextGUIRendererComponent={Text=''},
                SpriteGUIRendererComponent={},ButtonComponent={Enable=true},UITransformComponent={anchoredPosition={x=0,y=-104},RectSize={x=190,y=68}}}end
            local action,instant,status=control(),control(),control()
            local support=_FacilityManagementLifecycleSupportLogic
            local wallet=view.Snapshot.wallet
            support:SupportRenderScoutSlot(1,nil,true,view.Snapshot.facilityRules,wallet,{action},{instant},{status},function()return '00:01' end)
            assert(not icon.Enable and action.Enable and not instant.Enable)
            assert(status.TextGUIRendererComponent.Text==labels['ui.facility.071'] and status.UITransformComponent.anchoredPosition.y==-12)
            support:SupportRenderScoutSlot(1,running('A'),true,view.Snapshot.facilityRules,wallet,{action},{instant},{status},function()return '00:01' end)
            assert(icon.Enable and not action.Enable and instant.Enable and instant.ButtonComponent.Enable)
            assert(instant.UITransformComponent.anchoredPosition.x==0 and instant.UITransformComponent.RectSize.x==300)
            assert(instant.SpriteGUIRendererComponent.ImageRUID=='UI.BLUE_BUTTON_SAFE.DANGER')
            assert(status.TextGUIRendererComponent.Text:find(labels['ui.facility.078'],1,true))
            DateTime.UtcNow.Elapsed=10000
            support:SupportRenderScoutSlot(1,running('A'),true,view.Snapshot.facilityRules,wallet,{action},{instant},{status},function()return '' end)
            assert(action.Enable and not instant.Enable,'normal ready claim remains available')
        ''')

    def test_policy_change_and_locked_slot_cannot_submit(self):
        self.h.lua.execute('''
            view:OpenScoutSlotAction(3);assert(#requests==0 and dialog.DialogMode=='')
            view:OpenScoutSlotAction(1)
            view.Snapshot.wallet.scout_ticket_free=0;view.Snapshot.wallet.scout_ticket=2;restricted=true
            dialog:Confirm();assert(#requests==0)
            dialog:CloseDialog();restricted=false
            local job=running('paid');job.costSnapshot={scout_ticket=1};view.ScoutJobsBySlot[1]=job
            view:OpenScoutSlotInstant(1);restricted=true;dialog:Confirm();assert(#requests==0)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
