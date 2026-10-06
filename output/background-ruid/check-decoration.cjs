const assert=require('assert/strict');
const {UIBuilder}=require('../../tools/msw/builders/lib/project_ui_builder.cjs');
const {SCENES,floorTiles,surfaceTiles}=require('../../tools/msw/builders/patch_manual_activity_landscapes.cjs');
const {readCsv}=require('../../tools/msw/builders/dataset_generation_support.cjs');
const assets=new Map(readCsv('RootDesk/MyDesk/Data/Catalogs/PresentationAssetData.csv').rows.map(r=>[r.assetKey,r.ruid]));
let checked=0;
for(const [file,hosts] of [['ui/ManualExplorationUI.ui',['ScreenRoot/ActivityRoot/Forest','ScreenRoot/EventRoot/Window/Forest']],['ui/BackgroundShowcaseUI.ui',['ScreenRoot/ActivityPreview/Forest','ScreenRoot/EventPreview/Forest']]]){
 const b=UIBuilder.read(file);
 for(const host of hosts)for(const [key,scene]of Object.entries(SCENES)){
  const root=host+'/'+key;
  assert(b.hasComponent(host,'MOD.Core.MaskComponent'));
  assert.equal(b.find(root+'/Ground').jsonString.displayOrder,30);
  assert.equal(b.hasComponent(root+'/Ground','MOD.Core.MaskComponent'),!!scene.rockFloor);
  const check=(path,slot,flip=false)=>{if(b.find(path+'/Artwork')){assert(b.hasComponent(path,'MOD.Core.MaskComponent'));assert.equal(b.getComponent(path,'MOD.Core.SpriteGUIRendererComponent').Color.a,0);path+='/Artwork';}const s=b.getComponent(path,'MOD.Core.SpriteGUIRendererComponent');assert.equal(s.ImageRUID.DataId,assets.get('UI.SCENE_'+key+'.'+slot));assert.equal(s.RaycastTarget,false);assert.equal(s.Type,0);assert.equal(!!s.FlipX,!!flip);checked++;};
  scene.layers.forEach(([slot,x,y,w,h,flip],i)=>check(root+'/'+slot+'_'+i,slot,flip));
  floorTiles(scene).forEach((tile,i)=>check(root+'/Ground/FLOOR_'+i,'FLOOR',tile.flip));
  surfaceTiles(scene).forEach((tile,i)=>check(root+'/Ground/SURFACE_'+i,'SURFACE',tile.flip));
 }
}
console.log('PASS: '+checked+' decorated sprites across live/showcase hosts; RUID, draw order, clipping, input');
