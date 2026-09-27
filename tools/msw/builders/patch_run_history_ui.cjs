const { UIBuilder } = require('./lib/project_ui_builder.cjs');
const { R } = require('./lib/dungeon_explorers_theme.cjs');
const b=UIBuilder.read('ui/HeadquartersUI.ui');
const r='ScreenRoot/Window/ContentRoot/REPORT';
function text(path,pos,size,font=26) {
  b.text(path,'',{anchor:'center',pivot:[.5,.5],pos,rect_size:size,size:font,color:'#493725',alignment:3});
  b.patchComponent(path,'MOD.Core.TextGUIRendererComponent',{Font:'Maple',FontColor:{r:.286,g:.216,b:.145,a:1},IsLocalizationKey:false,
    IsRichText:false,BestFit:false,FontSize:font,Overflow:2,Underlay:false,OutlineWidth:0});
}
b.panel(r,{anchor:'center',pivot:[.5,.5],rect_size:[1488,834],color:'#F8F2E5',raycast:true,enable:false});
text(r+'/Title',[0,360],[1390,60],36);
b.panel(r+'/ListCard',{pos:[-545,0],rect_size:[350,624],color:'#E9DDC4',raycast:true});
for(let i=1;i<=6;i++) {
  b.button(r+'/ListCard/Row'+i,'',{pos:[0,260-(i-1)*104],rect_size:[322,96],font_size:23,image_ruid:R.button,color:'#FFF1C8'});
  b.patchComponent(r+'/ListCard/Row'+i,'MOD.Core.TextGUIRendererComponent',{Font:'Maple',BestFit:false,FontSize:23,IsRichText:false});
}
b.panel(r+'/SummaryCard',{pos:[190,224],rect_size:[1070,176],color:'#EFE2C5',raycast:true});
text(r+'/Body',[190,224],[1000,152],25);
b.panel(r+'/DetailCard',{pos:[190,-101],rect_size:[1070,444],color:'#FFFBF1',raycast:true});
b.scrollLayout(r+'/DetailCard/Scroll',{pos:[0,0],rect_size:[1030,420],layout_type:1,spacing:0,use_scroll:true,v_scroll_dir:3,padding:[12,12,8,8]});
text(r+'/DetailCard/Scroll/Details',[0,0],[990,404],25);
b.patchComponent(r+'/DetailCard/Scroll/Details','MOD.Core.TextGUIRendererComponent',{VerticalAlignment:256});
text(r+'/Page',[190,-365],[1010,48],23);
for(const [name,x]of [['ReportPreviousButton',-635],['ReportNextButton',-455]]) {
  b.patch(r+'/'+name,{anchor:'center',pivot:[.5,.5],pos:[x,-365],rect_size:[160,88]});
  b.patchComponent(r+'/'+name,'MOD.Core.TextGUIRendererComponent',{FontSize:23,BestFit:true,MinSize:21,MaxSize:23});
}
for(const name of ['SummaryCard','DetailCard','ListCard']) b.patch(r+'/'+name,{display_order:10});
for(const name of ['Title','Body','Page','ReportPreviousButton','ReportNextButton']) b.patch(r+'/'+name,{display_order:20});
require('./patch_readable_button_skins.cjs').apply(b, 'HeadquartersUI');
b.write('ui/HeadquartersUI.ui');
