const { UIBuilder } = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const R={dim:"6dfb3edaaaf74ce5966eed140e0e09c2",panel:"25e9e89579644202805f535d038a9edb",button:"9bb8e4d004fb46bb9c1b528b3c1ebf9f",ok:"e22dca176e7c48b39d5b40554b546e22",close:"221e0368e59b4a5981903eb78ac7513d"};
const UI_PATH="ui/SkillChoiceUI.ui";
const b=UIBuilder.read(UI_PATH);
function text(p,v,o={}){
  b.text(p,v,o);
  b.patchComponent(p,"MOD.Core.TextGUIRendererComponent",{
    Font:"Maple",
    BestFit:o.best_fit??false,
    MinSize:o.min_size??Math.min(o.size??24,24),
    MaxSize:o.max_size??o.size??24,
    Overflow:o.overflow??2,
  });
}
function button(p,v,o={}){
  b.button(p,v,{rect_size:[220,88],font_size:26,image_ruid:R.button,bg_color:"#FFFFFF",alpha:1,color:o.color??((o.image_ruid??R.button)===R.ok?"#653122":"#FFF1C8"),...o});
  b.patchComponent(p,"MOD.Core.TextGUIRendererComponent",{
    Font:"Maple",FontStyle:1,BestFit:true,MinSize:o.min_size??22,MaxSize:o.font_size??26,Overflow:2,
    Padding:{left:14,right:14,top:8,bottom:8},
  });
}
function closeButton(p){
  button(p,"",{anchor:"top-right",pos:[-58,-54],rect_size:[88,88],image_ruid:R.close,alpha:0});
  b.sprite(`${p}/Icon`,{rect_size:[48,48],image_ruid:R.close,color:"#FFFFFF",alpha:1,raycast:false});
  b.patch(p,{display_order:1000});
  b.patch(`${p}/Icon`,{display_order:1001});
}
b.empty("ScreenRoot",{anchor:"stretch",enable:false});
b.panel("ScreenRoot/Dim",{anchor:"stretch",color:"#080604",alpha:.9,raycast:true});
b.sprite("ScreenRoot/Window",{pos:[0,-40],rect_size:[1420,800],image_ruid:R.panel,color:"#FFFFFF",alpha:1,raycast:true});
b.panel("ScreenRoot/Window/Body",{pos:[0,-25],rect_size:[1240,620],color:"#FFF3D6",alpha:1,raycast:true});
b.patch("ScreenRoot/Window/Body",{display_order:20});
text("ScreenRoot/Window/Title","레벨업 스킬 선택",{anchor:"top-center",pos:[0,-42],rect_size:[820,62],size:42,bold:true,color:"#FFF1C8",outline:true,outline_color:"#4A2E18",outline_width:3,best_fit:true,min_size:34});
b.patch("ScreenRoot/Window/Title",{display_order:900});
closeButton("ScreenRoot/Window/CloseButton");
text("ScreenRoot/Window/Body/GuideText","새 스킬을 선택한 뒤 교체할 슬롯을 고르세요.\n선택하지 않은 후보와 교체된 스킬은 파편으로 전환됩니다.",{anchor:"top-center",pos:[0,-38],rect_size:[1080,82],size:26,color:"#55351B",best_fit:true,min_size:24});
button("ScreenRoot/Window/Body/GeneralButton","일반 스킬 후보",{anchor:"top-center",pivot:[0.5,1],pos:[-260,-145],rect_size:[470,96],font_size:27,min_size:22});
button("ScreenRoot/Window/Body/InheritedButton","전승 스킬 후보",{anchor:"top-center",pivot:[0.5,1],pos:[260,-145],rect_size:[470,96],font_size:27,min_size:22});
button("ScreenRoot/Window/Body/RejectButton","파편 전환",{anchor:"bottom-center",pivot:[0.5,0],pos:[0,92],rect_size:[400,88],font_size:26,min_size:24});
text("ScreenRoot/Window/Body/SelectedText","후보를 선택하세요.",{anchor:"top-center",pivot:[0.5,1],pos:[0,-260],rect_size:[1080,54],size:28,bold:true,color:"#6A3518",best_fit:true,min_size:24});
for(let i=1;i<=5;i++){
  const x=-444+(i-1)*222;
  text(`ScreenRoot/Window/Body/Slot${i}Label`,`슬롯 ${i}`,{pos:[x,8],rect_size:[205,34],size:22,color:"#6A3518",best_fit:true,min_size:20,max_size:22});
  button(`ScreenRoot/Window/Body/Slot${i}Button`,`비어 있음`,{pos:[x,-60],rect_size:[205,96],font_size:24,min_size:20,image_ruid:R.ok});
}
text("ScreenRoot/Window/Body/StatusText","서버 확정 전에는 능력치와 스킬이 변경되지 않습니다.",{anchor:"bottom-center",pos:[0,35],rect_size:[1080,54],size:25,color:"#55351B",best_fit:true,min_size:23});
b.write(UI_PATH,{lint:true,strict:true,lint_verbose:true,bind:{mlua:"RootDesk/MyDesk/Skill/UI/SkillChoiceUILogic.mlua",props:{
ScreenRoot:"ScreenRoot",TitleText:"ScreenRoot/Window/Title",GuideText:"ScreenRoot/Window/Body/GuideText",CloseButton:"ScreenRoot/Window/CloseButton",GeneralButton:"ScreenRoot/Window/Body/GeneralButton",InheritedButton:"ScreenRoot/Window/Body/InheritedButton",RejectButton:"ScreenRoot/Window/Body/RejectButton",
Slot1Button:"ScreenRoot/Window/Body/Slot1Button",Slot2Button:"ScreenRoot/Window/Body/Slot2Button",Slot3Button:"ScreenRoot/Window/Body/Slot3Button",Slot4Button:"ScreenRoot/Window/Body/Slot4Button",Slot5Button:"ScreenRoot/Window/Body/Slot5Button",
SelectedText:"ScreenRoot/Window/Body/SelectedText",StatusText:"ScreenRoot/Window/Body/StatusText"}}});
console.log(JSON.stringify({output:"ui/SkillChoiceUI.ui",entities:b.listEntities().length}));
