const { UIBuilder } = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const { R } = require("./lib/dungeon_explorers_theme.cjs");
function apply(b) {
 const root="ScreenRoot/Window";
 for(const p of [root+"/Content/ModeStep",root+"/ProgressRail"]) if(b.find(p)) b.remove(p);
 b.button(root+"/AutoExploreToggle","", {anchor:"bottom-right",pos:[-410,42],pivot:[1,0],rect_size:[270,88],image_ruid:R.button,enable:false});
 b.text(root+"/AutoExploreToggle/Label","ui.dispatch.079",{pos:[-30,0],rect_size:[184,60],size:26,is_localization_key:true,color:"#FFF1C8"});
 b.text(root+"/AutoExploreToggle/Box","□",{pos:[102,0],rect_size:[46,60],size:40,color:"#FFF1C8"});
 b.text(root+"/AutoExploreToggle/Check","✓",{pos:[102,0],rect_size:[42,56],size:32,color:"#F7C94B",enable:false});
 for(const suffix of ["Label","Box","Check"]) b.patchComponent(root+"/AutoExploreToggle/"+suffix,"MOD.Core.TextGUIRendererComponent",{Alignment:4,RaycastTarget:false});
 b.patch(root+"/AutoExploreToggle",{display_order:900});
 b.patch(root+"/StatusText",{pos:[-110,45],rect_size:[460,44]});
 // Preserve the adopted full-screen dimensions even when the older generator is rerun.
 b.patchComponent(root,"MOD.Core.UITransformComponent",{anchoredPosition:{x:0,y:0},UIScale:{x:1920/1640,y:1080/900,z:1},Scale:{x:1920/1640,y:1080/900,z:1}});
 b.patchComponent(root,"MOD.Core.SpriteGUIRendererComponent",{LocalScale:{x:16/15,y:16/15}});
}
module.exports={apply};
if(require.main===module){const b=UIBuilder.read("ui/ExpeditionDispatchUI.ui");apply(b);b.write("ui/ExpeditionDispatchUI.ui");}
