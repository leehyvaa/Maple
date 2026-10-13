// Exploration challenge presentation. Called by the canonical exploration builder,
// or directly to patch only this subtree while preserving every bound entity UUID.
const { UIBuilder } = require('./lib/project_ui_builder.cjs');
const BASE = 'ScreenRoot/ActivityRoot/MiniGamePopup';
const SKIN = '2860136c06ab075439721c027de365af';
const GAUGE = 'f0911af597259044aa624a11332c0595';
const C = { ink:'#111D24', deep:'#091219', plate:'#203139', line:'#415258', gold:'#C7A267', cream:'#F7E7C5', muted:'#AEBEC0', teal:'#71DDCC', cyan:'#87DAF6', warning:'#FFB66B', danger:'#EF806F' };

function patchMiningBackdrop(b) {
  // Mining's authored default exposes ActivityRoot/Forest. Runtime restores the window for other games.
  const sprite = b.getComponent(BASE, 'MOD.Core.SpriteGUIRendererComponent');
  b.patchComponent(BASE, 'MOD.Core.SpriteGUIRendererComponent', { Color: { ...sprite.Color, a: 0 } });
  for (const name of ['GameWell','WellEdge','OuterFrame','InnerFrame','Rivet1','Rivet2','Rivet3','Rivet4'])
    b.patch(`${BASE}/${name}`, { enable: false });
  return b;
}

function patchMinigames(b) {
  const p = name => name ? `${BASE}/${name}` : BASE;
  function layer(path, order) { b.patch(path, {display_order:order}); }
  function box(name, pos, size, color, order=0, extra={}) {
    const path=p(name);
    b.panel(path,{anchor:'middle-center',pivot:[.5,.5],pos,rect_size:size,image_ruid:SKIN,color,alpha:1,raycast:false,...extra});
    layer(path,order);
  }
  function label(name, value, pos, size, fontSize=24, color=C.cream, extra={}) {
    const path=p(name);
    b.text(path,value,{anchor:'middle-center',pivot:[.5,.5],pos,rect_size:size,size:fontSize,color,bold:false,bestfit:true,min_size:fontSize-2,overflow:1,...extra});
    b.patchComponent(path,'MOD.Core.TextGUIRendererComponent',{Font:'Maple',Overflow:1,Underlay:true,UnderlayColor:{r:0,g:0,b:0,a:.3},UnderlayOffsetY:-1});
    layer(path,90);
  }
  function line(name, pts, color=C.gold, width=2, order=10, extra={}) {
    const path=p(name);
    b.line(path,{pos:[0,0],rect_size:[940,420],points:pts.map(pos=>({pos,color,width})),is_flexible:false,is_smooth:true,...extra});
    layer(path,order);
  }
  function poly(name, points, color, order=10, extra={}) {
    const path=p(name);
    let vertices=points.map(point=>[...point]);
    if(vertices.length>3 && Math.hypot(vertices[0][0]-vertices.at(-1)[0],vertices[0][1]-vertices.at(-1)[1])<.001) vertices.pop();
    const area=vertices.reduce((sum,a,i)=>{const n=vertices[(i+1)%vertices.length];return sum+a[0]*n[1]-n[0]*a[1];},0);
    if(area<0) vertices.reverse();
    b.polygon(path,{pos:[0,0],rect_size:[220,220],points:vertices,color,...extra});
    layer(path,order);
  }
  const circle=(radius,n=72,start=0,end=360)=>Array.from({length:n+1},(_,i)=>{const a=(start+(end-start)*i/n)*Math.PI/180;return [Math.sin(a)*radius,Math.cos(a)*radius];});
  function ring(name,r,color,width=2,order=10,extra={}) { line(name,circle(r),color,width,order,extra); }
  function diamond(name,x,y,r,color,order=10) { poly(name,[[0,r],[-r,0],[0,-r],[r,0]],color,order,{pos:[x,y],rect_size:[r*2,r*2]}); }
  function rivet(name,x,y) {
    poly(name,circle(5,12),C.gold,5,{pos:[x,y],rect_size:[12,12]});
    line(`${name}/Slot`,[[-2,-1],[2,1]],C.deep,1,6,{rect_size:[12,12]});
  }

  box('',[0,0],[1100,820],C.ink,4000,{enable:false,raycast:true});
  b.upsertComponent(BASE,'MOD.Core.UITouchReceiveComponent',{'@type':'MOD.Core.UITouchReceiveComponent',Enable:true});
  line('OuterFrame',[[-534,-394],[-534,394],[534,394],[534,-394],[-534,-394]],C.gold,3,1,{rect_size:[1100,820]});
  line('InnerFrame',[[-521,-381],[-521,381],[521,381],[521,-381],[-521,-381]],'#52605E',1,2,{rect_size:[1100,820]});
  for (const [i,[x,y]] of [[-521,381],[521,381],[-521,-381],[521,-381]].entries()) rivet(`Rivet${i+1}`,x,y);
  box('HeaderPlate',[0,308],[1022,143],C.plate,3);
  label('Eyebrow','탐험 기술',[0,367],[340,30],20,C.gold,{bold:true});
  label('GameTitle','봉인 해제',[0,321],[880,62],43,C.cream,{bold:true});
  label('Instruction','빛나는 구간에 맞춰 타이밍을 누르세요.',[0,259],[940,52],25,C.muted);
  line('HeaderRule',[[-462,227],[-25,227]],C.line,1,4,{rect_size:[1000,820]});
  line('HeaderRuleRight',[[25,227],[462,227]],C.line,1,4,{rect_size:[1000,820]});
  diamond('HeaderGem',0,227,6,C.gold,5);
  box('GameWell',[0,8],[998,414],C.deep,4);
  line('WellEdge',[[-488,-189],[-488,205],[488,205],[488,-189]],'#2E4148',1,5,{rect_size:[1000,820]});
  label('FeedbackText','',[0,-216],[900,44],30,C.teal,{bold:true});
  label('RoundText','준비',[0,-253],[560,32],23,C.cream,{bold:true});
  b.empty(p('Steps'),{pos:[374,-253],rect_size:[144,14]});layer(p('Steps'),80);
  for(let i=1;i<=5;i++) box(`Steps/Step${i}`,[-52+(i-1)*26,0],[13,9],'#4E6266',1);
  box('ProgressTrack',[0,-283],[680,12],'#334348',5);
  b.sprite(p('ProgressTrack/Fill'),{anchor:'middle-left',pivot:[0,.5],pos:[0,0],rect_size:[1,12],image_ruid:GAUGE,color:C.teal,alpha:1,raycast:false});
  layer(p('ProgressTrack/Fill'),6);
  label('ScoreText','',[-385,-340],[250,68],26,C.gold,{alignment:3,bold:true});
  label('InputHint','SPACE / 터치',[375,-340],[236,48],22,C.muted);
  const action=p('ActionButton');
  b.button(action,'타이밍 맞추기',{anchor:'middle-center',pivot:[.5,.5],pos:[0,-342],rect_size:[340,96],image_ruid:SKIN,bg_color:'#CBA76B',color:'#17242A',font_size:29});
  b.patchComponent(action,'MOD.Core.TextGUIRendererComponent',{Font:'Maple',FontStyle:1,BestFit:true,MinSize:24,Overflow:1});
  b.patchComponent(action,'MOD.Core.ButtonComponent',{KeyCode:0,Selectable:false});
  layer(action,100);
  line('ActionButton/TopShine',[[-143,36],[143,36]],'#F4D6A0',2,2,{rect_size:[340,96]});

  for (const name of ['LockPanel','MiningPanel','SpikePanel','ArrowPanel']) {
    b.empty(p(name),{anchor:'middle-center',pivot:[.5,.5],pos:[0,-5],rect_size:[940,420],enable:false});
    layer(p(name),20);
  }

  // Mechanical lock: a real circular dial, precision wedge, brass body and five pins.
  const lock='LockPanel/Track';
  b.empty(p(lock),{pos:[0,10],rect_size:[340,340]}); layer(p(lock),10);
  poly(`${lock}/Disc`,circle(172),C.plate,1,{rect_size:[350,350]});
  ring(`${lock}/OuterRim`,171,C.gold,3,2,{rect_size:[350,350]});
  ring(`${lock}/InnerRim`,157,'#536B70',2,3,{rect_size:[350,350]});
  ring(`${lock}/Dial`,146,'#32464E',14,4,{rect_size:[330,330]});
  for(let i=0;i<48;i++) {
    const a=i*Math.PI/24,r0=i%4===0?161:165;
    line(`${lock}/Tick${i+1}`,[[Math.sin(a)*r0,Math.cos(a)*r0],[Math.sin(a)*169,Math.cos(a)*169]],i%4===0?C.cream:'#779091',i%4===0?2:1,5,{rect_size:[350,350]});
  }
  // Legacy target UUID stays available; arc geometry is driven by the minigame timing logic.
  // Zone dial: red ring, then yellow/green(TargetArc)/blue(PerfectArc) bands around a random center.
  box(`${lock}/Target`,[0,0],[1,1],C.cyan,6,{enable:false});
  line(`${lock}/ZoneRed`,circle(146),'#DB4D45',30,6,{rect_size:[330,330]});
  line(`${lock}/ZoneYellow`,circle(146,20,113,247),'#FACC45',30,7,{rect_size:[330,330]});
  line(`${lock}/TargetArc`,circle(146,20,149,211),'#54D16B',30,8,{rect_size:[330,330]});
  line(`${lock}/PerfectArc`,circle(146,12,175,185),'#4D9EFF',30,9,{rect_size:[330,330]});
  box(`${lock}/Needle`,[0,0],[12,143],C.warning,10,{pivot:[.5,0]});
  poly(`${lock}/Needle/Tip`,[[-13,0],[0,22],[13,0]],'#FFF1C8',9,{anchor:'bottom-center',pivot:[.5,.5],pos:[0,143],rect_size:[18,18]});
  poly(`${lock}/Mechanism`,circle(101),C.deep,11,{rect_size:[210,210]});
  ring(`${lock}/Mechanism/Edge`,94,'#3B555B',1,11,{rect_size:[200,200]});
  line(`${lock}/Mechanism/Shackle`,[[-30,10],[-30,42],[-22,57],[0,64],[22,57],[30,42],[30,10]],C.gold,10,12,{rect_size:[110,140]});
  poly(`${lock}/Mechanism/Body`,[[-43,-35],[-43,19],[-33,29],[33,29],[43,19],[43,-35],[33,-44],[-33,-44]],'#9C7544',13,{rect_size:[100,100]});
  poly(`${lock}/Mechanism/Face`,[[-34,-29],[-34,15],[-27,22],[27,22],[34,15],[34,-29],[27,-36],[-27,-36]],'#D7B676',14,{rect_size:[90,90]});
  poly(`${lock}/Mechanism/Keyhole`,circle(9,20),C.deep,15,{pos:[0,4],rect_size:[20,20]});
  poly(`${lock}/Mechanism/KeySlot`,[[-4,0],[-6,-22],[6,-22],[4,0]],C.deep,15,{pos:[0,0],rect_size:[20,30]});
  // Pins mirrored the old five fixed checks; the zone dial reports progress on the shared track instead.
  for(let i=1;i<=5;i++) box(`${lock}/Pin${i}`,[-44+(i-1)*22,-70],[13,9],'#4E6266',16,{enable:false});
  label('LockPanel/Hint','원형 바늘이 밝은 구간을 지날 때 입력',[0,-187],[900,34],22,C.muted,{enable:false});
  label('LockPanel/LegendGood','성공',[-303,38],[130,34],24,C.cyan,{bold:true});
  box('LockPanel/LegendGood/Swatch',[0,-29],[60,6],C.cyan,10);
  label('LockPanel/LegendPerfect','정밀 성공',[304,38],[170,34],24,C.cream,{bold:true});
  box('LockPanel/LegendPerfect/Swatch',[0,-29],[60,6],C.cream,10);
  label('LockPanel/SideNoteLeft','5개의 잠금 핀',[-303,-39],[175,60],21,C.muted);
  label('LockPanel/SideNoteRight','더 밝은 구간을\n노려보세요',[303,-47],[195,80],22,C.muted);

  // Mining: crystalline ore, faceted silhouettes and a readable timing rail.
  b.empty(p('MiningPanel/OreArt'),{pos:[0,85],rect_size:[320,210]});layer(p('MiningPanel/OreArt'),10);
  poly('MiningPanel/OreArt/Shadow',[[-146,-55],[-117,-79],[102,-79],[151,-57],[93,-42],[-91,-42]],'#091216',1,{rect_size:[320,210]});
  poly('MiningPanel/OreArt/Rock',[[-128,-55],[-109,-3],[-49,27],[42,16],[108,-9],[137,-55],[83,-71],[-79,-71]],'#485154',2,{rect_size:[320,210]});
  poly('MiningPanel/OreArt/RockFacet',[[-109,-3],[-49,27],[18,-27],[-31,-57],[-128,-55]],'#69706B',3,{rect_size:[320,210]});
  const crystals=[[-64,-19,-21,73,1],[0,-28,8,112,1.3],[67,-26,28,67,.9]];
  for(const [i,[x,y,lean,height,scale]] of crystals.entries()) {
    const name=`MiningPanel/OreArt/Crystal${i+1}`,w=27*scale;
    poly(name,[[-w,0],[-w*.8,height*.67],[lean,height],[w*.9,height*.72],[w,0],[0,-16]],'#3C8996',5,{pos:[x,y],rect_size:[120,210]});
    poly(`${name}/Light`,[[-w*.8,height*.67],[lean,height],[0,height*.51],[0,-16],[-w,0]],'#8DDDEA',6,{rect_size:[120,210]});
    poly(`${name}/Glint`,[[lean,height],[w*.9,height*.72],[0,height*.51]],'#DAF8F2',7,{rect_size:[120,210]});
    line(`${name}/Edge`,[[0,-6],[0,height*.51],[lean,height]],'#C6F1ED',1,8,{rect_size:[120,210]});
  }
  line('MiningPanel/OreArt/Sparkle1',[[-109,49],[-109,77]],C.cyan,2,20,{rect_size:[320,210]});
  line('MiningPanel/OreArt/Sparkle2',[[-123,63],[-95,63]],C.cyan,2,20,{rect_size:[320,210]});
  line('MiningPanel/OreArt/Sparkle3',[[112,66],[112,84]],C.cream,2,20,{rect_size:[320,210]});
  line('MiningPanel/OreArt/Sparkle4',[[103,75],[121,75]],C.cream,2,20,{rect_size:[320,210]});
  label('MiningPanel/OreLabel','마력 광맥',[-292,99],[220,45],28,C.cream,{bold:true});
  label('MiningPanel/OreSubLabel','4회 연속 채광',[-292,57],[220,40],22,C.muted);
  label('MiningPanel/QualityLabel','정확한 타격', [292,99],[220,45],26,C.cyan,{bold:true});
  label('MiningPanel/QualitySubLabel','4번의 타격을\n차분하게 이어가세요',[292,38],[235,66],22,C.muted);
  // The horizontal rail is retired (its needle UUID stays bound); the 90 degree arc below replaces it.
  box('MiningPanel/Gauge',[0,-85],[700,62],'#35464C',10,{enable:false});
  box('MiningPanel/Gauge/Inset',[0,0],[684,46],'#182930',1);
  for(let i=0;i<=20;i++) box(`MiningPanel/Gauge/Tick${i+1}`,[-330+i*33,0],[2,36],'#627A80',2,{alpha:i%5===0?1:.4});
  box('MiningPanel/Gauge/Target',[285,0],[90,54],'#359985',3);
  box('MiningPanel/Gauge/Target/Perfect',[30,0],[30,54],C.cream,4);
  // The cream Perfect band (x 15..45) draws over the label, so MAX sits in the teal part to its left.
  label('MiningPanel/Gauge/Target/Max','MAX',[-15,0],[58,42],20,C.deep,{bold:true,enable:true});
  box('MiningPanel/Gauge/Needle',[-330,0],[7,82],C.warning,10);
  poly('MiningPanel/Gauge/Needle/Head',[[-9,8],[0,-7],[9,8]],C.cream,11,{pos:[0,49],rect_size:[24,24]});
  label('MiningPanel/Hint','MAX에 가깝게 타격할수록 채광 점수가 높아집니다',[0,-165],[900,44],23,C.muted,{enable:false});
  // Mining zone gauge: a 90 degree arc (radius 250, 260px band spanning radius 120-380) whose outer edge sits just under the ore art.
  b.empty(p('MiningPanel/Arc'),{pos:[0,-400],rect_size:[800,800]});layer(p('MiningPanel/Arc'),12);
  line('MiningPanel/Arc/Frame',circle(392,24,-46,46),'#203139',8,1,{rect_size:[800,800]});
  line('MiningPanel/Arc/ZoneRed',circle(250,24,-45,45),'#DB4D45',260,2,{rect_size:[800,800]});
  line('MiningPanel/Arc/ZoneYellow',circle(250,12,-17,17),'#FACC45',260,3,{rect_size:[800,800]});
  line('MiningPanel/Arc/ZoneGreen',circle(250,8,-8,8),'#54D16B',260,4,{rect_size:[800,800]});
  line('MiningPanel/Arc/ZoneBlue',circle(250,4,-1.5,1.5),'#4D9EFF',260,5,{rect_size:[800,800]});
  b.empty(p('MiningPanel/Arc/Needle'),{pos:[0,0],rect_size:[20,20]});layer(p('MiningPanel/Arc/Needle'),10);
  box('MiningPanel/Arc/Needle/Bar',[0,250],[12,280],C.warning,1);
  poly('MiningPanel/Arc/Needle/Head',[[-14,10],[0,-10],[14,10]],C.cream,2,{pos:[0,402],rect_size:[30,30]});
  b.empty(p('MiningPanel/Impact'),{pos:[0,75],rect_size:[310,240],enable:false});layer(p('MiningPanel/Impact'),30);
  for(let i=0;i<10;i++) {const a=i*Math.PI/5;line(`MiningPanel/Impact/Ray${i+1}`,[[Math.cos(a)*100,Math.sin(a)*65],[Math.cos(a)*142,Math.sin(a)*100]],i%2?C.cream:C.cyan,3,1,{rect_size:[310,240]});}
  const cracks=[[[0,38],[-12,21],[4,4],[-7,-19]],[[4,4],[32,-8],[48,-29]],[[-7,-19],[-38,-26],[-49,-44]],[[32,-8],[57,5],[81,-3]]];
  cracks.forEach((points,i)=>line(`MiningPanel/OreArt/Crack${i+1}`,points,'#142C35',4,25,{enable:false,rect_size:[320,210]}));

  // Memory path: all twelve tiles are authored, each owns its state marker.
  box('SpikePanel/Board',[0,0],[742,294],'#18262D',1);
  line('SpikePanel/Board/Edge',[[-369,-145],[-369,145],[369,145],[369,-145],[-369,-145]],'#5B6455',2,2,{rect_size:[750,300]});
  for(let i=1;i<=12;i++) {
    const name=`SpikePanel/Cell${i}`,x=-270+((i-1)%4)*180,y=90-Math.floor((i-1)/4)*90;
    box(name,[x,y],[166,80],'#35474C',5);
    line(`${name}/Bevel`,[[-76,-33],[-76,33],[76,33]],'#64736C',1,1,{rect_size:[166,80]});
    diamond(`${name}/Rune`,0,0,18,'#536565',2);
    line(`${name}/Rune/Slit`,[[0,-9],[0,9]],'#253C43',2,3,{rect_size:[38,38]});
    label(`${name}/Marker`,'',[0,0],[150,68],30,C.cream,{bold:true});
  }
  b.panel(p('SpikePanel/DragSurface'),{anchor:'middle-center',pivot:[.5,.5],pos:[0,0],rect_size:[720,320],image_ruid:SKIN,color:'#FFFFFF',alpha:.01,raycast:true});
  layer(p('SpikePanel/DragSurface'),100);
  b.upsertComponent(p('SpikePanel/DragSurface'),'MOD.Core.UITouchReceiveComponent',{'@type':'MOD.Core.UITouchReceiveComponent',Enable:true});
  box('SpikePanel/DragCursor',[-270,90],[42,42],C.warning,80,{alpha:0});
  ring('SpikePanel/DragCursor/Halo',23,C.cream,3,81,{rect_size:[50,50]});
  diamond('SpikePanel/DragCursor/Core',0,0,9,C.warning,82);
  label('SpikePanel/Hint','빛나는 순서를 기억하고 시작 지점부터 이어 그리세요.',[0,-172],[900,44],23,C.muted);
  label('SpikePanel/PhaseLabel','경로 기억',[0,180],[860,38],24,C.gold,{bold:true});

  // Arrow trap: a dungeon corridor, left-facing bolts, and a readable player token.
  box('ArrowPanel/Arena',[0,0],[760,280],'#192A31',1);
  for(let row=0;row<4;row++) for(let col=0;col<8;col++) {
    const x=-331+col*94+(row%2)*8,y=-104+row*70;
    box(`ArrowPanel/Arena/Stone${row}_${col}`,[x,y],[88,62],row%2?'#20333A':'#24373D',2);
  }
  line('ArrowPanel/Arena/Border',[[-380,-140],[-380,140],[380,140],[380,-140],[-380,-140]],'#627169',2,3,{rect_size:[770,290]});
  for(let i=1;i<=6;i++) {
    const y=-110+(i-1)*44;
    b.empty(p(`ArrowPanel/Telegraph${i}`),{pos:[0,y],rect_size:[720,26],enable:false});layer(p(`ArrowPanel/Telegraph${i}`),8);
    line(`ArrowPanel/Telegraph${i}/Lane`,[[-348,0],[348,0]],C.danger,2,1,{rect_size:[720,26]});
    poly(`ArrowPanel/Telegraph${i}/Warning`,[[10,-10],[-10,0],[10,10]],C.warning,2,{pos:[348,0],rect_size:[26,26]});
    const arrow=`ArrowPanel/Arrow${i}`;
    box(arrow,[300,y],[62,8],C.gold,15,{enable:false});
    poly(`${arrow}/Head`,[[-16,0],[12,-11],[6,0],[12,11]],'#F2D4A0',2,{pos:[-40,0],rect_size:[34,28]});
    poly(`${arrow}/Fletch`,[[-8,0],[9,10],[20,10],[5,0],[20,-10],[9,-10]],C.danger,2,{pos:[23,0],rect_size:[40,24]});
    line(`${arrow}/Shine`,[[-25,2],[25,2]],'#FBE8C3',1,3,{rect_size:[62,8]});
  }
  box('ArrowPanel/Player',[-280,0],[54,70],C.teal,25,{alpha:0});
  ring('ArrowPanel/Player/Halo',26,'#5ABEA9',2,1,{pos:[0,-6],rect_size:[60,60]});
  poly('ArrowPanel/Player/Shadow',[[-24,-26],[-16,-32],[17,-32],[25,-26],[13,-22],[-12,-22]],'#071418',2,{rect_size:[54,70]});
  poly('ArrowPanel/Player/Cloak',[[-19,-24],[-21,8],[-9,27],[10,27],[22,8],[19,-24],[0,-32]],'#58A98D',3,{rect_size:[54,70]});
  poly('ArrowPanel/Player/Hood',[[-21,8],[-9,27],[10,27],[22,8],[9,13],[-9,13]],C.teal,4,{rect_size:[54,70]});
  poly('ArrowPanel/Player/Face',[[-11,3],[-8,12],[9,12],[12,3],[8,-5],[-8,-5]],'#17252B',5,{rect_size:[54,70]});
  line('ArrowPanel/Player/Eyes',[[-5,4],[5,4]],'#E9DFC1',2,6,{rect_size:[54,70]});
  poly('ArrowPanel/Player/Buckle',[[-4,-15],[0,-10],[4,-15],[0,-20]],C.gold,6,{rect_size:[54,70]});
  box('ArrowPanel/HitFlash',[0,0],[66,66],C.danger,30,{enable:false,alpha:0});
  ring('ArrowPanel/HitFlash/Ring',30,C.danger,5,1,{rect_size:[66,66]});
  for(let i=0;i<8;i++) {const a=i*Math.PI/4;line(`ArrowPanel/HitFlash/Ray${i+1}`,[[Math.cos(a)*34,Math.sin(a)*34],[Math.cos(a)*43,Math.sin(a)*43]],C.warning,3,2,{rect_size:[90,90]});}
  label('ArrowPanel/PhaseLabel','화살 함정 회피',[0,180],[860,38],24,C.gold,{bold:true});
  label('ArrowPanel/Hint','경고선을 확인하고 빈 공간으로 이동하세요.',[0,-172],[900,44],23,C.muted);

  require('./patch_manual_exploration_entity_budget.cjs').apply(b);
  patchMiningBackdrop(b);
  require('./patch_mining_orbit_ui.cjs').apply(b);
  require('./patch_lockpick_polish_ui.cjs').apply(b);
  require('./patch_arrow_dodge_ui.cjs').apply(b);
  return b;
}

module.exports={patchMinigames,patchMiningBackdrop};
if(require.main===module) {
  const file='ui/ManualExplorationUI.ui';
  const b=UIBuilder.read(file);
  const before=new Map(b.listEntities().map(e=>[e.path,b.getId(e.path)]));
  patchMinigames(b).write(file,{lint:true,strict:true,lint_verbose:true});
  const changedIds=[...before].filter(([path,id])=>b.getId(path)!==id);
  if(changedIds.length) throw new Error(`Existing entity UUID changed: ${changedIds.map(x=>x[0]).join(', ')}`);
  console.log(JSON.stringify({output:file,total:b.listEntities().length,preservedIds:before.size,minigameEntities:b.listEntities().filter(e=>e.path.includes('/MiniGamePopup')).length}));
}
