const { UIBuilder } = require('./lib/project_ui_builder.cjs');
const file = 'ui/ExpeditionMaintenanceUI.ui';
const b = UIBuilder.read(file);
const w = 'ScreenRoot/Window', c = w + '/CharacterTab';
const a = c + '/AvatarPanel', d = c + '/DetailPanel';
const textType = 'MOD.Core.TextGUIRendererComponent';
const spriteType = 'MOD.Core.SpriteGUIRendererComponent';
const ink = '#55351B', muted = '#82694C', teal = '#39877D';
const label = (path, text, pos, size, rect, color = ink) => {
  b.text(path, text, { pos, rect_size: rect, size, color, bold: true });
  b.patchComponent(path, textType, { Font: 'Maple', BestFit: true, MinSize: size - 2, MaxSize: size });
};
b.patch(c, { rect_size: [1600, 640] });
b.patch(a, { rect_size: [560, 620], pos: [-120, 0] });
b.patch(d, { rect_size: [600, 620], pos: [500, 0] });
// Its center remains (-120,118) in Window coordinates, exactly as before.
b.patch(a + '/CharacterRecordButton', { pos: [0, -102] });
b.patch(a + '/CharacterAvatar', { pos: [0, -106], rect_size: [260, 265] });
if (b.find(a + '/ProfileHeading')) b.remove(a + '/ProfileHeading');
b.panel(a + '/Personality', { pos: [0, -142], rect_size: [520, 52], color: '#E6D5B2' });
label(a + '/Personality/Label', '성격특성', [0, 0], 24, [492, 42]);
label(a + '/SkillHeading', '고유스킬 1개  ·  기본스킬 5개', [0, -192], 21, [530, 32], muted);

const oldSkills = d + '/SkillBoxContainer', skills = a + '/SkillBoxContainer';
if (b.find(oldSkills)) {
  b.empty(skills, { pos: [0, -254], rect_size: [540, 88] });
  for (const leaf of ['SkillBoxTemplate', 'MasteryOpenButton']) {
    const old = oldSkills + '/' + leaf, target = skills + '/' + leaf;
    b.empty(target);
    for (const comp of b.find(old).jsonString['@components']) {
      b.upsertComponent(target, comp['@type'], comp);
    }
  }
  b.remove(oldSkills);
}
b.patch(skills + '/SkillBoxTemplate', { pos: [0, 0], rect_size: [82, 88], enable: false });
// The existing mastery shortcut sits beside the avatar, clear of traits and all six skills.
const mastery = a + '/MasteryOpenButton';
if (b.find(skills + '/MasteryOpenButton')) {
  b.empty(mastery);
  for (const comp of b.find(skills + '/MasteryOpenButton').jsonString['@components']) {
    b.upsertComponent(mastery, comp['@type'], comp);
  }
  b.remove(skills + '/MasteryOpenButton');
}
b.patch(mastery, { pos: [224, 38], rect_size: [88, 88] });
if (b.find(d + '/CharacterNameText')) {
  for (const suffix of ['', '/PromotionText']) {
    b.empty(a + '/CharacterNameText' + suffix);
    for (const comp of b.find(d + '/CharacterNameText' + suffix).jsonString['@components']) {
      b.upsertComponent(a + '/CharacterNameText' + suffix, comp['@type'], comp);
    }
  }
  b.remove(d + '/CharacterNameText');
}
b.patch(a + '/CharacterNameText', { anchor: 'middle-center', pivot: [0.5, 0.5], pos: [0, 276], rect_size: [524, 40] });
b.patchComponent(a + '/CharacterNameText', textType, { FontSize: 30, MaxSize: 30, MinSize: 24 });
b.patch(a + '/CharacterNameText/PromotionText', { anchor: 'middle-center', pivot: [0.5, 0.5], pos: [212, -62], rect_size: [108, 28] });
b.patchComponent(a + '/CharacterNameText/PromotionText', textType, { HorizontalAlignment: 2, VerticalAlignment: 512 });
b.patch(d + '/CharacterStatsText', { enable: false });

const radar = d + '/Radar';
b.empty(radar, { pos: [0, 150], rect_size: [550, 310] });
const points = (radius) => Array.from({length: 6}, (_, i) => {
  const theta = Math.PI / 2 + i * Math.PI / 3;
  return [Math.cos(theta) * radius, Math.sin(theta) * radius];
});
for (let ring = 1; ring <= 4; ring++) {
  b.line(radar + '/Ring' + ring, { points: points(110 * ring / 4).map(pos => ({pos, color:'#BCAF93', width:1})), loop:true, is_flexible:false, rect_size:[220,220] });
}
points(110).forEach((point,i) => b.line(radar + '/Spoke' + i, { points:[{pos:[0,0],color:'#CABC9F',width:1},{pos:point,color:'#CABC9F',width:1}], is_flexible:false,rect_size:[220,220] }));
b.polygon(radar + '/ValueFill', { points:points(36), color:{r:0.22,g:0.58,b:0.52,a:0.38}, rect_size:[220,220] });
b.line(radar + '/ValueOutline', { points:points(36).map(pos=>({pos,color:teal,width:3})),loop:true,is_flexible:false,rect_size:[220,220] });
b.setComponentEnabled(radar + '/ValueFill', 'MOD.Core.PolygonGUIRendererComponent', false);
b.setComponentEnabled(radar + '/ValueOutline', 'MOD.Core.LineGUIRendererComponent', false);
const axisPositions = [[0,132],[-192,62],[-192,-62],[0,-132],[192,-62],[192,62]];
['힘','민첩','지능','체력','감각','행운'].forEach((name,i)=>label(radar+'/Axis'+(i+1),name+' —',axisPositions[i],23,[140,30]));
label(radar+'/ScaleLabel','장비·특성 반영',[0,-160],16,[540,24],muted);

const details = d + '/DetailedStats';
b.empty(details,{pos:[0,-116],rect_size:[566,180]});
// Official MSW sprite icons, individually checked with search/getResource on 2026-09-12.
const icons = [
  '471169fe552a4ecb98802b42cacfb4d5', '59184bbb6ff54f709613088271ef3248',
  'f7b8fd9fe52f43d78e25ef9695eeb046', '4f157bfbe39a499482ef4ef35f54684c',
  '871195d996f34cae92088b733097c70a', '08818e83a57f4b379229632220e60fb4',
  '03c93bcb39454e75a31254f0381bfda9', '16071c48ac6f47608f3c97146138afa5',
  'd2af27e7aaa54d37b417c9133168bee3', '45093c8b81af43fc81384a23bed84675',
];
const names=['물리공격력','마법공격력','물리방어력','마법저항력','치명타 확률','회피율','화염 공격력','빙결 공격력','바람 공격력','대지 공격력'];
names.forEach((name,i)=>{
  const row=details+'/Row'+(i+1), x=i%2===0?-144:144, y=72-Math.floor(i/2)*36;
  b.panel(row,{pos:[x,y],rect_size:[278,34],color:i<6?'#F1E4C8':'#E9DFC8'});
  b.sprite(row+'/Icon',{pos:[-119,0],rect_size:[28,28],image_ruid:icons[i],sprite_type:0,color:'#FFFFFF'});
  label(row+'/Label',name,[-35,0],20,[134,30]);
  b.patchComponent(row+'/Label',textType,{HorizontalAlignment:1});
  label(row+'/Value','—',[96,0],22,[76,30],teal);
  b.patchComponent(row+'/Value',textType,{HorizontalAlignment:4});
});
['PromotionButton','InstructorAssignButton','RetireButton','ReleaseButton'].forEach((name,i)=>{
  b.patch(d+'/'+name,{pos:[-213+i*142,-259],rect_size:[132,88]});
  b.patchComponent(d+'/'+name,textType,{FontSize:22,MaxSize:22,MinSize:18,BestFit:true});
});

// More visible roster rows; keep its shared tab behavior and recycled item identity.
b.patch(w+'/CharacterRail',{pos:[-640,-90],rect_size:[360,620]});
b.patch(w+'/CharacterRail/Label',{rect_size:[324,42]});
b.patch(w+'/CharacterRail/RosterScroll',{pos:[0,-28],rect_size:[340,526]});
b.patch(w+'/CharacterRail/RosterScroll/ItemTemplate',{rect_size:[320,88]});
require('./patch_maintenance_radar_geometry.cjs').applyMaintenanceRadarGeometry(b);
b.write(file);
b.injectBindings('RootDesk/MyDesk/Expedition/Presentation/ExpeditionMaintenancePresenterLogic.mlua',{
  CharacterRadarRoot:radar,CharacterDetailedStats:details,CharacterTraitText:a+'/Personality/Label'
});
b.injectBindings('RootDesk/MyDesk/Expedition/UI/ExpeditionMaintenanceUILogic.mlua',{
  CharacterNameText:a+'/CharacterNameText',CharacterPromotionText:a+'/CharacterNameText/PromotionText',
  SkillBoxContainer:skills,SkillBoxTemplate:skills+'/SkillBoxTemplate',MasteryOpenButton:mastery
});
