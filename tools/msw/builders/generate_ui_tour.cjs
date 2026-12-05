/* Regenerate the Maker UI tour catalog using UIBuilder inspection only. */
const fs = require('node:fs');
const path = require('node:path');
const { UIBuilder } = require('./lib/project_ui_builder.cjs');
const { atomicReplace } = require('./dataset_generation_support.cjs');
const {localizeTourInventory,resolverMlua}=require('./lib/tour_locale_refs.cjs');
const excluded = {
  OperationsAdminUI: '운영자 관리', OperatorCommandConsoleUI: '운영자 명령',
  ReferenceUI: '사용되지 않는 스타일 예제', MiniGameTestUI: '개발용 설정 도구',
  SkillShowcaseUI: '개발용 스킬 도구', SoundShowcaseUI: '개발용 사운드 도구',
  ShowcaseMenuUI: 'Maker 전용 시연 메뉴', UITourUI: '둘러보기 도구 자체',
  InfiniteTowerEditorUI: '개발용 무한의탑 층 편집 도구',
  NotificationBadgeGroup: '빈 배지 호스트; 배지는 본부 화면에서 표시',
};
const labels = {
  HeadquartersUI:'본부', ExpeditionMaintenanceUI:'정비·창고', CharacterDetailUI:'외형',
  ExpeditionDispatchUI:'탐험 출발', ManualExplorationUI:'수동 탐험·미니게임',
  ExpeditionPresentationUI:'탐험·전투·결과', FacilityManagementUI:'치료소·스카우트',
  ShopUI:'상점', SkillChoiceUI:'고유·전승 스킬 선택', SkillLoadoutUI:'스킬 교체',
  SkillMasteryUI:'숙련도 투입', SupportInquiryUI:'유저 문의', PartyStatusHudUI:'전투 상태',
  MagicEngravingUI:'마법각인', WorkshopUI:'제작소', ManaRefineryUI:'마나 정제소', TransferMarketUI:'이적 시장', MailboxUI:'우편함',
  QuestAchievementUI:'임무·업적', LeagueEntryUI:'리그 참가',
  LeagueMatchSettlementUI:'리그 경기 결과', LeagueStandingsTransitionUI:'리그 순위·시즌 보상',
  IllustratedLoadingUI:'일러스트 로딩', PopupGroup:'알림·거래 영수증', ToastGroup:'토스트',
  ItemDetailPopupUI:'아이템 상세',
  TutorialGroup:'튜토리얼', MotionOverlayGroup:'획득·스킬 연출',
};
// Retained legacy geometry, purely decorative pieces and admin branches are not visits.
const ignored = /(?:^|\/)(?:ItemTemplate|RowTemplate|Template|\w*Template|Dim|Dimmer|Backdrop|StartupBlackout|TestControls|Dismiss\w*|LargeScreen\w*|WarehousePickerDim|CharacterRail|InstructorTab|SpecialTab|Left|Center|Right|MainWindow|LoadingSpinner|HeaderContentGrid|EventOutcomeFx)(?:\/|$)|\/Inbox(?:\/|$)/;
const noise = /(?:Icon|Theme|Badge|Arrow\d|Telegraph\d|HitFlash|Impact|Crack|Selected|SelectionMark|CostRow\d|LevelRow|StatusText|Footer|Cards|CheckTag|Chance|Shade|Forest|Illustration|Rival\d|Slash|SealedChest|DragGhost|LossEffects|Content$)/;
const defaults = {
  ExpeditionMaintenanceUI:['ScreenRoot/Window/Gallery'],
  FacilityManagementUI:['ScreenRoot/Window/Clinic'],
  ExpeditionDispatchUI:['ScreenRoot/Window/Content/DungeonStep'],
  ExpeditionPresentationUI:['SafeArea/NodeScreen'],
  SupportInquiryUI:['ScreenRoot/Window/Form'],
};
const extras = {
  ExpeditionMaintenanceUI:['ScreenRoot/Window/CharacterTab','ScreenRoot/Window/GrowthTab','ScreenRoot/Window/MemberChrome/Record','ScreenRoot/Window/EquipmentTab','ScreenRoot/Window/GrowthItemsTab'],
  HeadquartersUI:['ScreenRoot/Window/ContentRoot/HOME','ScreenRoot/Window/ContentRoot/ALLIANCE','ScreenRoot/Window/ContentRoot/ALLIANCE_SOCIAL','ScreenRoot/Window/ContentRoot/CHAMPIONS','ScreenRoot/Window/ContentRoot/REPORT'],
  ExpeditionDispatchUI:['ScreenRoot/Window/Content/DungeonStep','ScreenRoot/Window/Content/MembersStep','ScreenRoot/Window/Content/ConfirmStep'],
};
const entryDefaults = {
  ExpeditionMaintenanceUI:[{focus:'ScreenRoot/ItemDialogs',reveal:'ScreenRoot/ItemDialogs/Confirm'}],
  ManualExplorationUI:[
    {focus:'ScreenRoot/ActivityRoot',reveal:'ScreenRoot/ActivityRoot/MiniGamePopup/ArrowPanel'},
    {focus:'ScreenRoot/ActivityRoot/MiniGamePopup',reveal:'ScreenRoot/ActivityRoot/MiniGamePopup/ArrowPanel'},
  ],
};
const input = /(?:ButtonComponent|UITouchReceiveComponent|TextGUIRendererInputComponent|SliderComponent|JoystickComponent|GridViewComponent)$/;
const leagueSampleText = {
  RowTemplate:'{index}', RowNameTemplate:'탐험가 루나', RowPlayedTemplate:'8',
  RowPointsTemplate:'18', RowScoreTemplate:'6승 · 2패',
};
function scriptTypes(root) {
  const types=new Set();
  function visit(folder){for(const entry of fs.readdirSync(folder,{withFileTypes:true})){
    const file=path.join(folder,entry.name);
    if(entry.isDirectory())visit(file);
    else if(entry.name.endsWith('.mlua')){
      const text=fs.readFileSync(file,'utf8');
      const match=text.match(/@Component\s+script\s+(\w+)\s+extends\s+/);
      if(match)types.add('script.'+match[1]);
    }
  }}
  visit(path.join(root,'RootDesk'));
  return [...types].sort();
}
function inventory(root = process.cwd()) {
  const groups = [], pages = [], files = fs.readdirSync(path.join(root,'ui')).filter(f=>f.endsWith('.ui')).sort();
  // Preview clones follow the actual presenter stride, not a second layout constant.
  const leaguePresenter=fs.readFileSync(path.join(root,'RootDesk/MyDesk/Expedition/Presentation/HeadquartersLeaguePresenterLogic.mlua'),'utf8');
  const leaguePitch=leaguePresenter.match(/origin\.y - \(index - 1\) \* (\d+)/);
  if(!leaguePitch || Number(leaguePitch[1])<=0)throw new Error('League preview could not resolve the presenter row stride');
  const dismiss=fs.readFileSync(path.join(root,'RootDesk/MyDesk/Shared/UIShell/Screen/UIScreenDismissCatalogLogic.mlua'),'utf8');
  const codeOwners=[...dismiss.matchAll(/\{ screen = "([^"]+)", owner = "([^"]+)"[^\n]+size = "([SM])"/g)]
    .filter(m=>!/SUPPORT_INBOX|OPERATIONS_ADMIN|OPERATOR_COMMAND|MINIGAME_TEST|SKILL_SHOWCASE|SOUND_SHOWCASE/.test(m[1])&&!/\/Inbox(?:\/|$)/.test(m[2])).map(m=>m[2]);
  for (const file of files) {
    const key=path.basename(file,'.ui'); if(excluded[key]) continue;
    const b=UIBuilder.read(path.join(root,'ui',file)), prefix='/ui/'+key+'/';
    const es=b.listEntities().filter(e=>e.path.startsWith(prefix));
    const nodes=es.map(e=>{
      const cs=b.find(e.path).jsonString['@components']||[];
      const n={path:e.path.slice(prefix.length),enable:e.enable!==false};
      const remove=cs.filter(c=>c['@type'].startsWith('script.')||input.test(c['@type'])).map(c=>c['@type']);
      if(remove.length)n.remove=remove;
      const text=cs.find(c=>c['@type']==='MOD.Core.TextGUIRendererComponent');
      if(text)n.text=text.Text||'';
      if(key==='HeadquartersUI'&&n.path.startsWith('ScreenRoot/Window/ContentRoot/HOME/LeaguePanel/')&&/^Row(?:Emblem|Name|Played|Points|Score)?Template$/.test(e.name)){
        const t=b.getComponent(e.path,'MOD.Core.UITransformComponent');
        if(t.AlignmentOption!==4)throw new Error('League row preview requires top-left authored anchors: '+n.path);
        n.sampleRows={position:t.anchoredPosition,pivot:t.Pivot,count:6,spacing:Number(leaguePitch[1])};
        if(leagueSampleText[e.name]!==undefined)n.sampleRows.text=leagueSampleText[e.name];
      }
      return n;
    });
    const candidates=es.filter(e=>!ignored.test(e.path.slice(prefix.length))&&!noise.test(e.name)&&!/Button$/.test(e.name)&&es.filter(x=>x.path.startsWith(e.path+'/')).length>=(e.depth===1?1:2)&&(e.enable===false||e.depth===1)&&e.size?.[0]>=200&&e.size?.[1]>=90).map(e=>e.path.slice(prefix.length));
    const main=b.find('ScreenRoot')?'ScreenRoot':(b.find('Window')?'Window':candidates[0]||es.find(e=>e.depth===1&&!ignored.test(e.name))?.path.slice(prefix.length));
    const owners=codeOwners.filter(p=>p.startsWith(prefix)).map(p=>p.slice(prefix.length));
    const focus=[...new Set([main,...(extras[key]||[]),...candidates,...owners].filter(p=>p&&b.find(p)))];
    for(const p of focus)pages.push({group:key,focus:p,title:(labels[key]||key)+' / '+(p===main?'기본 화면':p.split('/').slice(-2).join(' · '))});
    const listHosts=new Set(es.filter(e=>b.hasComponent(e.path,'MOD.Core.GridViewComponent')||b.hasComponent(e.path,'script.RecycleScrollView')).map(e=>e.path.slice(prefix.length)));
    for(const n of nodes)if(/[Tt]emplate$/.test(n.path)&&!n.path.includes('/LossEffects/'))listHosts.add(n.path.slice(0,n.path.lastIndexOf('/')));
    const entries=entryDefaults[key]||[];
    for(const e of entries)if(!b.find(e.focus)||!b.find(e.reveal))throw new Error('UI tour entry default missing: '+key+'/'+e.focus);
    groups.push({key,roots:es.filter(e=>e.depth===1).map(e=>e.path.slice(prefix.length)),nodes,defaults:defaults[key]||[],branches:focus,listHosts:[...listHosts].sort(),entryDefaults:entries});
  }
  return {groups,pages,excluded,files,scriptTypes:scriptTypes(root)};
}
function generate(options = {}) {
  const data=localizeTourInventory(inventory(),process.cwd(),{appendMissingTitles:!options.catalogOnly}); const folder='RootDesk/MyDesk/Shared/UIShell/Testing';fs.mkdirSync(folder,{recursive:true});
  const methods=data.groups.map((g,i)=>`\t@ExecSpace("ClientOnly")\n\tmethod table Group${i+1}()\n\t\t-- Generated authored visibility and input removal metadata for ${g.key}.\n\t\treturn self:ResolveLocaleReferences(_HttpService:JSONDecode([=[${JSON.stringify(g)}]=]))\n\tend\n`).join('\n');
  const catalog=`@Logic\nscript UITourCatalogLogic extends Logic\n\n\t@ExecSpace("ClientOnly")\n\tmethod table ScriptTypes()\n\t\t-- All project component types, including scripts attached to runtime-generated UI cells.\n\t\treturn _HttpService:JSONDecode([=[${JSON.stringify({types:data.scriptTypes})}]=]).types\n\tend\n\n\t@ExecSpace("ClientOnly")\n\tmethod table Pages()\n\t\t-- Generated user-facing screen and conditional panel visits; admin branches are excluded.\n\t\treturn self:ResolveLocaleReferences(_HttpService:JSONDecode([=[${JSON.stringify({pages:data.pages})}]=])).pages\n\tend\n\n\t@ExecSpace("ClientOnly")\n\tmethod table Group(string key)\n\t\t-- Load one group's metadata lazily when its preview is needed.\n${data.groups.map((g,i)=>`\t\tif key == "${g.key}" then return self:Group${i+1}() end`).join('\n')}\n\t\treturn nil\n\tend\n\n${methods}\n${resolverMlua}\nend\n`;
  atomicReplace(folder+'/UITourCatalogLogic.mlua',Buffer.from(catalog,'utf8'));
  if(options.catalogOnly) return data;
  const ops=UIBuilder.read('ui/OperationsAdminUI.ui');
  if (ops.find('ScreenRoot/SafeArea/Window/OpsHeader/UITourButton')) ops.remove('ScreenRoot/SafeArea/Window/OpsHeader/UITourButton');
  ops.write('ui/OperationsAdminUI.ui');
  const b=fs.existsSync('ui/UITourUI.ui')?UIBuilder.read('ui/UITourUI.ui'):new UIBuilder('UITourUI',90,true);
  b.group('UITourUI',{group_order:90,group_type:2,default_show:true});
  b.empty('ScreenRoot',{anchor:'stretch',enable:false});
  b.panel('ScreenRoot/Background',{anchor:'stretch',color:'#101E2D',alpha:1,raycast:true});
  b.empty('ScreenRoot/PreviewHost',{pos:[0,64],rect_size:[1920,1080]});
  b.patchComponent('ScreenRoot/PreviewHost','MOD.Core.UITransformComponent',{UIScale:{x:0.78,y:0.78,z:1},Scale:{x:0.78,y:0.78,z:1}});
  b.upsertComponent('ScreenRoot/PreviewHost','MOD.Core.CanvasGroupComponent',{GroupAlpha:1,Interactable:false,BlocksRaycasts:true,Enable:true});
  b.panel('ScreenRoot/Toolbar',{pos:[0,-448],rect_size:[1840,172],color:'#183449',alpha:1});
  b.text('ScreenRoot/Toolbar/Title','UI 둘러보기',{pos:[-365,42],rect_size:[930,46],size:32,color:'#FFFFFF',alignment:3,bestfit:true});
  b.text('ScreenRoot/Toolbar/Source','예시 화면',{pos:[-365,-4],rect_size:[930,40],size:20,color:'#C6DCEC',alignment:3,bestfit:true});
  b.text('ScreenRoot/Toolbar/Hint','표시 전용 · 이전/다음 페이지 · 화면 묶음 이동 · 처음/끝에서 순환',{pos:[-365,-48],rect_size:[930,32],size:22,color:'#C6DCEC',alignment:3});
  // One row: screen-group jumps around the page steps, so 150 pages are reachable in a few presses.
  // patch_ui_tour_toolbar.cjs restyles these with the blue-soft button art after regeneration.
  for(const [name,label,x]of[['PreviousGroup','◀◀ 화면',180],['Previous','◀ 이전',332],['Next','다음 ▶',484],['NextGroup','화면 ▶▶',636],['Close','시연 메뉴',788]])b.button('ScreenRoot/Toolbar/'+name,label,{pos:[x,18],rect_size:[140,88],font_size:24,image_ruid:'ec1990ab72944d96b7d52caa2424fe24',color:'#FFFFFF',bg_color:'#FFFFFF'});
  b.patch('ScreenRoot/Toolbar',{display_order:10000});
  b.write('ui/UITourUI.ui');
  console.log(JSON.stringify({groups:data.groups.length,pages:data.pages.length,excluded:data.excluded}));
}
if(require.main===module)generate();
module.exports={inventory,generate,excluded};
