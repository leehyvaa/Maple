'use strict';
const flat='c26a3cc43a2347979a54ad4d35292271';
const S='MOD.Core.SpriteGUIRendererComponent',T='MOD.Core.TextGUIRendererComponent';
function cooldown(b,p,size){
 b.sprite(p+'/Cooldown',{rect_size:[size,size],image_ruid:flat,sprite_type:3,fill_method:4,color:{r:0,g:0,b:0,a:.68},raycast:false,enable:false});
 b.patchComponent(p+'/Cooldown',S,{FillOrigin:2,FillClockWise:false,FillAmount:0});
 b.text(p+'/CooldownText','',{rect_size:[size,size],size:Math.min(26,size*.5),bold:true,color:'#FFFFFF',outline:true,outline_color:'#000000',outline_width:.25,alignment:4});
 b.patch(p+'/Cooldown',{display_order:30});b.patch(p+'/CooldownText',{display_order:31});
}
function stackBadge(b,p,size){
 b.sprite(p+'/CountBackground',{anchor:'bottom-right',pivot:[1,0],pos:[0,0],rect_size:[Math.min(size,34),25],image_ruid:flat,sprite_type:0,color:'#000000',raycast:false,enable:false});
 b.text(p+'/Count','',{anchor:'bottom-right',pivot:[1,0],pos:[0,0],rect_size:[Math.min(size,34),25],size:24,bold:true,color:'#FFFFFF',alignment:4,outline:true,outline_color:'#000000',outline_width:.15});
 b.patchComponent(p+'/Count',T,{Padding:{left:0,right:0,top:0,bottom:0},Font:'Maple',BestFit:true,MinSize:20,MaxSize:24});
 b.patch(p+'/CountBackground',{display_order:40});b.patch(p+'/Count',{display_order:41});
}
module.exports={cooldown,stackBadge};
