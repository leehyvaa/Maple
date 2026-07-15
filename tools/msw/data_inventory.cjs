const fs = require("node:fs");
const path = require("node:path");

const root = path.resolve(__dirname, "..", "..");
const dataRoot = path.join(root, "RootDesk", "MyDesk", "Data");

const walk = (directory, extension) => fs.readdirSync(directory, { withFileTypes: true }).flatMap((entry) => {
  const target = path.join(directory, entry.name);
  if (entry.isDirectory()) return walk(target, extension);
  return target.endsWith(extension) ? [target] : [];
});

const parseCsv = (text) => {
  const source = text.charCodeAt(0) === 0xfeff ? text.slice(1) : text;
  const rows = [];
  let row = [];
  let cell = "";
  let quoted = false;
  for (let index = 0; index < source.length; index += 1) {
    const char = source[index];
    if (quoted) {
      if (char === '"' && source[index + 1] === '"') {
        cell += '"';
        index += 1;
      } else if (char === '"') quoted = false;
      else cell += char;
    } else if (char === '"') quoted = true;
    else if (char === ',') {
      row.push(cell);
      cell = "";
    } else if (char === '\n') {
      row.push(cell);
      rows.push(row);
      row = [];
      cell = "";
    } else if (char !== '\r') cell += char;
  }
  if (cell !== "" || row.length > 0) {
    row.push(cell);
    rows.push(row);
  }
  return rows;
};

const csvFiles = walk(dataRoot, ".csv");
const csvByName = new Map(csvFiles.map((file) => [path.basename(file), file]));
const userDataSets = new Map(walk(dataRoot, ".userdataset").map((file) => [
  path.basename(file, ".userdataset"),
  { file, meta: JSON.parse(fs.readFileSync(file, "utf8")) }
]));
const localeDataSets = walk(dataRoot, ".localedataset").map((file) => {
  const meta = JSON.parse(fs.readFileSync(file, "utf8"));
  const csvFile = csvByName.get(`${path.basename(file, ".localedataset")}.csv`);
  const rows = csvFile ? parseCsv(fs.readFileSync(csvFile, "utf8")) : [];
  return {
    name: meta.ContentProto?.Json?.name || path.basename(file, ".localedataset"),
    file: path.relative(root, file).replaceAll("\\", "/"),
    serverOnly: meta.ContentProto?.Json?.serveronly === true,
    rows: Math.max(0, rows.length - 1),
    locales: (rows[0] || []).slice(3)
  };
}).sort((left, right) => left.name.localeCompare(right.name));

const manifestFile = csvByName.get("M2DataSetManifestData.csv");
if (!manifestFile) throw new Error("M2DataSetManifestData.csv is missing");
const manifest = parseCsv(fs.readFileSync(manifestFile, "utf8"));
const header = manifest[0];
const columns = Object.fromEntries(header.map((name, index) => [name, index]));
const requiredManifestColumns = [
  "dataSetName", "category", "primaryKey", "minRows", "cardinalityMode", "maintainerNote"
];
for (const column of requiredManifestColumns) {
  if (columns[column] === undefined) {
    throw new Error(`M2DataSetManifestData.csv is missing required column: ${column}`);
  }
}
const allowedCardinalityModes = new Set(["MINIMUM", "EXACT"]);
const allowedCategories = new Set(["SYSTEM", "BALANCE", "CONTENT", "ASSET", "COMPATIBILITY"]);
const seenDataSetNames = new Set();
const categories = {};

for (const row of manifest.slice(1)) {
  const name = row[columns.dataSetName];
  const category = row[columns.category];
  const primaryKey = row[columns.primaryKey];
  const maintainerNote = row[columns.maintainerNote];
  const minimumRowsRaw = row[columns.minRows];
  const minimumRows = Number(minimumRowsRaw);
  const cardinalityMode = row[columns.cardinalityMode];
  if (!name || seenDataSetNames.has(name)) {
    throw new Error(`M2DataSetManifestData.csv has an empty or duplicate dataSetName: ${name}`);
  }
  seenDataSetNames.add(name);
  if (!allowedCategories.has(category)) {
    throw new Error(`M2DataSetManifestData.csv has invalid category for ${name}: ${category}`);
  }
  if (!primaryKey) {
    throw new Error(`M2DataSetManifestData.csv has empty primaryKey for ${name}`);
  }
  if (!maintainerNote) {
    throw new Error(`M2DataSetManifestData.csv has empty maintainerNote for ${name}`);
  }
  if (minimumRowsRaw === undefined || minimumRowsRaw.trim() === "" ||
      !Number.isInteger(minimumRows) || minimumRows < 0) {
    throw new Error(`M2DataSetManifestData.csv has invalid minRows for ${name}: ${minimumRowsRaw}`);
  }
  if (!allowedCardinalityModes.has(cardinalityMode)) {
    throw new Error(`M2DataSetManifestData.csv has invalid cardinalityMode for ${name}: ${cardinalityMode}`);
  }
  if (name === "M2DataSetManifestData" &&
      (cardinalityMode !== "EXACT" || minimumRows !== manifest.length - 1)) {
    throw new Error(
      `Manifest self cardinality must be EXACT ${manifest.length - 1}, got ${cardinalityMode} ${minimumRows}`
    );
  }
  const csvFile = csvByName.get(`${name}.csv`);
  if (!csvFile) throw new Error(`Manifest-declared CSV is missing: ${name}.csv`);
  const dataRows = parseCsv(fs.readFileSync(csvFile, "utf8"));
  const wrapper = userDataSets.get(name);
  if (!wrapper) throw new Error(`Manifest-declared UserDataSet wrapper is missing: ${name}.userdataset`);
  const actualRows = Math.max(0, dataRows.length - 1);
  if (cardinalityMode === "EXACT" && actualRows !== minimumRows) {
    throw new Error(`EXACT row count mismatch for ${name}: expected ${minimumRows}, actual ${actualRows}`);
  }
  if (cardinalityMode === "MINIMUM" && actualRows < minimumRows) {
    throw new Error(`MINIMUM row count mismatch for ${name}: minimum ${minimumRows}, actual ${actualRows}`);
  }
  const item = {
    name,
    file: path.relative(root, csvFile).replaceAll("\\", "/"),
    primaryKey,
    rows: actualRows,
    minimumRows,
    cardinalityMode,
    columns: dataRows[0] || [],
    serverOnly: wrapper?.meta?.ContentProto?.Json?.serveronly === true,
    maintainerNote
  };
  if (!categories[category]) categories[category] = [];
  categories[category].push(item);
}

for (const values of Object.values(categories)) values.sort((left, right) => left.name.localeCompare(right.name));

const categoryFilter = process.argv.find((value) => value.startsWith("--category="))?.slice("--category=".length).toUpperCase();
const nameFilter = process.argv.find((value) => value.startsWith("--name="))?.slice("--name=".length);
const compact = process.argv.includes("--summary");
const selectedCategories = {};
for (const [category, values] of Object.entries(categories)) {
  if (categoryFilter && category !== categoryFilter) continue;
  const selected = nameFilter ? values.filter((item) => item.name === nameFilter) : values;
  if (selected.length === 0) continue;
  selectedCategories[category] = compact
    ? selected.map(({ name, file, primaryKey, rows, minimumRows, cardinalityMode, serverOnly, maintainerNote }) => ({
        name, file, primaryKey, rows, minimumRows, cardinalityMode, serverOnly, maintainerNote
      }))
    : selected;
}

console.log(JSON.stringify({
  manifestRows: manifest.length - 1,
  categoryCounts: Object.fromEntries(Object.entries(categories).map(([category, values]) => [category, values.length])),
  categories: selectedCategories,
  localeDataSets
}, null, 2));
