"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const { UIBuilder } = require("../../builders/lib/project_ui_builder.cjs");
const { applyMaintenanceGalleryReveal } = require("../../builders/patch_maintenance_gallery_profile.cjs");
const C = "MOD.Core.CanvasGroupComponent", S = "MOD.Core.SpriteGUIRendererComponent";
const B = "MOD.Core.ButtonComponent", U = "MOD.Core.UITransformComponent";
const cell = "ScreenRoot/Window/Gallery/RosterGrid/Template";

function assertParentOrder(b) {
  const seen = new Set();
  for (const e of b.build().ContentProto.Entities) {
    if (e.path.includes('/RosterGrid/Template/MotionContent/')) {
      assert.ok(seen.has(e.path.slice(0,e.path.lastIndexOf('/'))), 'parent must load before '+e.path);
    }
    seen.add(e.path);
  }
}

test("gallery migration keeps descendant identities and geometry inside a disabled visual boundary", () => {
  const b = new UIBuilder("ExpeditionMaintenanceUI");
  for (const p of ["ScreenRoot", "ScreenRoot/Window", "ScreenRoot/Window/Gallery", "ScreenRoot/Window/Gallery/RosterGrid"]) b.empty(p);
  b.button(cell, "", { rect_size: [180,224], enable: false });
  b.addComponent(cell, C, { GroupAlpha:1, Interactable:true, Enable:true });
  b.empty(cell + "/Avatar", { pos:[0,38.5], rect_size:[158,139] });
  b.avatar(cell + "/Avatar/Portrait", { pos:[0,-4.5], rect_size:[100,100] });
  b.text(cell + "/Name", "", { pos:[0,-60] });
  const ids = ["Avatar", "Avatar/Portrait", "Name"].map(p => [p,b.getId(cell+"/"+p),structuredClone(b.getComponent(cell+"/"+p,U))]);
  applyMaintenanceGalleryReveal(b);
  const content = cell + "/MotionContent";
  assert.equal(b.find(content).jsonString.enable, false);
  assert.equal(b.getComponent(content,C).GroupAlpha,0);
  assert.equal(b.getComponent(content,B).Enable,true);
  assert.equal(b.getComponent(cell,B).Enable,false);
  assert.equal(b.getComponent(cell,S).Color.a,0);
  assert.equal(b.getComponent(cell,S).RaycastTarget,false);
  for (const [p,id,t] of ids) {
    assert.equal(b.getId(content+"/"+p),id);
    assert.deepEqual(b.getComponent(content+"/"+p,U),t);
    assert.equal(b.find(content+"/"+p).jsonString.name,p.split('/').at(-1));
    assert.equal(b.find(cell+"/"+p),null);
  }
  const once=structuredClone(b.build());applyMaintenanceGalleryReveal(b);
  assert.deepEqual(b.build(),once);
  assertParentOrder(b);
});

test("authored native cell cannot expose any card artwork before staging", () => {
  const b=UIBuilder.read("ui/ExpeditionMaintenanceUI.ui");
  const base=b.find(cell).path, gate=base+"/MotionContent";
  assert.equal(b.find(gate).jsonString.enable,false);
  assert.equal(b.getComponent(gate,C).GroupAlpha,0);
  for(const e of b.listEntities().filter(e=>e.path.startsWith(base+"/"))) {
    assert.ok(e.path===gate||e.path.startsWith(gate+"/"),e.path);
  }
  assert.equal(b.getComponent(cell,S).Color.a,0);
  assert.equal(b.getComponent(cell,B).Enable,false);
  const bindings=fs.readFileSync("RootDesk/MyDesk/Data/Catalogs/LocalizedUIBindingData.csv","utf8");
  for(const line of bindings.split(/\r?\n/).filter(l=>l.startsWith(base+"/"))) {
    assert.ok(b.find(line.split(',')[0]), "localized member label must resolve after nesting");
  }
  assertParentOrder(b);
});

test("parent ordering changes only import order and preserves all authored entity records", () => {
  const b=UIBuilder.read("ui/ExpeditionMaintenanceUI.ui");
  const before=structuredClone(b.build().ContentProto.Entities);
  const root=b.find(cell+"/MotionContent").path;
  b.orderParentsBeforeChildren(root);
  const after=b.build().ContentProto.Entities;
  assertParentOrder(b);
  const records=entries=>new Map(entries.map(e=>[e.id,e]));
  assert.deepEqual(records(after),records(before));
  before.forEach((e,index)=>{
    if (e.path!==root&&!e.path.startsWith(root+"/")) assert.deepEqual(after[index],e);
  });
  const once=structuredClone(b.build());
  b.orderParentsBeforeChildren(root);
  assert.deepEqual(b.build(),once);
});
