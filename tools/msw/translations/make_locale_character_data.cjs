"use strict";

const fs = require("node:fs");
const path = require("node:path");

const modules = [
  require("./locale_char/equipment.cjs"),
  require("./locale_char/personality_role_status.cjs"),
  require("./locale_char/skill.cjs"),
  require("./locale_char/ui_growthitem.cjs"),
  require("./locale_char/ui_recruit_mastery_warehouse.cjs"),
  require("./locale_char/ui_skillchoice.cjs"),
  require("./locale_char/ui_character.cjs")
];

const merged = {};
for (const mod of modules) {
  for (const [key, val] of Object.entries(mod)) {
    if (merged[key]) {
      console.warn("DUPLICATE KEY WARNING:", key);
    }
    merged[key] = val;
  }
}

const outJsonPath = path.join(__dirname, "LocaleCharacterData.json");
fs.writeFileSync(outJsonPath, JSON.stringify(merged, null, 2), "utf8");
console.log(`Saved ${Object.keys(merged).length} keys to ${outJsonPath}`);
