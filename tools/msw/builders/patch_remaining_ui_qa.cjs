"use strict";
const {UIBuilder}=require('./lib/project_ui_builder.cjs');
const {patchAuthoredLayout:layout}=require('./lib/patch_authored_layout.cjs');
const {hitAreaSize}=require('./patch_touch_hit_area.cjs');
const {compensateCloseScale}=require('./patch_modal_close_scale.cjs');
const {applyOperationsAdminCategoryBand}=require('./patch_operations_admin_category_band.cjs');
const T='MOD.Core.UITransformComponent', S='MOD.Core.SpriteGUIRendererComponent';
function hit(b,p){
  const size=hitAreaSize(b,p);
  b.sprite(p+'/TouchArea',{anchor:'middle-center',pivot:[0.5,0.5],pos:[0,0],rect_size:size,alpha:0,raycast:true});
}
function move(b,p,x,y){layout(b,p,{pos:[x,y]});}
function repairHelp(b){
  const p='ScreenRoot/Window/ContextHelpPanel';
  // Stretch defaults had collapsed the host and outside-dismiss hit region to 100x100/200x50.
  for(const node of [p,p+'/CloseButton']) b.patchComponent(node,T,{OffsetMin:{x:0,y:0},OffsetMax:{x:0,y:0}});
  const parent=b.getComponent('ScreenRoot/Window',T).RectSize;
  b.sprite(p+'/CloseButton/TouchArea',{anchor:'middle-center',pivot:[0.5,0.5],rect_size:[parent.x,parent.y],alpha:0,raycast:true});
}
function repairMaintenance(b){
  // Keep the picker footer's current compact pair separate from the historical wider recipe.
  for(const [name,x]of [['Engrave',112],['Dismantle',472]])
    layout(b,'ScreenRoot/ItemDialogs/Picker/Window/EquipmentDetail/'+name,{pos:[x,-292],rect_size:[160,88]});
  const g='ScreenRoot/Window/GrowthTab', q='ScreenRoot/Window/Gallery/Quick', d='ScreenRoot/Window/Gallery/Instructors/Detail';
  for(const [i,n]of ['Str','Agi','Int','Vit','Sense','Luck'].entries()){
    const x=i%2===0?392:672, y=240-Math.floor(i/2)*104;
    move(b,`${g}/PolicyPanel/${n}PolicyButton`,x,y); hit(b,`${g}/PolicyPanel/${n}PolicyButton`);
    for(const kind of ['Primary','Secondary']){
      const p=`${g}/${kind}${i}`;
      move(b,p,x,kind==='Primary'?y:-76-Math.floor(i/2)*104); hit(b,p);
    }
  }
  move(b,g+'/PrimaryHeading',532,312); move(b,g+'/SecondaryHeading',532,-8);
  for(const n of ['CustomSaveButton','CustomBackButton','GrowthPolicyButton','InheritanceBoosterButton']){
    const t=b.getComponent(g+'/'+n,T); move(b,g+'/'+n,t.anchoredPosition.x,-388); hit(b,g+'/'+n);
  }
  layout(b,q,{rect_size:[430,840]}); move(b,q+'/Appearance',0,-242); move(b,q+'/Detail',0,-346);
  for(const n of ['Appearance','Detail','Personality']) hit(b,q+'/'+n);
  layout(b,d,{pos:[520,16],rect_size:[560,900]});
  layout(b,d+'/Header',{rect_size:[512,64]}); layout(b,d+'/Header/Title',{rect_size:[480,64]});
  layout(b,d+'/Summary',{pos:[0,-64],rect_size:[364,120]});
  // Paging arrows sit beside the member rows, clear of their full touch areas.
  move(b,'ScreenRoot/Window/Gallery/Instructors/MemberPrevious',296,-280);
  move(b,'ScreenRoot/Window/Gallery/Instructors/MemberNext',744,-280);
  for(let i=1;i<=6;i++){
    move(b,`${d}/Member${i}`,((i-1)%3-1)*120,i<=3?-184:-288); hit(b,`${d}/Member${i}`);
  }
  for(const n of ['Assign','Unassign']){const t=b.getComponent(d+'/'+n,T);move(b,d+'/'+n,t.anchoredPosition.x,-392);hit(b,d+'/'+n);}
  hit(b,'ScreenRoot/Window/CharacterTab/AvatarPanel/MasteryOpenButton');
  hit(b,'ScreenRoot/Window/CharacterTab/AvatarPanel/SkillBoxContainer/SkillBoxTemplate');
  // The 88px TouchArea is the topmost raycast graphic over the 80px box, so it also takes the skill
  // tooltip hover (ExpeditionMaintenanceLifecycleSupportLogic wires Enter/Exit on both).
  const skillTouch='ScreenRoot/Window/CharacterTab/AvatarPanel/SkillBoxContainer/SkillBoxTemplate/TouchArea';
  if(!b.hasComponent(skillTouch,'MOD.Core.UITouchReceiveComponent'))b.addComponent(skillTouch,'MOD.Core.UITouchReceiveComponent');
}
function repairBoss(b){
  layout(b,'ScreenRoot/BossDetail',{rect_size:[420,504]});
  layout(b,'ScreenRoot/BossDetail/Skills',{pos:[20,-292],rect_size:[380,192]});
  for(const p of ['ScreenRoot/BossCard','ScreenRoot/BossDetail']){
    const c=b.getComponent(p,S).Color;b.patchComponent(p,S,{Color:{...c,a:1}});
  }
  for(let i=1;i<=6;i++){
    const p=`ScreenRoot/BossDetail/Skills/Slot${i}`;
    hit(b,p);
    b.patchComponent(p,S,{Color:{r:0.09,g:0.14,b:0.2,a:1}});
  }
  // Left-aligned 3x2 grid + hover receivers on slot and TouchArea (patch_boss_detail_skill_hover).
  require('./patch_boss_detail_skill_hover.cjs').applyBossSkillRow(b);
}
function repairDropSkills(b){
  const p='ScreenRoot/Window/Content/DungeonStep/DropPopup';
  layout(b,p,{rect_size:[704,730]}); move(b,p+'/Title',-130,310); move(b,p+'/Close',290,306);
  move(b,p+'/SkillsLabel',-250,244); move(b,p+'/DropsLabel',-250,82);
  layout(b,p+'/Skills',{pos:[0,158],rect_size:[624,88]});
  for(let i=1;i<=6;i++){const n=`${p}/Skills/Slot${i}`;move(b,n,(i-3.5)*104,0);hit(b,n);}
  layout(b,p+'/List/ItemTemplate',{rect_size:[428,88]});
  const info='ScreenRoot/Window/Content/DungeonStep/DungeonInfo';
  layout(b,info,{rect_size:[450,784]});
  for(const [name,y] of [['Title',354],['Boss',260],['BossName',176],['Description',-218],['EditDifficultyButton',-336]])
    layout(b,info+'/'+name,{anchor:'middle-center',pivot:[0.5,0.5],pos:[0,y]});
  for(let i=1;i<=12;i++){const n=info+'/Monster'+i;move(b,n,((i-1)%4-1.5)*104,102-Math.floor((i-1)/4)*104);hit(b,n);}
}
function repairOperator(b){
  const w='ScreenRoot/SafeArea/Window', g=w+'/PageHost/GridPage', e=w+'/Content/Editor';
  // Match EnsureChromeOrder's runtime ownership: confirmation intercepts every workspace control.
  b.patch(w+'/ConfirmPopup',{display_order:1000000});
  // AccountsButton/ExportAllButton/SupportInboxButton were removed on 2026-10-10 (workspace navigation replaced them).
  for(const n of ['PrimaryAction'])hit(b,w+'/'+n);
  layout(b,e,{rect_size:[1050,748]}); move(b,e+'/Field6',126,-238); move(b,e+'/Label6',-372,-238);
  move(b,e+'/ApplyButton',167,-330); move(b,e+'/DeleteButton',-299,-330); hit(b,e+'/Toggle');
  layout(b,w+'/Content/Grid/ItemTemplate',{rect_size:[304,88]});
  for(const n of ['Free','Paid'])hit(b,w+'/PageHost/ActionPage/CrystalGrade/'+n);
  // Five complete 88px rows, separated by 16px; search and account sections use the same
  // mutually-exclusive top band. Keep backend page size and every bound entity identity.
  layout(b,w+'/PageHost',{pos:[128,-48],rect_size:[1450,880]});
  layout(b,w+'/PageHost/GridPage',{rect_size:[1450,880]});
  layout(b,w+'/PageTitle',{pos:[-222,394],rect_size:[750,32]}); layout(b,w+'/PageHint',{pos:[107,348],rect_size:[1408,28]});
  for(const n of ['SearchExact','SearchName','SearchButton','RefreshButton','FilterButton','SearchInput']){
    const t=b.getComponent(g+'/'+n,T); move(b,g+'/'+n,t.anchoredPosition.x,322);
    if(n==='SearchInput')layout(b,g+'/'+n,{rect_size:[440,88]});else hit(b,g+'/'+n);
  }
  layout(b,g+'/SearchLabel',{enable:false});move(b,g+'/FilterChip',0,248);move(b,g+'/Identity',0,374);
  for(let i=0;i<=9;i++){move(b,g+'/Section'+i,-612+i*136,322);hit(b,g+'/Section'+i);}
  for(const n of ['HeadCode','HeadName','HeadLevel','HeadGold','HeadCrystal','HeadToken','HeadMembers','HeadState']){
    const t=b.getComponent(g+'/'+n,T);move(b,g+'/'+n,t.anchoredPosition.x,218);hit(b,g+'/'+n);
  }
  layout(b,g+'/RowTemplate',{pos:[0,114],rect_size:[1384,88]});
  for(const n of ['PrevPage','NextPage','PageCount','Coverage']){
    const t=b.getComponent(g+'/'+n,T);move(b,g+'/'+n,t.anchoredPosition.x,-406);
  }
  // Header text no longer needs to share the action footer's click band.
  move(b,w+'/StatusText',128,-514);
  // The 322/218/114 band above ran through CategoryBar; the category band builder owns the final top band.
  applyOperationsAdminCategoryBand(b);
}
function apply(){
  const names=['AutoExplorationUI','FacilityManagementUI','ExpeditionMaintenanceUI','PartyStatusHudUI','ExpeditionDispatchUI','OperationsAdminUI','HeadquartersUI','TransferMarketUI','LiveOpsEventBoardUI','ShopUI','ManualExplorationUI'];
  const written=[];
  for(const n of names){
    const file=`ui/${n}.ui`,b=UIBuilder.read(file);
    if(n==='AutoExplorationUI'||n==='FacilityManagementUI')repairHelp(b);
    if(n==='ExpeditionMaintenanceUI')repairMaintenance(b);
    if(n==='PartyStatusHudUI')repairBoss(b);
    if(n==='ExpeditionDispatchUI')repairDropSkills(b);
    if(n==='OperationsAdminUI')repairOperator(b);
    if(n==='HeadquartersUI'){
      b.patch('SettingsRoot',{display_order:10000});
      hit(b,'ScreenRoot/Window/ContentRoot/HOME/LeagueRechargeButton');
      hit(b,'SettingsRoot/Window/Content/AccountCodeSelectButton');
      hit(b,'ScreenRoot/Window/CrystalHoverArea');
      layout(b,'SettingsRoot/Window/Content/LanguageDropdown/Item',{rect_size:[440,88]});
      b.patchComponent('SettingsRoot/Window/Content/LanguageDropdown/GridView','MOD.Core.GridViewComponent',{CellSize:{x:440,y:88},Spacing:{x:0,y:16}});
      // This energy art has no click handler and no raycast surface; the adjacent + owns purchase.
      if(b.hasComponent('ScreenRoot/Window/EnergyIcon','MOD.Core.ButtonComponent'))b.removeComponent('ScreenRoot/Window/EnergyIcon','MOD.Core.ButtonComponent');
    }
    if(n==='TransferMarketUI')b.patch('ScreenRoot/Window/CloseButton',{display_order:10000});
    if(n==='LiveOpsEventBoardUI')compensateCloseScale(b);
    if(n==='ShopUI'){
      const p='ScreenRoot/Window/HeaderBar/CrystalChip/HoverArea';
      b.patchComponent(p,T,{OffsetMin:{x:0,y:0},OffsetMax:{x:0,y:0}});
      b.sprite(p+'/TouchArea',{anchor:'middle-center',pivot:[0.5,0.5],pos:[0,0],rect_size:[248,88],alpha:0,raycast:true});
    }
    if(n==='ManualExplorationUI'){
      // Centre the outcome in the whole screen and leave the portrait strip outside its bounds.
      layout(b,'ScreenRoot/Window/CombatDefeatNotice',{anchor:'middle-center',pivot:[0.5,0.5],pos:[0,0],rect_size:[1080,162]});
      layout(b,'ScreenRoot/Window/CombatDefeatNotice/Text',{rect_size:[1036,138]});
    }
    if(n==='ManualExplorationUI')for(const side of ['Left','Right','Top','Bottom']){
      const p='ScreenRoot/Window/InventoryRoot/DismissOutside'+side;
      // These retired 1px regions have no entry in UIScreenDismissCatalog and no bound handler.
      if(b.hasComponent(p,'MOD.Core.ButtonComponent'))b.removeComponent(p,'MOD.Core.ButtonComponent');
      b.patch(p,{enable:false});
    }
    b.write(file);written.push(n);
  }
  return written;
}
function repairAuditControls(){
  // Preserve entity identities and handlers; size controls where an extra hit region would overlap.
  const targets={
    ExpeditionDispatchUI:['ScreenRoot/Window/Content/DungeonStep/DungeonInfo/EditDifficultyButton',
      ...['AutoExploreToggle','ConfirmMembersButton','HistoryButton'].map(n=>'ScreenRoot/Window/Content/Footer/'+n),
      'ScreenRoot/Window/Content/MembersStep/SquadAnalysis/Equipment'],
    FacilityManagementUI:['ScreenRoot/Window/ScoutFocusPanel/Preference',
      ...[1,2,3].flatMap(i=>['ActionButton','InstantButton'].map(n=>`ScreenRoot/Window/ScoutFocusPanel/Slot${i}/${n}`))],
    SkillChoiceUI:[...['GeneralButton','InheritedButton','RejectButton'].map(n=>'ScreenRoot/Window/Body/'+n),
      ...Array.from({length:10},(_,i)=>`ScreenRoot/Window/Retirement/Candidate${i+1}/Icon`)],
    QuestAchievementUI:Array.from({length:4},(_,i)=>`ScreenRoot/SafeArea/Window/DailyPanel/Milestone${i+1}/Claim`),
  };
  const names=[...Object.keys(targets),'ExpeditionPresentationUI','ExpeditionMaintenanceUI','OperationsAdminUI','HeadquartersUI'];
  for(const n of names){
    const file=`ui/${n}.ui`,b=UIBuilder.read(file);
    for(const p of targets[n]||[])hit(b,p);
    if(n==='FacilityManagementUI')for(let i=1;i<=5;i++){
      const p=`ScreenRoot/Window/Clinic/Slot${i}`;
      layout(b,p+'/Action',{pos:[-64,-132],rect_size:[112,88]});
      layout(b,p+'/Cancel',{pos:[64,-132],rect_size:[112,88]});
      b.patchComponent(p+'/Cancel','MOD.Core.TextGUIRendererComponent',{BestFit:true,SizeFit:true,MinSize:18,MaxSize:22});
    }
    if(n==='ExpeditionPresentationUI'){
      const p='SafeArea/NodeScreen/BattlePanel/PlacementBoardRoot/BoardFrame/Inspection';
      for(const side of ['Boss','Selected'])for(const name of ['Action','Page','StatsNext']){
        const node=`${p}/${side}/${name}`,t=b.getComponent(node,T);
        layout(b,node,{rect_size:[Math.max(88,t.RectSize.x),88]});
        const c=b.getComponent(node,S).Color;b.patchComponent(node,S,{Color:{...c,a:1}});
      }
      for(const speed of [5,10,20])hit(b,`${p}/ReplayControls/Speed${speed}`);
    }
    if(n==='ExpeditionMaintenanceUI'){
      const p='ScreenRoot/Window/CharacterTab/AvatarPanel/SkillBoxContainer/SkillBoxTemplate';
      layout(b,p,{rect_size:[88,88]});
    }
    if(n==='QuestAchievementUI')compensateCloseScale(b);
    if(n==='OperationsAdminUI')require('./patch_operator_account_reset_page.cjs').applyAccountResetPage(b);
    if(n==='HeadquartersUI')for(const [p,key]of [
      ['ScreenRoot/Window/ContentRoot/CHAMPIONS/RosterHeading','ui.headquarters.131'],
      ['ScreenRoot/Window/ContentRoot/CHAMPIONS/StrategyHeading','ui.auto.085'],
      ['SettingsRoot/Window/Content/MotionLabel','ui.settings.020']])
      b.patchComponent(p,'MOD.Core.TextGUIRendererComponent',{Text:key,IsLocalizationKey:true,AllowAutomaticTranslation:true});
    b.write(file);
  }
  // System confirmation and toast must remain above every authored screen and tutorial film.
  const fs=require('node:fs');let order=0,display=0;
  for(const f of fs.readdirSync('ui').filter(f=>f.endsWith('.ui')&&!['PopupGroup.ui','ToastGroup.ui'].includes(f))){
    const b=UIBuilder.read('ui/'+f),root=b.listEntities()[0];
    const group=b.getComponent(root.path,'MOD.Core.UIGroupComponent');
    if(group?.GroupType===2)continue; // editor-only surfaces do not participate
    order=Math.max(order,group?.GroupOrder||0);display=Math.max(display,b.find(root.path).jsonString.displayOrder||0);
  }
  for(const [i,n]of ['PopupGroup','ToastGroup'].entries()){
    const b=UIBuilder.read(`ui/${n}.ui`);
    b.patch(n,{display_order:display+(i+1)*10});
    b.patchComponent(n,'MOD.Core.UIGroupComponent',{GroupOrder:order+(i+1)*10});b.write(`ui/${n}.ui`);
  }
  return names;
}
module.exports={apply,hit,repairHelp,repairMaintenance,repairBoss,repairDropSkills,repairOperator,repairAuditControls};
if(require.main===module)console.log('UI_QA_REPAIR_WRITTEN '+apply().join(','));
