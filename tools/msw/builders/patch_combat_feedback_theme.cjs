// Align the existing combat, reward and report controls with the registered blue theme.
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '../../..');
const { UIBuilder } = require('./lib/project_ui_builder.cjs');
const assets = JSON.parse(fs.readFileSync(path.join(root,'Docs/Assets/HomeBlueSoftVolumeAssets.json'),'utf8'));
const r = Object.fromEntries(assets.assets.map(a => [a.id,a.ruid]));
const S='MOD.Core.SpriteGUIRendererComponent', T='MOD.Core.TextGUIRendererComponent', B='MOD.Core.ButtonComponent';
const white={r:1,g:1,b:1,a:1}, ink={r:.12,g:.20,b:.35,a:1}, sub={r:.28,g:.38,b:.52,a:1};
function skin(b,p,id,type=1) {
  if(!r[id]) throw Error('Unknown skin '+id);
  if(!b.hasComponent(p,S)) b.addComponent(p,S);
  b.patchComponent(p,S,{ImageRUID:{DataId:r[id]},Color:white,Type:type,PreserveSprite:0,Outline:false,DropShadow:false});
}
function text(b,p,size,color=ink,bold=false) {
  const current=b.getComponent(p,T);
  b.patchComponent(p,T,{Font:'Maple',FontSize:size,MaxSize:size,MinSize:Math.min(current.MinSize||size,size),FontColor:color,FontStyle:bold?1:0,OutlineWidth:0,Underlay:false});
}
function button(b,p,id='button-secondary') {
  skin(b,p,id,0);
  text(b,p,28,white,true);
  const c=b.getComponent(p,B);
  b.patchComponent(p,B,{Transition:1,Colors:{...c.Colors,NormalColor:white,SelectedColor:white,
    HighlightedColor:{r:.96,g:.98,b:1,a:1},PressedColor:{r:.78,g:.84,b:.94,a:1},DisabledColor:{r:.70,g:.73,b:.79,a:.75}}});
}
function save(b,name) { b.write(path.join(root,'ui',name+'.ui')); }
let b=UIBuilder.read(path.join(root,'ui/ExpeditionPresentationUI.ui'));
const board='SafeArea/NodeScreen/BattlePanel/PlacementBoardRoot/BoardFrame';
for(const e of b.listEntities().filter(e=>e.path.includes('/BoardFrame/'))) {
  if(b.hasComponent(e.path,T)) b.patchComponent(e.path,T,{Font:'Maple'});
}
skin(b,board,'panel-window');
text(b,board+'/Title',42,ink,true); text(b,board+'/Guide',26,sub);
button(b,board+'/StartBattleButton','button-primary');
for(let i=1;i<=5;i++) for(const team of ['Party','Monster']) {
  const hp=board+'/GridSurface/'+team+'HP'+i;
  text(b,hp,18,white,true);
  b.patchComponent(hp,T,{OutlineWidth:.16,OutlineColor:{r:.04,g:.08,b:.14,a:1}});
  b.patchComponent(board+'/GridSurface/'+team+'Cue'+i,T,{FontSize:24});
}
save(b,'ExpeditionPresentationUI');
for(const name of ['RewardSummaryUI','CombatReportUI']) {
  b=UIBuilder.read(path.join(root,'ui',name+'.ui'));
  const w=name==='RewardSummaryUI'?'ScreenRoot/Window':'ScreenRoot/SafeArea/Window';
  for(const e of b.listEntities().filter(e=>e.path.includes('/Window/'))) {
    const t=b.getComponent(e.path,T);
    if(t) text(b,e.path,t.FontSize,ink,t.FontStyle===1);
    if(b.hasComponent(e.path,B)) button(b,e.path);
  }
  skin(b,w,'panel-window'); text(b,w+'/Title',42,ink,true);
  if(name==='RewardSummaryUI') {
    button(b,w+'/ConfirmButton','button-primary');
    text(b,w+'/Subtitle',22,sub); text(b,w+'/EmptyText',26,sub);
    text(b,w+'/SettlementBreakdown',22,sub);
    skin(b,w+'/SettlementMesoPanel','panel-content');
    text(b,w+'/SettlementMesoPanel/Amount',34,{r:.08,g:.42,b:.28,a:1},true);
    skin(b,w+'/ScrollViewport/Content/ItemTemplate','panel-row');
    text(b,w+'/ScrollViewport/Content/ItemTemplate/Label',26);
    text(b,w+'/ScrollViewport/Content/ItemTemplate/Quantity',28,ink,true);
  } else {
    text(b,w+'/SummaryText',26,ink,true); text(b,w+'/BossText',22,sub);
    skin(b,w+'/MemberList/ItemTemplate','panel-row');
    const row=w+'/MemberList/ItemTemplate';
    text(b,row+'/Name',18,ink,true);
    for(const n of ['DamageLabel','TakenLabel','SupportLabel']) text(b,row+'/'+n,19,sub);
    for(const n of ['DamageValue','TakenValue','SupportValue']) text(b,row+'/'+n,20,ink,true);
  }
  save(b,name);
}
