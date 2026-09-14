"use strict";
const path = require("node:path");
const { UIBuilder } = require(path.resolve(".agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs"));
const { R, C } = require("./lib/dungeon_explorers_theme.cjs");
const b = UIBuilder.read("ui/MagicEngravingUI.ui");
const row = "ScreenRoot/Window/DetailPanel/ButtonSection";
b.patch(row + "/ChangeOptionButton", { pos: [-220, 0], rect_size: [208, 88] });
b.patch(row + "/RefineValueButton", { pos: [0, 0], rect_size: [208, 88] });
function button(p,t,pos,size=[208,88]) {
  b.button(p,t,{pos,rect_size:size,font_size:24,image_ruid:R.primary,bg_color:C.white,color:C.cream});
}
button(row + "/InheritButton", "각인 계승", [220,0]);
const root = "ScreenRoot/InheritanceDialog";
b.panel(root,{anchor:"stretch",color:"#090D16",alpha:0.92,raycast:true,enable:false});
b.sprite(root+"/Window",{pos:[0,0],rect_size:[1200,720],image_ruid:R.modal,color:C.white,alpha:1,raycast:true});
const w=root+"/Window";
function text(p,t,pos,size,fs=24,color=C.cream) {
  b.text(p,t,{pos,rect_size:size,size:fs,color,alignment:4,overflow:2});
  b.patchComponent(p,"MOD.Core.TextGUIRendererComponent",{Font:"Maple"});
}
text(w+"/Title","각인 계승",[0,294],[680,56],36,C.gold);
text(w+"/Subtitle","새 장비에도 지금까지의 성장을 이어가세요",[0,238],[1000,42],24,"#283345");
for(const [name,x,label,color] of [["Source",-280,"원본 장비 · 계승 후 소모","#392C2A"],["Destination",280,"대상 장비 · 각인 교체","#20353F"]]){
  b.panel(w+"/"+name,{pos:[x,32],rect_size:[480,330],color,alpha:1});
  text(w+"/"+name+"/Heading",label,[0,128],[440,44],24,C.gold);
  text(w+"/"+name+"/Text","",[0,-16],[440,236],23);
}
text(w+"/Arrow","→",[0,32],[64,60],44,C.gold);
button(w+"/Previous","이전 대상",[150,-170],[220,88]);
button(w+"/Next","다음 대상",[410,-170],[220,88]);
text(w+"/Notice","",[-280,-192],[480,110],24,"#283345");
button(w+"/Cancel","취소",[-300,-302],[200,88]);
button(w+"/Confirm","계승 내용 확인",[160,-302],[600,88]);
b.write("ui/MagicEngravingUI.ui",{bind:{mlua:"RootDesk/MyDesk/Engraving/EngravingInheritanceUILogic.mlua",props:{
  Panel:root,OpenButton:row+"/InheritButton",CloseButton:w+"/Cancel",PreviousButton:w+"/Previous",
  NextButton:w+"/Next",ConfirmButton:w+"/Confirm",SourceText:w+"/Source/Text",DestinationText:w+"/Destination/Text",NoticeText:w+"/Notice"
}}});
