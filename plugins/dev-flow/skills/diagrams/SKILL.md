---
name: diagrams
description: Diagram conventions - Mermaid for flows inside docs, draw.io for overviews and component diagrams, one shape per role with no vendor icons, a legend on every page, and a rendered PNG looked at before it is done. Use whenever drawing, redrawing or reviewing a diagram for a repo's docs, a wiki or a plan.
---

# Diagrams

Defaults where the repo or the org's docs norm (`<org folder>/.claude/templates/repo-docs.md`) set nothing; an existing diagram's style wins when you extend it. Never delete or move a diagram the team made: add beside it, or redraw it after a yes.

## Which format

| What | Format | Where |
|---|---|---|
| A flow, a protocol, a state machine | Mermaid, in the doc that explains it | the repo's docs (a flow reference, the architecture reference) |
| A deployable's components, one page per flow | draw.io with a PNG per page | `docs/diagrams/<component>.drawio` and `<component>-pN.png` in the repo |
| An overview of several systems or repos | draw.io with a PNG | the wiki, as its rules say, or the org folder |

Mermaid changes in the same PR as the code and needs no tool; draw.io is for what needs a picture people look at. In a client repo in local-only mode, a diagram follows the docs: its path goes in `.git/info/exclude` first.

## Mermaid

Read `references/mermaid.md`: the shapes, the numbered steps, the dashed red error paths, 25 nodes per block at most, and the `| Step | What happens | Code |` table under each block.

## draw.io

Read `references/drawio.md` before drawing: one shape per role (service, worker, job, queue, broker, database, external system and the rest), a small provider-neutral glyph, never a vendor or cloud icon (a provider can change, a broker stays a broker), zones as tinted lanes, edges coloured by meaning, short texts, 25 nodes per page at most, and a legend of what the page uses.

Write it with `scripts/dd.py` in this skill's folder (Python standard library only; `--help` prints its usage):

```python
import sys; sys.path.insert(0, "<this skill's folder>/scripts")
from dd import Doc, ref, grid
d = Doc("orders-api: P1 place an order", subtitle="<repo> @ <short sha>", lang="<language.docs>")
...
d.legend(x, y)
d.save("<repo>/docs/diagrams/orders-api.drawio")   # writes orders-api-p1.png beside it
```

- Texts in the org's `language.docs` (`org.yaml`; a missing key is `en`), the same tag as `lang`; identifiers as in the code. No secrets, hostnames or IPs, as in any doc.
- `save()` renders each page with the `drawio` CLI (the draw.io desktop app; `DRAWIO` names another binary). With no CLI it says so: export through the drawio plugin's skill when it is installed, else tell the user what to install.
- `save()` prints warnings (overlaps, an edge through a box, a box on a zone header, gaps in the step numbers): fix each one or say why it stays.
- **Look before you say it is done.** Open every page's PNG with Read and check: overlapping or clipped text, labels on shapes, edges through nodes or ending on the wrong side, empty giant boxes, the legend inside the drawing. Fix and render again. When redrawing, every name, number and code reference of the old diagram is in the new one, or its removal is said.

## Keep them true

A diagram is a claim like any doc: each box and edge comes from the code or config, with its file and symbol in the step table or `ref()`, never a line number. The doc that holds a Mermaid block, and the reference that links a draw.io page, change in the same PR as the behaviour they draw.
