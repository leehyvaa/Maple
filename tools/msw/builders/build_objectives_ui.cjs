"use strict";
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { R } = require("./lib/dungeon_explorers_theme.cjs");
function buildObjectivesUI() {
 const b = UIBuilder.read("ui/QuestAchievementUI.ui");
 const W = "ScreenRoot/SafeArea/Window";
 // Preserve the registered screen UUID; replace the obsolete split-detail controls.
 for (const old of ["CategoryList","Detail","ObjectiveList/Header"]) {
  if (b.find(W+"/"+old)) b.remove(W+"/"+old);
 }
 b.patch(W,{anchor:"middle-center",pivot:[.5,.5],pos:[0,-40],rect_size:[1480,800]});
 b.patchComponent(W,"MOD.Core.UITransformComponent",{UIScale:{x:1,y:1,z:1},Scale:{x:1,y:1,z:1}});
 b.patchComponent(W,"MOD.Core.SpriteGUIRendererComponent",{LocalScale:{x:1,y:1}});
 const text=(p,t,pos,sz,size=24,color="#26324A")=>{
  b.text(p,t,{pos,rect_size:sz,size,color,alignment:3,bestfit:true,min_size:20,max_size:size});
  b.patchComponent(p,"MOD.Core.TextGUIRendererComponent",{Font:"Maple",IsLocalizationKey:t.startsWith("ui.p2."),Overflow:2});
 };
 const btn=(p,t,pos,sz)=>{
  b.button(p,t,{pos,rect_size:sz,font_size:24,image_ruid:R.button,bg_color:"#FFFFFF",color:"#FFF1C8"});
  b.patchComponent(p,"MOD.Core.TextGUIRendererComponent",{Font:"Maple",BestFit:true,MinSize:18,MaxSize:24,IsLocalizationKey:t.startsWith("ui.p2.")});
 };
 text(W+"/Title","ui.p2.objectives.title",[-470,350],[420,60],38,"#FFF1C8");
 for (const [name,key,x] of [["QuestTab","quest",60],["AchievementTab","achievement",330]]) {
  btn(W+"/"+name,"ui.p2.objectives."+key,[x,344],[250,88]);
  b.sprite(W+"/"+name+"/Selected",{pos:[0,-32],rect_size:[208,6],image_ruid:R.dim,color:"#57D6C1",raycast:false});
 }
 btn(W+"/CloseButton","",[666,344],[88,88]);
 b.sprite(W+"/CloseButton/Icon",{rect_size:[42,42],image_ruid:R.close,color:"#FFFFFF"});
 b.panel(W+"/DailyPanel",{pos:[-540,-12],rect_size:[304,550],image_ruid:R.inner,color:"#FFFFFF"});
 text(W+"/DailyPanel/Heading","ui.p2.objectives.activity",[0,242],[260,38],28);
 text(W+"/DailyPanel/Score","0 / 100",[0,201],[260,44],34);
 for(let i=1;i<=4;i++){
  const p=W+"/DailyPanel/Milestone"+i;
  b.panel(p,{pos:[0,126-(i-1)*108],rect_size:[280,100],image_ruid:R.paper,color:"#FFFFFF"});
  if(b.find(p+"/Title")) b.remove(p+"/Title");
  btn(p+"/Reward","",[-58,0],[150,88]);
  btn(p+"/Claim","",[84,0],[100,88]);
 }
 b.panel(W+"/AchievementSummary",{pos:[-540,-12],rect_size:[304,550],image_ruid:R.inner,color:"#FFFFFF"});
 text(W+"/AchievementSummary/Text","",[0,30],[254,420],28);
 const list=W+"/ObjectiveList";
 b.panel(list,{pos:[174,-12],rect_size:[1080,550],image_ruid:R.inner,color:"#FFFFFF",raycast:true});
 b.upsertComponent(list,"script.RecycleScrollView",{ScrollingType:1,CrossAxisItemCount:1,ChildAlignmentType:0,ScrollSensitivity:32,Padding:{x:14,y:10,z:14,w:10}});
 const cell=list+"/ItemTemplate";
 b.panel(cell,{rect_size:[1040,112],image_ruid:R.paper,color:"#FFFFFF",raycast:true});
 text(cell+"/Title","",[-222,32],[540,34],27,"#FFF1C8");
 text(cell+"/Description","",[-222,1],[540,30],22,"#D7E0ED");
 text(cell+"/Progress","",[-222,-24],[540,24],22,"#FFFFFF");
 b.sprite(cell+"/Gauge",{pos:[-222,-44],rect_size:[540,10],image_ruid:R.dim,color:"#CDD4D8"});
 b.sprite(cell+"/Gauge/Fill",{anchor:"middle-left",pivot:[0,.5],pos:[0,0],rect_size:[540,10],image_ruid:R.dim,color:"#3AAE9A"});
 btn(cell+"/Reward","",[184,0],[188,88]);
 btn(cell+"/Claim","",[410,0],[200,88]);
 text(W+"/StatusText","",[-165,-342],[1020,50],22,"#26324A");
 btn(W+"/ClaimAllButton","", [545,-342],[320,88]);
 const props={ScreenRoot:"ScreenRoot",CloseButton:W+"/CloseButton",QuestTab:W+"/QuestTab",AchievementTab:W+"/AchievementTab",ClaimAllButton:W+"/ClaimAllButton",ObjectiveRecyclerEntity:list,DailyPanel:W+"/DailyPanel",AchievementSummary:W+"/AchievementSummary",SummaryText:W+"/AchievementSummary/Text",ScoreText:W+"/DailyPanel/Score",StatusText:W+"/StatusText"};
 require('./lib/objective_progress_bar.cjs').applyObjectiveProgressBar(b);
 require('./patch_skill_stone_icons.cjs').applySkillStoneIcons(b);
 b.write("ui/QuestAchievementUI.ui",{bind:{mlua:"RootDesk/MyDesk/Objectives/UI/QuestAchievementUILogic.mlua",props}});
 require("./patch_home_navigation_icons.cjs").patchMissionWindow();
 console.log("objectives popup built", b.listEntities().length);
}
if(require.main===module) buildObjectivesUI();
module.exports={buildObjectivesUI};
