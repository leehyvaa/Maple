// Add selectable slow playback without rebuilding the existing combat actors/panels.
const path = require('node:path');
const {UIBuilder} = require('./lib/project_ui_builder.cjs');
const file = path.resolve(__dirname, '../../../ui/ExpeditionPresentationUI.ui');
const b = UIBuilder.read(file);
const controls = 'SafeArea/NodeScreen/BattlePanel/PlacementBoardRoot/BoardFrame/Inspection/ReplayControls';
b.empty(controls, {anchor:'bottom-left', pos:[20,20], rect_size:[350,50]});
for (const [index, speed] of [0.5,1,2].entries()) {
  b.button(controls+'/Speed'+speed*10, speed+'배속', {
    anchor:'middle-left', pos:[index*116,0], rect_size:[108,44], font_size:22,
    bg_color:'#27496C', color:'#FFFFFF'
  });
}
b.write(file, {lint:true,strict:true});
