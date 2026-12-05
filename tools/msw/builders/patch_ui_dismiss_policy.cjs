// Reapply through UIBuilder; preserve existing button UUIDs and callback ownership.
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '../../..');
const { UIBuilder } = require(path.join(root, 'tools/msw/builders/lib/project_ui_builder.cjs'));
const T = 'MOD.Core.UITransformComponent', S = 'MOD.Core.SpriteGUIRendererComponent';
const B = 'MOD.Core.ButtonComponent', X = 'MOD.Core.TextGUIRendererComponent';
const cache = new Map(), entries = [];
const onlyIndex = process.argv.indexOf('--only');
const onlyName = onlyIndex >= 0 ? process.argv[onlyIndex + 1] : '';
function ui(name) { if (!cache.has(name)) cache.set(name, UIBuilder.read(path.join(root, 'ui', name + '.ui'))); return cache.get(name); }
const shop = ui('ShopUI');
const skin = structuredClone(shop.getComponent('ScreenRoot/Window/CloseButton', S));
const button = structuredClone(shop.getComponent('ScreenRoot/Window/CloseButton', B));
function abs(n,p) { return '/ui/' + n + '/' + p; }
function hide(b,p) {
  if (!b.find(p)) throw Error('Missing control ' + p);
  for (const c of [S,X]) if (b.hasComponent(p,c)) b.setComponentEnabled(p,c,false);
  for (const e of b.listEntities().filter(e=>e.path.startsWith(b.find(p).path+'/'))) b.patch(e.path,{enable:false});
}
function chrome(b,p,size) {
  if (!b.find(p)) b.button(p,'',{rect_size:[88,88]});
  b.upsertComponent(p,S,skin).upsertComponent(p,B,button);
  if (b.hasComponent(p,X)) b.setComponentEnabled(p,X,false);
  for (const e of b.listEntities().filter(e=>e.path.startsWith(b.find(p).path+'/'))) b.patch(e.path,{enable:false});
  const parent = b.find(p).path.split('/').slice(0,-1).join('/');
  let sx=1,sy=1, cursor=parent;
  while(b.find(cursor)) {const t=b.getComponent(cursor,T);sx*=t?.UIScale?.x||1;sy*=t?.UIScale?.y||1;cursor=cursor.split('/').slice(0,-1).join('/');}
  b.patch(p,{anchor:size==='L'?'top-left':'top-right',pivot:[.5,.5],pos:[(size==='L'?64:-64)/sx,-64/sy],rect_size:[88,88],display_order:990});
  b.patchComponent(p,T,{UIScale:{x:1/sx,y:1/sy,z:1}});
  b.sprite(p+'/Icon',{anchor:'middle-center',pivot:[.5,.5],pos:[0,0],rect_size:[88,88],image_ruid:'07096261a9944312b01dee501fed7599',sprite_type:0,color:'#FFFFFF',enable:size!=='L'});
  b.polygon(p+'/BackArrow',{anchor:'middle-center',pivot:[.5,.5],pos:[0,0],rect_size:[44,44],color:'#FFFFFF',points:[[8,22],[14,16],[-8,0],[14,-16],[8,-22],[-20,0]],enable:size==='L'});
}
function clickSurface(b,p) {
  if(!b.find(p)) throw Error('Missing dim '+p);
  if(!b.hasComponent(p,S)) b.upsertComponent(p,S,{...skin,Color:{r:0,g:0,b:0,a:0},RaycastTarget:true});
  b.patchComponent(p,S,{RaycastTarget:true});
  b.upsertComponent(p,B,{...button,Transition:0,KeyCode:0});
  if(b.hasComponent(p,"MOD.Core.CanvasGroupComponent")) b.patchComponent(p,"MOD.Core.CanvasGroupComponent",{Interactable:true,BlocksRaycasts:true});
}
function main(n,screen,size,win='ScreenRoot/Window',target='CloseButton',dim='ScreenRoot/Dim') {
  const b=ui(n),p=win+'/'+target;
  chrome(b,p,size);
  if(size==='M' || n==='FacilityManagementUI') {clickSurface(b,dim);clickSurface(b,win);}
  entries.push({screen,owner:abs(n,win),target:abs(n,p),size,dim:size==='M'||n==='FacilityManagementUI'?abs(n,dim):''});
}
main('HeadquartersUI','PRODUCT_HOME','L');
main('ExpeditionMaintenanceUI','MANAGEMENT','L');
main('ExpeditionDispatchUI','DUNGEON_EXPEDITION','L');
// Active exploration has no screen-level back/ESC dismissal. Local popups still dismiss.
hide(ui('ManualExplorationUI'),'ScreenRoot/Window/CloseButton');
ui('ManualExplorationUI').patch('ScreenRoot/Window/CloseButton',{enable:false});
main('ShopUI','SHOP','L'); main('TransferMarketUI','TRANSFER_MARKET','L');
main('LeagueEntryUI','LEAGUE_ENTRY','L','ScreenRoot/Window','BackButton');
ui('LeagueEntryUI').patch('ScreenRoot/Window/HeaderText',{pos:[228,-46]});
ui('ExpeditionDispatchUI').patch('ScreenRoot/Window/Title',{pos:[228,-42]});
ui('PartyStatusHudUI').patch('ScreenRoot/PlayerPartyRoot',{pos:[24,-24]});
main('FacilityManagementUI','LIFECYCLE|SCOUT','L');
for(const [n,s] of [['AutoExplorationUI','AUTO_EXPLORATION'],['CharacterDetailUI','CHARACTER_META'],['ExpeditionProfileUI','EXPEDITION_PROFILE'],['SkillChoiceUI','SKILL_CHOICE|RETIREMENT']]) main(n,s,'M');
main('MagicEngravingUI','MAGIC_ENGRAVING','M','ScreenRoot/Window','CloseButton','ScreenRoot/Dimmer');
for(const [n,s] of [['CombatReportUI','COMBAT_REPORT'],['LiveOpsEventBoardUI','LIVEOPS'],['MailboxUI','MAILBOX'],['OperationsAdminUI','OPERATIONS_ADMIN'],['OperatorCommandConsoleUI','OPERATOR_COMMAND'],['QuestAchievementUI','OBJECTIVES'],['RuleCodexUI','RULE_CODEX']]) main(n,s,n==='OperationsAdminUI'?'L':'M','ScreenRoot/SafeArea/Window');
main('HeadquartersUI','SETTINGS','M','SettingsRoot/Window/Content','BackButton','SettingsRoot/Dim');
clickSurface(ui('HeadquartersUI'),'SettingsRoot/Window');
main('SkillMasteryUI','*','M','Window','CloseButton','Backdrop');
// Lower action bars retain their forward actions; back is a top-left alias of the original handler.
function alias(n,screen,owner,target,action='') {
  const b=ui(n),p=owner+'/DismissBackButton'; chrome(b,p,'L');
  entries.push({screen,owner:abs(n,owner),target:target?abs(n,target):'',size:'L',dim:'',alias:abs(n,p),action});
}
if(ui('ExpeditionPresentationUI').find('SafeArea/NodeScreen/DismissBackButton'))
  ui('ExpeditionPresentationUI').patch('SafeArea/NodeScreen/DismissBackButton',{enable:false});
// The replay exit button was retired with the control dock; hide it only where it still exists.
if(ui('ExpeditionPresentationUI').find('SafeArea/NodeScreen/BattlePanel/ControlDock/ReplayExitButton'))
  hide(ui('ExpeditionPresentationUI'),'SafeArea/NodeScreen/BattlePanel/ControlDock/ReplayExitButton');
alias('ExpeditionPresentationUI','RESULT','SafeArea/ResultScreen','', 'RESULT_BACK');
alias('LeagueMatchSettlementUI','LEAGUE_MATCH_SETTLEMENT','ScreenRoot/Window','','LEAGUE_BACK');
alias('LeagueStandingsTransitionUI','LEAGUE_STANDINGS_TRANSITION','ScreenRoot/Window','','LEAGUE_STAGE_BACK');
ui('ExpeditionDispatchUI').patch('ScreenRoot/Window/BackButton',{enable:false});
hide(ui('ExpeditionMaintenanceUI'),'ScreenRoot/Window/GrowthTab/CustomBackButton');
// Full backdrop popups use their existing cancel/close callbacks, never confirm callbacks.
const popups=[];
function popup(n,owner,target,dim,panel,action='') {
  const b=ui(n); clickSurface(b,dim);clickSurface(b,panel);
  popups.push({screen:'*',owner:abs(n,owner),target:target?abs(n,target):'',size:'S',dim:abs(n,dim),action});
  if(target && /CloseButton$/.test(target)) hide(b,target);
}
popup('PopupGroup','PopupBack','','PopupBack','PopupBack/PopupPanel','NOTICE_CANCEL');
popup('ShopUI','ScreenRoot/ConfirmPopup','ScreenRoot/ConfirmPopup/Panel/NoButton','ScreenRoot/ConfirmPopup/Dim','ScreenRoot/ConfirmPopup/Panel');
popup('CharacterDetailUI','ScreenRoot/AppearanceConfirm','ScreenRoot/AppearanceConfirm/Panel/NoButton','ScreenRoot/AppearanceConfirm/Dim','ScreenRoot/AppearanceConfirm/Panel');
popup('ExpeditionDispatchUI','ScreenRoot/ManualEmergencyConfirmRoot','ScreenRoot/ManualEmergencyConfirmRoot/Window/NoButton','ScreenRoot/ManualEmergencyConfirmRoot/Dim','ScreenRoot/ManualEmergencyConfirmRoot/Window');
ui('MutationDifficultyEditUI').patch('ScreenRoot',{enable:false});
popup('MutationDifficultyEditUI','ScreenRoot','ScreenRoot/Window/CancelButton','ScreenRoot/Dimmer','ScreenRoot/Window');
for(const name of ['AbandonConfirmRoot','NodeFunctionChoiceRoot']) popup('ManualExplorationUI','ScreenRoot/'+name,'ScreenRoot/'+name+'/Window/NoButton','ScreenRoot/'+name+'/Dim','ScreenRoot/'+name+'/Window');
popup('ManualExplorationUI','ScreenRoot/EventRoot','','ScreenRoot/EventRoot/Dim','ScreenRoot/EventRoot/Window','EVENT_DISMISS');
popup('ManualExplorationUI','ScreenRoot/EncounterRoot','','ScreenRoot/EncounterRoot/Dim','ScreenRoot/EncounterRoot/Window','ENCOUNTER_DISMISS');
popup('SkillChoiceUI','ScreenRoot/SkillConfirmPopup','ScreenRoot/SkillConfirmPopup/Panel/CancelButton','ScreenRoot/SkillConfirmPopup/Dimmer','ScreenRoot/SkillConfirmPopup/Panel');
popup('MagicEngravingUI','ScreenRoot/ScrollPickerPopup','ScreenRoot/ScrollPickerPopup/Window/CloseButton','ScreenRoot/ScrollPickerPopup','ScreenRoot/ScrollPickerPopup/Window');
popup('MagicEngravingUI','ScreenRoot/ChaosChoicePopup','','ScreenRoot/ChaosChoicePopup','ScreenRoot/ChaosChoicePopup/Window','CHAOS_DISMISS');
popup('RewardSummaryUI','ScreenRoot','ScreenRoot/Window/ConfirmButton','ScreenRoot/Dim','ScreenRoot/Window');
popup('DialogUI','ScreenRoot','ScreenRoot/SafeArea/CloseButton','ScreenRoot/Dim','ScreenRoot/SafeArea/DialogPanel');
// League duel entry popup over the home (2026-10-23): backdrop tap / Escape -> its X.
if (ui('LeagueEntryUI').find('DuelPopup')) popup('LeagueEntryUI','DuelPopup','DuelPopup/Panel/Close','DuelPopup/Dim','DuelPopup/Panel');
// Four exterior rectangles add a dim without covering the panel's own renderer.
function exterior(n,owner,target,size='S') {
  const b=ui(n),r=b.getComponent(owner,T).RectSize,w=r.x,h=r.y;
  // A child cannot draw above its parent's siblings. Raise local popup containers,
  // including the below-header content tab, so the dim covers the window's back/X.
  let foreground=owner;
  while(foreground && !foreground.endsWith('/Window')) {
    b.patch(foreground,{display_order:2200});
    foreground=foreground.split('/').slice(0,-1).join('/');
  }
  const pv=b.getComponent(owner,T).Pivot||{x:.5,y:.5};
  const cx=(.5-pv.x)*w,cy=(.5-pv.y)*h;
  const strips=[['Left',cx-w/2-2000,cy,4000,8000],['Right',cx+w/2+2000,cy,4000,8000],['Top',cx,cy+h/2+2000,w,4000],['Bottom',cx,cy-h/2-2000,w,4000]];
  const dims=[];
  for(const [suffix,x,y,sw,sh] of strips){const p=owner+'/DismissOutside'+suffix;b.sprite(p,{anchor:'middle-center',pivot:[.5,.5],pos:[x-cx,y-cy],rect_size:[sw,sh],color:{r:0,g:0,b:0,a:.65},raycast:true});b.patch(p,{display_order:900});clickSurface(b,p);dims.push(abs(n,p));}
  clickSurface(b,owner);
  popups.push({screen:'*',owner:abs(n,owner),target:abs(n,target),size,dim:dims.join('|')});
  if(size==='M')chrome(b,target,'M');
  else if(/CloseButton$|DismissButton$/.test(target))hide(b,target);
}
exterior('ManualExplorationUI','ScreenRoot/Window/InventoryRoot','ScreenRoot/Window/InventoryRoot/CloseButton');
exterior('ExpeditionMaintenanceUI','ScreenRoot/Window/CharacterTab/PromotionConfirmPopup','ScreenRoot/Window/CharacterTab/PromotionConfirmPopup/CancelButton');
// The final "really release?" window above the release quote closes first (backdrop tap / Escape -> its X).
if (ui('ExpeditionMaintenanceUI').find('ScreenRoot/Window/CharacterTab/ReleaseConfirm/FinalConfirm')) {
  const f='ScreenRoot/Window/CharacterTab/ReleaseConfirm/FinalConfirm';
  popups.push({screen:'*',owner:abs('ExpeditionMaintenanceUI',f),target:abs('ExpeditionMaintenanceUI',f+'/CloseButton'),size:'S',dim:abs('ExpeditionMaintenanceUI',f+'/Backdrop'),action:''});
}
exterior('ExpeditionMaintenanceUI','ScreenRoot/Window/CharacterTab/ReleaseConfirm','ScreenRoot/Window/CharacterTab/ReleaseConfirm/ReleaseCancelButton');
// The equipment sale's final "really sell?" window closes before the sale popup (2026-10-10).
if (ui('ExpeditionMaintenanceUI').find('ScreenRoot/Window/EquipmentTab/ConfirmPopup/FinalConfirm')) {
  const f='ScreenRoot/Window/EquipmentTab/ConfirmPopup/FinalConfirm';
  popups.push({screen:'*',owner:abs('ExpeditionMaintenanceUI',f),target:abs('ExpeditionMaintenanceUI',f+'/CloseButton'),size:'S',dim:abs('ExpeditionMaintenanceUI',f+'/Backdrop'),action:''});
}
exterior('ExpeditionMaintenanceUI','ScreenRoot/Window/EquipmentTab/ConfirmPopup','ScreenRoot/Window/EquipmentTab/ConfirmPopup/CancelButton');
exterior('OperationsAdminUI','ScreenRoot/SafeArea/Window/ConfirmPopup','ScreenRoot/SafeArea/Window/ConfirmPopup/CancelButton');
for(const n of ['AutoExplorationUI','FacilityManagementUI']) {
 const o='ScreenRoot/Window/ContextHelpPanel';
 hide(ui(n),o+'/CloseButton'); exterior(n,o+'/Card',o+'/Card/DismissButton');
}
exterior('FacilityManagementUI','ScreenRoot/Window/ScoutRevealOverlay','ScreenRoot/Window/ScoutRevealOverlay/DismissButton','M');
// Home is adjacent to back but starts hidden; the runtime shows it only after a second L step.
for(const e of entries.filter(e=>e.size==='L')) {
  const b=ui(e.owner.split('/')[2]),back=e.alias||e.target;
  const home=back.split('/').slice(0,-1).join('/')+'/DismissHomeButton';
  const tr=structuredClone(b.getComponent(back,T));
  b.button(home,'',{rect_size:[88,88],enable:false});
  b.upsertComponent(home,S,skin).upsertComponent(home,B,button).upsertComponent(home,T,tr);
  b.setComponentEnabled(home,X,false);
  b.patch(home,{pos:[tr.anchoredPosition.x+104*tr.UIScale.x,tr.anchoredPosition.y],display_order:991,enable:false});
  const opts={anchor:'middle-center',pivot:[.5,.5],pos:[0,0],rect_size:[44,44],color:'#FFFFFF'};
  b.polygon(home+'/Roof',{...opts,points:[[-24,1],[0,23],[24,1],[18,-5],[0,12],[-18,-5]]});
  b.polygon(home+'/House',{...opts,points:[[-17,1],[-17,-21],[-5,-21],[-5,-7],[5,-7],[5,-21],[17,-21],[17,1],[0,16]]});
  e.home=home;
}
// NoticePopup is globally above all screen-local popups.
// Support owns its authored close button. Preserve both screen routes on full regeneration.
if (fs.existsSync(path.join(root,'ui','SupportInquiryUI.ui'))) {
  for (const screen of ['SUPPORT','SUPPORT_INBOX']) entries.push({screen,
    owner:'/ui/SupportInquiryUI/ScreenRoot/Window',target:'/ui/SupportInquiryUI/ScreenRoot/Window/Close',
    size:'M',dim:'/ui/SupportInquiryUI/ScreenRoot/Dim'});
}
// The workshop owns its authored close button (2026-10-22).
if (fs.existsSync(path.join(root,'ui','WorkshopUI.ui'))) entries.push({screen:'WORKSHOP',
  owner:'/ui/WorkshopUI/ScreenRoot/Window',target:'/ui/WorkshopUI/ScreenRoot/Window/Close',
  size:'M',dim:'/ui/WorkshopUI/ScreenRoot/Dim'});
// The mana refinery owns its authored close button (2026-10-26); its resonator picker closes first.
if (fs.existsSync(path.join(root,'ui','ManaRefineryUI.ui'))) {
  entries.push({screen:'*',owner:'/ui/ManaRefineryUI/ScreenRoot/Window/Picker',
    target:'/ui/ManaRefineryUI/ScreenRoot/Window/Picker/Panel/Cancel',size:'S',dim:'/ui/ManaRefineryUI/ScreenRoot/Window/Picker/Shade'});
  entries.push({screen:'MANA_REFINERY',
    owner:'/ui/ManaRefineryUI/ScreenRoot/Window',target:'/ui/ManaRefineryUI/ScreenRoot/Window/Close',
    size:'M',dim:'/ui/ManaRefineryUI/ScreenRoot/Dim'});
}
// Skill editing is a child popup: preserve the authored X callback, without adding an outside-dismiss policy.
entries.unshift({screen:'MANAGEMENT|MEMBER_DETAIL|NODE',owner:'/ui/SkillLoadoutUI/ScreenRoot/Window',
  target:'/ui/SkillLoadoutUI/ScreenRoot/Window/Close',size:'M',dim:''});
const ordered=[popups[0],...popups.slice(1),...entries.filter(e=>e.screen==='*'),...entries.filter(e=>e.screen!=='*')];
for(const e of ordered) for(const field of ['owner','target','alias','home']) if(e[field]) {const parts=e[field].split('/');if(!ui(parts[2]).find(e[field]))throw Error('Invalid '+field+' '+e[field]);}
const q=JSON.stringify;
const rows=ordered.map(e=>'\t\t\t{ '+['screen','owner','target','size','dim','alias','action','home'].map(k=>k+' = '+q(e[k]||'')).join(', ')+' }').join(',\n');
for(const [name,b] of cache)if(!onlyName || name===onlyName){
  if(name==='OperationsAdminUI') require('./lib/support_screen_shells.cjs').operationsShell(b);
  b.write(path.join(root,'ui',name+'.ui'));
}
const catalogPath=path.join(root,'RootDesk/MyDesk/Shared/UIShell/Screen/UIScreenDismissCatalogLogic.mlua');
if(onlyName){
  // Bounded UI repair must not regenerate unrelated dismiss rows from a concurrently changing tree.
  const owned=ordered.find(e=>e.owner.startsWith('/ui/'+onlyName+'/'));
  if(!owned)throw Error('No dismiss entry owned by '+onlyName);
  const row='\t\t\t{ '+['screen','owner','target','size','dim','alias','action','home'].map(k=>k+' = '+q(owned[k]||'')).join(', ')+' },';
  let current=fs.readFileSync(catalogPath,'utf8');
  const escaped=owned.owner.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');
  const existing=new RegExp('^\\t\\t\\t\\{ screen = .*owner = "'+escaped+'".*\\},\\r?$', 'm');
  if(existing.test(current)) current=current.replace(existing,row);
  else {
    const anchor='\t\t\t{ screen = "*", owner = "/ui/ManualExplorationUI/ScreenRoot/AbandonConfirmRoot"';
    const at=current.indexOf(anchor);
    if(at<0)throw Error('Dismiss catalog insertion anchor missing');
    current=current.slice(0,at)+row+'\n'+current.slice(at);
  }
  fs.writeFileSync(catalogPath,current);
}else{
  fs.writeFileSync(catalogPath,'@Logic\nscript UIScreenDismissCatalogLogic extends Logic\n\n\t@ExecSpace("ClientOnly")\n\tmethod table GetEntries()\n\t\t-- Generated by tools/msw/builders/patch_ui_dismiss_policy.cjs. Popup order precedes screens.\n\t\treturn {\n'+rows+'\n\t\t}\n\tend\n\nend\n');
}
console.log('Dismiss catalog:',ordered.length,'entries;',cache.size,'UI files');
