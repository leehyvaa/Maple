"use strict";

const fs = require("node:fs");

function scanMluaTokens(text) {
  // Keep literal tokens until their syntax is known. Removing every string before looking for
  // GetComponent("script.X") erased the dependency the audit was supposed to detect.
  const tokens = [];
  let index = 0;
  while (index < text.length) {
    const start = index;
    const comment = text.startsWith("--", index);
    const longStart = index + (comment ? 2 : 0);
    const long = text.slice(longStart).match(/^\[(=*)\[/);
    if (long) {
      const close = `]${long[1]}]`;
      const end = text.indexOf(close, longStart + long[0].length);
      index = end < 0 ? text.length : end + close.length;
      tokens.push({ kind: comment ? "comment" : "string", start, end: index,
        value: text.slice(longStart + long[0].length, end < 0 ? text.length : end) });
    } else if (comment) {
      const end = text.indexOf("\n", index);
      index = end < 0 ? text.length : end;
      tokens.push({ kind: "comment", start, end: index, value: text.slice(start, index) });
    } else if (text[index] === '"' || text[index] === "'") {
      const quote = text[index++];
      while (index < text.length) {
        if (text[index] === "\\") index += 2;
        else if (text[index++] === quote) break;
      }
      tokens.push({ kind: "string", start, end: index, value: text.slice(start + 1, index - 1) });
    } else if (/[A-Za-z_]/.test(text[index])) {
      index += 1;
      while (index < text.length && /[A-Za-z0-9_]/.test(text[index])) index += 1;
      tokens.push({ kind: "identifier", start, end: index, value: text.slice(start, index) });
    } else if (/\s/.test(text[index])) index += 1;
    else tokens.push({ kind: "punctuation", start, end: ++index, value: text[start] });
  }
  return tokens;
}

function stripMluaForScan(text) {
  const chunks = [];
  let cursor = 0;
  for (const token of scanMluaTokens(text)) {
    if (token.kind !== "string" && token.kind !== "comment") continue;
    chunks.push(text.slice(cursor, token.start), text.slice(token.start, token.end).replace(/[^\r\n]/g, " "));
    cursor = token.end;
  }
  chunks.push(text.slice(cursor));
  return chunks.join("");
}

function extractDependencies(text, className, classSet) {
  // Accept SOURCE, never the stripped representation. Typed properties/parameters/constructors
  // are compile-time dependencies too, regardless of a class's suffix.
  const deps = new Set();
  const add = name => { if (classSet.has(name) && name !== className) deps.add(name); };
  const tokens = scanMluaTokens(text).filter(t => t.kind !== "comment");
  const componentLookup = /^(?:GetComponent|AddComponent|GetChildComponentsByTypeName|GetFirstChildComponentByTypeName)$/;
  for (let i = 0; i < tokens.length; i += 1) {
    const token = tokens[i];
    if (token.kind !== "identifier") continue;
    if (token.value.startsWith("_")) add(token.value.slice(1));
    if (componentLookup.test(token.value) && tokens[i + 1]?.value === "(") {
      const argument = tokens[i + 2];
      if (argument?.kind === "string" && /^script\.[A-Za-z0-9_]+$/.test(argument.value)) add(argument.value.slice(7));
      if (argument?.kind === "identifier") add(argument.value);
    }
    if (tokens[i + 1]?.value === "(" || ["property", "extends", "method"].includes(tokens[i - 1]?.value)) add(token.value);
  }
  for (const block of collectMethodBlocks(stripMluaForScan(text))) {
    for (const parameter of parseParams(block.params)) {
      for (const name of parameter.type.match(/[A-Za-z_][A-Za-z0-9_]*/g) || []) add(name);
    }
  }
  return deps;
}

function extractSelfInjectionSupportEdges(strippedText, callerName, classSet) {
  const edges = new Set();
  for (const match of strippedText.matchAll(
    /_([A-Za-z0-9_]+(?:Support|Loader)Logic):([A-Za-z0-9_]+)\([^()]*?\bself\s*[,)]/g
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

const CATALOG_LOOKUP_PATTERN =
  /_[A-Za-z0-9_]*(?:Catalog|Repository|Policy|Rules)(?:Logic)?\s*:\s*(?:Get|Ensure)[A-Za-z0-9_]*\s*\(/;

// Splits an in-loop catalog lookup into "hoistable" and "loop-variant".
//
// The metric's whole premise is "this lookup repeats per iteration although its result does not
// change, so lift it out of the loop". A lookup whose ARGUMENTS derive from the loop variable
// cannot be lifted at all, so counting it as debt reports work that does not exist. Plan step 19
// (A-11 branch (2)) measured this: the top two files' lookups take arguments derived from the loop
// variable, which is why "hoist until 36" was judged unreachable.
//
// Taint set per loop: the loop control variables, plus any local declared inside the loop body
// whose initializer references an already-tainted name (transitive, so
// `for _, id in ipairs(...) do local p = run.parties[id] ... :GetInteger(p.grade)` is recognised).
// A lookup with a literal / constant argument stays hoistable and therefore stays debt - string
// literals are erased by stripMluaForScan, so those calls simply carry no tainted reference.
// Block tracking is token-based rather than "any line starting with end", because the previous
// shape mis-scoped in both directions: a nested `if ... end` popped the loop frame early, and a
// single-line `for ... do ... end` never popped at all, so every later line in the file counted as
// in-loop. Correcting the count means correcting the scope first.
function collectBlockEvents(line) {
  const events = [];
  const pattern = /(?<![A-Za-z0-9_])(function|elseif|if|for|while|do|end|repeat|until)(?![A-Za-z0-9_])/g;
  let match;
  while ((match = pattern.exec(line)) !== null) {
    const token = match[1];
    const index = match.index;
    if (token === "elseif" || token === "until") continue;
    if (token === "do") {
      events.push({ kind: "do", index });
      continue;
    }
    if (token === "for" || token === "while") {
      events.push({ kind: "loopHead", index });
      continue;
    }
    if (token === "if" || token === "function" || token === "repeat") {
      events.push({ kind: "open", loop: false, index });
      continue;
    }
    events.push({ kind: "close", index });
  }
  return events;
}

function loopVariablesOf(line) {
  const names = new Set();
  const generic = line.match(/\bfor\s+([A-Za-z0-9_,\s]+?)\s+in\b/);
  const numeric = line.match(/\bfor\s+([A-Za-z0-9_]+)\s*=/);
  const source = generic ? generic[1] : numeric ? numeric[1] : "";
  for (const raw of source.split(",")) {
    const name = raw.trim();
    if (name !== "" && name !== "_") names.add(name);
  }
  return names;
}

// Taint is loop-CARRIED, so a single top-to-bottom pass under-reports: in
// `while c ~= "" do local pool = :GetSkillIdsByGrade(c) ... c = :LowerGrade(c) end`
// the lookup is read before the reassignment that makes `c` variant. Passes share a per-loop taint
// set keyed by the loop's `do` position and only the last pass counts, so order inside the body
// stops mattering. Three passes cover transitive chains (`a = b` written above `b = <variant>`).
function countHotPathCatalogLookupsDetail(strippedText) {
  const lines = strippedText.split(/\r?\n/);
  const carried = new Map();
  let result = { total: 0, hoistable: 0, loopVariant: 0 };
  for (let pass = 0; pass < 3; pass += 1) {
    result = scanHotPathCatalogLookups(lines, carried);
  }
  return result;
}

function scanHotPathCatalogLookups(lines, carried) {
  let total = 0;
  let hoistable = 0;
  const stack = [];

  const isTainted = (text) =>
    stack.some(
      (frame) =>
        frame.loop &&
        [...frame.vars].some((name) => new RegExp(`(?<![A-Za-z0-9_])${name}(?![A-Za-z0-9_])`).test(text))
    );
  const inLoop = () => stack.some((frame) => frame.loop);
  // A for/while head stays pending until its `do`, so the loop body starts at `do` - possibly on a
  // later line when the head wraps. That also puts the iterator expression of
  // `for _, x in ipairs(_SomeCatalogLogic:GetRows()) do` OUTSIDE the body, which is correct: it is
  // evaluated once, so it was never per-iteration debt.
  let pendingLoopVars = null;

  // Reads the argument list of a call, continuing onto following lines until the parentheses
  // balance. A single-line read would miss `:GetPowerScore("SLOT_GRADE",\n definition.grade)` and
  // report a loop-variant lookup as hoistable.
  const argumentsFrom = (lineIndex, openIndex) => {
    let depth = 0;
    let text = "";
    for (let cursor = lineIndex; cursor < lines.length; cursor += 1) {
      const source = lines[cursor];
      const from = cursor === lineIndex ? openIndex : 0;
      for (let at = from; at < source.length; at += 1) {
        const char = source[at];
        if (char === "(") depth += 1;
        else if (char === ")") {
          depth -= 1;
          if (depth === 0) return text;
        }
        if (!(cursor === lineIndex && at === openIndex)) text += char;
      }
      text += "\n";
    }
    return text;
  };

  for (let lineIndex = 0; lineIndex < lines.length; lineIndex += 1) {
    const line = lines[lineIndex];
    const actions = collectBlockEvents(line).map((event) => ({ ...event, type: event.kind }));

    // Every lookup on the line, positioned so an iterator expression in a `for ... in` head
    // (evaluated once, not per iteration) is judged against the OUTER scope.
    const lookupPattern = new RegExp(CATALOG_LOOKUP_PATTERN.source, "g");
    let lookup;
    while ((lookup = lookupPattern.exec(line)) !== null) {
      actions.push({ type: "lookup", index: lookup.index, openIndex: line.indexOf("(", lookup.index), lineIndex });
    }

    // Any plain-identifier target assigned inside the loop body becomes loop-variant, whether it is
    // a fresh `local` or a carried variable rewritten each iteration (`current = pool[index]`,
    // `seed += 1`). Field targets (`party.displayName = ...`) do not taint their base.
    const assignment = line.match(/^\s*(?:local\s+)?([A-Za-z0-9_][A-Za-z0-9_,\s]*?)\s*(?:\+|-|\*|\/|\.\.)?=(?!=)\s*(.*)$/);
    if (assignment && !/[.\[\]:()]/.test(assignment[1])) {
      actions.push({ type: "declare", index: 0, names: assignment[1], value: assignment[2] });
    }

    actions.sort((left, right) => left.index - right.index || (left.type === "declare" ? -1 : 0));

    for (const action of actions) {
      if (action.type === "loopHead") {
        pendingLoopVars = loopVariablesOf(line);
      } else if (action.type === "do") {
        const key = `${lineIndex}:${action.index}`;
        if (!carried.has(key)) carried.set(key, new Set());
        const remembered = carried.get(key);
        for (const name of pendingLoopVars || []) remembered.add(name);
        stack.push({ loop: pendingLoopVars !== null, vars: remembered, key });
        pendingLoopVars = null;
      } else if (action.type === "open") {
        stack.push({ loop: false, vars: new Set() });
      } else if (action.type === "close") {
        stack.pop();
      } else if (action.type === "declare") {
        if (inLoop()) {
          const frame = [...stack].reverse().find((entry) => entry.loop);
          for (const raw of action.names.split(",")) {
            const name = raw.trim();
            if (name !== "" && name !== "_") frame.vars.add(name);
          }
        }
      } else if (action.type === "lookup") {
        if (!inLoop()) continue;
        total += 1;
        // Arguments only: the receiver `_SomeCatalogLogic` can never be loop-variant.
        if (!isTainted(argumentsFrom(action.lineIndex, action.openIndex))) hoistable += 1;
      }
    }
  }

  return { total, hoistable, loopVariant: total - hoistable };
}

// Gated metric = hoistable only. `countHotPathCatalogLookupsRaw` keeps the previous
// "every in-loop lookup" number so the correction stays visible instead of looking like progress.
function countHotPathCatalogLookups(strippedText) {
  return countHotPathCatalogLookupsDetail(strippedText).hoistable;
}

function countHotPathCatalogLookupsRaw(strippedText) {
  return countHotPathCatalogLookupsDetail(strippedText).total;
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
  countHotPathCatalogLookupsRaw,
  countHotPathCatalogLookupsDetail,
  countSilentValidationBails,
  extractPublishedTopics,
  extractSubscribedTopics,
  countUiEntities,
  readText: (filePath) => fs.readFileSync(filePath, "utf8"),
};
