"use strict";

const fs = require("node:fs");
const path = require("node:path");
const {
  stripMluaForScan,
  collectMethodBlocks,
  parseParams,
} = require("./audit_mlua_extract.cjs");

const USER_DATASET_MEMBERS = new Set([
  "Columns",
  "FindRow",
  "GetAllRow",
  "GetCell",
  "GetColumn",
  "GetRow",
  "GetRowCount",
  "Id",
  "Name",
  "ServerOnly",
]);

function parseCsv(text) {
  const rows = [];
  let row = [];
  let cell = "";
  let quoted = false;
  const source = text.charCodeAt(0) === 0xfeff ? text.slice(1) : text;
  for (let index = 0; index < source.length; index += 1) {
    const char = source[index];
    if (quoted) {
      if (char === '"' && source[index + 1] === '"') {
        cell += '"';
        index += 1;
      } else if (char === '"') quoted = false;
      else cell += char;
    } else if (char === '"') quoted = true;
    else if (char === ",") {
      row.push(cell);
      cell = "";
    } else if (char === "\n") {
      row.push(cell);
      rows.push(row);
      row = [];
      cell = "";
    } else if (char !== "\r") cell += char;
  }
  if (cell.length > 0 || row.length > 0) {
    row.push(cell);
    rows.push(row);
  }
  return rows;
}

function loadDatasetParamAllowlist(root) {
  const file = path.join(root, "tools", "msw", "dataset_param_allowlist.csv");
  if (!fs.existsSync(file)) return { loaded: false, entries: new Map(), failures: [] };
  const rows = parseCsv(fs.readFileSync(file, "utf8"));
  const entries = new Map();
  const failures = [];
  for (const row of rows.slice(1)) {
    const className = (row[0] || "").trim();
    const method = (row[1] || "").trim();
    const param = (row[2] || "").trim();
    const reason = (row[3] || "").trim();
    if (!className && !method && !param && !reason) continue;
    if (!className || !method || !param || !reason) {
      failures.push(`DATASET_PARAM_ALLOWLIST_INVALID:${className || "?"}:${method || "?"}:${param || "?"}`);
      continue;
    }
    const key = `${className}:${method}:${param}`;
    if (entries.has(key)) {
      failures.push(`DATASET_PARAM_ALLOWLIST_DUPLICATE:${key}`);
      continue;
    }
    entries.set(key, { className, method, param, reason });
  }
  return { loaded: true, entries, failures };
}

function inspectAnyObjectParams(className, text) {
  const stripped = stripMluaForScan(text);
  const lines = stripped.split(/\r?\n/);
  const entries = new Map();
  for (const block of collectMethodBlocks(stripped)) {
    const body = lines.slice(block.bodyStart, block.end + 1).join("\n");
    for (const param of parseParams(block.params)) {
      if (param.type !== "any") continue;
      const memberPattern = new RegExp(
        `(?:^|[^\\w.:])${param.name}\\s*[.:]\\s*([A-Za-z0-9_]+)`,
        "gm"
      );
      const members = new Set();
      for (const match of body.matchAll(memberPattern)) members.add(match[1]);
      if (members.size === 0) continue;
      const writePattern = new RegExp(
        `^\\s*${param.name}(?:\\.[A-Za-z0-9_]+)+\\s*=[^=]`,
        "gm"
      );
      entries.set(`${className}:${block.name}:${param.name}`, {
        className,
        method: block.name,
        param: param.name,
        members,
        writes: (body.match(writePattern) || []).length,
      });
    }
  }
  return entries;
}

function runDatasetParamAudit({ root, classes }) {
  const failures = [];
  const allowlist = loadDatasetParamAllowlist(root);
  failures.push(...allowlist.failures);
  if (!allowlist.loaded) {
    failures.push("DATASET_PARAM_ALLOWLIST_MISSING:tools/msw/dataset_param_allowlist.csv");
  }

  const detected = new Map();
  for (const [className, entry] of classes) {
    for (const [key, item] of inspectAnyObjectParams(className, entry.text)) detected.set(key, item);
  }

  const excludedKeys = new Set();
  for (const [key] of allowlist.entries) {
    const item = detected.get(key);
    if (!item) {
      failures.push(`DATASET_PARAM_ALLOWLIST_STALE:${key}`);
      continue;
    }
    const unsupported = [...item.members].filter((member) => !USER_DATASET_MEMBERS.has(member)).sort();
    if (unsupported.length > 0) {
      failures.push(`DATASET_PARAM_ALLOWLIST_SURFACE:${key}:members=${unsupported.join("+")}`);
      continue;
    }
    if (item.writes > 0) {
      failures.push(`DATASET_PARAM_ALLOWLIST_WRITE:${key}:writes=${item.writes}`);
      continue;
    }
    excludedKeys.add(key);
  }

  return {
    failures,
    excludedKeys,
    allowlistCount: allowlist.entries.size,
  };
}

module.exports = {
  USER_DATASET_MEMBERS,
  loadDatasetParamAllowlist,
  runDatasetParamAudit,
};
