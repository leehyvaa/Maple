// Preserve the existing board, actors and inspection UI; patch only theme-owned surfaces.
const path = require('node:path');
const {UIBuilder} = require('./lib/project_ui_builder.cjs');
const root = path.resolve(__dirname, '../../..');
const file = path.join(root, 'ui/ExpeditionPresentationUI.ui');
const b = UIBuilder.read(file);
const arena = 'SafeArea/NodeScreen/BattlePanel/PlacementBoardRoot/BoardFrame/GridSurface/ArenaViewport';
b.patchComponent(arena + '/Background', 'MOD.Core.SpriteGUIRendererComponent', {
  Type: 0, PreserveSprite: 1, LocalPosition:{x:0,y:0}, LocalScale:{x:1,y:1}, RaycastTarget:false,
});
b.sprite(arena + '/ThemeLighting', {anchor:'stretch',rect_size:[0,0],pos:[0,0],
  image_ruid:'2860136c06ab075439721c027de365af',sprite_type:0,
  color:{r:1,g:1,b:1,a:0.10},raycast:false,enable:false});
b.patch(arena + '/ThemeLighting', {display_order:2});
b.write(file);
