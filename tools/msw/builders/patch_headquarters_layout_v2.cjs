// Reapply the 07 HOME layout after legacy headquarters builders; preserves entity IDs.
const {UIBuilder}=require(process.cwd()+'/.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');
const b=UIBuilder.read('ui/HeadquartersUI.ui');
const W='ScreenRoot/Window', H=W+'/ContentRoot/HOME';
const T='MOD.Core.TextGUIRendererComponent', S='MOD.Core.SpriteGUIRendererComponent';
function rect(p,x,y,w,h){b.patch(p,{anchor:'middle-center',pivot:[0.5,0.5],pos:[x+w/2-960,540-y-h/2],rect_size:[w,h]});}
function font(p,n){b.patchComponent(p,T,{FontSize:n,MinSize:n,MaxSize:n,BestFit:false});}

// 0. Clean up unused legacy dummy screens to stay well within uiEntityMax budget (190)
const dummy = ['CHARACTER_DETAIL','CHARACTER_LIST','CLINIC','DUNGEON_SELECT','ENCOUNTER','EQUIPMENT','GROWTH_POLICY','INSTRUCTOR','MANUAL_MAP','REPLAY','SCOUT','SETTLEMENT','SQUAD','AUTO_DISPATCH','AUTO_WAIT'];
for (const s of dummy) {
  const p = W+'/ContentRoot/'+s;
  if (b.find(p+'/Body')) b.remove(p+'/Body');
  if (b.find(p+'/Title')) b.remove(p+'/Title');
  if (b.find(p)) b.remove(p);
}
if (b.find(H+'/FacilityPanel/Hint')) b.remove(H+'/FacilityPanel/Hint');
if (b.find(H+'/HomeCosmeticBadge')) b.remove(H+'/HomeCosmeticBadge');
// Keep HomeCosmeticText for script binding (UUID: 99b4a565-f0fd-4335-91b6-9a925bdca738), but disable it completely so it is invisible
if (!b.find(H+'/HomeCosmeticText')) {
  b.text(H+'/HomeCosmeticText', '', { enable: false, rect_size: [0, 0], pos: [0, 0] });
  const ent = b.find(H+'/HomeCosmeticText');
  if (ent) ent.id = '99b4a565-f0fd-4335-91b6-9a925bdca738';
} else {
  const ent = b.find(H+'/HomeCosmeticText');
  if (ent) ent.id = '99b4a565-f0fd-4335-91b6-9a925bdca738';
  b.patch(H+'/HomeCosmeticText', { enable: false, rect_size: [0, 0], pos: [0, 0] });
  b.patchComponent(H+'/HomeCosmeticText', T, { Text: '' });
}

// 1. Root and Window (1920x1080 full screen frame, top header y: 0~96)
b.patch('ScreenRoot',{anchor:'stretch',pos:[0,0],rect_size:[1920,1080]});
b.patch('ScreenRoot/Dim',{anchor:'stretch',pos:[0,0],rect_size:[1920,1080]});
rect(W, 0, 0, 1920, 1080);

// 1. Top Header bar: increased by 5% in height (96 -> 102px, y: 0~102)
if (!b.find(W+'/HeaderBg')) {
  b.image(W+'/HeaderBg', '', {
    anchor: 'top-center',
    pivot: [0.5, 0.5],
    pos: [0, -51],
    rect_size: [1920, 102],
    image_ruid: 'd7982a45762a4fb2b74cdbecf65dff17',
    color: { r: 0.176, g: 0.247, b: 0.337, a: 1 }
  });
} else {
  b.patch(W+'/HeaderBg', {
    anchor: 'top-center',
    pivot: [0.5, 0.5],
    pos: [0, -51],
    rect_size: [1920, 102]
  });
}
b.patchComponent(W+'/HeaderBg', S, {
  Color: { r: 0.176, g: 0.247, b: 0.337, a: 1 },
  Type: 1
});
b.find(W+'/HeaderBg').jsonString.displayOrder = 0;

// Sky blue background panel (ContentRoot): reduced in height to accommodate larger header and dock (y: 102~936, h=834)
const cr_x = 216 + 1488/2 - 960; // 0
const cr_y = 540 - 102 - 834/2;   // 21
rect(W+'/ContentRoot', 216, 102, 1488, 834);

// Offset HOME by -cr_x, -cr_y so all children of HOME share the exact same origin (0,0) as Window
b.patch(H, { anchor: 'middle-center', pivot: [0.5, 0.5], pos: [-cr_x, -cr_y], rect_size: [1920, 1080] });

// 2. Top Header chrome (centered inside the 102px header bar at y: 0~102)
rect(W+'/HeaderText', 240, 9, 620, 84);
font(W+'/HeaderText', 48);
b.patchComponent(W+'/HeaderText', T, {HorizontalAlignment: 1, VerticalAlignment: 512});
b.find(W+'/HeaderText').jsonString.displayOrder = 5;

b.patch(W+'/SettingsButton', {anchor:'top-right', pivot:[0.5,0.5], pos:[-240, -51], rect_size:[170, 74]});
font(W+'/SettingsButton', 30);
b.find(W+'/SettingsButton').jsonString.displayOrder = 6;

// Disable stray SettingsFieldLabel so 'ui.settings.006' is not shown on screen
if (b.find(W+'/SettingsFieldLabel')) {
  b.patch(W+'/SettingsFieldLabel', { anchor:'top-right', pivot:[0.5,0.5], pos:[0, 0], rect_size:[0, 0], enable: false });
  b.patchComponent(W+'/SettingsFieldLabel', T, { Text: '' });
}

b.patch(W+'/CloseButton', {anchor:'top-right', pivot:[0.5,0.5], pos:[-240, -51], rect_size:[170, 74], enable: false});

b.patch(W+'/StateText', {anchor:'top-right', pivot:[1,0.5], pos:[-390, -51], rect_size:[340, 48]});
font(W+'/StateText', 28);
b.find(W+'/StateText').jsonString.displayOrder = 5;

// 3. LeaguePanel: reduced height to fit between 102px header and 144px dock (y: 120~920, h=800, w=1016)
rect(H+'/LeaguePanel', 240, 120, 1016, 800);
// League status title enlarged to 32px with generous width so it fits cleanly on one line without wrapping
b.patchComponent(H+'/LeaguePanel', T, {
  FontSize: 32,
  MinSize: 26,
  MaxSize: 32,
  BestFit: false,
  VerticalAlignment: 256,
  HorizontalAlignment: 1,
  Padding: { left: 16, right: 16, top: 16, bottom: 0 }
});

// Table header labels (순위, 탐험대, 경기, 승점, 탐험 성과)
b.patch(H+'/LeaguePanel/HeaderText', {anchor:'top-left', pivot:[0,1], pos:[26, -78], rect_size:[960, 34]});
font(H+'/LeaguePanel/HeaderText', 26);
b.patchComponent(H+'/LeaguePanel/HeaderText', T, {Text:'ui.league.060', IsLocalizationKey:true, VerticalAlignment:512, Overflow:0});

for (let i = 1; i <= 12; i++) {
  const p = H+'/LeaguePanel/Row' + i, y = -122 - (i - 1) * 54;
  // Row container: displays Rank ("1위") on the left and full-width gold highlight for isPlayer
  // Padding left: 2 ensures '1위' aligns directly underneath '순위' (pos: 26)
  b.patch(p, {anchor:'top-left', pivot:[0,1], pos:[26, y], rect_size:[960, 48]});
  font(p, 28);
  b.patchComponent(p, T, {VerticalAlignment: 512, HorizontalAlignment: 1, Padding:{left:2, right:0, top:0, bottom:0}});
  
  // Emblem sprite slot
  b.patch(p+'Emblem', {anchor:'top-left', pivot:[0,1], pos:[86, y - 7], rect_size:[34, 34]});
  
  // Team name column (탐험대)
  if (!b.find(p+'Name')) b.text(p+'Name', '', {anchor:'top-left', pivot:[0,1], pos:[128, y], rect_size:[280, 48], size:28});
  else b.patch(p+'Name', {anchor:'top-left', pivot:[0,1], pos:[128, y], rect_size:[280, 48]});
  b.patchComponent(p+'Name', T, {VerticalAlignment: 512, HorizontalAlignment: 1, BestFit: false, FontSize: 28, MinSize: 28, MaxSize: 28});
  
  // Matches played column (경기) - centered directly under 경기 at x=483
  if (!b.find(p+'Played')) b.text(p+'Played', '', {anchor:'top-left', pivot:[0,1], pos:[443, y], rect_size:[80, 48], size:28});
  else b.patch(p+'Played', {anchor:'top-left', pivot:[0,1], pos:[443, y], rect_size:[80, 48]});
  b.patchComponent(p+'Played', T, {VerticalAlignment: 512, HorizontalAlignment: 2, BestFit: false, FontSize: 28, MinSize: 28, MaxSize: 28});
  
  // Points column (승점) - centered directly under 승점 at x=605
  if (!b.find(p+'Points')) b.text(p+'Points', '', {anchor:'top-left', pivot:[0,1], pos:[565, y], rect_size:[80, 48], size:28});
  else b.patch(p+'Points', {anchor:'top-left', pivot:[0,1], pos:[565, y], rect_size:[80, 48]});
  b.patchComponent(p+'Points', T, {VerticalAlignment: 512, HorizontalAlignment: 2, BestFit: false, FontSize: 28, MinSize: 28, MaxSize: 28});
  
  // Performance/Score column (탐험 성과) - centered directly under 탐험 성과 at x=779
  if (!b.find(p+'Score')) b.text(p+'Score', '', {anchor:'top-left', pivot:[0,1], pos:[669, y], rect_size:[220, 48], size:28});
  else b.patch(p+'Score', {anchor:'top-left', pivot:[0,1], pos:[669, y], rect_size:[220, 48]});
  b.patchComponent(p+'Score', T, {VerticalAlignment: 512, HorizontalAlignment: 2, BestFit: false, FontSize: 28, MinSize: 28, MaxSize: 28});
}

// 4. FacilityPanel on the right: reduced height to fit between header and bottom dock (y: 120~830, h=710, w=408)
rect(H+'/FacilityPanel', 1272, 120, 408, 710);
b.patch(H+'/FacilityPanel/Title', {anchor:'top-center', pivot:[0.5,0.5], pos:[0, -38], rect_size:[360, 44]});
font(H+'/FacilityPanel/Title', 32);

// Facility 6 buttons: starting at y=184, comfortably spaced below panel title
const facility = ['AllianceButton','ChampionsButton','HistoryButton','OperationsButton','ConvenienceButton','LeagueProfileButton'];
for (let i = 0; i < facility.length; i++) {
  rect(H+'/'+facility[i], 1288 + (i % 2) * 192, 184 + Math.floor(i / 2) * 94, 184, 84);
  b.patchComponent(H+'/'+facility[i], T, {FontSize: 26, MinSize: 18, MaxSize: 28, BestFit: true, FontColor: b.getComponent(H+'/AllianceButton', T).FontColor});
}

// Aux 4 buttons: starting at y=484, comfortably spaced
const aux = ['LiveOpsButton','ObjectivesButton','GuideButton','AdminButton'];
for (let i = 0; i < aux.length; i++) {
  const p = W+'/'+aux[i];
  rect(p, 1288 + (i % 2) * 192, 484 + Math.floor(i / 2) * 94, 184, 84);
  b.patchComponent(p, S, {ImageRUID: b.getComponent(H+'/AllianceButton', S).ImageRUID, Type: 1, Color: {r: 1, g: 1, b: 1, a: 1}});
  b.patchComponent(p, T, {FontSize: 28, MinSize: 24, MaxSize: 28, BestFit: true, FontColor: b.getComponent(H+'/AllianceButton', T).FontColor});
}

// 5. League Action Buttons: under FacilityPanel, matching bottom of LeaguePanel (y: 846~920, h=74)
rect(H+'/LeagueStartButton', 1272, 846, 408, 74);
font(H+'/LeagueStartButton', 32);
b.find(H+'/LeagueStartButton').jsonString.displayOrder = 10;

// LeagueRechargeButton: small gold badge button with '+' on the top-right corner of LeagueStartButton
rect(H+'/LeagueRechargeButton', 1636, 824, 46, 46);
b.patchComponent(H+'/LeagueRechargeButton', S, {
  Color: { r: 0.96, g: 0.77, b: 0.19, a: 1 },
  Type: 1
});
b.patchComponent(H+'/LeagueRechargeButton', T, {
  Text: '+',
  FontSize: 32,
  MinSize: 28,
  MaxSize: 32,
  BestFit: false,
  FontColor: { r: 0.18, g: 0.12, b: 0.03, a: 1 },
  HorizontalAlignment: 2,
  VerticalAlignment: 512
});
b.find(H+'/LeagueRechargeButton').jsonString.displayOrder = 15;

// 6. Bottom Dock & Footer Buttons: increased by 15% in height (124 -> 144px, attached to screen bottom at y: 936~1080)
rect(H+'/Dock', 216, 936, 1488, 144);
const footer = ['ManagementButton','ManualButton','TransferMarketButton','ShopButton','ScoutButton','MailboxButton'];
for (let i = 0; i < footer.length; i++) {
  rect(H+'/'+footer[i], 236 + i * 242, 948, 234, 120);
  b.patchComponent(H+'/'+footer[i], T, {FontSize: 32, MinSize: 24, MaxSize: 32, BestFit: true});
}

// Ensure HeaderBg renders BEHIND header text and buttons
const bgIdx = b.entities.findIndex(e => e.path.endsWith('/HeaderBg'));
if (bgIdx >= 0) {
  const [bgEntity] = b.entities.splice(bgIdx, 1);
  const targetIdx = b.entities.findIndex(e => e.path.endsWith('/HeaderText'));
  b.entities.splice(targetIdx >= 0 ? targetIdx : 0, 0, bgEntity);
}

b.write('ui/HeadquartersUI.ui');
console.log('HQ_LAYOUT entities=' + b.listEntities().length);

