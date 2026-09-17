const {UIBuilder}=require('../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');
const {R}=require('./lib/dungeon_explorers_theme.cjs');
const b=UIBuilder.read('ui/ExpeditionMaintenanceUI.ui'), h=UIBuilder.read('ui/HeadquartersUI.ui');
const W='ScreenRoot/Window', H=W+'/ContentRoot/HOME', T='MOD.Core.TextGUIRendererComponent', X='MOD.Core.UITransformComponent';
h.button(H+'/WarehouseButton','창고',{pos:[-123,-468],rect_size:[234,120],font_size:30,color:'#26324A',bg_color:'#FFFFFF',image_ruid:R.button});
h.upsertComponent(H+'/WarehouseButton','MOD.Core.SpriteGUIRendererComponent',h.getComponent(H+'/TransferMarketButton','MOD.Core.SpriteGUIRendererComponent'));
h.patch(H+'/TransferMarketButton',{pos:[420,184],rect_size:[184,84]});
h.patchComponent(H+'/TransferMarketButton',T,{FontSize:26,BestFit:true,MinSize:22,MaxSize:26});
h.patchComponent(H+'/WarehouseButton',T,{Font:'Maple'});
for(const [target,source] of [['WarehouseButton','ShopButton'],['TransferMarketButton','AllianceButton']]) {
 const current=h.getComponent(H+'/'+target,T);h.upsertComponent(H+'/'+target,T,{...h.getComponent(H+'/'+source,T),Text:current.Text});
}
h.write('ui/HeadquartersUI.ui');
function rect(p,x,y,w,h){b.patch(p,{anchor:'center',pivot:[.5,.5],pos:[x,y],rect_size:[w,h]});}
function font(p,size){b.patchComponent(p,T,{Font:'Maple',FontColor:{r:.286,g:.216,b:.145,a:1},FontSize:size,BestFit:false,Underlay:false,OutlineWidth:0});}
function btn(p,label,x,y,w=220){b.button(p,label,{pos:[x,y],rect_size:[w,88],font_size:26,color:'#FFF1C8',image_ruid:R.button});b.patchComponent(p,T,{Font:'Maple',BestFit:true,MinSize:22,MaxSize:26});b.patchComponent(p,'MOD.Core.SpriteGUIRendererComponent',{Color:{r:1,g:1,b:1,a:1}});}
b.empty(W+'/WarehouseTabs',{pos:[0,350],rect_size:[1488,88],enable:false});
for(const [i,key,label] of [[0,'WEAPON','무기'],[1,'ARMOR','방어구'],[2,'ACCESSORY','장신구'],[3,'CONSUMABLE','소모품'],[4,'MATERIAL','재료'],[5,'SKILL_STONE','스킬석']])btn(W+'/WarehouseTabs/'+key,label,-620+i*248,0,232);
btn(W+'/WarehouseCharacterButton','대원 선택',-230,-426,500);b.patch(W+'/WarehouseCharacterButton',{enable:false});
b.panel(W+'/WarehousePickerDim',{anchor:'stretch',color:'#000000',alpha:0.6,raycast:true,enable:false});
b.upsertComponent(W+'/WarehousePickerDim','MOD.Core.ButtonComponent',{Enable:true});
b.patch(W+'/WarehousePickerDim',{display_order:1198});
b.patch(W+'/CharacterRail',{display_order:1199});
for(const tab of ['EquipmentTab','GrowthItemsTab'])rect(W+'/'+tab,0,-30,1488,720);
const E=W+'/EquipmentTab', G=W+'/GrowthItemsTab';
rect(E+'/EquipmentGridPanel',-230,20,1008,620);b.patch(E+'/EquipmentGridPanel/CategoryBar',{enable:false});
rect(E+'/EquipmentGridPanel/EquipmentGrid',0,0,994,600);
rect(G+'/StorageGridPanel',-230,20,1008,620);rect(G+'/GrowthItemScroll',-230,20,998,600);b.patch(G+'/StorageCategoryBar',{enable:false});
for(const [grid,template] of [[E+'/EquipmentGridPanel/EquipmentGrid','EquipmentGridSlot1'],[G+'/GrowthItemScroll','GrowthItemSlot1']]){
 b.patchComponent(grid,'MOD.Core.GridViewComponent',{FixedCount:8,FixedType:0,CellSize:{x:112,y:112},Spacing:{x:10,y:10},Padding:{left:8,right:8,top:8,bottom:8}});
 rect(grid+'/'+template,0,0,112,112);rect(grid+'/'+template+'/MotionContent',0,0,112,112);
 rect(grid+'/'+template+'/MotionContent/Icon',0,4,84,84);
}
rect(E+'/EquipmentGridPanel/EquipmentGrid/EquipmentGridSlot1/MotionContent/OwnerLabel',0,-44,104,20);
rect(E+'/CurrentPanel',530,65,400,530);rect(E+'/CurrentPanel/Title',0,215,360,70);font(E+'/CurrentPanel/Title',26);
rect(E+'/CurrentPanel/EquipmentText',0,150,350,80);font(E+'/CurrentPanel/EquipmentText',22);
rect(E+'/ItemInfoText',530,20,350,290);font(E+'/ItemInfoText',24);b.patch(E+'/DamageReductionText',{enable:false});
for(const [name,x,y] of [['EquipButton',425,-252],['UnequipButton',425,-252],['EngravingButton',635,-252],['DismantleButton',530,-350]])rect(E+'/'+name,x,y,name==='DismantleButton'?390:190,88);
rect(E+'/ConfirmPopup',0,0,660,330);
rect(G+'/GrowthItemTooltip',530,0,400,650);rect(G+'/GrowthItemTooltip/DescText',0,-30,350,260);font(G+'/GrowthItemTooltip/DescText',24);
rect(G+'/GrowthItemTooltip/IconBox',0,160,130,130);rect(G+'/GrowthItemTooltip/UseActionButton',0,-265,350,88);font(G+'/GrowthItemTooltip',26);
rect(G+'/StorageEmptyText',-230,20,850,88);font(G+'/StorageEmptyText',26);
b.patch(W+'/TabBar/EquipmentTabButton',{enable:false});b.patch(W+'/TabBar/GrowthItemsTabButton',{enable:false});
for(const [i,name]of ['CharacterTabButton','InstructorTabButton','GrowthTabButton','SpecialTabButton'].entries())rect(W+'/TabBar/'+name,-330+i*220,0,200,88);
b.text(E+'/EquipmentGridPanel/EmptyText','보유한 아이템이 없습니다.',{pos:[0,0],rect_size:[850,88],size:26,color:'#493725',enable:false});
font(E+'/EquipmentGridPanel/EmptyText',26);
b.patch(W+'/CloseButton/BackArrow',{enable:false});
b.patchComponent(W+'/CloseButton',T,{Text:'<',IsRichText:false,IsLocalizationKey:false,Font:'Maple',FontSize:52,BestFit:false});
b.write('ui/ExpeditionMaintenanceUI.ui');
