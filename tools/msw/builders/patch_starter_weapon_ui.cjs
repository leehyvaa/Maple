"use strict";
const path=require("node:path");
const {UIBuilder}=require(path.resolve(".agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs"));
const {R,C}=require("./lib/dungeon_explorers_theme.cjs");
const b=UIBuilder.read("ui/ShopUI.ui");
function btn(p,t,pos,size){b.button(p,t,{pos,rect_size:size,font_size:25,image_ruid:R.primary,bg_color:C.white,color:C.cream});}
function txt(p,t,pos,size,font=26,color=C.cream){b.text(p,t,{pos,rect_size:size,size:font,color,alignment:4,overflow:2});b.patchComponent(p,"MOD.Core.TextGUIRendererComponent",{Font:"Maple"});}
btn("ScreenRoot/ClaimStarterWeapon","구매한 Lv.7 무기 받기",[0,-480],[380,88]);
b.patch("ScreenRoot/Window/BottomBar/StatusText",{rect_size:[460,64]});
b.patch("ScreenRoot/ClaimStarterWeapon",{enable:false});
const root="ScreenRoot/StarterWeaponDialog",w=root+"/Window";
b.panel(root,{anchor:"stretch",color:"#080D16",alpha:0.94,raycast:true,enable:false});
b.sprite(w,{pos:[0,0],rect_size:[1000,660],image_ruid:R.modal,color:C.white,alpha:1,raycast:true});
txt(w+"/Title","원정대 개척 무기 선택",[0,285],[850,50],34);
b.panel(w+"/Card",{pos:[0,55],rect_size:[780,260],color:"#20343D",alpha:1});
txt(w+"/Card/Text","",[0,0],[720,220],30);
btn(w+"/Previous","이전",[-440,55],[88,100]);
btn(w+"/Next","다음",[440,55],[88,100]);
txt(w+"/Notice","",[0,-135],[880,100],24,"#283345");
btn(w+"/Cancel","나중에 선택",[-300,-255],[220,88]);
btn(w+"/Confirm","선택 내용 확인",[140,-255],[600,88]);
b.write("ui/ShopUI.ui",{bind:{mlua:"RootDesk/MyDesk/Season/UI/StarterWeaponUILogic.mlua",props:{
Panel:root,ClaimButton:"ScreenRoot/ClaimStarterWeapon",CancelButton:w+"/Cancel",PreviousButton:w+"/Previous",NextButton:w+"/Next",ConfirmButton:w+"/Confirm",WeaponText:w+"/Card/Text",NoticeText:w+"/Notice"}}});
