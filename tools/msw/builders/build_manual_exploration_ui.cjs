const { UIBuilder } = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");

const R = {
  panel:"25e9e89579644202805f535d038a9edb", paper:"c24adedc9faa457daf4e4aae7cd663bb",
  button:"9bb8e4d004fb46bb9c1b528b3c1ebf9f", ok:"e22dca176e7c48b39d5b40554b546e22",
  close:"221e0368e59b4a5981903eb78ac7513d", forest:"2d0a6f543b184cacbe0e127e1c2daed5",
  ore:"d5d290cfd3f6426bb9dfff5a09e59a94", eventFx:"b0ed201c87ae4babb0b09c424deace8e",
  arrow:"81c583edfd514e0d9aa255b20c429097",
  supply:"8f60ea094565421192284c7b364382d5",
  mobility:"8d9f209bbfe14892ba1fa25e88fa446e",
  closureClock:"d90898f3f65541f6ab9a24806eb166a5"
};
const BODY = "3cf4cb29ae344577b9eed37e531688a4";
const LOOK = {
  guardian:{body:BODY,hair:"0cc2f40189c541e386db182b4cb81350",face:"081392f20552422eabfa0b1f932e329c",coat:"ccdf63054b0c4497a41cec2f9dcf6fe8",pants:"c7d62b453c3a429cbfb7214b6d93cf15",shoes:"8a67bb2ad02044f09b014e21b2949283",one:"a40025ecab024ecfbb61bdc3490ace7d"},
  scout:{body:BODY,hair:"56a38384231746d3b2c06e4cbba7756c",face:"8dc3e76d51d449b28a4953a2162aac74",coat:"7c32c34f75bd4272b1fe4645c1cf5292",pants:"60cd69af40d34427b25023b6b283fb57",shoes:"d17c62c7a81b43abaad097f53da9091d",two:"b38cb173f5554259aeafaeb9f7afd948"},
  mage:{body:BODY,hair:"90bddaded5c049d5a531ce388c3613ca",face:"b19ecdf523b74f3ba79887e2899dbe22",longcoat:"e571cf6d0fe34b14a3626e1dfcc340c1",shoes:"8d90bfb6fcb44494b7053bb313911f21",two:"6f25cf0054ad48bfa700fc5aa7648968"}
};

const b = UIBuilder.read("ui/ManualExplorationUI.ui");
function text(path,value,o={}){
  const minSize=o.min_size??o.min_font_size??10;
  b.text(path,value,{...o,min_size:minSize});
  b.patchComponent(path,"MOD.Core.TextGUIRendererComponent",{Font:"Maple",BestFit:o.bestfit??false,MinSize:minSize,Overflow:o.overflow??0});
}
function button(path,value,o={}){
  const imageRuid=o.image_ruid||R.button;
  b.button(path,value,{rect_size:[220,76],font_size:26,image_ruid:imageRuid,bg_color:"#FFFFFF",alpha:1,color:imageRuid===R.ok?"#653122":"#FFF8E8",...o});
  b.patchComponent(path,"MOD.Core.TextGUIRendererComponent",{Font:"Maple",FontStyle:1,BestFit:true,MinSize:18,Overflow:1});
}
function closeButton(path,o={}){
  button(path,"",{anchor:"top-right",pos:[-24,-24],rect_size:[88,88],image_ruid:R.close,alpha:0,color:"#FFFFFF",display_order:1000,...o});
  b.sprite(`${path}/Icon`,{rect_size:[48,48],image_ruid:R.close,color:"#FFFFFF",alpha:1,raycast:false,display_order:1001});
}
function avatar(path,look,o={}){
  b.avatar(path,{anchor:o.anchor||"middle-center",pos:o.pos||[0,0],rect_size:o.rect_size||[230,320],pivot:o.pivot||[0.5,0],preserve_avatar:1,raycast:false,enable:o.enable??true,display_order:o.display_order});
  b.addComponent(path,"MOD.Core.CostumeManagerComponent",{"@type":"MOD.Core.CostumeManagerComponent",DefaultEquipUserId:"",UseCustomEquipOnly:true,CustomBodyEquip:look.body,CustomHairEquip:look.hair,CustomFaceEquip:look.face,CustomCoatEquip:look.coat||"",CustomPantsEquip:look.pants||"",CustomLongcoatEquip:look.longcoat||"",CustomShoesEquip:look.shoes,CustomOneHandedWeaponEquip:look.one||"",CustomTwoHandedWeaponEquip:look.two||"",Enable:true});
}

if (b.find("OpenButton")) b.remove("OpenButton");
if (b.find("ScreenRoot/Window/CommandPanel/GaugeText")) b.remove("ScreenRoot/Window/CommandPanel/GaugeText");

b.empty("ScreenRoot",{anchor:"stretch",enable:false});
b.panel("ScreenRoot/Dim",{anchor:"stretch",color:"#000000",alpha:0.35,raycast:true});
b.panel("ScreenRoot/Window",{rect_size:[1840,1000],color:"#4A2E18",alpha:1,raycast:true});
// Large expedition title removed — dungeon name lives in ThemeBadge at top-center.
text("ScreenRoot/Window/Title","",{anchor:"top-center",pos:[0,-54],rect_size:[1050,70],size:44,bold:true,color:"#FFF1C8",outline:true,outline_color:"#241308",outline_width:4,display_order:900,enable:false});
closeButton("ScreenRoot/Window/CloseButton");
b.panel("ScreenRoot/Window/ThemeBadge",{anchor:"top-center",pos:[0,-54],pivot:[0.5,1],rect_size:[420,58],color:"#274C24",alpha:0.94,raycast:false,display_order:900});
text("ScreenRoot/Window/ThemeBadge/Text","초록 이끼 숲",{rect_size:[400,48],size:26,bold:true,color:"#FFF5D6",bestfit:true,min_font_size:18,overflow:1,display_order:901});
// ThemeBadge is 420px and centered, so its right edge is x=210. The help control sits
// just past that edge in the brown header, not on the green map panel.
button("ScreenRoot/Window/RuleCodexButton","ui.manual.help.button",{anchor:"top-center",pivot:[0.5,1],pos:[302,-54],rect_size:[160,88],font_size:24,display_order:910});

// Top-Right Header HUD: Positioned right above CommandPanel (X = 650, center = 920 - 270)
b.empty("ScreenRoot/Window/HeaderStatus",{anchor:"top-right",pos:[-270,-36],pivot:[0.5,0.5],rect_size:[420,50],display_order:950,enable:true});

// Supply Chip
b.panel("ScreenRoot/Window/HeaderStatus/SupplyChip",{anchor:"middle-center",pos:[-140,0],pivot:[0.5,0.5],rect_size:[132,46],color:"#21160F",alpha:0.88,raycast:false,display_order:951});
b.sprite("ScreenRoot/Window/HeaderStatus/SupplyChip/Icon",{anchor:"middle-left",pos:[24,0],pivot:[0.5,0.5],rect_size:[34,34],image_ruid:R.supply,color:"#FFFFFF",raycast:false,display_order:952});
text("ScreenRoot/Window/HeaderStatus/SupplyChip/Value","30/30",{anchor:"middle-right",pos:[-44,0],pivot:[0.5,0.5],rect_size:[80,38],size:22,bold:true,color:"#FFF1C8",alignment:5,bestfit:true,min_font_size:16,overflow:1,display_order:952});

// Mobility Chip
b.panel("ScreenRoot/Window/HeaderStatus/MobilityChip",{anchor:"middle-center",pos:[0,0],pivot:[0.5,0.5],rect_size:[132,46],color:"#21160F",alpha:0.88,raycast:false,display_order:951});
b.sprite("ScreenRoot/Window/HeaderStatus/MobilityChip/Icon",{anchor:"middle-left",pos:[24,0],pivot:[0.5,0.5],rect_size:[34,34],image_ruid:R.mobility,color:"#FFFFFF",raycast:false,display_order:952});
text("ScreenRoot/Window/HeaderStatus/MobilityChip/Value","12",{anchor:"middle-right",pos:[-44,0],pivot:[0.5,0.5],rect_size:[80,38],size:22,bold:true,color:"#FFF1C8",alignment:5,bestfit:true,min_font_size:16,overflow:1,display_order:952});

// Closure Chip
b.panel("ScreenRoot/Window/HeaderStatus/ClosureChip",{anchor:"middle-center",pos:[140,0],pivot:[0.5,0.5],rect_size:[132,46],color:"#21160F",alpha:0.88,raycast:false,display_order:951});
b.sprite("ScreenRoot/Window/HeaderStatus/ClosureChip/Icon",{anchor:"middle-left",pos:[24,0],pivot:[0.5,0.5],rect_size:[34,34],image_ruid:R.closureClock,color:"#FFFFFF",raycast:false,display_order:952});
text("ScreenRoot/Window/HeaderStatus/ClosureChip/Value","45틱",{anchor:"middle-right",pos:[-44,0],pivot:[0.5,0.5],rect_size:[80,38],size:22,bold:true,color:"#FFD43B",alignment:5,bestfit:true,min_font_size:16,overflow:1,display_order:952});

// Escape Port Status (Cleanly separated below the chips / above CommandPanel)
b.sprite("ScreenRoot/Window/HeaderStatus/PortStatusBadge",{anchor:"middle-center",pos:[0,-58],pivot:[0.5,0.5],rect_size:[416,34],image_ruid:R.panel,color:"#21160F",alpha:0.88,raycast:false,display_order:951});
text("ScreenRoot/Window/HeaderStatus/PortStatusBadge","탈출포트 개방까지 45틱",{anchor:"middle-center",pos:[0,-58],pivot:[0.5,0.5],rect_size:[416,34],size:18,bold:true,color:"#57D96B",outline:true,outline_color:"#170F0D",outline_width:2,alignment:4,bestfit:true,min_font_size:15,overflow:1,display_order:952});

b.panel("ScreenRoot/Window/MapPanel",{pos:[-245,-45],rect_size:[1320,790],color:"#F5E7C0",alpha:1,raycast:true,display_order:10});
b.panel("ScreenRoot/Window/MapPanel/ThemeBackdrop",{anchor:"stretch",image_ruid:"d025b2a8ae064e9a83f73164028782fa",color:"#FFFFFF",alpha:1,raycast:false,display_order:0});
b.panel("ScreenRoot/Window/MapPanel/ThemeWash",{anchor:"stretch",color:"#FFFFFF",alpha:0.12,raycast:false,display_order:0});
b.panel("ScreenRoot/Window/CommandPanel",{pos:[650,-45],rect_size:[430,790],color:"#FFF3D6",alpha:1,raycast:true,display_order:20});
["ScreenRoot/Window/MapPanel/RuleCodexButton","ScreenRoot/Window/MapPanel/EdgeLayer","ScreenRoot/Window/MapPanel/NodeLayer","ScreenRoot/Window/MapPanel/RivalLayer","ScreenRoot/Window/MapPanel/PartyMarker"].forEach((p)=>{ if (b.find(p)) b.remove(p); });
// Preserve authored node-coordinate spacing. GraphClip is the rectangular viewport:
// pooled graph children are clipped at the MapPanel edge while ApplyMapCamera keeps
// the current party centered so off-screen progression remains reachable.
const GRAPH_CLIP="ScreenRoot/Window/MapPanel/GraphClip";
const GRAPH="ScreenRoot/Window/MapPanel/GraphClip/GraphHost";
// MapPanel's authored rect. anchor:"stretch" alone is NOT enough: the runtime resolves these
// nodes from RectSize, not from the stretch anchors, so leaving RectSize at the UIEmpty default
// (200x200 for the mask, 100x100 for the hosts) shrank the mask to a ~119x119 world-space square
// and clipped away every graph node - including the party's current node. Measured 2026-08-27 via
// UITransformComponent:GetWorldCorners(). Keep this in sync with the MapPanel panel() call above.
const MAP_RECT=[1320,790];
b.mask(GRAPH_CLIP,{shape:0,anchor:"stretch",rect_size:MAP_RECT,color:"#FFFFFF",alpha:0,raycast:false,display_order:1});
b.patch(GRAPH_CLIP,{offset_min:[0,0],offset_max:[0,0],rect_size:MAP_RECT});
if (b.hasComponent(GRAPH_CLIP,"MOD.Core.SoftMaskComponent")) {
  b.removeComponent(GRAPH_CLIP,"MOD.Core.SoftMaskComponent");
}
if (!b.hasComponent(GRAPH_CLIP,"MOD.Core.MaskComponent")) {
  throw new Error("GraphClip requires MOD.Core.MaskComponent");
}
if (b.hasComponent("ScreenRoot/Window/MapPanel","MOD.Core.MaskComponent")) {
  b.removeComponent("ScreenRoot/Window/MapPanel","MOD.Core.MaskComponent");
}
// Keep these stretch-anchored with an explicit MAP_RECT. That is the configuration that shipped at
// 95105202, where these layers were direct children of MapPanel with anchors 0,0->1,1 and
// RectSize 1320x790, and ApplyMapCamera's anchoredPosition scroll worked. When GraphClip/GraphHost
// were introduced the layers kept the stretch anchors but lost the explicit RectSize, so they fell
// back to the UIEmpty default (100x100) - do not "fix" that by switching the anchor mode.
function graphHost(path, displayOrder){
  b.panel(path,{anchor:"stretch",rect_size:MAP_RECT,color:"#DDEFC9",alpha:0,raycast:false,display_order:displayOrder});
  b.patch(path,{offset_min:[0,0],offset_max:[0,0],rect_size:MAP_RECT});
}
graphHost(GRAPH, 1);
graphHost(`${GRAPH}/EdgeLayer`, 1);
graphHost(`${GRAPH}/NodeLayer`, 100);
graphHost(`${GRAPH}/RivalLayer`, 800);

// Runtime pool templates — one authored copy per layer; ManualExplorationMapPresenterLogic clones on demand.
function buildNodePrefab(path){
  button(path,"",{pos:[0,0],rect_size:[92,88],font_size:1,image_ruid:R.button,alpha:0,enable:false,display_order:100});
  b.sprite(`${path}/Occluder`,{rect_size:[84,66],image_ruid:R.button,color:"#F5E7C0",raycast:false,display_order:1});
  b.sprite(`${path}/Visual`,{rect_size:[80,62],image_ruid:R.button,color:"#624024",raycast:false,display_order:2});
  b.sprite(`${path}/Visited`,{rect_size:[82,64],image_ruid:R.button,color:"#4E7FAE",raycast:false,enable:false,display_order:3});
  b.sprite(`${path}/Ready`,{rect_size:[86,68],image_ruid:R.ok,color:"#57D96B",raycast:false,enable:false,display_order:4});
  b.sprite(`${path}/Current`,{rect_size:[88,70],image_ruid:R.ok,color:"#FFD43B",raycast:false,enable:false,display_order:5});
  text(`${path}/Label`,"",{pos:[0,9],rect_size:[78,32],size:24,bold:true,color:"#FFFFFF",outline:true,outline_color:"#241308",outline_width:3,bestfit:true,min_font_size:20,overflow:1});
  b.panel(`${path}/TypeBadge`,{pos:[0,-20],rect_size:[78,28],color:"#21160F",alpha:0.95,raycast:false,enable:false,display_order:7});
  text(`${path}/TypeBadge/TypeText`,"",{rect_size:[76,27],size:19,bold:true,color:"#FFFFFF",outline:true,outline_color:"#000000",outline_width:2,bestfit:true,min_font_size:16,overflow:1});
}
function buildEdgePrefab(path){
  b.panel(path,{pos:[0,0],rect_size:[100,5],color:"#8F744A",alpha:0.92,raycast:false,enable:false,display_order:1});
}
function buildRivalPrefab(path){
  b.empty(path,{pos:[0,0],rect_size:[80,88],enable:false,display_order:800});
  b.sprite(`${path}/Badge`,{pos:[0,-2],rect_size:[64,54],image_ruid:R.ok,color:"#E76868",raycast:false,display_order:1});
  avatar(`${path}/Avatar`,LOOK.scout,{pos:[0,-11],pivot:[0.5,0],rect_size:[46,68],display_order:2});
  b.panel(`${path}/TagBackground`,{pos:[0,-42],rect_size:[112,40],color:"#21160F",alpha:0.88,raycast:false,display_order:3});
  text(`${path}/Tag`,"AI",{pos:[0,-42],rect_size:[106,34],size:24,bold:true,color:"#FFFFFF",outline:true,outline_color:"#241308",outline_width:2,bestfit:true,min_font_size:20,overflow:1,display_order:4});
}
buildNodePrefab(`${GRAPH}/NodeLayer/NodePrefab`);
buildEdgePrefab(`${GRAPH}/EdgeLayer/EdgePrefab`);
buildRivalPrefab(`${GRAPH}/RivalLayer/RivalPrefab`);
b.sprite(`${GRAPH}/PartyMarker`,{pos:[0,310],rect_size:[100,82],image_ruid:R.ok,color:"#FFE46B",raycast:false,display_order:1000});
avatar(`${GRAPH}/PartyMarker/Avatar`,LOOK.scout,{pos:[0,-14],pivot:[0.5,0],rect_size:[72,98],display_order:1001});

text("ScreenRoot/Window/CommandPanel/StatusText","탐험 상태",{anchor:"top-center",pos:[0,-45],rect_size:[370,64],size:26,bold:true,color:"#55351B",bestfit:true,min_font_size:20,overflow:1});
text("ScreenRoot/Window/CommandPanel/RivalSummaryText","경쟁 소대 준비 중",{anchor:"top-center",pos:[0,-120],rect_size:[360,54],size:24,bold:true,color:"#8A3D35",bestfit:true,min_font_size:20,overflow:1});
// Command-panel buttons are held at >=92px tall so audit_ui_qa's TOUCH_TARGET gate stays green on
// mobile; the vertical pos values are spaced to match. Editing ui/ManualExplorationUI.ui directly
// does not survive a builder re-run - change the sizes here.
button("ScreenRoot/Window/CommandPanel/EscapeButton","탈출 포트 사용",{anchor:"bottom-center",pos:[0,290],rect_size:[386,92],image_ruid:R.ok,font_size:26,enable:false});
button("ScreenRoot/Window/CommandPanel/Action1Button","정찰",{anchor:"bottom-center",pos:[-100,200],rect_size:[186,92],image_ruid:R.ok,font_size:26});
text("ScreenRoot/Window/CommandPanel/Action1CooldownText","",{anchor:"bottom-center",pos:[-100,120],rect_size:[186,26],size:19,bold:true,color:"#111111",alignment:4,bestfit:true,min_font_size:14,overflow:1});
button("ScreenRoot/Window/CommandPanel/Action2Button","대기",{anchor:"bottom-center",pos:[100,200],rect_size:[186,92],font_size:26});
text("ScreenRoot/Window/CommandPanel/Action2CooldownText","",{anchor:"bottom-center",pos:[100,120],rect_size:[186,26],size:19,bold:true,color:"#111111",alignment:4,bestfit:true,min_font_size:14,overflow:1});
button("ScreenRoot/Window/CommandPanel/InventoryButton","가방",{anchor:"bottom-center",pos:[0,32],rect_size:[386,92],font_size:26});

// Local-only exploration cargo overlay. Runtime owns GridView recycling and never mutates the Run snapshot.
b.panel("ScreenRoot/Window/InventoryRoot",{rect_size:[980,620],color:"#FFF3D6",alpha:1,raycast:true,enable:false,display_order:2200});
text("ScreenRoot/Window/InventoryRoot/Title","탐험 가방",{anchor:"top-center",pos:[0,-54],rect_size:[720,70],size:42,bold:true,color:"#55351B",display_order:2202});
closeButton("ScreenRoot/Window/InventoryRoot/CloseButton",{pos:[-24,-24],rect_size:[88,88],display_order:2210});
b.gridView("ScreenRoot/Window/InventoryRoot/Grid",{anchor:"top-center",pos:[-160,-142],rect_size:[560,420],color:"#E8D7B4",alpha:0.72,raycast:true,display_order:2202,total_count:0,cell_size:{x:250,y:118},fixed_count:2,fixed_type:0,spacing:{x:16,y:16},padding:[0,0,0,0],use_scroll:true,scroll_bar_visible:1,scroll_bar_thickness:10});
button("ScreenRoot/Window/InventoryRoot/ItemTemplate","",{anchor:"top-left",pos:[40,-150],rect_size:[250,118],font_size:1,enable:false,display_order:2203});
b.sprite("ScreenRoot/Window/InventoryRoot/ItemTemplate/Icon",{anchor:"middle-left",pos:[48,0],rect_size:[72,72],color:"#FFFFFF",raycast:false,display_order:2204});
text("ScreenRoot/Window/InventoryRoot/ItemTemplate/Label","",{anchor:"top-left",pos:[92,-20],rect_size:[140,42],size:23,bold:true,color:"#55351B",alignment:3,bestfit:true,min_font_size:17,overflow:1,display_order:2204});
text("ScreenRoot/Window/InventoryRoot/ItemTemplate/Quantity","",{anchor:"bottom-right",pos:[-18,18],rect_size:[120,42],size:26,bold:true,color:"#8A5B22",alignment:5,display_order:2204});
text("ScreenRoot/Window/InventoryRoot/DetailText","자원을 선택하면 설명이 표시됩니다.",{pos:[310,20],rect_size:[280,300],size:25,bold:true,color:"#5B432D",bestfit:true,min_font_size:19,overflow:1,alignment:3,display_order:2203});

// Full-screen gathering presentation. It deliberately behaves like a scene change while keeping the authoritative Run on the server.
b.empty("ScreenRoot/ActivityRoot",{anchor:"stretch",enable:false,display_order:3000});
b.sprite("ScreenRoot/ActivityRoot/Forest",{anchor:"stretch",image_ruid:R.forest,color:"#FFFFFF",raycast:false});
b.panel("ScreenRoot/ActivityRoot/Shade",{anchor:"stretch",color:"#102913",alpha:0.28,raycast:true});
text("ScreenRoot/ActivityRoot/Title","자원 지대 탐색",{anchor:"top-center",pos:[0,-72],rect_size:[900,80],size:48,bold:true,color:"#FFF1C8",outline:true,outline_color:"#17351D",outline_width:4});
text("ScreenRoot/ActivityRoot/ActivityLog","소대가 자원 위치로 이동합니다.",{anchor:"top-center",pos:[0,-155],rect_size:[1180,70],size:28,bold:true,color:"#FFFFFF",outline:true,outline_color:"#17351D",outline_width:3});
avatar("ScreenRoot/ActivityRoot/Guardian",LOOK.guardian,{pos:[-430,-360],rect_size:[220,310]});
avatar("ScreenRoot/ActivityRoot/Scout",LOOK.scout,{pos:[0,-360],rect_size:[220,310]});
avatar("ScreenRoot/ActivityRoot/Mage",LOOK.mage,{pos:[430,-360],rect_size:[220,310]});
for(const [i,x] of [-430,0,430].entries()) b.sprite(`ScreenRoot/ActivityRoot/Ore${i+1}`,{pos:[x,-310],pivot:[0.5,0],rect_size:[190,130],image_ruid:R.ore,color:"#FFFFFF",raycast:false});
b.empty("ScreenRoot/ActivityRoot/SealedChest",{pos:[430,-310],pivot:[0.5,0],rect_size:[280,190],enable:false,display_order:30});
b.panel("ScreenRoot/ActivityRoot/SealedChest/Body",{pos:[0,45],rect_size:[238,106],color:"#70401F",alpha:1,raycast:false,display_order:31});
b.panel("ScreenRoot/ActivityRoot/SealedChest/Lid",{pos:[0,115],rect_size:[260,72],color:"#8D5A2D",alpha:1,raycast:false,display_order:32});
b.panel("ScreenRoot/ActivityRoot/SealedChest/Band",{pos:[0,66],rect_size:[42,146],color:"#D4A23D",alpha:1,raycast:false,display_order:33});
b.panel("ScreenRoot/ActivityRoot/SealedChest/Lock",{pos:[0,68],rect_size:[62,62],color:"#F0C64A",alpha:1,raycast:false,display_order:34});
text("ScreenRoot/ActivityRoot/SealedChest/Label","봉인 상자",{pos:[0,-30],rect_size:[230,46],size:25,bold:true,color:"#FFF1C8",outline:true,outline_color:"#241308",outline_width:3,display_order:35});
b.panel("ScreenRoot/ActivityRoot/TrapNotice",{pos:[0,100],rect_size:[820,150],color:"#3B1A10",alpha:0.96,raycast:false,enable:false});
text("ScreenRoot/ActivityRoot/TrapNotice/Text","함정 감지! 정찰 대원이 해체를 시작합니다.",{rect_size:[760,110],size:32,bold:true,color:"#FFD96A",outline:true,outline_color:"#000000",outline_width:3});

b.panel("ScreenRoot/ActivityRoot/MiniGamePopup",{rect_size:[960,660],color:"#FFF3D6",alpha:1,raycast:true,enable:false,display_order:4000});
b.upsertComponent("ScreenRoot/ActivityRoot/MiniGamePopup","MOD.Core.UITouchReceiveComponent",{
  "@type":"MOD.Core.UITouchReceiveComponent",Enable:true
});
text("ScreenRoot/ActivityRoot/MiniGamePopup/GameTitle","채광하기",{anchor:"top-center",pos:[0,-66],rect_size:[760,70],size:42,bold:true,color:"#55351B"});
text("ScreenRoot/ActivityRoot/MiniGamePopup/Instruction","표시된 목표에 맞춰 조작하세요.",{anchor:"top-center",pos:[0,-145],rect_size:[820,80],size:26,bold:true,color:"#6A4B2B"});
text("ScreenRoot/ActivityRoot/MiniGamePopup/ScoreText","",{anchor:"bottom-left",pos:[42,38],rect_size:[260,48],size:24,bold:true,color:"#8A5B22",bestfit:true,min_font_size:19,overflow:1,alignment:3});
button("ScreenRoot/ActivityRoot/MiniGamePopup/ActionButton","타이밍!",{anchor:"bottom-center",pos:[0,48],rect_size:[300,96],image_ruid:R.ok,font_size:28});

b.empty("ScreenRoot/ActivityRoot/MiniGamePopup/MiningPanel",{rect_size:[820,330],enable:false});
b.panel("ScreenRoot/ActivityRoot/MiniGamePopup/MiningPanel/Gauge",{pos:[0,-20],rect_size:[700,70],color:"#5B432D",alpha:1,raycast:false});
b.panel("ScreenRoot/ActivityRoot/MiniGamePopup/MiningPanel/Gauge/Target",{pos:[270,0],rect_size:[130,62],color:"#66D56B",alpha:1,raycast:false});
text("ScreenRoot/ActivityRoot/MiniGamePopup/MiningPanel/Gauge/Target/Max","MAX",{rect_size:[120,54],size:24,bold:true,color:"#17351D",outline:true,outline_color:"#FFFFFF",outline_width:2,display_order:2});
b.panel("ScreenRoot/ActivityRoot/MiniGamePopup/MiningPanel/Gauge/Needle",{pos:[-330,0],rect_size:[18,86],color:"#FFD43B",alpha:1,raycast:false});
text("ScreenRoot/ActivityRoot/MiniGamePopup/MiningPanel/Hint","오른쪽 최대 지점에 가까울수록 더 많은 광석을 얻습니다.",{pos:[0,90],rect_size:[760,60],size:25,bold:true,color:"#55351B"});

b.empty("ScreenRoot/ActivityRoot/MiniGamePopup/LockPanel",{rect_size:[820,330],enable:false});
b.panel("ScreenRoot/ActivityRoot/MiniGamePopup/LockPanel/Track",{pos:[0,-20],rect_size:[700,70],color:"#5B432D",alpha:1,raycast:false});
b.panel("ScreenRoot/ActivityRoot/MiniGamePopup/LockPanel/Track/Target",{pos:[170,0],rect_size:[115,62],color:"#5CCBEA",alpha:1,raycast:false});
b.panel("ScreenRoot/ActivityRoot/MiniGamePopup/LockPanel/Track/Needle",{pos:[-330,0],rect_size:[18,86],color:"#FFD43B",alpha:1,raycast:false});
text("ScreenRoot/ActivityRoot/MiniGamePopup/LockPanel/Hint","푸른 안전 구간 안에서 자물쇠를 해제하세요.",{pos:[0,90],rect_size:[760,60],size:25,bold:true,color:"#55351B"});

b.empty("ScreenRoot/ActivityRoot/MiniGamePopup/SpikePanel",{rect_size:[820,350],enable:false});
// One authored spike cell is cloned by ManualExplorationActivityPresenterLogic at runtime.
b.panel("ScreenRoot/ActivityRoot/MiniGamePopup/SpikePanel/Cell1",{pos:[-270,90],rect_size:[150,82],color:"#8B7552",alpha:1,raycast:false});
// A UITouchReceiveComponent needs a raycastable renderer on the same entity in
// this popup.  The previous touchReceive-only entity sat behind the popup's
// raycast target, so pointer drags never reached the minigame handlers.
b.panel("ScreenRoot/ActivityRoot/MiniGamePopup/SpikePanel/DragSurface",{
  anchor:"middle-center",pos:[0,0],rect_size:[720,320],color:"#FFFFFF",alpha:0.01,
  raycast:true,display_order:100
});
b.upsertComponent("ScreenRoot/ActivityRoot/MiniGamePopup/SpikePanel/DragSurface","MOD.Core.UITouchReceiveComponent",{
  "@type":"MOD.Core.UITouchReceiveComponent",Enable:true
});
b.panel("ScreenRoot/ActivityRoot/MiniGamePopup/SpikePanel/DragCursor",{pos:[-270,90],rect_size:[42,42],color:"#FFD43B",alpha:1,raycast:false,display_order:10});

b.empty("ScreenRoot/ActivityRoot/MiniGamePopup/ArrowPanel",{pos:[0,-72],rect_size:[820,270],enable:false});
b.panel("ScreenRoot/ActivityRoot/MiniGamePopup/ArrowPanel/Arena",{rect_size:[720,240],color:"#DDE9D2",alpha:0.85,raycast:false});
b.panel("ScreenRoot/ActivityRoot/MiniGamePopup/ArrowPanel/Player",{pos:[-280,0],rect_size:[54,70],color:"#57D96B",alpha:1,raycast:false,display_order:20});
for(let i=1;i<=6;i++) {
  b.panel(`ScreenRoot/ActivityRoot/MiniGamePopup/ArrowPanel/Arrow${i}`,{pos:[-300+(i-1)*120,-110+((i*73)%220)],rect_size:[94,22],color:"#8D245B",alpha:1,raycast:false,display_order:10});
  text(`ScreenRoot/ActivityRoot/MiniGamePopup/ArrowPanel/Arrow${i}/Head`,">",{pos:[52,0],rect_size:[38,48],size:38,bold:true,color:"#F05B9A",outline:true,outline_color:"#4B1230",outline_width:2,display_order:11});
}

b.empty("ScreenRoot/EventRoot",{anchor:"stretch",enable:false,display_order:3500});
b.panel("ScreenRoot/EventRoot/Dim",{anchor:"stretch",color:"#071108",alpha:0.82,raycast:true});
b.panel("ScreenRoot/EventRoot/Window",{rect_size:[1240,800],color:"#2E2015",alpha:1,raycast:true});
b.sprite("ScreenRoot/EventRoot/Window/Forest",{anchor:"stretch",image_ruid:R.forest,color:"#9AC49A",raycast:false});
b.panel("ScreenRoot/EventRoot/Window/Shade",{anchor:"stretch",color:"#101A10",alpha:0.48,raycast:false});
b.sprite("ScreenRoot/EventRoot/Window/EventFx",{pos:[0,90],rect_size:[620,390],image_ruid:R.eventFx,color:"#FFFFFF",raycast:false});
text("ScreenRoot/EventRoot/Window/EventTitle","숲의 룬 제단",{anchor:"top-center",pos:[0,-66],rect_size:[900,80],size:46,bold:true,color:"#FFF1C8",outline:true,outline_color:"#17351D",outline_width:4});
text("ScreenRoot/EventRoot/Window/EventLog","오래된 룬이 빛나며 숲의 기억을 보여 줍니다.",{anchor:"bottom-center",pos:[0,190],rect_size:[1040,150],size:30,bold:true,color:"#FFFFFF",outline:true,outline_color:"#102010",outline_width:3});
button("ScreenRoot/EventRoot/Window/ContinueButton","기억을 확인하고 계속",{anchor:"bottom-center",pos:[0,62],rect_size:[380,96],image_ruid:R.ok,font_size:27});
button("ScreenRoot/EventRoot/Window/PassButton","아니오",{anchor:"bottom-center",pos:[140,62],rect_size:[240,94],font_size:30,enable:false});

// Node function yes/no choice (monster hunt / resource gather). Authored Enable=false until Presenter opens it.
b.empty("ScreenRoot/NodeFunctionChoiceRoot",{anchor:"stretch",enable:false,display_order:3600});
b.panel("ScreenRoot/NodeFunctionChoiceRoot/Dim",{anchor:"stretch",color:"#100B08",alpha:0.72,raycast:true});
b.panel("ScreenRoot/NodeFunctionChoiceRoot/Window",{rect_size:[920,500],color:"#170F0D",alpha:1,raycast:true,image_ruid:"360816ef52c648b788f50821e360e732"});
text("ScreenRoot/NodeFunctionChoiceRoot/Window/Title","",{anchor:"top-center",pos:[0,-38],pivot:[0.5,1],rect_size:[820,76],size:50,bold:true,color:"#FFF1C8",enable:false});
text("ScreenRoot/NodeFunctionChoiceRoot/Window/Body","",{pos:[0,50],rect_size:[800,210],size:29,bold:true,color:"#FFF5D6",bestfit:true,min_font_size:22,overflow:1});
button("ScreenRoot/NodeFunctionChoiceRoot/Window/YesButton","예",{pos:[-140,-140],rect_size:[240,94],font_size:30});
button("ScreenRoot/NodeFunctionChoiceRoot/Window/NoButton","아니오",{pos:[140,-140],rect_size:[240,94],font_size:30});

// Same-node squad encounter decision. The three outcomes remain explicit and never overload node actions.
b.empty("ScreenRoot/EncounterRoot",{anchor:"stretch",enable:false,display_order:3700});
b.panel("ScreenRoot/EncounterRoot/Dim",{anchor:"stretch",color:"#100B08",alpha:0.72,raycast:true});
b.panel("ScreenRoot/EncounterRoot/Window",{rect_size:[980,650],color:"#FFF3D6",alpha:1,raycast:true});
text("ScreenRoot/EncounterRoot/Window/Title","다른 탐험 소대와 조우",{anchor:"top-center",pos:[0,-72],rect_size:[820,76],size:42,bold:true,color:"#55351B",outline:true,outline_color:"#FFFFFF",outline_width:2});
text("ScreenRoot/EncounterRoot/Window/Body","같은 노드에 도착했습니다. 행동을 선택하세요.",{pos:[0,70],rect_size:[800,210],size:29,bold:true,color:"#5B432D",bestfit:true,min_font_size:22,overflow:1});
button("ScreenRoot/EncounterRoot/Window/AttackButton","전투개시",{anchor:"bottom-center",pos:[-290,72],rect_size:[240,94],font_size:28});
button("ScreenRoot/EncounterRoot/Window/CooperateButton","협력한다",{anchor:"bottom-center",pos:[0,72],rect_size:[240,94],image_ruid:R.ok,font_size:28});
button("ScreenRoot/EncounterRoot/Window/RetreatButton","후퇴한다",{anchor:"bottom-center",pos:[290,72],rect_size:[240,94],font_size:28});

// Abandon expedition button (Pinned to the bottom-left inside MapPanel)
if (b.find("ScreenRoot/Window/AbandonButton")) b.remove("ScreenRoot/Window/AbandonButton");
button("ScreenRoot/Window/MapPanel/AbandonButton","원정 포기",{anchor:"bottom-left",pos:[16,16],rect_size:[170,92],font_size:24,display_order:1500});

// Abandon expedition confirmation popup
b.empty("ScreenRoot/AbandonConfirmRoot",{anchor:"stretch",enable:false,display_order:4000});
b.panel("ScreenRoot/AbandonConfirmRoot/Dim",{anchor:"stretch",color:"#100B08",alpha:0.75,raycast:true});
b.panel("ScreenRoot/AbandonConfirmRoot/Window",{rect_size:[880,480],color:"#1C130E",alpha:1,raycast:true,image_ruid:"360816ef52c648b788f50821e360e732"});
text("ScreenRoot/AbandonConfirmRoot/Window/Title","원정 포기",{anchor:"top-center",pos:[0,-42],rect_size:[760,60],size:38,bold:true,color:"#FFA8A8",outline:true,outline_color:"#2A0808",outline_width:3});
text("ScreenRoot/AbandonConfirmRoot/Window/Body","원정을 포기하시겠습니까?\n원정에서 얻은 자원과 경험치를 모두 잃고,\n원정에 소모된 에너지는 돌려받을 수 없습니다.",{anchor:"middle-center",pos:[0,15],rect_size:[780,180],size:25,bold:true,color:"#FFF0E6",alignment:4,bestfit:true,min_font_size:20,overflow:1});
button("ScreenRoot/AbandonConfirmRoot/Window/YesButton","예",{anchor:"bottom-center",pos:[-140,55],rect_size:[220,92],font_size:28,image_ruid:R.button});
button("ScreenRoot/AbandonConfirmRoot/Window/NoButton","아니오",{anchor:"bottom-center",pos:[140,55],rect_size:[220,92],font_size:28,image_ruid:R.ok});

// Rival avatars and slash effect for encounter approach scene.
// Placed in ActivityRoot alongside ally avatars (GatherGuardian/Scout/Mage) so both parties render together.
avatar("ScreenRoot/ActivityRoot/Rival1",LOOK.guardian,{pos:[330,-120],rect_size:[180,250],enable:false,display_order:10});
avatar("ScreenRoot/ActivityRoot/Rival2",LOOK.scout,{pos:[470,-120],rect_size:[180,250],enable:false,display_order:11});
avatar("ScreenRoot/ActivityRoot/Rival3",LOOK.mage,{pos:[610,-120],rect_size:[180,250],enable:false,display_order:12});
b.sprite("ScreenRoot/ActivityRoot/Slash",{pos:[0,-120],rect_size:[400,200],image_ruid:R.eventFx,color:"#FFFFFF",raycast:false,enable:false,display_order:15});

b.patch("ScreenRoot/Window/Title",{display_order:900,enable:false});
b.patch("ScreenRoot/Window/ThemeBadge",{display_order:900});
b.patch("ScreenRoot/Window/RuleCodexButton",{display_order:910});
b.patch("ScreenRoot/Window/CloseButton",{display_order:1000});
b.patch("ScreenRoot/Window/CloseButton/Icon",{display_order:1001});
b.patch("ScreenRoot/Window/InventoryRoot/CloseButton",{display_order:2210});
b.patch("ScreenRoot/Window/InventoryRoot/CloseButton/Icon",{display_order:2211});
b.patch("ScreenRoot/Window/InventoryRoot",{display_order:2200});
b.patch("ScreenRoot/Window/InventoryRoot/Grid",{display_order:2201});
b.patch("ScreenRoot/Window/InventoryRoot/ItemTemplate",{display_order:2202});
b.patch("ScreenRoot/Window/InventoryRoot/DetailText",{display_order:2203});
b.patch("ScreenRoot/Window/InventoryRoot/Title",{display_order:2205});

if (b.find("OpenButton")) b.remove("OpenButton");
if (b.find("ScreenRoot/EncounterRoot/Window/Rival1")) b.remove("ScreenRoot/EncounterRoot/Window/Rival1");
if (b.find("ScreenRoot/EncounterRoot/Window/Rival2")) b.remove("ScreenRoot/EncounterRoot/Window/Rival2");
if (b.find("ScreenRoot/EncounterRoot/Window/Rival3")) b.remove("ScreenRoot/EncounterRoot/Window/Rival3");
if (b.find("ScreenRoot/EncounterRoot/Window/Slash")) b.remove("ScreenRoot/EncounterRoot/Window/Slash");

require('./patch_exploration_journal_ui.cjs').patchJournal(b);
b.write("ui/ManualExplorationUI.ui",{lint:true,strict:true,lint_verbose:true,bind:{mlua:"RootDesk/MyDesk/Exploration/UI/ManualExplorationUILogic.mlua",props:{
  ScreenRoot:"ScreenRoot",CloseButton:"ScreenRoot/Window/CloseButton",TitleText:"ScreenRoot/Window/Title",
  ThemeBackdrop:"ScreenRoot/Window/MapPanel/ThemeBackdrop",ThemeBadge:"ScreenRoot/Window/ThemeBadge",ThemeBadgeText:"ScreenRoot/Window/ThemeBadge/Text",
  ActivityForest:"ScreenRoot/ActivityRoot/Forest",EventForest:"ScreenRoot/EventRoot/Window/Forest",
  EscapeButton:"ScreenRoot/Window/CommandPanel/EscapeButton",Action1Button:"ScreenRoot/Window/CommandPanel/Action1Button",Action1CooldownText:"ScreenRoot/Window/CommandPanel/Action1CooldownText",Action2Button:"ScreenRoot/Window/CommandPanel/Action2Button",Action2CooldownText:"ScreenRoot/Window/CommandPanel/Action2CooldownText",InventoryButton:"ScreenRoot/Window/CommandPanel/InventoryButton",
  AbandonButton:"ScreenRoot/Window/MapPanel/AbandonButton",RuleCodexButton:"ScreenRoot/Window/RuleCodexButton",
  AbandonConfirmRoot:"ScreenRoot/AbandonConfirmRoot",AbandonConfirmTitle:"ScreenRoot/AbandonConfirmRoot/Window/Title",AbandonConfirmBody:"ScreenRoot/AbandonConfirmRoot/Window/Body",
  AbandonConfirmYesButton:"ScreenRoot/AbandonConfirmRoot/Window/YesButton",AbandonConfirmNoButton:"ScreenRoot/AbandonConfirmRoot/Window/NoButton",
  InventoryRoot:"ScreenRoot/Window/InventoryRoot",InventoryCloseButton:"ScreenRoot/Window/InventoryRoot/CloseButton",InventoryTitleText:"ScreenRoot/Window/InventoryRoot/Title",InventoryGridView:"ScreenRoot/Window/InventoryRoot/Grid",InventoryItemTemplate:"ScreenRoot/Window/InventoryRoot/ItemTemplate",InventoryDetailText:"ScreenRoot/Window/InventoryRoot/DetailText",
  HeaderStatusRoot:"ScreenRoot/Window/HeaderStatus",
  HeaderSupplyText:"ScreenRoot/Window/HeaderStatus/SupplyChip/Value",
  HeaderMobilityText:"ScreenRoot/Window/HeaderStatus/MobilityChip/Value",
  HeaderClosureText:"ScreenRoot/Window/HeaderStatus/ClosureChip/Value",
  HeaderPortText:"ScreenRoot/Window/HeaderStatus/PortStatusBadge",
  StatusText:"ScreenRoot/Window/CommandPanel/StatusText",
  RivalSummaryText:"ScreenRoot/Window/CommandPanel/RivalSummaryText",PartyMarker:"ScreenRoot/Window/MapPanel/GraphClip/GraphHost/PartyMarker",
  ActivityRoot:"ScreenRoot/ActivityRoot",ActivityTitle:"ScreenRoot/ActivityRoot/Title",ActivityLog:"ScreenRoot/ActivityRoot/ActivityLog",TrapNotice:"ScreenRoot/ActivityRoot/TrapNotice",
  GatherGuardian:"ScreenRoot/ActivityRoot/Guardian",GatherScout:"ScreenRoot/ActivityRoot/Scout",GatherMage:"ScreenRoot/ActivityRoot/Mage",
  Ore1:"ScreenRoot/ActivityRoot/Ore1",Ore2:"ScreenRoot/ActivityRoot/Ore2",Ore3:"ScreenRoot/ActivityRoot/Ore3",SealedChest:"ScreenRoot/ActivityRoot/SealedChest",
  MiniGamePopup:"ScreenRoot/ActivityRoot/MiniGamePopup",MiniGameTitle:"ScreenRoot/ActivityRoot/MiniGamePopup/GameTitle",MiniGameInstruction:"ScreenRoot/ActivityRoot/MiniGamePopup/Instruction",MiniGameScore:"ScreenRoot/ActivityRoot/MiniGamePopup/ScoreText",
  MiniGameActionButton:"ScreenRoot/ActivityRoot/MiniGamePopup/ActionButton",MiningPanel:"ScreenRoot/ActivityRoot/MiniGamePopup/MiningPanel",MiningNeedle:"ScreenRoot/ActivityRoot/MiniGamePopup/MiningPanel/Gauge/Needle",
  LockPanel:"ScreenRoot/ActivityRoot/MiniGamePopup/LockPanel",LockNeedle:"ScreenRoot/ActivityRoot/MiniGamePopup/LockPanel/Track/Needle",SpikePanel:"ScreenRoot/ActivityRoot/MiniGamePopup/SpikePanel",
  SpikeDragSurface:"ScreenRoot/ActivityRoot/MiniGamePopup/SpikePanel/DragSurface",SpikeCursor:"ScreenRoot/ActivityRoot/MiniGamePopup/SpikePanel/DragCursor",ArrowPanel:"ScreenRoot/ActivityRoot/MiniGamePopup/ArrowPanel",
  ArrowDragSurface:"ScreenRoot/ActivityRoot/MiniGamePopup",ArrowPlayer:"ScreenRoot/ActivityRoot/MiniGamePopup/ArrowPanel/Player",
  EventRoot:"ScreenRoot/EventRoot",EventTitle:"ScreenRoot/EventRoot/Window/EventTitle",EventLog:"ScreenRoot/EventRoot/Window/EventLog",EventContinueButton:"ScreenRoot/EventRoot/Window/ContinueButton",EventPassButton:"ScreenRoot/EventRoot/Window/PassButton",
  NodeFunctionChoiceRoot:"ScreenRoot/NodeFunctionChoiceRoot",NodeFunctionChoiceTitle:"ScreenRoot/NodeFunctionChoiceRoot/Window/Title",NodeFunctionChoiceBody:"ScreenRoot/NodeFunctionChoiceRoot/Window/Body",
  NodeFunctionChoiceYesButton:"ScreenRoot/NodeFunctionChoiceRoot/Window/YesButton",NodeFunctionChoiceNoButton:"ScreenRoot/NodeFunctionChoiceRoot/Window/NoButton",
  EncounterRoot:"ScreenRoot/EncounterRoot",EncounterTitle:"ScreenRoot/EncounterRoot/Window/Title",EncounterBody:"ScreenRoot/EncounterRoot/Window/Body",
  EncounterAttackButton:"ScreenRoot/EncounterRoot/Window/AttackButton",EncounterCooperateButton:"ScreenRoot/EncounterRoot/Window/CooperateButton",EncounterRetreatButton:"ScreenRoot/EncounterRoot/Window/RetreatButton",
  EncounterRival1:"ScreenRoot/ActivityRoot/Rival1",EncounterRival2:"ScreenRoot/ActivityRoot/Rival2",EncounterRival3:"ScreenRoot/ActivityRoot/Rival3",EncounterSlash:"ScreenRoot/ActivityRoot/Slash",
  EventEffectEntity:"ScreenRoot/EventRoot/Window/EventFx",
  NodePrefab:"ScreenRoot/Window/MapPanel/GraphClip/GraphHost/NodeLayer/NodePrefab",EdgePrefab:"ScreenRoot/Window/MapPanel/GraphClip/GraphHost/EdgeLayer/EdgePrefab",RivalPrefab:"ScreenRoot/Window/MapPanel/GraphClip/GraphHost/RivalLayer/RivalPrefab"
}}});
console.log(JSON.stringify({output:"ui/ManualExplorationUI.ui",entities:b.listEntities().length,prefabs:["NodePrefab","EdgePrefab","RivalPrefab"]}));

const { execSync } = require("child_process");
execSync("node tools/msw/generate_priority1_view_bindings.cjs", { stdio: "inherit" });
