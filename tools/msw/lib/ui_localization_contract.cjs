"use strict";

const fs = require("node:fs");
const path = require("node:path");
const { UIBuilder } = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const { walkFiles } = require("./locale_catalog.cjs");

const TEXT_TYPES = ["MOD.Core.TextGUIRendererComponent", "MOD.Core.TextComponent"];
const INPUT_TYPES = ["MOD.Core.TextGUIRendererInputComponent", "MOD.Core.TextInputComponent"];

function isUserOwnedTextPath(uiPath) {
  return /(?:^|\/)(?:Name|ItemName|CharacterName|PlayerName|TeamName|Nickname|AccountCode)(?:Text)?\d*$/i.test(uiPath);
}

function loadTextNodes(root) {
  const builders = new Map();
  const nodes = new Map();
  for (const file of fs.readdirSync(path.join(root, "ui")).filter(x => x.endsWith(".ui"))) {
    const builder = UIBuilder.read(path.join(root, "ui", file));
    builders.set(file, builder);
    for (const entity of builder.listEntities()) {
      for (const type of [...TEXT_TYPES, ...INPUT_TYPES]) {
        const component = builder.getComponent(entity.path, type);
        if (component) nodes.set(`${entity.path}:${type}`, {
          file, path: entity.path, id: builder.getId(entity.path), type, component,
          field: INPUT_TYPES.includes(type) ? "PlaceHolder" : "Text",
        });
      }
    }
  }
  return { builders, nodes };
}

// A bound label that is also a mutable value must retain ordinary text semantics.
// Match declared component handles, shared view/context aliases, explicit paths,
// and path-based label ports. False positives choose DYNAMIC rather than turning
// a player's name, number or composed sentence into a localization key.
function collectDynamicTextIds(root, nodes) {
  const dynamic = new Set();
  const reasons = new Map();
  const byName = new Map();
  const sources = walkFiles(path.join(root, "RootDesk", "MyDesk"), ".mlua")
    .filter(file => !/[\\/]LocalizedUIBindingLogic\.mlua$/.test(file))
    .map(file => ({ file, text: fs.readFileSync(file, "utf8") }));
  const add = (id, reason) => { dynamic.add(id); if (!reasons.has(id)) reasons.set(id, reason); };
  for (const node of nodes.values()) {
    const leaf = node.path.split("/").at(-1);
    if (node.field === "Text" && (isUserOwnedTextPath(node.path) || /^(?:Price|Count|Amount|Quantity|Level|Stats|Power|PowerText|Remaining|Progress|Hp|Mp|HPText|MPText|GoldText|Value|Values|PageText)$/i.test(leaf))) {
      add(node.id, "runtime value role:" + leaf);
    }
  }
  for (const { text } of sources) {
    for (const match of text.matchAll(/property\s+(?:TextGUIRendererComponent|TextComponent|TextGUIRendererInputComponent|TextInputComponent|ButtonComponent|Entity)\s+(\w+)\s*=\s*"([0-9a-f-]{36})"/gi)) {
      if (!byName.has(match[1])) byName.set(match[1], new Set());
      byName.get(match[1]).add(match[2]);
    }
  }
  for (const { file, text } of sources) {
    // Resolve typed text handles returned by indexed getters, then written through
    // a local alias (shop cards and other fixed-size reusable collections).
    const getterIds = new Map();
    for (const method of text.matchAll(/method\s+\S+\s+(\w+)\([^\n]*\)\s*\n([\s\S]*?)^\tend\s*$/gm)) {
      const ids = new Set();
      for (const returned of method[2].matchAll(/return\s+(?:self|context|view|c)\.(\w+)/g)) {
        for (const id of byName.get(returned[1]) || []) ids.add(id);
      }
      if (ids.size) getterIds.set(method[1], ids);
    }
    for (const alias of text.matchAll(/local\s+(\w+)\s*=\s*self:(\w+)\(/g)) {
      const writes = [...text.matchAll(new RegExp(`\\b${alias[1]}(?:\\.TextGUIRendererComponent)?\\.Text\\s*=\\s*([^\\n]+)`, "g"))];
      if (writes.some(write => !/^"(?:ui|event|common|dialog)\.[^"]+"\s*$/.test(write[1]))) {
        for (const id of getterIds.get(alias[2]) || []) add(id, path.relative(root, file) + ":indexed getter");
      }
    }
    const lines = text.split(/\r?\n/).filter(line => !line.trimStart().startsWith("--"));
    for (const line of lines) {
      for (const match of line.matchAll(/(?:self|context|view|c)\.(\w+)\.(?:Text|PlaceHolder)\s*=\s*(.*)/g)) {
        if (/^"(?:ui\.|event\.|dialog\.|common\.)[^"\n]+"(?:\s+end)?\s*$/.test(match[2])) continue;
        const ids = byName.get(match[1]);
        if (ids) for (const id of ids) add(id, path.relative(root, file) + ":" + match[1]);
      }
      for (const match of line.matchAll(/(?:SetButtonText|SetText)\((?:self|context|view|c)\.(\w+)\s*,/g)) {
        const ids = byName.get(match[1]);
        if (ids) for (const id of ids) add(id, path.relative(root, file) + ":mutable button port");
      }
      // Direct entity handles also own values, e.g. itemName.TextGUIRendererComponent.Text.
      for (const match of line.matchAll(/(?:self|context|view|c)\.(\w+)\.Entity\.TextGUIRendererComponent\.Text\s*=/g)) {
        const ids = byName.get(match[1]);
        if (ids) for (const id of ids) add(id, path.relative(root, file) + ":" + match[1]);
      }
    }
    // Explicit renderer writes on an entity handle declared by UUID.
    for (const match of text.matchAll(/property\s+(?:Entity|ButtonComponent)\s+(\w+)\s*=\s*"([0-9a-f-]{36})"/gi)) {
      if (new RegExp(`(?:self|context|view|c)\\.${match[1]}(?:\\.Entity)?\\.TextGUIRendererComponent\\.Text\\s*=`).test(text)) {
        add(match[2], path.relative(root, file) + ":" + match[1]);
      }
    }
    const roots = [...text.matchAll(/"(\/ui\/[^"\n]+)"/g)].map(x => x[1]);
    for (const match of text.matchAll(/(?:Label|SetLabel|SetText|Find|Control)\("([^"\n]+)"\s*\.\./g)) {
      const prefix = match[1].replace(/^\//, "");
      for (const node of nodes.values()) {
        if (node.path.split("/").at(-1).startsWith(prefix)
            && roots.some(rootPath => node.path.startsWith(rootPath.split("/").slice(0, 3).join("/") + "/"))) {
          add(node.id, path.relative(root, file) + ":indexed port");
        }
      }
    }
    for (const match of text.matchAll(/(?:Label|SetLabel|SetText|Find|Control|GetEntity|GetEntityByPath)\("([^"\n]+)"/g)) {
      const suffix = match[1];
      if (suffix.startsWith("/ui/")) {
        for (const node of nodes.values()) if (node.path === suffix) add(node.id, path.relative(root, file) + ":path");
      } else {
        for (const node of nodes.values()) {
          if (!node.path.endsWith(suffix.startsWith("/") ? suffix : "/" + suffix)) continue;
          if (roots.some(prefix => node.path.startsWith(prefix.split("/").slice(0, 3).join("/") + "/"))) {
            add(node.id, path.relative(root, file) + ":port");
          }
        }
      }
    }
    // A helper can receive its parent through a parameter rather than declaring
    // a full UI root in the same file. Its named child remains a mutable port.
    for (const match of text.matchAll(/SetChildText\([^,\n]+,\s*"([^"\n]+)"\s*,\s*([^\n]+)/g)) {
      if (/^"(?:ui|event|common|dialog)\.[^"]+"\s*\)/.test(match[2])) continue;
      for (const node of nodes.values()) if (node.path.endsWith("/" + match[1])) add(node.id, path.relative(root, file) + ":child port");
    }
  }
  return { dynamic, reasons };
}

function textContractFailures(node, localeByKey, binding) {
  const result = [];
  const value = node.component[node.field] || "";
  if (node.component.IsLocalizationKey === true) {
    if (value && !localeByKey.has(value)) result.push(`LOCALE_UI_KEY_MISSING:${node.path}:${value}`);
    if (node.component.AllowAutomaticTranslation !== true) result.push(`LOCALE_UI_AUTOTRANSLATION_DISABLED:${node.path}`);
    if (binding && binding.textMode === "DYNAMIC") result.push(`LOCALE_UI_OWNER_CONFLICT:${node.path}`);
  }
  if (binding?.textMode === "STATIC" && (node.component.IsLocalizationKey !== true || value !== binding.localeKey)) {
    result.push(`LOCALE_UI_STATIC_CONTRACT:${node.path}:${binding.localeKey}`);
  }
  return result;
}

module.exports = { TEXT_TYPES, INPUT_TYPES, isUserOwnedTextPath, loadTextNodes, collectDynamicTextIds, textContractFailures };
