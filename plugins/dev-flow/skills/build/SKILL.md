---
name: build
description: Use when the user asks to build, implement, code or start the work on a ticket, or right after its plan is approved (in any language).
argument-hint: "<ticket>"
---

# Build

Follows the six parts of every stage. Builders never commit: the user reviews the working tree first (G45).

The ticket's folder, `$DEVFLOW_WORKTREES/<ticket>/`, holds the build's memory outside any repo: `progress.md`, the ledger, and one `<repo>.diff` per worktree. The ledger is what survives a compacted or new session: trust it and `git status` over what you remember. It gets one line per event, appended as it happens:
- `Slice <repo>/<slice>: done — <commands run and their result>`
- `Slice <repo>/<slice>: fix round <n>/3 — <findings, one line each>`
- `Ruling: <what was decided> — <why> — <what it costs if wrong>`

## Entry

- `dev-flow:tracker` `read`: the ticket needs criteria and an approved plan: `plan.md` in the ticket's folder (`dev-flow:tracker`), else its comments or the local ticket file. If not, stop and propose `/dev-flow:plan`.
- On a ticket with children (`dev-flow:tracker`, Child tickets), show them and build only the parent's own slices; with none, stop and name the child to start.
- For each repo in the plan, create the worktree with `dev-flow:git-host` `branch` (absolute path under `$DEVFLOW_WORKTREES/<ticket>/<repo>`). Copy the base checkout's gitignored files that match the org's `worktree.copy` globs (unset: `**/.env*`) into it, subfolders included, without printing them: `git -C <base> ls-files -z -oi --exclude-standard --directory -- ':(glob)<glob>' … | while IFS= read -r -d '' f; do [ -f "<base>/$f" ] && mkdir -p "<worktree>/$(dirname "$f")" && cp -p "<base>/$f" "<worktree>/$f"; done` (one `':(glob)…'` per glob; `--directory` skips folders ignored whole, such as `node_modules/`), and the other gitignored files the repo's how-to-prove reference lists as build inputs (a Firebase config, a signing properties file): a build without them fails or proves nothing, and runs again (G123). Then run the repo's install step in it (`dotnet restore`, `bun install`: the first step of its how-to-prove reference) before any builder starts, and ledger it: a formatter or an analyzer on a worktree with no restore rewrites every file it cannot resolve (G137).
- Read `progress.md` when it exists and resume after the last slice it marks done; never redo one. Otherwise create it with `# Progress — <ticket>`.
- Write a completion condition the user can paste as `/goal …` for an unattended build: all build criteria proved, applicable checks passed, nothing committed, a turn limit. Only the user types `/goal`.
- On macOS, start `caffeinate -i -t 43200` as a background command before the first builder and stop that task at the Gate: a build waits on its subagents for hours, and an idle Mac sleeps under them (G162). When `pmset -g batt` says battery power, tell the user to plug in and keep the lid open.
- When the entry checks pass, apply Stage start from `dev-flow:tracker`: the ticket moves to this stage.

## Work

1. Run one `builder` subagent per slice, even a one-line slice, in parallel where the plan allows, each with the absolute worktree path, its slice, the criteria it serves, the mocks of the screens it changes and the repo's commands from `AGENTS.md`. Keep each builder's agent id.
2. When a builder returns, write its diff to `<repo>.diff` (`git -C <worktree> status --short`, `git -C <worktree> diff --stat` and `git -C <worktree> diff -U10`, plus the untracked files listed), read it from there, and append the ledger line with its rulings. Give reviewers and the verifier that path, never a pasted diff.
3. **Fix rounds go back to the builder**, never into your own edits, which would skip its tests and fill your context. Rounds 1 and 2: send the findings verbatim to the same builder (SendMessage with its id); it fixes at the root cause, re-runs the covering tests and the formatter on the files it changed, not the full chain, and reports. Round 3: a fresh builder on `model: opus` with the slice, the diff file and every finding so far. Never weaken a test or a control to pass. Ledger each round.
4. Run `/simplify`, then `/code-review high --fix <worktree path>`, however small the change: the session runs in the org's folder, so name the worktree as the target, and give `/simplify` the worktree and its `<repo>.diff` (Claude Code's bundled commands; when one is missing, because bundled skills are off or a project or personal skill of the same name replaces it, say so and give the diff files to a review subagent instead); when the ticket touches a trust boundary (HTTP, auth, uploads, queues, webhooks, secrets), removed routes and scopes included, also give a review subagent each `<repo>.diff` to check against `dev-flow:security-rules` (not `/security-review`, which reads only commits, and nothing is committed yet). Run each one per worktree with its agents, never skipped as small or as cheaper to read yourself, and ledger one line per command and worktree. Their fixes go to the builder as in step 3. When step 4 runs after the verifier (the wide-build path), its edits make the proofs stale: run the verifier again on the criteria the edits touch, and the repo's full checks once.
5. Always run the `verifier` subagent, however small the change, with the criteria due at build, the diff files and the ticket's `proofs/` folder: tests you or a builder ran are not the proof. It proves each criterion with a check that could fail and reports pass or fail with the evidence. A failed criterion goes back to its slice's builder as in step 3. What the verifier says a proof does not cover goes verbatim to the ledger, the tracker comment and the user: a criterion is never reported as proven without its caveats.
6. When an environment in `org.yaml` has `deploy.on: local`, start its build in the background as the last step (the repo's command, its log in `$DEVFLOW_WORKTREES/<ticket>/`, run as the global rules say for a long command), so it is ready at review (G117). A proof the plan puts at build is never moved later to save time, and no builder is told to skip it.
7. Asked how long is left, answer from the builders' latest output and the ledger, never from a guess.
8. A paid call the approved plan lists runs without asking while the total stays within its cap; ledger each with its cost. One the plan does not list, or past the cap, needs the user's yes first (G162).

Wide tickets (the plan spans several repos or many criteria): when the user types `/dev-flow:wide-build <ticket>`, its first run stops at once and asks for the plan, as a typed command passes only the key; do this skill's Entry, then call the Workflow tool with name `dev-flow:wide-build` and `args` from the approved plan, `{ticket, criteria: [{id, text, proof}], slices: [{repo, worktree, change, criteria: [ids]}], proofs}` with absolute paths (`proofs` is the ticket's `proofs/` folder) and only the checks due at build. Keep later proofs in the plan. It runs steps 1, 2, 3 and 5 for every slice: diff files beside the worktrees, up to three fix rounds (the third on opus) and the verifier. Read its result, ledger each slice, its rounds and the builders' `Ruling:` lines, take findings still open to the Gate, then do step 4 yourself. Never start it unasked: it costs far more tokens than subagents (G55). Where the Workflow tool is not available, the same command runs those steps yourself: one `builder` subagent per slice (in parallel where the plan allows), the review and fix rounds, then the `verifier`.

## Exit proof

- Every criterion due at build passes with evidence. Run the required checks for each repo, including agreed manual checks. List later proofs with their environment and owner. Confirm that `git status` shows the change uncommitted in each worktree.

## Gate

- Apply `exit` from `org.yaml`. A finding still open after round 3: rule on it (a `Ruling:` line) when the rest of the ticket does not build on it; stop and ask the user when it does, or when every way forward is a guess.

## Where we are

- `dev-flow:tracker` `tick` only criteria already proved, then `comment`: what changed per repo, what was verified, the ledger's rulings, what is left. Then "what we learned and where it goes", and one friction idea for anything outside the change that blocked or slowed this stage (`dev-flow:tracker`, Friction ideas).

## Next

- `/dev-flow:review <ticket>`: the user reads the working-tree diff against the base and leaves review comments.
