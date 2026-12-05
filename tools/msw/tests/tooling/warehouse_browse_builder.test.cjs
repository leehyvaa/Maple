"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs"),os=require("node:os"),path=require("node:path");
const {execFileSync}=require("node:child_process");
const {UIBuilder}=require("../../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const {apply}=require("../../builders/patch_warehouse_browse_controls.cjs");
const root=path.resolve(__dirname,"../../../..");
const scratch=fs.mkdtempSync(path.join(os.tmpdir(),"warehouse-browse-"));
const originalLog=console.log;
try {
  const input=path.join(scratch,"ExpeditionMaintenanceUI.ui");
  fs.writeFileSync(input,execFileSync("git",["show","HEAD:ui/ExpeditionMaintenanceUI.ui"],{cwd:root,maxBuffer:16*1024*1024}));
  console.log=()=>{};
  const b=UIBuilder.read(input);
  const before=new Map(b.listEntities().map(e=>[e.path,JSON.stringify(b.find(e.path))]));
  apply(b);
  const first=JSON.stringify(b.build());
  apply(b);
  assert.equal(JSON.stringify(b.build()),first,"repeated patch keeps UUIDs, bindings and layout");
  const changed=[...before].filter(([p,text])=>JSON.stringify(b.find(p))!==text).map(([p])=>p)
    .filter(p=>!p.includes('/WarehouseBrowse')&&!p.includes('/WarehouseFilterPopup')&&!p.includes('/WarehouseFilterDismissOutside')&&!p.includes('/WarehousePanels')
      // Created by this builder (b.text upsert), so re-authoring it is ownership, not drift.
      &&!p.endsWith('/GrowthItemsTab/GrowthItemTooltip/OwnedCount'));
  const allowed=new Set([
    "/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/EquipmentTab/EquipmentGridPanel/EquipmentGrid",
    "/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/GrowthItemsTab/GrowthItemScroll",
    "/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/EquipmentTab/EquipmentGridPanel",
    "/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/EquipmentTab/CurrentPanel",
    "/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/GrowthItemsTab/StorageGridPanel",
    "/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/GrowthItemsTab/GrowthItemTooltip",
    "/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/EquipmentTab/EquipmentGridPanel/EquipmentGrid/EquipmentGridSlot1",
    "/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/EquipmentTab/EquipmentGridPanel/EquipmentGrid/EquipmentGridSlot1/MotionContent",
    "/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/GrowthItemsTab/GrowthItemScroll/GrowthItemSlot1",
    "/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/GrowthItemsTab/GrowthItemScroll/GrowthItemSlot1/MotionContent"]);
  assert(changed.every(p=>allowed.has(p)),"existing changes stay within the two grid viewports");
  const w='ScreenRoot/Window',f=w+'/WarehouseBrowse/Filter';
  assert(!b.find(w+'/WarehouseFilterPopup'));
  assert.equal(b.getComponent(f,'script.UIDropdown').DropdownDirection,1);
  for(const child of ['Btn','GridView','Item','Img_Outline']) assert(b.find(f+'/'+child));
  assert(!b.find(f+'/Btn/Img_Icon'));
  assert(b.hasComponent(f+'/Item','script.UIDropdownItem'));
  const filter=b.getComponent(f+'/Btn','MOD.Core.UITransformComponent');
  const sort=b.getComponent(w+'/WarehouseBrowse/Sort','MOD.Core.UITransformComponent');
  assert.equal(filter.RectSize.y*filter.UIScale.y,44);
  assert.equal(sort.RectSize.y*sort.UIScale.y,44);
  assert.equal(filter.RectSize.x/sort.RectSize.x,1);
  const filterRoot=b.getComponent(f,'MOD.Core.UITransformComponent');
  assert.equal(sort.anchoredPosition.x-sort.RectSize.x/2-(filterRoot.anchoredPosition.x+112/2),8);
  const transform=p=>b.getComponent(w+'/'+p,'MOD.Core.UITransformComponent');
  const list=transform('WarehousePanels/List'),detail=transform('WarehousePanels/Detail');
  assert(!b.hasComponent(w+'/WarehousePanels','MOD.Core.SpriteGUIRendererComponent'),'shared container draws no full-screen surface');
  assert(b.hasComponent(w+'/WarehousePanels','MOD.Core.CanvasGroupComponent'));
  const edge=(key,sign)=>{const t=transform('WarehouseTabs/'+key);return t.anchoredPosition.x+sign*t.RectSize.x*t.UIScale.x/2};
  assert.equal(list.anchoredPosition.x-list.RectSize.x/2,edge('WEAPON',-1));
  // Seven tabs since soul stones (2026-10-22): five over the list, skill and soul stones over the detail card.
  assert.equal(list.anchoredPosition.x+list.RectSize.x/2,edge('MATERIAL',1));
  assert.equal(detail.anchoredPosition.x-detail.RectSize.x/2,edge('SKILL_STONE',-1));
  assert.equal(detail.anchoredPosition.x+detail.RectSize.x/2,edge('SOUL_STONE',1));
  for(const p of ['EquipmentTab/EquipmentGridPanel','EquipmentTab/CurrentPanel','GrowthItemsTab/StorageGridPanel','GrowthItemsTab/GrowthItemTooltip'])
    assert.equal(b.getComponent(w+'/'+p,'MOD.Core.SpriteGUIRendererComponent').Enable,false);
  assert.equal(b.getComponent(w+'/EquipmentTab/EquipmentGridPanel/EquipmentGrid','MOD.Core.UITransformComponent').RectSize.y,704);
  assert.equal(b.getComponent(w+'/GrowthItemsTab/GrowthItemScroll','MOD.Core.UITransformComponent').RectSize.y,704);
  for(const p of ['EquipmentTab/EquipmentGridPanel/EquipmentGrid','GrowthItemsTab/GrowthItemScroll']) {
    const g=b.getComponent(w+'/'+p,'MOD.Core.GridViewComponent');
    assert.equal(g.FixedCount,10);assert.equal(g.FixedType,0);
    assert.equal(g.CellSize.x,g.CellSize.y);
    assert.deepEqual(g.Padding,{left:0,right:0,top:0,bottom:0});
    assert.equal(10*g.CellSize.x+9*g.Spacing.x,924);
    assert.equal(g.ScrollBarVisible,2);assert.equal(g.UseScroll,true);
  }
  for(const p of [f+'/Btn',w+'/WarehouseBrowse/Sort',f+'/Item'])
    assert.equal(b.getComponent(p,'MOD.Core.TextGUIRendererComponent').BestFit,false);
  assert.equal(b.getComponent(f+'/Item','MOD.Core.ButtonComponent').Transition,0);
  const owned=transform('GrowthItemsTab/GrowthItemTooltip/OwnedCount');
  assert.equal(owned.AlignmentOption,5);assert.deepEqual(owned.Pivot,{x:1,y:1});
  assert.equal(b.getComponent(w+'/WarehouseFilterDismissOutside','MOD.Core.SpriteGUIRendererComponent').Color.a,0);
  console.log=originalLog;
  console.log("Warehouse builder PASS: shared panels, fixed fonts, ten fitted columns, symmetric padding, hidden bars");
} finally {
  console.log=originalLog;
  // Only this exact temporary directory is removed.
  fs.rmSync(scratch,{recursive:true,force:true});
}
