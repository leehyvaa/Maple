const fs = require("node:fs");
const { UIBuilder } = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");

const R = {
  panel: "46e8524818bb4962b4192a59305ed9df", large: "4451f62837514c69853fe9feea7c34ac",
  inner: "24fd83e2b4324378b706c245093f2d4a", header: "3460c32c862b465ba482984562a11a1b",
  info: "be2df1ab4321430da2e24578b402f83a", button: "32da0f3eea2a442abac8ed97fdeb442b",
  ok: "0a0194a2dc554eaabe47240600e2b109", cancel: "c6d376a4daba46cea8f03166f8637f91",
  start: "8dd32e31466d4470992943556215a6e4", slot: "004e5fc9c660a1342a055ae7157e5aeb",
  selected: "a0ea29a36ce140049bcc088d25469dc5", gold: "b52e57c7de6948e89ba291abb678aca6",
  result: "dae61a53e2bb4037b7fb4b1d72c1e3d5", hp: "be2df1ab4321430da2e24578b402f83a",
  forest: "5598609307544aeaa55727553b95717c",
  base: "b44742a7c3de2604ba4999a54ae0b4ed",
  battleForest: "2d0a6f543b184cacbe0e127e1c2daed5",
  battleGround: "2b73e2c6c05143a192ea6d1a08966349",
  placementHex: "6aab22e3e8cf4ea891cbb50f2ef9745e",
};
// Static frame RUIDs are intentional for SpriteGUIRenderer: the old direct
// animationclip showed only a dark shadow layer in this UI replay canvas.
const SLIME = { stand: "ae3e4f6af0cb44248e6160430f0fb6f7" };
const BODY = "3cf4cb29ae344577b9eed37e531688a4";
const LOOK = {
  guardian: { body: BODY, hair: "0cc2f40189c541e386db182b4cb81350", face: "081392f20552422eabfa0b1f932e329c", coat: "ccdf63054b0c4497a41cec2f9dcf6fe8", pants: "c7d62b453c3a429cbfb7214b6d93cf15", shoes: "8a67bb2ad02044f09b014e21b2949283", one: "a40025ecab024ecfbb61bdc3490ace7d" },
  scout: { body: BODY, hair: "56a38384231746d3b2c06e4cbba7756c", face: "8dc3e76d51d449b28a4953a2162aac74", coat: "7c32c34f75bd4272b1fe4645c1cf5292", pants: "60cd69af40d34427b25023b6b283fb57", shoes: "d17c62c7a81b43abaad097f53da9091d", two: "b38cb173f5554259aeafaeb9f7afd948" },
  mage: { body: BODY, hair: "90bddaded5c049d5a531ce388c3613ca", face: "b19ecdf523b74f3ba79887e2899dbe22", longcoat: "e571cf6d0fe34b14a3626e1dfcc340c1", shoes: "8d90bfb6fcb44494b7053bb313911f21", two: "6f25cf0054ad48bfa700fc5aa7648968" },
};

const OUTPUT = "ui/ExpeditionPresentationUI.ui";
// Preserve existing path UUIDs across repeated authoring passes.  This keeps
// every ExpeditionPresentationUILogic binding stable while still allowing a clean-checkout build.
const b = fs.existsSync(OUTPUT)
  ? UIBuilder.read(OUTPUT)
  : new UIBuilder("ExpeditionPresentationUI", 5, true);
function text(path, value, options) {
  b.text(path, value, options);
  b.patchComponent(path, "MOD.Core.TextGUIRendererComponent", { Font: "Maple" });
}
function button(path, value, options = {}) {
  const fontSize = options.font_size || 27;
  b.button(path, value, {
    font_size: fontSize, color: "#173D67", bg_color: "#FFFFFF", ...options,
  });
  b.patchComponent(path, "MOD.Core.TextGUIRendererComponent", {
    Font: "Maple", FontStyle: 1, BestFit: true, MinSize: 22,
    MaxSize: fontSize, Overflow: 1,
  });
}
function sprite(path, options = {}) {
  // UIBuilder's generic sprite default is a dark 23.5%-opaque tint. The replay's
  // authored resources are final artwork, so render them at a neutral tint.
  b.sprite(path, { color: "#FFFFFF", alpha: 1, ...options });
}
function avatar(path, look, options = {}) {
  b.avatar(path, { anchor: options.anchor || "middle-center", pos: options.pos || [0, 0],
    rect_size: options.rect_size || [320, 480], pivot: options.pivot || [0.5, 0.5],
    preserve_avatar: 1, flip_x: options.flip_x ?? false,
    raycast: false, enable: options.enable ?? true });
  b.addComponent(path, "MOD.Core.CostumeManagerComponent", {
    "@type": "MOD.Core.CostumeManagerComponent", DefaultEquipUserId: "", UseCustomEquipOnly: true,
    CustomBodyEquip: look.body, CustomHairEquip: look.hair, CustomFaceEquip: look.face,
    CustomCoatEquip: look.coat || "", CustomPantsEquip: look.pants || "",
    CustomLongcoatEquip: look.longcoat || "", CustomShoesEquip: look.shoes,
    CustomOneHandedWeaponEquip: look.one || "", CustomTwoHandedWeaponEquip: look.two || "", Enable: true,
  });
}
function title(root, label) {
  sprite(root + "/Header", { anchor: "top-center", pos: [0, -82], rect_size: [920, 120], image_ruid: R.header });
  text(root + "/Header/Title", label, { rect_size: [760, 76], size: 44, bold: true, color: "#FFF9D8",
    outline: true, outline_color: "#173D67", outline_width: 3 });
}
function hp(path, x, color, y = 178) {
  // Transparent frame + solid red fill (Tint_Square_R20). Avoid quest/wood gauge art.
  sprite(path, { pos: [x, y], rect_size: [230, 24], image_ruid: R.info, color: "#FFFFFF", alpha: 0 });
  sprite(path + "/Fill", { anchor: "middle-left", pos: [7, 0], pivot: [0, 0.5],
    rect_size: [216, 14], image_ruid: R.hp, color: color || "#E61F1F" });
}

b.panel("Backdrop", { anchor: "stretch", color: "#0C2847", alpha: 0.94, raycast: true, enable: false });
sprite("Backdrop/Forest", { anchor: "stretch", image_ruid: R.forest, color: "#BFE8FF", alpha: 0.28 });
sprite("MainWindow", { pos: [0, -18], rect_size: [1380, 900], image_ruid: R.large, enable: false });
b.empty("SafeArea", { anchor: "stretch" });

b.empty("SafeArea/HomeScreen", { anchor: "stretch", enable: false });
title("SafeArea/HomeScreen", "던전 원정대");
text("SafeArea/HomeScreen/SubTitle", "세 명의 모험가와 숲의 슬라임을 돌파하세요!", {
  anchor: "top-center", pos: [0, -168], rect_size: [980, 48], size: 27, color: "#E7F6FF" });
sprite("SafeArea/HomeScreen/GoldPanel", { anchor: "top-right", pos: [-260, -185], rect_size: [320, 78], image_ruid: R.info });
sprite("SafeArea/HomeScreen/GoldPanel/Icon", { anchor: "middle-left", pos: [45, 0], rect_size: [52, 52], image_ruid: R.gold });
text("SafeArea/HomeScreen/GoldPanel/GoldText", "메소  0", { anchor: "middle-right", pos: [-28, 0],
  rect_size: [210, 54], size: 27, bold: true, color: "#7B4B12", bestfit: true,
  min_size: 22, max_size: 27, overflow: 1 });
[
  ["Guardian", -430, LOOK.guardian, "리온", "가디언"],
  ["Scout", 0, LOOK.scout, "로빈", "스카우트"],
  ["Mage", 430, LOOK.mage, "루미", "메이지"],
].forEach(([key, x, look, name, role]) => {
  const p = "SafeArea/HomeScreen/" + key + "Card";
  sprite(p, { pos: [x, 10], rect_size: [350, 360], image_ruid: R.inner });
  text(p + "/Name", name, { anchor: "top-center", pos: [0, -38], rect_size: [280, 48], size: 31, bold: true, color: "#244F78" });
  text(p + "/Role", role, { anchor: "bottom-center", pos: [0, 24], rect_size: [280, 34], size: 24, color: "#52738D" });
  avatar(p + "/Avatar", look, { pos: [0, -145], pivot: [0.5, 0], rect_size: [260, 300] });
});
button("SafeArea/HomeScreen/HomeStartButton", "원정 준비", { anchor: "bottom-center", pos: [-245, 86],
  rect_size: [430, 108], font_size: 33, image_ruid: R.start, bg_color: "#FFFFFF" });
button("SafeArea/HomeScreen/SystemMenuButton", "운영 메뉴", { anchor: "bottom-center", pos: [245, 86],
  rect_size: [430, 108], font_size: 31, image_ruid: R.button, bg_color: "#FFFFFF" });

b.empty("SafeArea/SquadScreen", { anchor: "stretch", enable: false });
// PAGE_TURN reveals this screen with CROSS_FADE_IN. Carry ALPHA on the screen
// container itself while keeping all squad controls eligible for input after settle.
b.upsertComponent("/ui/ExpeditionPresentationUI/SafeArea/SquadScreen", "MOD.Core.CanvasGroupComponent", {
  "@type": "MOD.Core.CanvasGroupComponent",
  GroupAlpha: 1,
  Interactable: true,
  BlocksRaycasts: true,
  Enable: true,
});
const hasDynamicSquad = Boolean(b.find("SafeArea/SquadScreen/Window"));
if (!hasDynamicSquad) {
  title("SafeArea/SquadScreen", "소대 캐릭터 편성");
}
// Older copies of this UI used three fixed cards. The current authored UI has a dynamic Window
// roster; keep this fallback only for clean checkouts that do not have that newer hierarchy.
if (!hasDynamicSquad) {
[
  ["Guardian", -480, "리온", "가디언", "HP 140  ·  공격 16", "전열을 지키는 검의 방패"],
  ["Scout", 0, "로빈", "스카우트", "HP 105  ·  공격 13", "먼 거리에서 화살을 연사"],
  ["Mage", 480, "루미", "메이지", "HP 95  ·  공격 19", "비전 폭발로 강력한 일격"],
].forEach(([key, x, name, role, stats, desc]) => {
  const p = "SafeArea/SquadScreen/" + key + "Card";
  sprite(p, { pos: [x, 15], rect_size: [420, 590], image_ruid: R.inner });
  sprite(p + "/Selected", { anchor: "top-center", pos: [0, -22], rect_size: [390, 420],
    image_ruid: R.selected, color: "#C9EEFF", alpha: 0.14 });
  text(p + "/Name", name, { anchor: "bottom-center", pos: [0, 132], rect_size: [350, 50], size: 34, bold: true,
    color: "#FFF4C9", outline: true, outline_color: "#173D67", outline_width: 3 });
  text(p + "/Role", role, { anchor: "bottom-center", pos: [0, 94], rect_size: [350, 38], size: 26, bold: true,
    color: "#244F78", outline: true, outline_color: "#FFFFFF", outline_width: 2 });
  text(p + "/Stats", stats, { anchor: "bottom-center", pos: [0, 58], rect_size: [370, 36], size: 24,
    color: "#FFFFFF", outline: true, outline_color: "#173D67", outline_width: 2,
    bestfit: true, min_size: 22, max_size: 24, overflow: 1 });
  text(p + "/Desc", desc, { anchor: "bottom-center", pos: [0, 24], rect_size: [380, 34], size: 24,
    color: "#E8F7FF", outline: true, outline_color: "#173D67", outline_width: 2,
    bestfit: true, min_size: 21, max_size: 24, overflow: 1 });
});
button("SafeArea/SquadScreen/SquadBackButton", "취소", { anchor: "bottom-center", pos: [-245, 56],
  rect_size: [300, 96], font_size: 29, image_ruid: R.cancel, bg_color: "#FFFFFF" });
button("SafeArea/SquadScreen/SquadConfirmButton", "이 편성 저장", { anchor: "bottom-center", pos: [180, 56],
  rect_size: [430, 96], font_size: 29, image_ruid: R.ok, bg_color: "#FFFFFF" });
}

// NodeScreen is the combat-stage container only. The prototype 3-node route
// (N01 야영지 → N02 슬라임 숲 → N03 정산 지점) and its "숲의 원정로" banner are gone:
// live exploration owns its map graph in ManualExplorationUI, where even the smallest
// dungeon has 20+ nodes. These removes migrate any previously authored .ui.
b.empty("SafeArea/NodeScreen", { anchor: "stretch", enable: false });
for (const legacyPath of ["SafeArea/NodeScreen/RoutePanel", "SafeArea/NodeScreen/Header"]) {
  if (b.find(legacyPath)) b.remove(legacyPath);
}

b.empty("SafeArea/NodeScreen/BattlePanel", { anchor: "stretch", enable: false });
sprite("SafeArea/NodeScreen/BattlePanel/Sky", { anchor: "stretch", image_ruid: R.base,
  color: "#BFE8FF" });
sprite("SafeArea/NodeScreen/BattlePanel/Forest", { anchor: "stretch", image_ruid: R.battleForest });
b.patchComponent("SafeArea/NodeScreen/BattlePanel/Forest", "MOD.Core.SpriteGUIRendererComponent",
  { PreserveSprite: 1 });
sprite("SafeArea/NodeScreen/BattlePanel/Ground", { anchor: "bottom-center", pos: [0, 0],
  pivot: [0.5, 0], rect_size: [1920, 250], image_ruid: R.battleGround });
text("SafeArea/NodeScreen/BattlePanel/ReplayStatusText", "서버 판정 리플레이", {
  anchor: "top-center", pos: [0, -42], rect_size: [700, 44], size: 27, bold: true,
  color: "#FFF5D8", outline: true, outline_color: "#24402A", outline_width: 3,
  bestfit: true, min_size: 23, max_size: 27, overflow: 1 });
text("SafeArea/NodeScreen/BattlePanel/SkillText", "", { anchor: "top-center", pos: [0, -83],
  rect_size: [800, 48], size: 29, bold: true, color: "#7C42B5", outline: true, outline_color: "#FFFFFF", outline_width: 2,
  bestfit: true, min_size: 23, max_size: 29, overflow: 1 });
sprite("SafeArea/NodeScreen/BattlePanel/Slime", { pos: [410, -290], pivot: [0.5, 0],
  rect_size: [180, 150], image_ruid: SLIME.stand, color: "#FFFFFF", alpha: 1 });
sprite("SafeArea/NodeScreen/BattlePanel/Monster2", { pos: [560, -290], pivot: [0.5, 0],
  rect_size: [180, 150], image_ruid: SLIME.stand, color: "#FFFFFF", alpha: 1, enable: false });
sprite("SafeArea/NodeScreen/BattlePanel/Monster3", { pos: [710, -290], pivot: [0.5, 0],
  rect_size: [180, 150], image_ruid: SLIME.stand, color: "#FFFFFF", alpha: 1, enable: false });
sprite("SafeArea/NodeScreen/BattlePanel/ArrowProjectile", { pos: [0, -210], rect_size: [96, 48],
  image_ruid: "81c583edfd514e0d9aa255b20c429097", enable: false });
sprite("SafeArea/NodeScreen/BattlePanel/MagicProjectile", { pos: [0, -210], rect_size: [96, 96],
  image_ruid: "12c5cb58874f42d6b21493e874b2747d", enable: false });
for (const legacyHp of [
  "SafeArea/NodeScreen/BattlePanel/GuardianHP",
  "SafeArea/NodeScreen/BattlePanel/ScoutHP",
  "SafeArea/NodeScreen/BattlePanel/MageHP",
]) {
  if (b.find(legacyHp)) b.remove(legacyHp);
}
hp("SafeArea/NodeScreen/BattlePanel/SlimeHP", 410, "#E61F1F", 92);
hp("SafeArea/NodeScreen/BattlePanel/Monster2HP", 560, "#E61F1F", 92);
hp("SafeArea/NodeScreen/BattlePanel/Monster3HP", 710, "#E61F1F", 92);
text("SafeArea/NodeScreen/BattlePanel/Monster1Name", "몬스터", { pos: [410, -105], rect_size: [140, 40],
  size: 24, bold: true, color: "#FFF5D8", outline: true, outline_color: "#4A2414", outline_width: 2,
  bestfit: true, min_size: 20, max_size: 24, overflow: 1 });
text("SafeArea/NodeScreen/BattlePanel/Monster2Name", "", { pos: [560, -105], rect_size: [140, 40],
  size: 24, bold: true, color: "#FFF5D8", outline: true, outline_color: "#4A2414", outline_width: 2,
  bestfit: true, min_size: 20, max_size: 24, overflow: 1, enable: false });
text("SafeArea/NodeScreen/BattlePanel/Monster3Name", "", { pos: [710, -105], rect_size: [140, 40],
  size: 24, bold: true, color: "#FFF5D8", outline: true, outline_color: "#4A2414", outline_width: 2,
  bestfit: true, min_size: 20, max_size: 24, overflow: 1, enable: false });
text("SafeArea/NodeScreen/BattlePanel/DamageText", "", { pos: [0, 70], rect_size: [260, 80],
  size: 42, bold: true, color: "#FF4B4B", outline: true, outline_color: "#FFFFFF", outline_width: 3 });
sprite("SafeArea/NodeScreen/BattlePanel/SkillEffect", { pos: [0, -15], rect_size: [320, 260],
  image_ruid: "3c24dba83be3485b9f42f4d1bb55c8f1", enable: false });
b.patchComponent("SafeArea/NodeScreen/BattlePanel/SkillEffect", "MOD.Core.SpriteGUIRendererComponent",
  { AnimClipPlayType: 0, PlayRate: 1.35, PreserveSprite: 1 });

// Deployment board: client-side placement is deliberately isolated from the
// replay actors so their existing motion cues cannot overwrite a chosen cell.
b.empty("SafeArea/NodeScreen/BattlePanel/PlacementBoardRoot", { anchor: "stretch", enable: true });
b.patch("SafeArea/NodeScreen/BattlePanel/PlacementBoardRoot", { display_order: 650 });
sprite("SafeArea/NodeScreen/BattlePanel/PlacementBoardRoot/Dimmer", {
  // This opaque layer deliberately replaces the old side-scroll replay scene.
  anchor: "stretch", image_ruid: R.base, color: "#071426", alpha: 1, raycast: true,
});
sprite("SafeArea/NodeScreen/BattlePanel/PlacementBoardRoot/BoardFrame", {
  pos: [0, 10], rect_size: [1380, 790], image_ruid: R.large, color: "#F3F8FF", alpha: 1,
});
text("SafeArea/NodeScreen/BattlePanel/PlacementBoardRoot/BoardFrame/Title", "전투 배치", {
  anchor: "top-center", pos: [0, -58], rect_size: [940, 60], size: 46, bold: true,
  color: "#1E355A", outline: true, outline_color: "#FFFFFF", outline_width: 2,
  bestfit: true, min_size: 34, max_size: 46, overflow: 1,
});
text("SafeArea/NodeScreen/BattlePanel/PlacementBoardRoot/BoardFrame/Guide", "캐릭터를 선택한 뒤 빈 육각 칸을 눌러 이동하세요", {
  anchor: "top-center", pos: [0, -120], rect_size: [1040, 42], size: 28, bold: true,
  color: "#506787", bestfit: true, min_size: 22, max_size: 28, overflow: 1,
});
sprite("SafeArea/NodeScreen/BattlePanel/PlacementBoardRoot/BoardFrame/GridSurface", {
  pos: [0, -48], rect_size: [1140, 610], image_ruid: R.inner, color: "#DCEBFA", alpha: 1,
});
text("SafeArea/NodeScreen/BattlePanel/PlacementBoardRoot/BoardFrame/GridSurface/ZoneLabel", "아군 배치 구역", {
  anchor: "top-center", pos: [0, -42], rect_size: [760, 38], size: 27, bold: true,
  color: "#345B86", bestfit: true, min_size: 21, max_size: 27, overflow: 1,
});

// Seven/ six staggered columns make a 33-cell hexagonal board. Each button is
// wider than the project's 88 px mobile touch target, while the image child
// provides the actual hexagonal appearance.
[
  [-345, -230, -115, 0, 115, 230, 345],
  [-287.5, -172.5, -57.5, 57.5, 172.5, 287.5],
  [-345, -230, -115, 0, 115, 230, 345],
  [-287.5, -172.5, -57.5, 57.5, 172.5, 287.5],
  [-345, -230, -115, 0, 115, 230, 345],
].forEach((row, rowIndex) => {
  const y = 175 - rowIndex * 94;
  const rowStart = [1, 8, 14, 21, 27][rowIndex];
  row.forEach((x, columnIndex) => {
    const cellIndex = rowStart + columnIndex;
    const cellPath = `SafeArea/NodeScreen/BattlePanel/PlacementBoardRoot/BoardFrame/GridSurface/Cell${cellIndex}`;
    button(cellPath, "", {
      anchor: "middle-center", pos: [x, y], rect_size: [108, 88], font_size: 16,
      // Button owns the hit area only. Its renderer must remain fully transparent.
      image_ruid: "", bg_color: "#FFFFFF", alpha: 0, color: "#315D91",
    });
    b.patchComponent(cellPath, "MOD.Core.ButtonComponent", { Transition: 0 });
    // Simple preserves the whole hex silhouette; this artwork is not a 9-slice panel.
    if (b.find(`${cellPath}/Label`)) b.remove(`${cellPath}/Label`);
    sprite(`${cellPath}/HexImage`, {
      anchor: "middle-center", pos: [0, 0], rect_size: [108, 88],
      image_ruid: R.placementHex, sprite_type: 0, raycast: false,
    });
    ["HexTop", "HexTopRight", "HexBottomRight", "HexBottom", "HexBottomLeft", "HexTopLeft"]
      .forEach(name => { if (b.find(`${cellPath}/${name}`)) b.remove(`${cellPath}/${name}`); });
  });
});
avatar("SafeArea/NodeScreen/BattlePanel/PlacementBoardRoot/BoardFrame/GridSurface/GuardianAvatar", LOOK.guardian,
  { pos: [-230, -201], pivot: [0.5, 0], rect_size: [96, 126], flip_x: true });
avatar("SafeArea/NodeScreen/BattlePanel/PlacementBoardRoot/BoardFrame/GridSurface/ScoutAvatar", LOOK.scout,
  { pos: [0, -201], pivot: [0.5, 0], rect_size: [96, 126], flip_x: true });
avatar("SafeArea/NodeScreen/BattlePanel/PlacementBoardRoot/BoardFrame/GridSurface/MageAvatar", LOOK.mage,
  { pos: [230, -201], pivot: [0.5, 0], rect_size: [96, 126], flip_x: true });
// Enemy units occupy the upper-right cells of the same board. Their positions
// are visual-only for this phase; the existing server combat result pipeline remains unchanged.
sprite("SafeArea/NodeScreen/BattlePanel/PlacementBoardRoot/BoardFrame/GridSurface/EnemySlime1", {
  pos: [115, 175], pivot: [0.5, 0], rect_size: [88, 74], image_ruid: SLIME.stand,
});
sprite("SafeArea/NodeScreen/BattlePanel/PlacementBoardRoot/BoardFrame/GridSurface/EnemySlime2", {
  pos: [172.5, 81], pivot: [0.5, 0], rect_size: [88, 74], image_ruid: SLIME.stand,
});
sprite("SafeArea/NodeScreen/BattlePanel/PlacementBoardRoot/BoardFrame/GridSurface/EnemySlime3", {
  pos: [230, -13], pivot: [0.5, 0], rect_size: [88, 74], image_ruid: SLIME.stand,
});
for (let index = 1; index <= 3; index++) {
  b.patchComponent(`SafeArea/NodeScreen/BattlePanel/PlacementBoardRoot/BoardFrame/GridSurface/EnemySlime${index}`,
    "MOD.Core.SpriteGUIRendererComponent", { FlipX: false, FlipY: false, Type: 0 });
}
b.empty("SafeArea/NodeScreen/BattlePanel/PlacementBoardRoot/BoardFrame/UnitSelector", {
  anchor: "bottom-center", pos: [0, 34], rect_size: [980, 96],
});
[
  ["Guardian", -300, "리온 · 가디언", R.selected],
  ["Scout", 0, "로빈 · 스카우트", R.button],
  ["Mage", 300, "루미 · 메이지", R.button],
].forEach(([key, x, label, image]) => button(
  `SafeArea/NodeScreen/BattlePanel/PlacementBoardRoot/BoardFrame/UnitSelector/${key}Button`, label,
  { pos: [x, 0], rect_size: [270, 88], font_size: 23, image_ruid: image, bg_color: "#FFFFFF" }
));
sprite("SafeArea/NodeScreen/BattlePanel/ControlDock", {
  anchor: "bottom-center", pos: [0, 18], rect_size: [850, 116],
  image_ruid: R.info, color: "#FFFFFF", alpha: 1, raycast: false,
});
for (const key of ["SpeedButton", "ReplayExitButton"]) {
  const legacyPath = `SafeArea/NodeScreen/BattlePanel/${key}`;
  if (b.find(legacyPath)) b.remove(legacyPath);
}
[
  ["SpeedButton", -190, "속도 1.0×", R.button, 300],
  ["ReplayExitButton", 190, "원정 지도로 복귀", R.ok, 380],
].forEach(([key, x, label, image, width]) => button("SafeArea/NodeScreen/BattlePanel/ControlDock/" + key, label, {
  pos: [x, 0], rect_size: [width, 88], font_size: 28, image_ruid: image, bg_color: "#FFFFFF" }));
b.patch("SafeArea/NodeScreen/BattlePanel/ControlDock", { display_order: 700 });

b.empty("SafeArea/ResultScreen", { anchor: "stretch", enable: false });
// PANEL_SETTLE animates the result container before CASCADE_ITEM reveals its child slots.
// Keep this group separate from the three child groups so container and slot alpha tweens do not compete.
b.upsertComponent("/ui/ExpeditionPresentationUI/SafeArea/ResultScreen", "MOD.Core.CanvasGroupComponent", {
  "@type": "MOD.Core.CanvasGroupComponent",
  GroupAlpha: 1,
  Interactable: true,
  BlocksRaycasts: true,
  Enable: true,
});
title("SafeArea/ResultScreen", "원정 완료!");
sprite("SafeArea/ResultScreen/RewardPanel", { rect_size: [900, 570], image_ruid: R.panel, color: "#FFF0C7" });
sprite("SafeArea/ResultScreen/RewardPanel/Effect", { pos: [0, 90], rect_size: [420, 360], image_ruid: R.result, color: "#B9D8FF", alpha: 0.82 });
sprite("SafeArea/ResultScreen/RewardPanel/GoldIcon", { pos: [0, 90], rect_size: [120, 120], image_ruid: R.gold, color: "#F2B43A" });
text("SafeArea/ResultScreen/RewardPanel/GoldIcon/Label", "M", {
  rect_size: [84, 84], size: 48, bold: true, color: "#6B3C08",
  bestfit: true, min_size: 36, max_size: 48, overflow: 1, display_order: 2 });
text("SafeArea/ResultScreen/RewardPanel/ResultText", "원정 성공\n메소 +100", {
  pos: [0, -100], rect_size: [700, 130], size: 38, bold: true, color: "#7B4B12",
  bestfit: true, min_size: 28, max_size: 38, overflow: 2 });
button("SafeArea/ResultScreen/ResultClaimButton", "보상 받고 돌아가기", { anchor: "bottom-center",
  pos: [0, 82], rect_size: [480, 104], font_size: 30, image_ruid: R.ok, bg_color: "#FFFFFF" });
// CASCADE_ITEM animates each target's alpha independently. Give every stagger target its own
// CanvasGroup instead of sharing ResultScreen's group, which would make child tweens compete.
for (const [path, blocksRaycasts] of [
  ["SafeArea/ResultScreen/Header", false],
  ["SafeArea/ResultScreen/RewardPanel", false],
  ["SafeArea/ResultScreen/ResultClaimButton", true],
]) {
  b.upsertComponent(`/ui/ExpeditionPresentationUI/${path}`, "MOD.Core.CanvasGroupComponent", {
    "@type": "MOD.Core.CanvasGroupComponent",
    GroupAlpha: 1,
    Interactable: true,
    BlocksRaycasts: blocksRaycasts,
    Enable: true,
  });
}

// Shared pool: only three full-body avatar entities for squad and replay.
b.empty("AvatarStage", { anchor: "stretch", enable: false });
avatar("AvatarStage/GuardianAvatar", LOOK.guardian, { pos: [-480, -170], pivot: [0.5, 0], rect_size: [350, 500] });
avatar("AvatarStage/ScoutAvatar", LOOK.scout, { pos: [0, -170], pivot: [0.5, 0], rect_size: [350, 500] });
avatar("AvatarStage/MageAvatar", LOOK.mage, { pos: [480, -170], pivot: [0.5, 0], rect_size: [350, 500] });

b.panel("LoadingOverlay", { anchor: "stretch", color: "#0B2034", alpha: 0.86, raycast: true });
text("LoadingOverlay/Text", "모험가 정보를 불러오는 중…", { rect_size: [800, 90], size: 33, bold: true, color: "#EAF8FF" });
b.panel("SubmittingOverlay", { anchor: "stretch", color: "#0B2034", alpha: 0.64, raycast: true, enable: false });
text("SubmittingOverlay/Text", "서버에서 처리 중…", { rect_size: [700, 90], size: 32, bold: true, color: "#EAF8FF" });
sprite("ErrorOverlay", { rect_size: [820, 390], image_ruid: R.panel, raycast: true, enable: false });
text("ErrorOverlay/ErrorText", "오류", { pos: [0, 45], rect_size: [680, 150], size: 29, bold: true, color: "#A83D3D",
  bestfit: true, min_size: 23, max_size: 29, overflow: 2 });
button("ErrorOverlay/ErrorDismissButton", "확인", { anchor: "bottom-center", pos: [0, 38],
  rect_size: [250, 88], font_size: 26, image_ruid: R.ok, bg_color: "#FFFFFF" });

b.write(OUTPUT, {
  lint: true, strict: true, lint_verbose: true,
    bind: { mlua: "RootDesk/MyDesk/Expedition/UI/ExpeditionPresentationUILogic.mlua", props: {
    HomeScreen: "SafeArea/HomeScreen", SquadScreen: "SafeArea/SquadScreen",
    NodeScreen: "SafeArea/NodeScreen", ResultScreen: "SafeArea/ResultScreen",
    BattlePanel: "SafeArea/NodeScreen/BattlePanel",
    Backdrop: "Backdrop", BackdropForest: "Backdrop/Forest",
    BattleSceneBackdrop: "SafeArea/NodeScreen/BattlePanel/Forest",
    BattleSky: "SafeArea/NodeScreen/BattlePanel/Sky",
    BattleGround: "SafeArea/NodeScreen/BattlePanel/Ground",
    MainWindow: "MainWindow",
    AvatarStage: "AvatarStage", GuardianAvatar: "AvatarStage/GuardianAvatar",
    ScoutAvatar: "AvatarStage/ScoutAvatar", MageAvatar: "AvatarStage/MageAvatar",
    PlacementGuardianAvatar: "SafeArea/NodeScreen/BattlePanel/PlacementBoardRoot/BoardFrame/GridSurface/GuardianAvatar",
    PlacementScoutAvatar: "SafeArea/NodeScreen/BattlePanel/PlacementBoardRoot/BoardFrame/GridSurface/ScoutAvatar",
    PlacementMageAvatar: "SafeArea/NodeScreen/BattlePanel/PlacementBoardRoot/BoardFrame/GridSurface/MageAvatar",
    GuardianPortrait: "SafeArea/HomeScreen/GuardianCard/Avatar",
    ScoutPortrait: "SafeArea/HomeScreen/ScoutCard/Avatar",
    MagePortrait: "SafeArea/HomeScreen/MageCard/Avatar",
    SlimeEntity: "SafeArea/NodeScreen/BattlePanel/Slime",
    Monster2Entity: "SafeArea/NodeScreen/BattlePanel/Monster2",
    Monster3Entity: "SafeArea/NodeScreen/BattlePanel/Monster3",
    SkillEffectEntity: "SafeArea/NodeScreen/BattlePanel/SkillEffect",
    ArrowProjectileEntity: "SafeArea/NodeScreen/BattlePanel/ArrowProjectile",
    MagicProjectileEntity: "SafeArea/NodeScreen/BattlePanel/MagicProjectile",
    DamageText: "SafeArea/NodeScreen/BattlePanel/DamageText",
    SkillText: "SafeArea/NodeScreen/BattlePanel/SkillText",
    ReplayStatusText: "SafeArea/NodeScreen/BattlePanel/ReplayStatusText",
    SlimeHPFill: "SafeArea/NodeScreen/BattlePanel/SlimeHP/Fill",
    Monster2HPFill: "SafeArea/NodeScreen/BattlePanel/Monster2HP/Fill",
    Monster3HPFill: "SafeArea/NodeScreen/BattlePanel/Monster3HP/Fill",
    SlimeHP: "SafeArea/NodeScreen/BattlePanel/SlimeHP",
    Monster2HP: "SafeArea/NodeScreen/BattlePanel/Monster2HP",
    Monster3HP: "SafeArea/NodeScreen/BattlePanel/Monster3HP",
    Monster1Name: "SafeArea/NodeScreen/BattlePanel/Monster1Name",
    Monster2Name: "SafeArea/NodeScreen/BattlePanel/Monster2Name",
    Monster3Name: "SafeArea/NodeScreen/BattlePanel/Monster3Name",
    LoadingOverlay: "LoadingOverlay", ErrorOverlay: "ErrorOverlay", SubmittingOverlay: "SubmittingOverlay",
    HomeStartButton: "SafeArea/HomeScreen/HomeStartButton",
    SystemMenuButton: "SafeArea/HomeScreen/SystemMenuButton",
    SquadConfirmButton: hasDynamicSquad
      ? "SafeArea/SquadScreen/Window/ActionBar/ConfirmButton"
      : "SafeArea/SquadScreen/SquadConfirmButton",
    SquadBackButton: hasDynamicSquad
      ? "SafeArea/SquadScreen/Window/ActionBar/BackButton"
      : "SafeArea/SquadScreen/SquadBackButton",
    ReplayExitButton: "SafeArea/NodeScreen/BattlePanel/ControlDock/ReplayExitButton",
    SpeedButton: "SafeArea/NodeScreen/BattlePanel/ControlDock/SpeedButton",
    PlacementGuardianButton: "SafeArea/NodeScreen/BattlePanel/PlacementBoardRoot/BoardFrame/UnitSelector/GuardianButton",
    PlacementScoutButton: "SafeArea/NodeScreen/BattlePanel/PlacementBoardRoot/BoardFrame/UnitSelector/ScoutButton",
    PlacementMageButton: "SafeArea/NodeScreen/BattlePanel/PlacementBoardRoot/BoardFrame/UnitSelector/MageButton",
    ResultClaimButton: "SafeArea/ResultScreen/ResultClaimButton",
    ErrorDismissButton: "ErrorOverlay/ErrorDismissButton",
    GoldText: "SafeArea/HomeScreen/GoldPanel/GoldText",
    ResultText: "SafeArea/ResultScreen/RewardPanel/ResultText",
    ErrorText: "ErrorOverlay/ErrorText",
    SpeedText: "SafeArea/NodeScreen/BattlePanel/ControlDock/SpeedButton",
  }},
});
console.log(JSON.stringify({ entities: b.listEntities().length, output: "ui/ExpeditionPresentationUI.ui", avatarPool: 3, portraits: 3 }));
