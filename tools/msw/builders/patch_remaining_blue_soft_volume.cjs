/* Reference screens 02,03,10..16. Preserve control UUIDs and gameplay bindings. */
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '../../..');
const { UIBuilder } = require('./lib/project_ui_builder.cjs');
const assets = JSON.parse(fs.readFileSync(path.join(root,'Docs/Assets/HomeBlueSoftVolumeAssets.json'),'utf8'));
const r = Object.fromEntries(assets.assets.map(a=>[a.id,a.ruid]));
const S='MOD.Core.SpriteGUIRendererComponent', T='MOD.Core.TextGUIRendererComponent', B='MOD.Core.ButtonComponent';
const white={r:1,g:1,b:1,a:1}, ink={r:.12,g:.20,b:.35,a:1}, sub={r:.28,g:.38,b:.52,a:1};
const W='ScreenRoot/Window';
let b;
function load(name){b=UIBuilder.read(path.join(root,'ui',name+'.ui'));}
function save(name){for(const e of b.listEntities()){const node=b.find(e.path);if(node.jsonString.displayOrder<0)b.patch(e.path,{display_order:0});}b.write(path.join(root,'ui',name+'.ui'));}
function skin(p,id,type=1){
  if(!r[id])throw Error('Unregistered '+id);
  if(!b.hasComponent(p,S))b.addComponent(p,S);
  b.patchComponent(p,S,{ImageRUID:{DataId:r[id]},Color:white,Type:type,PreserveSprite:0,Outline:false,DropShadow:false});
}
function txt(p,size,color=ink,bold=false){if(b.hasComponent(p,T))b.patchComponent(p,T,{Font:'Maple',FontSize:size,FontColor:color,FontStyle:bold?1:0,OutlineWidth:0,Underlay:false,BestFit:false});}
function btn(p,id='button-secondary',size){skin(p,id,0);const t=b.getComponent(p,T);if(t)txt(p,size||t.FontSize,white,true);const c=b.getComponent(p,B);if(c)b.patchComponent(p,B,{Transition:1,Colors:{...c.Colors,NormalColor:white,SelectedColor:white,HighlightedColor:{r:.96,g:.98,b:1,a:1},PressedColor:{r:.78,g:.84,b:.94,a:1},DisabledColor:{r:.70,g:.73,b:.79,a:.75}}});}
function deco(p,id,x,y,w,h=w){b.sprite(p,{image_ruid:r[id],sprite_type:0,color:'#FFFFFF',pos:[x,y],rect_size:[w,h],raycast:false});b.patchComponent(p,S,{PreserveSprite:w===h?1:0});}
function leaf(p,x,y,size,alpha=.25){deco(p,'home-ref-leaf',x,y,size);b.patchComponent(p,S,{Color:{r:.75,g:.85,b:1,a:alpha}});}
function clear(p){if(b.hasComponent(p,S))b.patchComponent(p,S,{Color:{r:1,g:1,b:1,a:0}});}
function panel(p,id='panel-content'){skin(p,id);}
function iconButton(p,id){btn(p,'button-square');if(b.hasComponent(p,T))b.patchComponent(p,T,{Enable:false});for(const n of ['Icon','BackArrow','BackMark','House','Roof'])if(b.find(p+'/'+n)){b.patch(p+'/'+n,{enable:false});for(const c of [S,T,'MOD.Core.PolygonGUIRendererComponent'])if(b.hasComponent(p+'/'+n,c))b.setComponentEnabled(p+'/'+n,c,false);}deco(p+'/ThemeIcon',id,0,0,52);}
function standard(scope){for(const e of b.listEntities().filter(e=>e.path.includes('/'+scope+'/')||e.path.endsWith('/'+scope))){if(b.hasComponent(e.path,T))txt(e.path,b.getComponent(e.path,T).FontSize);if(b.hasComponent(e.path,B))btn(e.path);}}
function header(p,width,height){skin(p,'home-ref-header',0);leaf(p+'/ThemeLeafLeft',-width*.34,-6,100);leaf(p+'/ThemeLeafRight',width*.28,1,88);}
function bar(p){skin(p,'bar-track',0);if(b.find(p+'/Fill'))skin(p+'/Fill','bar-mint',0);}
function compact(p,w,h,font){
 const tr='MOD.Core.UITransformComponent';
 b.patch(p,{rect_size:[w*2.5,h*2.5]});
 b.patchComponent(p,tr,{UIScale:{x:.4,y:.4,z:1},Scale:{x:.4,y:.4,z:1}});
 b.patchComponent(p,S,{Type:1});txt(p,font*2.5,white,true);b.patchComponent(p,T,{Padding:{left:40,right:40,top:0,bottom:0}});
 for(const e of b.listEntities().filter(e=>e.path.startsWith('/ui/')&&e.path.endsWith(p+'/ThemeLeaf')||e.path.endsWith(p+'/ThemeIcon'))){
  const t=b.getComponent(e.path,tr);b.patch(e.path,{pos:[t.anchoredPosition.x*2.5,t.anchoredPosition.y*2.5]});b.patchComponent(e.path,tr,{UIScale:{x:2.5,y:2.5,z:1},Scale:{x:2.5,y:2.5,z:1}});
 }
}
function divider(p,x,y,w){deco(p,'home-ref-divider',x,y,w,2);}

// 16 — appearance: ten part controls, preview, 3x4 option grid.
load('CharacterDetailUI');
const A=W+'/AppearanceLayout';
standard(A);panel(A+'/Surface','panel-window');
header(A+'/Surface/Header',1920,128);txt(A+'/Surface/Header/Title',44,white,true);
for(const n of ['Well','Parts','Preview','Options'])panel(A+'/Surface/'+n);
const parts=['hair','face','hat','top','outfit','pants','gloves','shoes','cape','wings'];
parts.forEach((id,i)=>{const p=A+'/Part'+i;btn(p);deco(p+'/ThemeIcon','icon-'+id,-62,0,44);b.patchComponent(p,T,{Padding:{left:44,right:0,top:0,bottom:0},FontSize:27});});
for(const n of ['Current','After','RemoveLongcoat','Reset','Cancel','Shop'])btn(A+'/'+n);
btn(A+'/Save','button-primary',30);skin(A+'/Category','button-secondary',0);txt(A+'/Category',30,white,true);
for(let i=1;i<=12;i++){const p=A+'/Cards/Card'+i;skin(p,'slot-empty',0);txt(p+'/Label',21,ink);}
iconButton(A+'/PreviousPage','icon-back');iconButton(A+'/NextPage','icon-back');b.patchComponent(A+'/NextPage/ThemeIcon',S,{FlipX:true});
skin(A+'/Cost','panel-row',0);txt(A+'/Cost',24,ink);b.patchComponent(A+'/Cost',T,{Padding:{left:70,right:8,top:0,bottom:0}});deco(A+'/Cost/ThemeTicket','icon-ticket',-188,0,62);
iconButton(W+'/CloseButton','icon-back');

b.patch(A+'/Surface/Well',{rect_size:[1840,788]});
for(const [n,x,w] of [['Parts',-735,270],['Preview',-240,660],['Options',495,750]])b.patch(A+'/Surface/'+n,{pos:[x,-6],rect_size:[w,740]});
parts.forEach((id,i)=>{b.patch(A+'/Part'+i,{pos:[-735,314-i*70],rect_size:[240,60]});b.patch(A+'/Part'+i+'/ThemeIcon',{pos:[-78,0]});});
for(const [n,x,w] of [['Current',-400,290],['After',-80,290],['AvatarPreview',-240,520],['RemoveLongcoat',-240,400],['Reset',-240,250],['Category',495,690],['Cards',495,690],['PreviousPage',230,56],['NextPage',760,56],['Page',495,380],['Cost',-570,600],['Cancel',278,300],['Save',683,300],['Shop',-100,248]]){
 const p=A+'/'+n;if(!b.find(p))continue;const t=b.getComponent(p,'MOD.Core.UITransformComponent');b.patch(p,{pos:[x,t.anchoredPosition.y],rect_size:[w,t.RectSize.y]});
}
for(let i=1;i<=12;i++){const p=A+'/Cards/Card'+i,t=b.getComponent(p,'MOD.Core.UITransformComponent');b.patch(p,{pos:[((i-1)%3-1)*227.5,t.anchoredPosition.y],rect_size:[210,t.RectSize.y]});}
for(const [n,x] of [['StatusText',-240],['Help',495]])if(b.find(A+'/'+n))b.patch(A+'/'+n,{pos:[x,-364],rect_size:[600,40]});
b.patch(A+'/Cost/ThemeTicket',{pos:[-245,0]});b.patchComponent(A+'/Cost',T,{Padding:{left:110,right:8,top:0,bottom:0}});b.patchComponent(A+'/Category',T,{HorizontalAlignment:2});
b.patch(A+'/Reset',{pos:[-240,-303]});b.patch(A+'/StatusText',{pos:[-240,-348]});b.patch(A+'/Help',{pos:[495,-348]});

require('./patch_appearance_touch_layout.cjs').applyAppearanceTouchLayout(b);
save('CharacterDetailUI');

// 15 — shop: shared tabs, pale cards and independent navy price chips.
load('ShopUI');standard(W);panel(W,'panel-window');panel(W+'/LargeScreenSurface','panel-window');
header(W+'/HeaderBar',1920,128);txt(W+'/HeaderBar/Title',44,white,true);
clear(W+'/TopBar');clear(W+'/BottomBar');panel(W+'/InnerFill');panel(W+'/FooterBackground','panel-row-ivory');
for(const n of ['TokenChip','CrystalChip'])skin(W+'/HeaderBar/'+n,'chip-navy',0);
for(const n of ['BalanceText','DimensionCrystalHudText'])txt(W+'/HeaderBar/'+n,28,white,true);
iconButton(W+'/CloseButton','icon-back');iconButton(W+'/DismissHomeButton','icon-home');
for(let i=1;i<=6;i++){const p=W+'/ProductCard'+i;skin(p,'panel-row',0);skin(p+'/IconFrame','slot-empty',0);txt(p+'/ProductName'+i,32,ink,true);txt(p+'/ProductDesc'+i,24,sub);skin(p+'/PriceBox'+i,'chip-navy',0);txt(p+'/PriceBox'+i+'/ProductPrice'+i,24,white,true);for(const n of ['DoubleBadge','LimitBadge'])skin(p+'/'+n+i,'button-accent',0);}
for(const n of ['Prev','Next']){const p=W+'/BottomBar/Pagination/'+n;btn(p,'button-square');skin(p+'/Arrow','icon-back',0);b.patchComponent(p+'/Arrow',S,{FlipX:n==='Next'});}
btn(W+'/BottomBar/Pagination/Item/Selected','button-accent');
save('ShopUI');

// 12 — transfer list keeps the live six-row capacity and all bid controls.
load('TransferMarketUI');standard(W);panel(W,'panel-window');panel(W+'/LargeScreenSurface','panel-window');
header(W+'/HeaderBar',1920,128);txt(W+'/Title',44,white,true);txt(W+'/BalanceText',28,white,true);skin(W+'/HeaderBar/MesoChip','home-ref-resource',0);
panel(W+'/FooterBackground','panel-row-ivory');skin(W+'/RosterBar','button-secondary',0);txt(W+'/ListPanel/Header',30,white,true);
panel(W+'/ListPanel');panel(W+'/DetailPanel');skin(W+'/ListPanel/ColumnBackground','button-secondary',0);
for(const e of b.listEntities().filter(e=>/\/ListPanel\/Column/.test(e.path)))txt(e.path,22,white,true);
for(let i=1;i<=8;i++)skin(W+'/ListPanel/ListingRow'+i,'panel-row',0);
skin(W+'/DetailPanel/PortraitFrame','slot-empty',0);skin(W+'/DetailPanel/BidAmountInput','panel-row',0);
btn(W+'/DetailPanel/BidButton','button-primary',26);btn(W+'/RefreshButton','button-secondary',28);
iconButton(W+'/CloseButton','icon-back');iconButton(W+'/DismissHomeButton','icon-home');
iconButton(W+'/ListPanel/PreviousButton','icon-back');iconButton(W+'/ListPanel/NextButton','icon-back');b.patchComponent(W+'/ListPanel/NextButton/ThemeIcon',S,{FlipX:true});
leaf(W+'/DetailPanel/ThemeLeaf',185,-25,44,.17);
save('TransferMarketUI');

// 14 — settings. Scope deliberately excludes the approved HOME tree.
load('HeadquartersUI');
const H='SettingsRoot/Window', C=H+'/Content';standard(H);panel(H,'panel-window');clear(C);
deco(C+'/ThemeHeader','home-ref-facility-header',0,338,1422,108);b.patch(C+'/ThemeHeader',{display_order:0});leaf(C+'/ThemeHeader/ThemeLeaf',-550,0,72);
txt(C+'/Title',44,white,true);b.patch(C+'/Title',{display_order:50});iconButton(C+'/BackButton','icon-close');b.patch(C+'/BackButton',{display_order:60});
b.patch(C+'/Body',{pos:[0,238],rect_size:[1240,70]});txt(C+'/Body',28,sub);
b.patch(C+'/LanguageLabel',{pos:[-345,146],rect_size:[580,64]});txt(C+'/LanguageLabel',30,ink,true);
b.patch(C+'/LanguageDropdown',{pos:[365,146],rect_size:[440,72]});btn(C+'/LanguageDropdown/Btn','button-secondary',28);
deco(C+'/ThemeAudioPanel','panel-content',0,-54,1250,280);b.patch(C+'/ThemeAudioPanel',{display_order:0});for(const e of b.listEntities().filter(e=>e.path.startsWith('/ui/HeadquartersUI/'+C+'/')&&!e.name.startsWith('Theme')))b.patch(e.path,{display_order:20});
for(const [n,id,y] of [['VolumeSlider','speaker',36],['BGMVolumeSlider','music',-50],['SFXVolumeSlider','sfx',-136]]){const p=C+'/'+n;b.patch(p,{pos:[0,y],rect_size:[1150,70]});b.patch(p+'/Label',{pos:[-340,0],rect_size:[270,54]});b.patch(p+'/Slider',{pos:[110,0],rect_size:[500,36]});b.patch(p+'/Text',{pos:[500,0]});deco(p+'/ThemeIcon','icon-'+id,-530,0,52);txt(p+'/Label',28,ink,true);txt(p+'/Text',26,ink,true);skin(p+'/Slider','bar-track',0);b.patchComponent(p+'/Slider','MOD.Core.SliderComponent',{FillRectColor:white,FillRectImageRUID:{DataId:r['bar-mint']},HandleColor:white,HandleImageRUID:{DataId:r['button-square']},HandleSize:{x:42,y:54},FillRectPadding:{left:4,right:4,top:9,bottom:9}});}
b.patch(C+'/ReducedMotionButton',{pos:[0,-260],rect_size:[900,76]});btn(C+'/ReducedMotionButton');deco(C+'/ReducedMotionButton/ThemeIcon','icon-motion',-390,0,50);
compact(C+'/ReducedMotionButton',900,76,26);
require('./patch_energy_quantity_touch.cjs').applyEnergyQuantityTouch(b);
save('HeadquartersUI');

// 10 + 13 — shared facility window, independent scout and clinic bodies.
load('FacilityManagementUI');standard(W);panel(W,'panel-window');panel(W+'/LargeScreenSurface','panel-window');header(W+'/LargeScreenHeader',1600,112);txt(W+'/Title',42,white,true);
iconButton(W+'/CloseButton','icon-back');iconButton(W+'/ContextHelpButton','icon-help');if(b.find(W+'/DismissHomeButton'))iconButton(W+'/DismissHomeButton','icon-home');deco(W+'/ThemeScoutHeader','home-ref-facility-header',0,368,1580,96);b.patch(W+'/ThemeScoutHeader',{enable:false,display_order:0});
const F=W+'/ScoutFocusPanel';panel(F);txt(F+'/WalletText',27,ink,true);txt(F+'/Info',25,sub);divider(F+'/ThemeDivider',0,123,1250);leaf(F+'/ThemeDivider/ThemeLeaf',580,6,32,.35);
for(let i=1;i<=3;i++){const p=F+'/Slot'+i;panel(p);skin(p+'/Title','button-secondary',0);b.patch(p+'/Title',{rect_size:[354,58],pos:[0,140]});txt(p+'/Title',28,white,true);b.patch(p+'/StatusText',{pos:[0,1],rect_size:[332,72]});txt(p+'/StatusText',24,ink);deco(p+'/ThemeSlotIcon',i===1?'home-ref-icon-explorer':'icon-lock',0,70,70);b.patch(p+'/ActionButton',{pos:[0,-68],rect_size:[314,68]});btn(p+'/ActionButton','button-primary',25);b.patch(p+'/InstantButton',{pos:[0,-140],rect_size:[314,56]});btn(p+'/InstantButton','button-secondary',23);}
btn(F+'/Upgrade','button-accent',25);btn(F+'/Preference');
const K=W+'/Clinic';panel(K);txt(K+'/Title',36,ink,true);deco(K+'/Title/ThemeIcon','home-ref-icon-facility',-250,0,64);txt(K+'/Info',25,sub);
for(let i=1;i<=5;i++){const p=K+'/Slot'+i;panel(p);skin(p+'/Title','button-secondary',0);txt(p+'/Title',28,white,true);b.patch(p+'/Title',{pos:[0,148],rect_size:[230,48]});b.patch(p+'/Info',{pos:[0,-1],rect_size:[228,102]});txt(p+'/Info',24,ink);divider(p+'/ThemeDivider',0,-43,224);btn(p+'/Action','button-primary',26);btn(p+'/Cancel','button-danger',24);}
for(let i=1;i<=5;i++){const p=K+'/Slot'+i+'/ThemeAvatar'; b.avatar(p,{pos:[0,79],rect_size:[120,110],preserve_avatar:1,raycast:false,enable:false});b.upsertComponent(p,'MOD.Core.CostumeManagerComponent',{Enable:true,UseCustomEquipOnly:true});}
btn(K+'/Upgrade','button-accent',27);
require('./patch_facility_action_touch.cjs').applyFacilityActionTouch(b);
save('FacilityManagementUI');

// 11 — daily rewards and reusable objective rows.
load('QuestAchievementUI');const Q='ScreenRoot/SafeArea/Window';standard(Q);panel(Q,'panel-window');
deco(Q+'/ThemeHeader','header-blue',0,344,1460,104);b.patch(Q+'/ThemeHeader',{display_order:0});for(const n of ['Title','QuestTab','AchievementTab','CloseButton'])b.patch(Q+'/'+n,{display_order:40});if(b.find(Q+'/ThemeHeader/ThemeLeaf'))b.remove(Q+'/ThemeHeader/ThemeLeaf');txt(Q+'/Title',38,white,true);
iconButton(Q+'/CloseButton','icon-close');panel(Q+'/DailyPanel');panel(Q+'/AchievementSummary');panel(Q+'/ObjectiveList');txt(Q+'/DailyPanel/Heading',29,ink,true);txt(Q+'/DailyPanel/Score',32,ink,true);
for(let i=1;i<=4;i++){const p=Q+'/DailyPanel/Milestone'+i;skin(p,'panel-row',0);skin(p+'/Reward','panel-row',0);txt(p+'/Reward',22,ink,true);b.patchComponent(p+'/Reward',T,{Padding:{left:38,right:0,top:0,bottom:0}});deco(p+'/Reward/ThemeCoin','icon-gold',-48,0,38);btn(p+'/Claim','button-primary',24);}
const O=Q+'/ObjectiveList/ItemTemplate';skin(O,'panel-row',0);deco(O+'/ThemeIcon','icon-mission',-468,0,62);
for(const [n,y,h] of [['Title',32,34],['Description',1,30],['Progress',-24,24],['Gauge',-44,10]])b.patch(O+'/'+n,{pos:[-180,y],rect_size:[448,h]});
txt(O+'/Title',28,ink,true);txt(O+'/Description',22,sub);txt(O+'/Progress',21,sub);bar(O+'/Gauge');skin(O+'/Reward','panel-row',0);txt(O+'/Reward',24,ink,true);btn(O+'/Claim','button-primary',25);btn(Q+'/ClaimAllButton','button-primary',28);
require('./lib/objective_progress_bar.cjs').applyObjectiveProgressBar(b);
save('QuestAchievementUI');

// 02 + 03 — dungeon choices and three-column squad cards.
load('ExpeditionDispatchUI');standard(W);panel(W,'panel-window');header(W+'/LargeScreenHeader',1640,112);txt(W+'/Title',42,white,true);clear(W+'/Content');panel(W+'/LargeScreenSurface','panel-window');txt(W+'/StepText',30,white,true);
iconButton(W+'/CloseButton','icon-back');if(b.find(W+'/DismissHomeButton'))iconButton(W+'/DismissHomeButton','icon-home');
const D=W+'/Content/DungeonStep';
for(const e of b.listEntities().filter(e=>e.path.startsWith('/ui/ExpeditionDispatchUI/'+D+'/')&&b.hasComponent(e.path,B)&&!e.path.includes('/DropPopup/'))){btn(e.path);if(/\/Dungeon\d+Button$/.test(e.path))leaf(e.path+'/ThemeLeaf',300,0,46,.24);}
for(let i=1;i<=5;i++){const p=D+'/Dungeon'+i+'Button';compact(p,710,82,26);if(b.find(p+'/SelectionMark'))b.setComponentEnabled(p+'/SelectionMark',S,false);}
panel(D+'/DungeonInfo');skin(D+'/DungeonInfo/Boss','slot-empty',0);txt(D+'/DungeonInfo/Title',30,ink,true);
for(let i=1;i<=12;i++)if(b.find(D+'/DungeonInfo/Monster'+i))skin(D+'/DungeonInfo/Monster'+i,'slot-empty',0);
const M=W+'/Content/MembersStep';panel(M);panel(M+'/Toolbar');panel(M+'/MemberScroll');panel(M+'/SquadAnalysis');
b.patchComponent(M+'/MemberScroll','script.RecycleScrollView',{CrossAxisItemCount:3});
const R=M+'/MemberScroll/ItemTemplate';skin(R,'button-secondary',0);b.patch(R,{rect_size:[296,200]});b.patch(R+'/Avatar',{anchor:'middle-center',pivot:[.5,.5],pos:[-63,10],rect_size:[144,144]});b.patch(R+'/NameLevelText',{anchor:'middle-center',pivot:[.5,.5],pos:[64,0],rect_size:[160,94]});txt(R+'/NameLevelText',24,white,true);skin(R+'/StateBadge','chip-navy',0);txt(R+'/StateBadge',18,white,true);
bar(M+'/SquadAnalysis/PowerBar');for(const e of b.listEntities().filter(e=>e.path.startsWith('/ui/ExpeditionDispatchUI/'+M+'/SquadAnalysis/')&&/\/Bar$/.test(e.path)))bar(e.path);
require('./patch_filter_and_grade_alignment.cjs').applyDungeonGradeRows(b);
require('./patch_dispatch_choice_touch.cjs').applyDispatchChoiceTouch(b);
save('ExpeditionDispatchUI');
console.log('Applied reference-screen theme: appearance, shop, settings, clinic, transfer, missions, scout, dungeon, squad.');
