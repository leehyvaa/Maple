"use strict";

const { R, C } = require("./dungeon_explorers_theme.cjs");

function applyText(builder, path, options = {}) {
  const size = options.size || options.font_size || 26;
  builder.patchComponent(path, "MOD.Core.TextGUIRendererComponent", {
    Font: "Maple",
    BestFit: options.bestfit !== false,
    MinSize: options.min_size || Math.min(22, size),
    MaxSize: options.max_size || size,
    Overflow: options.overflow === undefined ? 1 : options.overflow,
  });
}

function text(builder, path, value, options = {}) {
  builder.text(path, value, {
    size: options.size || 26,
    color: options.color || C.ink,
    bestfit: options.bestfit !== false,
    ...options,
  });
  applyText(builder, path, options);
}

function panel(builder, path, options = {}) {
  builder.panel(path, {
    image_ruid: options.image_ruid || R.inner,
    color: options.color || C.white,
    alpha: options.alpha === undefined ? 1 : options.alpha,
    ...options,
  });
}

function button(builder, path, value, options = {}) {
  const role = options.role || "secondary";
  const image = options.image_ruid || (role === "primary" ? R.primary : role === "danger" ? R.danger : R.secondary);
  const size = options.font_size || 26;
  builder.button(path, value, {
    rect_size: options.rect_size || [260, 88],
    font_size: size,
    image_ruid: image,
    bg_color: C.white,
    color: options.color || (role === "primary" ? C.ink : C.cream),
    ...options,
  });
  applyText(builder, path, { size, min_size: options.min_size || 22 });
}

function closeButton(builder, path, options = {}) {
  builder.button(path, "", {
    anchor: options.anchor || "top-right",
    pos: options.pos || [-58, -54],
    rect_size: options.rect_size || [88, 88],
    image_ruid: R.close,
    bg_color: C.white,
    color: C.white,
    ...options,
  });
  builder.patch(path, { display_order: options.display_order || 1000 });
}

function characterCell(builder, path, options = {}) {
  button(builder, path, options.label || "대원", {
    role: "secondary",
    image_ruid: R.characterSlot,
    rect_size: options.rect_size || [560, 112],
    font_size: options.font_size || 24,
    ...options,
  });
  builder.sprite(`${path}/Selected`, {
    anchor: "stretch",
    image_ruid: R.characterSelected,
    color: C.white,
    alpha: 1,
    raycast: false,
    enable: false,
  });
  builder.sprite(`${path}/StateBadge`, {
    anchor: "top-right",
    pos: [-20, -18],
    rect_size: [28, 28],
    image_ruid: R.notification,
    color: C.white,
    alpha: 1,
    raycast: false,
    enable: false,
  });
}

function progressBar(builder, path, options = {}) {
  builder.sprite(path, {
    rect_size: options.rect_size || [420, 30],
    image_ruid: R.progressBack,
    color: C.white,
    alpha: 1,
    raycast: false,
    ...options,
  });
  builder.sprite(`${path}/Value`, {
    anchor: "stretch",
    image_ruid: options.value_ruid || R.progressEXP,
    color: C.white,
    alpha: 1,
    raycast: false,
  });
  builder.patchComponent(`${path}/Value`, "MOD.Core.SpriteGUIRendererComponent", {
    ImageType: 3,
    FillAmount: options.fill === undefined ? 1 : options.fill,
    FillMethod: 0,
  });
}

module.exports = { applyText, text, panel, button, closeButton, characterCell, progressBar };
