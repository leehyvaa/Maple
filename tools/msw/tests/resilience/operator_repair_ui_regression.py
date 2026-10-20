"""Fixed recipe operator form: authored UI flow, native controls/network as detached ports."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class OperatorRepairUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.lua = cls.h.lua
        for name in ('OperatorAccountRepairUILogic', 'UIRequestWaitLogic'):
            cls.h.load_class(name)
        cls.h.load_class('OperatorWorkspaceUILogic', {'OnAction'})
        cls.h.load_class('OperatorWorkspaceViewSupportLogic', {'ApplyToolLabels'})

    def setUp(self):
        self.lua.execute('''
          isvalid=function(v)return type(v)=='table' end
          Vector2=function(x,y)return {x=x,y=y}end
          log=function()end;log_warning=function()end;log_error=function()end
          _DataStorageService=setmetatable({},{__index=function()error('NO_UI_DB')end})
          _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
          _FeatureClientLogic={IsEnabled=function()return true end}
          Environment={IsMakerPlay=function()return false end}
          local serial=0;_UtilLogic={NewGuid=function()serial=serial+1 return 'id:'..serial end}
          values={};texts={};controls={};calls={};enabled=true
          view=_OperatorWorkspaceViewSupportLogic
          view.OwnRoleState='ready';view.OwnRole={verified=true,roles={'SECURITY_ADMIN'}}
          view.Input=function(_,key)return values[key] or '' end
          view.SetInput=function(_,key,value)values[key]=value end
          view.SetText=function(_,key,value)texts[key]=value end
          view.SetFieldLabels=function()end;view.W=function(_,key)return key end
          view.Reason=function(_,code)return code end
          view.Control=function(_,key)
            controls[key]=controls[key] or {Enable=true,ButtonComponent={Enable=true},TextGUIRendererInputComponent={Enable=true},UITransformComponent={},TextGUIRendererComponent={}}
            return controls[key]
          end
          view.SetEnabled=function(_,key,value)view:Control(key).Enable=value end
          view.Bridge=function()return {} end
          for _,name in ipairs({'RequestPreviewOperatorRepair','RequestCommitOperatorRepair','RequestGetOperatorRepairStatus'})do
            _GameRequestBridgeFeatureLogic=_GameRequestBridgeFeatureLogic or {}
            _GameRequestBridgeFeatureLogic[name]=function(_,bridge,raw,id)table.insert(calls,{name=name,request=_HttpService:JSONDecode(raw),id=id})end
          end
          waiters=_UIRequestWaitLogic;waiters:OnEndPlay();waiters:RegisterPolicyPort({enabled=function()return enabled end})
          repair=_OperatorAccountRepairUILogic;repair:OnEndPlay();repair:Enter('abc12')
          values[repair.Root..'Reason']='verified case reason';values[repair.Root..'CaseId']='CASE-1'
          function preview()
            repair:Review();local id=calls[#calls].id
            local payload={previewId='preview-1',operationId='operation-1',targetProfileCode='abc12',recipeId=repair.RecipeId,
              originalBytes=100,writeKeyCount=2,writeBytes=200,estimatedSetCredits=2,requiresRepair=true,effectState='PREVIEW'}
            repair:ApplyResponse('PreviewOperatorRepair',id,true,'OK',payload)
            return payload
          end
        ''')

    def test_server_review_binds_signature_target_recipe_and_single_commit_identity(self):
        self.lua.execute('''
          local payload=preview();assert(repair.PreviewId=='preview-1')
          repair:Commit();repair:Commit()
          assert(#calls==2 and calls[2].name=='RequestCommitOperatorRepair')
          assert(calls[2].request.previewId=='preview-1' and next(calls[2].request,'previewId')==nil)
          assert(repair.CommitIntent.operationId=='operation-1' and not calls[2].id:find(':',1,true))
          assert(not controls[repair.Root..'CommitButton'].ButtonComponent.Enable)
          assert(not controls[repair.Root..'Quantity'].TextGUIRendererInputComponent.Enable)
        ''')

    def test_changed_fields_recipe_or_visit_cannot_reuse_approval(self):
        self.lua.execute('''
          preview();values[repair.Root..'Reason']='different reason';repair:Commit();assert(#calls==1)
          repair:OnUpdate(.1);assert(repair.PreviewId=='')
          preview();repair:CycleRecipe();repair:Commit();assert(#calls==2 and repair.PreviewId=='')
          preview();repair:SetVisible(false);repair:Enter('abc12');repair:Commit();assert(#calls==3 and repair.PreviewId=='')
        ''')

    def test_unverified_role_or_no_repair_plan_never_enables_commit(self):
        self.lua.execute('''
          view.OwnRole.verified=false;repair:Review();assert(#calls==0)
          view.OwnRole.verified=true;view.OwnRole.roles={'SUPPORT'};repair:Review();assert(#calls==0)
          view.OwnRole.roles={'SECURITY_ADMIN'};local payload=preview();payload.requiresRepair=false
          repair:Render();repair:Commit();assert(#calls==1 and not controls[repair.Root..'CommitButton'].ButtonComponent.Enable)
        ''')

    def test_unknown_commit_uses_two_status_reads_and_never_repeats_write(self):
        self.lua.execute('''
          preview();repair:Commit();local original=repair.CommitIntent.id
          waiters:Advance(2);assert(texts[repair.Root..'ErrorText']:find('pending',1,true))
          waiters:Advance(8);waiters:Advance(2);waiters:Advance(10);waiters:Advance(2);waiters:Advance(100)
          assert(#calls==4 and calls[3].name=='RequestGetOperatorRepairStatus' and calls[4].name=='RequestGetOperatorRepairStatus')
          assert(calls[3].request.operationId=='operation-1' and repair.CommitIntent.id==original)
          repair:SetVisible(false);repair:Enter('other');waiters:Advance(100);assert(#calls==4)
          assert(repair:Field('Quantity')=='abc12' and repair.CommitIntent.id==original)
        ''')

    def test_late_confirmation_never_paints_another_page_and_wrong_operation_cannot_finish(self):
        self.lua.execute('''
          preview();repair:Commit();local id=repair.CommitIntent.id
          repair:ApplyResponse('CommitOperatorRepair',id,true,'OK',{operationId='other',targetProfileCode='abc12',effectState='CONFIRMED'})
          assert(repair.CommitIntent~=nil)
          repair:SetVisible(false);texts[repair.Root..'Body']='OTHER PAGE'
          repair:ApplyResponse('CommitOperatorRepair',id,true,'OK',{operationId='operation-1',targetProfileCode='abc12',recipeId=repair.RecipeId,effectState='CONFIRMED',auditState='PENDING'})
          assert(repair.CommitIntent==nil and texts[repair.Root..'Body']=='OTHER PAGE')
        ''')

    def test_summary_whitelists_impact_and_never_renders_economic_or_raw_payload(self):
        self.lua.execute('''
          local summary=repair:Summary({targetProfileCode='abc12',recipeId='LEGACY_TERMINAL_V1',originalBytes=10,
            writeKeyCount=2,writeBytes=20,estimatedSetCredits=2,wallet={gold=999},raw='SECRET',effectState='UNCONFIRMED',auditState='PENDING'})
          assert(not summary:find('SECRET',1,true) and not summary:find('999',1,true))
          assert(summary:find('estimatedSetCredits',1,true) and summary:find('state_UNCONFIRMED',1,true))
        ''')

    def test_server_proven_not_started_releases_only_exact_operation_for_new_review(self):
        self.lua.execute('''
          preview();repair:Commit();local original=repair.CommitIntent.id
          repair:ApplyResponse('CommitOperatorRepair',original,false,'PREVIEW_STALE',nil)
          assert(repair.CommitIntent~=nil,'absence of proof became no-effect proof')
          repair:ApplyResponse('CommitOperatorRepair',original,false,'PREVIEW_STALE',{
            operationId='operation-1',targetProfileCode='abc12',recipeId=repair.RecipeId,effectState='NOT_STARTED'})
          assert(repair.CommitIntent==nil and repair.PreviewId=='')
          repair:Review();assert(#calls==3 and calls[3].name=='RequestPreviewOperatorRepair')
          assert(calls[2].name=='RequestCommitOperatorRepair')
        ''')

    def test_self_target_pending_is_not_completion_and_exact_status_releases_once(self):
        self.lua.execute('''
          preview();repair:Commit();local original=repair.CommitIntent.id
          repair:ApplyResponse('CommitOperatorRepair',original,true,'ACCEPTED',{
            operationId='operation-1',targetProfileCode='abc12',recipeId=repair.RecipeId,effectState='PENDING'})
          assert(repair.CommitIntent~=nil and texts[repair.Root..'Body']:find('state_PENDING',1,true))
          waiters:Advance(2);assert(#calls==3 and calls[3].name=='RequestGetOperatorRepairStatus')
          repair:ApplyResponse('GetOperatorRepairStatus',calls[3].id,true,'OK',{
            operationId='operation-1',targetProfileCode='abc12',effectState='CONFIRMED'})
          assert(repair.CommitIntent~=nil,'missing recipe accepted as complete')
          repair:RequestStatus()
          repair:ApplyResponse('GetOperatorRepairStatus',calls[4].id,true,'OK',{
            operationId='operation-1',targetProfileCode='abc12',recipeId=repair.RecipeId,effectState='CONFIRMED'})
          assert(repair.CommitIntent==nil)
          waiters:Advance(100);assert(#calls==4 and calls[2].name=='RequestCommitOperatorRepair')
        ''')

    def test_shared_workspace_routes_repair_controls_without_generic_mutations(self):
        self.lua.execute('''
          local workspace=_OperatorWorkspaceUILogic;workspace.PageId=repair.PageId
          workspace:OnAction('MAIL_TEMPLATE_PICK');assert(repair.RecipeId=='LEGACY_TERMINAL_V1')
          workspace:OnAction('PageHost/ActionPage/ReviewButton');assert(#calls==1 and calls[1].name=='RequestPreviewOperatorRepair')
          workspace:OnAction('PageHost/ActionPage/CommitButton');assert(#calls==1)
          local navigated='';workspace.PageId='TOOLS';workspace.NavigatePage=function(_,page)navigated=page end
          workspace:OnAction('PageHost/ToolsPage/Diagnostics');assert(navigated==repair.PageId)
          view.OwnRole.roles={'SUPPORT'};navigated='';workspace:OnAction('PageHost/ToolsPage/Diagnostics');assert(navigated=='')
        ''')

    def test_tools_menu_uses_existing_ninth_slot_and_hides_unverified_or_testing_entry(self):
        self.lua.execute('''
          view:ApplyToolLabels('TOOLS');local button=controls['PageHost/ToolsPage/Diagnostics']
          assert(button.Enable and button.UITransformComponent.anchoredPosition.x==456)
          assert(button.UITransformComponent.RectSize.x==418 and button.TextGUIRendererComponent.FontSize==27)
          view:ApplyToolLabels('TEST_TOOLS');assert(not button.Enable)
          view.OwnRoleState='unavailable';view:ApplyToolLabels('TOOLS');assert(not button.Enable)
        ''')


if __name__ == '__main__':
    unittest.main()
