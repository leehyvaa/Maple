'use strict';
// Reusable authoring for the shared five-star ability/potential sprite contract.
const {UIBuilder}=require('../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');
const gold='7102777f94964bd4802c8156f51fe615';
const outline='03dd6424b4bf4562a370392b38900db8';
const spriteType='MOD.Core.SpriteGUIRendererComponent';
function rating(b,path,{pos=[0,0],size=24,gap=2,anchor='middle-center',details=false,label=false}={}) {
  const width=size*5+gap*4;
  b.empty(path,{anchor,pos,rect_size:[width,details?size+46:size],enable:false});
  for(let i=1;i<=5;i++){
    const star=path+'/Star'+i;
    b.sprite(star,{anchor:'middle-center',pos:[(i-3)*(size+gap),0],rect_size:[size,size],image_ruid:outline,
      sprite_type:0,color:{r:0.22,g:0.27,b:0.35,a:1},raycast:false});
    for(const [name,ruid] of [['Unavailable',gold],['Potential',outline],['Current',gold]]) {
      const p=star+'/'+name;
      b.sprite(p,{anchor:'middle-center',pos:[0,0],rect_size:[size,size],image_ruid:ruid,
        sprite_type:3,fill_method:0,color:'#FFFFFF',raycast:false,enable:false});
      b.patchComponent(p,spriteType,{FillOrigin:name==='Unavailable'?1:0,FillAmount:0,PreserveSprite:0,
        Color:name==='Unavailable'?{r:.24,g:.24,b:.24,a:1}:name==='Potential'?{r:.45,g:.52,b:.62,a:1}:{r:1,g:1,b:1,a:1}});
      b.patch(p,{display_order:name==='Unavailable'?1:name==='Potential'?2:3});
    }
  }
  if(label) b.text(path+'/Label','ui.character.rating.label',{pos:[0,size/2+13],rect_size:[360,20],size:17,color:'#DCE5F4'});
  if(details) b.text(path+'/Values','',{pos:[0,-size/2-12],rect_size:[360,22],size:17,color:'#DCE5F4'});
}
function applyContrast(b){
  for(const root of b.listEntities().filter(e=>e.path.endsWith('/AbilityRating'))){
    for(let i=1;i<=5;i++){
      const star=root.path+'/Star'+i;
      const t=b.getComponent(star,'MOD.Core.UITransformComponent');
      b.sprite(star+'/Unavailable',{anchor:'middle-center',pos:[0,0],rect_size:[t.RectSize.x,t.RectSize.y],
        image_ruid:gold,sprite_type:3,fill_method:0,color:{r:.24,g:.24,b:.24,a:1},raycast:false,enable:false});
      b.patchComponent(star+'/Unavailable',spriteType,{FillOrigin:1,FillAmount:0,PreserveSprite:0});
      b.patch(star+'/Unavailable',{display_order:1});
      b.patch(star+'/Potential',{display_order:2});
      b.patchComponent(star+'/Potential',spriteType,{Color:{r:.45,g:.52,b:.62,a:1}});
      b.patch(star+'/Current',{display_order:3});
    }
  }
}
if(process.argv.includes('--contrast-only')){
  for(const name of ['ExpeditionMaintenanceUI','ExpeditionDispatchUI','LeagueEntryUI','TransferMarketUI','FacilityManagementUI']){
    const file='ui/'+name+'.ui';const b=UIBuilder.read(file);applyContrast(b);b.write(file);
  }
}else{
function roster(b,parent,y,place){
  // Legacy promotion stars retain their entity IDs but stay hidden; promotion is explicit text.
  for(let i=1;i<=5;i++) b.patch(parent+'/Star'+i,{enable:false});
  rating(b,parent+'/AbilityRating',place||{anchor:'bottom-center',pos:[0,y],size:20,gap:4});
  b.text(parent+'/PromotionLabel','',{anchor:'top-left',pos:[8,-8],rect_size:[64,24],size:15,color:'#C7D2EC'});
}
{
  const file='ui/ExpeditionMaintenanceUI.ui',b=UIBuilder.read(file),root='ScreenRoot/Window';
  const cell=root+'/Gallery/RosterGrid/Template';
  const card=b.find(cell+'/MotionContent') ? cell+'/MotionContent' : cell;
  b.patch(card+'/Avatar',{pos:[0,30],rect_size:[158,120]});
  b.patch(card+'/Avatar/Portrait',{rect_size:[118,118]});
  b.patch(card+'/Band',{pos:[0,-68],rect_size:[164,74]});
  b.patch(card+'/Band/Name',{pos:[0,22],rect_size:[150,26]});
  b.patch(card+'/Band/Promotion',{pos:[0,2],rect_size:[150,18]});
  b.patchComponent(card+'/Band/Promotion','MOD.Core.TextGUIRendererComponent',{FontSize:15});
  b.patch(card+'/Instructor',{pos:[0,-22]});
  rating(b,card+'/AbilityRating',{pos:[0,-92],size:18,gap:2});
  b.patch(root+'/Gallery/Quick/Avatar',{pos:[0,243],rect_size:[350,190]});
  rating(b,root+'/Gallery/Quick/AbilityRating',{pos:[0,112],size:26,gap:4,details:true,label:true});
  rating(b,root+'/CharacterTab/AvatarPanel/AbilityRating',{pos:[-628,334],size:32,gap:5,details:true,label:true});
  b.write(file);
}
{
  const file='ui/ExpeditionDispatchUI.ui',b=UIBuilder.read(file),root='ScreenRoot/Window/Content/MembersStep';
  // Horizontal card: stars sit under the name column, not across the avatar (patch_dispatch_member_card_stars.cjs).
  roster(b,root+'/MemberScroll/ItemTemplate',6,{anchor:'middle-center',pos:[64,-36],size:20,gap:4});
  const detail=root+'/SelectedDetailPanel';
  rating(b,detail+'/AbilityRating',{pos:[0,-96],size:24,gap:3,details:true});
  b.write(file);
}
{
  const file='ui/LeagueEntryUI.ui',b=UIBuilder.read(file),root='ScreenRoot/Window/ContentRoot/MyPanel';
  roster(b,root+'/MemberScroll/ItemTemplate',5);
  const detail=root+'/SelectedDetailPanel';
  rating(b,detail+'/AbilityRating',{pos:[0,-100],size:24,gap:3,details:true});
  b.write(file);
}
{
  const file='ui/TransferMarketUI.ui',b=UIBuilder.read(file),root='ScreenRoot/Window';
  for(let i=1;i<=6;i++){
    const row=root+'/ListPanel/ListingRow'+i;
    b.patch(row+'/Name',{pos:[100,-4],rect_size:[136,40]});
    rating(b,row+'/AbilityRating',{anchor:'top-left',pos:[120,-62],size:18,gap:2});
  }
  const detail=root+'/DetailPanel';
  rating(b,detail+'/AbilityRating',{anchor:'top-left',pos:[332,-270],size:22,gap:3,details:false});
  b.patch(detail+'/InfoScroll',{pos:[24,-300],rect_size:[432,140]});
  b.write(file);
}
{
  const file='ui/FacilityManagementUI.ui',b=UIBuilder.read(file),root='ScreenRoot/Window/ScoutRevealOverlay';
  rating(b,root+'/StatsText/AbilityRating',{pos:[0,220],size:36,gap:6});
  b.patchComponent(root+'/StatsText','MOD.Core.TextGUIRendererComponent',{Padding:{left:0,right:0,top:100,bottom:0}});
  b.write(file);
}
}
