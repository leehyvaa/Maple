"use strict";
const fs=require("node:fs");
const {UIBuilder}=require("./lib/project_ui_builder.cjs");
const {patchAuthoredLayout}=require("./lib/patch_authored_layout.cjs");
const UI="ui/PartyStatusHudUI.ui";
const MLUA="RootDesk/MyDesk/Shared/UI/PartyStatusHudUILogic.mlua";
const COMMON="ScreenRoot/PlayerPartyRoot/CommonStatuses";
function applyExplorationStatusStrip(b) {
  // MSW requires BlocksRaycasts for child hover input. Blank HUD areas have no raycast target.
  b.patchComponent('/ui/PartyStatusHudUI','MOD.Core.CanvasGroupComponent',{BlocksRaycasts:true,Interactable:true});
  const rows=fs.readFileSync("RootDesk/MyDesk/Data/Catalogs/PartyStatusHudPresentationRuleData.csv","utf8").trim().split(/\r?\n/).slice(1);
  const rules=Object.fromEntries(rows.map(row=>{const cells=row.split(",");return [cells[0],Number(cells[1])];}));
  const size=rules.STATUS_SLOT_SIZE, gap=rules.STATUS_SLOT_GAP, count=rules.STATUS_SLOT_COUNT;
  b.empty(COMMON,{anchor:"top-left",pivot:[0,1],pos:[20,-48],rect_size:[300,40],enable:false});
  b.empty(`${COMMON}/StatusStrip`,{anchor:"top-left",pivot:[0,1],pos:[0,-4],rect_size:[300,32]});
  for(let slot=1;slot<=count;slot++) {
    const p=`${COMMON}/StatusStrip/Slot${slot}`;
    b.sprite(p,{anchor:"top-left",pivot:[0,1],pos:[(slot-1)*(size+gap),0],rect_size:[size,size],
      color:{r:.12,g:.14,b:.18,a:.65},raycast:true,enable:false});
    b.upsertComponent(p,"MOD.Core.UITouchReceiveComponent",{Enable:true});
    b.sprite(`${p}/Icon`,{anchor:"stretch",rect_size:[size,size],sprite_type:0,color:"#FFFFFF",raycast:false,enable:false});
  }
  for(let slot=count+1;slot<=8;slot++) if(b.find(`${COMMON}/StatusStrip/Slot${slot}`)) b.remove(`${COMMON}/StatusStrip/Slot${slot}`);
  // Keep the authored combat layout; the node HUD shifts its member cards at runtime.
  patchAuthoredLayout(b,"ScreenRoot/TooltipRoot",{rect_size:[rules.TOOLTIP_WIDTH,rules.TOOLTIP_HEIGHT]});
  patchAuthoredLayout(b,"ScreenRoot/TooltipRoot/Title",{pos:[12,-10],rect_size:[rules.TOOLTIP_WIDTH-24,32]});
  patchAuthoredLayout(b,"ScreenRoot/TooltipRoot/Body",{pos:[12,-50],rect_size:[rules.TOOLTIP_WIDTH-24,rules.TOOLTIP_HEIGHT-62]});
  b.patchComponent("ScreenRoot/TooltipRoot/Title","MOD.Core.TextGUIRendererComponent",{FontSize:24,BestFit:true,MinSize:20,MaxSize:24,Overflow:1});
  b.patchComponent("ScreenRoot/TooltipRoot/Body","MOD.Core.TextGUIRendererComponent",{FontSize:20,BestFit:true,MinSize:18,MaxSize:20,Overflow:1});
  return b;
}
module.exports={applyExplorationStatusStrip,COMMON};
if(require.main===module) applyExplorationStatusStrip(UIBuilder.read(UI)).write(UI,{bind:{mlua:MLUA,props:{CommonStatusRoot:COMMON}}});
