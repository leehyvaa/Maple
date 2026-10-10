"use strict";
const U="MOD.Core.UITransformComponent",L="MOD.Core.LineGUIRendererComponent",PX="MOD.Core.PixelGUIRendererComponent";
// Only inventory/picker/mail/reward-summary grids. The entire shop and all single-item displays are excluded.
function isItemGridSlot(p){
  return /^\/ui\/ExpeditionMaintenanceUI\/.*(?:EquipmentGrid\/Template|EquipmentGrid\/EquipmentGridSlot\d+|GrowthItemScroll\/GrowthItemSlot\d+)$/.test(p)
    || /^\/ui\/ManualExplorationUI\/.*InventoryRoot\/ItemTemplate$/.test(p)
    || /^\/ui\/MagicEngravingUI\/.*(?:EquipmentGrid\/ItemTemplate|ScrollPickerPopup\/Window\/GridContainer\/Item\d+)$/.test(p)
    || /^\/ui\/MailboxUI\/.*\/AttachmentItemTemplate$/.test(p)
    || /^\/ui\/RewardSummaryUI\/.*ScrollViewport\/Content\/ItemTemplate$/.test(p);
}
function gradeFramePath(b,slot){return b.find(slot+"/MotionContent")?slot+"/MotionContent/GradeFrame":slot+"/GradeFrame";}
function applyItemGradeFrames(b){
  let changed=0;
  const slots=b.listEntities().filter(e=>isItemGridSlot(e.path));
  const allowed=new Set(slots.map(e=>gradeFramePath(b,e.path)));
  for(const e of b.listEntities()){
    if(!b.find(e.path))continue;
    if(/\/[^/]*GradeSlot$/.test(e.path)){b.remove(e.path);changed++;continue;}
    if(e.path.endsWith("/GradeFrame")&&!allowed.has(e.path)){b.remove(e.path);changed++;}
    if(e.path.endsWith("/ExplorationGradeStrip")&&e.enable!==false){b.patch(e.path,{enable:false});changed++;}
  }
  for(const slot of slots){
    const frame=gradeFramePath(b,slot.path),size=b.getComponent(frame.slice(0,frame.lastIndexOf("/")),U).RectSize;
    const width=Math.max(8,size.x-4),height=Math.max(2,Math.round(size.y*0.1533168)),bottomY=-size.y/2+5+height/2;
    const current=b.getComponent(frame,U);
    if(current?.RectSize.x===width&&current?.RectSize.y===height&&current?.anchoredPosition.y===bottomY&&!b.hasComponent(frame,L)
      &&b.getComponent(frame,"MOD.Core.CanvasGroupComponent")?.BlocksRaycasts===false
      &&b.hasComponent(frame,PX))continue;
    if(b.find(frame))b.remove(frame);
    b.empty(frame,{pos:[0,bottomY],rect_size:[width,height],pivot:[0.5,0.5],enable:false});
    b.addComponent(frame,"MOD.Core.CanvasGroupComponent",{GroupAlpha:1,BlocksRaycasts:false,Interactable:false});
    b.patch(frame,{display_order:10});
    // Keep the renderer on the frame itself: inactive native templates can omit nested part entities.
    b.addComponent(frame,PX,{Width:1,Height:1,RaycastTarget:false,Enable:true});
    changed++;
  }
  return changed;
}
module.exports={isItemGridSlot,gradeFramePath,applyItemGradeFrames};
