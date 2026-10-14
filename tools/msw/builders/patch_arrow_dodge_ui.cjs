"use strict";
const BASE='ScreenRoot/ActivityRoot/MiniGamePopup/ArrowPanel';
const SKIN='2860136c06ab075439721c027de365af', TYPE='MOD.Core.';
const hex=s=>{const n=parseInt(s.slice(1),16);return {r:(n>>16)/255,g:((n>>8)&255)/255,b:(n&255)/255,a:1};};
function apply(b) {
 const p=n=>BASE+'/'+n;
 const plate=(n,pos,size,color,order=0)=>{b.panel(p(n),{pos,rect_size:size,image_ruid:SKIN,color,alpha:1,raycast:false});b.patch(p(n),{display_order:order});};
 const poly=(n,points,color,order=0)=>{b.polygon(p(n),{points,color,rect_size:[100,100]});b.patch(p(n),{display_order:order});};
 b.patch(BASE,{pos:[0,0],rect_size:[940,420]});
 // Bound arena, shot and player paths keep their UUIDs; the arena extends in both axes.
 b.patch(p('Arena'),{rect_size:[940,424],display_order:0});
 b.patchComponent(p('Arena'),TYPE+'SpriteGUIRendererComponent',{Color:hex('#263C30')});
 // Only retire the old stone arena. Re-applying this builder must keep the current forest enabled.
 plate('Arena/Clearing',[0,0],[880,382],'#D9D5AC',0);
 plate('Arena/Clearing/Inner',[0,0],[872,374],'#CBCFA5',1);
 // Quiet, low-contrast grass tufts leave the arrowheads easy to track.
 for(let i=0;i<16;i++) {
   const x=-365+(i%8)*104,y=i<8?-134:126;
   poly('Arena/Grass'+i,[[x-9,y],[x-13,y+9],[x-3,y+3],[x+1,y+13],[x+4,y+2],[x+12,y+7],[x+8,y]],'#ABB991',2);
 }
 for(let side=0;side<2;side++)for(let i=0;i<3;i++) {
   const x=(side?1:-1)*(448+i*8),n='Arena/Bamboo'+side+i;
   plate(n,[x,0],[7,406],i===1?'#6C8C57':'#416C43',3);
   for(let j=0;j<6;j++)plate(n+'/Joint'+j,[0,-178+j*68],[10,3],'#A0AC70',1);
 }
 for(let i=0;i<8;i++) {
   const x=-378+i*108;
   poly('Arena/LeafTop'+i,[[x,195],[x+22,215],[x+18,197],[x+44,202],[x+29,192]],'#5C7B4C',4);
   poly('Arena/LeafBottom'+i,[[x,-194],[x-24,-212],[x-17,-194],[x-38,-200],[x-25,-190]],'#496D43',4);
 }
 for(const n of ['Hint','PhaseLabel'])b.patch(p(n),{enable:false});
 b.empty(p('Decor'),{rect_size:[1022,820]});b.patch(p('Decor'),{display_order:-2});
 plate('Decor/Header',[0,310],[1022,180],'#253C30');
 plate('Decor/Header/Accent',[0,-86],[976,3],'#B8A369',1);
 plate('Decor/Footer',[0,-308],[1022,184],'#142D29');
 plate('Decor/Footer/Accent',[0,90],[976,3],'#B8A369',1);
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
function pruneRetiredArt(b) {
 // These permanently hidden ornaments have no runtime bindings. Keep all live anchors and both mining skins.
 const paths=['Arena/Border',...Array.from({length:32},(_,i)=>`Arena/Stone${Math.floor(i/8)}_${i%8}`),
   ...['Cloak','Hood','Face','Eyes','Buckle','Halo','HatBand'].map(n=>'Player/'+n),
   ...Array.from({length:6},(_,i)=>`Telegraph${i+1}/Lane`)];
 for(const path of paths)if(b.find(BASE+'/'+path))b.remove(BASE+'/'+path);
 return b;
}
module.exports={apply,pruneRetiredArt};
if(require.main===module){const {workspaceSkill}=require('../lib/workspace_skill.cjs');const {UIBuilder}=require(workspaceSkill('msw-ui-system/scripts/msw_ui_builder.cjs'));apply(UIBuilder.read('ui/ManualExplorationUI.ui')).write('ui/ManualExplorationUI.ui',{lint:true,strict:true});}
