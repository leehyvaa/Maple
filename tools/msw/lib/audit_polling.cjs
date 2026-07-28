"use strict";

const fs = require("node:fs");
const path = require("node:path");

const SERVER_REQUEST_PATTERN = /_GameRequest[A-Za-z0-9_]*\s*:|[.:]Request[A-Za-z0-9_]*\s*\(/;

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

function loadPollingAllowlist(root) {
  const file = path.join(root, "tools", "msw", "polling_allowlist.csv");
  if (!fs.existsSync(file)) return { loaded: false, entries: new Map() };
  const rows = parseCsv(fs.readFileSync(file, "utf8"));
  const entries = new Map();
  for (const row of rows.slice(1)) {
    const className = (row[0] || "").trim();
    const method = (row[1] || "").trim();
    if (!className || !method) continue;
    entries.set(`${className}:${method}`, {
      className,
      method,
      reason: (row[2] || "").trim(),
      note: (row[3] || "").trim(),
    });
  }
  return { loaded: true, entries };
}

function collectMethodBlocks(text) {
  const lines = text.split(/\r?\n/);
  const blocks = [];
  for (let index = 0; index < lines.length; index += 1) {
    const head = lines[index].match(/^(\s*)(?:method\s+[A-Za-z0-9_<>,\s]+?|handler\s+)([A-Za-z0-9_]+)\s*\(/);
    if (!head) continue;
    const indent = head[1];
    const name = head[2];
    let depth = 0;
    let closed = false;
    let cursor = index;
    while (cursor < lines.length) {
      for (const char of cursor === index ? lines[index].slice(head[0].length - 1) : lines[cursor]) {
        if (char === "(") depth += 1;
        else if (char === ")") {
          depth -= 1;
          if (depth === 0) closed = true;
        }
      }
      if (closed) break;
      cursor += 1;
    }
    const bodyStart = cursor + 1;
    let end = bodyStart;
    while (end < lines.length && lines[end].replace(/\s+$/, "") !== `${indent}end`) end += 1;
    blocks.push({
      name,
      body: lines.slice(bodyStart, end + 1).join("\n"),
      declarationLine: index + 1,
    });
    index = end;
  }
  return blocks;
}

function buildMethodIndex(classes) {
  const index = new Map();
  for (const [className, entry] of classes) {
    const methods = new Map();
    for (const block of collectMethodBlocks(entry.text)) methods.set(block.name, block.body);
    index.set(className, methods);
  }
  return index;
}

function bodyIssuesServerRequest(body) {
  return SERVER_REQUEST_PATTERN.test(body);
}

function resolveServerRequest(className, methodName, methodIndex, visited, depth) {
  if (depth > 5 || !methodName) return false;
  const key = `${className}:${methodName}`;
  if (visited.has(key)) return false;
  visited.add(key);
  const methods = methodIndex.get(className);
  const body = methods?.get(methodName);
  if (!body) return false;
  if (bodyIssuesServerRequest(body)) return true;

  for (const match of body.matchAll(/\bself\s*:\s*([A-Za-z0-9_]+)\s*\(/g)) {
    if (resolveServerRequest(className, match[1], methodIndex, visited, depth + 1)) return true;
  }
  for (const match of body.matchAll(/_([A-Za-z0-9_]+(?:Logic|Component))\s*:\s*([A-Za-z0-9_]+)\s*\(/g)) {
    if (resolveServerRequest(match[1], match[2], methodIndex, visited, depth + 1)) return true;
  }
  return false;
}

function detectTimerEntryMethods(className, text) {
  const entries = [];
  for (const match of text.matchAll(/SetTimerRepeat\s*\(\s*self\.([A-Za-z0-9_]+)/g)) {
    entries.push({ className, method: match[1], line: text.slice(0, match.index).split(/\r?\n/).length });
  }
  for (const match of text.matchAll(/SetTimerRepeat\s*\(\s*function\s*\(\s*\)([\s\S]*?)end\s*,/g)) {
    if (bodyIssuesServerRequest(match[1])) {
      entries.push({ className, method: "<inline>", line: text.slice(0, match.index).split(/\r?\n/).length });
    }
  }
  return entries;
}

function runPollingAudit({ root, classes }) {
  const failures = [];
  const allowlist = loadPollingAllowlist(root);
  if (!allowlist.loaded) failures.push("POLLING_ALLOWLIST_MISSING:tools/msw/polling_allowlist.csv");

  const methodIndex = buildMethodIndex(classes);
  const detected = [];
  for (const [className, entry] of classes) {
    for (const timer of detectTimerEntryMethods(className, entry.text)) {
      if (timer.method === "<inline>" || resolveServerRequest(className, timer.method, methodIndex, new Set(), 0)) {
        detected.push(timer);
      }
    }
  }

  const detectedKeys = new Set(detected.map((item) => `${item.className}:${item.method}`));
  if (allowlist.loaded) {
    for (const item of detected) {
      const key = `${item.className}:${item.method}`;
      if (!allowlist.entries.has(key)) failures.push(`POLLING_UNREGISTERED:${item.className}:${item.method}`);
    }
    for (const key of allowlist.entries.keys()) {
      if (!detectedKeys.has(key)) failures.push(`POLLING_ALLOWLIST_STALE:${key}`);
    }
  }

  return {
    failures,
    detected,
    allowlistCount: allowlist.entries.size,
  };
}

module.exports = {
  loadPollingAllowlist,
  runPollingAudit,
  SERVER_REQUEST_PATTERN,
};
