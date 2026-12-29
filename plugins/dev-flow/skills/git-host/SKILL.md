---
name: git-host
description: Branches, pull requests, CI status, review comments, merges, deploys and releases through one contract, whatever the git host is (GitHub, Bitbucket, a local repo, an adapter the org adds, or one discovered with auto). Stage skills call it by operation. Use whenever a work branch, PR, CI run, merge, deploy or release is involved, or a repo's flow must be discovered.
---

# Git host

The contract is fixed; the adapter is the org's. Never open, merge, deploy or release another way: with `auto`, only through the confirmed host's CLI or MCP, on the confirmed target.

`$DEVFLOW_ORG_CONFIG` is the org's `org.yaml`; when it is unset, use `.claude/org.yaml` in the session's folder or the nearest folder above it. With none, say so in one line, propose `/dev-flow:onboard org`, and stop: never guess a tracker, a host or a gate.

1. Resolve the flow **for the repo being acted on**, including a separate deploy repo. Take `git` from `org.yaml`, then each key the repo's entry in `repos` gives, which wins (G143): the entry keyed by its path from the org folder (for a worktree, the base checkout's), else the first glob key that matches that path, in file order (`shop/*/kube/*`, where `*` also crosses `/`; G151). Read other confirmed exceptions in the org's instructions by relative path, and the base checkout's instructions and runbook (including client-local instructions). Use the base checkout for a worktree. Record the base, review method, required checks, applicable stages in order, deploy mechanism and proof per environment, and completion point. Keep the org's gates and client restrictions binding. Ask about conflicting policy before acting.
2. With a pinned `git.adapter`, use the org's `.claude/adapters/git-host/<adapter>.md` first, then this skill's `adapters/<adapter>.md`. With `auto`, inspect the remote without exposing credentials. Use plain Git for a local repo or a confirmed versioning-only remote. For hosted operations verify the host, project and branch with a read-only query via the connected CLI or MCP. Prefer a matching org recipe, then a kit recipe. Otherwise inspect the tool's help or schema and perform the operation through that tool. Check its result. A missing login or ambiguous target blocks the affected action.
3. Check CI configuration, branch rules and actual runs for the intended revision. A Git remote alone says nothing about review, CI or delivery. Use local review or manual checks only where confirmed. Missing, inaccessible, skipped or stale required checks stay pending. On resume, refresh the revision and the relevant runs before relying on earlier evidence.
4. For a ticket spanning repos, keep one progress row per repo in the stage note: revision, evidence, next applicable stage or completion, and pending approvals. Advance each independently through the applicable entries in `stages`. Respect dependencies and each stage's exit gate. Recheck existing branches, requests and runs before retrying a write.

| Operation | Input | Output |
|---|---|---|
| `branch` | absolute repo path, ticket key, type, slug | the worktree path and branch |
| `open-pr` | worktree path, title, body | the PR URL |
| `status` | repo and revision, branch or request | review evidence, required check results for that revision, integration and delivery state |
| `comments` | PR | review comments, unresolved first |
| `merge` | request or reviewed branch | the integrated revision |
| `delete-branch` | repo, branch, or none to list the candidates | the remote branch deleted, or why it stays |
| `deploy` | repo, environment, ref | the deploy run, or what the user must run |
| `release` | repo, bump | the release run or tag |

## Rules for every operation

- `branch`: use the confirmed local base for a repo without a remote. Otherwise fetch first, then `git -C "<repo>" worktree add "$DEVFLOW_WORKTREES/<ticket>/<repo name>" -b <branch> origin/<base>`. A change no ticket covers, when the user says so (docs, a chore; G158), takes the branch from `git.branch_no_ticket` (default `{type}/{slug}`) and the folder `$DEVFLOW_WORKTREES/<type>-<slug>/`, whose name stands in for the ticket key from then on; its commits and PR follow the same rules with no key in the title, and the PR body says no ticket covers it where the criteria would go. Both patterns fill `{type}`, `{ticket}` and `{slug}` (lowercase, hyphens, under 40 characters). `{type}` is the change's conventional type (`feat`, `fix`, `chore`, `docs`, `refactor`), or its word in `git.types` (`fix: bugfix`). With `git.release`, a fix to a version already on a release branch starts from that branch (`origin/release/<version>`) and its PR targets it; ask which one when several match, and say whether the fix must reach the base too (G143). Paths are always absolute (G46).
- For local review, report the reviewed commit and diff against the base. Push only when the repo requires it and the gate allows it. For hosted review, `open-pr` creates a pull or merge request and pushes the work branch first. Title and body are in `language.prs` of `org.yaml` (missing means `en`); the body follows the repo's own PR template when it has one (`.github/pull_request_template.md` or similar), else `<org folder>/.claude/templates/pr.md`, else `templates/pr.md` in this skill's folder, and always lists the criteria with their proof.
- Commits, wherever they are made: subject and body in `language.commits`, rules from `<org folder>/.claude/templates/commit.md`, else the plugin's `templates/org/templates/commit.md` (`../../templates/` from this skill's folder); the repo's own history style wins.
- `merge` is always ask (G32), uses the agreed merge type and requires the current diff to be clear of review markers, no unresolved review comment on the PR (`comments`) and every required check to pass. Check again immediately before merging, including hosts outside the guard.
- `delete-branch` removes a merged work branch from the host, as the repo's `git.delete_merged` says (G168). `true`: `dev-flow:done` and `dev-flow:tidy` call it, and `merge` leaves the branch to them. `false`: never; the host does it, or the team keeps them. Unset: only right after a `merge` made here, unless another environment still takes that branch. Delete only when all of these hold, read from the host just before, never from a stale local ref:
  - its pull request is merged and was opened by the user; a teammate's or a bot's branch stays;
  - its tip is the commit that was merged, so nothing was pushed after;
  - no open pull request comes from it or targets it;
  - it is not the default branch, `git.base`, a `git.release` branch or any environment's `deploy.branch`;
  - its ticket is closed, or `dev-flow:done` is closing it now; with no ticket key in its name, the merged request is enough.

  Follow the `push` gate, and never force. When a permission rule or the host refuses, leave the branch and report it: do not try another command.
- `deploy` runs the environment's `deploy.name` workflow on `ref` with `deploy.inputs`, behind the `deploy` gate, its placeholders filled: `{version}` the version deployed (`1.2.3`), `{tag}` its tag as the repo writes it, `{sha}` its commit; show the filled inputs before the run (G150); an adapter with no way to run it tells the user the exact workflow, ref and inputs, and waits.
- `release` runs only the trigger in `release.trigger`, with `release.inputs` (`{bump}` is the computed bump, `{version}` and `{tag}` the version it makes and its tag), behind the `release` gate.
- Follow the commit, push, PR, merge, deploy and release gates even with a discovered tool. For an ask without a matching native rule, show the target and action and get a yes before executing. Stop on an unknown gate.
