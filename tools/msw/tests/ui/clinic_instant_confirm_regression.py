"""Clinic instant-complete opens the shared S cost-confirm popup; request, price and dismiss behavior are unchanged.

Native UI, bridge RPCs and catalogs are ports. Real methods: FacilityClinicUILogic (SlotAction, RenderDialog,
RenderInstantConfirmation, RenderInstantQuote, Confirm, CloseDialog, ShowDialogMessage, OnResult) and the whole
CostConfirmPopupPresenterLogic. The authored layout is read back through the project UIBuilder.
"""
import csv
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness

P = 'FacilityDialog/CostConfirmPanel'


class ClinicInstantConfirm(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('CostConfirmPopupPresenterLogic')
        self.h.load_class('FacilityClinicUILogic', {
            'SlotAction', 'RenderDialog', 'RenderInstantConfirmation', 'RenderInstantQuote', 'Confirm',
            'CloseDialog', 'ShowDialogMessage', 'OnResult', 'ClearRequestOwnership', 'BeginRequestOwnership', 'OwnsResult'})
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/LocaleHeadquartersData.csv').open(encoding='utf-8-sig', newline='') as source:
            labels = {row['Key']: row['ko'] for row in csv.DictReader(source)}
        self.h.lua.globals().labels = self.h.lua.table_from(labels)
        self.h.lua.execute('''
            dialog=_FacilityClinicUILogic
            function isvalid(e) return e~=nil end
            DataRef=function(v) return v end
            Color={white='white',FromHexCode=function(h) return h end}
            DateTime={UtcNow={Elapsed=1000}}
            requests={};shown={};summary=nil
            _PresentationCopyCatalogLogic={Text=function(_,key) return labels[key] or key end}
            _PresentationAssetCatalogLogic={GetRuid=function(_,key) return 'ruid:'..key end}
            local serial=0
            _UtilLogic={NewGuid=function() serial=serial+1;return 'guid-'..serial end}
            _SupportDiagnosticLogic={BeginRequest=function(_,operation,id) return id end}
            _GameRequestBridgeFacilityLogic={RequestInstantCompleteClinicJob=function(_,bridge,job,id)
                requests[#requests+1]={job=job,id=id} end}
            function node(name, strict)
                local e={Name=name,Enable=true,children={},strict=strict,
                    TextGUIRendererComponent={Text=''},SpriteGUIRendererComponent={},ButtonComponent={Enable=true}}
                function e:GetChildByName(n)
                    if self.children[n]==nil and not self.strict then self.children[n]=node(n) end
                    return self.children[n]
                end
                return e
            end
            root=node('Window')
            -- Only two authored cost rows exist; the presenter must stop at the first missing row.
            local cost=node('Cost',true)
            cost.children.Row1=node('Row1');cost.children.Row2=node('Row2')
            root:GetChildByName('FacilityDialog'):GetChildByName('CostConfirmPanel').children.Cost=cost
            dialog.Node=function(_,path)
                local n=root
                for part in string.gmatch(path,'[^/]+') do n=n:GetChildByName(part) end
                return n
            end
            dialog.Show=function(_,path,visible) shown[path]=visible end
            dialog.ShowDialog=function(self) self:Show('FacilityDialog',true) end
            function txt(path) return dialog:Node(path).TextGUIRendererComponent end
            function yes() return dialog:Node('FacilityDialog/CostConfirmPanel/Yes').ButtonComponent.Enable end
            snapshot={gold=50000,lifecycle={jobs={JOB_1={jobId='JOB_1',state='RUNNING',completeAtUtcMs=99999,instantGoldCost=30000}}}}
            _ClinicSlotPolicyLogic={BuildSlots=function(_,lifecycle) return {[1]=lifecycle.jobs.JOB_1} end}
            dialog.Context={GetSnapshot=function() return snapshot end,GetBridge=function() return {} end,
                TrackRequest=function() end}
        ''')

    def test_slot_opens_s_popup_with_meso_rows_question_and_yes_no(self):
        self.h.lua.execute('''
            dialog:SlotAction(1)
            assert(dialog.DialogMode=='INSTANT' and #requests==0, 'opening never spends meso')
            assert(shown['FacilityDialog']==true and shown['FacilityDialog/CostConfirmPanel']==true)
            assert(shown['FacilityDialog/Panel']==false and shown['FacilityDialog/ScoutPanel']==false, 'the M dialog stays hidden')
            local p='FacilityDialog/CostConfirmPanel/'
            assert(txt(p..'Title').Text==labels['ui.facility.clinic.instant_title'])
            assert(txt(p..'Cost/Row1/Label').Text=='보유 메소' and txt(p..'Cost/Row1/Amount').Text=='50,000')
            assert(txt(p..'Cost/Row2/Label').Text=='소모 메소' and txt(p..'Cost/Row2/Amount').Text=='30,000')
            assert(txt(p..'Cost/Row1/Amount').FontColor=='#1F3359')
            assert(dialog:Node(p..'Cost/Row1/Icon').SpriteGUIRendererComponent.ImageRUID=='ruid:UI.FACILITY_UPGRADE.MESO')
            assert(txt(p..'Question').Text=='메소를 소모해 치료를 즉시 완료할까요?' and txt(p..'Question').FontColor=='#1F3359')
            assert(txt(p..'Yes').Text=='예' and txt(p..'No').Text=='아니오')
            assert(yes()==true)
        ''')

    def test_yes_sends_the_same_request_once_and_locks(self):
        self.h.lua.execute('''
            dialog:SlotAction(1)
            dialog:Confirm()
            assert(#requests==1 and requests[1].job=='JOB_1' and requests[1].id=='clinic-instant-guid-1')
            assert(dialog.Busy and dialog:OwnsResult('InstantCompleteClinicJob',{clientActionId='clinic-instant-guid-1'}))
            assert(yes()==false, 'pending request disables Yes')
            dialog:Confirm();assert(#requests==1, 'busy dialog cannot send twice')
            dialog:OnResult(true)
            assert(dialog.DialogMode=='' and shown['FacilityDialog']==false and not dialog.Busy)
        ''')

    def test_short_meso_paints_owned_red_warns_and_disables_yes(self):
        self.h.lua.execute('''
            snapshot.gold=1000;dialog:SlotAction(1)
            local p='FacilityDialog/CostConfirmPanel/'
            assert(txt(p..'Cost/Row1/Amount').Text=='1,000' and txt(p..'Cost/Row1/Amount').FontColor=='#D24040')
            assert(txt(p..'Cost/Row2/Amount').FontColor=='#1F3359')
            assert(txt(p..'Question').Text=='메소가 부족합니다.' and txt(p..'Question').FontColor=='#D24040')
            assert(yes()==false and #requests==0)
            snapshot.gold=30000;dialog:RenderDialog()
            assert(yes()==true and txt(p..'Question').FontColor=='#1F3359', 'exact balance is enough')
        ''')

    def test_ready_job_is_free_and_missing_job_asks_reload(self):
        self.h.lua.execute('''
            DateTime.UtcNow.Elapsed=100000;dialog.DialogMode='INSTANT';dialog.SelectedJob='JOB_1';dialog:RenderDialog()
            local p='FacilityDialog/CostConfirmPanel/'
            assert(txt(p..'Cost/Row2/Amount').Text=='0' and yes()==true)
            dialog.SelectedJob='GONE';dialog:RenderDialog()
            assert(dialog:Node(p..'Cost/Row1').Enable==false and dialog:Node(p..'Cost/Row2').Enable==false)
            assert(txt(p..'Question').Text==labels['ui.facility.clinic.instant_reload'] and yes()==false)
        ''')

    def test_no_close_and_failure_message_keep_dismiss_and_ownership(self):
        self.h.lua.execute('''
            dialog:SlotAction(1)
            assert(dialog:CloseDialog() and dialog.DialogMode=='' and shown['FacilityDialog']==false and #requests==0)
            dialog:SlotAction(1);dialog:Confirm()
            dialog:OnResult(false)
            assert(dialog.DialogMode=='INSTANT' and not dialog.Busy and yes()==true, 'failure keeps the popup for retry')
            dialog:ShowDialogMessage('실패: GOLD_LOW')
            local q=txt('FacilityDialog/CostConfirmPanel/Question')
            assert(q.Text=='실패: GOLD_LOW' and q.FontColor=='#D24040')
            dialog.DialogMode='CANCEL';dialog:ShowDialogMessage('other')
            assert(txt('FacilityDialog/Panel/Summary').Text=='other', 'M dialog modes keep the summary line')
        ''')

    def test_bindings_route_no_close_to_close_dialog_and_yes_to_confirm(self):
        source = (ROOT / 'RootDesk/MyDesk/Facility/UI/FacilityClinicUILogic.mlua').read_text(encoding='utf-8')
        bind = re.search(r'method void Bind\(\)(.*?)\n\tend', source, re.S).group(1)
        close_list = re.search(r'for _, path in ipairs\(\{(.*?)\}\) do\s*\n\s*_UIScreenStateLogic:BindClick\(handlers, self:Node\("FacilityDialog/" \.\. path\), function\(\) self:CloseDialog\(\) end\)', bind, re.S)
        self.assertIsNotNone(close_list)
        for path in ('"Dim"', '"CostConfirmPanel/Close"', '"CostConfirmPanel/No"'):
            self.assertIn(path, close_list.group(1))
        self.assertIn('self:Node("FacilityDialog/CostConfirmPanel/Yes"), function() self:Confirm() end', bind)
        manager = (ROOT / 'RootDesk/MyDesk/Facility/UI/FacilityManagementUILogic.mlua').read_text(encoding='utf-8')
        self.assertNotIn('_FacilityClinicUILogic:Text("FacilityDialog/Panel/Summary"', manager)
        self.assertEqual(manager.count('_FacilityClinicUILogic:ShowDialogMessage(self.StatusText.Text)'), 2)

    def test_authored_panel_is_s_size_with_meso_rows_and_yes_left_of_no(self):
        script = r'''
const path=require("node:path");
const {UIBuilder}=require(path.resolve("tools/msw/builders/lib/project_ui_builder.cjs"));
const b=UIBuilder.read(path.resolve("ui","FacilityManagementUI"+String.fromCharCode(46)+"ui"));
const P="ScreenRoot/Window/FacilityDialog/CostConfirmPanel";
const at=p=>b.listEntities().find(e=>e.path==="/ui/FacilityManagementUI/"+p)||null;
const sprite=p=>(b.getComponent(p,"MOD.Core.SpriteGUIRendererComponent")||{}).ImageRUID;
const order=["Dim","Panel","ScoutPanel","CostConfirmPanel"].map(n=>b.find("ScreenRoot/Window/FacilityDialog/"+n).jsonString.displayOrder);
process.stdout.write(JSON.stringify({panel:at(P),row1:at(P+"/Cost/Row1"),row2:at(P+"/Cost/Row2"),yes:at(P+"/Yes"),no:at(P+"/No"),
  close:at(P+"/Close"),question:at(P+"/Question"),icon:sprite(P+"/Cost/Row1/Icon"),rowBg:sprite(P+"/Cost/Row1"),order,
  scout:at("ScreenRoot/Window/FacilityDialog/ScoutPanel"),m:at("ScreenRoot/Window/FacilityDialog/Panel")}));
'''
        out = subprocess.run(['node', '-e', script], cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(out.returncode, 0, out.stderr)
        data = json.loads(out.stdout.strip().splitlines()[-1])
        self.assertEqual(data['panel']['size'], [760, 480])
        self.assertFalse(data['panel']['enable'])
        self.assertEqual(data['icon']['DataId'], 'af1d69e034b449bfb12a736c42bb9c72')
        self.assertEqual(data['rowBg']['DataId'], '9ffc2b3369314e468c540876d574c5a2')
        self.assertGreater(data['row1']['pos'][1], data['row2']['pos'][1])
        self.assertLess(data['question']['pos'][1], data['row2']['pos'][1])
        self.assertLess(data['yes']['pos'][1], data['question']['pos'][1])
        self.assertLess(data['yes']['pos'][0], data['no']['pos'][0])
        self.assertGreaterEqual(min(data['yes']['size'][1], data['close']['size'][0]), 88)
        self.assertEqual(data['order'], [0, 1, 2, 3])
        self.assertEqual(data['scout']['size'], [760, 360])
        self.assertEqual(data['m']['size'], [1100, 820])


if __name__ == '__main__':
    unittest.main(verbosity=2)
