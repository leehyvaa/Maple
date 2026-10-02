const fs=require('node:fs');
const {UIBuilder}=require('./lib/project_ui_builder.cjs');
const T='MOD.Core.UITransformComponent',S='MOD.Core.SpriteGUIRendererComponent',B='MOD.Core.ButtonComponent',X='MOD.Core.TextGUIRendererComponent',P='MOD.Core.PolygonGUIRendererComponent';
const shop=UIBuilder.read('ui/ShopUI.ui'),ref='ScreenRoot/Window/CloseButton';
const catalog=fs.readFileSync('RootDesk/MyDesk/Shared/UIShell/Screen/UIScreenDismissCatalogLogic.mlua','utf8');
const targets=[];for(const line of catalog.split('\n')){if(!line.includes('size = "L"'))continue;const alias=line.match(/alias = "([^"]*)"/)[1],target=line.match(/target = "([^"]*)"/)[1];if(alias||target)targets.push(alias||target);}
const cache=new Map();function ui(name){if(!cache.has(name))cache.set(name,UIBuilder.read('ui/'+name+'.ui'));return cache.get(name);}
for(const path of targets){const b=ui(path.split('/')[2]);if(!b.find(path))throw Error(path);let sx=1,sy=1,cursor=path.split('/').slice(0,-1).join('/');while(b.find(cursor)){const t=b.getComponent(cursor,T);sx*=t?.UIScale?.x||1;sy*=t?.UIScale?.y||1;cursor=cursor.split('/').slice(0,-1).join('/');}b.upsertComponent(path,S,shop.getComponent(ref,S));b.upsertComponent(path,B,shop.getComponent(ref,B));b.patch(path,{anchor:'top-left',pivot:[.5,.5],pos:[64/sx,-64/sy],rect_size:[88,88]});b.patchComponent(path,T,{UIScale:{x:1/sx,y:1/sy,z:1}});if(b.hasComponent(path,X))b.setComponentEnabled(path,X,false);for(const suffix of ['Icon','BackMark'])if(b.find(path+'/'+suffix))b.patch(path+'/'+suffix,{enable:false});if(!b.find(path+'/BackArrow'))b.empty(path+'/BackArrow',{});b.upsertComponent(path+'/BackArrow',T,shop.getComponent(ref+'/BackArrow',T));b.upsertComponent(path+'/BackArrow',P,shop.getComponent(ref+'/BackArrow',P));b.patch(path+'/BackArrow',{enable:true,display_order:1});}
const b=ui('ExpeditionMaintenanceUI'),W='ScreenRoot/Window/EquipmentTab',D=W+'/CurrentPanel';
b.patch(D,{pos:[530,20],rect_size:[400,620]});b.patch(D+'/Title',{pos:[0,271],rect_size:[364,58]});b.patch(D+'/EquipmentText',{enable:false});b.patch(W+'/ItemInfoText',{enable:false});
b.sprite(D+'/ItemIcon',{pos:[0,186],rect_size:[120,120],color:'#FFFFFF',sprite_type:0});
b.scrollLayout(D+'/StatsScroll',{pos:[0,-18],rect_size:[368,266],layout_type:1,cell_size:[350,900],v_scroll_dir:3,use_scroll:true,spacing:0,padding:[4,4,4,4]});
b.text(D+'/StatsScroll/Body','',{rect_size:[350,900],size:23,color:'#493725',alignment:0});b.patchComponent(D+'/StatsScroll/Body',X,{Font:'Maple',IsRichText:false,BestFit:false});
for(let i=1;i<=3;i++){const p=D+'/Engraving'+i;b.panel(p,{pos:[0,-179-(i-1)*49],rect_size:[366,44],color:'#8C7960',image_ruid:'d7982a45762a4fb2b74cdbecf65dff17'});b.panel(p+'/Fill',{rect_size:[362,40],color:'#FFF3D4',image_ruid:'d7982a45762a4fb2b74cdbecf65dff17'});b.text(p+'/Label','',{rect_size:[346,38],size:21,color:'#493725'});b.patchComponent(p+'/Label',X,{Font:'Maple',IsRichText:false,BestFit:false});}
b.patch(W+'/EngravingButton',{pos:[425,-350],rect_size:[190,88]});b.patch(W+'/DismantleButton',{pos:[635,-350],rect_size:[190,88]});b.patchComponent(W+'/DismantleButton',S,{ImageRUID:shop.getComponent(ref,S).ImageRUID,Color:{r:.72,g:.19,b:.17,a:1}});b.patchComponent(W+'/DismantleButton',X,{FontColor:{r:1,g:1,b:1,a:1}});

// Attack type belongs beside the title; hover explanation stays below the badge.
const A=D+'/AttackTypeBadge',H=A+'/Tooltip';
b.text(D+'/EquipmentLevel','',{pos:[-147,271],rect_size:[82,48],size:23,color:'#493725'});b.patchComponent(D+'/EquipmentLevel',X,{Font:'Maple',IsRichText:false});
b.patch(D+'/Title',{pos:[0,271],rect_size:[230,58]});
b.panel(A,{pos:[144,271],rect_size:[54,48],color:'#2B3650',image_ruid:'d7982a45762a4fb2b74cdbecf65dff17',raycast:true,enable:false});
b.upsertComponent(A,'MOD.Core.UITouchReceiveComponent');
b.text(A+'/Label','P',{rect_size:[54,48],size:28.8,color:'#FFF3D4'});b.patchComponent(A+'/Label',X,{Font:'Maple',IsRichText:false});b.patch(A,{display_order:50});
b.panel(H,{anchor:'bottom-right',pivot:[1,1],pos:[0,-6],rect_size:[1000,62],color:'#2B3650',image_ruid:'d7982a45762a4fb2b74cdbecf65dff17',enable:false});
b.text(H+'/Label','',{rect_size:[968,54],size:24,color:'#FFF3D4'});b.patchComponent(H+'/Label',X,{Font:'Maple',IsRichText:false,BestFit:false});b.patch(D,{display_order:20});
for(const c of ['ScreenRoot/Window/EquipmentTab/EquipmentGridPanel/EquipmentGrid/EquipmentGridSlot1/MotionContent','ScreenRoot/ItemDialogs/Picker/Window/EquipmentGrid/Template/MotionContent']) {
 const p=c+'/LevelBadge';
 b.panel(p,{anchor:'top-left',pivot:[0,1],pos:[7,-7],rect_size:[60,28],color:{r:.12,g:.16,b:.23,a:.88},image_ruid:'d7982a45762a4fb2b74cdbecf65dff17'});
 b.patch(p,{display_order:50});
 b.text(p+'/Label','Lv.1',{rect_size:[56,28],size:20,bold:true,color:'#FFFFFF',bestfit:true,min_size:16,max_size:20});
 b.patchComponent(p+'/Label',X,{Font:'Maple',IsRichText:false});
}
require('./lib/equipment_optimization_ui.cjs').applyEquipmentOptimizationUi(b);
for(const [name,b]of cache)b.write('ui/'+name+'.ui');console.log('Unified '+targets.length+' back buttons');
