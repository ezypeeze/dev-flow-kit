# Trello adapter

Through the official Trello MCP server, named in the org's `.mcp.json` (default `trello`, or `tracker.server`). If it is not connected, tell the user to run `/mcp` and authenticate it. Each tool takes an `action`; the tools, actions and arguments below were checked against the live server on 2026-12-17 (G37). Report any operation the server cannot do instead of working around it.

| Need | Tool, action and arguments |
|---|---|
| a card | `trelloReadCard` `get` `{cardIdOrUrl}` (a key, an id or the card's link); its files: `list_attachments` `{cardIdOrUrl}` |
| a board and its lists | `trelloReadBoard` `get` `{boardId}`; `trelloReadList` `list_by_board` `{boardId}` |
| find a card | `trelloSearch` `search_cards` `{query}` |
| move, comment, edit, label | `trelloWriteCard` `move` `{cardId, listId}` (an id, never a link); `add_comment` `{cardId, text}`; `update` `{cardId, desc, name}`; `attach_label` and `detach_label` `{cardId, labelId}` |
| a new card | `trelloWriteCard` `create` `{listId, name, desc}` |
| the criteria checklist | `trelloWriteChecklist` `create` `{cardId, name}`; `add_item` `{checklistId, text}`; `update_item` `{checklistId, itemId, checked}` (add `text` to rename it) |

Card keys are a board prefix and a number (`<PREFIX>-<n>`); `tracker.boards` lists the prefixes, and the board is found by prefix. A card link (`https://trello.com/c/<shortLink>/<n>-<title>`) or a card id gives the card: its key is its board's prefix and its number (`idShort`), and its link is the card's `url`.

| Operation | Recipe |
|---|---|
| `read` | Find the card by key on its board; read its description, its "Acceptance criteria" checklist (items C1..Cn and their state), its comments its attachments and its links (Links, below; each linked card is read for its title and list). The current stage is the card's list. |
| `move` | Move the card to the list named by the stage's `status`. |
| `comment` | Add a comment to the card. |
| `tick` | Mark the checklist item C<n> complete, then comment "C<n> ✓ <proof>". |
| `assign` | The card's members are its assignees. Not checked against the live server: look for a `trelloWriteCard` action that adds or removes a member; without one, say the server cannot assign and stop. |
| `create` | Create the card on the right board's list (`ideas` for findings outside a ticket); add the "Acceptance criteria" checklist when criteria are known; a child or a "Waits for" is then linked (Links, below). |
| `link`, `unlink` | Links, below. |

## Links

Trello has no sub-tasks or blockers, so the cards carry them, the same on one board or across boards (G163). A linked card is written as its `url`, which Trello shows with the card's title and list.

| Link | Where | `unlink` |
|---|---|---|
| child of | a "Subtasks" checklist on the parent, one item per child; a `Parent: <url>` line at the top of the child's description | rename the item `Removed: <url>` and check it; drop the line |
| waits for | a "Waits for" checklist on the waiting card, one item per card it waits for; the `Blocked` label on it while an item is unchecked | rename the item `Removed: <url>` and check it; detach the label when none is left |

- The server cannot delete a checklist item, so readers skip items that start with `Removed:`.
- `Blocked` is one label per board: take its id from the board, and `trelloReadBoard` `list_labels` `{boardId, limit}` lists them; create it once when the board has none (`trelloWriteBoard` `create_label` `{boardId, name, color}`, which returns its `id`).
- "Needed by" is not written: it is the other card's "Waits for". A card's are the local files whose `waits_for` has its key, and what a `search_cards` of its link finds.
- Older cards with "Needed by" / "Waits for" lines in the description are still read; `link` the ones still open and drop the lines.
- A wait met before its card closes (Links between tickets): check its item and detach `Blocked` when none is left.
- A card may be closed by hand: when `read` finds an unchecked item whose card is in the done list, check it (and detach `Blocked` when none is left).
- When a card closes (`move` to the done status): check its item in its parent's "Subtasks" and in the "Waits for" of each card that waits for it, and detach `Blocked` from a card with none left unchecked. The waiting cards are its "Needed by" and the parent its `Parent:` line.

A "waiting on the user" label, when the org uses one (its `AGENTS.md` says so), is set when the agent stops waiting on the user and removed when answered.
