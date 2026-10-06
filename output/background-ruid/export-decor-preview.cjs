const fs=require('fs');
const {UIBuilder}=require('../../tools/msw/builders/lib/project_ui_builder.cjs');
const b=UIBuilder.read('ui/ManualExplorationUI.ui');
const {SCENES}=require('../../tools/msw/builders/patch_manual_activity_landscapes.cjs');
const scenes={};
for(const key of Object.keys(SCENES)){
 const root='/ui/ManualExplorationUI/ScreenRoot/ActivityRoot/Forest/'+key;
 scenes[key]=b.listEntities().filter(e=>e.path===root||e.path.startsWith(root+'/')).map(e=>({
  name:e.name,path:e.path.slice(root.length),order:b.find(e.path).jsonString.displayOrder,
  t:b.getComponent(e.path,'MOD.Core.UITransformComponent'),s:b.getComponent(e.path,'MOD.Core.SpriteGUIRendererComponent'),
  mask:b.hasComponent(e.path,'MOD.Core.MaskComponent')
 }));
}
fs.writeFileSync('output/background-ruid/decor-layout.json',JSON.stringify(scenes));
