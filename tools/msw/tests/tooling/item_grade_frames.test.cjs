"use strict";
const test=require("node:test"),assert=require("node:assert/strict"),fs=require("node:fs"),path=require("node:path");
const {UIBuilder}=require("../../builders/lib/project_ui_builder.cjs");
const {isItemGridSlot,gradeFramePath,applyItemGradeFrames}=require("../../builders/lib/item_grade_frame_policy.cjs");
const {readCsv}=require("../../builders/dataset_generation_support.cjs");
const ROOT=path.resolve(__dirname,"../../../.."),U="MOD.Core.UITransformComponent",L="MOD.Core.LineGUIRendererComponent",P="MOD.Core.PixelGUIRendererComponent";
test("all item borders belong to slots, stay inside bounds, and survive icon resizing/rebuild",()=>{
  const print=console.log;console.log=()=>{};
  try{
    let count=0, rewardSummaryCount=0;
    for(const file of fs.readdirSync(path.join(ROOT,"ui")).filter(f=>f.endsWith(".ui"))){
      const b=UIBuilder.read(path.join(ROOT,"ui",file));
      const slots=b.listEntities().filter(e=>isItemGridSlot(e.path));
      const ids=new Map(slots.map(e=>[e.path,b.getId(e.path)]));
      assert.equal(applyItemGradeFrames(b),0,"authoring policy must be idempotent: "+file);
      const allowed=new Set(slots.map(e=>gradeFramePath(b,e.path)));
      for(const e of b.listEntities()){
        if(e.path.endsWith('/GradeFrame'))assert(allowed.has(e.path),"non-grid border: "+e.path);
        assert(!e.path.endsWith('GradeSlot'),"single-icon decorative slot must be retired");
      }
      for(const e of slots){
        const slot=e.path,p=gradeFramePath(b,slot),u=b.getComponent(p,U);
        const bounds=b.getComponent(p.slice(0,p.lastIndexOf("/")),U).RectSize;
        assert.equal(b.getId(e.path),ids.get(e.path));
        assert(!b.hasComponent(p,L),"faint line renderer must be removed");
        assert.equal(b.getComponent(p,'MOD.Core.CanvasGroupComponent').BlocksRaycasts,false);
        assert.equal(u.anchoredPosition.x,0);
        assert.equal(u.anchoredPosition.y-u.RectSize.y/2,-bounds.y/2+5,"strip sits five pixels above cell bottom");
        assert(u.anchoredPosition.y+u.RectSize.y/2<0,"no top or side frame");
        assert(!b.hasComponent(p,"MOD.Core.ButtonComponent"));
        assert(!b.hasComponent(p,"MOD.Core.SpriteGUIRendererComponent"),"no opaque center or raycast overlay");
        const raster=b.getComponent(p,P);
        assert(raster?.Enable&&raster.RaycastTarget===false,"self-contained, input-free raster renderer");
        assert.equal(b.listEntities().filter(x=>x.path.startsWith(p+'/')).length,0,"no dormant nested renderer parts");
        assert.equal(u.RectSize.x,bounds.x-4);assert.equal(u.RectSize.y,Math.max(2,Math.round(bounds.y*0.1533168)));
        const frameId=b.getId(p),before=JSON.stringify(raster);
        const icon=b.find(slot+'/MotionContent/Icon')||b.find(slot+'/IconFrame/Icon')||b.find(slot+'/Icon');
        if(icon)b.patch(icon.path,{rect_size:[22,32]});
        assert.equal(applyItemGradeFrames(b),0,"native icon fitting must not resize its containing frame");
        assert.equal(b.getId(p),frameId);assert.equal(JSON.stringify(b.getComponent(p,P)),before);
        assert(!b.find(p+"/Shade1"));
        if(slot.startsWith('/ui/RewardSummaryUI/')) {
          assert(slot.endsWith('/ScrollViewport/Content/ItemTemplate'),"only the reward grid template has this border");
          rewardSummaryCount++;
        } else count++;
      }
      for(const e of b.listEntities().filter(e=>e.path.endsWith("/ExplorationGradeStrip")))assert.equal(e.enable,false);
    }
    assert.equal(count,14,"only inventory/picker/mail grids; the entire shop is excluded");
    assert.equal(rewardSummaryCount,1,"the added reward-summary grid shares the same input-free border contract");
    const shop=UIBuilder.read(path.join(ROOT,"ui/ShopUI.ui"));
    assert(!shop.listEntities().some(e=>e.path.endsWith('/GradeFrame')),"no shop grade borders");
  }finally{console.log=print;}
});
test("public equipment visuals carry the same levels as authoritative equipment definitions",()=>{
  const base=path.join(ROOT,"RootDesk/MyDesk/Data/Catalogs");
  const definitions=new Map(readCsv(path.join(base,"EquipmentCatalogData.csv")).rows.map(x=>[x.templateId,x.level]));
  const visuals=readCsv(path.join(base,"EquipmentVisualData.csv"));
  for(const row of visuals.rows)assert.equal(row.equipmentLevel,definitions.get(row.templateId),row.templateId);
  const visualIds=visuals.rows.map(row=>row.templateId);
  assert.equal(new Set(visualIds).size,visualIds.length,"each definition has one public visual");
  assert.deepEqual([...visualIds].sort(),[...definitions.keys()].sort(),"visuals cover the complete authoritative equipment catalog");
});
test("warehouse consumable detail shares list bounds and preserves sliced button artwork",()=>{
  const b=UIBuilder.read(path.join(ROOT,"ui/ExpeditionMaintenanceUI.ui"));
  const g="ScreenRoot/Window/GrowthItemsTab",detail=g+"/GrowthItemTooltip";
  const list=b.getComponent(g+"/StorageGridPanel",U),panel=b.getComponent(detail,U);
  assert.equal(panel.anchoredPosition.y,list.anchoredPosition.y);
  assert.equal(panel.RectSize.y,list.RectSize.y);
  const action=b.getComponent(detail+"/UseActionButton",U);
  assert.equal(action.anchoredPosition.y-action.RectSize.y/2,-panel.RectSize.y/2+16,"bottom padding");
  assert.equal(b.getComponent(detail+"/UseActionButton","MOD.Core.SpriteGUIRendererComponent").Type,1,"preserve slicing with runtime height compensation");
  const {applyWarehouseDetailLayout}=require("../../builders/lib/warehouse_detail_layout.cjs");
  assert.equal(applyWarehouseDetailLayout(b),0,"rebuild is idempotent");
});
