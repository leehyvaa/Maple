// Reapply after the headquarters settings theme builder. Preserve existing UUIDs.
const { UIBuilder } = require('./lib/project_ui_builder.cjs');
const b = UIBuilder.read('ui/HeadquartersUI.ui');
const base = 'SettingsRoot/Window/Content/';
b.patch(base+'ReducedMotionButton', {pos:[0,-222]});
b.text(base+'AccountCodeLabel','',{pos:[-430,-304],rect_size:[350,58],size:26,color:'#475F85'});
b.textInput(base+'AccountCodeInput',{pos:[30,-304],rect_size:[540,72],font_size:26,placeholder:'',char_limit:64,bg_color:'#EFE2C5'});
b.patchComponent(base+'AccountCodeInput','MOD.Core.TextGUIRendererComponent',{IsRichText:false,IsLocalizationKey:false,Font:'Maple',FontColor:{r:0.22,g:0.16,b:0.1,a:1}});
b.button(base+'AccountCodeSelectButton','',{pos:[465,-304],rect_size:[240,58],font_size:25});
for (const component of ['SpriteGUIRendererComponent','ButtonComponent']) {
  b.upsertComponent(base+'AccountCodeSelectButton','MOD.Core.'+component,b.getComponent(base+'ReducedMotionButton','MOD.Core.'+component));
}
b.text(base+'AccountCodeHelp','',{pos:[0,-357],rect_size:[1250,40],size:23,color:'#475F85'});
b.write('ui/HeadquartersUI.ui',{bind:{mlua:'RootDesk/MyDesk/Expedition/UI/HeadquartersUILogic.mlua',props:{
  AccountCodeLabel:base+'AccountCodeLabel',AccountCodeInput:base+'AccountCodeInput',
  AccountCodeHelp:base+'AccountCodeHelp',AccountCodeSelectButton:base+'AccountCodeSelectButton'
}}});
