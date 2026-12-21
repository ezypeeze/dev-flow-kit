# Sync a wiki with its sources

Check what a wiki says against the team's sources it cites (a Confluence page, a Notion page), fix what drifted and notice what is new, a little at a time (G154). Sources are only read. The wiki changes only after the user's yes, and the wiki's own rules (its `AGENTS.md`) win on form: how it records a divergence, where candidates go, its keys.

## 1. Scope

- The notes: the whole wiki, a folder or a note, as the user says. Skip generated notes (the wiki's marker, such as `generated: true`): their script owns them.
- For each note: the source references an adapter reads (a link, `<adapter>:<id>` or a bare id; SKILL.md, Team sources), the version each one pins when the wiki pins one (`confluence:123@v8`, or the wiki's own form), the date it was last checked (`verified`, or the wiki's key), and whether it also cites sources the sync cannot check (code, a person, a ticket). Read the list as the wiki writes it, quoted or not: an unquoted list read as empty counts a note wrongly.
- The previous sync: the wiki's log entry for it, when the wiki keeps a log.

## 2. What changed, before reading anything

- A source whose adapter has `changed`: one call over all its ids in scope, since the oldest check date among them (batched as the recipe says). A page changed for a note when it changed after that note's check date.
- A source without `changed`: `read` each page and compare its last update with the note's date. It is slower: with more than about 30 pages, say how many before starting.
- A page that is gone or cannot be read is a finding, never a silent skip.
- A note whose pages did not change is confirmed as it is: nothing to propose, and step 5 says whether its check date moves.

## 3. Check the facts, on the changed pages only

Up to 10 notes per run, the oldest check first; the user may ask for more.

- With `diff` and a pinned version: the diff from the pinned version to the current one; when the current version is the pinned one, the page was already read and there is nothing to check. With `diff` and no pin: the base is the last version created on or before the note's check date (the version list gives each date). Otherwise `read` the page.
- Each claim of the note that the page covers is **confirmed**, **outdated** (the page now says something newer), **contradicted**, or **gone** from the page.
- A claim that came from elsewhere (the code, a person, a meeting) is not corrected by the page: when the page contradicts it, record the divergence the wiki's way, with both versions and their sources, and leave the choice to the user (SKILL.md, Search first).
- For each note, the proposal: the line now, the line proposed, the evidence (the diff hunk in one sentence and the page's link, or the recipe's compare link).
- Never copy from a page what never goes in a wiki (SKILL.md, Write): internal hostnames and service URLs, IPs, names of secrets or service accounts, personal data, values that change such as versions and counts. Write the fact ("each environment has its own secrets vault") and link the page.

## 4. Find what is new

From the changed pages only: systems, integrations, flows and contracts the wiki has no note for and does not mention (search note names, aliases and the index).

- Up to 5 candidates per run, each with what it is in one line, the page, and the note it relates to.
- They go to `$DEVFLOW_NOTES` as to confirm (where the wiki's rules say, else its inbox or a new note there); none becomes a wiki note without the user's yes. No notes store: list them in the report only.

## 5. Report, then save

The report, in the wiki's language: the counts (notes in scope, pages, changed, unreadable), each changed note with its findings and proposals, the candidates, and the notes left for the next run. Then wait for the user's yes: all, some, none, or their own wording.

After the yes:
1. Each approved note: its edit and its pin moved to the version it was checked against; one commit per note.
2. The notes with no change: their pin when it was missing or behind, in one commit.
3. The check date moves to today only on a note whose every source was checked in this run. A note that also cites code, a person or a ticket keeps its date, since the sync did not check those; its pins say which page versions were read.
4. The candidates written to the notes store.
5. The log entry in the wiki's format, with the counts, and the index line of any note whose summary changed.

Save as SKILL.md says (Save, History); a pre-commit hook that refuses is fixed, never skipped.

## Rhythm

Once a week by hand is enough to grow the wiki slowly. Within a session `/loop` can repeat it; the kit runs no scheduler of its own (G18).
