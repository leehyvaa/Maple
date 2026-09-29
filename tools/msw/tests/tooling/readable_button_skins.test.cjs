"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const { UIBuilder } = require("../../builders/lib/project_ui_builder.cjs");
const { apply, TARGETS } = require("../../builders/patch_readable_button_skins.cjs");

test("ordinary report and receipt buttons replace only the fallback tint", () => {
  for (const [name, targets] of Object.entries(TARGETS)) {
    const b = UIBuilder.read(`ui/${name}.ui`);
    for (const target of targets) b.patchComponent(target, "MOD.Core.SpriteGUIRendererComponent", {
      Color: { r: 26 / 255, g: 26 / 255, b: 26 / 255, a: 60 / 255 },
    });
    const before = b.build();
    const expected = structuredClone(before);
    const entities = expected.ContentProto.Entities;
    for (const target of targets) {
      const path = `/ui/${name}/${target}`;
      const entity = entities.find(row => row.path === path);
      assert.ok(entity, path);
      const sprite = entity.jsonString["@components"].find(row => row["@type"] === "MOD.Core.SpriteGUIRendererComponent");
      sprite.Color = { r: 1, g: 1, b: 1, a: 1 };
    }
    apply(b, name);
    assert.deepEqual(b.build(), expected);
    apply(b, name);
    assert.deepEqual(b.build(), expected);
  }
});
