"use strict";
// PRESENTATION_COPY_ORPHAN reference rules (audit_release_rules.presentationReferencesFromMlua).
const test = require("node:test");
const assert = require("node:assert/strict");
const { presentationReferencesFromMlua } = require("../../lib/audit_release_rules.cjs");

const keys = new Set([
  "ui.clinic.available", "ui.clinic.busy", "ui.clinic.grade_1", "ui.clinic.unused",
  "ui.show.repeat", "ui.show.repeat_on", "ui.direct.title", "ui.literal.hint"
]);
const helper = [
  "@Logic",
  "script Probe extends Logic",
  "\tmethod string T(string key)",
  "\t\treturn _PresentationCopyCatalogLogic:Text(\"ui.clinic.\" .. key)",
  "\tend",
  "\tmethod string S(string key)",
  "\t\treturn _PresentationCopyCatalogLogic:Text(\"ui.show.\" .. key)",
  "\tend",
  "\tmethod void Render()",
  "\t\tlocal a = self:T(\"available\")",
  "\t\tlocal b = self:T(\"grade_\" .. tostring(self.Grade))",
  "\t\tlocal c = self:S(self.Mode == 1 and \"repeat_on\" or \"repeat\")",
  "\t\tlocal d = _PresentationCopyCatalogLogic:Text(\"ui.direct.title\")",
  "\t\tlocal e = \"ui.literal.hint\"",
  "\tend",
  "end"
].join("\n");

test("helper literal argument resolves to prefixed key", () => {
  const { references } = presentationReferencesFromMlua(helper, keys);
  assert.ok(references.has("ui.clinic.available"));
});

test("literal choice arguments resolve every branch", () => {
  const { references } = presentationReferencesFromMlua(helper, keys);
  assert.ok(references.has("ui.show.repeat_on"));
  assert.ok(references.has("ui.show.repeat"));
});

test("computed helper arguments never mark a key as referenced", () => {
  const { references } = presentationReferencesFromMlua(helper, keys);
  assert.equal(references.has("ui.clinic.grade_1"), false);
  assert.equal(references.has("ui.clinic.unused"), false);
  assert.equal(references.has("ui.clinic.busy"), false);
});

test("direct catalog calls and quoted keys still count", () => {
  const { references, directKeys } = presentationReferencesFromMlua(helper, keys);
  assert.ok(references.has("ui.direct.title"));
  assert.ok(references.has("ui.literal.hint"));
  assert.deepEqual(directKeys, ["ui.direct.title"]);
});

test("a helper that does not route through the copy catalog adds nothing", () => {
  const text = [
    "\tmethod string T(string key)",
    "\t\treturn \"ui.clinic.\" .. key",
    "\tend",
    "\tlocal a = self:T(\"available\")"
  ].join("\n");
  const { references } = presentationReferencesFromMlua(text, keys);
  assert.equal(references.has("ui.clinic.available"), false);
});
