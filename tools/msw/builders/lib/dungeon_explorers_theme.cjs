"use strict";

// DungeonExplorers' single UI skin. Every RUID below was extracted with
// ModelBuilder from the official UIResourceSimpleFantasy package. Builders
// should consume semantic roles from this module instead of embedding RUIDs.
const R = Object.freeze({
  dim: "d7982a45762a4fb2b74cdbecf65dff17", // Core_Tint/Tint_Square_R20
  background: "766893751a134664ba8849f38311021a", // Core_BG/BG_Normal
  panel: "0f4b90db8a87477e9c7a962b045f90eb", // Core_Panel/Panel_01
  modal: "0f4b90db8a87477e9c7a962b045f90eb",
  inner: "c26a3cc43a2347979a54ad4d35292271", // Core_Base/Base_White_01
  paper: "2ea3f873108a4538849929efeb21df38", // Core_Base/Base_Info_01
  menu: "99fe6885881f4f3c9cdb1fd94a0b8f5f", // Core_Base/Base_Blue_01
  tooltip: "9eee37f21d974889947d021f08bcda62",

  button: "50426b5b1ee44bc5a1c10355b0e9ad03", // Btn_W190_02
  primary: "c2660e96661c4a6e8dc8eaa17eb0655c", // Btn_W190_01
  secondary: "50426b5b1ee44bc5a1c10355b0e9ad03",
  danger: "3a72c0cef5c94f7b9b6491a997f12fb9",
  disabled: "d3c485285afd4d8b9b2c0cbbfd8bd88c",
  ok: "c2660e96661c4a6e8dc8eaa17eb0655c",
  buy: "c2660e96661c4a6e8dc8eaa17eb0655c",
  close: "07096261a9944312b01dee501fed7599",
  back: "b018beee9dd14547844928d94f0531a9",
  arrow: "913a39bdc24b481c8dd63621d32c998d",
  arrowLeft: "002ca90cd5794836b1e44da160de287a",
  arrowRight: "740aba24726c4c6580cf054b0e1e1fd5",
  dropdown: "a714a1eaa4aa46098c0c265110ee91c0",
  check: "5da3f043b3bc4c179d2d1b67b2fb0ccf",
  lock: "c506125bbc8b4de693fb15de56eb559f",
  warning: "48942a0e5a234dcf96efd931ca21dc3e",
  star: "36338acb0cfe498cac27bf667fc29979",
  notification: "2860136c06ab075439721c027de365af",

  tab: "51a162cf670544aa87ccb1ec9cb9e3f8",
  tabSelected: "4c276fb0f112432cb5a42f36f1be2d17",
  select: "1f08c23598f04b2ab479c025ed4af1fd",

  itemSlot: "3bee7ba0853b4fe698ff6adb5c65480e",
  characterSlot: "676ac9ceb90e4f19aa47490747a34d2e",
  characterSelected: "6fd455aea0a642a0b2471d7a4215e597",
  rewardSlot: "aa931a755e5949699233b817029a3e36",
  rarityCommon: "aa931a755e5949699233b817029a3e36",
  rarityRare: "dcbbede8a7a0478b97e2ffa23b7fc14a",
  rarityEpic: "90c4bb16c95a4ae3916098b6ffb4d0e4",
  rarityUnique: "74d4021ef1794501acb73b78d267574e",
  rarityLegendary: "70565cb756634ae7a168975f7a18fb1d",

  cardNormal: "7420586117b740d4b09e7dc1aba53435",
  cardRare: "f33e49b1b7e64fc69d12e47d3bfc3df5",
  cardEpic: "61467f0b811a4165835a38d112a3abec",
  cardLegendary: "65a384b45d154481a7daf6297bebf170",
  shopCard: "99fe6885881f4f3c9cdb1fd94a0b8f5f",

  progressBack: "43cdc2e197284fb0bf38df527fc2b07b",
  progressHP: "7b617f65408d4e3a8879892b8499c684",
  progressEXP: "8defedf8352946208545f880a29db4c5",
  progressSeason: "6eda0eb4472342008f51b0778b59f970",

  toastLeft: "e3fe4bdb469c44d0baf6664b6d45f392",
  toastMiddle: "e310761e74f64c1ea7874739a241e14c",
  toastRight: "e3fe4bdb469c44d0baf6664b6d45f392",
  toastPortrait: "c163ca74fe6047cb80d27de3a3b29644",
});

const C = Object.freeze({
  ink: "#26324A",
  muted: "#5D6880",
  cream: "#FFF7E8",
  white: "#FFFFFF",
  gold: "#F7C94B",
  success: "#66D39A",
  green: "#66D39A",
  warning: "#F3B65B",
  danger: "#E56B6F",
  disabled: "#8E96A8",
  overlay: "#111827",
  closeBox: "#173A66",
});

// Shared close chrome: the settings-tab "돌아가기" button (260x88 sliced
// fantasy plate, cream label) parked on the window's upper-right corner.
const CLOSE_CHROME = Object.freeze({
  size: [260, 88],
  pos: [-146, -52],
  label: "돌아가기",
  font_size: 26,
});

function applyCloseChrome(builder, path, options = {}) {
  const { display_order, ...rest } = options;
  const displayOrder = display_order === undefined ? 1000 : display_order;
  builder.button(path, CLOSE_CHROME.label, {
    anchor: "top-right",
    pivot: [0.5, 0.5],
    pos: CLOSE_CHROME.pos,
    rect_size: CLOSE_CHROME.size,
    font_size: CLOSE_CHROME.font_size,
    image_ruid: R.secondary,
    bg_color: C.white,
    alpha: 1,
    color: C.cream,
    sprite_type: 1,
    ...rest,
  });
  builder.patch(path, { display_order: displayOrder });
  builder.patchComponent(path, "MOD.Core.ButtonComponent", { Transition: 1 });
  builder.patchComponent(path, "MOD.Core.SpriteGUIRendererComponent", {
    Color: { r: 1, g: 1, b: 1, a: 1 },
  });
  builder.patchComponent(path, "MOD.Core.TextGUIRendererComponent", {
    Font: "Maple",
    FontStyle: 1,
    BestFit: true,
    MinSize: 22,
    MaxSize: CLOSE_CHROME.font_size,
    Overflow: 1,
    FontColor: { r: 1, g: 0.95, b: 0.84, a: 1 },
  });
  if (builder.find(`${path}/Shadow`)) builder.remove(`${path}/Shadow`);
  if (builder.find(`${path}/Face`)) builder.remove(`${path}/Face`);
  if (builder.find(`${path}/Icon`)) builder.remove(`${path}/Icon`);
  return builder;
}

const BUTTON_TRANSITIONS = Object.freeze({
  primary: Object.freeze({ normal: R.primary, pressed: "3f1488d7416a4d62b3c4a6dc4042ad22" }),
  secondary: Object.freeze({ normal: R.secondary, pressed: "b5ce0faaa7ed411db61c022e60feadaa" }),
  danger: Object.freeze({ normal: R.danger, pressed: "97697b7587564251ab837713b0e5c0a6" }),
  close: Object.freeze({ normal: R.close, pressed: "283fd3419a8349e683df222362652e1d" }),
  back: Object.freeze({ normal: R.back, pressed: "92fcce8206a2423bb6eae5944c33c5a6" }),
});

module.exports = { R, C, BUTTON_TRANSITIONS, CLOSE_CHROME, applyCloseChrome };
