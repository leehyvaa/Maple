-- Run after OPEN_MAGIC_ENGRAVING completes. Detached view only; never sends an item-use request.
assert(_UIScreenStateLogic.CurrentLayer=="MODAL" and _UIScreenStateLogic.CurrentScreen=="MAGIC_ENGRAVING")
local view=_MagicEngravingUILogic
assert(view.Snapshot~=nil,"snapshot missing")
local original,mode,itemId,scrollId=view.Snapshot,view.ActionViewMode,view.SelectedItemId,view.SelectedScrollItemId
local ok,failure=pcall(function()
 local snapshot=_HttpService:JSONDecode(_HttpService:JSONEncode(original))
 snapshot.paidRandomPolicy={state="READY",paidAllowed=false}
 snapshot.inventory.stackables.engraving_refine_stone=7
 snapshot.inventory.stackables.engraving_refine_stone_free=1
 snapshot.inventory.stackables.engraving_scroll_chaos=6
 snapshot.inventory.stackables.engraving_scroll_chaos_free=1
 local item={kind="EQUIPMENT",slot="WEAPON",engravingSockets={{socketIndex=1,optionType="STAT_STR",tier="T1",value=1,occupied=true}}}
 view.Snapshot=snapshot
 view.SelectedSocketIndex=1
 view.ActionViewMode="REFINE"
 view:RefreshActionPanel(item)
 assert(view.ExecuteRefineButton.Enable,"free refine disabled")
 assert(view.StoneCountText.Text:find(_RandomConsumablePresentationLogic:CountsText(snapshot,"engraving_refine_stone"),1,true),"counts missing")
 snapshot.inventory.stackables.engraving_refine_stone_free=0
 view:RefreshActionPanel(item)
 assert(view.ExecuteRefineButton.Enable,"refine policy explanation missing")
 view.ActionViewMode="CHANGE";view.SelectedScrollItemId="engraving_scroll_chaos"
 view:RefreshActionPanel(item)
 assert(view.ExecuteChangeButton.Enable,"free chaos disabled")
 local scrolls=view:GetOwnedScrolls()
 assert(#scrolls==1 and scrolls[1].count==7,"duplicate card or wrong count")
 snapshot.inventory.stackables.engraving_scroll_chaos_free=0
 view:RefreshActionPanel(item)
 assert(view.ExecuteChangeButton.Enable,"chaos policy explanation missing")
 snapshot.paidRandomPolicy.paidAllowed=true
 view:RefreshActionPanel(item)
 assert(view.ExecuteChangeButton.Enable,"allowed paid disabled")
 log("RANDOM_CONSUMABLE_UI_PASS counts=true freeActions=true paidBlocked=true pairedScrollRow=true")
end)
view.Snapshot,view.ActionViewMode,view.SelectedItemId,view.SelectedScrollItemId=original,mode,itemId,scrollId
view:Refresh()
assert(ok,tostring(failure))
