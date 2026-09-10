"use strict";

// Log tier classifier (plan step 18 / A-10).
//
// The first slice of the log-guard work (session 5) guarded individual calls inside two files that
// already had a guard idiom, so total coverage did not move (32 / 441 files). The plan's correction
// (§2.2) replaced the goal "wrap 998 concatenating logs" with "assign every log call site an
// explicit tier", and required the assignment to be measured rather than judged by hand.
//
// Tiers (plan §2.2, inherited from the first plan's §5.1 definition):
//
//   ALWAYS      - must survive into a published build. log_error / log_warning, plus one-shot boot
//                 and contract-violation reporting. Never guarded.
//   HOTPATH     - reachable from OnUpdate or a timer callback, or inside a per-tick / per-cue /
//                 per-unit / per-node loop. A concatenation here pays its cost every frame, so it
//                 must sit behind a guard.
//   DIAGNOSTIC  - once per player-visible event (node arrival, command, settlement). Cheap, but it
//                 still gets an explicit guard so the tier is visible in the source instead of
//                 being re-derived by the next reader.
//
// Reachability is computed over the real call graph (self: and _Class: edges) instead of trusting
// method names, because the plan's earlier line-count table was mistaken for a frequency table
// (§10.19-(c)) and that is exactly the error a name-based heuristic would repeat.

const fs = require("node:fs");
const path = require("node:path");
const { stripMluaForScan, collectMethodBlocks } = require("./audit_mlua_extract.cjs");

const GUARD_PATTERN = /ShouldLogHotPath|ShouldLogServer|ShouldLogClient|IsPublishedPlay/;
const LOG_PATTERN = /\blog(_warning|_error)?\s*\(/;

function walk(dir, out = []) {
  if (!fs.existsSync(dir)) return out;
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const absolute = path.join(dir, entry.name);
    if (entry.isDirectory()) walk(absolute, out);
    else if (entry.isFile() && entry.name.endsWith(".mlua")) out.push(absolute);
  }
  return out;
}

// Fixture logs are result reports, not runtime diagnostics: the plan excludes them explicitly
// (§2.2-5) so that guarding them cannot be mistaken for coverage.
function isFixtureFile(relative) {
  if (/TestingFixtureRunnerLogic\.mlua$/.test(relative)) return true;
  return /FixtureLogic\.mlua$/.test(relative) || /[/\\]Fixture[/\\]/.test(relative);
}

function indentOf(line) {
  const match = line.match(/^[\t ]*/);
  return match ? match[0].length : 0;
}

function scanFile(absolute, root) {
  const relative = path.relative(root, absolute).split(path.sep).join("/");
  const text = fs.readFileSync(absolute, "utf8");
  const className = path.basename(absolute, ".mlua");
  const stripped = stripMluaForScan(text).split("\n");
  const originalLines = text.split(/\r?\n/);
  const blocks = collectMethodBlocks(text);
  const methods = new Map();

  for (const block of blocks) {
    const calls = new Set();
    const sites = [];
    const loopStack = [];
    const guardStack = [];
    let methodGuardedFrom = Number.MAX_SAFE_INTEGER;

    for (let index = block.bodyStart; index <= block.end; index += 1) {
      const line = stripped[index] === undefined ? "" : stripped[index];
      const trimmed = line.trim();
      const indent = indentOf(line);

      if (/^end\b/.test(trimmed) || /^else\b/.test(trimmed) || /^elseif\b/.test(trimmed)) {
        while (loopStack.length > 0 && loopStack[loopStack.length - 1] >= indent) loopStack.pop();
        while (guardStack.length > 0 && guardStack[guardStack.length - 1] >= indent) guardStack.pop();
      }

      for (const match of line.matchAll(/self:([A-Za-z0-9_]+)\s*\(/g)) calls.add(`${className}.${match[1]}`);
      for (const match of line.matchAll(/_([A-Za-z0-9_]+):([A-Za-z0-9_]+)\s*\(/g)) {
        calls.add(`${match[1]}.${match[2]}`);
      }

      // A whole-method guard: `if Environment:IsPublishedPlay() then return end` at the top.
      if (GUARD_PATTERN.test(line) && /\breturn\b/.test(line)) {
        methodGuardedFrom = Math.min(methodGuardedFrom, index);
      }

      if (LOG_PATTERN.test(line)) {
        const severityMatch = line.match(/\blog(_warning|_error)?\s*\(/);
        const severity = severityMatch && severityMatch[1] ? severityMatch[1].slice(1) : "log";
        const inlineGuard = GUARD_PATTERN.test(line) && /\bthen\b/.test(line);
        sites.push({
          line: index + 1,
          severity,
          concatenates: /\.\./.test(line.slice(line.indexOf("log"))),
          inLoop: loopStack.length > 0,
          guarded: inlineGuard || guardStack.length > 0 || index > methodGuardedFrom,
          source: (originalLines[index] || "").trim().slice(0, 160),
        });
      }

      if (/^(for|while)\b/.test(trimmed)) loopStack.push(indent);
      // A guard `if` only counts when the body follows on later lines; a single-line
      // `if guard then log(...) end` is already handled as an inline guard above.
      if (/^(if|elseif)\b/.test(trimmed) && GUARD_PATTERN.test(line) && !/\bend\s*$/.test(trimmed)) {
        guardStack.push(indent);
      }
    }

    methods.set(block.name, { name: block.name, calls, sites });
  }

  return {
    relative,
    className,
    methods,
    hasGuardIdiom: GUARD_PATTERN.test(stripped.join("\n")),
    timerCallbacks: [...stripMluaForScan(text).matchAll(/SetTimer(?:Repeat|Once)?\s*\(\s*self\.([A-Za-z0-9_]+)/g)]
      .map((match) => match[1]),
    isFixture: isFixtureFile(relative),
  };
}

function runLogTierAudit(root) {
  const files = walk(path.join(root, "RootDesk", "MyDesk"));
  const scanned = files.map((file) => scanFile(file, root));

  // Hot roots: OnUpdate plus every method handed to a timer. Propagation is transitive, so a
  // helper three calls below OnUpdate is still hot.
  const graph = new Map();
  const roots = [];
  for (const file of scanned) {
    for (const method of file.methods.values()) {
      graph.set(`${file.className}.${method.name}`, method.calls);
      if (method.name === "OnUpdate") roots.push(`${file.className}.${method.name}`);
    }
    for (const callback of file.timerCallbacks) roots.push(`${file.className}.${callback}`);
  }

  const hot = new Set();
  const queue = [...roots];
  while (queue.length > 0) {
    const key = queue.pop();
    if (hot.has(key)) continue;
    hot.add(key);
    const calls = graph.get(key);
    if (!calls) continue;
    for (const next of calls) if (!hot.has(next)) queue.push(next);
  }

  const sites = [];
  for (const file of scanned) {
    if (file.isFixture) continue;
    for (const method of file.methods.values()) {
      const reachable = hot.has(`${file.className}.${method.name}`);
      for (const site of method.sites) {
        let tier = "DIAGNOSTIC";
        if (site.severity !== "log") tier = "ALWAYS";
        else if (reachable || site.inLoop) tier = "HOTPATH";
        sites.push({
          file: file.relative,
          class: file.className,
          method: method.name,
          line: site.line,
          tier,
          severity: site.severity,
          concatenates: site.concatenates,
          inLoop: site.inLoop,
          hotReachable: reachable,
          guarded: site.guarded,
          source: site.source,
        });
      }
    }
  }

  const warnings = [];
  for (const site of sites) {
    if (site.tier !== "HOTPATH") continue;
    if (!site.concatenates || site.guarded) continue;
    warnings.push(`UNGUARDED_HOT_PATH_LOG:${site.file}:${site.line}:${site.method}`);
  }
  warnings.sort();

  const byTier = { ALWAYS: 0, HOTPATH: 0, DIAGNOSTIC: 0 };
  const unguardedByTier = { ALWAYS: 0, HOTPATH: 0, DIAGNOSTIC: 0 };
  for (const site of sites) {
    byTier[site.tier] += 1;
    if (!site.guarded) unguardedByTier[site.tier] += 1;
  }

  const guardIdiomFiles = scanned.filter((file) => !file.isFixture && file.hasGuardIdiom).length;
  const filesWithSites = new Set(sites.map((site) => site.file));

  return {
    metrics: {
      scannedFiles: scanned.length,
      fixtureFilesExcluded: scanned.filter((file) => file.isFixture).length,
      filesWithLogSites: filesWithSites.size,
      guardIdiomFiles,
      logSites: sites.length,
      byTier,
      unguardedByTier,
      concatenatingSites: sites.filter((site) => site.concatenates).length,
      unguardedConcatenatingHotPath: warnings.length,
    },
    warnings,
    sites,
  };
}

module.exports = { runLogTierAudit };
