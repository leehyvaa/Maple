const fs = require("node:fs");
const path = require("node:path");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const R = {
  info: "be2df1ab4321430da2e24578b402f83a",
  hp: "be2df1ab4321430da2e24578b402f83a",
};
const BODY = "3cf4cb29ae344577b9eed37e531688a4";
const LOOK = {
  guardian: {
    body: BODY,
    hair: "0cc2f40189c541e386db182b4cb81350",
    face: "081392f20552422eabfa0b1f932e329c",
    coat: "ccdf63054b0c4497a41cec2f9dcf6fe8",
    pants: "c7d62b453c3a429cbfb7214b6d93cf15",
    shoes: "8a67bb2ad02044f09b014e21b2949283",
    one: "a40025ecab024ecfbb61bdc3490ace7d",
  },
};

const RULE_CSV = "RootDesk/MyDesk/Data/Catalogs/PartyStatusHudPresentationRuleData.csv";
const OUTPUT = "ui/PartyStatusHudUI.ui";
const MLUA = "RootDesk/MyDesk/Shared/UI/PartyStatusHudUILogic.mlua";

function loadRules(csvPath) {
  const text = fs.readFileSync(csvPath, "utf8");
  const lines = text.trim().split(/\r?\n/);
  const header = lines[0].split(",");
  const idx = Object.fromEntries(header.map((h, i) => [h, i]));
  const rules = {};
  for (let i = 1; i < lines.length; i += 1) {
    const cols = lines[i].split(",");
    if ((cols[idx.enabled] || "") !== "true") continue;
    const id = (cols[idx.ruleId] || "").toUpperCase();
    const value = Number(cols[idx.value]);
    if (!id || Number.isNaN(value)) {
      throw new Error(`Invalid PartyStatusHud rule row: ${lines[i]}`);
    }
    rules[id] = value;
  }
  const required = [
    "HUD_TOP_INSET", "HUD_LEFT_INSET", "HUD_RIGHT_INSET",
    "CARD_WIDTH", "CARD_HEIGHT", "CARD_GAP",
    "PORTRAIT_MASK_WIDTH", "PORTRAIT_MASK_HEIGHT",
    "AVATAR_WIDTH", "AVATAR_HEIGHT", "AVATAR_X_OFFSET", "AVATAR_Y_OFFSET", "AVATAR_UI_SCALE_BP",
    "HP_BAR_WIDTH", "HP_BAR_HEIGHT", "HP_FILL_WIDTH", "HP_FILL_HEIGHT",
    "STATUS_SLOT_COUNT", "STATUS_SLOT_SIZE", "STATUS_SLOT_GAP",
    "TOOLTIP_WIDTH", "TOOLTIP_HEIGHT",
  ];
  for (const id of required) {
    if (rules[id] == null) throw new Error(`Missing required HUD rule ${id}`);
  }
  if (rules.STATUS_SLOT_COUNT < 1 || rules.STATUS_SLOT_COUNT > 8) {
    throw new Error(`STATUS_SLOT_COUNT out of range: ${rules.STATUS_SLOT_COUNT}`);
  }
  if (rules.AVATAR_UI_SCALE_BP < 500 || rules.AVATAR_UI_SCALE_BP > 20000) {
    throw new Error(`AVATAR_UI_SCALE_BP out of range: ${rules.AVATAR_UI_SCALE_BP}`);
  }
  return rules;
}

const RULES = loadRules(path.resolve(RULE_CSV));
const CARD_W = RULES.CARD_WIDTH;
const CARD_H = RULES.CARD_HEIGHT;
const CARD_GAP = RULES.CARD_GAP;
const SLOT_COUNT = RULES.STATUS_SLOT_COUNT;
const SLOT_SIZE = RULES.STATUS_SLOT_SIZE;
const SLOT_GAP = RULES.STATUS_SLOT_GAP;

const b = fs.existsSync(OUTPUT)
  ? UIBuilder.read(OUTPUT)
  : new UIBuilder("PartyStatusHudUI", 10, true);

b.patchComponent("/ui/PartyStatusHudUI", "MOD.Core.UIGroupComponent", {
  GroupOrder: 10,
  DefaultShow: true,
});
// Interactable must be true or MSW blocks every child input (status hover).
// Only status-slot sprites raycast; decorative containers let map input pass through.
b.patchComponent("/ui/PartyStatusHudUI", "MOD.Core.CanvasGroupComponent", {
  GroupAlpha: 1,
  BlocksRaycasts: true,
  Interactable: true,
});

function text(pathName, value, options) {
  b.text(pathName, value, options);
  b.patchComponent(pathName, "MOD.Core.TextGUIRendererComponent", { Font: "Maple" });
}

function avatar(pathName, look, options = {}) {
  const scale = (options.ui_scale != null ? options.ui_scale : (RULES.AVATAR_UI_SCALE_BP / 10000));
  b.avatar(pathName, {
    anchor: options.anchor || "middle-center",
    pos: options.pos || [0, 0],
    rect_size: options.rect_size || [RULES.AVATAR_WIDTH, RULES.AVATAR_HEIGHT],
    pivot: options.pivot || [0.5, 0.5],
    // None: RectSize participates; bust framing still needs UIScale because AvatarGUI
    // does not fill small masks the way SpriteGUI does.
    preserve_avatar: options.preserve_avatar ?? 0,
    play_rate: options.play_rate ?? 0,
    raycast: false,
    enable: options.enable ?? true,
  });
  b.patchComponent(pathName, "MOD.Core.UITransformComponent", {
    UIScale: { x: scale, y: scale, z: 1 },
  });
  b.patchComponent(pathName, "MOD.Core.AvatarGUIRendererComponent", {
    PlayRate: options.play_rate ?? 0,
  });
  const costume = {
    DefaultEquipUserId: "",
    UseCustomEquipOnly: true,
    CustomBodyEquip: look.body,
    CustomHairEquip: look.hair,
    CustomFaceEquip: look.face,
    CustomCoatEquip: look.coat || "",
    CustomPantsEquip: look.pants || "",
    CustomLongcoatEquip: look.longcoat || "",
    CustomShoesEquip: look.shoes,
    CustomOneHandedWeaponEquip: look.one || "",
    CustomTwoHandedWeaponEquip: look.two || "",
    Enable: true,
  };
  if (b.hasComponent(pathName, "MOD.Core.CostumeManagerComponent")) {
    b.patchComponent(pathName, "MOD.Core.CostumeManagerComponent", costume);
  } else {
    b.addComponent(pathName, "MOD.Core.CostumeManagerComponent", {
      "@type": "MOD.Core.CostumeManagerComponent",
      ...costume,
    });
  }
}

function ensurePortraitMask(maskPath) {
  // SoftMask is stripped at Maker runtime (unpublished). Use Mask and Presenter UIScale.
  b.mask(maskPath, {
    shape: 0,
    anchor: "middle-center",
    pos: [0, 0],
    rect_size: [RULES.PORTRAIT_MASK_WIDTH, RULES.PORTRAIT_MASK_HEIGHT],
    alpha: 0,
  });
  if (b.hasComponent(maskPath, "MOD.Core.SoftMaskComponent")) {
    b.removeComponent(maskPath, "MOD.Core.SoftMaskComponent");
  }
}

function buildMember(rootPath, look) {
  // Member root is a transparent layout shell — only PortraitFrame + HPBar stay visible.
  b.panel(rootPath, {
    anchor: "top-left",
    pos: [0, 0],
    pivot: [0, 1],
    rect_size: [CARD_W, CARD_H],
    color: { r: 0.08, g: 0.1, b: 0.14, a: 0 },
    alpha: 0,
    raycast: false,
    enable: true,
  });
  b.panel(rootPath + "/PortraitFrame", {
    anchor: "top-center",
    pos: [0, -4],
    pivot: [0.5, 1],
    rect_size: [RULES.PORTRAIT_MASK_WIDTH + 8, RULES.PORTRAIT_MASK_HEIGHT + 8],
    color: { r: 0.05, g: 0.07, b: 0.1, a: 0.55 },
    raycast: false,
  });
  ensurePortraitMask(rootPath + "/PortraitFrame/PortraitMask");
  // Center-pivot + UIScale (reapplied by Presenter): live-tuned for head/torso in card.
  avatar(rootPath + "/PortraitFrame/PortraitMask/Avatar", look, {
    pos: [RULES.AVATAR_X_OFFSET || 0, RULES.AVATAR_Y_OFFSET],
    pivot: [0.5, 0.5],
    anchor: "middle-center",
    rect_size: [RULES.AVATAR_WIDTH, RULES.AVATAR_HEIGHT],
  });
  const hpY = -(RULES.PORTRAIT_MASK_HEIGHT + 16);
  b.sprite(rootPath + "/HPBar", {
    anchor: "top-center",
    pos: [0, hpY],
    pivot: [0.5, 1],
    rect_size: [RULES.HP_BAR_WIDTH, RULES.HP_BAR_HEIGHT],
    image_ruid: R.info,
    color: "#FFFFFF",
    alpha: 0,
    raycast: false,
  });
  b.sprite(rootPath + "/HPBar/Fill", {
    anchor: "middle-left",
    pos: [4, 0],
    pivot: [0, 0.5],
    rect_size: [RULES.HP_FILL_WIDTH, RULES.HP_FILL_HEIGHT],
    image_ruid: R.hp,
    color: "#E61F1F",
    raycast: false,
  });
  text(rootPath + "/HPBar/Text", "100%", {
    anchor: "middle-center",
    pos: [0, 0],
    rect_size: [RULES.HP_BAR_WIDTH - 10, RULES.HP_BAR_HEIGHT - 2],
    size: 14,
    bold: true,
    color: "#FFF8E8",
    outline: true,
    outline_color: "#1A1A1A",
    outline_width: 1,
  });
  text(rootPath + "/InjuryBadge", "", {
    anchor: "top-right",
    pos: [-8, -8],
    pivot: [1, 1],
    rect_size: [52, 22],
    size: 13,
    bold: true,
    color: "#FF946B",
    outline: true,
    outline_color: "#2A1010",
    outline_width: 1,
    enable: false,
  });
  const stripW = SLOT_COUNT * SLOT_SIZE + Math.max(0, SLOT_COUNT - 1) * SLOT_GAP;
  // Status icons tuck under the HP bar; no dark extension panel below the card.
  b.empty(rootPath + "/StatusStrip", {
    anchor: "top-center",
    pos: [0, hpY - RULES.HP_BAR_HEIGHT - 4],
    pivot: [0.5, 1],
    rect_size: [Math.max(Math.min(SLOT_COUNT, 4) * (SLOT_SIZE + SLOT_GAP), 128), Math.ceil(SLOT_COUNT / 4) * (SLOT_SIZE + SLOT_GAP)],
    enable: true,
  });
  const step = SLOT_SIZE + SLOT_GAP;
  const origin = -((Math.min(SLOT_COUNT, 4) - 1) * step) / 2;
  for (let i = 1; i <= SLOT_COUNT; i += 1) {
    const slotPath = rootPath + "/StatusStrip/Slot" + i;
    const x = origin + ((i - 1) % 4) * step;
    b.sprite(slotPath, {
      anchor: "top-center",
      pos: [x, -SLOT_SIZE / 2 - Math.floor((i - 1) / 4) * step],
      pivot: [0.5, 0.5],
      rect_size: [SLOT_SIZE, SLOT_SIZE],
      color: { r: 0.12, g: 0.14, b: 0.18, a: 0.65 },
      alpha: 0.65,
      raycast: true,
      enable: false,
    });
    if (!b.hasComponent(slotPath, "MOD.Core.UITouchReceiveComponent")) {
      b.addComponent(slotPath, "MOD.Core.UITouchReceiveComponent");
    }
    b.sprite(slotPath + "/Icon", {
      sprite_type: 0,
      anchor: "stretch",
      pos: [0, 0],
      color: "#FFFFFF",
      alpha: 1,
      raycast: false,
      enable: false,
    });
  }
  // Drop leftover authored slots when STATUS_SLOT_COUNT shrinks.
  for (let i = SLOT_COUNT + 1; i <= 8; i += 1) {
    const leftover = rootPath + "/StatusStrip/Slot" + i;
    if (b.find(leftover)) b.remove(leftover);
  }
}

b.empty("ScreenRoot", { anchor: "stretch", rect_size: [1920, 1080], enable: false });
b.empty("ScreenRoot/PlayerPartyRoot", {
  anchor: "top-left",
  pos: [RULES.HUD_LEFT_INSET, -RULES.HUD_TOP_INSET],
  pivot: [0, 1],
  rect_size: [CARD_W * 3 + CARD_GAP * 2 + 24, CARD_H + 24],
  enable: true,
});
b.empty("ScreenRoot/RivalPartyRoot", {
  anchor: "top-right",
  pos: [-RULES.HUD_RIGHT_INSET, -RULES.HUD_TOP_INSET],
  pivot: [1, 1],
  rect_size: [CARD_W * 3 + CARD_GAP * 2 + 24, CARD_H + 24],
  enable: false,
});
b.panel("ScreenRoot/TooltipRoot", {
  anchor: "middle-center",
  pos: [0, 0],
  rect_size: [RULES.TOOLTIP_WIDTH, RULES.TOOLTIP_HEIGHT],
  color: { r: 0.06, g: 0.08, b: 0.12, a: 0.92 },
  raycast: false,
  enable: false,
});
text("ScreenRoot/TooltipRoot/Title", "", {
  anchor: "top-left",
  pos: [12, -10],
  pivot: [0, 1],
  rect_size: [RULES.TOOLTIP_WIDTH - 24, 28],
  size: 18,
  bold: true,
  color: "#FFF4C9",
  alignment: 0,
});
text("ScreenRoot/TooltipRoot/Body", "", {
  anchor: "top-left",
  pos: [12, -40],
  pivot: [0, 1],
  rect_size: [RULES.TOOLTIP_WIDTH - 24, 46],
  size: 15,
  color: "#E7F6FF",
  alignment: 0,
});

for (let i = 1; i <= 3; i += 1) {
  const playerPath = "ScreenRoot/PlayerPartyRoot/Member" + i;
  buildMember(playerPath, LOOK.guardian);
  b.patch(playerPath, {
    pos: [(i - 1) * (CARD_W + CARD_GAP), 0],
    pivot: [0, 1],
    anchor: "top-left",
  });
}

for (let i = 1; i <= 3; i += 1) {
  const rivalPath = "ScreenRoot/RivalPartyRoot/Member" + i;
  buildMember(rivalPath, LOOK.guardian);
  const stripWidth = CARD_W * 3 + CARD_GAP * 2;
  const left = -stripWidth;
  b.patch(rivalPath, {
    pos: [left + (i - 1) * (CARD_W + CARD_GAP), 0],
    pivot: [0, 1],
    anchor: "top-right",
  });
}

require("./patch_exploration_status_strip.cjs").applyExplorationStatusStrip(b);
require("./lib/party_map_hp_feedback.cjs").applyPartyMapHpFeedback(b);
const lowHealthVignette = require("./lib/low_health_vignette_ui.cjs");
lowHealthVignette.applyLowHealthVignette(b);
b.write(OUTPUT, {
  lint: true,
  strict: true,
  lint_verbose: true,
  bind: {
    mlua: MLUA,
    props: {
      ScreenRoot: "ScreenRoot",
      PlayerPartyRoot: "ScreenRoot/PlayerPartyRoot",
      RivalPartyRoot: "ScreenRoot/RivalPartyRoot",
      CommonStatusRoot: "ScreenRoot/PlayerPartyRoot/CommonStatuses",
      TooltipRoot: "ScreenRoot/TooltipRoot",
      TooltipTitle: "ScreenRoot/TooltipRoot/Title",
      TooltipBody: "ScreenRoot/TooltipRoot/Body",
    },
  },
});
lowHealthVignette.bindLowHealthVignette(b);

console.log(JSON.stringify({
  entities: b.listEntities().length,
  output: OUTPUT,
  groupOrder: 10,
  slotCount: SLOT_COUNT,
  insets: {
    top: RULES.HUD_TOP_INSET,
    left: RULES.HUD_LEFT_INSET,
    right: RULES.HUD_RIGHT_INSET,
  },
  interactable: true,
  members: 6,
}));
