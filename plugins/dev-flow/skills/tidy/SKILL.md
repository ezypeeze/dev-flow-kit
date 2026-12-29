---
name: tidy
description: List the worktrees of closed tickets and merged PRs under $DEVFLOW_WORKTREES, and the user's merged branches left on the git host, and remove them after the user's OK. Use when the user says "tidy", "clean up worktrees", "delete merged branches", or when either piles up (in any language).
---

# Tidy

1. List the worktrees: `fd -t d -d 2 . "$DEVFLOW_WORKTREES"` gives `<ticket>/<repo>`; for each, the base checkout from `git -C <worktree> rev-parse --git-common-dir`.
2. For each, find out whether it can go: its branch's PR through `dev-flow:git-host` `status` (merged or closed), or the ticket through `dev-flow:tracker` `read` (in a done status; a folder with no ticket, G158, goes by its PR alone); and `git -C <worktree> status --porcelain` (uncommitted work) and `git -C <worktree> log @{u}..` (unpushed commits).
3. In each repo of the org whose `git.delete_merged` is `true` (skip archived ones), list the user's merged branches still on the host with `dev-flow:git-host` `delete-branch` and check its conditions, a worktree or not. Read each ticket once, not once per repo. Query a few repos at a time.
4. Show one table of the worktrees: worktree, branch, PR or ticket state, uncommitted, unpushed, verdict (remove or keep, and why); and one of the remote branches: repo, branch, merged into, ticket state, verdict. Count the branches of others in one line, without listing them. The user may approve either table, or part of one.
5. After the user's OK, for each one to remove: `git -C <base checkout> worktree remove <worktree>` and `git -C <base checkout> branch -d <branch>` (never `-D` and never `--force` without the user saying so for that one), then remove the empty ticket folder. Delete each approved remote branch with `delete-branch`.
6. Finish with `git -C <base checkout> worktree prune` for each base checkout touched, and report what was removed and what was kept.
