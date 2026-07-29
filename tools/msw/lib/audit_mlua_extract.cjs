"use strict";

const fs = require("node:fs");

function stripMluaForScan(text) {
  const lines = text.split(/\r?\n/);
  const out = [];
  let inBlock = false;
  for (const line of lines) {
    let chunk = "";
    let index = 0;
    while (index < line.length) {
      if (inBlock) {
        const end = line.indexOf("]]", index);
        if (end < 0) break;
        inBlock = false;
        index = end + 2;
        continue;
      }
      if (line.startsWith("--[[", index)) {
        inBlock = true;
        index += 4;
        continue;
      }
      if (line.startsWith("--", index)) break;
      const char = line[index];
      if (char === "\"" || char === "'") {
        const quote = char;
        index += 1;
        while (index < line.length) {
          if (line[index] === "\\") {
            index += 2;
            continue;
          }
          if (line[index] === quote) {
            index += 1;
            break;
          }
          index += 1;
        }
        chunk += " ";
        continue;
      }
      chunk += char;
      index += 1;
    }
    out.push(chunk);
  }
  return out.join("\n");
}

function extractDependencies(strippedText, className, classSet) {
  const deps = new Set();
  for (const match of strippedText.matchAll(/_([A-Za-z0-9_]+(?:Logic|Component))\b/g)) {
    if (classSet.has(match[1]) && match[1] !== className) deps.add(match[1]);
  }
  for (const match of strippedText.matchAll(/GetComponent\("script\.([A-Za-z0-9_]+)"\)/g)) {
    if (classSet.has(match[1]) && match[1] !== className) deps.add(match[1]);
  }
  return deps;
}

function extractSelfInjectionSupportEdges(strippedText, callerName, classSet) {
  const edges = new Set();
  for (const match of strippedText.matchAll(
    /_([A-Za-z0-9_]+(?:Support|Loader)Logic):(Support[A-Za-z0-9_]+)\(\s*self\b/g
  )) {
    const support = match[1];
    if (classSet.has(support) && support !== callerName) edges.add(`${support}->${callerName}`);
  }
  return edges;
}

// Collects one entry per `method` / `handler` declaration with its parameter list and body range.
// Declarations may wrap across lines, so the parameter list is read until its parentheses balance.
function collectMethodBlocks(text) {
  const lines = text.split(/\r?\n/);
  const blocks = [];
  for (let index = 0; index < lines.length; index += 1) {
    const head = lines[index].match(/^(\s*)(?:method\s+[A-Za-z0-9_<>,\s]+?|handler\s+)([A-Za-z0-9_]+)\s*\(/);
    if (!head) continue;
    const indent = head[1];
    const name = head[2];
    let declaration = lines[index];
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
      if (cursor < lines.length) declaration += " " + lines[cursor].trim();
    }
    const paramText = declaration.slice(declaration.indexOf("(") + 1, declaration.lastIndexOf(")"));
    const bodyStart = cursor + 1;
    let end = bodyStart;
    while (end < lines.length && lines[end].replace(/\s+$/, "") !== `${indent}end`) end += 1;
    blocks.push({
      name,
      indent,
      params: paramText,
      declarationLine: index + 1,
      bodyStart,
      end: Math.min(end, lines.length - 1),
    });
    index = end;
  }
  return blocks;
}

function parseParams(paramText) {
  const params = [];
  for (const raw of paramText.split(",")) {
    const parts = raw.trim().split(/\s+/).filter((part) => part !== "");
    if (parts.length === 0) continue;
    params.push({ type: parts.length > 1 ? parts.slice(0, -1).join(" ") : "", name: parts[parts.length - 1] });
  }
  return params;
}

// Self injection is "an untyped parameter that the body then treats as an object".
// Detected structurally so renaming the parameter (s -> owner -> facade) cannot hide it.
function countSelfInjectionParam(strippedText, options = {}) {
  const className = options.className || "";
  const excludedKeys = options.excludedKeys || new Set();
  let count = 0;
  const lines = strippedText.split(/\r?\n/);
  for (const block of collectMethodBlocks(strippedText)) {
    const body = lines.slice(block.bodyStart, block.end + 1).join("\n");
    for (const param of parseParams(block.params)) {
      if (param.type !== "any") continue;
      const access = new RegExp(`(^|[^\\w.:])${param.name}\\s*[.:]`, "m");
      const key = `${className}:${block.name}:${param.name}`;
      if (access.test(body) && !excludedKeys.has(key)) count += 1;
    }
  }
  return count;
}

// Writing a field back through a parameter mutates caller-owned state from the callee.
// Counted per parameter identifier instead of the literal `s.` so renames cannot hide it.
// `onlyAnyTyped` narrows the reading to untyped parameters: writing through a typed facade or
// component parameter is the R-2 canonical shape, and writing through a `table` aggregate
// parameter is the normal persistence pattern, so both must stay out of the gated number.
function countSelfInjectionWrites(strippedText, onlyAnyTyped = false, options = {}) {
  const className = options.className || "";
  const excludedKeys = options.excludedKeys || new Set();
  let count = 0;
  const lines = strippedText.split(/\r?\n/);
  for (const block of collectMethodBlocks(strippedText)) {
    const names = parseParams(block.params)
      .filter((param) => !onlyAnyTyped || param.type === "any")
      .filter((param) => !excludedKeys.has(`${className}:${block.name}:${param.name}`))
      .map((param) => param.name);
    if (names.length === 0) continue;
    for (let index = block.bodyStart; index <= block.end && index < lines.length; index += 1) {
      const line = lines[index];
      for (const name of names) {
        if (new RegExp(`^\\s*${name}(?:\\.[A-Za-z0-9_]+)+\\s*=[^=]`).test(line)) {
          count += 1;
          break;
        }
      }
    }
  }
  return count;
}

// Method size is measured by matching the declaration's indentation against its closing `end`.
// The previous then/do depth accumulator miscounted every `x = cond and a or b` line and
// therefore under-reported long methods (StepUnits read 27 instead of 380).
function scanMethodLineBudgets(text) {
  const lines = text.split(/\r?\n/);
  return collectMethodBlocks(text)
    .filter((block) => lines[block.end].replace(/\s+$/, "") === `${block.indent}end`)
    .map((block) => ({
      name: block.name,
      startLine: block.declarationLine,
      endLine: block.end + 1,
      lines: block.end + 1 - block.declarationLine + 1,
    }));
}

function countHotPathCatalogLookups(strippedText) {
  let count = 0;
  const lines = strippedText.split(/\r?\n/);
  let loopDepth = 0;
  for (const line of lines) {
    if (/\bfor\b/.test(line) || /\bwhile\b/.test(line)) loopDepth += 1;
    if (/^\s*end\b/.test(line) && loopDepth > 0) loopDepth -= 1;
    // The suffix group must tolerate the trailing `Logic`: `_CombatRuntimeCatalogLogic:GetInteger`
    // never matched while `_CombatRuntimeCatalog:GetInteger` did, so real hot paths were invisible.
    if (loopDepth > 0 && /_[A-Za-z0-9_]*(?:Catalog|Repository|Policy|Rules)(?:Logic)?\s*:\s*(?:Get|Ensure)/.test(line)) {
      count += 1;
    }
  }
  return count;
}

function countSilentValidationBails(text, role) {
  // `role` carries registry tokens ("CATALOG"/"LOADER"/"VALIDATOR"), never a class name,
  // so the old class-name regex never matched and CATALOG classes were skipped entirely.
  if (role !== "CATALOG" && role !== "LOADER" && role !== "VALIDATOR") {
    return { bail: 0, diagnostics: 0 };
  }
  const stripped = stripMluaForScan(text);
  const bail = [...stripped.matchAll(/\breturn\s+false\b/g)].length;
  const diagnostics = [...text.matchAll(/\blog(?:_error)?\(/g)].length;
  return { bail, diagnostics };
}

// Topic names only exist inside string literals, so these two scan RAW text.
// Passing stripMluaForScan output here would erase every topic and silently report zero.
//
// The previous single extractor put publisher-side and subscriber-side topics into one set, so
// every registered topic always looked published and TOPIC_ORPHAN could never fire. Producer and
// consumer are separated here so the two directions can be checked independently.
function extractPublishedTopics(text) {
  const topics = new Set();
  for (const match of text.matchAll(/Publish\(\s*"([A-Z0-9_]+)"/g)) topics.add(match[1]);
  return topics;
}

function extractSubscribedTopics(text) {
  const topics = new Set();
  for (const match of text.matchAll(/DecodePresentationEnvelope\([^,]+,[^,]+,[^,]+,\s*"([A-Z0-9_]+)"/g)) {
    topics.add(match[1]);
  }
  // A handler filters either way round: `event.Topic == "X"` to accept it, `~= "X"` to bail out.
  // Matching only `==` missed UIScreenCoordinatorLogic and every other early-return subscriber.
  for (const match of text.matchAll(/\.Topic\s*[=~]=\s*"([A-Z0-9_]+)"/g)) topics.add(match[1]);
  return topics;
}

function countUiEntities(uiFilePath) {
  try {
    const data = JSON.parse(fs.readFileSync(uiFilePath, "utf8"));
    const entities = data?.ContentProto?.Entities;
    if (Array.isArray(entities)) return entities.length;
  } catch {
    // fall through to legacy counter
  }
  const uiText = fs.readFileSync(uiFilePath, "utf8");
  return (uiText.match(/"path"\s*:/g) || []).length;
}

module.exports = {
  stripMluaForScan,
  extractDependencies,
  extractSelfInjectionSupportEdges,
  collectMethodBlocks,
  parseParams,
  countSelfInjectionParam,
  countSelfInjectionWrites,
  scanMethodLineBudgets,
  countHotPathCatalogLookups,
  countSilentValidationBails,
  extractPublishedTopics,
  extractSubscribedTopics,
  countUiEntities,
  readText: (filePath) => fs.readFileSync(filePath, "utf8"),
};
