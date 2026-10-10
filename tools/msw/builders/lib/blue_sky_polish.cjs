"use strict";
const assets=require('../../../../Docs/Assets/HomeBlueSoftVolumeAssets.json');
const r=Object.fromEntries(assets.assets.map(a=>[a.id,a.ruid]));
const S='MOD.Core.SpriteGUIRendererComponent',T='MOD.Core.TextGUIRendererComponent',U='MOD.Core.UITransformComponent';
const buttonRuids=new Set(['button-primary','button-secondary','button-danger','button-success','button-accent','button-disabled'].map(k=>r[k]));
// Approved reference screens and mail (owned by a separate task) are excluded.
const groups=['LiveOpsEventBoardUI','LeagueEntryUI','ExpeditionProfileUI','MagicEngravingUI','SkillLoadoutUI','SkillMasteryUI','SkillShowcaseUI','MutationDifficultyEditUI','SupportInquiryUI','MiniGameTestUI','LeagueMatchSettlementUI','LeagueStandingsTransitionUI','PopupGroup','ToastGroup','TutorialGroup','DialogUI','RuleCodexUI','SkillChoiceUI','OperatorCommandConsoleUI','GMMessageBannerUI','MotionOverlayGroup'];
function polish(b,name){
 if(!groups.includes(name))return;
 for(const e of b.listEntities()){
  const s=b.getComponent(e.path,S);
  if(s && buttonRuids.has(s.ImageRUID?.DataId))b.patchComponent(e.path,S,{Type:1,PreserveSprite:0,LocalScale:{x:1,y:1},LocalPosition:{x:0,y:0}});
  if(s && e.name==='LargeScreenHeader')b.patchComponent(e.path,S,{ImageRUID:{DataId:r['header-blue']},Type:1,Color:{r:1,g:1,b:1,a:1}});
 }
 for(const e of b.listEntities().filter(e=>e.name==='Window')){
  const h=['BlueSkyHeader','ThemeHeader'].map(n=>e.path+'/'+n).find(p=>b.find(p));
  if(!h)continue;
  const u=b.getComponent(e.path,U),width=u.RectSize.x;
  const height=['MagicEngravingUI','SkillMasteryUI','SkillLoadoutUI','MutationDifficultyEditUI'].includes(name)?72:name==='SkillChoiceUI'?96:112;
  const centerY=-6-height/2,closeSize=Math.min(88,height-16);
  b.patch(h,{anchor:'top-center',pivot:[.5,1],pos:[0,-6],rect_size:[width-12,height]});
  b.patchComponent(h,S,{ImageRUID:{DataId:r['header-blue']},Type:1,Color:{r:1,g:1,b:1,a:1},LocalScale:{x:1,y:1},LocalPosition:{x:0,y:0}});
  const title=['Title','TitleText','HeaderText'].map(n=>e.path+'/'+n).find(p=>b.hasComponent(p,T));
  if(title){b.patch(title,{anchor:'top-center',pivot:[.5,.5],pos:[0,centerY],rect_size:[Math.max(160,width-240),height-24]});b.patchComponent(title,T,{HorizontalAlignment:2,VerticalAlignment:512,FontSize:36,FontColor:{r:1,g:1,b:1,a:1},BestFit:true,MinSize:28,MaxSize:36});}
  for(const close of ['CloseButton','Close'].map(n=>e.path+'/'+n).filter(p=>b.find(p))){
   // Compact visible art fits the header; a child raycast feeds the existing
   // button owner with an 88px target kept inside the window's top/right edge.
   const closeY=Math.min(centerY,-50);
   b.patch(close,{anchor:'top-right',pivot:[.5,.5],pos:[-18-closeSize/2,closeY],rect_size:[closeSize,closeSize]});
   b.patchComponent(close,U,{UIScale:{x:1,y:1,z:1},Scale:{x:1,y:1,z:1}});
   b.patchComponent(close,S,{ImageRUID:{DataId:r['button-square']},Type:0,Color:{r:1,g:1,b:1,a:1},LocalScale:{x:1,y:1},LocalPosition:{x:0,y:0}});
   if(b.hasComponent(close,T))b.patchComponent(close,T,{FontColor:{r:1,g:1,b:1,a:0}});
   const icons=['ThemeIcon','Icon','ThemeCloseIcon'].map(n=>close+'/'+n).filter(p=>b.hasComponent(p,S));
   const icon=icons[0]||close+'/ThemeCloseIcon';
   if(!b.find(icon))b.sprite(icon,{image_ruid:r['icon-close'],sprite_type:0,rect_size:[52,52],raycast:false,color:'#FFFFFF'});
   b.patch(icon,{anchor:'middle-center',pivot:[.5,.5],pos:[0,0],rect_size:[closeSize*.6,closeSize*.6]});
   b.patchComponent(icon,S,{ImageRUID:{DataId:r['icon-close']},Type:0,Color:{r:1,g:1,b:1,a:1},LocalScale:{x:1,y:1},LocalPosition:{x:0,y:0},RaycastTarget:false});
   for(const other of icons.slice(1))b.patchComponent(other,S,{Color:{r:1,g:1,b:1,a:0}});
   if(closeSize<88)b.sprite(close+'/TouchArea',{anchor:'middle-center',pivot:[.5,.5],pos:[0,0],rect_size:[88,88],image_ruid:r['button-square'],sprite_type:0,color:{r:1,g:1,b:1,a:0},raycast:true});
  }
 }
 if(name==='SupportInquiryUI'){
  const p='ScreenRoot/Window/Inbox/';
  // The inputs and scroll viewport are siblings for existing bindings, but are
  // geometrically contained by DetailCard with a 24px inner margin.
  b.patch(p+'Reference',{pos:[-25,-168],rect_size:[474,60]});
  b.patch(p+'Purchase',{pos:[470,-168],rect_size:[474,60]});
  b.patch(p+'DetailCard',{pos:[218,52]});
  b.patch(p+'Export',{pos:[218,52]});
  b.patch(p+'Details',{pos:[218,109],rect_size:[963,432]});
  for(const n of ['Category','CategoryLabel']){const path='ScreenRoot/Window/Form/'+n,u=b.getComponent(path,U);b.patch(path,{pos:[u.anchoredPosition.x,305]});}
 }
 if(name==='RuleCodexUI'){
  const p='ScreenRoot/SafeArea/Window/TopicList';
  b.patchComponent(p,'script.RecycleScrollView',{ChildAlignmentType:1,Padding:{x:28,y:24,z:28,w:24}});
  // Hub layout fills the 1720x900 window below the 112 header with 60-unit side margins (topics 480, detail 1090).
  const W='ScreenRoot/SafeArea/Window';
  b.patch(p,{pos:[-560,-50],rect_size:[480,700]});
  b.patch(p+'/ItemTemplate',{rect_size:[424,88]});
  b.patch(W+'/Detail',{pos:[255,-50],rect_size:[1090,700]});
  for(const [n,y,h] of [['CategoryText',-40,42],['TitleText',-92,60],['BodyText',-160,400]])b.patch(W+'/Detail/'+n,{pos:[0,y],rect_size:[990,h]});
 }
 // Compact close controls outside a Window header (dialog and engraving detail).
 for(const e of b.listEntities().filter(e=>['Close','CloseButton'].includes(e.name))){
  const s=b.getComponent(e.path,S);
  if(!s||e.size[0]>e.size[1]*1.5||s.ImageRUID?.DataId===r['button-square'])continue;
  b.patchComponent(e.path,S,{ImageRUID:{DataId:r['button-square']},Type:0,Color:{r:1,g:1,b:1,a:1},LocalScale:{x:1,y:1},LocalPosition:{x:0,y:0}});
  if(b.hasComponent(e.path,T))b.patchComponent(e.path,T,{FontColor:{r:1,g:1,b:1,a:0}});
  const icon=['Icon','ThemeIcon','ThemeCloseIcon'].map(n=>e.path+'/'+n).find(p=>b.hasComponent(p,S))||e.path+'/ThemeCloseIcon';
  if(!b.find(icon))b.sprite(icon,{image_ruid:r['icon-close'],sprite_type:0,rect_size:[e.size[1]*.6,e.size[1]*.6],raycast:false,color:'#FFFFFF'});
  b.patch(icon,{anchor:'middle-center',pivot:[.5,.5],pos:[0,0],rect_size:[e.size[1]*.6,e.size[1]*.6]});
  b.patchComponent(icon,S,{ImageRUID:{DataId:r['icon-close']},Type:0,Color:{r:1,g:1,b:1,a:1},LocalScale:{x:1,y:1},LocalPosition:{x:0,y:0},RaycastTarget:false});
 }
 if(name==='LiveOpsEventBoardUI')for(const c of ['Detail','EventList']){
  const p='ScreenRoot/SafeArea/Window/'+c,u=b.getComponent(p,U);
  b.patch(p,{pos:[u.anchoredPosition.x,-34]});
 }
 if(name==='MagicEngravingUI'){
  b.patch('ScreenRoot/ChaosChoicePopup/Window/Subtitle',{pos:[0,-90]});
  for(const n of ['DetailPanel','EquipmentPanel','ActionPanel']){const p='ScreenRoot/Window/'+n,u=b.getComponent(p,U);b.patch(p,{pos:[u.anchoredPosition.x,-20]});}
  b.patchComponent('ScreenRoot/Window/MesoBalanceText',T,{FontColor:{r:1,g:1,b:1,a:1}});
 }
 if(name==='SkillMasteryUI')b.patch('Window/HeadlineText',{pos:[0,278],rect_size:[820,28]});
 // The stage legend kept its dark-board pale ink and vanished on the light stage (2026-10-03).
 if(name==='SkillShowcaseUI')b.patchComponent('ScreenRoot/Stage/FeedbackHint',T,{FontColor:{r:.36,g:.47,b:.62,a:1}});
 // SkillLoadoutUI geometry is authored by patch_skill_loadout_blue_soft.cjs.
 if(name==='SkillChoiceUI'){
  // The level reel sits on the navy LevelBadge atop the portrait arch (patch_skill_choice_growth_stage.cjs);
  // the generic navy body text would vanish on it, so the reel stays white.
  b.patch('ScreenRoot/Window/GrowthLevel',{pos:[-440,211],rect_size:[180,60]});
  for(const n of ['Current','Next'])b.patchComponent('ScreenRoot/Window/GrowthLevel/'+n,T,{FontColor:{r:1,g:1,b:1,a:1},FontSize:40,FontStyle:1});
  // The member name rides the blue NameRibbon sibling, which the ancestor-based ink rule cannot see.
  b.patchComponent('ScreenRoot/Window/GrowthPortrait/Name',T,{FontColor:{r:1,g:1,b:1,a:1}});
 }
 if(name==='OperatorCommandConsoleUI'){
  for(const n of ['CommandInput','ExecuteButton']){const p='ScreenRoot/SafeArea/Window/'+n,u=b.getComponent(p,U);b.patch(p,{pos:[u.anchoredPosition.x,273]});}
  b.patch('ScreenRoot/SafeArea/Window/StatusText',{pos:[0,194]});
 }
}
module.exports={polish,groups,buttonRuids};
