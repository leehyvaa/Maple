"use strict";

const review = require("./lib/incremental_review.cjs");

const [statePath, checkId, blocker, impactReason] = process.argv.slice(2);
if (!statePath || !checkId || !blocker || !impactReason) {
  throw new Error("usage: node _block_incremental_check.cjs <state> <checkId> <blocker> <impactReason>");
}

const state = review.loadState(statePath);
const entry = state.value.checks.find(item => item.checkId === checkId);
if (!entry) throw new Error("MISSING_CHECK: " + checkId);
if (entry.status !== "FAIL_OPEN" && entry.status !== "NEEDS_RECHECK") {
  throw new Error("CHECK_NOT_OPEN: " + checkId + ":" + entry.status);
}

entry.status = "BLOCKED";
entry.blocker = blocker;
entry.impactReason = impactReason;
review.saveState(state);
process.stdout.write(checkId + " -> BLOCKED (" + blocker + ")\n");
