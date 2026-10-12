"use strict";
// Apply after the map's final full-screen layout; preserve resource bindings and UUIDs.
const path = require("node:path");
const { UIBuilder } = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
function apply(b) {
 const w="ScreenRoot/Window", t="MOD.Core.TextGUIRendererComponent";
 b.patch(w+"/HeaderStatus/ClosureChip",{pos:[599,478]});
 b.patch(w+"/HeaderStatus/PortStatusBadge",{pos:[801,478]});
 b.patch(w+"/CommandPanel/StatusText",{pos:[720,409],rect_size:[392,48]});
 b.patchComponent(w+"/CommandPanel/StatusText",t,{Text:"특이사항 없음",BestFit:true,MinSize:18,MaxSize:26,HorizontalAlignment:2,Overflow:2});
 b.patch(w+"/CommandPanel/RivalSummaryText",{enable:false});
 return b;
}
module.exports={apply};
if(require.main===module){
 const file=path.resolve(__dirname,"../../../ui/ManualExplorationUI.ui");
 apply(UIBuilder.read(file)).write(file);
}
