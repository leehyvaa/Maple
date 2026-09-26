// Shared fixed-size overview / growth / record panel. Preserve existing UUIDs.
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '../../..');
const { UIBuilder } = require('./lib/project_ui_builder.cjs');
const catalog = JSON.parse(fs.readFileSync(path.join(root, 'Docs/Assets/HomeBlueSoftVolumeAssets.json'), 'utf8'));
const r = Object.fromEntries(catalog.assets.map(a => [a.id, a.ruid]));
const b = UIBuilder.read(path.join(root, 'ui/ExpeditionMaintenanceUI.ui'));
const W = 'ScreenRoot/Window', C = W+'/CharacterTab', G = W+'/GrowthTab', M = W+'/MemberChrome';
const A = C+'/AvatarPanel', D = C+'/DetailPanel', R = M+'/Record';
const S = 'MOD.Core.SpriteGUIRendererComponent', T = 'MOD.Core.TextGUIRendererComponent';
const white = {r:1,g:1,b:1,a:1}, navy = {r:.12,g:.22,b:.38,a:1};
function skin(p,id,type=1){if(b.find(p))b.patchComponent(p,S,{ImageRUID:{DataId:r[id]},Color:white,Type:type,PreserveSprite:0,Enable:true});}
function txt(p,size=26,color=navy){if(b.find(p)&&b.getComponent(p,T))b.patchComponent(p,T,{Font:'Maple',FontSize:size,FontColor:color,BestFit:false,FontStyle:1});}
function icon(p,id,x,y,size=42){b.sprite(p,{image_ruid:r[id],sprite_type:0,color:'#FFFFFF',pos:[x,y],rect_size:[size,size],raycast:false});b.patchComponent(p,S,{PreserveSprite:0});}
function button(p,id='button-secondary',size=27){skin(p,id,0);b.patchComponent(p,S,{Outline:false,DropShadow:false});txt(p,size,id==='button-accent'?navy:white);if(b.find(p+'/Label'))txt(p+'/Label',size,white);}
function label(p,text,x,y,w,h,size=26){b.text(p,text,{pos:[x,y],rect_size:[w,h],size,color:'#20385F',bold:true,raycast:false});txt(p,size);}
function panel(p,id,x,y,w,h){b.sprite(p,{image_ruid:r[id],sprite_type:1,color:'#FFFFFF',pos:[x,y],rect_size:[w,h],raycast:false});}

// One shared silhouette and an identical header/footer envelope on every tab.
for(const p of [C,G,M])b.patch(p,{pos:[0,0],rect_size:[1720,900]});
for(const p of [C+'/Surface',G+'/Surface',R+'/Surface'])skin(p,'panel-window');
for(const p of [C+'/Surface/Avatar',C+'/Surface/Stats',C+'/Surface/Equipment',G+'/Surface/Left',G+'/Surface/Right',R+'/Activity',R+'/Personality'])skin(p,'panel-content');
// Window title bar: shallow corner radius, vertical blue gradient and fine rim.
// Authored at the exact display ratio; Simple preserves its continuous shading.
if(b.find(M+'/Header/ThemeRect'))b.remove(M+'/Header/ThemeRect');
b.patchComponent(M+'/Header',S,{ImageRUID:{DataId:r['header-window-soft-blue']},Type:0,PreserveSprite:0,FillAmount:1,Color:white,Outline:false,DropShadow:false});
b.patch(M+'/Header',{pos:[0,388],rect_size:[1696,104]});
txt(M+'/Header/Title',32,white);
for(const name of ['Previous','Next','Close']){
 const p=M+'/Header/'+name;button(p,'button-square');
 b.patchComponent(p,T,{Enable:false});icon(p+'/ThemeIcon',name==='Close'?'icon-close':'icon-back',0,0,48);
 if(name==='Next')b.patchComponent(p+'/ThemeIcon',S,{FlipX:true});
}
for(let i=0;i<3;i++)button(M+'/Header/Tab'+i,i===0?'button-accent':'button-secondary',28);
b.patchComponent(M+'/Footer',S,{Color:{r:1,g:1,b:1,a:0}});
for(const [name,id,ico] of [['Promote','button-accent','icon-upgrade'],['Instructor','button-secondary','icon-scout'],['Retire','button-secondary','icon-retire'],['Release','button-danger','icon-trash']]){
 const p=M+'/Footer/'+name;button(p,id,30);icon(p+'/ThemeIcon',ico,-116,0,48);
 b.patchComponent(p,T,{Padding:{left:40,right:0,top:0,bottom:0}});
}

// Overview: same portrait / radar / equipment columns with readable blue surfaces.
button(A+'/Personality','button-secondary',25);
for(const p of ['Loyalty','Instructor'])txt(A+'/'+p,25);
skin(A+'/LoyaltyBar','panel-row',0);skin(A+'/LoyaltyBar/Fill','bar-mint',0);
button(A+'/CharacterRecordButton');
txt(A+'/EquipmentHeading',29);txt(A+'/SkillHeading',25);txt(D+'/StatHeading',29);
for(const p of ['EquipmentWEAPON','EquipmentARMOR','EquipmentACCESSORY']){
 skin(A+'/'+p,'slot-empty',0);txt(A+'/'+p+'/SlotLabel',23);txt(A+'/'+p+'/Plus',50);
}
skin(A+'/SkillBoxContainer/SkillBoxTemplate','slot-dark',0);
txt(A+'/SelectedSkill',25);
button(A+'/MasteryOpenButton');button(A+'/SkillLoadoutButton','button-success');
b.patch(A+'/MasteryOpenButton',{pos:[342,-262],rect_size:[286,78]});
b.patch(A+'/SkillLoadoutButton',{pos:[660,-262],rect_size:[286,78]});
icon(A+'/MasteryOpenButton/ThemeIcon','icon-skill',-104,0,46);
icon(A+'/SkillLoadoutButton/ThemeIcon','icon-settings',-104,0,44);
for(const p of ['MasteryOpenButton','SkillLoadoutButton'])b.patchComponent(A+'/'+p,T,{Padding:{left:42,right:0,top:0,bottom:0}});
for(let i=1;i<=6;i++)txt(D+'/Radar/Axis'+i,24);
txt(D+'/Radar/ScaleLabel',17);
// Screen-space sprite primitives avoid the native Line/Polygon GUI renderers'
// missing geometry in this layered modal. All values still come from the DTO.
const radar=D+'/Radar';
function primitive(p,x,y,w,h,color,rotation=0){
 b.sprite(p,{image_ruid:'c26a3cc43a2347979a54ad4d35292271',sprite_type:0,color,pos:[x,y],rect_size:[w,h],raycast:false});
 b.patchComponent(p,'MOD.Core.UITransformComponent',{ZRotation:rotation,Rotation:{x:0,y:0,z:rotation}});
}
for(let ring=1;ring<=4;ring++)for(let i=0;i<6;i++){
 const rad=110*ring/4,a=Math.PI/2+i*Math.PI/3,z=a+Math.PI/3;
 const x1=Math.cos(a)*rad,y1=Math.sin(a)*rad,x2=Math.cos(z)*rad,y2=Math.sin(z)*rad;
 primitive(radar+'/ThemeGrid'+ring+'_'+i,(x1+x2)/2,(y1+y2)/2,rad,1.5,'#BCD7EF',Math.atan2(y2-y1,x2-x1)*180/Math.PI);
}
for(let i=0;i<6;i++){
 const a=Math.PI/2+i*Math.PI/3;
 primitive(radar+'/ThemeSpoke'+i,Math.cos(a)*55,Math.sin(a)*55,110,1,'#D0E3F2',a*180/Math.PI);
 primitive(radar+'/ThemeEdge'+i,0,0,1,2,'#5FAFAE');
}
for(let i=0;i<110;i++)for(const prefix of ['ThemeFill','ThemeFillAlt'])primitive(radar+'/'+prefix+i,0,-109+i*2,1,2,'#AED6D2');
for(const name of ['ValueFill','ValueOutline',...Array.from({length:4},(_,i)=>'Ring'+(i+1)),...Array.from({length:6},(_,i)=>'Spoke'+i)])b.patch(radar+'/'+name,{enable:false});
for(let i=1;i<=10;i++){
 const p=D+'/DetailedStats/Row'+i;skin(p,'panel-row',0);txt(p+'/Label',20);txt(p+'/Value',22);
 b.patch(p+'/Value',{pos:[82,0],rect_size:[64,40]});
}

// Growth: presets and custom priorities keep existing handlers and state machine.
for(const p of ['Title','GrowthText','ProbabilityText'])txt(G+'/PolicyPanel/'+p,p==='Title'?30:23);
b.patch(G+'/PolicyPanel/ProbabilityText',{pos:[-308,-212],rect_size:[992,44]});
const presets=['Balanced','Offense','Survival','Exploration','Farming'];
const icons=['icon-alliance','icon-swords','icon-clinic','icon-expedition','icon-herb'];
presets.forEach((name,i)=>{const p=G+'/PolicyPanel/PresetPanel/'+name+'PolicyButton';button(p,'button-secondary',25);icon(p+'/ThemeIcon',icons[i],-58,0,36);b.patchComponent(p,T,{Padding:{left:32,right:0,top:0,bottom:0}});});
const statIcons=['icon-strength','icon-dexterity','icon-skill','icon-vitality','icon-perception','icon-luck'];
for(let i=0;i<6;i++){
 const p=G+'/Probability'+i;skin(p,'panel-row',0);
 b.patch(p,{pos:[i%2===0?-564:-60,66-Math.floor(i/2)*100],rect_size:[480,88]});
 b.patch(p+'/Label',{anchor:'middle-center',pivot:[.5,.5],pos:[35,15],rect_size:[378,40]});txt(p+'/Label',25);
 b.patchComponent(p+'/Label',T,{HorizontalAlignment:1,VerticalAlignment:512});
 icon(p+'/ThemeIcon',statIcons[i],-200,7,42);
 b.patch(p+'/Fill',{anchor:'bottom-left',pivot:[0,0],pos:[64,13],rect_size:[390,12]});skin(p+'/Fill','bar-mint',0);
 for(const kind of ['Primary','Secondary'])button(G+'/'+kind+i,'button-secondary',25);
}
for(const p of ['PrimaryHeading','SecondaryHeading'])txt(G+'/'+p,27);
for(const p of ['GrowthPolicyButton','CustomSaveButton','CustomBackButton','InheritanceBoosterButton'])button(G+'/'+p,p==='CustomSaveButton'?'button-success':'button-secondary',25);
icon(G+'/CustomSaveButton/ThemeIcon','icon-settings',-126,0,38);
b.patchComponent(G+'/CustomSaveButton',T,{Padding:{left:42,right:0,top:0,bottom:0}});
b.patch(G+'/GrowthPolicyButton',{pos:[532,-266],rect_size:[544,64]});
b.patch(G+'/PrimaryHeading',{pos:[532,265]});
b.patch(G+'/SecondaryHeading',{pos:[532,0]});
for(let i=0;i<6;i++){
 b.patch(G+'/Primary'+i,{pos:[i%2===0?392:672,204-Math.floor(i/2)*64],rect_size:[264,56]});
 b.patch(G+'/Secondary'+i,{pos:[i%2===0?392:672,-54-Math.floor(i/2)*58],rect_size:[264,50]});
}
icon(G+'/GrowthPolicyButton/ThemeIcon','icon-settings',-202,0,42);

// Record: five data rows reuse the career presenter's localized lines.
for(const p of ['Active','Retired'])button(R+'/Activity/'+p,'button-secondary',25);
b.patch(R+'/Activity/Detail',{enabled:false});
label(R+'/Activity/ThemeHeading','활동 기록',0,188,736,40,28);
const recordIcons=['icon-expedition','icon-boss','icon-herb','icon-upgrade','icon-alliance'];
for(let i=0;i<5;i++){
 const p=R+'/Activity/ThemeRow'+i;
 panel(p,'panel-row',0,124-i*77,744,65);
 icon(p+'/ThemeIcon',recordIcons[i],-332,0,42);
 label(p+'/Label','',32,0,630,54,25);
 b.patchComponent(p+'/Label',T,{HorizontalAlignment:1,VerticalAlignment:512});
}
txt(R+'/Activity/Status',22);
button(R+'/Personality/Rename');skin(R+'/Personality/RenameInput','panel-row',0);
txt(R+'/Personality/Title',30);txt(R+'/Personality/Description',26);txt(R+'/Personality/Effects',25);
txt(R+'/Personality/RenameTitle',27);txt(R+'/Personality/RenameRule',22);
panel(R+'/Personality/EffectSurface','panel-content',0,18,784,168);
b.patch(R+'/Personality/EffectSurface',{display_order:1});
b.patch(R+'/Personality/Effects',{display_order:20});
b.patch(R+'/Personality/Effects',{pos:[0,18],rect_size:[728,136]});
icon(R+'/Personality/ThemeTraitIcon','icon-skill',-352,264,46);
b.patch(R+'/Personality/Title',{pos:[32,264],rect_size:[700,52]});
icon(R+'/Personality/ThemePencil','icon-pencil',-354,-104,40);
b.patch(R+'/Personality/RenameTitle',{pos:[32,-104],rect_size:[700,36]});
icon(R+'/Activity/ThemeStatusIcon','icon-info',-352,-268,30);
b.patch(R+'/Activity/Status',{pos:[24,-268],rect_size:[680,44]});
require('./patch_maintenance_skill_icons.cjs').applyMaintenanceSkillIcons(b);
b.write(path.join(root,'ui/ExpeditionMaintenanceUI.ui'));
console.log('Member detail blue theme authored; shared envelope 1720 x 900.');
