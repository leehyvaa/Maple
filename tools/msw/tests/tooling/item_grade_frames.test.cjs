"use strict";
const test=require("node:test"),assert=require("node:assert/strict"),fs=require("node:fs"),path=require("node:path");
const {UIBuilder}=require("../../builders/lib/project_ui_builder.cjs");
const {isItemIcon,applyItemGradeFrames}=require("../../builders/lib/item_grade_frame_policy.cjs");
const {readCsv}=require("../../builders/dataset_generation_support.cjs");
const ROOT=path.resolve(__dirname,"../../../.."),U="MOD.Core.UITransformComponent",L="MOD.Core.LineGUIRendererComponent";
test("all authored item icon surfaces have input-free rounded frames and preserve UUIDs on rebuild",()=>{
  const print=console.log;console.log=()=>{};
  try{
    let count=0;
    for(const file of fs.readdirSync(path.join(ROOT,"ui")).filter(f=>f.endsWith(".ui"))){
      const b=UIBuilder.read(path.join(ROOT,"ui",file));
      const icons=b.listEntities().filter(e=>isItemIcon(e.path));
      const ids=new Map(icons.map(e=>[e.path,b.getId(e.path)]));
      assert.equal(applyItemGradeFrames(b),0,"authoring policy must be idempotent: "+file);
      for(const e of icons){
        const p=e.path+"/GradeFrame",line=b.getComponent(p,L),u=b.getComponent(p,U);
        assert.equal(b.getId(e.path),ids.get(e.path));
        assert(line?.Loop && line.Points.length===32,p);
        assert.equal(u.anchoredPosition.x,0);assert.equal(u.anchoredPosition.y,0);
        assert(!b.hasComponent(p,"MOD.Core.ButtonComponent"));
        assert(!b.hasComponent(p,"MOD.Core.SpriteGUIRendererComponent"),"no opaque center or raycast overlay");
        const xs=line.Points.map(x=>x.Position.x),ys=line.Points.map(x=>x.Position.y);
        assert(Math.min(...xs)<0 && Math.max(...xs)>0 && Math.min(...ys)<0 && Math.max(...ys)>0,"four-side outline");
        assert(line.Points.every(x=>x.Width>=1&&x.Width<=2));
        assert(!b.find(p+"/Shade1"));count++;
      }
      for(const e of b.listEntities().filter(e=>e.path.endsWith("/ExplorationGradeStrip")))assert.equal(e.enable,false);
    }
    assert.equal(count,35,"item templates and static detail icons across eight screens");
  }finally{console.log=print;}
});
test("public equipment visuals carry the same levels as authoritative equipment definitions",()=>{
  const base=path.join(ROOT,"RootDesk/MyDesk/Data/Catalogs");
  const definitions=new Map(readCsv(path.join(base,"EquipmentCatalogData.csv")).rows.map(x=>[x.templateId,x.level]));
  const visuals=readCsv(path.join(base,"EquipmentVisualData.csv"));
  for(const row of visuals.rows)assert.equal(row.equipmentLevel,definitions.get(row.templateId),row.templateId);
  assert.equal(visuals.rows.length,72);
});
