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
if (b.find(H+'/HomeCosmeticText')) b.patch(H+'/HomeCosmeticText', { enable: false, rect_size: [0, 0], pos: [0, 0] });

// 1. Root and Window (1920x1080 full screen frame, top header y: 0~128)
b.patch('ScreenRoot',{anchor:'stretch',pos:[0,0],rect_size:[1920,1080]});
b.patch('ScreenRoot/Dim',{anchor:'stretch',pos:[0,0],rect_size:[1920,1080]});
rect(W, 0, 0, 1920, 1080);
rect(W+'/ContentRoot', 216, 144, 1488, 776);
b.patch(H,{anchor:'middle-center',pos:[0,0],rect_size:[1920,1080]});

// 2. Top Header chrome (centered inside the ~128px top header bar at y: 0~128)
rect(W+'/HeaderText', 240, 28, 620, 72);
font(W+'/HeaderText', 44);
b.patchComponent(W+'/HeaderText', T, {HorizontalAlignment: 1, VerticalAlignment: 512});

b.patch(W+'/SettingsButton', {anchor:'top-right', pivot:[0.5,0.5], pos:[-240, -64], rect_size:[160, 68]});
font(W+'/SettingsButton', 28);

b.patch(W+'/CloseButton', {anchor:'top-right', pivot:[0.5,0.5], pos:[-240, -64], rect_size:[160, 68], enable: false});

b.patch(W+'/StateText', {anchor:'top-right', pivot:[1,0.5], pos:[-380, -64], rect_size:[340, 48]});
font(W+'/StateText', 26);

// 3. LeaguePanel & 12 Standings Rows with dedicated column entities (y: 168~828, h=660, w=1000)
rect(H+'/LeaguePanel', 240, 168, 1000, 660);
b.patch(H+'/LeaguePanel/HeaderText', {anchor:'top-left', pivot:[0,1], pos:[26, -58], rect_size:[948, 32]});
font(H+'/LeaguePanel/HeaderText', 24);
b.patchComponent(H+'/LeaguePanel/HeaderText', T, {Text:'ui.league.060', IsLocalizationKey:true, VerticalAlignment:512});

for (let i = 1; i <= 12; i++) {
  const p = H+'/LeaguePanel/Row' + i, y = -98 - (i - 1) * 46;
  // Row container: displays Rank ("1위") on the left and full-width gold highlight for isPlayer
  b.patch(p, {anchor:'top-left', pivot:[0,1], pos:[26, y], rect_size:[948, 42]});
  font(p, 26);
  b.patchComponent(p, T, {VerticalAlignment: 512, HorizontalAlignment: 1, Padding:{left:16, right:0, top:0, bottom:0}});
  
  // Emblem sprite slot
  b.patch(p+'Emblem', {anchor:'top-left', pivot:[0,1], pos:[96, y - 5], rect_size:[32, 32]});
  
  // Team name column
  if (!b.find(p+'Name')) b.text(p+'Name', '', {anchor:'top-left', pivot:[0,1], pos:[140, y], rect_size:[340, 42], size:26});
  else b.patch(p+'Name', {anchor:'top-left', pivot:[0,1], pos:[140, y], rect_size:[340, 42]});
  b.patchComponent(p+'Name', T, {VerticalAlignment: 512, HorizontalAlignment: 1, BestFit: false, FontSize: 26, MinSize: 26, MaxSize: 26});
  
  // Matches played column (경기)
  if (!b.find(p+'Played')) b.text(p+'Played', '', {anchor:'top-left', pivot:[0,1], pos:[500, y], rect_size:[90, 42], size:26});
  else b.patch(p+'Played', {anchor:'top-left', pivot:[0,1], pos:[500, y], rect_size:[90, 42]});
  b.patchComponent(p+'Played', T, {VerticalAlignment: 512, HorizontalAlignment: 2, BestFit: false, FontSize: 26, MinSize: 26, MaxSize: 26});
  
  // Points column (승점)
  if (!b.find(p+'Points')) b.text(p+'Points', '', {anchor:'top-left', pivot:[0,1], pos:[610, y], rect_size:[100, 42], size:26});
  else b.patch(p+'Points', {anchor:'top-left', pivot:[0,1], pos:[610, y], rect_size:[100, 42]});
  b.patchComponent(p+'Points', T, {VerticalAlignment: 512, HorizontalAlignment: 2, BestFit: false, FontSize: 26, MinSize: 26, MaxSize: 26});
  
  // Performance/Score column (탐험 성과)
  if (!b.find(p+'Score')) b.text(p+'Score', '', {anchor:'top-left', pivot:[0,1], pos:[730, y], rect_size:[224, 42], size:26});
  else b.patch(p+'Score', {anchor:'top-left', pivot:[0,1], pos:[730, y], rect_size:[224, 42]});
  b.patchComponent(p+'Score', T, {VerticalAlignment: 512, HorizontalAlignment: 4, Padding:{left:0, right:16, top:0, bottom:0}, BestFit: false, FontSize: 26, MinSize: 26, MaxSize: 26});
}

// 4. FacilityPanel on the right (y: 168~828, h=660, w=408 matching LeaguePanel)
rect(H+'/FacilityPanel', 1272, 168, 408, 660);
b.patch(H+'/FacilityPanel/Title', {anchor:'top-center', pivot:[0.5,0.5], pos:[0, -40], rect_size:[360, 48]});
font(H+'/FacilityPanel/Title', 32);

// Facility 6 buttons: starting at y=236, comfortably spaced below panel title
const facility = ['AllianceButton','ChampionsButton','HistoryButton','OperationsButton','ConvenienceButton','LeagueProfileButton'];
for (let i = 0; i < facility.length; i++) {
  rect(H+'/'+facility[i], 1288 + (i % 2) * 192, 236 + Math.floor(i / 2) * 100, 184, 88);
  b.patchComponent(H+'/'+facility[i], T, {FontSize: 28, MinSize: 22, MaxSize: 28, BestFit: true, FontColor: b.getComponent(H+'/AllianceButton', T).FontColor});
}

// Aux 4 buttons: starting at y=546
const aux = ['LiveOpsButton','ObjectivesButton','GuideButton','AdminButton'];
for (let i = 0; i < aux.length; i++) {
  const p = W+'/'+aux[i];
  rect(p, 1288 + (i % 2) * 192, 546 + Math.floor(i / 2) * 100, 184, 88);
  b.patchComponent(p, S, {ImageRUID: b.getComponent(H+'/AllianceButton', S).ImageRUID, Type: 1, Color: {r: 1, g: 1, b: 1, a: 1}});
  b.patchComponent(p, T, {FontSize: 28, MinSize: 24, MaxSize: 28, BestFit: true, FontColor: b.getComponent(H+'/AllianceButton', T).FontColor});
}

// 5. League Action Buttons (below LeaguePanel, y: 840, h: 64)
rect(H+'/LeagueRechargeButton', 240, 840, 300, 64);
font(H+'/LeagueRechargeButton', 26);
rect(H+'/LeagueStartButton', 760, 840, 480, 64);
font(H+'/LeagueStartButton', 32);

// 6. Bottom Dock & Footer Buttons (w=1488 spanning x: 216~1704, y: 928, h: 124)
rect(H+'/Dock', 216, 928, 1488, 124);
const footer = ['ManagementButton','ManualButton','TransferMarketButton','ShopButton','ScoutButton','MailboxButton'];
for (let i = 0; i < footer.length; i++) {
  rect(H+'/'+footer[i], 236 + i * 242, 940, 234, 100);
  b.patchComponent(H+'/'+footer[i], T, {FontSize: 30, MinSize: 24, MaxSize: 30, BestFit: true});
}

b.write('ui/HeadquartersUI.ui');
console.log('HQ_LAYOUT entities=' + b.listEntities().length);

