"use strict";

// Host-only release gate. This process never invokes Maker, HTTP or native storage.
const fs = require("node:fs");
const path = require("node:path");
const os = require("node:os");
const crypto = require("node:crypto");
const { execFileSync, spawnSync } = require("node:child_process");
const { collectMethodBlocks } = require("./lib/audit_mlua_extract.cjs");
const runner = require("./tests/run_architecture_review.cjs");
const ROOT = path.resolve(__dirname, "../..");
const FIXTURES = "tools/msw/fixtures/resilience";
const STAGES = ["prewrite", "native_pending", "partial_ack", "committed_postprocess", "response"];
const REQUIRED_CASES = ["B_NORMAL_CORPUS", "B_NEW_ACCOUNT_FULL", "B_ROLLBACK_LEGACY", "B_ROLLBACK_BUNDLE", "B_NORMAL_CREDIT_ZERO",
  "C_MAKER_NATIVE_GUARD", "C_ALL_HANDLER_PHASES", "C_CLIENT_WAIT_ALL", "C_REPLY_LOST_DELAY", "C_USER_LEAVE_PENDING",
  "C_SAME_DOMAIN_DIRTY", "C_BATCH_PARTIAL_GENERATION", "C_LATE_AFTER_NEW_GENERATION", "C_PAID_DUPLICATE",
  "C_MARKET_CONTINUATION", "C_MAIL_CONTINUATION", "C_REPORT_TRANSPORT", "C_REPORT_DELIVERY", "C_FLAG_CROSS",
  "C_CATALOG_INVALID", "C_SHARED_MAIL_INBOX", "C_NEW_ACCOUNT_REJECT_PARTIAL", "INCIDENT_6916_SINGLE_GRANT", "INCIDENT_6916_RESPONSE_2S"];
const sha = value => crypto.createHash("sha256").update(value).digest("hex");
const normal = value => value.replace(/\r\n/g, "\n");
function readJson(root, file) { return JSON.parse(fs.readFileSync(path.join(root, file), "utf8").replace(/^\uFEFF/, "")); }
function walk(root, relative, extension) {
  const found = [];
  function visit(dir) {
    for (const item of fs.readdirSync(path.join(root, dir), { withFileTypes: true })) {
      const file = dir + "/" + item.name;
      if (item.isDirectory()) visit(file);
      else if (item.isFile() && file.endsWith(extension)) found.push(file);
    }
  }
  visit(relative); return found.sort();
}
function safeRelative(file) {
  return typeof file === "string" && !path.isAbsolute(file) && !file.includes("\\") && !file.split("/").includes("..");
}
const PRODUCT_PATHS = ["RootDesk", "Global", "map", "ui", "NativeScripts", "Environment"];
function productFiles(root) {
  return git(root, ["ls-files", "--cached", "--others", "--exclude-standard", "--", ...PRODUCT_PATHS])
    .split(/\r?\n/).filter(Boolean).filter(file => fs.existsSync(path.join(root,file))).sort();
}
function sourceFingerprint(root) {
  const hash = crypto.createHash("sha256");
  for (const file of productFiles(root)) hash.update(file + "\0").update(fs.readFileSync(path.join(root,file))).update("\0");
  return hash.digest("hex");
}
function productIsClean(root) {
  return !git(root,["status","--porcelain","--untracked-files=all","--",...PRODUCT_PATHS]).trim();
}

function parseCsv(raw) {
  // RFC4180 quoted commas, CRLF, embedded newlines and doubled quotes.
  const rows = []; let row = [], value = "", quoted = false;
  raw = raw.replace(/^\uFEFF/, "");
  for (let i = 0; i < raw.length; i++) {
    const ch = raw[i];
    if (quoted) {
      if (ch === '"' && raw[i + 1] === '"') { value += '"'; i++; }
      else if (ch === '"') quoted = false;
      else value += ch;
    } else if (ch === '"' && value === "") quoted = true;
    else if (ch === ",") { row.push(value); value = ""; }
    else if (ch === "\n" || ch === "\r") {
      if (ch === "\r" && raw[i + 1] === "\n") i++;
      row.push(value); if (row.some(cell => cell !== "")) rows.push(row); row = []; value = "";
    } else value += ch;
  }
  if (quoted) throw new Error("CSV_UNCLOSED_QUOTE");
  if (value !== "" || row.length) { row.push(value); rows.push(row); }
  if (!rows.length) return { headers: [], rows: [] };
  const headers = rows.shift();
  if (new Set(headers).size !== headers.length) throw new Error("CSV_DUPLICATE_HEADER");
  return { headers, rows: rows.map((cells, index) => {
    if (cells.length !== headers.length) throw new Error("CSV_COLUMN_COUNT:" + (index + 2));
    return Object.fromEntries(headers.map((key, i) => [key, cells[i]]));
  }) };
}
function catalogRisks(file, beforeRaw, afterRaw, primaryKey = null) {
  if (beforeRaw === afterRaw) return [];
  const risks = [], before = parseCsv(beforeRaw), after = parseCsv(afterRaw);
  const ids = primaryKey ? primaryKey.split(",").map(value => value.trim()) : [before.headers.find(key => /^(?:.*Id|.*Key|key|id)$/i.test(key)) || before.headers[0]];
  if (ids.some(id => !id || !after.headers.includes(id))) return [{ code: "CATALOG_KEY_REMOVED", file, column: ids.join(",") }];
  const oldRows = new Map(), newRows = new Map();
  for (const [rows, into] of [[before.rows, oldRows], [after.rows, newRows]]) {
    for (const row of rows) {
      const key = ids.length === 1 ? row[ids[0]] : JSON.stringify(ids.map(id => row[id]));
      if (into.has(key)) risks.push({ code: "CATALOG_DUPLICATE_ID", file, id: key });
      into.set(key, row);
    }
  }
  const isAlias = /(?:CodecAlias|AliasData)/i.test(file);
  if (isAlias) risks.push({ code: "PERSISTED_ALIAS_DICTIONARY_CHANGED", file });
  for (const [key, old] of oldRows) {
    const next = newRows.get(key);
    if (!next) { risks.push({ code: "CATALOG_ID_REMOVED", file, id: key }); continue; }
    for (const field of before.headers) {
      if (!(field in next)) { risks.push({ code: "CATALOG_COLUMN_REMOVED", file, column: field }); continue; }
      if (/schemaVersion/i.test(field) && +next[field] > +old[field]) risks.push({ code: "SCHEMA_INCREASE_REQUIRES_MIGRATOR", file, id: key, column: field, before: old[field], after: next[field] });
      if (/(?:max(?:imum)?|limit|capacity)/i.test(field) && old[field].trim() !== "" && next[field].trim() !== "" && Number.isFinite(+old[field]) && Number.isFinite(+next[field]) && +next[field] < +old[field]) {
        risks.push({ code: "CATALOG_LIMIT_REDUCED", file, id: key, column: field, before: old[field], after: next[field] });
      }
      // Rule tables often encode a limit in the row ID rather than a column name.
      if (/(?:MAX|LIMIT|CAPACITY)/i.test(key) && /^(?:numberValue|integerValue|value)$/i.test(field) && next[field].trim() !== "" && Number.isFinite(+next[field]) && +next[field] < +old[field]) {
        risks.push({ code: "CATALOG_RULE_LIMIT_REDUCED", file, id: key, column: field, before: old[field], after: next[field] });
      }
    }
  }
  return [...new Map(risks.map(risk => [JSON.stringify(risk), risk])).values()];
}
function scanEntries(root) {
  const entries = [];
  for (const file of walk(root, "RootDesk/MyDesk", ".mlua")) {
    const source = normal(fs.readFileSync(path.join(root, file), "utf8"));
    const lines = source.split("\n");
    for (const block of collectMethodBlocks(source)) {
      let start = block.declarationLine - 2;
      while (start >= 0 && (lines[start].trim().startsWith("@") || !lines[start].trim())) start--;
      const annotations = lines.slice(start + 1, block.declarationLine - 1).join("\n");
      const body = lines.slice(block.declarationLine - 1, block.end + 1).join("\n");
      const space = annotations.match(/@ExecSpace\("(\w+)"\)/)?.[1] || "Unspecified";
      const kinds = [];
      if (space === "Server") kinds.push("rpc");
      if (/:RunRequest\s*\(/.test(body)) kinds.push("rpc_application");
      if (!["ClientOnly", "Client", "Multicast"].includes(space) && /_TimerService\s*:\s*SetTimer(?:Once|Repeat)?\s*\(/.test(body)) kinds.push("timer_registration");
      if (/Purchase|WorldShop|UserLeave/.test(annotations + " " + block.name) && /handler\s|Callback|OnPurchase|HandlePurchase/.test(body + annotations)) kinds.push("native_callback");
      if (/_PersistenceUnitOfWorkLogic\s*:\s*Commit\s*\(|:Save(?:DomainsAtomicAndWait|AtomicKeysAndWait|DirtySerialized|AllAndWait)\s*\(|:Write(?:AtomicKeysAndWait|DirtyBatchAndWait)\s*\(/.test(body)) kinds.push("business_write");
      if (!kinds.length) continue;
      const reasons = [...new Set([...body.matchAll(/\breason\s*=\s*["']([^"']+)["']|:RunAccountOperation\(\s*["']([^"']+)["']/g)].map(m => m[1] || m[2]))];
      entries.push({ id: file + "#" + block.name, entryKind: kinds, handlerFile: file, handlerMethod: block.name,
        requestKind: kinds.includes("rpc") || kinds.includes("rpc_application") ? "USER_MUTATION_OR_QUERY" : "DIRECT_CALLBACK_OR_WRITE",
        reason: reasons, sourceEvidence: { file, line: block.declarationLine, methodSha256: sha(body), execSpace: space } });
    }
  }
  return entries;
}
function checkCoverage(root, manifest, scenarios) {
  const issues = [], current = new Map(scanEntries(root).map(row => [row.id, row]));
  const seen = new Set();
  for (const row of manifest.entries || []) {
    if (seen.has(row.id)) issues.push({ code: "HANDLER_DUPLICATE", id: row.id });
    seen.add(row.id);
    const source = current.get(row.id);
    if (!source) { issues.push({ code: "HANDLER_REMOVED_OR_NOT_DISCOVERED", id: row.id }); continue; }
    if (row.sourceEvidence?.methodSha256 !== source.sourceEvidence.methodSha256) issues.push({ code: "HANDLER_EVIDENCE_STALE", id: row.id });
    for (const field of ["participants", "physicalKeyPolicy", "storageMode", "receiptPolicy", "stageCases", "flagCases", "rollbackCases", "creditCase", "testIds"]) {
      if (row[field] == null || row[field] === "UNREVIEWED") issues.push({ code: "HANDLER_POLICY_MISSING", id: row.id, field });
    }
    const hasBoundEvidence = id => {
      const evidence = typeof id === "string" ? scenarios.get(id) : null;
      return Boolean(evidence?.test?.file && evidence.coverage?.handlers?.includes(row.id));
    };
    for (const field of ["flagCases", "rollbackCases", "creditCase"]) {
      const value = row[field];
      if (value == null || value === "UNREVIEWED") continue; // Already reported above.
      if (value.notApplicable === true) {
        if (typeof value.reason !== "string" || !value.reason.trim() || !value.evidenceCase) {
          issues.push({ code: "UNPROVEN_POLICY_NOT_APPLICABLE", id: row.id, field });
        } else if (!hasBoundEvidence(value.evidenceCase)) {
          issues.push({ code: "HANDLER_POLICY_CASE_INVALID", id: row.id, field, caseId: value.evidenceCase });
        }
        continue;
      }
      const ids = field === "creditCase" && typeof value === "string" && value.trim() ? [value]
        : field !== "creditCase" && Array.isArray(value) ? value : [];
      if (!ids.length) { issues.push({ code: "HANDLER_POLICY_MISSING", id: row.id, field }); continue; }
      for (const id of ids) if (!hasBoundEvidence(id)) {
        issues.push({ code: "HANDLER_POLICY_CASE_INVALID", id: row.id, field, caseId: id });
      }
    }
    for (const phase of STAGES) {
      const entry = row.stageCases?.[phase];
      if (!entry) { issues.push({ code: "HANDLER_PHASE_UNMAPPED", id: row.id, phase }); continue; }
      if (entry.notApplicable) {
        // N/A itself must be backed by an executable source/side-effect assertion.
        if (!entry.reason || !hasBoundEvidence(entry.evidenceCase)) issues.push({ code: "UNPROVEN_NOT_APPLICABLE", id: row.id, phase });
      } else if (!Array.isArray(entry.caseIds) || !entry.caseIds.length || entry.caseIds.some(id => !scenarios.has(id))) issues.push({ code: "HANDLER_PHASE_CASE_MISSING", id: row.id, phase });
      else for (const id of entry.caseIds) {
        const coverage = scenarios.get(id)?.coverage;
        if (!coverage?.handlers?.includes(row.id) || !coverage?.phases?.includes(phase)) issues.push({ code: "HANDLER_CASE_COVERAGE_MISMATCH", id: row.id, phase, caseId: id });
      }
    }
    for (const id of row.testIds || []) if (!scenarios.has(id)) issues.push({ code: "HANDLER_UNKNOWN_CASE", id: row.id, caseId: id });
    if (!row.testIds?.length) issues.push({ code: "HANDLER_TESTS_MISSING", id: row.id });
  }
  for (const [id] of current) if (!seen.has(id)) issues.push({ code: "NEW_HANDLER_UNMAPPED", id });
  return { discovered: current.size, registered: seen.size, issues };
}
function checkRows(manifest, scenarios, root = null) {
  const issues = [], seen = new Set();
  for (const row of manifest.rows || []) {
    if (!Number.isInteger(row.row) || row.row < 1 || row.row > 77 || seen.has(row.row)) issues.push({ code: "CLASSIFICATION_ROW_INVALID", row: row.row });
    seen.add(row.row);
    if (!row.fixture || !row.sourceEvidence || !row.caseIds?.length) issues.push({ code: "CLASSIFICATION_CASE_NOT_IMPLEMENTED", row: row.row });
    for (const id of row.caseIds || []) {
      if (!scenarios.has(id)) issues.push({ code: "CLASSIFICATION_UNKNOWN_CASE", row: row.row, caseId: id });
      else if (!scenarios.get(id).coverage?.loadFailureRows?.includes(row.row)) issues.push({ code: "CLASSIFICATION_COVERAGE_MISMATCH", row: row.row, caseId: id });
    }
    if (row.fixture && root && (!safeRelative(row.fixture.file) || !fs.existsSync(path.join(root, row.fixture.file)))) issues.push({ code: "CLASSIFICATION_FIXTURE_MISSING", row: row.row });
  }
  for (let row = 1; row <= 77; row++) if (!seen.has(row)) issues.push({ code: "CLASSIFICATION_ROW_MISSING", row });
  return { registered: seen.size, issues };
}
function git(root, args) { return execFileSync("git", args, { cwd: root, encoding: "utf8", windowsHide: true, stdio: ["ignore", "pipe", "pipe"], maxBuffer: 32 * 1024 * 1024 }); }
function revision(root, ref) {
  if (typeof ref !== "string" || !/^[A-Za-z0-9][A-Za-z0-9_./-]*$/.test(ref)) throw new Error("INVALID_LIVE_BASE");
  return git(root, ["rev-parse", "--verify", ref + "^{commit}"]).trim();
}
function diffRisks(root, base) {
  const risks = [];
  const manifestFile = "RootDesk/MyDesk/Data/Catalogs/DataSetManifestData.csv";
  const catalogKeys = new Map(parseCsv(git(root, ["show", base + ":" + manifestFile])).rows.map(row => [row.dataSetName, row.primaryKey]));
  const files = git(root, ["diff", "--name-only", base, "--", "RootDesk/MyDesk"]).trim().split(/\r?\n/).filter(Boolean);
  for (const file of files) {
    if (!file.endsWith(".csv") && !file.endsWith(".mlua")) continue;
    let before = "";
    try { before = git(root, ["show", base + ":" + file]); } catch { continue; }
    const after = fs.existsSync(path.join(root, file)) ? fs.readFileSync(path.join(root, file), "utf8") : "";
    if (file.endsWith(".csv")) {
      try { risks.push(...catalogRisks(file, before, after, catalogKeys.get(path.basename(file, ".csv")))); } catch (error) { risks.push({ code: "CATALOG_PARSE_FAILED", file, message: error.message }); }
    }
    if (file.endsWith(".mlua")) {
      // Explicitly flag new literal schema versions. A declaration alone is not migration evidence.
      const values = raw => new Set([...raw.matchAll(/\bschemaVersion\s*=\s*(\d+)/g)].map(m => Number(m[1])));
      const old = values(before), next = values(after);
      for (const value of next) if (!old.has(value) && value > Math.max(0, ...old)) risks.push({ code: "SOURCE_SCHEMA_INCREASE_REQUIRES_REVIEW", file, version: value });
    }
  }
  return risks;
}
function parseArgs(args) {
  const out = { execute: true }; const seen = new Set();
  for (let i = 0; i < args.length; i++) {
    const flag = args[i]; if (seen.has(flag)) throw new Error("Duplicate argument: " + flag); seen.add(flag);
    if (flag === "--help") out.help = true;
    else if (flag === "--scan-only") out.execute = false;
    else {
      const key = { "--live-base": "base", "--summary": "summary", "--snapshot": "snapshot", "--state": "state",
        "--scope": "scope", "--evidence": "evidence", "--runtime-evidence": "runtimeEvidence", "--deadline-utc": "deadlineUtc" }[flag];
      if (!key || !args[i + 1] || args[i + 1].startsWith("--")) throw new Error("Invalid argument: " + flag);
      out[key] = args[++i];
    }
  }
  if (!out.help && !out.base) throw new Error("--live-base is required (currently live-20261020 / 24652947a)");
  if (out.scope && !["six", "extended"].includes(out.scope)) throw new Error("Invalid release scope");
  if (out.deadlineUtc && !Number.isFinite(Date.parse(out.deadlineUtc))) throw new Error("Invalid deadline UTC");
  return out;
}
function applySupplementalCases(definitions, results, issues) {
  const byId = new Map(results.map(row => [row.id, row]));
  for (const entry of definitions) {
    if (!entry.supplementalCasePrefixes) continue;
    const target = byId.get(entry.id);
    for (const prefix of entry.supplementalCasePrefixes) {
      const required = results.filter(row => row.id !== entry.id && row.id.startsWith(prefix));
      if (!required.length) {
        issues.push({ code: "SUPPLEMENTAL_CASE_GROUP_MISSING", id: entry.id, prefix });
        target.status = "FAIL"; target.reason = "SUPPLEMENTAL_CASE_GROUP_MISSING";
        continue;
      }
      const missing = required.filter(row => row.status !== "PASS");
      if (!missing.length) continue;
      target.supplementalFailures = [...(target.supplementalFailures || []), ...missing.map(row => row.id)];
      if (target.status === "PASS") {
        target.status = missing.some(row => row.status === "FAIL") ? "FAIL" : "NOT_RUN";
        target.reason = "SUPPLEMENTAL_CASES_NOT_PASS";
      }
    }
  }
}

function checkGeneratedArtifacts(root, spawn = spawnSync) {
  return ["tools/msw/build_resilience_source_map.cjs", "tools/msw/check_catalog_inputs.cjs"].map(file => {
    try {
      const result = spawn(process.execPath, [file, "--check"], { cwd: root, encoding: "utf8", windowsHide: true, timeout: 120000 });
      return { file, command: [process.execPath, file, "--check"], status: result.status === 0 && !result.error ? "PASS" : "FAIL",
        exitCode: result.status, output: String(result.stdout || "") + String(result.stderr || ""), error: result.error?.message || null };
    } catch (error) { return { file, status: "FAIL", error: error.message }; }
  });
}

function verifiedArtifacts(artifacts) {
  if (!Array.isArray(artifacts) || artifacts.length === 0) return false;
  return artifacts.every(item => {
    try { return path.isAbsolute(item.path) && /^[a-f0-9]{64}$/.test(item.sha256) && sha(fs.readFileSync(item.path)) === item.sha256; }
    catch (_) { return false; }
  });
}
function verifiedUnittestOutput(output, expectedCount) {
  const runs = [...output.matchAll(/Ran (\d+) tests? in /g)];
  return runs.length === 1 && Number(runs[0][1]) === expectedCount && expectedCount > 0 && /^OK\s*$/m.test(output)
    && !/^FAILED\b|^ERROR:|^FAIL:|\bskipped=[1-9]|expected failures=[1-9]|unexpected successes=[1-9]/m.test(output);
}
function verifySavedExecution(root, test, check, context) {
  // Only explicit current-candidate evidence imports are reusable. Runner cache is never source evidence.
  if (!context || !context.productClean || !check || check.status !== "PASS" || check.exitCode !== 0 || check.skippedCases !== 0 || !(check.executedCases > 0)) return false;
  if (check.liveBase !== context.base || !check.sourceHead || (check.sourceSha256 && check.sourceSha256 !== context.sourceSha256)) return false;
  if (check.test?.file !== test.file || (check.test.method && check.test.method !== test.method)) return false;
  try {
    const observedHead=revision(root,check.sourceHead);
    // Documentation/tool commits may follow a run. Product inputs and the executing test must still be identical.
    git(root,["merge-base","--is-ancestor",context.base,observedHead]);
    if (git(root,["diff","--name-only",observedHead,"--",...PRODUCT_PATHS,test.file,"tools/msw/lib","tools/msw/probes"]).trim()) return false;
    if (check.candidate && revision(root,check.candidate) !== observedHead) return false;
    if (check.testSha256 !== sha(fs.readFileSync(path.join(root, test.file))) || !verifiedArtifacts(check.logs)) return false;
    const output = check.logs.map(log => fs.readFileSync(log.path,"utf8")).join("\n");
    if (!verifiedUnittestOutput(output,check.runExecutedCases || check.executedCases)) return false;
    if (check.test.method && check.runExecutedCases > check.executedCases) {
      const [type,method] = check.test.method.split(".");
      if (!output.split(/\r?\n/).some(line => line.startsWith(method + " (") && line.includes(type + ".") && /\.\.\. ok$/.test(line))) return false;
    }
    return true;
  } catch (_) { return false; }
}
function runtimeEnvelopeMatches(runtime, context) {
  return !!runtime && context.productClean && runtime.environment === "MAKER" && runtime.candidate === context.candidate
    && runtime.liveBase === context.base && runtime.sourceSha256 === context.sourceSha256;
}
function makerFlowStatus(runtime, context) {
  if (!runtimeEnvelopeMatches(runtime,context)) return "NOT_RUN";
  const build=runtime.build, flows=runtime.flows || {};
  if (!verifiedArtifacts(build?.evidence)) return "NOT_RUN";
  if (build.errorCount > 0) return "FAIL";
  if (build.errorCount !== 0) return "NOT_RUN";
  for (const name of ["LOGIN","DISPATCH","SETTLEMENT","SHOP","MARKET"]) {
    if (!verifiedArtifacts(flows[name]?.evidence)) return "NOT_RUN";
    if (flows[name].status === "FAIL") return "FAIL";
    if (flows[name].status !== "PASS") return "NOT_RUN";
  }
  return "PASS";
}
function makerRollbackStatus(runtime, context) {
  if (!runtimeEnvelopeMatches(runtime,context) || runtime.rollback?.base !== context.base || !verifiedArtifacts(runtime.rollback?.evidence)) return "NOT_RUN";
  return runtime.rollback.status === "PASS" ? "PASS" : runtime.rollback.status === "FAIL" ? "FAIL" : "NOT_RUN";
}
function matchedCreditStatus(runtime, context) {
  if (!runtimeEnvelopeMatches(runtime,context)) return "NOT_RUN";
  const cost=runtime.credits, before=cost?.before, after=cost?.after;
  const matched=cost?.measurementKind === "NATIVE_CREDIT_TOTALS" && cost?.scenario && before?.scenario === cost.scenario && after?.scenario === cost.scenario
    && before?.base === context.base && after?.candidate === context.candidate
    && /^[a-f0-9]{64}$/.test(before?.workloadSha256 || "") && before.workloadSha256 === after?.workloadSha256
    && before?.durationSeconds === after?.durationSeconds && verifiedArtifacts(before?.evidence) && verifiedArtifacts(after?.evidence)
    && [before,after].every(v=>Number.isFinite(v.durationSeconds) && v.durationSeconds > 0 && Number.isFinite(v.getCredits) && v.getCredits >= 0 && Number.isFinite(v.setCredits) && v.setCredits >= 0);
  if (!matched) return "NOT_RUN";
  return after.getCredits < before.getCredits && after.setCredits < before.setCredits ? "PASS" : "FAIL";
}
function validSixContract(definitions) {
  const ids=["DATA_PRESERVATION","ECONOMIC_ONCE","LIVE_INCIDENTS","FAILURE_CONTAINMENT","MAKER_CORE_FLOW","MATCHED_CREDITS"];
  return definitions?.expectedServerRpcCount === 183 && definitions.criteria?.length === 6
    && definitions.criteria.every((criterion,i)=>criterion.id === ids[i] && Array.isArray(criterion.tests)
      && (i < 4 ? criterion.tests.length > 0 : criterion.tests.length === 0));
}

function runSixCriteria(options, root, dependencies = {}) {
  // User-directed release contract: six outcomes and actual Server RPCs only. Internal callbacks/UI audits are deferred.
  const base = revision(root, options.base), candidate = git(root, ["rev-parse", "HEAD"]).trim();
  const sourceAtStart = sourceFingerprint(root), started = Date.now();
  const deadline = options.deadlineUtc ? Date.parse(options.deadlineUtc) : started + 3600000;
  const definitions = readJson(root, FIXTURES + "/scenarios.json").sixCriteriaRelease;
  if (!validSixContract(definitions)) throw new Error("SIX_CRITERIA_CONTRACT_MISSING");
  const inventory = scanEntries(root).filter(row => row.sourceEvidence.execSpace === "Server");
  const inventoryIssues = inventory.length === definitions.expectedServerRpcCount ? [] : [{code:"SERVER_RPC_INVENTORY_CHANGED",expected:definitions.expectedServerRpcCount,actual:inventory.length}];
  const imported = options.evidence ? JSON.parse(fs.readFileSync(options.evidence, "utf8")) : {checks:[]};
  const runtime = options.runtimeEvidence ? JSON.parse(fs.readFileSync(options.runtimeEvidence, "utf8")) : null;
  const context = {candidate,base,sourceSha256:sourceAtStart,productClean:productIsClean(root)};
  if (!context.productClean) inventoryIssues.push({code:"PRODUCT_TREE_DIRTY"});
  const registered = new Map(readJson(root, "tools/msw/tests/test_catalog.json").tests.map(t => [t.file,t]));
  const executed = new Map(), criteria = [], env = {...process.env,PYTHONDONTWRITEBYTECODE:"1",PYTHONUTF8:"1",DE_RESILIENCE_LIVE_BASE:base};
  if (options.snapshot) env.DE_RELEASED_SNAPSHOT = path.resolve(options.snapshot);
  const boundedSpawn = (command, argv, settings) => {
    const remaining = deadline - Date.now();
    if (remaining <= 0) return {status:null,error:new Error("STAGE_TIME_LIMIT")};
    return (dependencies.spawn || spawnSync)(command, argv, {...settings,timeout:Math.min(settings?.timeout || remaining, remaining)});
  };
  for (const criterion of definitions.criteria) {
    const checks = [];
    for (const test of criterion.tests || []) {
      const key = test.file + "::" + (test.method || "");
      if (!executed.has(key)) {
        let result;
        if (!safeRelative(test.file) || !registered.has(test.file)) result = {status:"FAIL",reason:"TEST_NOT_REGISTERED"};
        else {
          const saved = (imported.checks || []).find(c => verifySavedExecution(root,test,c,context));
          if (saved) result = {status:"PASS",origin:"VERIFIED_SAVED_EXECUTION",sourceHead:saved.sourceHead,executedCases:saved.executedCases,logs:saved.logs,limitations:saved.limitations || []};
          else if (!options.execute || Date.now() >= deadline) result = {status:"NOT_RUN",reason:Date.now() >= deadline ? "STAGE_TIME_LIMIT" : "EXECUTION_DISABLED"};
          else {
            try {
              const output = [];
              const run = runner.runSelected({test:registered.get(test.file),options:{caseName:test.method || null,state:null},rootDir:root,env,spawn:boundedSpawn,emit:text=>output.push(text)});
              const text = output.join("\n");
              const pass = run.status === "PASS_NEW" && run.exitCode === 0 && (run.skippedCases || 0) === 0 && verifiedUnittestOutput(text,run.executedCases);
              result = {status:pass?"PASS":"FAIL",origin:run.status,executedCases:run.executedCases,exitCode:run.exitCode,elapsedMs:run.elapsedMs,output:text.slice(-24000)};
            } catch(error) { result = {status:"FAIL",reason:error.message}; }
          }
        }
        executed.set(key,result);
      }
      checks.push({test,...executed.get(key)});
    }
    let status = checks.some(c=>c.status === "FAIL") ? "FAIL" : checks.some(c=>c.status !== "PASS") ? "NOT_RUN" : "PASS";
    if (criterion.id === "MAKER_CORE_FLOW") status = makerFlowStatus(runtime,context);
    if (criterion.id === "MATCHED_CREDITS") status = matchedCreditStatus(runtime,context);
    criteria.push({id:criterion.id,requirement:criterion.requirement,status,checks,
      ...(criterion.id === "DATA_PRESERVATION" ? {hostStatus:status,makerRollback:makerRollbackStatus(runtime,context)} : {})});
  }
  const sourceAtEnd = sourceFingerprint(root);
  if (!productIsClean(root) || git(root,["rev-parse","HEAD"]).trim() !== candidate) inventoryIssues.push({code:"CANDIDATE_CHANGED_DURING_GATE"});
  if (sourceAtEnd !== sourceAtStart) inventoryIssues.push({code:"PRODUCT_SOURCE_CHANGED_DURING_GATE"});
  const ok = !inventoryIssues.length && criteria.every(c=>c.status === "PASS" && (!c.makerRollback || c.makerRollback === "PASS"));
  const summary = {schemaVersion:1,gate:"LIVE_SIX_CRITERIA",candidate,liveBase:base,sourceSha256:sourceAtStart,sourceAtEndSha256:sourceAtEnd,
    startedUtc:new Date(started).toISOString(),finishedUtc:new Date().toISOString(),deadlineUtc:new Date(deadline).toISOString(),ok,
    status:ok?"PASS":criteria.some(c=>c.status === "FAIL" || c.makerRollback === "FAIL") || inventoryIssues.length?"FAIL":"PENDING_RUNTIME_OR_UNEXECUTED",
    deploymentAuthorized:false,serverRpcCount:inventory.length,serverRpcInventory:inventory,inventoryIssues,
    inventoryMeaning:"Actual Server RPC inventory only; registration does not claim per-RPC execution or economic phase coverage.",
    criteria,hostChecks:executed.size,hostPass:[...executed.values()].filter(v=>v.status === "PASS").length,
    deferred:"Internal callback/UI evidence matrices, full shadow wiring, noncritical UI faults and playbook expansion are not release blockers under the latest user contract."};
  const target = path.resolve(options.summary || path.join(os.tmpdir(),"de-live-six-"+Date.now()+".json"));
  fs.mkdirSync(path.dirname(target),{recursive:true});fs.writeFileSync(target,JSON.stringify(summary,null,2)+"\n");
  console.log(JSON.stringify({status:summary.status,ok,serverRpcCount:inventory.length,hostChecks:summary.hostChecks,hostPass:summary.hostPass,
    criteria:criteria.map(({id,status,hostStatus,makerRollback})=>({id,status,...(hostStatus?{hostStatus,makerRollback}:{})})),summary:target},null,2));
  return summary;
}

function main(args, dependencies = {}) {
  const options = parseArgs(args);
  if (options.help) { console.log("node tools/msw/live_resilience_gate.cjs --live-base live-20261020 [--scope six|extended] [--evidence TEMP/host.json] [--runtime-evidence TEMP/maker.json] [--deadline-utc ISO_UTC] [--summary TEMP/report.json] [--snapshot LOCAL_COPY] [--scan-only]\nDefault six: latest six release criteria and actual Server RPC inventory only. Extended is the deferred historical audit. Missing/NOT_RUN evidence cannot pass release readiness; no Maker or native DB is invoked by this tool."); return { ok: false, status: "NOT_RUN" }; }
  if ((options.scope || "six") === "six") return runSixCriteria(options, dependencies.root || ROOT, dependencies);
  const root = dependencies.root || ROOT, base = revision(root, options.base);
  const sourceAtStart = sourceFingerprint(root);
  const definitions = readJson(root, FIXTURES + "/scenarios.json");
  const scenarios = new Map(), issues = [];
  const generatedChecks = checkGeneratedArtifacts(root, dependencies.spawn || spawnSync);
  for (const check of generatedChecks) if (check.status !== "PASS") issues.push({ code: "GENERATED_ARTIFACT_STALE_OR_FAILED", file: check.file });
  for (const entry of definitions.cases || []) {
    if (!entry.id || scenarios.has(entry.id)) issues.push({ code: "CASE_ID_DUPLICATE_OR_EMPTY", id: entry.id });
    scenarios.set(entry.id, entry);
  }
  for (const id of REQUIRED_CASES) if (!scenarios.has(id)) issues.push({ code: "MANDATORY_SCENARIO_REMOVED", id });
  const handlers = checkCoverage(root, readJson(root, FIXTURES + "/handlers.json"), scenarios);
  const classification = checkRows(readJson(root, FIXTURES + "/load_failure_rows.json"), scenarios, root);
  issues.push(...handlers.issues, ...classification.issues);
  const risks = diffRisks(root, base);
  // Each approved compatibility exception must reference a real executing case; an empty waiver never passes.
  const compatibility = readJson(root, FIXTURES + "/compatibility_reviews.json");
  for (const risk of risks) {
    const match = compatibility.reviews.find(row => row.riskSha256 === sha(JSON.stringify(risk)) && row.liveBase === base);
    if (!match?.reason || !match?.caseIds?.length || match.caseIds.some(id => !scenarios.has(id))) issues.push({ ...risk, riskSha256: sha(JSON.stringify(risk)) });
  }
  const results = [], executed = new Map();
  const catalog = readJson(root, "tools/msw/tests/test_catalog.json");
  const registered = new Map(catalog.tests.map(row => [row.file, row]));
  const env = { ...process.env, PYTHONDONTWRITEBYTECODE: "1", PYTHONUTF8: "1", DE_RESILIENCE_LIVE_BASE: base };
  if (options.snapshot) env.DE_RELEASED_SNAPSHOT = path.resolve(options.snapshot);
  for (const entry of scenarios.values()) {
    let result;
    if (!entry.test || !options.execute) result = { status: "NOT_RUN", reason: entry.pendingReason || "EXECUTION_DISABLED_OR_CASE_NOT_IMPLEMENTED" };
    else if (!safeRelative(entry.test.file) || !registered.has(entry.test.file)) result = { status: "FAIL", reason: "TEST_NOT_REGISTERED" };
    else {
      const id = entry.test.file + "::" + (entry.test.method || "");
      if (!executed.has(id)) {
        try {
          const output = [];
          const run = runner.runSelected({ test: registered.get(entry.test.file), options: { caseName: entry.test.method || null, state: options.state || null },
            rootDir: root, env, spawn: dependencies.spawn || spawnSync, emit: text => output.push(text) });
          // No success-by-exit-code if unittest did not execute, skipped, or expected failure was used.
          const text = output.join("\n");
          const unsafeSuccess = /expected failures=\d*[1-9]|unexpected successes=\d*[1-9]/.test(text);
          executed.set(id, { status: ["PASS_NEW", "PASS_REUSED"].includes(run.status) && !unsafeSuccess ? "PASS" : (run.status === "NOT_RUN" ? "NOT_RUN" : "FAIL"),
            executedCases: run.executedCases, skippedCases: run.skippedCases || 0, exitCode: run.exitCode,
            elapsedMs: run.elapsedMs, reason: unsafeSuccess ? "EXPECTED_FAILURE_IS_NOT_PASS" : run.error || null, output: text.slice(-24000) });
        } catch (error) { executed.set(id, { status: "FAIL", reason: error.message }); }
      }
      result = executed.get(id);
    }
    results.push({ id: entry.id, requirement: entry.requirement, ...result });
  }
  applySupplementalCases(definitions.cases, results, issues);
  const byId = new Map(results.map(row => [row.id, row]));
  for (const row of compatibility.reviews) for (const id of row.caseIds || []) if (byId.get(id)?.status !== "PASS") issues.push({ code: "COMPATIBILITY_REVIEW_NOT_VERIFIED", id });
  const requiredFailures = results.filter(row => row.status !== "PASS");
  const sourceAtEnd = sourceFingerprint(root);
  if (sourceAtEnd !== sourceAtStart) issues.push({ code: "SOURCE_CHANGED_DURING_GATE", before: sourceAtStart, after: sourceAtEnd });
  const summary = { schemaVersion: 1, gate: "LIVE_RESILIENCE_B3", liveBase: base, candidate: git(root, ["rev-parse", "HEAD"]).trim(),
    sourceDirty: git(root, ["status", "--porcelain"]).trim() !== "", sourceSha256: sourceAtStart, sourceAtEndSha256: sourceAtEnd, generatedAtUtc: new Date().toISOString(),
    scope: "HOST_ONLY_NO_MAKER_NO_NATIVE_DB_NO_NETWORK", ok: !issues.length && !requiredFailures.length,
    makerVerified: false, publishedVerified: false, deploymentAuthorized: false,
    coverage: { handlers: handlers.discovered, registeredHandlers: handlers.registered, classificationRows: classification.registered,
      scenarios: results.length, uniqueExecutedTests: executed.size, pass: results.filter(row => row.status === "PASS").length,
      fail: results.filter(row => row.status === "FAIL").length, notRun: results.filter(row => row.status === "NOT_RUN").length },
    generatedChecks, issues, results, missingOrFailingCases: requiredFailures.map(row => ({ id: row.id, status: row.status, reason: row.reason || "ASSERTION_FAILED" })) };
  summary.status = summary.ok ? "HOST_PASS_MAKER_NOT_RUN" : "FAIL";
  const target = path.resolve(options.summary || path.join(os.tmpdir(), "de-live-resilience-" + Date.now() + ".json"));
  fs.mkdirSync(path.dirname(target), { recursive: true }); fs.writeFileSync(target, JSON.stringify(summary, null, 2) + "\n");
  console.log(JSON.stringify({ status: summary.status, ok: summary.ok, coverage: summary.coverage, issueCount: issues.length, summary: target }, null, 2));
  return summary;
}
module.exports = { parseArgs, parseCsv, catalogRisks, scanEntries, checkCoverage, checkRows, diffRisks, applySupplementalCases, checkGeneratedArtifacts, verifySavedExecution, verifiedArtifacts, verifiedUnittestOutput, runtimeEnvelopeMatches, makerFlowStatus, makerRollbackStatus, matchedCreditStatus, validSixContract, sourceFingerprint, productIsClean, runSixCriteria, main, sha, STAGES };
if (require.main === module) {
  try { if (!main(process.argv.slice(2)).ok) process.exitCode = 1; }
  catch (error) { console.error("LIVE_RESILIENCE_GATE_ERROR " + error.message); process.exitCode = 1; }
}
