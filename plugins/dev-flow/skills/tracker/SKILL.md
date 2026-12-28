---
name: tracker
description: Read and write the org's tickets through one contract - read, move, comment, tick a criterion, create, link - whatever the tracker is (Jira, Trello, local files, an adapter the org adds, or one discovered with auto). Stage skills call it by operation. Use whenever a ticket is read or written, or the user names a ticket key, URL or card.
---

# Tracker

The contract is fixed; the adapter is the org's. Never call a tracker's tools or API any other way: with `auto`, only the confirmed tracker's CLI or MCP.

`$DEVFLOW_ORG_CONFIG` is the org's `org.yaml`; when it is unset, use `.claude/org.yaml` in the session's folder or the nearest folder above it. With none, say so in one line, propose `/dev-flow:onboard org`, and stop: never guess a tracker, a host or a gate.

1. Read `tracker`, `client` and stage statuses. With `tracker.adapter: auto`, resolve an explicit ticket URL first. Otherwise use the confirmed repo or project convention and verify the key against the intended tracker. Ask when a bare number matches multiple projects or the destination for a new issue is unclear. Never infer the tracker from the Git remote. Keep the original issue URL or scoped key across all repos and stages. Use local files only for confirmed local tickets or client notes. Use a filesystem-safe, source-qualified key for ambiguous numbers in local notes and worktree paths.
2. For a pin use its recipe. For discovery prefer a matching recipe. Look in the org's `.claude/adapters/tracker/` then this skill's `adapters/`. Without a recipe in auto mode, verify the project and issue via an authenticated read, inspect the available CLI help or MCP tools, then use the operation below. Confirm writes by reading back. Use `tracker.criteria` or the ticket's own format.
3. For mixed flows, record per-repo progress on the original ticket or client-local note. Tick a shared criterion only after every required repo and environment has proved it. Only move a shared ticket when all applicable repos satisfy the transition. Use confirmed status mappings for this tracker. Where the tracker only supports open and closed, log intermediate stages and close only at done.

| Operation | Input | Output |
|---|---|---|
| `read` | ticket key | title, description, criteria C1..Cn with their state, comments newest first, links (parent, children, "Waits for", "Needed by", each with its title and status), current stage |
| `move` | ticket key, stage id | the new status: the stage's `status` in `org.yaml`; read the allowed transitions first, never guess a name. For a tracker with intermediate transitions and no mapped `status`: show the transitions, ask, and suggest `/dev-flow:onboard org --reconfigure` |
| `comment` | ticket key, text | where it was written |
| `tick` | ticket key, criterion id, proof | the criterion's new state; the proof is a command, output or link that could have failed, with secrets, tokens, auth headers, cookies and personal data written as `<REDACTED>` |
| `create` | title, description, list or type, optional parent and "Waits for" | the new key; findings outside a ticket go to `ideas`, never one about the kit or this machine (Friction ideas); the text names behaviour, not file paths or line numbers |
| `link` | ticket key, `child of` or `waits for`, the other key | both tickets' links, read back |
| `unlink` | the same | both tickets' links, read back |
| `assign` | ticket key, a person, `me`, or none to unassign | the ticket's new assignee, read back; a name the tracker resolves to several people or none is shown to the user, never guessed |

## The local ticket file

After every `read` and `move`, in every org, keep `<org folder>/.tickets/<KEY>.md` (format in `adapters/local.md`) in step: it is the machine's near-real-time view of each ticket (key, title, status, link, parent and what it waits for), which any local tool, such as a terminal sidebar the user sets up, can read without asking the tracker (G112, G155). Create it when missing, with only the frontmatter `key`, `title`, `status`, `url` and, when it has them, `parent` (its parent's key) and `waits_for` (the keys it waits for, on one line: `[T-2, T-5]`); change only those lines in one that exists, and remove a link's line when the link is gone.

A `read` also keeps the files of the tickets it links to (parent, children, "Waits for", "Needed by") by the same rules, so a tool shows the state of each without asking the tracker.

- `key` is the org's own key, the one the adapter's recipe names, even when the ticket came as a link or a tracker id, so a tool can name a session after it.
- `url` is the ticket's link in the tracker, when it has one, so a tool can find the ticket by it.

- `status` is the `status` of the stage the work is in, from `org.yaml`, or the stage's `id` when it has none. A stage that runs on the ticket sets it at its start, even when the tracker did not move (a status with no transition to the stage, a client's tracker): it follows the work's stage (G156). A `read` alone sets it from the tracker's status when that maps to a stage; when it maps to none, it keeps the file's value, and a new file takes the tracker's own status word (`Ready`), so a tool still shows where the ticket stands.
- In an own org with a remote tracker it is a cache: nothing else goes in it but `dropped`, which a `read` keeps, and the tracker wins when they differ. It is a local file, so no `tracker_write` gate applies.
- Write `status` only after a `read` of the tracker that succeeded in the same turn: another session may have moved the ticket. When the read fails, retry it alone in its own response; if it fails again, say so and leave the file as it is.

## The ticket's folder

`<org folder>/.tickets/<KEY>/`, beside the local ticket file and, like it, kept out of git by the org's `.gitignore`, holds what a stage leaves for the next one, so any stage can start in a fresh session (after `/clear`, or in another agent) from the ticket key alone (G129):

- `plan.md`: the approved plan, whole, written by `plan`.
- `mocks/`: define's mocks of the screens the ticket changes, one HTML file per state.
- `proofs/`: the criteria's evidence files (a command's output, a screenshot), named `<criterion id>-<what>.<ext>`.

It holds no secret, token or personal data (`<REDACTED>`, as in any ticket text). `tidy` removes worktrees, never this folder.

## Stage start

A ticket marked dropped starts no stage (Dropped tickets). A stage that starts on a ticket moves it to that stage (G114), so the board shows where the work is: once the stage's entry checks pass, `move` the ticket to the stage's id when it stands in an earlier stage, in the `ideas` list or in a status that maps to no stage. Never move it back from a later stage, and never at the start of the last stage (it moves when it closes). A plan delivered in parts moves the ticket past a stage only when every slice has passed it: until then it stays there, and each stage's comment gives the state per slice, so the board never shows as delivered what is not built (G162). A move the user asks for is done, after saying which slices are missing. In client mode only the local ticket file's `status` changes. The `tracker_write` gate applies as to any `move`.

## Dropped tickets

A ticket the user decided not to do, in a plan or anywhere else, can stay open in the tracker. Write `dropped: <why>` in its local file, then offer to move it to the tracker's cancel status, after a yes; a client's tracker keeps its write gate. A stage that opens a ticket marked `dropped` stops, says why and asks; only the user's yes to take it up again removes the line.

## Links between tickets

Two links, never mixed (G163):

- **Child of.** A ticket's children are the parts it was split into (sub-tasks, an epic's issues, a ticket that names it as parent).
- **Waits for.** What it depends on to go on; seen from the other ticket, "Needed by". A child is a dependency only when it is in "Waits for" too.

`link` and `unlink` write where the tracker keeps each (the adapter's recipe), on the other board too, and then update the local files of both. A link found while defining or planning (a part to deliver apart, a package that must ship first) is written then, not left in prose. An operation the loaded skill does not have (`link` in an older one) means the session runs an older kit: say to restart it, and stop. A ticket is closed when it stands in the done status (the last stage's `status`, or the tracker's closed state); a cancelled one counts, and is named as cancelled.

- **Show them.** A stage that reads a ticket with children or "Waits for" links lists them, one line each: key, title, status, what it waits for, and the parent criteria it serves when known; then the one to start next (open, with nothing open in its own "Waits for"). Never move, tick or assign a child from the parent's session.
- **One session each** (G136). The parent's stages work only on the parent's own slices. A child is defined, planned and built in a session named after its key: give the user the key and the command. With several open, name `/dev-flow:children <parent>` too, which only the user types: it runs each in a background session of its own, in the order the links allow (G167).
- **Before a merge or a release.** A ticket the change depends on ("Waits for", or a child the plan puts first) that is still open, or not yet where the change needs it, blocks it: say which and what would break, and go on only on the user's explicit yes.
- **Met before it closes.** A wait is over when the other ticket is closed. When what was needed is delivered earlier (a package published), ask; on a yes, mark it met in the tracker **and** drop the key from `waits_for`, so both say the same.
- **A ticket that closes** shows as done where others list it: the adapter's recipe marks it in its parent's and its dependents' lists.
- **Closing.** A parent closes only when every child is closed and every parent criterion has its own proof. A child's proof counts when it was taken on the current revision and proves the parent's criterion as written. Otherwise list what is open and stop.

## Assignment

Optional, per stage and per ticket (G152). A stage with `assign: <role>` in `org.yaml` gives the ticket to that role when it starts, after the move above, unless the ticket already stands in a later stage:

- `me` is the user running the session, as the tracker knows them. Any other role is a line under `## People` in `<org folder>/CLAUDE.local.md`, which never leaves the machine: `- <role>: <person>, <person>`, each person as the tracker resolves them (a display name, an email or the tracker's id). People never go in `org.yaml`, which is versioned.
- One person: `assign` to them. Several: ask which one for this ticket, one question with each person and "leave it as it is" as options. The role missing from `## People`, or no `## People`: say so in one line and go on without assigning.
- Skip when the ticket's assignee already is one of the role's people.
- The user can ask at any time to assign a ticket to anyone, in any stage, with or without `assign` in `org.yaml`: run `assign` with that person.
- The assignee is personal data: never write it in a comment or in the local ticket file's cache. The `tracker_write` gate applies; in client mode, assigning on the client's tracker is like `move` (show it and get a yes).

## Writing

- No secret, token, auth header, cookie or personal data (an email address included, the user's own too) in any text written to a ticket: write `<REDACTED>`.
- Every text written to a ticket (title, description, criteria, comments, the local ticket file) is in `language.tickets` of `org.yaml` (a BCP 47 tag; missing means `en`), whatever language the session speaks.
- `create`, and define when it fills a ticket, follow the org's ticket template: `<org folder>/.claude/templates/ticket.md`, else the plugin's `templates/org/templates/ticket.md` (`../../templates/` from this skill's folder). On a client's tracker follow the format its issues already use.

## Client mode

When `client: true` the tracker belongs to the client (G42):

- `read` works as above.
- `comment` and `tick` go to the local ticket file `<org folder>/.tickets/<KEY>.md` (format in `adapters/local.md`), never to the client's tracker.
- `move`, `create`, `link`, `unlink`, and a comment the user explicitly asks for, write to the client's tracker only after showing the user the exact text and getting a yes. Never offer a comment there: a stage's notes go to the local file without asking.

## Friction ideas

What made a stage slow or unprovable, said once so the flow gets better in any org (B18). Only from evidence in this ticket: a command that failed for a reason outside the change, a step left unproven, a workaround. Never a guess, never style.

- One line: `- [proposed] Friction: <what blocked> — <the smallest fix> — <what it unblocks> (<ticket>, <date>)`.
- Each stage's closing note ends with `Friction: <the idea added, or none>`, so a stage that skipped this shows it. A failed command, a wait or a workaround in the stage is evidence enough; "none" means none of those happened.
- Whose it is comes first (G161): would someone on the team who uses neither the kit nor this machine meet the same problem? If not, it is about the kit (its skills, agents, guard, worktrees), Claude Code and its commands, or this machine's clones and tools: it goes to the local file `~/.config/dev-flow-kit/ideas.md`, created when missing, and never to a tracker, the org's ideas or the user's notes, whatever `ideas` says. An idea with a part of each is two lines, each in its own place, and the org's line does not mention the kit. When unsure, use the local file.
- Where an org's idea goes: `ideas` from `org.yaml`: a list or board in an own org, through `create`; `notes`, the file `ideas.md` in `$DEVFLOW_NOTES` (in its `wiki_org` folder when set), created when missing; in client mode, or with no `ideas`, the local file `<org folder>/.claude/ideas.md`, created when missing. A client's ideas are proposals the user takes to the team, never our PRs.
- Before adding, read the list: skip what is already there; never repeat a `[declined]` one unless its cause changed, and then say what changed. The user changes the state (`[accepted]`, `[declined]`); nothing reminds them.

## Gates

Writes follow the `tracker_write` gate of `org.yaml`; when it is `ask`, the adapter's write tools are ask rules (G73; with `auto`, every kit tracker adapter's), so the permission prompt is the confirmation. A tool no rule covers needs an `extra_ask` rule; until the org adds one, get a yes in the session before the write. Never paste a token or key into a command.
