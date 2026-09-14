const {UIBuilder}=require('../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');
const {R}=require('./lib/dungeon_explorers_theme.cjs');
const b=UIBuilder.read('ui/ExpeditionMaintenanceUI.ui'), shop=UIBuilder.read('ui/ShopUI.ui'), dispatch=UIBuilder.read('ui/ExpeditionDispatchUI.ui');
const W='ScreenRoot/Window', S='MOD.Core.SpriteGUIRendererComponent', T='MOD.Core.TextGUIRendererComponent';
function label(p,text,pos,size,font=26,color='#493725'){b.text(p,text,{pos,rect_size:size,size:font,color});b.patchComponent(p,T,{Font:'Maple',IsRichText:false,BestFit:false});}
function button(p,text,pos,size=[220,88]){b.button(p,text,{pos,rect_size:size,font_size:26,image_ruid:R.button,color:'#FFF1C8'});b.patchComponent(p,S,{Color:{r:1,g:1,b:1,a:1}});b.patchComponent(p,T,{Font:'Maple'});}
const C=W+'/GrowthItemsTab/GrowthItemScroll/GrowthItemSlot1/MotionContent';
label(C+'/Quantity','',[0,0],[100,100],26,'#FFFFFF');b.patchComponent(C+'/Quantity',T,{HorizontalAlignment:4,VerticalAlignment:1024,Underlay:true,UnderlayColor:{r:0,g:0,b:0,a:1},OutlineWidth:.15});b.patch(C+'/Quantity',{display_order:100});
b.patchComponent(C,T,{Text:''});
b.upsertComponent(W+'/EquipmentTab/EquipmentGridPanel',S,b.getComponent(W+'/GrowthItemsTab/StorageGridPanel',S));
b.patchComponent(W+'/GrowthItemsTab/GrowthItemTooltip',S,{ImageRUID:b.getComponent(W+'/EquipmentTab/CurrentPanel',S).ImageRUID,Color:{r:1,g:1,b:1,a:1}});
b.empty(W+'/WarehouseHeader',{anchor:'top-center',pivot:[.5,1],pos:[0,0],rect_size:[1920,128],enable:false});
b.upsertComponent(W+'/WarehouseHeader',S,shop.getComponent('ScreenRoot/Window/HeaderBar',S));b.patch(W+'/WarehouseHeader',{display_order:2});
b.patch(W+'/Title',{display_order:1100});
b.line(W+'/CloseButton/BackMark',{rect_size:[44,44],points:[{pos:[12,20],width:7,color:'#FFF1C8'},{pos:[-10,0],width:7,color:'#FFF1C8'},{pos:[12,-20],width:7,color:'#FFF1C8'}]});b.patch(W+'/CloseButton/BackMark',{display_order:2000});b.patchComponent(W+'/CloseButton/BackMark','MOD.Core.LineGUIRendererComponent',{IsFlexible:false});b.patchComponent(W+'/CloseButton',T,{Text:''});
for(const [i,key]of ['WEAPON','ARMOR','ACCESSORY'].entries()){
 const p=W+'/CharacterTab/AvatarPanel/Equipment'+key;
 button(p,'',[-200,105-i*120],[112,112]);b.sprite(p+'/Icon',{pos:[0,10],rect_size:[76,76],color:'#FFFFFF',enable:false});label(p+'/Plus','+',[0,10],[76,76],44,'#FFF1C8');label(p+'/SlotLabel',['무기','방어구','장신구'][i],[0,-42],[104,24],18,'#FFF1C8');
}
b.patch(W+'/CharacterTab/AvatarPanel/CharacterAvatar',{pos:[65,-106]});
b.patch(W+'/CharacterTab/AvatarPanel/MasteryOpenButton',{pos:[224,208]});
b.patch(W+'/CharacterTab/AvatarPanel/Personality',{pos:[65,-170],rect_size:[390,52]});
b.patch(W+'/CharacterTab/AvatarPanel/Personality/Label',{rect_size:[374,42]});
b.patch(W+'/CharacterTab/AvatarPanel/SkillHeading',{pos:[0,-214],rect_size:[530,32]});
b.patch(W+'/CharacterTab/AvatarPanel/SkillBoxContainer',{pos:[0,-266]});
const D='ScreenRoot/ItemDialogs';b.empty(D,{anchor:'stretch',enable:false});b.patch(D,{display_order:1800});
function modal(p,w,h){b.empty(p,{anchor:'stretch',enable:false});b.panel(p+'/Dim',{anchor:'stretch',color:'#000000',alpha:.6,raycast:true});b.upsertComponent(p+'/Dim','MOD.Core.ButtonComponent',{Enable:true});b.panel(p+'/Window',{rect_size:[w,h],image_ruid:R.paper,color:'#FFFFFF',raycast:true});b.patch(p+'/Window',{display_order:1});}
modal(D+'/Picker',1440,820);let P=D+'/Picker/Window';label(P+'/Title','',[0,350],[1200,62],34);button(P+'/Close','X',[658,352],[88,88]);button(P+'/Confirm','확인',[550,-344]);button(P+'/Unequip','장착 해제',[-550,-344]);label(P+'/Status','',[0,-254],[1260,62],24);
b.gridView(P+'/CharacterGrid',{pos:[0,42],rect_size:[1300,526],fixed_count:5,cell_size:[244,240],spacing:[12,12],padding:[8,8,8,8]});
button(P+'/CharacterGrid/Template','',[0,0],[244,240]);
const A=P+'/CharacterGrid/Template/Avatar';b.empty(A,{pos:[0,25],rect_size:[190,164]});
for(const type of ['MOD.Core.AvatarGUIRendererComponent','MOD.Core.CostumeManagerComponent'])b.upsertComponent(A,type,dispatch.getComponent('ScreenRoot/Window/Content/MembersStep/MemberScroll/ItemTemplate/Avatar',type));
label(P+'/CharacterGrid/Template/Name','',[0,-85],[230,46],24,'#FFF1C8');
b.gridView(P+'/EquipmentGrid',{pos:[0,42],rect_size:[1300,526],fixed_count:8,cell_size:[144,144],spacing:[16,16],padding:[8,8,8,8]});
const E=P+'/EquipmentGrid/Template';button(E,'',[0,0],[144,144]);b.panel(E+'/MotionContent',{rect_size:[144,144],color:'#FFFFFF',image_ruid:R.itemSlot});b.sprite(E+'/MotionContent/Icon',{rect_size:[104,104],pos:[0,8],color:'#FFFFFF'});label(E+'/MotionContent/OwnerLabel','',[0,-58],[138,24],20,'#FFFFFF');
modal(D+'/Confirm',760,330);P=D+'/Confirm/Window';label(P+'/Message','',[0,52],[680,140],28);button(P+'/Cancel','취소',[-150,-98]);button(P+'/Confirm','확인',[150,-98]);
b.write('ui/ExpeditionMaintenanceUI.ui');
