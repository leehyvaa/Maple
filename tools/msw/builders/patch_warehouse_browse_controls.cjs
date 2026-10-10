"use strict";
// Full-height grids with a thin upward dropdown and adjacent grade direction button.
const path = require("node:path");
const { UIBuilder } = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const assets = require("../../../Docs/Assets/HomeBlueSoftVolumeAssets.json").assets;
const root = path.resolve(__dirname, "../../..");
const FILE = path.join(root, "ui/ExpeditionMaintenanceUI.ui");
const W = "ScreenRoot/Window", B = W + "/WarehouseBrowse", F = B + "/Filter";
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent";

function apply(b) {
  const gallerySkin = b.getComponent(W + "/Gallery/Filter0", S);
  const safe = assets.find(a => a.replaces === gallerySkin.ImageRUID.DataId && a.id.endsWith("-safe"));
  const buttonRuid = safe ? safe.ruid : gallerySkin.ImageRUID.DataId;
  if (b.find(W + "/WarehouseFilterPopup")) b.remove(W + "/WarehouseFilterPopup");
  b.empty(B, {anchor:"middle-center",pos:[-622,-513],rect_size:[232,44],pivot:[0.5,0.5],enable:false});
  b.empty(F, {anchor:"middle-center",pos:[-60,0],rect_size:[112,44],pivot:[0.5,0.5]});
  b.upsertComponent(F,"script.UIDropdown",{DropdownDirection:1,IsShowAll:true,UseAnimation:false});
  function slimButton(p, pos, width) {
    // Shared sliced-button normalization preserves this authored visible size and text.
    b.button(p,"",{anchor:"middle-center",pos,rect_size:[width,44],pivot:[0.5,0.5],font_size:24,
      image_ruid:buttonRuid,bg_color:"#FFFFFF",color:"#FFFFFF",sprite_type:1});
    b.patchComponent(p,"MOD.Core.UITransformComponent",{UIScale:{x:1,y:1,z:1},Scale:{x:1,y:1,z:1}});
    b.patchComponent(p,T,{Font:"Maple",FontStyle:1,IsLocalizationKey:false,AllowAutomaticTranslation:true,
      BestFit:false,MinSize:20,MaxSize:24,Overflow:2,Padding:{left:4,right:4,top:0,bottom:0}});
  }
  // Exact child names match the installed UIDropdown blueprint.
  b.sprite(F+"/Img_Outline",{pos:[0,0],rect_size:[118,50],alpha:0,color:"#FFFFFF",enable:false});
  slimButton(F+"/Btn",[0,0],112);
  if (b.find(F+"/Btn/Img_Icon")) b.remove(F+"/Btn/Img_Icon");
  b.gridView(F+"/GridView",{pos:[0,22],rect_size:[112,180],pivot:[0.5,0],cell_size:[104,44],
    padding:[4,4,4,4],spacing:[0,0],fixed_count:1,use_scroll:false,scroll_bar_visible:0,enable:false});
  b.upsertComponent(F+"/GridView",S,{ImageRUID:{DataId:"2860136c06ab075439721c027de365af"},
    Type:1,Color:{r:0.12,g:0.2,b:0.35,a:0.98},RaycastTarget:true});
  b.button(F+"/Item","",{rect_size:[104,44],font_size:24,bg_color:{r:0.15,g:0.24,b:0.4,a:1},color:"#FFFFFF",enable:false});
  b.patchComponent(F+"/Item",T,{Font:"Maple",FontStyle:1,IsLocalizationKey:false,AllowAutomaticTranslation:true,
    BestFit:false,MinSize:20,MaxSize:24,HorizontalAlignment:1,Padding:{left:12,right:12,top:0,bottom:0}});
  b.patchComponent(F+"/Item","MOD.Core.ButtonComponent",{Transition:0});
  b.upsertComponent(F+"/Item","script.UIDropdownItem",{});
  slimButton(B+"/Sort",[60,0],112);
  b.button(W+"/WarehouseFilterDismissOutside","",{anchor:"stretch",bg_color:{r:1,g:1,b:1,a:0},enable:false});
  b.patchComponent(W+"/WarehouseFilterDismissOutside","MOD.Core.ButtonComponent",{Transition:0});
  const panelRuid=b.getComponent(W+"/EquipmentTab/EquipmentGridPanel",S).ImageRUID.DataId;
  b.empty(W+"/WarehousePanels",{rect_size:[1920,1080],enable:false});
  b.upsertComponent(W+"/WarehousePanels","MOD.Core.CanvasGroupComponent",{GroupAlpha:1,Interactable:true,BlocksRaycasts:false});
  b.panel(W+"/WarehousePanels/List",{pos:[-248,-105],rect_size:[980,760],image_ruid:panelRuid,color:"#FFFFFF"});
  b.panel(W+"/WarehousePanels/Detail",{pos:[496,-105],rect_size:[484,760],image_ruid:panelRuid,color:"#FFFFFF"});
  for(const tab of ['EquipmentTab','GrowthItemsTab']) {
    const list=tab==='EquipmentTab'?'EquipmentGridPanel':'StorageGridPanel';
    const detail=tab==='EquipmentTab'?'CurrentPanel':'GrowthItemTooltip';
    b.patch(W+'/'+tab+'/'+list,{pos:[-248,-75],rect_size:[980,760]});
    b.patch(W+'/'+tab+'/'+detail,{pos:[496,-75],rect_size:[484,760]});
    b.setComponentEnabled(W+'/'+tab+'/'+list,S,false);
    b.setComponentEnabled(W+'/'+tab+'/'+detail,S,false);
  }
  b.patch(W+"/EquipmentTab/EquipmentGridPanel/EquipmentGrid",{pos:[0,0],rect_size:[924,704]});
  b.patch(W+"/GrowthItemsTab/GrowthItemScroll",{pos:[-248,-75],rect_size:[924,704]});
  const grids=[W+'/EquipmentTab/EquipmentGridPanel/EquipmentGrid',W+'/GrowthItemsTab/GrowthItemScroll'];
  for(const [i,p] of grids.entries()) {
    const cell=(924-9*10)/10;
    b.patchComponent(p,'MOD.Core.GridViewComponent',{CellSize:{x:cell,y:cell},FixedType:0,FixedCount:10,
      Spacing:{x:10,y:10},Padding:{left:0,right:0,top:0,bottom:0},ScrollBarVisible:2,UseScroll:true});
    const template=p+(i===0?'/EquipmentGridSlot1':'/GrowthItemSlot1');
    b.patch(template,{rect_size:[cell,cell]});
    b.patchComponent(template+'/MotionContent','MOD.Core.UITransformComponent',{
      UIScale:{x:cell/112,y:cell/112,z:1},Scale:{x:cell/112,y:cell/112,z:1}});
  }
  b.text(W+'/GrowthItemsTab/GrowthItemTooltip/OwnedCount','',{anchor:'top-right',pivot:[1,1],pos:[-16,-14],
    rect_size:[170,64],size:24,color:'#1F3359',bold:true,bestfit:true,min_size:18,max_size:24,enable:false});
  b.patchComponent(W+'/GrowthItemsTab/GrowthItemTooltip/OwnedCount',T,{Font:'Maple',HorizontalAlignment:4,
    VerticalAlignment:256,IsLocalizationKey:false,AllowAutomaticTranslation:true});
  return b;
}
module.exports = {apply};
if(require.main===module) apply(UIBuilder.read(FILE)).write(FILE);
