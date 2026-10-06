"use strict";
// Use existing material sprites and center the small ownership label directly under each icon.
const path=require('node:path');
const {UIBuilder}=require('./lib/project_ui_builder.cjs');
const root=path.resolve(__dirname,'../../..'),file=path.join(root,'ui/MagicEngravingUI.ui');
const b=UIBuilder.read(file),P='ScreenRoot/Window/ActionPanel',T='MOD.Core.TextGUIRendererComponent';
const color={r:0.28,g:0.38,b:0.52,a:1};
function place(p,x,y,w,h){b.patch(p,{anchor:'top-center',pivot:[0.5,1],pos:[x,y],rect_size:[w,h]});}
function small(p){b.patchComponent(p,T,{FontSize:16,MinSize:13,MaxSize:16,BestFit:true,FontColor:color,HorizontalAlignment:2,VerticalAlignment:512});}
const c=P+'/OptionChangeGroup',r=P+'/RefineGroup';
require('./lib/engraving_refine_cost.cjs').applyEngravingRefineCost(b);
place(c+'/ScrollSlotButton',-58,-8,64,64);
place(c+'/SelectedScrollIcon',-58,-12,56,56);
place(c+'/SelectedScrollName',36,-23,156,32);
b.patchComponent(c+'/SelectedScrollName',T,{FontSize:24,BestFit:true,MinSize:16,MaxSize:24,HorizontalAlignment:1});
b.text(c+'/OwnedCountText','',{anchor:'top-center',pivot:[0.5,1],pos:[-58,-75],rect_size:[260,20],size:16,color,bestfit:true,min_size:13,max_size:16});
b.patchComponent(c+'/OwnedCountText',T,{Font:'Maple',IsLocalizationKey:false});
place(c+'/SelectedScrollDesc',0,-111,624,68);
b.patchComponent(c+'/SelectedScrollDesc',T,{HorizontalAlignment:2});
place(r+'/StoneIcon',-58,-12,56,56);
b.text(r+'/CostText','ui.random.consume_one',{anchor:'top-center',pivot:[0.5,1],pos:[36,-23],rect_size:[156,32],size:24});
b.patchComponent(r+'/CostText',T,{Font:'Maple',IsLocalizationKey:true,AllowAutomaticTranslation:true,FontColor:{r:0.12,g:0.2,b:0.35,a:1},HorizontalAlignment:1});
place(r+'/StoneCountText',-58,-75,260,20);small(r+'/StoneCountText');
place(r+'/StoneDescText',0,-98,624,48);
b.patchComponent(r+'/StoneDescText',T,{FontSize:16,MinSize:13,MaxSize:16,BestFit:true});
place(r+'/ProtectCheckbox',-176,-151,34,34);
place(r+'/ProtectCheckmark',-176,-153,30,30);
place(r+'/ProtectLabel',72,-151,442,32);
place(r+'/ProtectHelpText',72,-186,442,20);small(r+'/ProtectHelpText');
b.patch(r+'/ExecuteRefineButton',{anchor:'bottom-center',pivot:[0.5,0],pos:[0,8],rect_size:[340,72]});
b.write(file,{bind:{mlua:path.join(root,'RootDesk/MyDesk/Engraving/UI/MagicEngravingUILogic.mlua'),
 props:{SelectedScrollOwnedText:c+'/OwnedCountText'}}});
console.log('Engraving icon cost and ownership layout updated');
