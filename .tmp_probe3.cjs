const fs = require("node:fs");
const path = require("node:path");
function walk(d, a) {
  for (const e of fs.readdirSync(d, { withFileTypes: true })) {
    const p = path.join(d, e.name);
    if (e.isDirectory()) walk(p, a);
    else if (/\.(mlua|cjs|json)$/.test(e.name)) a.push(p);
  }
  return a;
}
const files = [...walk("RootDesk/MyDesk", []), ...walk("tools/msw", []), "schemas/skills.schema.json"];
const pats = [
  ["uniqueGrade", /uniqueGrade|UNIQUE_GRADE|generation_grade|generationGrade/],
  ["uniqueLevel", /UNIQUE_LEVEL|uniqueSkillLevel|UniqueSkillLevel|uniqueLevel/],
  ["maxLevel4", /MAX_UNIQUE|uniqueMaxLevel|UniqueMaxLevel/],
  ["valuesByLevel", /values_by_level|valuesByLevel|values_pp_by_level|valuesPpByLevel/],
];
const out = new Map();
for (const f of files) {
  let t;
  try { t = fs.readFileSync(f, "utf8"); } catch (e) { continue; }
  const lines = t.split(/\r?\n/);
  lines.forEach((l, i) => {
    for (const [tag, re] of pats) {
      if (!re.test(l)) continue;
      const key = tag;
      if (!out.has(key)) out.set(key, []);
      out.get(key).push(f.replace(/\\/g, "/") + ":" + (i + 1) + "| " + l.trim().slice(0, 175));
    }
  });
}
for (const [k, v] of out) {
  console.log("===== " + k + " (" + v.length + ")");
  v.slice(0, 40).forEach((x) => console.log("  " + x));
}
