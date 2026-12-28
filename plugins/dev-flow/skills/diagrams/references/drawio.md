# draw.io visual vocabulary

For every draw.io file: an overview of several systems and the component diagrams in a repo's `docs/diagrams/` (flows inside the docs stay Mermaid). Rule: one SHAPE per ROLE, plus a provider-neutral icon badge. A page must never read as a wall of identical
rectangles. Never use vendor or cloud icons (azure, aws, gcp): a provider can change tomorrow, a broker stays a
broker. Use `../scripts/dd.py` (`Doc`, `box`, `lane`, `edge`, `legend`); it draws the shape, badge, shadow and colours.

## Kinds (role -> shape)

| kind | role | shape |
|---|---|---|
| service | HTTP API or web backend | rounded card, api glyph |
| worker | consumer or background process | hexagon, gear glyph |
| job | scheduler, cron, a job runner's jobs | D shape, clock glyph |
| ui | web frontend | browser window (needs height >= 130) |
| queue | one queue or DLQ | queue shape, lines glyph |
| broker | message broker, topics, Kafka | horizontal cylinder |
| db | database | cylinder (label below) |
| blob | object or file storage | cube (label below) |
| file | file, CSV, document | document shape |
| external | another team's system | cloud, purple |
| saas | third-party platform (a CRM, a payment provider) | cloud, blue |
| device | store device or client app | card, phone glyph |
| idp | identity provider, secrets | pill, key glyph |
| actor | person or role | stick figure (label below) |
| lib | shared PACKAGE only (NuGet, npm) | folder, files glyph |
| pipeline | CI workflow or shell script (its steps, not the code it builds) | chevron, terminal glyph |
| module | internal code component: class, module, repository, gateway, cache | predefined process, code glyph |
| table | database table or entity (not the database) | table with header line, grid glyph |
| note | detail, caveat, list of values | folded note |
| decision | branch in a flow | diamond |
| start / end | flow start or end | terminator |
| webhook | callback | lightning bolt |
| err | error path node | dashed red card |

### Choosing the kind of a step or class (one rule for every diagram)
- A step or handler that runs inside a worker or a job: `worker`. Inside an HTTP API: `service`.
- A class, module, repository, gateway or cache with no process of its own: `module`. `lib` is only for a shared package.
- A table or entity: `table`. `db` is the database itself. A table or db is NEVER a step in a chain: a step that saves or reads (a
  service or worker step) stays in the chain with dark `flow` edges between steps, and the table/db hangs off it with one orange `db` edge.
  Step-to-step edges are always dark `flow`, never orange.
- A queue, subscription or DLQ is always `queue`, on every page. A broker, topic group or Kafka is `broker`.
- A job runner's server or host is a `worker`; the jobs it runs are `job`.
- Each outside system is its own node, by what it is to you (`device`, `saas`, `external`); never merge two of them into one.
- A `note` is never a step of a flow: if an edge enters or leaves it, it is a step (`service`, `worker`, `module` or `err`).

`dim=True` greys a node and dashes its border: not deployed or not running (nothing else; the legend lists it).

## Zones (`lane`)
Coloured header band plus a light tint. Outer cluster/namespace: `k8s` (blue) with the `layers` glyph. Inner
zones: `green` (application), `teal`, `purple`, `orange` (data), `grey`.

## Edges
Orange dotted is only for data access. Config reads, "calls nothing" and unknown callers use `flow` (dim or dashed). A label that starts with
a digit becomes a step badge: write versions as `v1.0.46` and cardinalities as `(1:N)`. A browser (`ui`) edge leaves from the sides, in
the lower two thirds (`ey` between 0.5 and 0.9): the top right corner holds the window buttons. A cloud, diamond or terminator has a text area
smaller than its box: give it room (at least 260 x 130 for a cloud, 280 x 170 for a diamond with 3 lines).
`sync` blue solid (REST), `async` green dashed and animated (event, queue), `db` orange dotted (data access),
`err` red dashed (error, DLQ, callback), `flow` dark dashed (internal step). A label that starts with a digit becomes a
numbered step badge (white on the edge color): use it for the order of a flow.

## Text
Title at most 32 characters. At most 3 body lines of about 42 characters. Longer detail goes in a `note` next to
the node or in a table, never in the node. Use `ref("File.cs Symbol")` for code references, never a line number. Texts in the
org's `language.docs` (`Doc(lang=...)` with the same tag); identifiers as in the code.

## Layout
Flow left to right, top to bottom. At most 25 nodes per page (split the page otherwise). At least 50 px between
nodes where edges pass. Edges never cross a node: use `sa`/`sb` sides or `ex/ey/tx/ty` anchors plus waypoints
(`pts=`); several edges that run in parallel get their own lane (distinct x or y waypoints). Edges are always
declared with the anchors in the real frame: dd.py corrects the rotated anchors of `broker`.
Every page gets `d.legend(...)` (it lists only the kinds used on that page) in free space.

## QA (always)
Render, then open the PNG of EVERY page and look: overlapping text, text clipped by a shape, a label sitting on a
shape, arrows ending in the wrong place or on the wrong side, edges through nodes, empty giant boxes, legend inside
the page. Fix and render again. `save()` warnings about overlaps and edges through boxes must be explained or fixed.

## Learned the hard way
- A `db` or `blob` node has its label BELOW the shape: edges enter and leave from the sides, never the bottom.
- A lane header band hides arrowheads and labels that cross it: route edges around the header or end them inside the lane.
- Keep a numbered step on the same number in every page and in the flow doc it comes from; a flow doc with several Mermaid blocks keeps the numbering of its step table.
- A CI pipeline or a shell script is a `pipeline` node (chevron, terminal glyph), not a `worker`.
- `save()` also warns about a box sitting on a zone header, two edges running on the same segment and gaps in the step numbers of a page; texts are HTML-escaped (only `<br>`, `<b>`, `<i>` and `<font>` pass), and `ref()` shortens a long path to its last segments.
