"use strict";
const {patchAuthoredLayout}=require('./patch_authored_layout.cjs');
const U='MOD.Core.UITransformComponent',G='ScreenRoot/Window/GrowthItemsTab';
function applyWarehouseDetailLayout(b){
 const panel=G+'/GrowthItemTooltip',reference=G+'/StorageGridPanel';
 if(!b.find(panel)||!b.find(reference))return 0;
 const source=b.getComponent(reference,U),own=b.getComponent(panel,U);
 const geometry=[
  [panel,[own.anchoredPosition.x,source.anchoredPosition.y],[own.RectSize.x,source.RectSize.y]],
  [panel+'/IconBox',[0,source.RectSize.y/2-165],null],
  [panel+'/DescText',[0,source.RectSize.y/2-355],null],
  [panel+'/UseActionButton',[0,-source.RectSize.y/2+60],null]
 ];
 let changes=0;
 for(const [path,pos,size]of geometry){
  if(!b.find(path))continue;
  const t=b.getComponent(path,U);
  if(t.anchoredPosition.x===pos[0]&&t.anchoredPosition.y===pos[1]&&(!size||t.RectSize.x===size[0]&&t.RectSize.y===size[1]))continue;
  patchAuthoredLayout(b,path,{pos,...(size?{rect_size:size}:{})});changes++;
 }
 return changes;
}
module.exports={applyWarehouseDetailLayout};
