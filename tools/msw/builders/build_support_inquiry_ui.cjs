const fs=require('node:fs');
const {UIBuilder}=require('./lib/project_ui_builder.cjs');
const {R}=require('./lib/dungeon_explorers_theme.cjs');
const file='ui/SupportInquiryUI.ui';
const b=fs.existsSync(file)?UIBuilder.read(file):new UIBuilder('SupportInquiryUI',90);
const w='ScreenRoot/Window';
function text(path,pos,size,font=25){
  b.text(path,'',{pos,rect_size:size,size:font,color:'#493725',alignment:3});
  b.patchComponent(path,'MOD.Core.TextGUIRendererComponent',{Font:'Maple',IsRichText:false,IsLocalizationKey:false,Overflow:2,VerticalAlignment:256});
}
function button(path,pos,size=[290,72]){
  b.button(path,'',{pos,rect_size:size,font_size:26,image_ruid:R.button,color:'#FFFFFF'});
  b.patchComponent(path,'MOD.Core.TextGUIRendererComponent',{Font:'Maple',IsRichText:false,IsLocalizationKey:false});
}
b.empty('ScreenRoot',{rect_size:[1920,1080],enable:false});
// The shared crossfade tracks and retires roots through their CanvasGroup.
// Keep this in the source builder so rebuilding the form cannot drop it.
b.upsertComponent('ScreenRoot','MOD.Core.CanvasGroupComponent',{Enable:true,GroupAlpha:1,Interactable:true,BlocksRaycasts:true});
b.panel('ScreenRoot/Dim',{rect_size:[7680,4320],color:'#000000',image_ruid:R.dim,raycast:true});
b.patchComponent('ScreenRoot/Dim','MOD.Core.SpriteGUIRendererComponent',{Color:{r:0,g:0,b:0,a:.6}});
b.panel(w,{rect_size:[1640,960],image_ruid:R.panel,color:'#FFFFFF',raycast:true});
text(w+'/Title',[-120,416],[1230,62],36);
button(w+'/Close',[695,418],[170,72]);
text(w+'/Status',[0,-427],[1490,70],23);
b.empty(w+'/Form',{rect_size:[1500,780]});
for(const name of ['BUG','FEEDBACK','PAYMENT','OTHER','Preview']) if(b.find(w+'/Form/'+name)) b.remove(w+'/Form/'+name);
text(w+'/Form/CategoryLabel',[-635,325],[150,88],27);
b.patchComponent(w+'/Form/CategoryLabel','MOD.Core.TextGUIRendererComponent',{VerticalAlignment:512});
button(w+'/Form/Category',[-345,325],[470,88]);
b.patchComponent(w+'/Form/Category','MOD.Core.SpriteGUIRendererComponent',{ImageRUID:{DataId:R.inner},Color:{r:1,g:.98,b:.94,a:1}});
b.patchComponent(w+'/Form/Category','MOD.Core.TextGUIRendererComponent',{FontColor:{r:.28,g:.20,b:.14,a:1},HorizontalAlignment:1,Padding:{left:22,right:88,top:0,bottom:0}});
b.panel(w+'/Form/Category/ArrowArea',{pos:[192,0],rect_size:[74,76],image_ruid:R.inner,color:'#E9E0CE',raycast:false});
text(w+'/Form/Category/ArrowArea/Arrow',[0,0],[60,60],28);
b.patchComponent(w+'/Form/Category/ArrowArea/Arrow','MOD.Core.TextGUIRendererComponent',{Text:'▼',Font:'Default',HorizontalAlignment:2,VerticalAlignment:512});
text(w+'/Form/BodyLabel',[-610,250],[200,40],26);
text(w+'/Form/PrivacyHint',[130,250],[1160,40],23);
b.patchComponent(w+'/Form/PrivacyHint','MOD.Core.TextGUIRendererComponent',{HorizontalAlignment:4,VerticalAlignment:512});
b.textInput(w+'/Form/Body',{pos:[0,60],rect_size:[1420,320],font_size:27,char_limit:600,placeholder:'',bg_color:'#FFF9EF'});
b.patchComponent(w+'/Form/Body','MOD.Core.TextGUIRendererInputComponent',{LineType:2,AutoClear:false});
b.patchComponent(w+'/Form/Body','MOD.Core.TextGUIRendererComponent',{Font:'Maple',FontColor:{r:.28,g:.20,b:.14,a:1},IsRichText:false,IsLocalizationKey:false,VerticalAlignment:256,HorizontalAlignment:1});
text(w+'/Form/IncidentLabel',[-570,-155],[280,72],26);
b.patchComponent(w+'/Form/IncidentLabel','MOD.Core.TextGUIRendererComponent',{VerticalAlignment:512});
b.textInput(w+'/Form/IncidentTime',{pos:[150,-155],rect_size:[1120,72],font_size:25,char_limit:80,placeholder:'',bg_color:'#FFF9EF'});
b.patchComponent(w+'/Form/IncidentTime','MOD.Core.TextGUIRendererInputComponent',{LineType:0,AutoClear:false,Text:'',PlaceHolderColor:{r:.40,g:.35,b:.30,a:1}});
b.patchComponent(w+'/Form/IncidentTime','MOD.Core.TextGUIRendererComponent',{Font:'Maple',FontColor:{r:.28,g:.20,b:.14,a:1},IsRichText:false,IsLocalizationKey:false,HorizontalAlignment:1,VerticalAlignment:512,Padding:{left:18,right:18,top:0,bottom:0}});
text(w+'/Form/IncidentGuide',[0,-220],[1420,42],23);
b.patch(w+'/Form/IncidentGuide',{enable:false});
b.patchComponent(w+'/Form/IncidentTime','MOD.Core.TextGUIRendererComponent',{BestFit:true,MinSize:18,MaxSize:25});
text(w+'/Form/Guide',[0,-65],[1420,126],23);
button(w+'/Form/Notice',[-210,-169],[1000,60]);
button(w+'/Form/Attach',[-210,-240],[1000,60]);
button(w+'/Form/Details',[-210,-311],[1000,60]);
button(w+'/Form/Submit',[557,-240],[280,130]);
b.patch(w+'/Form/Guide',{enable:false});
b.patch(w+'/Form/Attach',{enable:false});
b.patch(w+'/Form/Notice',{pos:[-180,-280],rect_size:[1060,72]});
b.patchComponent(w+'/Form/Notice','MOD.Core.TextGUIRendererComponent',{HorizontalAlignment:1,Padding:{left:76,right:18,top:0,bottom:0}});
b.button(w+'/Form/Notice/CheckBox','',{pos:[-492,0],rect_size:[52,52],image_ruid:R.inner,bg_color:'#FFF9EF'});
if(b.hasComponent(w+'/Form/Notice/CheckBox/Mark','MOD.Core.TextGUIRendererComponent')) b.removeComponent(w+'/Form/Notice/CheckBox/Mark','MOD.Core.TextGUIRendererComponent');
b.sprite(w+'/Form/Notice/CheckBox/Mark',{pos:[0,0],rect_size:[36,36],image_ruid:R.check,color:'#245A36',raycast:false,enable:false});
b.patch(w+'/Form/Details',{pos:[550,-280],rect_size:[320,72]});
b.patch(w+'/Form/Submit',{pos:[0,-370],rect_size:[340,88]});
// A local overlay blocks the form while the four category options are open.
button(w+'/Form/CategoryMenu',[0,0],[1500,850]);
b.patchComponent(w+'/Form/CategoryMenu','MOD.Core.SpriteGUIRendererComponent',{Color:{r:1,g:1,b:1,a:0}});
b.patchComponent(w+'/Form/CategoryMenu','MOD.Core.ButtonComponent',{Transition:0});
b.patch(w+'/Form/CategoryMenu',{enable:false,display_order:190});
b.panel(w+'/Form/CategoryMenu/List',{pos:[-345,97],rect_size:[470,360],image_ruid:R.inner,color:'#FFFFFF',raycast:true});
['BUG','FEEDBACK','PAYMENT','OTHER'].forEach((name,i)=>{
  const row=w+'/Form/CategoryMenu/List/'+name;
  button(row,[0,132-i*88],[458,88]);
  b.patchComponent(row,'MOD.Core.SpriteGUIRendererComponent',{ImageRUID:{DataId:R.inner},Color:{r:1,g:.98,b:.94,a:1}});
  b.patchComponent(row,'MOD.Core.TextGUIRendererComponent',{FontColor:{r:.28,g:.20,b:.14,a:1},HorizontalAlignment:1,Padding:{left:22,right:18,top:0,bottom:0}});
});
// No title-strip artwork in the disclosure: text, scroll viewport and close
// button have separate bounds. Runtime sizes the card to its rendered text.
b.button(w+'/Form/NoticePopup','',{rect_size:[7680,4320],image_ruid:R.inner,enable:false});
b.patchComponent(w+'/Form/NoticePopup','MOD.Core.ButtonComponent',{Transition:0});
b.patchComponent(w+'/Form/NoticePopup','MOD.Core.SpriteGUIRendererComponent',{Color:{r:1,g:1,b:1,a:0}});
b.patch(w+'/Form/NoticePopup',{display_order:200});
b.panel(w+'/Form/NoticePopup/Card',{rect_size:[1200,328],image_ruid:R.inner,color:'#FFF9EF',raycast:true});
// Consume clicks on the card itself; only the surrounding overlay dismisses it.
b.upsertComponent(w+'/Form/NoticePopup/Card','MOD.Core.ButtonComponent',{Enable:true,Transition:0});
text(w+'/Form/NoticePopup/Card/Title',[0,200],[1140,44],30);
b.patch(w+'/Form/NoticePopup/Card/Title',{enable:false});
b.scrollLayout(w+'/Form/NoticePopup/Card/Content',{pos:[0,0],rect_size:[1140,280],layout_type:1,spacing:0,use_scroll:true,v_scroll_dir:3,scroll_bar_visible:2,padding:[0,0,0,0]});
text(w+'/Form/NoticePopup/Card/Content/Text',[0,0],[1100,280],26);
if(b.find(w+'/Form/NoticePopup/Card/Close')) b.remove(w+'/Form/NoticePopup/Card/Close');
b.empty(w+'/Inbox',{rect_size:[1520,780],enable:false});
for(let i=1;i<=5;i++)button(w+'/Inbox/Row'+i,[-536,299-(i-1)*124],[420,106]);
button(w+'/Inbox/Refresh',[-646,-313],[210,76]);
button(w+'/Inbox/Next',[-418,-313],[210,76]);
b.panel(w+'/Inbox/DetailCard',{pos:[218,68],rect_size:[1015,595],color:'#FFF9EF',raycast:true});
b.scrollLayout(w+'/Inbox/Details',{pos:[218,68],rect_size:[990,570],layout_type:1,spacing:0,use_scroll:true,v_scroll_dir:3,padding:[12,12,8,8]});
text(w+'/Inbox/Details/Text',[0,0],[950,1600],24);
button(w+'/Inbox/Inspect',[-20,-313],[440,76]);
button(w+'/Inbox/CaseExport',[480,-313],[440,76]);
b.patch(w+'/Inbox/Details',{pos:[218,111],rect_size:[990,484]});
for(const [name,x] of [['Reference',-25],['Purchase',470]]) {
  b.textInput(w+'/Inbox/'+name,{pos:[x,-207],rect_size:[474,60],font_size:22,char_limit:120,bg_color:'#FFF9EF'});
  b.patchComponent(w+'/Inbox/'+name,'MOD.Core.TextGUIRendererInputComponent',{AutoClear:false});
}
b.panel(w+'/Inbox/Export',{pos:[218,68],rect_size:[1015,595],color:'#FFF9EF',raycast:true,enable:false});
text(w+'/Inbox/Export/Hint',[0,235],[950,86],22);
b.textInput(w+'/Inbox/Export/Text',{pos:[0,5],rect_size:[950,355],font_size:20,char_limit:16000,bg_color:'#FFFFFF'});
b.patchComponent(w+'/Inbox/Export/Text','MOD.Core.TextGUIRendererInputComponent',{LineType:2,AutoClear:false});
b.patchComponent(w+'/Inbox/Export/Text','MOD.Core.TextGUIRendererComponent',{IsRichText:false,IsLocalizationKey:false,HorizontalAlignment:1,VerticalAlignment:256});
for(const [name,x] of [['Back',-320],['Prev',0],['Next',320]])button(w+'/Inbox/Export/'+name,[x,-240],[290,72]);
require('./lib/support_screen_shells.cjs').supportShell(b);
b.write(file,{bind:{mlua:'RootDesk/MyDesk/Support/UI/SupportInquiryUILogic.mlua',props:{ScreenRoot:'ScreenRoot'}}});
const home=UIBuilder.read('ui/HeadquartersUI.ui');
const base='ScreenRoot/Window/';
home.button(base+'SupportButton','ui.support.title',{pos:[622,-39.280575539568346],rect_size:[158,93.76978417266187],font_size:26,is_localization_key:true});
for(const c of ['SpriteGUIRendererComponent','ButtonComponent'])home.upsertComponent(base+'SupportButton','MOD.Core.'+c,home.getComponent(base+'AdminButton','MOD.Core.'+c));
home.patchComponent(base+'SupportButton','MOD.Core.TextGUIRendererComponent',{Font:'Maple',IsLocalizationKey:true,Text:'ui.support.title',FontColor:{r:1,g:1,b:1,a:1},BestFit:true,MinSize:20,MaxSize:26});
require('./lib/home_support_button.cjs').applyHomeSupportButton(home);
home.write('ui/HeadquartersUI.ui');
const admin=UIBuilder.read('ui/OperationsAdminUI.ui');
const ap='ScreenRoot/SafeArea/Window/';
admin.button(ap+'SupportInboxButton','ui.support.inbox',{pos:[660,353],rect_size:[260,64],font_size:26,image_ruid:R.button,is_localization_key:true});
admin.patch(ap+'StatusText',{pos:[-150,353],rect_size:[1140,36]});
require('./lib/support_screen_shells.cjs').operationsShell(admin);
admin.write('ui/OperationsAdminUI.ui',{bind:{mlua:'RootDesk/MyDesk/Operator/UI/OperationsAdminUILogic.mlua',props:{SupportInboxButton:ap+'SupportInboxButton'}}});
