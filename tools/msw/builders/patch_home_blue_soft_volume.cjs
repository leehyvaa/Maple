// Reapply the approved HOME theme without replacing button identities or callbacks.
const fs=require('node:fs');
const path=require('node:path');
const root=path.resolve(__dirname,'../../..');
const {UIBuilder}=require(path.join(root,'.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs'));
const manifest=JSON.parse(fs.readFileSync(path.join(root,'Docs/Assets/HomeBlueSoftVolumeAssets.json'),'utf8'));
const r=Object.fromEntries(manifest.assets.map(a=>[a.id,a.ruid]));
const b=UIBuilder.read(path.join(root,'ui/HeadquartersUI.ui'));
const W='ScreenRoot/Window', H=W+'/ContentRoot/HOME';
const S='MOD.Core.SpriteGUIRendererComponent',T='MOD.Core.TextGUIRendererComponent';
const white={r:1,g:1,b:1,a:1};
function skin(p,id,type=1){b.patchComponent(p,S,{ImageRUID:{DataId:r[id]},Color:white,Type:type,PreserveSprite:0,Enable:true});}
function icon(p,id,x,y,size){b.sprite(p,{image_ruid:r[id],sprite_type:0,color:'#FFFFFF',pos:[x,y],rect_size:[size,size],raycast:false});b.patchComponent(p,S,{PreserveSprite:1});}
function text(p,size,pad=0){b.patchComponent(p,T,{Font:'Maple',FontSize:size,FontColor:white,FontStyle:1,BestFit:false,Padding:{left:pad,right:4,top:0,bottom:0}});}
function button(p,id,size=34){skin(p,'button-secondary',0);text(p,size,66);const t=b.getComponent(p,'MOD.Core.UITransformComponent');icon(p+'/ThemeIcon',id,-t.RectSize.x/2+38,0,64);}
skin(W+'/ContentRoot','panel-window');
skin(H+'/LeaguePanel','panel-dark');
b.patch(H+'/LeaguePanel',{pos:[-232,20],rect_size:[976,800]});
b.patchComponent(H+'/LeaguePanel',T,{FontColor:white,Padding:{left:20,right:12,top:18,bottom:0}});
skin(H+'/FacilityPanel','panel-content');
b.patch(H+'/FacilityPanel',{pos:[496,100],rect_size:[448,640]});
skin(H+'/Dock','panel-inset');
skin(W+'/HeaderBg','header-blue');
b.patchComponent(W+'/HeaderBg',S,{Color:{r:.52,g:.60,b:.75,a:1}});
skin(W+'/ResourceChip','panel-dark',0);
for(const [name,id] of [['MesoIcon','icon-gold'],['EnergyIcon','icon-energy'],['DimensionCrystalIcon','icon-gem'],['LiveOpsButton','icon-event'],['SettingsButton','icon-settings'],[H+'/MailboxButton','icon-mail']]){
 const p=name.startsWith(H)?name:W+'/'+name;skin(p,id,0);b.patchComponent(p,S,{PreserveSprite:1});
}
for(const [name,id] of [['ManagementButton','icon-manage'],['ManualButton','icon-expedition'],['WarehouseButton','icon-chest'],['ShopButton','icon-coins'],['ScoutButton','icon-scout']])button(H+'/'+name,id,36);
button(W+'/ObjectivesButton','icon-mission',36);
for(const [name,id,y] of [['AllianceButton','icon-alliance',245],['ChampionsButton','icon-trophy',245],['TransferMarketButton','icon-market',115],['OperationsButton','icon-clinic',115]]){
 const p=H+'/'+name;const x=(name==='AllianceButton'||name==='TransferMarketButton')?383:599;b.patch(p,{pos:[x,y],rect_size:[202,102]});button(p,id,32);
}
for(const [name,id,x,y,width,font] of [['SkillShowcaseButton','icon-skill',405,-42,244,34],['MiniGameTestButton','icon-minigame',405,-150,244,24],['AdminButton','icon-settings',622,-150,158,30]]){
 const p=W+'/'+name;b.patch(p,{pos:[x,y],rect_size:[width,98]});button(p,id,font);
}
// The facility strip is part of the card, with independent content beneath it.
b.sprite(H+'/FacilityPanel/ThemeHeader',{image_ruid:r['header-blue'],sprite_type:0,color:'#C7D2EC',anchor:'top-center',pivot:[.5,.5],pos:[0,-46],rect_size:[448,92],raycast:false});
b.patch(H+'/FacilityPanel/ThemeHeader',{display_order:0});
b.patch(H+'/FacilityPanel/Title',{pos:[24,-46],rect_size:[330,60],display_order:5});text(H+'/FacilityPanel/Title',40);
icon(H+'/FacilityPanel/ThemeHeader/FacilityIcon','icon-facility',-174,0,66);
b.sprite(H+'/FacilityPanel/Divider',{image_ruid:r.divider,sprite_type:0,color:'#FFFFFF',pos:[0,-58],rect_size:[408,3],raycast:false});
skin(H+'/LeagueStartButton','button-primary',0);text(H+'/LeagueStartButton',36,76);
b.patch(H+'/LeagueStartButton',{pos:[496,-307],rect_size:[448,146]});
icon(H+'/LeagueStartButton/ThemeIcon','icon-swords',-168,0,88);
// Only the authoritative player row renders its outlined panel.
for(let i=1;i<=12;i++){
 const p=H+'/LeaguePanel/Row'+i;skin(p,'panel-row',1);b.patch(p,{rect_size:[924,48]});
 b.patchComponent(p,S,{Color:{r:.50,g:.61,b:.80,a:1},Enable:false,RaycastTarget:false,Outline:true,OutlineColor:{r:1,g:.8,b:.28,a:1},OutlineWidth:1});
 if(b.listEntities().some(e=>e.path.endsWith('/LeaguePanel/Row'+i+'/SelectionBorder')))b.remove(p+'/SelectionBorder');
}
// An unfilled ring is clipped by the real progression value; no baked-in XP.
const ring=W+'/ExpeditionHeader/LevelRing';
for(const p of [ring,ring+'/Fill',ring+'/Value'])b.patchComponent(p,'MOD.Core.PolygonGUIRendererComponent',{Enable:false});
skin(ring,'node-ring',0);b.patchComponent(ring,S,{Color:{r:.62,g:.74,b:.92,a:1}});
skin(ring+'/Fill','node-ring',3);b.patchComponent(ring+'/Fill',S,{Color:{r:.45,g:1,b:.77,a:1},FillMethod:4,FillOrigin:2,FillClockWise:true,FillAmount:0});
for(const e of b.listEntities().filter(e=>e.name==='NotificationBadge'&&e.path.includes('/ScreenRoot/Window/'))){
 b.patchComponent(e.path,'MOD.Core.PolygonGUIRendererComponent',{Enable:false});
 icon(e.path+'/ThemeDot','notification-dot',0,0,22);
}
// Decorative leaves never participate in input or navigation.
icon(W+'/HeaderBg/ThemeLeaf','icon-leaf',-418,0,62);b.patchComponent(W+'/HeaderBg/ThemeLeaf',S,{Color:{r:.55,g:.7,b:1,a:.13}});
for(const [name,x,y,size] of [['LeafA',150,19,38],['LeafB',108,-24,32]]){
 icon(H+'/FacilityPanel/ThemeHeader/'+name,'icon-leaf',x,y,size);b.patchComponent(H+'/FacilityPanel/ThemeHeader/'+name,S,{Color:{r:.75,g:.86,b:1,a:.15}});
}
b.write(path.join(root,'ui/HeadquartersUI.ui'));
console.log('HOME blue soft volume applied; existing control UUIDs preserved.');
