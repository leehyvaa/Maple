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
b.panel('ScreenRoot/Dim',{rect_size:[7680,4320],color:'#000000',image_ruid:R.dim,raycast:true});
b.patchComponent('ScreenRoot/Dim','MOD.Core.SpriteGUIRendererComponent',{Color:{r:0,g:0,b:0,a:.6}});
b.panel(w,{rect_size:[1640,960],image_ruid:R.panel,color:'#FFFFFF',raycast:true});
text(w+'/Title',[-120,416],[1230,62],36);
button(w+'/Close',[695,418],[170,72]);
text(w+'/Status',[0,-427],[1490,70],23);
b.empty(w+'/Form',{rect_size:[1500,780]});
['BUG','FEEDBACK','PAYMENT','OTHER'].forEach((name,i)=>button(w+'/Form/'+name,[-540+i*360,327],[338,72]));
b.textInput(w+'/Form/Body',{pos:[0,164],rect_size:[1420,224],font_size:25,char_limit:600,placeholder:'',bg_color:'#FFF9EF'});
b.patchComponent(w+'/Form/Body','MOD.Core.TextGUIRendererInputComponent',{LineType:2,AutoClear:false});
b.patchComponent(w+'/Form/Body','MOD.Core.TextGUIRendererComponent',{Font:'Maple',FontColor:{r:.28,g:.20,b:.14,a:1},IsRichText:false,IsLocalizationKey:false,VerticalAlignment:256,HorizontalAlignment:1});
text(w+'/Form/Guide',[0,-10],[1420,110],24);
button(w+'/Form/Notice',[-170,-107],[1080,66]);
button(w+'/Form/Attach',[-170,-181],[1080,66]);
button(w+'/Form/Submit',[557,-145],[280,140]);
b.scrollLayout(w+'/Form/Preview',{pos:[0,-304],rect_size:[1420,160],layout_type:1,spacing:0,use_scroll:true,v_scroll_dir:3,padding:[8,8,8,8]});
text(w+'/Form/Preview/Text',[0,0],[1380,1024],22);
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
b.write(file,{bind:{mlua:'RootDesk/MyDesk/Support/UI/SupportInquiryUILogic.mlua',props:{ScreenRoot:'ScreenRoot'}}});
const home=UIBuilder.read('ui/HeadquartersUI.ui');
const base='ScreenRoot/Window/';
home.button(base+'SupportButton','ui.support.title',{pos:[622,-39.280575539568346],rect_size:[158,93.76978417266187],font_size:26,is_localization_key:true});
for(const c of ['SpriteGUIRendererComponent','ButtonComponent'])home.upsertComponent(base+'SupportButton','MOD.Core.'+c,home.getComponent(base+'AdminButton','MOD.Core.'+c));
home.patchComponent(base+'SupportButton','MOD.Core.TextGUIRendererComponent',{Font:'Maple',IsLocalizationKey:true,Text:'ui.support.title',FontColor:{r:1,g:1,b:1,a:1},BestFit:true,MinSize:20,MaxSize:26});
home.write('ui/HeadquartersUI.ui');
const admin=UIBuilder.read('ui/OperationsAdminUI.ui');
const ap='ScreenRoot/SafeArea/Window/';
admin.button(ap+'SupportInboxButton','ui.support.inbox',{pos:[660,353],rect_size:[260,64],font_size:26,image_ruid:R.button,is_localization_key:true});
admin.patch(ap+'StatusText',{pos:[-150,353],rect_size:[1140,36]});
admin.write('ui/OperationsAdminUI.ui',{bind:{mlua:'RootDesk/MyDesk/Operator/UI/OperationsAdminUILogic.mlua',props:{SupportInboxButton:ap+'SupportInboxButton'}}});
