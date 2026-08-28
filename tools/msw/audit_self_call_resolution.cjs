#!/usr/bin/env node
"use strict";
// Every `self:Name(...)` in a .mlua must resolve to a method/handler declared on that script or on
// one of its project-side ancestors. mlua does not reject an unresolved self-call at build time: the
// Build Console downgrades it to an `LIA-1115` Info, which currently sits among 600 of them, and the
// symptom only appears at runtime as `[LEA-2011] AttemptToCall ... is nil` on the branch that calls it.
//
// This exists because that failure shipped twice. Deleting the eight one-line pass-through shells from
// ExpeditionReplayCuePresenterLogic (plan step 9 / P1-2) left ApplyDeathCue and CompleteCombatReplay
// calling self:ClearHitPresentationTimer / self:ClearAllHitPresentationTimers, and every death cue
// raised LEA-2011 until a full replay walk-through in Play found it. A static check is the cheap half
// of that discovery.
//
// Engine-provided members inherited from Component / Logic are allowlisted below; anything else must
// be declared in the project, so a renamed or deleted method is a failure rather than a silent Info.
const fs = require("fs");
const path = require("path");

const ROOT = path.resolve(__dirname, "..", "..");
const SCAN_ROOT = path.join(ROOT, "RootDesk");

// Members the engine supplies on Component / Logic / Item bases. Keep this list narrow: a name added
// here stops being checked everywhere, which is the same blindness this script removes.
// Engine bases whose member surface is fully described by ENGINE_MEMBERS below. A script whose
// ancestor chain ends here is checked; one ending anywhere else is skipped (see the bail below).
const CLOSED_BASES = new Set(["Component", "Logic", "EventType"]);

const ENGINE_MEMBERS = new Set([
  "IsServer", "IsClient", "ConnectEvent", "DisconnectEvent", "SendEvent",
  "GetComponent", "AddComponent", "RemoveComponent", "Destroy", "Clone",
  "OnInitialize", "OnBeginPlay", "OnUpdate", "OnEndPlay", "OnDestroy",
  "OnMapEnter", "OnMapLeave", "OnSyncProperty", "ToString", "GetType"
]);

function listMluaFiles(dir, out) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      listMluaFiles(full, out);
    } else if (entry.isFile() && entry.name.endsWith(".mlua")) {
      out.push(full);
    }
  }
  return out;
}

function stripComments(text) {
  // Only line comments matter here: a self-call inside a comment must not be scanned, and mlua block
  // comments are rare enough in this project that treating them as code would only add false failures,
  // never hide one.
  return text.split(/\r?\n/).map((line) => line.replace(/--.*$/, "")).join("\n");
}

const scripts = new Map();
for (const file of listMluaFiles(SCAN_ROOT, [])) {
  const raw = fs.readFileSync(file, "utf8");
  const code = stripComments(raw);
  const header = /\bscript\s+(\w+)(?:\s+extends\s+(\w+))?/.exec(code);
  if (!header) continue;
  const declared = new Set();
  for (const match of code.matchAll(/^[ \t]*method\s+[\w.<>,\s[\]]+?\s+(\w+)\s*\(/gm)) {
    declared.add(match[1]);
  }
  for (const match of code.matchAll(/^[ \t]*handler\s+(\w+)\s*\(/gm)) {
    declared.add(match[1]);
  }
  const calls = new Map();
  const lines = code.split(/\r?\n/);
  for (let index = 0; index < lines.length; index += 1) {
    for (const match of lines[index].matchAll(/self:(\w+)\s*\(/g)) {
      if (!calls.has(match[1])) calls.set(match[1], index + 1);
    }
  }
  scripts.set(header[1], {
    name: header[1],
    parent: header[2] || "",
    relativePath: path.relative(ROOT, file).replace(/\\/g, "/"),
    declared,
    calls
  });
}

function resolves(script, member) {
  let current = script;
  const seen = new Set();
  while (current && !seen.has(current.name)) {
    if (current.declared.has(member)) return true;
    seen.add(current.name);
    current = scripts.get(current.parent);
  }
  return false;
}

const failures = [];
for (const script of scripts.values()) {
  for (const [member, line] of script.calls) {
    if (ENGINE_MEMBERS.has(member)) continue;
    if (resolves(script, member)) continue;
    // The ancestor chain must end in an engine base this script knows the surface of. Every project
    // script currently ends in Component / Logic / EventType, and those are covered by ENGINE_MEMBERS
    // above; an unrecognized terminal base means the member could legitimately live outside the
    // project, so skip rather than raise a failure nobody can act on.
    let current = script;
    let unknownBase = false;
    const seen = new Set();
    while (current && !seen.has(current.name)) {
      seen.add(current.name);
      if (current.parent !== "" && !scripts.has(current.parent)) {
        unknownBase = !CLOSED_BASES.has(current.parent);
        break;
      }
      current = scripts.get(current.parent);
    }
    if (unknownBase) continue;
    failures.push(`SELF_CALL_UNRESOLVED:${script.name}:${member}:${script.relativePath}:${line}`);
  }
}

const result = { ok: failures.length === 0, scripts: scripts.size, failures };
process.stdout.write(`${JSON.stringify(result, null, 2)}\n`);
process.exit(result.ok ? 0 : 1);
