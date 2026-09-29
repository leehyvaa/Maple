const {UIBuilder}=require('./lib/project_ui_builder.cjs');
const {R}=require('./lib/dungeon_explorers_theme.cjs');
// Reuse the shared notice queue and backdrop; keep the existing notice panel intact.
const file='ui/PopupGroup.ui';
const b=UIBuilder.read(file);
const card='PopupBack/ReceiptCard';
b.panel(card,{rect_size:[1120,620],image_ruid:R.inner,color:'#FFF9EF',raycast:true,enable:false});
b.upsertComponent(card,'MOD.Core.ButtonComponent',{Enable:true,Transition:0});
b.text(card+'/Title','',{anchor:'top-center',pos:[0,-36],rect_size:[1000,64],size:36,bold:true,color:'#493725'});
b.text(card+'/Message','',{pos:[0,0],rect_size:[1000,350],size:28,color:'#493725',alignment:0});
b.button(card+'/Confirm','확인',{anchor:'bottom-center',pos:[0,32],rect_size:[300,88],font_size:28,image_ruid:R.button,color:'#FFFFFF'});
for(const part of ['Title','Message','Confirm']) b.patchComponent(card+'/'+part,'MOD.Core.TextGUIRendererComponent',{Font:'Maple',IsRichText:false,IsLocalizationKey:false,Overflow:2});
require('./patch_readable_button_skins.cjs').apply(b, 'PopupGroup');
b.write(file);
