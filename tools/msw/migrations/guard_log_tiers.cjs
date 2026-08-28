#!/usr/bin/env node
"use strict";

// Wraps unguarded `log(...)` statements in the server-side tier guard (plan step 18 / A-10).
//
// Done as a script rather than 52 hand edits for one reason recorded in the plan's §6.3: a
// hand replacement that lands in the middle of a multi-line expression passes every static gate
// and only shows up as "Play does not start", visible solely in maker_logs(kind="build") (§10.12-1).
// Here the statement end is found by balancing parentheses over comment/string-stripped text, so a
// log call spanning five lines is wrapped as one unit.
//
// Only `log(` is wrapped. `log_error` / `log_warning` are tier ALWAYS and must survive a published
// build, so they are never touched.
//
//   node tools/msw/migrations/guard_log_tiers.cjs --check   RootDesk/MyDesk/.../Foo.mlua
//   node tools/msw/migrations/guard_log_tiers.cjs --apply   RootDesk/MyDesk/.../Foo.mlua

const fs = require("node:fs");
const path = require("node:path");
const { stripMluaForScan } = require("../lib/audit_mlua_extract.cjs");

const ROOT = path.resolve(__dirname, "../../..");
const GUARD_OPEN = "if not Environment:IsPublishedPlay() then";
const GUARD_PATTERN = /ShouldLogHotPath|IsPublishedPlay/;

function detectNewline(text) {
  return text.includes("\r\n") ? "\r\n" : "\n";
}

function guardFile(absolute, apply) {
  const original = fs.readFileSync(absolute, "utf8");
  const newline = detectNewline(original);
  const lines = original.split(/\r?\n/);
  const stripped = stripMluaForScan(original).split("\n");
  const wrapped = [];

  // Walk bottom-up so earlier line indices stay valid while lines are inserted.
  for (let index = lines.length - 1; index >= 0; index -= 1) {
    const scan = stripped[index] || "";
    const match = scan.match(/^([\t ]*)log\s*\(/);
    if (!match) continue;
    if (GUARD_PATTERN.test(scan)) continue;

    const indent = match[1];
    // Find the line where this statement's parentheses balance.
    let depth = 0;
    let end = index;
    let closed = false;
    while (end < lines.length) {
      for (const char of stripped[end] || "") {
        if (char === "(") depth += 1;
        else if (char === ")") {
          depth -= 1;
          if (depth === 0) closed = true;
        }
      }
      if (closed) break;
      end += 1;
    }
    if (!closed) throw new Error(`unbalanced log statement at ${absolute}:${index + 1}`);

    // Skip when an enclosing guard already covers it: scan upward for an `if <guard> then` whose
    // indent is shallower and whose `end` is below this statement.
    let alreadyGuarded = false;
    for (let up = index - 1; up >= 0; up -= 1) {
      const line = stripped[up] || "";
      const trimmed = line.trim();
      if (trimmed === "") continue;
      const upIndent = (line.match(/^[\t ]*/) || [""])[0];
      if (upIndent.length >= indent.length) continue;
      if (/^(if|elseif)\b/.test(trimmed) && GUARD_PATTERN.test(line)) alreadyGuarded = true;
      break;
    }
    if (alreadyGuarded) continue;

    // Zero line growth on purpose. The guard opens on the statement's first line and closes on its
    // last, so wrapping cannot push a class over CLASS_LINE_BUDGET and register as a brand-new
    // gate failure -- the plan's baseline rule is "no newly induced failures" (§0.1), and a
    // tier annotation is not a reason to trip a size budget. Long lines are already the norm in
    // this codebase (2,279 lines over 120 columns), and there is no line-length gate.
    const body = lines.slice(index, end + 1);
    body[0] = `${indent}${GUARD_OPEN} ${body[0].slice(indent.length)}`;
    body[body.length - 1] = `${body[body.length - 1]} end`;
    lines.splice(index, end - index + 1, ...body);
    wrapped.push(index + 1);
  }

  const relative = path.relative(ROOT, absolute).split(path.sep).join("/");
  if (wrapped.length === 0) {
    console.log(`${relative}: nothing to wrap`);
    return 0;
  }
  console.log(`${relative}: ${apply ? "wrapped" : "would wrap"} ${wrapped.length} log statement(s) at lines ${wrapped.reverse().join(", ")}`);
  if (apply) {
    // Preserve the file's existing newline style and write without a BOM: a previous session broke
    // two LF files by rewriting them as CRLF (plan §9.6.2-b).
    fs.writeFileSync(absolute, lines.join(newline), { encoding: "utf8" });
  }
  return wrapped.length;
}

const apply = process.argv.includes("--apply");
const targets = process.argv.slice(2).filter((value) => !value.startsWith("--"));
if (targets.length === 0) {
  console.error("usage: guard_log_tiers.cjs [--check|--apply] <file.mlua> ...");
  process.exit(2);
}
let total = 0;
for (const target of targets) total += guardFile(path.resolve(ROOT, target), apply);
console.log(`total=${total} mode=${apply ? "apply" : "check"}`);
