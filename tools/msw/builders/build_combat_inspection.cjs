// Additive, repeatable overlay authoring. Runtime has no JSON authoring path.
const path = require('node:path');
const {UIBuilder} = require('./lib/project_ui_builder.cjs');
const root = path.resolve(__dirname, '../../..');
const file = path.join(root, 'ui/ExpeditionPresentationUI.ui');
const b = UIBuilder.read(file);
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
  b.text(p+'/Count','',{anchor:'bottom-right',pivot:[1,0],pos:[-1,0],rect_size:[size-2,18],size:16,bold:true,color:'#FFFFFF',outline:true,alignment:8,raycast:false});
}
b.empty(overlay,{anchor:'stretch',enable:false});
for (const name of ['Boss','Selected']) {
  const p = overlay + '/' + name;
  b.sprite(p,{anchor:name==='Boss'?'top-left':'top-right',pivot:name==='Boss'?[0,1]:[1,1],pos:name==='Boss'?[12,-176]:[-12,-176],rect_size:[324,490],image_ruid:skin,sprite_type:1,color:'#FFFFFF',raycast:true,enable:false});
  text(p+'/Title',name==='Boss'?'보스':'전투 상세',16,12,220,24,22);
  b.button(p+'/Action',name==='Boss'?'다음':'닫기',{anchor:'top-right',pos:[-10,-10],rect_size:[66,30],font_size:18});
  b.mask(p+'/Portrait',{anchor:'top-left',pivot:[0,1],pos:[16,-50],rect_size:[88,96]});
  b.sprite(p+'/Portrait/Monster',{anchor:'middle-center',pivot:[.5,.5],pos:[0,0],rect_size:[84,92],sprite_type:0,color:'#FFFFFF',raycast:false});
  b.patchComponent(p+'/Portrait/Monster','MOD.Core.SpriteGUIRendererComponent',{PreserveSprite:1});
  b.avatar(p+'/Portrait/Avatar',{anchor:'middle-center',pos:[0,-10],rect_size:[86,116],raycast:false,preserve_avatar:0,play_rate:0});
  b.addComponent(p+'/Portrait/Avatar','MOD.Core.CostumeManagerComponent');
  text(p+'/Name','',116,50,192,48,22);
  text(p+'/Vitals','',116,102,192,46,18);
  text(p+'/Stats','',16,164,292,146,18);
  text(p+'/EffectsLabel','적용 효과',16,318,180,24,20);
  b.button(p+'/StatsNext','다른 스탯',{anchor:'top-right',pivot:[1,1],pos:[-16,-317],rect_size:[96,25],font_size:16});
  for(let i=1;i<=12;i++) slot(p+'/Slot'+i,21+(i-1)%6*48,350+Math.floor((i-1)/6)*48,42);
  b.button(p+'/Page','효과 더 보기',{anchor:'bottom-center',pivot:[.5,0],pos:[0,12],rect_size:[292,26],font_size:17});
}
b.sprite(overlay+'/Tooltip',{anchor:'bottom-center',pos:[0,22],rect_size:[520,270],image_ruid:skin,sprite_type:1,color:'#FFFFFF',raycast:false,enable:false});
text(overlay+'/Tooltip/Title','',18,14,484,30,23);
text(overlay+'/Tooltip/Body','',18,50,484,205,18);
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
for(const prefix of ['Party','Monster']) {
  const strip=board+'/GridSurface/'+prefix+'HPTemplate/InspectionStrip';
  b.empty(strip,{anchor:'middle-center',pivot:[.5,0],pos:[0,112],rect_size:[143,27],enable:false});
  for(let j=1;j<=5;j++)slot(strip+'/Slot'+j,(j-1)*29,0,27);
}
for(const prefix of ['EnemySlime','RivalAvatar']) {
  const actor=board+'/GridSurface/'+prefix+'Template';
  b.panel(actor+'/InspectTarget',{anchor:'stretch',color:'#FFFFFF',alpha:0,raycast:true});
  b.addComponent(actor+'/InspectTarget','MOD.Core.UITouchReceiveComponent');
}
b.write(file,{lint:true,strict:true,lint_verbose:true});
console.log('Combat inspection panels and cloneable actor/HP templates authored.');
