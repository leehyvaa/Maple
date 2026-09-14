const { UIBuilder } = require('../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');

function patchExpeditionHeader() {
  const file = 'ui/HeadquartersUI.ui';
  const b = UIBuilder.read(file);
  const root = 'ScreenRoot/Window/ExpeditionHeader';
  const sprite = 'MOD.Core.SpriteGUIRendererComponent';
  const circle = '2bb44432852d428fb2f0096de736cb28';
  b.empty(root, { anchor: 'top-left', pivot: [0, 0.5], pos: [240, -51], rect_size: [450, 88] });
  b.patch(root, { display_order: 20 });
  b.sprite(root + '/LevelRing', { anchor: 'middle-left', pivot: [0, 0.5], pos: [0, 0], rect_size: [78, 78], image_ruid: circle, sprite_type: 0, color: '#718299' });
  b.sprite(root + '/LevelRing/Fill', { pos: [0, 0], rect_size: [78, 78], image_ruid: circle, sprite_type: 3, fill_method: 4, color: '#57D6C1' });
  b.patchComponent(root + '/LevelRing/Fill', sprite, { FillAmount: 0, FillOrigin: 2, FillClockWise: true });
  b.sprite(root + '/LevelRing/Value', { pos: [0, 0], rect_size: [62, 62], image_ruid: circle, sprite_type: 0, color: '#2D3F56', text: '1', text_size: 32, text_color: '#FFFFFF', text_bold: true, text_alignment: 4 });
  const polygonType = 'MOD.Core.PolygonGUIRendererComponent';
  for (const [suffix,radius,color] of [['',39,'#718299'],['/Fill',39,'#57D6C1'],['/Value',33,'#2D3F56']]) {
    const shape = new UIBuilder('HeaderCircleTemplate');
    shape.polygon('Circle',{points:Array.from({length:96},(_,i)=>[radius*Math.cos(i*Math.PI*2/96),radius*Math.sin(i*Math.PI*2/96)]),color,rect_size:[radius*2,radius*2]});
    b.upsertComponent(root+'/LevelRing'+suffix,polygonType,shape.getComponent('Circle',polygonType));
    b.setComponentEnabled(root+'/LevelRing'+suffix,sprite,false);
  }
  b.setComponentEnabled(root+'/LevelRing/Fill',polygonType,false);
  const textType='MOD.Core.TextGUIRendererComponent';
  const levelStyle=b.getComponent(root+'/LevelRing/Value',textType);
  b.text(root+'/LevelRing/Value/Label','1',{rect_size:[62,62],size:32,bold:true,color:'#FFFFFF'});
  b.upsertComponent(root+'/LevelRing/Value/Label',textType,levelStyle);
  b.setComponentEnabled(root+'/LevelRing/Value',textType,false);
  b.patch(root+'/LevelRing/Value/Label',{display_order:5});
  b.sprite(root + '/Emblem', { anchor: 'middle-left', pivot: [0, 0.5], pos: [96, 0], rect_size: [52, 52], image_ruid: circle, sprite_type: 0, color: '#FFFFFF' });
  b.text(root + '/Name', '', { anchor: 'middle-left', pivot: [0, 0.5], pos: [162, 0], rect_size: [212, 64], size: 28, min_size: 18, max_size: 28, bestfit: true, bold: true, color: '#FFFFFF', alignment: 3 });
  b.button(root + '/ProfileButton', '', { pos: [177, 0], rect_size: [56, 80], bg_color: [0, 0, 0, 0] });
  b.sprite(root + '/ProfileButton/Plate', { pos: [0, 0], rect_size: [42, 42], color: '#73869D', image_ruid: 'd7982a45762a4fb2b74cdbecf65dff17', sprite_type: 0 });
  for (let i = 0; i < 3; i++) {
    const stripe = root + '/ProfileButton/Plate/Stripe' + i;
    b.sprite(stripe, { pos: [-9 + i * 9, 0], rect_size: [3, 26], color: '#FFFFFF', image_ruid: 'd7982a45762a4fb2b74cdbecf65dff17', sprite_type: 0 });
    b.patchComponent(stripe, 'MOD.Core.UITransformComponent', { QuaternionRotation: { x: 0, y: 0, z: -Math.sin(Math.PI / 12), w: Math.cos(Math.PI / 12) } });
  }
  b.patch('ScreenRoot/Window/HeaderText', { enable: false });
  b.write(file, { bind: { mlua: 'RootDesk/MyDesk/Player/UI/ExpeditionHeaderUILogic.mlua', props: {
    HeaderRoot: root, LevelText: root + '/LevelRing/Value/Label', ExperienceFill: root + '/LevelRing/Fill',
    Emblem: root + '/Emblem', NameText: root + '/Name', ProfileButton: root + '/ProfileButton'
  } } });
}

module.exports = { patchExpeditionHeader };
if (require.main === module) patchExpeditionHeader();
