"""Click/recycle/search and review lifetime, using authored workspace methods and isolated UI ports."""
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT / 'tools/msw/tests/ui'))
import operator_workspace_regression as existing


class MailAssetGridTests(unittest.TestCase):
    def setUp(self):
        fixture=existing.OperatorWorkspaceTests()
        fixture.setUp()
        self.h=fixture.h
        self.h.lua.execute('''
install(1,'normal')
_OperatorOperationPresenterLogic.IsClient=function() return true end
_GrowthItemCatalogLogic={GetSnapshot=function() return {} end,ItemName=function(_,snapshot,id) return id end}
_PresentationAssetCatalogLogic={GetEquipmentVisual=function() return {iconImageRuid='sword-icon'} end,
 GetSkillDisplayName=function(_,id) return 'named-'..id end,GetRuid=function() return 'energy-icon' end}
_RewardIconStripPresenterLogic={IconRuid=function(_,id) return 'icon-'..id end}
_SkillStoneIconPresentationLogic={Clear=function() end,Apply=function() end}
TextInputValueChangeEvent='TextInputValueChangeEvent'
local grid=_OperatorWorkspaceViewSupportLogic:Control('PageHost/AssetPage/Grid')
grid.GridViewComponent={Refresh=function() end}
_OperatorWorkspaceViewSupportLogic:Control('PageHost/ActionPage/AssetIcon').SpriteGUIRendererComponent={}
function cell(id)
 local children={Icon={SpriteGUIRendererComponent={}},Label={TextGUIRendererComponent={}}}
 return {Id=id,GetChildByName=function(_,name) return children[name] end,
  ConnectEvent=function(_,event,callback) return callback end,DisconnectEvent=function() end}
end
admin.AdminSnapshot.mailAssets={
 {id='gold',kind='GOLD',category='CURRENCY',maxQuantity=1000},
 {id='energy',kind='ENERGY',category='CURRENCY',maxQuantity=1000},
 {id='material',kind='STACKABLE',category='MATERIAL',maxQuantity=100},
 {id='skill_stone.skill_monster_test',kind='STACKABLE',category='SKILL',maxQuantity=100},
 {id='sword',kind='EQUIPMENT',category='EQUIPMENT',maxQuantity=20}}
_GameRequestBridgeFeatureLogic.RequestPreviewOperatorCompensation=function(_,bridge,raw,id)
 previewRequest=_HttpService:JSONDecode(raw) previewRequestId=id previewCalls=previewCalls+1
end
workspace.ProfileCode='PROFILE01'
workspace:WireAssetInputs()
''')

    def test_icon_click_opens_quantity_form_and_transmits_selected_identity(self):
        self.h.lua.execute('''
workspace:BeginCompensation()
assert(controls['PageHost/AssetPage'].Enable and not controls['PageHost/GridPage'].Enable)
local tile=cell('first') workspace:RenderAssetCell(2,tile)
workspace.Handlers['asset-cell:first'].connection()
assert(workspace.PageId=='COMPENSATION_EDIT' and workspace.DraftAssetId=='energy')
_OperatorWorkspaceViewSupportLogic:SetInput('PageHost/ActionPage/Quantity','42')
_OperatorWorkspaceViewSupportLogic:SetInput('PageHost/ActionPage/Reason','investigation')
workspace:ReviewDraft()
assert(previewCalls==1 and previewRequest.assets[1].quantity=='42')
assert(previewRequest.assets[1].id=='energy' and previewRequest.assets[1].kind=='ENERGY')
''')

    def test_recycled_cell_selects_latest_item(self):
        self.h.lua.execute('''
workspace:BeginCompensation()
local tile=cell('reused') workspace:RenderAssetCell(1,tile)
local click=workspace.Handlers['asset-cell:reused'].connection
workspace:RenderAssetCell(5,tile)
assert(workspace.Handlers['asset-cell:reused'].connection==click)
click()
assert(workspace.DraftAssetId=='sword' and workspace.DraftAssetKind=='EQUIPMENT')
''')

    def test_filter_and_named_skill_search_cover_every_category(self):
        self.h.lua.execute('''
workspace:BeginCompensation() assert(#workspace._T.filteredAssets==5)
workspace:FilterAssetGrid('CURRENCY') assert(#workspace._T.filteredAssets==2)
workspace:FilterAssetGrid('ITEM') assert(#workspace._T.filteredAssets==1)
_OperatorWorkspaceViewSupportLogic:SetInput('PageHost/AssetPage/Search','named-skill_monster')
workspace:FilterAssetGrid('ALL')
assert(#workspace._T.filteredAssets==1 and workspace._T.filteredAssets[1].category=='SKILL')
''')

    def test_paid_and_free_twins_are_named_apart(self):
        # Same-name, same-icon balances split by origin read "(유료)"/"(무료)"; other items keep their plain name.
        self.h.lua.execute('''
local copy=_PresentationCopyCatalogLogic
local texts={['ui.p2.admin2.workspace.asset_origin_format']='%s (%s)',
 ['ui.p2.admin2.workspace.crystal_grade_paid']='PAID',['ui.p2.admin2.workspace.crystal_grade_free']='FREE'}
_PresentationCopyCatalogLogic={Text=function(_,key) return texts[key] or key end}
local presenter=_OperatorOperationPresenterLogic.AssetName
_OperatorOperationPresenterLogic.AssetName=function(_,id) return 'name-'..string.gsub(id,'_free$','') end
local function name(id) return workspace:MailAssetName({id=id,kind='WALLET',category='TICKET'}) end
local paid,free,plain=name('scout_ticket'),name('scout_ticket_free'),name('appearance_token')
local stonePaid,stoneFree=name('engraving_refine_stone'),name('engraving_refine_stone_free')
_PresentationCopyCatalogLogic=copy _OperatorOperationPresenterLogic.AssetName=presenter
assert(paid=='name-scout_ticket (PAID)' and free=='name-scout_ticket (FREE)',paid..'|'..free)
assert(stonePaid=='name-engraving_refine_stone (PAID)' and stoneFree=='name-engraving_refine_stone (FREE)')
assert(plain=='name-appearance_token',plain)
''')

    def test_quantity_edit_invalidates_approval_and_pending_reply(self):
        self.h.lua.execute('''
workspace:BeginCompensation() workspace:OpenCompensationAsset(admin.AdminSnapshot.mailAssets[2])
workspace.PageId='COMPENSATION_REVIEW'
workspace._T.previewId='approved' workspace._T.approvedKind='COMPENSATION'
workspace._T.approvedTarget='PROFILE01' workspace._T.mailRequest='pending-old'
workspace._T.assetInputHandlers['PageHost/ActionPage/Quantity'].connection()
assert(workspace.PageId=='COMPENSATION_EDIT' and workspace._T.previewId=='' and workspace._T.mailRequest=='')
workspace:CommitDraft() assert(commitCalls==0)
''')

    def test_invalid_quantity_never_requests_preview(self):
        self.h.lua.execute('''
workspace:BeginCompensation() workspace:OpenCompensationAsset(admin.AdminSnapshot.mailAssets[5])
_OperatorWorkspaceViewSupportLogic:SetInput('PageHost/ActionPage/Reason','investigation')
for _,quantity in ipairs({'21','-1','1.5','1e3','0','01'}) do
 _OperatorWorkspaceViewSupportLogic:SetInput('PageHost/ActionPage/Quantity',quantity)
 workspace:ReviewDraft()
end
assert(previewCalls==0)
''')

    def test_notice_to_custom_mail_review_restores_visible_approved_commit(self):
        self.h.lua.execute('''
workspace:BeginNotice()
assert(not controls['PageHost/ActionPage/CommitButton'].Enable)
workspace:BeginCompensation();workspace:OpenCompensationAsset(admin.AdminSnapshot.mailAssets[2])
local commit=controls['PageHost/ActionPage/CommitButton']
assert(commit.Enable and not commit.ButtonComponent.Enable, 'draft final action is visible but unapproved')
_OperatorWorkspaceViewSupportLogic:SetInput('PageHost/ActionPage/Reason','investigation')
workspace:ReviewDraft()
workspace:RenderDraftActions();assert(not commit.ButtonComponent.Enable)
deliver_workspace('PreviewOperatorCompensation',previewRequestId,{targetProfileCode='PROFILE01',
 previewId='approved-mail',attachmentJson='{}',retentionDays=7,message='review'})
assert(workspace.PageId=='COMPENSATION_REVIEW' and commit.Enable and commit.ButtonComponent.Enable)
local state=workspace:CaptureState()
workspace:BeginRole();assert(not commit.Enable)
workspace:RestorePageState(state)
assert(workspace.PageId=='COMPENSATION_EDIT' and commit.Enable and not commit.ButtonComponent.Enable)
assert(workspace._T.previewId=='' and commitCalls==0)
''')


if __name__=='__main__': unittest.main()
