const fs = require('node:fs');
const { UIBuilder } = require('./lib/project_ui_builder.cjs');
const file = 'ui/IllustratedLoadingUI.ui';
const b = fs.existsSync(file) ? UIBuilder.read(file) : new UIBuilder('IllustratedLoadingUI', 200, true);
const S = 'MOD.Core.SpriteGUIRendererComponent';
function add(kind, name, options) {
 if (!b.find(name)) { if(kind==='text') b.text(name,'',options); else b[kind](name,options); }
 else b.patch(name, options);
 if(kind==='text') b.patchComponent(name,'MOD.Core.TextGUIRendererComponent',{Text:'',FontSize:options.font_size,FontColor: {r:1,g:1,b:1,a:1}});
 if(kind==='sprite') b.patchComponent(name,S,{ImageRUID:{DataId:options.image_ruid},Type:0,Color:{r:1,g:1,b:1,a:1},RaycastTarget:options.raycast===true});
}
add('panel', 'LoadingRoot', { anchor:'stretch', rect_size:[1920,1080], enable:false });
if (!b.getComponent('LoadingRoot', 'MOD.Core.CanvasGroupComponent')) b.addComponent('LoadingRoot', 'MOD.Core.CanvasGroupComponent', {GroupAlpha:1, Interactable:true, BlocksRaycasts:true});
add('sprite','LoadingRoot/Artwork',{anchor:'stretch',rect_size:[1920,1080],image_ruid:'e3e29a87d12e422385e1b8e8764619d6',raycast:true});
b.patchComponent('LoadingRoot/Artwork',S,{Type:0});
add('sprite','LoadingRoot/Rail',{anchor:'bottom-center',pivot:[0.5,0],pos:[0,0],rect_size:[1920,180],image_ruid:'d7982a45762a4fb2b74cdbecf65dff17',color:'#101C30',alpha:0.86,raycast:false});
add('text','LoadingRoot/Caption',{anchor:'bottom-left',pivot:[0,0.5],pos:[105,153],rect_size:[700,36],text:'',font_size:26,font_color:'#EDE6D5',horizontal_alignment:1});
add('text','LoadingRoot/Tip',{anchor:'bottom-center',pos:[0,110],rect_size:[1680,50],text:'',font_size:26,font_color:'#FFFFFF'});
add('sprite','LoadingRoot/BarTrack',{anchor:'bottom-center',pivot:[0.5,0.5],pos:[0,50],rect_size:[1740,250],image_ruid:'9c90236aa2d2448e9ebb0836e75025ed',color:'#344150',raycast:false});
add('sprite','LoadingRoot/Bar',{anchor:'bottom-left',pivot:[0,0.5],pos:[90,50],rect_size:[1740,250],image_ruid:'9c90236aa2d2448e9ebb0836e75025ed',raycast:false});
for (const p of ['Bar','BarTrack']) b.patchComponent('LoadingRoot/'+p,S,{Type:0});
add('text','LoadingRoot/Percent',{anchor:'bottom-right',pivot:[1,0.5],pos:[-105,153],rect_size:[160,36],text:'',font_size:28,font_color:'#A8F3EE',horizontal_alignment:4});
b.patchComponent('LoadingRoot/Rail',S,{Color:{r:0.063,g:0.11,b:0.188,a:0.86}});
b.patchComponent('LoadingRoot/BarTrack',S,{Color:{r:0.20,g:0.25,b:0.31,a:1}});
b.patchComponent('LoadingRoot/Caption','MOD.Core.TextGUIRendererComponent',{HorizontalAlignment:1,FontColor:{r:0.93,g:0.90,b:0.84,a:1}});
b.patchComponent('LoadingRoot/Percent','MOD.Core.TextGUIRendererComponent',{HorizontalAlignment:4,FontColor:{r:0.66,g:0.95,b:0.93,a:1}});
// 2026-10-16: the startup black cover overshoots any device screen (8000 square, centred). A stretched cover was
// only as large as the mobile safe area on the first frame, so the panels behind it showed as nested rectangles.
if (b.find('StartupBlackout')) b.patch('StartupBlackout',{anchor:'middle-center',pivot:[0.5,0.5],pos:[0,0],rect_size:[8000,8000]});
b.write(file,{bind:{mlua:'RootDesk/MyDesk/Shared/UIShell/Screen/IllustratedLoadingLogic.mlua',props:{Root:'LoadingRoot',Canvas:'LoadingRoot',Artwork:'LoadingRoot/Artwork',Bar:'LoadingRoot/Bar',BarTransform:'LoadingRoot/Bar',Tip:'LoadingRoot/Tip',Percent:'LoadingRoot/Percent',Caption:'LoadingRoot/Caption'}}});
