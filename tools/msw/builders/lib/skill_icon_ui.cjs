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
 b.sprite(p+'/CountBackground',{image_ruid:flat,sprite_type:0,color:'#000000',raycast:false,enable:false});
 b.text(p+'/Count','',{bold:true,color:'#FFFFFF',alignment:4});
 fitStackBadge(b,p,size);
 b.patch(p+'/CountBackground',{display_order:40});b.patch(p+'/Count',{display_order:41});
}
function fitStackBadge(b,p,size){
 // Half the icon width by one third of its height covers exactly one sixth of its area.
 const icon=b.getComponent(p+'/Icon','MOD.Core.UITransformComponent');
 const w=icon?.RectSize.x||size,h=icon?.RectSize.y||size;
 const badge=[w/2,h/3],pos=[-(size-w)/2,(size-h)/2];
 for(const name of ['CountBackground','Count'])b.patch(p+'/'+name,{anchor:'bottom-right',pivot:[1,0],pos,rect_size:badge});
 b.patchComponent(p+'/Count',T,{Padding:{left:0,right:0,top:0,bottom:0},Font:'Maple',FontStyle:1,
   FontColor:{r:1,g:1,b:1,a:1},HorizontalAlignment:2,VerticalAlignment:512,
   FontSize:badge[1]*1.5,BestFit:true,MinSize:4,MaxSize:badge[1]*1.5,SizeFit:false,Overflow:2,OutlineWidth:0,Underlay:false});
}
module.exports={cooldown,stackBadge,fitStackBadge};
