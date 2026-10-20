"use strict";
const BASE='ScreenRoot/ActivityRoot/MiniGamePopup/ArrowPanel';
const SKIN='2860136c06ab075439721c027de365af', TYPE='MOD.Core.';
const hex=s=>{const n=parseInt(s.slice(1),16);return {r:(n>>16)/255,g:((n>>8)&255)/255,b:(n&255)/255,a:1};};
function apply(b) {
 const p=n=>BASE+'/'+n;
 const plate=(n,pos,size,color,order=0)=>{b.panel(p(n),{pos,rect_size:size,image_ruid:SKIN,color,alpha:1,raycast:false});b.patch(p(n),{display_order:order});};
 const poly=(n,points,color,order=0)=>{b.polygon(p(n),{points,color,rect_size:[100,100]});b.patch(p(n),{display_order:order});};
 b.patch(BASE,{pos:[0,0],rect_size:[940,420]});
 squareArena(b);
 for(const n of ['Hint','PhaseLabel'])b.patch(p(n),{enable:false});
 b.empty(p('Decor'),{rect_size:[1022,820]});b.patch(p('Decor'),{display_order:-2});
 plate('Decor/Footer',[0,-308],[1022,184],'#142D29');
 plate('Decor/Footer/ScoreBed',[-256,-4],[444,58],'#203D33',1);
 plate('Decor/Footer/TimeBed',[256,-4],[444,58],'#203D33',1);
 for(let i=1;i<=6;i++) {
   const n='Arrow'+i;
   b.patch(p(n),{pos:[0,0],rect_size:[1,1],enable:false,display_order:20+i});
   b.setComponentEnabled(p(n),TYPE+'SpriteGUIRendererComponent',false);
   poly(n+'/Head',[[-16,-6],[0,0],[-16,6],[-12,0]],'#AA3D2C',2);
   poly(n+'/Fletch',[[-62,-7],[-45,-7],[-38,0],[-45,7],[-62,7],[-54,0]],'#EFE7CF',0);
   b.patch(p(n+'/Head'),{pos:[0,0]});b.patch(p(n+'/Fletch'),{pos:[0,0]});
   b.line(p(n+'/Shine'),{points:[{pos:[-57,0],color:'#553D27',width:4},{pos:[-12,0],color:'#553D27',width:4}],rect_size:[72,20],is_flexible:false});
   b.patch(p(n+'/Shine'),{pos:[0,0],display_order:1});
   const w='Telegraph'+i;
   b.patch(p(w),{pos:[0,0],rect_size:[32,32],enable:false,display_order:10+i});
   if(b.hasComponent(p(w),TYPE+'SpriteGUIRendererComponent'))b.setComponentEnabled(p(w),TYPE+'SpriteGUIRendererComponent',false);
   if(b.find(p(w+'/Lane')))b.patch(p(w+'/Lane'),{enable:false});
   poly(w+'/Warning',[[-8,-12],[7,0],[-8,12],[-2,0]],'#D54C30',0);
   b.patch(p(w+'/Warning'),{pos:[0,0]});
 }
 b.patch(p('Player'),{pos:[0,0],display_order:40});
 b.patchComponent(p('Player'),TYPE+'UITransformComponent',{UIScale:{x:.7,y:.7,z:1}});
 // Keep the collision anchor; the native avatar inherits this player's movement.
 for(const name of ['Cloak','Hood','Face','Eyes','Buckle','Halo','HatBand']) {
   if(b.find(p('Player/'+name)))b.patch(p('Player/'+name),{enable:false});
 }
 b.avatar(p('Player/Avatar'),{pos:[0,2],rect_size:[72,84],preserve_avatar:1,raycast:false});
 b.patch(p('Player/Avatar'),{display_order:10});
 const costume={Enable:true,UseCustomEquipOnly:false,DefaultEquipUserId:''};
 for(const slot of ['Body','Cap','Cape','Coat','EarAccessory','Ear','EyeAccessory','FaceAccessory','Face','Glove','Hair','Longcoat','OneHandedWeapon','Pants','Shoes','SubWeapon','TwoHandedWeapon'])costume['Custom'+slot+'Equip']='';
 b.upsertComponent(p('Player/Avatar'),TYPE+'CostumeManagerComponent',costume);
 b.patch(p('HitFlash'),{display_order:50});
 b.setComponentEnabled(p('HitFlash'),TYPE+'SpriteGUIRendererComponent',false);
 // This world uses the shared vector-to-pixel presentation path for visible shapes.
 for(const e of b.listEntities().filter(e=>e.path.startsWith('/ui/ManualExplorationUI/'+BASE+'/'))) {
   const type=b.hasComponent(e.path,TYPE+'PolygonGUIRendererComponent')?TYPE+'PolygonGUIRendererComponent':b.hasComponent(e.path,TYPE+'LineGUIRendererComponent')?TYPE+'LineGUIRendererComponent':null;
   if(!type || !e.enable)continue;
   b.setComponentEnabled(e.path,type,false);
   b.empty(e.path+'/Pixels',{rect_size:[1,1]});
   b.upsertComponent(e.path+'/Pixels',TYPE+'PixelGUIRendererComponent',{Enable:true,Width:1,Height:1,RaycastTarget:false});
   b.patch(e.path+'/Pixels',{display_order:-1});
 }
 return pruneRetiredArt(b);
}
// 2026-10-15: square 424x424 field (was 940x424) so arrows from every edge travel the same distance; data
// ARROW_ARENA_HALF_* = 185 and ARROW_PLAYER_BOUND_* = 155 match it. Bamboo posts/leaves and the gold
// header/footer accent lines are retired (pruneRetiredArt).
function squareArena(b) {
 const p=n=>BASE+'/'+n;
 const plate=(n,pos,size,color,order=0)=>{b.panel(p(n),{pos,rect_size:size,image_ruid:SKIN,color,alpha:1,raycast:false});b.patch(p(n),{display_order:order});};
 b.patch(p('Arena'),{rect_size:[424,424],display_order:0});
 b.patchComponent(p('Arena'),TYPE+'SpriteGUIRendererComponent',{Color:hex('#263C30')});
 plate('Arena/Clearing',[0,0],[382,382],'#D9D5AC',0);
 plate('Arena/Clearing/Inner',[0,0],[374,374],'#CBCFA5',1);
 // Quiet, low-contrast grass tufts leave the arrowheads easy to track.
 for(let i=0;i<8;i++) {
   const x=-150+(i%4)*100,y=i<4?-134:126,n=p('Arena/Grass'+i);
   b.polygon(n,{points:[[x-9,y],[x-13,y+9],[x-3,y+3],[x+1,y+13],[x+4,y+2],[x+12,y+7],[x+8,y]],color:'#ABB991',rect_size:[100,100]});
   b.patch(n,{display_order:2});
   b.setComponentEnabled(n,TYPE+'PolygonGUIRendererComponent',false);
   b.empty(n+'/Pixels',{rect_size:[1,1]});
   b.upsertComponent(n+'/Pixels',TYPE+'PixelGUIRendererComponent',{Enable:true,Width:1,Height:1,RaycastTarget:false});
   b.patch(n+'/Pixels',{display_order:-1});
 }
 return b;
}
function applySquareArena(b) {
 // Focused re-apply for an existing file: square field + retired ornaments, nothing else touched.
 return pruneRetiredArt(squareArena(b));
}
function pruneRetiredArt(b) {
 // These permanently hidden ornaments have no runtime bindings. Keep all live anchors and both mining skins.
 const paths=['Arena/Border',...Array.from({length:32},(_,i)=>`Arena/Stone${Math.floor(i/8)}_${i%8}`),
   ...['Cloak','Hood','Face','Eyes','Buckle','Halo','HatBand'].map(n=>'Player/'+n),
   ...Array.from({length:6},(_,i)=>`Telegraph${i+1}/Lane`),
   ...Array.from({length:8},(_,i)=>`Arena/Grass${i+8}`),
   ...[0,1].flatMap(side=>[0,1,2].map(i=>`Arena/Bamboo${side}${i}`)),
   ...Array.from({length:8},(_,i)=>[`Arena/LeafTop${i}`,`Arena/LeafBottom${i}`]).flat(),
   // 2026-10-20: the minigame title is no longer shown, so its header plate is retired too.
   'Decor/Header/Accent','Decor/Footer/Accent','Decor/Header'];
 for(const path of paths)if(b.find(BASE+'/'+path))b.remove(BASE+'/'+path);
 return b;
}
module.exports={apply,pruneRetiredArt,applySquareArena};
if(require.main===module){const {workspaceSkill}=require('../lib/workspace_skill.cjs');const {UIBuilder}=require(workspaceSkill('msw-ui-system/scripts/msw_ui_builder.cjs'));apply(UIBuilder.read('ui/ManualExplorationUI.ui')).write('ui/ManualExplorationUI.ui',{lint:true,strict:true});}
