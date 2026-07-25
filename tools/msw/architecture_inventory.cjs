const fs = require("node:fs");
const path = require("node:path");

const root = path.resolve(__dirname, "..", "..");
const sourceRoot = path.join(root, "RootDesk", "MyDesk");

const walk = (directory) => fs.readdirSync(directory, { withFileTypes: true }).flatMap((entry) => {
  const target = path.join(directory, entry.name);
  if (entry.isDirectory()) return walk(target);
  return target.endsWith(".mlua") ? [target] : [];
});

const roleOf = (name) => {
  if (/UILogic$/.test(name)) return "UI";
  if (/BridgeComponent$/.test(name)) return "BRIDGE";
  if (/ApplicationLogic$/.test(name)) return "APPLICATION";
  if (/DomainLogic$/.test(name)) return "DOMAIN";
  if (/(?:PolicyLogic|RulesLogic)$/.test(name)) return "POLICY";
  if (/CatalogLogic$/.test(name)) return "CATALOG";
  if (/RepositoryLogic$/.test(name)) return "REPOSITORY";
  if (/RegistryLogic$/.test(name)) return "REGISTRY";
  if (/StorageLogic$/.test(name)) return "STORAGE";
  if (/ProjectorLogic$|PresenterLogic$/.test(name)) return "PRESENTATION";
  if (/DataComponent$/.test(name)) return "AGGREGATE";
  if (/Component$/.test(name)) return "COMPONENT";
  return "FACADE_OR_SERVICE";
};

const classes = new Map();
for (const file of walk(sourceRoot)) {
  const text = fs.readFileSync(file, "utf8");
  const declaration = text.match(/\bscript\s+([A-Za-z0-9_]+)\s+extends\s+([A-Za-z0-9_]+)/);
  if (!declaration) continue;
  classes.set(declaration[1], {
    name: declaration[1],
    parent: declaration[2],
    role: roleOf(declaration[1]),
    file: path.relative(root, file).replaceAll("\\", "/"),
    lines: text.split(/\r?\n/).length,
    methods: [...text.matchAll(/^\s*method\s+/gm)].length,
    dataServiceCalls: (text.match(/_DataService:/g) || []).length,
    dataStorageCalls: (text.match(/_DataStorageService:/g) || []).length,
    dependencies: new Set(),
    incoming: 0,
    text
  });
}

for (const entry of classes.values()) {
  if (classes.has(entry.parent) && entry.parent !== entry.name) entry.dependencies.add(entry.parent);
  for (const match of entry.text.matchAll(/_([A-Za-z0-9_]+(?:Logic|Component))\b/g)) {
    if (classes.has(match[1]) && match[1] !== entry.name) entry.dependencies.add(match[1]);
  }
  for (const match of entry.text.matchAll(/GetComponent\("script\.([A-Za-z0-9_]+)"\)/g)) {
    if (classes.has(match[1]) && match[1] !== entry.name) entry.dependencies.add(match[1]);
  }
}

for (const entry of classes.values()) {
  for (const dependency of entry.dependencies) classes.get(dependency).incoming += 1;
}

const rows = [...classes.values()].map((entry) => ({
  name: entry.name,
  role: entry.role,
  parent: entry.parent,
  file: entry.file,
  lines: entry.lines,
  methods: entry.methods,
  outgoing: entry.dependencies.size,
  incoming: entry.incoming,
  dataServiceCalls: entry.dataServiceCalls,
  dataStorageCalls: entry.dataStorageCalls,
  dependencies: [...entry.dependencies].sort()
})).sort((left, right) => left.file.localeCompare(right.file));

const roleCounts = {};
for (const row of rows) roleCounts[row.role] = (roleCounts[row.role] || 0) + 1;

const compact = process.argv.includes("--summary");
const roleFilter = process.argv.find((value) => value.startsWith("--role="))?.slice("--role=".length).toUpperCase();
const nameFilter = process.argv.find((value) => value.startsWith("--name="))?.slice("--name=".length);
const selectedRows = rows.filter((row) => (!roleFilter || row.role === roleFilter) && (!nameFilter || row.name === nameFilter));

console.log(JSON.stringify({
  classCount: rows.length,
  edgeCount: rows.reduce((total, row) => total + row.outgoing, 0),
  roleCounts,
  largestClasses: [...rows].sort((left, right) => right.lines - left.lines).slice(0, 20)
    .map(({ name, role, file, lines, methods }) => ({ name, role, file, lines, methods })),
  highestCoupling: [...rows].sort((left, right) =>
    (right.incoming + right.outgoing) - (left.incoming + left.outgoing)).slice(0, 20)
    .map(({ name, role, file, incoming, outgoing }) => ({ name, role, file, incoming, outgoing })),
  zeroStaticIncoming: rows.filter((row) => row.incoming === 0
      && !/Event$/.test(row.name)
      && row.name !== "PlayerBootstrapLogic"
      && row.name !== "CombatDeterminismFixtureLogic")
    .map(({ name, role, file, outgoing }) => ({ name, role, file, outgoing })),
  expectedZeroIncoming: rows.filter((row) => row.incoming === 0
      && (/Event$/.test(row.name) || row.name === "PlayerBootstrapLogic"
        || row.name === "CombatDeterminismFixtureLogic"))
    .map(({ name, role, file }) => ({ name, role, file })),
  classes: compact
    ? (roleFilter || nameFilter ? selectedRows.map(({ dependencies, ...row }) => row) : [])
    : selectedRows
}, null, 2));
