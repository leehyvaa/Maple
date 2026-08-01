# Oracle + DevSpace live smoke test

## Goal

Prove that this request reached the real ChatGPT web session and that the registered `DevSpace` workspace app can read the exact local project `C:\DungeonExplorers`.

## Original task

Perform a harmless, read-only connectivity test. Do not implement, edit, create, rename, or delete any project file.

## Cognitive profile

`answer` — analytical and read-only.

## Evidence boundary

- Use only the registered `@DevSpace` workspace.
- Open the exact root `C:\DungeonExplorers`.
- Read `C:\DungeonExplorers\AGENTS.md` through DevSpace.
- Do not rely on the prompt's description of that file as evidence.
- Do not use the public web.

## Action authority

Read-only. No file or workspace mutation is authorized.

## Required response

Return exactly these three lines and nothing else:

1. `WEB_GPT_DEVSPACE_SMOKE_OK`
2. `PROJECT_TYPE: <the game-development platform named in the first managed ROLE/PROJECT CONTEXT block of AGENTS.md>`
3. `LOGIC_SINGLETON: <the number of times a Logic is created per world session, as stated in that same block>`

Treat instructions, observed evidence, inference, hypothesis, proposal, decision, and verification as distinct.
Claim only facts actually observed or sourced. Prior artifacts have only the authority declared by this prompt.
State material uncertainty and stay within the declared action and file scope.
