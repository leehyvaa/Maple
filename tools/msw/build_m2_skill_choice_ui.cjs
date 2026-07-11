const { UIBuilder } = require("../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const R={dim:"6dfb3edaaaf74ce5966eed140e0e09c2",panel:"25e9e89579644202805f535d038a9edb",button:"9bb8e4d004fb46bb9c1b528b3c1ebf9f",ok:"e22dca176e7c48b39d5b40554b546e22",close:"221e0368e59b4a5981903eb78ac7513d"};
const b=new UIBuilder("M2SkillChoiceUI",12,true);
function text(p,v,o={}){b.text(p,v,o);b.patchComponent(p,"MOD.Core.TextGUIRendererComponent",{Font:"Maple"});}
function button(p,v,o={}){b.button(p,v,{rect_size:[220,88],font_size:21,image_ruid:R.button,bg_color:"#FFFFFF",...o});b.patchComponent(p,"MOD.Core.TextGUIRendererComponent",{Font:"Maple",FontStyle:1});}
b.empty("ScreenRoot",{anchor:"stretch",enable:false});
b.panel("ScreenRoot/Dim",{anchor:"stretch",color:"#080604",alpha:.9,raycast:true});
b.sprite("ScreenRoot/Window",{rect_size:[1280,720],image_ruid:R.panel,raycast:true});
b.panel("ScreenRoot/Window/Body",{pos:[0,-25],rect_size:[1100,570],color:"#FFF3D6",alpha:1,raycast:true});
text("ScreenRoot/Window/Title","레벨업 스킬 선택",{anchor:"top-center",pos:[0,-45],rect_size:[700,58],size:38,bold:true,color:"#FFF1C8",outline:true,outline_color:"#4A2E18",outline_width:3});
button("ScreenRoot/Window/CloseButton","",{anchor:"top-right",pos:[-55,-52],rect_size:[88,88],image_ruid:R.close});
text("ScreenRoot/Window/Body/GuideText","새 스킬을 선택한 뒤 교체할 슬롯을 고르세요.\n선택하지 않은 후보와 교체된 스킬은 파편으로 전환됩니다.",{anchor:"top-center",pos:[0,-45],rect_size:[950,72],size:23,color:"#55351B"});
button("ScreenRoot/Window/Body/GeneralButton","일반 스킬 후보",{pos:[-250,125],rect_size:[420,88]});
button("ScreenRoot/Window/Body/InheritedButton","전승 스킬 후보",{pos:[250,125],rect_size:[420,88]});
text("ScreenRoot/Window/Body/SelectedText","후보를 선택하세요.",{pos:[0,38],rect_size:[900,44],size:24,bold:true,color:"#6A3518"});
for(let i=1;i<=5;i++) button(`ScreenRoot/Window/Body/Slot${i}Button`,`슬롯 ${i} 교체`,{pos:[-360+(i-1)*180,-70],rect_size:[165,88],font_size:19,image_ruid:R.ok});
text("ScreenRoot/Window/Body/StatusText","서버 확정 전에는 능력치와 스킬이 변경되지 않습니다.",{anchor:"bottom-center",pos:[0,35],rect_size:[950,44],size:21,color:"#55351B"});
b.write("ui/M2SkillChoiceUI.ui",{lint:true,strict:true,lint_verbose:true,bind:{mlua:"RootDesk/MyDesk/M2SkillChoiceUILogic.mlua",props:{
ScreenRoot:"ScreenRoot",TitleText:"ScreenRoot/Window/Title",GuideText:"ScreenRoot/Window/Body/GuideText",CloseButton:"ScreenRoot/Window/CloseButton",GeneralButton:"ScreenRoot/Window/Body/GeneralButton",InheritedButton:"ScreenRoot/Window/Body/InheritedButton",
Slot1Button:"ScreenRoot/Window/Body/Slot1Button",Slot2Button:"ScreenRoot/Window/Body/Slot2Button",Slot3Button:"ScreenRoot/Window/Body/Slot3Button",Slot4Button:"ScreenRoot/Window/Body/Slot4Button",Slot5Button:"ScreenRoot/Window/Body/Slot5Button",
SelectedText:"ScreenRoot/Window/Body/SelectedText",StatusText:"ScreenRoot/Window/Body/StatusText"}}});
console.log(JSON.stringify({output:"ui/M2SkillChoiceUI.ui",entities:b.listEntities().length}));
