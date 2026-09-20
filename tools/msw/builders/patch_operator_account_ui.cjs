// Reapply after patch_operations_admin_ui.cjs; preserves existing UUIDs.
const { UIBuilder } = require('./lib/project_ui_builder.cjs');
const b = UIBuilder.read('ui/OperationsAdminUI.ui');
const base = 'ScreenRoot/SafeArea/Window/';
const sprite = b.getComponent(base+'Tab5','MOD.Core.SpriteGUIRendererComponent');
const button = b.getComponent(base+'Tab5','MOD.Core.ButtonComponent');
const label = b.getComponent(base+'Tab5','MOD.Core.TextGUIRendererComponent');
for (let i=1;i<=5;i++) b.patch(base+'Tab'+i,{pos:[-660+(i-1)*264,184],rect_size:[248,88]});
b.button(base+'Tab6','계정 조회',{pos:[660,184],rect_size:[248,88],font_size:30});
b.upsertComponent(base+'Tab6','MOD.Core.SpriteGUIRendererComponent',sprite);
b.upsertComponent(base+'Tab6','MOD.Core.ButtonComponent',button);
b.upsertComponent(base+'Tab6','MOD.Core.TextGUIRendererComponent',{...label,Text:'',IsLocalizationKey:false});
b.sprite(base+'Tab6/Selected',{anchor:'bottom-center',pos:[0,8],rect_size:[165,10],enable:false});
b.upsertComponent(base+'Tab6/Selected','MOD.Core.SpriteGUIRendererComponent',b.getComponent(base+'Tab5/Selected','MOD.Core.SpriteGUIRendererComponent'));
b.text(base+'Content/Editor/AccountDetail','',{pos:[0,-65],rect_size:[1060,320],size:24,color:'#FFFFFF',alignment:0,enable:false});
b.patchComponent(base+'Content/Editor/AccountDetail','MOD.Core.TextGUIRendererComponent',{IsRichText:false,Overflow:1,Font:'Maple',FontColor:{r:0.22,g:0.16,b:0.1,a:1},BestFit:true,MinSize:21,MaxSize:24,IsLocalizationKey:false});
b.write('ui/OperationsAdminUI.ui',{bind:{mlua:'RootDesk/MyDesk/Operator/UI/OperationsAdminUILogic.mlua',props:{
 AccountTab:base+'Tab6',AccountTabSelected:base+'Tab6/Selected',AccountDetail:base+'Content/Editor/AccountDetail'
}}});
const check=UIBuilder.read('ui/OperationsAdminUI.ui');
console.log(check.listEntities().filter(x=>/Tab6|AccountDetail/.test(x.path)));
