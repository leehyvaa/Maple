// Reapply the approved HOME theme without replacing button identities or callbacks.
const fs=require('node:fs');
const path=require('node:path');
const root=path.resolve(__dirname,'../../..');
const {UIBuilder}=require(path.join(root,'tools/msw/builders/lib/project_ui_builder.cjs'));
const manifest=JSON.parse(fs.readFileSync(path.join(root,'Docs/Assets/HomeBlueSoftVolumeAssets.json'),'utf8'));
const r=Object.fromEntries(manifest.assets.map(a=>[a.id,a.ruid]));
const b=UIBuilder.read(path.join(root,'ui/HeadquartersUI.ui'));
const W='ScreenRoot/Window', H=W+'/ContentRoot/HOME';
const S='MOD.Core.SpriteGUIRendererComponent',T='MOD.Core.TextGUIRendererComponent';
const white={r:1,g:1,b:1,a:1};
const homeSurface={ 'panel-window':'home-ref-window','panel-content':'home-ref-facility','panel-dark':'home-ref-league','panel-inset':'home-ref-dock','header-blue':'home-ref-header','button-secondary':'home-ref-button','button-primary':'home-ref-primary','panel-row':'home-ref-row' };
function skin(p,id,type=1){const ref=homeSurface[id];b.patchComponent(p,S,{ImageRUID:{DataId:r[ref||id]},Color:white,Type:ref?0:type,PreserveSprite:0,Enable:true,Outline:false,DropShadow:false});}
function icon(p,id,x,y,size){b.sprite(p,{image_ruid:r[id],sprite_type:0,color:'#FFFFFF',pos:[x,y],rect_size:[size,size],raycast:false});b.patchComponent(p,S,{PreserveSprite:1});}
function text(p,size,pad=0){b.patchComponent(p,T,{Font:'Maple',FontSize:size,FontColor:white,FontStyle:1,BestFit:false,Padding:{left:pad,right:4,top:0,bottom:0}});}
function button(p,id,size=34){skin(p,'button-secondary',0);text(p,size,66);const t=b.getComponent(p,'MOD.Core.UITransformComponent');icon(p+'/ThemeIcon',id,-t.RectSize.x/2+38,0,64);}
skin(W+'/ContentRoot','panel-window');
skin(H+'/LeaguePanel','panel-dark');
b.patch(H+'/LeaguePanel',{pos:[-232,20],rect_size:[976,800]});
b.patchComponent(H+'/LeaguePanel',T,{FontColor:white,FontSize:36,Padding:{left:20,right:12,top:18,bottom:0}});
skin(H+'/FacilityPanel','panel-content');
b.patch(H+'/FacilityPanel',{pos:[496,100],rect_size:[448,640]});
skin(H+'/Dock','panel-inset');
b.patchComponent(H+'/Dock',S,{Color:{r:.84,g:.87,b:.92,a:1}});
skin(W+'/HeaderBg','header-blue');
skin(W+'/ResourceChip','home-ref-resource',0);
b.patch(W+'/ResourceChip',{rect_size:[720,72]});
b.patchComponent(W+'/ResourceHudText',T,{BestFit:true,MinSize:20,MaxSize:31,FontSize:31,SizeFit:false});
for(const [name,id] of [['MesoIcon','icon-gold'],['EnergyIcon','icon-energy'],['DimensionCrystalIcon','icon-gem'],['LiveOpsButton','icon-event'],['SettingsButton','icon-settings'],[H+'/MailboxButton','icon-mail']]){
 const p=name.startsWith(H)?name:W+'/'+name;skin(p,id==='icon-event'?'home-ref-icon-event':id,0);b.patchComponent(p,S,{PreserveSprite:1});
}
// Currency artwork follows the selected crystal asset when the HOME theme is reapplied.
const crystal=JSON.parse(fs.readFileSync(path.join(root,'SourceAssets/UI/Shop/DimensionCrystal/manifest.json'),'utf8'));
b.patchComponent(W+'/DimensionCrystalIcon',S,{ImageRUID:{DataId:crystal.ruid}});
for(const [name,id] of [['ManagementButton','home-ref-icon-explorer'],['ManualButton','icon-expedition'],['WarehouseButton','icon-chest'],['ShopButton','icon-coins'],['ScoutButton','icon-scout']])button(H+'/'+name,id,36);
button(W+'/ObjectivesButton','icon-mission',36);
// Keep each navigation icon and label as one centered group after width scaling.
for(const p of [...['ManagementButton','ManualButton','WarehouseButton','ShopButton','ScoutButton'].map(n=>H+'/'+n),W+'/ObjectivesButton']){
 b.patchComponent(p,T,{HorizontalAlignment:2,VerticalAlignment:512,Padding:{left:48,right:0,top:0,bottom:0}});
}
b.patch(H+'/ManagementButton/ThemeIcon',{rect_size:[80,80]});
for(const [name,id,y] of [['AllianceButton','icon-alliance',245],['ChampionsButton','icon-trophy',245],['TransferMarketButton','icon-market',115],['OperationsButton','icon-clinic',115]]){
 const p=H+'/'+name;const x=(name==='AllianceButton'||name==='TransferMarketButton')?383:599;b.patch(p,{pos:[x,y],rect_size:[202,102]});button(p,id,32);
}
for(const name of ['AllianceButton','OperationsButton'])b.patchComponent(H+'/'+name,T,{Padding:{left:42,right:4,top:0,bottom:0}});
for(const [name,id,x,y,width,font] of [['SkillShowcaseButton','icon-skill',405,-42,244,34],['MiniGameTestButton','icon-minigame',405,-150,244,24],['AdminButton','icon-settings',622,-150,158,30]]){
 const p=W+'/'+name;b.patch(p,{pos:[x,y],rect_size:[width,98]});button(p,id,font);
}
// The Maker-only shortcut must keep its label when this theme is reapplied.
b.patchComponent(W+'/MiniGameTestButton',T,{Text:'ui.minigame.test.title',IsLocalizationKey:true,AllowAutomaticTranslation:true,Enable:true});
// The facility strip is part of the card, with independent content beneath it.
b.sprite(H+'/FacilityPanel/ThemeHeader',{image_ruid:r['home-ref-facility-header'],sprite_type:0,color:'#FFFFFF',anchor:'top-center',pivot:[.5,.5],pos:[0,-56],rect_size:[448,112],raycast:false});
b.patch(H+'/FacilityPanel/ThemeHeader',{display_order:0});
b.patch(H+'/FacilityPanel/Title',{pos:[40,-56],rect_size:[330,64],display_order:5});text(H+'/FacilityPanel/Title',46);
b.patchComponent(H+'/FacilityPanel/Title',T,{HorizontalAlignment:1});
icon(H+'/FacilityPanel/ThemeHeader/FacilityIcon','home-ref-icon-facility',-174,4,80);
b.sprite(H+'/FacilityPanel/Divider',{image_ruid:r['home-ref-divider'],sprite_type:0,color:'#FFFFFF',pos:[0,-58],rect_size:[408,3],raycast:false});
skin(H+'/LeagueStartButton','button-primary',0);text(H+'/LeagueStartButton',36,76);
b.patch(H+'/LeagueStartButton',{pos:[496,-307],rect_size:[448,146]});
icon(H+'/LeagueStartButton/ThemeIcon','icon-swords',-168,0,88);
// Only the authoritative player row renders its outlined panel.
for(let i=1;i<=12;i++){
 const p=H+'/LeaguePanel/Row'+i;skin(p,'panel-row',1);b.patch(p,{rect_size:[924,52]});
 b.patchComponent(p,T,{Padding:{left:10,right:0,top:0,bottom:0}});
 b.patchComponent(p,S,{Color:white,Enable:false,RaycastTarget:false,Outline:false,DropShadow:false});
 if(b.listEntities().some(e=>e.path.endsWith('/LeaguePanel/Row'+i+'/SelectionBorder')))b.remove(p+'/SelectionBorder');
}
// An unfilled ring is clipped by the real progression value; no baked-in XP.
const ring=W+'/ExpeditionHeader/LevelRing';
for(const p of [ring,ring+'/Fill',ring+'/Value'])b.patchComponent(p,'MOD.Core.PolygonGUIRendererComponent',{Enable:false});
skin(ring,'node-ring',0);b.patchComponent(ring,S,{Color:{r:.62,g:.74,b:.92,a:1}});
skin(ring+'/Fill','node-ring',3);b.patchComponent(ring+'/Fill',S,{Color:{r:.45,g:1,b:.77,a:1},FillMethod:4,FillOrigin:2,FillClockWise:true,FillAmount:0});
for(const e of b.listEntities().filter(e=>e.name==='NotificationBadge'&&e.path.includes('/ScreenRoot/Window/'))){
 b.patchComponent(e.path,'MOD.Core.PolygonGUIRendererComponent',{Enable:false});
 const headerBadge=e.path===W+'/LiveOpsButton/NotificationBadge'||e.path===H+'/MailboxButton/NotificationBadge';
 b.patch(e.path,{pos:[-14,headerBadge?-30:-12]});
 icon(e.path+'/ThemeDot','notification-dot',0,0,28.6);
}
// Decorative leaves never participate in input or navigation.
icon(W+'/HeaderBg/ThemeLeaf','home-ref-leaf',-434,-20,72);b.patchComponent(W+'/HeaderBg/ThemeLeaf',S,{Color:{r:1,g:1,b:1,a:.20}});
for(const [name,x,y,size] of [['LeafA',140,18,48],['LeafB',99,-27,48],['LeafC',179,-14,64]]){
 icon(H+'/FacilityPanel/ThemeHeader/'+name,name==='LeafC'?'home-ref-tree':'home-ref-leaf',x,y,size);b.patchComponent(H+'/FacilityPanel/ThemeHeader/'+name,S,{Color:{r:1,g:1,b:1,a:.22}});
}
icon(H+'/LeagueStartButton/ThemeLeaf','home-ref-leaf',188,-28,60);
b.patchComponent(H+'/LeagueStartButton/ThemeLeaf',S,{Color:{r:1,g:1,b:1,a:.20}});
// Leave 18 logical pixels above and below the middle card. Do not scale HOME:
// it also owns the bottom navigation and the independently positioned mailbox.
const middleScale=798/834;
const middleY=y=>21+(y-21)*middleScale;
b.patch(W+'/ContentRoot',{pos:[0,21],rect_size:[1488,798]});
for(const [p,x,y,height] of [[H+'/LeaguePanel',-232,20,800],[H+'/FacilityPanel',496,100,640]]){
 b.patch(p,{pos:[x,middleY(y)]});
 b.patchComponent(p,'MOD.Core.UITransformComponent',{UIScale:{x:1,y:middleScale,z:1},Scale:{x:1,y:middleScale,z:1}});
}
for(const [p,y,height] of [
 [H+'/AllianceButton',245,102],[H+'/ChampionsButton',245,102],
 [H+'/TransferMarketButton',115,102],[H+'/OperationsButton',115,102],
 [W+'/SkillShowcaseButton',-42,98],[W+'/MiniGameTestButton',-150,98],
 [W+'/AdminButton',-150,98],[H+'/LeagueStartButton',-307,146]]){
 const t=b.getComponent(p,'MOD.Core.UITransformComponent');
 b.patch(p,{pos:[t.anchoredPosition.x,middleY(y)],rect_size:[t.RectSize.x,height*middleScale]});
}
// Restore the original convex artwork on the six navigation controls and CTA.
// Only a light warm tint changes; the baked highlights/bevels stay intact.
for(const [p,id,tint] of [
 ...['ManagementButton','ManualButton','WarehouseButton','ShopButton','ScoutButton'].map(n=>[H+'/'+n,'button-secondary',{r:1,g:.98,b:.94,a:1}]),
 [W+'/ObjectivesButton','button-secondary',{r:1,g:.98,b:.94,a:1}],
 [H+'/LeagueStartButton','button-primary',{r:1,g:.98,b:.94,a:1}]]){
 b.patchComponent(p,S,{ImageRUID:{DataId:r[id]},Type:0,PreserveSprite:0,Color:tint,Outline:false,DropShadow:false});
 const old=b.getComponent(p,'MOD.Core.ButtonComponent').Colors;
 const shade=(factor,alpha=1)=>({r:tint.r*factor,g:tint.g*factor,b:tint.b*factor,a:alpha});
 b.patchComponent(p,'MOD.Core.ButtonComponent',{Colors:{...old,NormalColor:tint,HighlightedColor:shade(.96),SelectedColor:shade(.96),PressedColor:shade(.78),DisabledColor:shade(.78,.5)}});
}
require('./patch_home_league_tier_badges.cjs').patchLeagueTierBadges(b);
b.write(path.join(root,'ui/HeadquartersUI.ui'));
console.log('HOME blue soft volume applied; existing control UUIDs preserved.');
