// Keep the instructor controls identical to the approved character controls.
const path = require('node:path');
const { UIBuilder } = require('./lib/project_ui_builder.cjs');
const { patchAuthoredLayout } = require('./lib/patch_authored_layout.cjs');
const root = path.resolve(__dirname, '../../..');
const X='MOD.Core.UITransformComponent', S='MOD.Core.SpriteGUIRendererComponent';
const T='MOD.Core.TextGUIRendererComponent', B='MOD.Core.ButtonComponent';
function applyInstructorFilters(b) {
  const g='ScreenRoot/Window/Gallery';
  patchAuthoredLayout(b, 'ScreenRoot/Window/TabBar', {pos:[0,364]});
  for(const name of ['Filter0','Filter1','Filter2','Sort']) {
    const from=g+'/'+name, to=g+'/Instructors/'+name;
    const sourceTransform=b.getComponent(from,X), targetTransform=b.getComponent(to,X);
    patchAuthoredLayout(b,from,{pos:[sourceTransform.anchoredPosition.x,326]});
    patchAuthoredLayout(b,to,{pos:[targetTransform.anchoredPosition.x,326]});
    const tr=b.getComponent(from,X), sourceText=b.getComponent(from,T), ownText=b.getComponent(to,T).Text;
    b.patch(to,{rect_size:[tr.RectSize.x,tr.RectSize.y]});
    b.patchComponent(to,X,{UIScale:tr.UIScale,Scale:tr.Scale});
    b.patchComponent(to,S,b.getComponent(from,S));
    b.patchComponent(to,T,{...sourceText,Text:ownText});
    const button=b.getComponent(from,B);
    b.patchComponent(to,B,{Transition:button.Transition,Colors:button.Colors,ImageRUIDs:button.ImageRUIDs});
    if(b.find(from+'/Selected') && b.find(to+'/Selected')) {
      const mark=b.getComponent(from+'/Selected',X);
      b.patch(to+'/Selected',{anchor:'middle-center',pivot:[mark.Pivot.x,mark.Pivot.y],
        pos:[mark.anchoredPosition.x,mark.anchoredPosition.y],rect_size:[mark.RectSize.x,mark.RectSize.y]});
      b.patchComponent(to+'/Selected',X,{UIScale:mark.UIScale,Scale:mark.Scale});
      b.patchComponent(to+'/Selected',S,b.getComponent(from+'/Selected',S));
    }
  }
}
function applyDungeonGradeRows(b) {
  const d='ScreenRoot/Window/Content/DungeonStep';
  ['LowerButton','IntermediateButton','UpperButton','HighestButton','MutationButton'].forEach((name,index)=>{
    const own=b.getComponent(d+'/'+name,X), row=b.getComponent(d+'/Dungeon'+(index+1)+'Button',X);
    b.patch(d+'/'+name,{pos:[own.anchoredPosition.x,row.anchoredPosition.y]});
  });
}
module.exports={applyInstructorFilters,applyDungeonGradeRows};
if(require.main===module) {
  const maintenance=UIBuilder.read(path.join(root,'ui/ExpeditionMaintenanceUI.ui'));
  applyInstructorFilters(maintenance);maintenance.write(path.join(root,'ui/ExpeditionMaintenanceUI.ui'));
  const dispatch=UIBuilder.read(path.join(root,'ui/ExpeditionDispatchUI.ui'));
  applyDungeonGradeRows(dispatch);dispatch.write(path.join(root,'ui/ExpeditionDispatchUI.ui'));
  console.log('Instructor filters unified; dungeon grade rows aligned.');
}
