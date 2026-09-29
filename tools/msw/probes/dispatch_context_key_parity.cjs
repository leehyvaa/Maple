"use strict";
// Reports every context.<Key> the two dispatch supports read and every c.<Key> = the facade
// defines, then prints keys used-but-not-defined. Guards the explicit-closure context builder
// against a support referencing a key the facade never installs. Exit 1 if any are missing.
const fs = require("node:fs");

const facade = "RootDesk/MyDesk/Expedition/UI/ExpeditionDispatchUILogic.mlua";
const supports = [
  "RootDesk/MyDesk/Expedition/UI/ExpeditionDispatchLifecycleSupportLogic.mlua",
  "RootDesk/MyDesk/Expedition/UI/ExpeditionDispatchRosterViewSupportLogic.mlua",
];

const used = new Set();
for (const file of supports) {
  const text = fs.readFileSync(file, "utf8");
  const re = /context\.([A-Za-z_][A-Za-z0-9_]*)/g;
  let m;
  while ((m = re.exec(text))) used.add(m[1]);
}

const defined = new Set();
const facadeText = fs.readFileSync(facade, "utf8");
const reDef = /^\s*c\.([A-Za-z_][A-Za-z0-9_]*)\s*=/gm;
let d;
while ((d = reDef.exec(facadeText))) defined.add(d[1]);

const usedList = [...used].sort();
const definedList = [...defined].sort();
const missing = usedList.filter((k) => !defined.has(k));

console.log("context.<Key> used by supports (" + usedList.length + "):");
console.log(usedList.join(", "));
console.log("");
console.log("c.<Key> = defined by facade (" + definedList.length + "):");
console.log(definedList.join(", "));
console.log("");
console.log("USED BUT NOT DEFINED (" + missing.length + "): " + (missing.join(", ") || "none"));

process.exit(missing.length === 0 ? 0 : 1);
