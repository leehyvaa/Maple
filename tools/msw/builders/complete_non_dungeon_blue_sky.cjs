"use strict";
const fs=require('node:fs'),path=require('node:path');
const {UIBuilder}=require('../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');
const {apply,targets,isThemeTarget}=require('./patch_non_dungeon_blue_sky.cjs');
const {polish,groups:polishGroups}=require('./lib/blue_sky_polish.cjs');
const {readCsv}=require('./dataset_generation_support.cjs');
const {assetReferences,resolverMlua}=require('./lib/presentation_asset_refs.cjs');
const {cards:sharedSkillCards}=require('./patch_shared_skill_tooltips.cjs');
const sharedSkillCardRoots=new Map(sharedSkillCards.map(([group,card])=>[group,'/ui/'+group+'/'+card]));
const {migrate:useSliceSafeButtons}=require('./migrate_slice_safe_buttons.cjs');
const root=path.resolve(__dirname,'../../..');
const S='MOD.Core.SpriteGUIRendererComponent',T='MOD.Core.TextGUIRendererComponent',B='MOD.Core.ButtonComponent';
const extra=['HeadquartersUI','ExpeditionMaintenanceUI','CharacterDetailUI','ExpeditionDispatchUI','FacilityManagementUI','QuestAchievementUI','ShopUI','TransferMarketUI','OperationsAdminUI'];
const shared=['PopupGroup','ToastGroup','TutorialGroup','DialogUI','RuleCodexUI','SkillChoiceUI','SkillLoadoutUI','OperatorCommandConsoleUI','GMMessageBannerUI','MotionOverlayGroup'];
const blue=require('../../../Docs/Assets/HomeBlueSoftVolumeAssets.json');
const r=Object.fromEntries(blue.assets.map(a=>[a.id,a.ruid]));
function shape(b,p){
 const s=b.getComponent(p,S),t=b.getComponent(p,T),button=b.getComponent(p,B);
 const x={};
 if(s)x.s={ruid:s.ImageRUID?.DataId||'',color:s.Color,type:s.Type,outline:s.Outline,shadow:s.DropShadow,scale:s.LocalScale,position:s.LocalPosition};
 if(t)x.t={font:t.Font,color:t.FontColor,size:t.FontSize,outline:t.OutlineWidth,underlay:t.Underlay,horizontal:t.HorizontalAlignment,vertical:t.VerticalAlignment,bestfit:t.BestFit,min:t.MinSize,max:t.MaxSize};
 const legacy=b.getComponent(p,'MOD.Core.TextComponent');
 if(legacy)x.l={font:legacy.Font,color:legacy.FontColor,size:legacy.FontSize,outline:legacy.UseOutLine,shadow:legacy.DropShadow};
 if(button)x.b={transition:button.Transition,colors:button.Colors};
 const u=b.getComponent(p,'MOD.Core.UITransformComponent');
 if(u)x.u={anchor:u.AlignmentOption,min:u.AnchorsMin,max:u.AnchorsMax,pivot:u.Pivot,pos:u.anchoredPosition,size:u.RectSize,scale:u.UIScale};
 const recycler=b.getComponent(p,'script.RecycleScrollView');
 if(recycler)x.recycler={alignment:recycler.ChildAlignmentType,padding:recycler.Padding||{x:0,y:0,z:0,w:0},spacing:recycler.Spacing||{x:0,y:0}};
 return x;
}
function build({polishOnly=false,sharedOnly=false}={}){
 // --shared-only regenerates HubThemeCatalogLogic without rewriting any standalone screen.
 for(const name of sharedOnly?[]:[...targets.filter(n=>!shared.includes(n)),...extra]){
  if(polishOnly&&!polishGroups.includes(name))continue;
  const file=path.join(root,'ui',name+'.ui'),b=UIBuilder.read(file);
  apply(b,isThemeTarget,true);
  if(name==='ShopUI')for(let i=1;i<=6;i++)b.patchComponent('ScreenRoot/Window/ProductCard'+i+'/ProductDesc'+i,T,{Overflow:1});
  if(name==='SkillShowcaseUI')b.patch('ScreenRoot/Details',{rect_size:[1120,132]});
  polish(b,name);
  useSliceSafeButtons(b);
  b.write(file);
 }
 const groups=[];
 for(const name of shared){
  const file=path.join(root,'ui',name+'.ui'),original=UIBuilder.read(file),b=UIBuilder.read(file);
  apply(b,()=>true);
  polish(b,name);
  // Short hub buttons use the 64x72 slice-safe art; the dungeon (original) skin is untouched.
  useSliceSafeButtons(b);
  // Toast end caps retain their original geometry; the central plate owns the theme.
  if(name==='ToastGroup')for(const e of b.listEntities()){
   if(/\/(Left|Right)$/.test(e.path))b.patchComponent(e.path,S,{Color:{r:1,g:1,b:1,a:0}});
   if(e.name==='Middle')b.patchComponent(e.path,S,{ImageRUID:{DataId:r['panel-dark']},Color:{r:1,g:1,b:1,a:1},Type:1});
  }
  // The 104px GM banner squeezed panel-window's 312px middle ~10x and drew grey notches at both ends.
  if(name==='GMMessageBannerUI')b.patchComponent('/ui/GMMessageBannerUI/BannerRoot/SafeArea/Frame',S,{ImageRUID:{DataId:r['panel-content-safe']},Type:1});
  const rows=[];
  for(const e of original.listEntities()){
   // Shared skill cards own one skin, and HubThemeLogic already ignores their runtime rows.
   const card=sharedSkillCardRoots.get(name);
   if(card&&(e.path===card||e.path.startsWith(card+'/')))continue;
   const before=shape(original,e.path),after=shape(b,e.path);
   if(JSON.stringify(before)!==JSON.stringify(after))rows.push({p:e.path,old:before,hub:after});
  }
  // Decorative headers have no input or gameplay bindings. Hidden in dungeon context.
  for(const e of b.listEntities().filter(e=>e.name==='BlueSkyHeader')){
   const u=b.getComponent(e.path,'MOD.Core.UITransformComponent');
   if(!original.find(e.path))original.sprite(e.path,{image_ruid:r['header-window-soft-blue'],sprite_type:0,color:'#FFFFFF',
    anchor:'top-center',pivot:[.5,1],pos:[0,0],rect_size:[u.RectSize.x,u.RectSize.y],raycast:false,enable:false});
   original.patch(e.path,{display_order:0});
   rows.push({p:e.path,old:{enabled:false},hub:{...shape(b,e.path),enabled:true}});
  }
  for(const e of b.listEntities().filter(e=>e.name==='ThemeCloseIcon')){
   if(!original.find(e.path))original.sprite(e.path,{image_ruid:r['icon-close'],sprite_type:0,color:'#FFFFFF',rect_size:[52,52],raycast:false,enable:false});
   rows.push({p:e.path,old:{enabled:false},hub:{...shape(b,e.path),enabled:true}});
  }
  if(rows.some(x=>x.old.enabled===false))original.write(file);
  groups.push({name,rows});
 }
 let code='@Logic\nscript HubThemeCatalogLogic extends Logic\n';
 code+='\t@ExecSpace("ClientOnly")\n\tmethod table GetGroups()\n\t\t-- Generated from UIBuilder snapshots; shared dungeon skins stay authored.\n\t\treturn {'+groups.map((_,i)=>'self:Group'+i+'()').join(',')+'}\n\tend\n';
 const assetKeys=new Map();
 for(const row of readCsv(path.join(root,'RootDesk/MyDesk/Data/Catalogs/PresentationAssetData.csv')).rows)
  if(!assetKeys.has(row.ruid))assetKeys.set(row.ruid,row.assetKey);
 groups.forEach((g,i)=>{code+='\t@ExecSpace("ClientOnly")\n\tmethod table Group'+i+'()\n\t\t-- '+g.name+' original and hub presentation values.\n\t\treturn self:ResolveAssetReferences(_HttpService:JSONDecode([==['+JSON.stringify(assetReferences(g,assetKeys))+']==]))\n\tend\n';});
 code+=resolverMlua+'end\n';
 fs.writeFileSync(path.join(root,'RootDesk/MyDesk/Shared/UIShell/Screen/HubThemeCatalogLogic.mlua'),code);
 console.log('Shared theme catalog: '+groups.reduce((n,g)=>n+g.rows.length,0)+' entries in '+groups.length+' groups.');
}
if(require.main===module)build({polishOnly:process.argv.includes('--polish-only'),sharedOnly:process.argv.includes('--shared-only')});
module.exports={build,extra,shared};
