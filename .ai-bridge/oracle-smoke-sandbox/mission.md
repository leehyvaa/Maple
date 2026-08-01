# Oracle + DevSpace isolated live smoke test

## Goal

Prove that this request reached a real ChatGPT web session and that the registered `DevSpace` workspace can read this isolated, non-sensitive test directory.

## Original task

Perform a harmless, read-only connectivity test.

## Cognitive profile

`answer` — analytical and read-only.

## Evidence boundary

- Use only the registered `@DevSpace` workspace.
- Open exactly `C:\DungeonExplorers\.ai-bridge\oracle-smoke-sandbox`.
- Read only `AGENTS.md` and this `mission.md` in that directory.
- Do not inspect the parent directory or any other project file.
- Do not use the public web.

## Action authority

Read-only. No file or workspace mutation is authorized.

## Required response

Return the following two lines, followed by the runner-required `TASK_OUTCOME` line:

1. `WEB_GPT_DEVSPACE_SMOKE_OK`
2. `TOKEN: <the exact verification token from AGENTS.md>`

Treat instructions, observed evidence, inference, hypothesis, proposal, decision, and verification as distinct.
Claim only facts actually observed or sourced. Stay within the declared action and file scope.
