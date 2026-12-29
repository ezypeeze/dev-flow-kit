# Git host contract (G62, G74)

Use `dev-flow:git-host` per repo. Resolve the host via `git.adapter: auto` or use the pinned recipe ([adapter contract](adapter.md)). Read Git defaults from the org, the repo's overrides from `repos.<path or glob>.git` (G143, G151) and other confirmed differences from the repo instructions. Local review records the reviewed SHA, diff and agreed checks. Only hosted review needs `open-pr`.

| Operation | Input | Output | Notes |
|---|---|---|---|
| `branch` | absolute repo path, ticket key, type, slug | the worktree path and branch | `git -C <repo> worktree add "$DEVFLOW_WORKTREES/<ticket>/<repo>" -b <branch> origin/<base>`, after a fetch, or the local base without a remote (G46). A fix to a released version starts from its `git.release` branch (G143). |
| `open-pr` | worktree path, title, body | the PR URL | Pushes the work branch first. The title and body follow the org's rules. |
| `status` | repo and revision, request or branch | review, checks, integration and delivery evidence | Read only. |
| `comments` | PR URL | review comments, unresolved first | Read only. |
| `merge` | request or reviewed branch | the integrated revision | Always behind the `merge` gate (`ask`, G32), with the org's merge type. Require all checks for this revision and a clear diff. |
| `delete-branch` | repo, branch | the remote branch deleted, or why it stays | Only as `git.delete_merged` says, and only the user's own merged branches that nothing needs (G168). |
| `deploy` | repo, environment, ref | the run, or what the user must run | Runs the environment's `deploy.name` workflow with `deploy.inputs`, behind the `deploy` gate (G98). |
| `release` | repo, bump | the run or tag | Runs the `release.trigger` of `org.yaml` (G76), with `release.inputs`, behind the `release` gate. |

Every operation follows its org gate. Check the actual diff for review markers before push or merge, including commands outside the guard. Use native ask rules where covered and explicit confirmation otherwise.
