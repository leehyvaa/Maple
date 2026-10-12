"use strict";
const assets = require("../../../../Docs/Assets/HomeBlueSoftVolumeAssets.json");
const skins = Object.fromEntries(assets.assets.map(a => [a.id, a.ruid]));
const W = "ScreenRoot/Window", P = W + "/FacilityDialog/ScoutPanel";
const T = "MOD.Core.TextGUIRendererComponent";
const S = "MOD.Core.SpriteGUIRendererComponent";
const { applyClinicCostConfirmUI } = require("./cost_confirm_panel_ui.cjs");

function ensureScoutTicketTooltips(b) {
  const chips = [W+"/ScoutTicketChip", W+"/ScoutInstantChip"];
  const missing = chips.filter(chip => ["HoverArea", "BalanceTooltip", "BalanceTooltip/Body", "BalanceTooltip/Hint"].some(child => !b.find(chip+"/"+child)));
  if (!missing.length) return;
  const { UIBuilder } = require("../../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
  const path = require("node:path");
  const source = UIBuilder.read(path.resolve(__dirname,"../../../../ui/ShopUI.ui"));
  const original = "ScreenRoot/Window/HeaderBar/CrystalTooltip";
  for (const chip of missing) {
    const hover=chip+"/HoverArea", tip=chip+"/BalanceTooltip", skin=source.getComponent(original,S);
    if (!b.find(hover)) {
      b.button(hover,"",{rect_size:[150,72],bg_color:{r:1,g:1,b:1,a:0},enable:false});
      b.upsertComponent(hover,"MOD.Core.UITouchReceiveComponent");
      b.patchComponent(hover,"MOD.Core.ButtonComponent",{Transition:0});
      b.patch(hover,{display_order:10});
    }
    if (!b.find(tip)) {
      b.sprite(tip,{pos:[0,-44],pivot:[0.5,1],rect_size:[320,124],image_ruid:skin.ImageRUID.DataId,enable:false});
      b.upsertComponent(tip,S,skin);
      b.patch(tip,{enable:false,display_order:20});
    }
    for (const name of ["Body","Hint"]) {
      const p=tip+"/"+name, body=name==="Body";
      if (b.find(p)) continue;
      b.text(p,"",{anchor:body?"top-center":"bottom-center",pivot:[0.5,body?1:0],pos:[0,body?-20:10],rect_size:[290,body?64:28]});
      b.upsertComponent(p,T,source.getComponent(original+"/"+name,T));
      b.patch(p,{localize:false});
    }
  }
}

function applyScoutConfirmationUI(b) {
  if (!b.listEntities().some(e => e.path === "/ui/FacilityManagementUI/" + W + "/FacilityDialog")) return;
  ensureScoutTicketTooltips(b);
  b.patchComponent(W+"/ScoutInstantChip/ThemeIcon",S,{ImageRUID:{DataId:"77f6bf5cb7824eca90e471183794947c"},Type:0});
  for (const chip of ["ScoutTicketChip","ScoutInstantChip"]) b.patch(W+"/"+chip+"/HoverArea",{enable:false});
  if (!b.find(P)) {
    b.panel(P, {rect_size:[760,360],image_ruid:skins["panel-content"],color:"#FFFFFF",raycast:true,enable:false});
    b.text(P+"/Title", "", {pos:[0,56],rect_size:[680,64],size:28,color:"#1F3359",bestfit:true,min_size:24,max_size:28});
    b.empty(P+"/Cost", {pos:[0,-8],rect_size:[660,64]});
    b.text(P+"/Cost/Name", "", {pos:[-210,0],rect_size:[230,52],size:25,color:"#1F3359",bestfit:true,min_size:21,max_size:25});
    b.sprite(P+"/Cost/Icon", {pos:[-20,0],rect_size:[48,48],image_ruid:"097a215b206e470b9c10bfe89cf0e0aa",sprite_type:0,raycast:false});
    b.text(P+"/Cost/Amount", "", {pos:[160,0],rect_size:[250,52],size:25,color:"#1F3359",bestfit:true,min_size:21,max_size:25});
    for (const [name,x,skin] of [["Cancel",-155,"button-secondary"],["Confirm",155,"button-primary"]]) {
      b.button(P+"/"+name,"",{pos:[x,-118],rect_size:[250,88],font_size:28,image_ruid:skins[skin],bg_color:"#FFFFFF",color:"#FFFFFF"});
    }
    b.button(P+"/Close","",{pos:[324,126],rect_size:[64,64],image_ruid:skins["button-square"],bg_color:"#FFFFFF"});
    b.sprite(P+"/Close/Icon",{rect_size:[38,38],image_ruid:skins["icon-close"],raycast:false});
    for (const name of ["Title","Cost/Name","Cost/Amount","Cancel","Confirm"]) b.patchComponent(P+"/"+name,T,{Font:"Maple",IsLocalizationKey:false});
  }
  b.patch(P+"/Cost/Name",{pos:[-157,0]});
  b.patchComponent(P+"/Cost/Name",T,{HorizontalAlignment:4});
  b.patch(P+"/Cost/Icon",{pos:[-10,0]});
  b.patchComponent(P+"/Cost/Icon",S,{Color:{r:1,g:1,b:1,a:1},Type:0,PreserveSprite:1});
  b.patchComponent(P+"/Close/Icon",S,{Color:{r:1,g:1,b:1,a:1},Type:0});
  for (const [name,skin] of [["Cancel","button-secondary-safe"],["Confirm","button-primary-safe"]]) {
    b.patchComponent(P+"/"+name,S,{ImageRUID:{DataId:skins[skin]},Type:1,Color:{r:1,g:1,b:1,a:1},Outline:false,DropShadow:false});
  }
  b.patch(P+"/Cost/Amount",{pos:[147,0]});
  b.patchComponent(P+"/Cost/Amount",T,{HorizontalAlignment:1});
  for (let i=1;i<=3;i++) {
    const slot=W+"/ScoutFocusPanel/Slot"+i;
    b.patch(slot+"/InstantButton",{pos:[0,-104],rect_size:[300,68],enable:false});
    b.patchComponent(slot+"/InstantButton",S,{ImageRUID:{DataId:skins["button-danger-safe"]},Type:1});
    if (b.find(slot+"/InstantButton/TouchArea")) b.patch(slot+"/InstantButton/TouchArea",{rect_size:[300,88]});
  }
  // The clinic instant-complete confirmation is the sibling S panel of ScoutPanel (lib/cost_confirm_panel_ui.cjs).
  applyClinicCostConfirmUI(b);
}
module.exports = {applyScoutConfirmationUI, P};
