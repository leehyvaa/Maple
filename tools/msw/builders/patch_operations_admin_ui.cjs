// Reapply after build_priority2_ui_suite.cjs. Existing control UUIDs remain stable.
const fs = require('node:fs');
const { UIBuilder } = require('./lib/project_ui_builder.cjs');
const { R } = require('./lib/dungeon_explorers_theme.cjs');
const b = UIBuilder.read('ui/OperationsAdminUI.ui');
const w = 'ScreenRoot/SafeArea/Window', e = w + '/Content/Editor';
const bindings = new Map();
// Repair dynamic copy without reauthoring Maker-normalized layout/renderer values.
const dynamicLabelsOnly = process.argv.includes('--dynamic-labels-only');
const dynamicLabels = Array.from({length:7}, (_,i) => e+'/Label'+i);
function label(path, key, pos, size, font=25) {
  const localized = key !== null;
  const text = localized ? 'ui.p2.admin2.'+key : '';
  b.text(path, text, {anchor:'center',pivot:[.5,.5],pos,rect_size:size,size:font,color:'#503A27',alignment:3,is_localization_key:localized});
  b.patchComponent(path,'MOD.Core.TextGUIRendererComponent',{Font:'Maple',BestFit:true,MinSize:21,MaxSize:font,Overflow:2});
  if (localized) bindings.set('/ui/OperationsAdminUI/'+path,text);
}
function button(path,key,pos,size=[270,88]) {
  b.button(path,'ui.p2.admin2.'+key,{anchor:'center',pivot:[.5,.5],pos,rect_size:size,font_size:26,image_ruid:R.button,color:'#FFF1C8',is_localization_key:true});
  b.patchComponent(path,'MOD.Core.TextGUIRendererComponent',{Font:'Maple',BestFit:true,MinSize:22,MaxSize:26,Overflow:2});
  bindings.set('/ui/OperationsAdminUI/'+path,'ui.p2.admin2.'+key);
}
if (!dynamicLabelsOnly) {
b.patchComponent('ScreenRoot/SafeArea','MOD.Core.UITransformComponent',{OffsetMin:{x:0,y:0},OffsetMax:{x:0,y:0}});
b.patch(w,{pos:[0,0],rect_size:[1720,900]});
b.patch(w+'/Title',{pivot:[.5,.5],pos:[-370,-45],rect_size:[760,64]});
label(w+'/QuickTitle','quick',[-685,290],[240,78],28);
[['Intro','intro'],['Tutorial','tutorial'],['Invasion','invasion']].forEach(([name,key],i)=>button(w+'/'+name,key,[-325+i*370,290],[345,88]));
for(let i=0;i<5;i++) b.patch(w+'/Tab'+(i+1),{anchor:'center',pivot:[.5,.5],pos:[-640+i*320,184],rect_size:[296,88]});
b.patch(w+'/Content',{pos:[0,-101],rect_size:[1610,466]});
b.patch(w+'/Content/Grid',{pos:[-580,0],rect_size:[410,466]});
b.patch(w+'/Content/Grid/Header',{enable:false});
b.patch(w+'/Content/Grid/ItemTemplate',{rect_size:[390,88]});
b.patchComponent(w+'/Content/Grid/ItemTemplate','MOD.Core.TextGUIRendererComponent',{FontSize:23,BestFit:true,MinSize:21,MaxSize:23,IsLocalizationKey:false});
b.patch(e,{pos:[222,0],rect_size:[1136,466]});
b.patch(e+'/BodyText',{anchor:'center',pivot:[.5,.5],pos:[0,194],rect_size:[1060,64]});
b.patchComponent(e+'/BodyText','MOD.Core.TextGUIRendererComponent',{IsLocalizationKey:false,HorizontalAlignment:1,FontSize:24,BestFit:true,MinSize:22,MaxSize:24});
b.patch(e+'/TimezoneText',{enable:false});
for(let i=0;i<7;i++) {
  const y=133-i*52;
  const input=i===0?'KeyInput':i===1?'ValueInput':'Field'+i;
  label(e+'/Label'+i,null,[-392,y],[300,46]);
  b.textInput(e+'/'+input,{pos:[150,y],rect_size:[750,46],font_size:24,placeholder:'',char_limit:i===6?300:80,bg_color:'#EFE2C5'});
  b.patchComponent(e+'/'+input,'MOD.Core.TextGUIRendererInputComponent',{Text:'',AutoClear:false});
  b.patchComponent(e+'/'+input,'MOD.Core.TextGUIRendererComponent',{FontColor:{r:0.22,g:0.16,b:0.1,a:1},FontSize:24});
}
button(e+'/Toggle','on',[150,-127],[750,46]);
button(e+'/ApplyButton','review',[127,-292],[360,88]);
button(e+'/DeleteButton','delete',[-235,-292],[320,88]);
b.patchComponent(e+'/DeleteButton','MOD.Core.SpriteGUIRendererComponent',{ImageRUID:{DataId:R.danger}});
button(e+'/OpenCommandButton','console',[474,-292],[300,88]);
button(w+'/New','new',[-580,-393],[410,88]);
b.patch(w+'/StatusText',{anchor:'center',pivot:[.5,.5],pos:[0,353],rect_size:[1460,36]});
b.patchComponent(w+'/StatusText','MOD.Core.TextGUIRendererComponent',{FontColor:{r:0.48,g:0.27,b:0.12,a:1},Underlay:false,OutlineWidth:0,HorizontalAlignment:1,FontSize:23});
b.patch(w+'/ConfirmPopup',{rect_size:[1140,650]});
b.patch(w+'/ConfirmPopup/Message',{anchor:'center',pivot:[.5,.5],pos:[0,74],rect_size:[1040,426]});
b.patchComponent(w+'/ConfirmPopup/Message','MOD.Core.TextGUIRendererComponent',{IsLocalizationKey:false,FontSize:24,BestFit:true,MinSize:21,MaxSize:24,IsRichText:false});
button(w+'/ConfirmPopup/ConfirmButton','to_console',[220,-250],[400,88]);
b.patch(w+'/ConfirmPopup/CancelButton',{anchor:'center',pivot:[.5,.5],pos:[-220,-250],rect_size:[400,88]});
for(const [name,pos,size] of [['Top',[0,890],[3840,1130]],['Bottom',[0,-890],[3840,1130]],['Left',[-1245,0],[1350,650]],['Right',[1245,0],[1350,650]]]) {
  const p=w+'/ConfirmPopup/DismissOutside'+name;
  if(b.find(p)) b.patch(p,{pos,rect_size:size});
}
}
// ConfigureForm owns these labels at runtime; empty text is not a locale entry.
for (const path of dynamicLabels) {
  b.patchComponent(path,'MOD.Core.TextGUIRendererComponent',{Text:'',IsLocalizationKey:false});
}
require('./lib/support_screen_shells.cjs').operationsShell(b);
b.write('ui/OperationsAdminUI.ui');
const file='RootDesk/MyDesk/Data/Catalogs/LocalizedUIBindingData.csv';
const lines=fs.readFileSync(file,'utf8').trimEnd().split(/\r?\n/);
const rows=new Map(lines.slice(1).map(x=>[x.split(',')[0],x]));
for(const path of [e+'/BodyText',w+'/ConfirmPopup/Message',...dynamicLabels]) rows.delete('/ui/OperationsAdminUI/'+path);
for(const [path,key] of bindings) rows.set(path,path+','+key);
fs.writeFileSync(file,lines[0]+'\n'+[...rows.values()].sort().join('\n')+'\n');
console.log(dynamicLabelsOnly ? 'Operations dynamic labels repaired; layout preserved.' : 'Operations editor authored: named fields, quick tests, review flow.');
