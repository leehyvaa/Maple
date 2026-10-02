// Additive, repeatable overlay authoring. Runtime has no JSON authoring path.
const path = require('node:path');
const {UIBuilder} = require('./lib/project_ui_builder.cjs');
const root = path.resolve(__dirname, '../../..');
const file = path.join(root, 'ui/ExpeditionPresentationUI.ui');
const b = UIBuilder.read(file);
const {cooldown,stackBadge}=require('./lib/skill_icon_ui.cjs');
const {authorInfoTooltip}=require('./lib/monster_info_tooltip_layout.cjs');
const board = 'SafeArea/NodeScreen/BattlePanel/PlacementBoardRoot/BoardFrame';
const overlay = board + '/Inspection';
const assets = require(path.join(root, 'Docs/Assets/HomeBlueSoftVolumeAssets.json'));
const skin = assets.assets.find(a => a.id === 'panel-window').ruid;
const { readCsv } = require('./dataset_generation_support.cjs');
const statusIcon = readCsv(path.join(root, 'RootDesk/MyDesk/Data/Catalogs/PresentationAssetData.csv'))
  .rows.find(row => row.assetKey === 'STATUS.DEFAULT.ICON').ruid;
function text(p, value, x, y, w, h, size = 20) {
  b.text(p, value, {anchor:'top-left',pivot:[0,1],pos:[x,-y],rect_size:[w,h],size,color:'#183454',alignment:0,raycast:false});
  b.patchComponent(p,'MOD.Core.TextGUIRendererComponent',{Font:'Maple'});
}
function slot(p, x, y, size) {
  b.panel(p,{anchor:'top-left',pivot:[0,1],pos:[x,-y],rect_size:[size,size],color:'#526880',raycast:true,enable:false});
  b.addComponent(p,'MOD.Core.UITouchReceiveComponent');
  b.sprite(p+'/Icon',{anchor:'middle-center',pivot:[.5,.5],pos:[0,0],rect_size:[size-4,size-4],image_ruid:statusIcon,sprite_type:0,color:'#FFFFFF',raycast:false});
  // Square skill sprites have an authored corner pivot; use the UI rect, not the source pivot.
  b.patchComponent(p+'/Icon','MOD.Core.SpriteGUIRendererComponent',{PreserveSprite:0,LocalPosition:{x:0,y:0}});
  stackBadge(b,p,size);
}
// Match the board's fixed reference rect; a stretch-only empty can retain its 100px authoring rect in Maker.
const boardSize=b.getComponent(board,'MOD.Core.UITransformComponent').RectSize;
b.empty(overlay,{anchor:'middle-center',pivot:[.5,.5],pos:[0,0],rect_size:[boardSize.x,boardSize.y],enable:false});
for (const name of ['Boss','Selected']) {
 const p=overlay+'/'+name;
 b.sprite(p,{anchor:'top-right',pivot:[1,1],pos:[-12,-176],rect_size:[480,740],image_ruid:skin,sprite_type:1,color:'#FFFFFF',raycast:true,enable:false});
 text(p+'/Title',name==='Boss'?'보스 상세':'전투 상세',16,12,300,30,26);
 b.button(p+'/Action',name==='Boss'?'다음':'닫기',{anchor:'top-right',pos:[-12,-10],rect_size:[76,34],font_size:22});
 b.mask(p+'/Portrait',{anchor:'top-left',pivot:[0,1],pos:[16,-50],rect_size:[88,96]});
 b.sprite(p+'/Portrait/Monster',{rect_size:[84,92],sprite_type:0,color:'#FFFFFF',raycast:false});
 b.patchComponent(p+'/Portrait/Monster','MOD.Core.SpriteGUIRendererComponent',{PreserveSprite:1});
 b.avatar(p+'/Portrait/Avatar',{pos:[0,-10],rect_size:[86,116],raycast:false,preserve_avatar:0,play_rate:0});
 b.addComponent(p+'/Portrait/Avatar','MOD.Core.CostumeManagerComponent');
 text(p+'/Name','',116,50,308,48,26);text(p+'/Vitals','',116,100,308,52,23);
 text(p+'/Stats','',16,155,286,27,20);
 b.button(p+'/StatsNext','다른 스탯',{anchor:'top-right',pos:[-16,-153],rect_size:[112,32],font_size:20});
 for(let i=1;i<=10;i++) {
  const row=p+'/StatRow'+i;const x=16+(i-1)%2*228,y=190+Math.floor((i-1)/2)*52;
  b.sprite(row,{anchor:'top-left',pos:[x,-y],rect_size:[220,48],image_ruid:assets.assets.find(a=>a.id==='panel-row').ruid,sprite_type:0,color:'#FFFFFF',raycast:false});
  text(row+'/Label','',8,2,204,22,20);text(row+'/Value','',8,25,204,22,22);
 }
 text(p+'/SkillsLabel','보유 스킬',16,459,280,28,23);
 for(let i=1;i<=6;i++){slot(p+'/Skill'+i,29+(i-1)*74,494,52);cooldown(b,p+'/Skill'+i,48);}
 text(p+'/EffectsLabel','적용 효과',16,555,280,28,23);
 for(let i=1;i<=12;i++)slot(p+'/Slot'+i,33+(i-1)%6*74,591+Math.floor((i-1)/6)*50,44);
 b.button(p+'/Page','효과 더 보기',{anchor:'bottom-center',pivot:[.5,0],pos:[0,12],rect_size:[448,30],font_size:20});
}
if(b.find(overlay+'/Tooltip/Body'))b.remove(overlay+'/Tooltip/Body');
authorInfoTooltip(b,overlay+'/Tooltip');
// Battle allies own a fixed upper-left skill HUD instead of actor-following icons.
const partyHud=overlay+'/PartySkills';
b.sprite(partyHud,{anchor:'top-left',pivot:[0,1],pos:[12,-176],rect_size:[480,560],image_ruid:skin,sprite_type:1,color:'#FFFFFF',raycast:true,enable:false});
text(partyHud+'/Title','스킬',16,20,300,40,28);
b.button(partyHud+'/NextPage','1 / 1 >',{anchor:'top-right',pivot:[1,1],pos:[-12,-8],rect_size:[88,88],font_size:22,enable:false});
for(let i=1;i<=3;i++) {
 const row=partyHud+'/Member'+i;
 b.sprite(row,{anchor:'top-left',pivot:[0,1],pos:[12,-(100+(i-1)*152)],rect_size:[456,144],image_ruid:assets.assets.find(a=>a.id==='panel-row').ruid,sprite_type:0,color:'#FFFFFF',raycast:false,enable:false});
 text(row+'/Name','',12,4,432,30,24);
 for(let j=1;j<=6;j++){
  const skill=row+'/Skill'+j;
  slot(skill,12+(j-1)*72,40,64);cooldown(b,skill,60);
  // Equipped skills have cooldowns; stacks belong to the separate applied-effect row.
  b.remove(skill+'/CountBackground');b.remove(skill+'/Count');
 }
 text(row+'/Missing','',12,40,432,64,22);
 b.empty(row+'/Effects',{anchor:'top-left',pivot:[0,1],pos:[12,-108],rect_size:[186,36],enable:false});
 for(let j=1;j<=5;j++)slot(row+'/Effects/Slot'+j,(j-1)*38,0,36);
}
// Runtime clones inherit their input receiver and overhead strip from these templates.
// Remove children left by pre-template branch merges, whose numbered parents no longer exist.
for(let i=1;i<=5;i++) {
  for(const prefix of ['EnemySlime','RivalAvatar']) {
    const old=board+'/GridSurface/'+prefix+i+'/InspectTarget';
    if(b.find(old)) b.remove(old);
  }
  const old=board+'/GridSurface/MonsterHP'+i+'/InspectionStrip';
  if(b.find(old)) b.remove(old);
}
const partyStrip=board+'/GridSurface/PartyHPTemplate/InspectionStrip';
if(b.find(partyStrip))b.remove(partyStrip);
for(const prefix of ['Monster']) {
  const strip=board+'/GridSurface/'+prefix+'HPTemplate/InspectionStrip';
  b.empty(strip,{anchor:'middle-center',pivot:[.5,0],pos:[0,112],rect_size:[186,36],enable:false});
  for(let j=1;j<=5;j++)slot(strip+'/Slot'+j,(j-1)*38,0,36);
}
for(const prefix of ['EnemySlime','RivalAvatar']) {
  const actor=board+'/GridSurface/'+prefix+'Template';
  b.panel(actor+'/InspectTarget',{anchor:'stretch',color:'#FFFFFF',alpha:0,raycast:true});
  b.addComponent(actor+'/InspectTarget','MOD.Core.UITouchReceiveComponent');
}
require('./lib/combat_inspection_direction.cjs').applyInspectionDirections(b);
b.write(file,{lint:true,strict:true,lint_verbose:true});
console.log('Combat inspection panels and cloneable actor/HP templates authored.');
