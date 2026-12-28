# Mermaid in repo docs

Flows live in the docs as Mermaid blocks, beside the text that explains them, so they change in the same PR as the code.

## Rules for every block

- `flowchart LR` for flows and overviews; `sequenceDiagram` for protocols and round trips across systems; `stateDiagram-v2` for state machines.
- One `subgraph` per actor or lane (caller, this service, stores and brokers, a downstream system), or per phase when one actor owns the whole flow.
- Node ids are short and semantic (`d5`, `s14`, `t_pay`), unique in the block, never a reserved word (`end`, `graph`, `style`, `class`). Labels always in double quotes: `s4["4 Save request"]`.
- Shapes: own code `["…"]`, decision `{"…"}`, store `[("…")]`, topic or queue `[/"…"/]`, an outside system or start and end `(["…"])`.
- A node carries its step number and a short name (6 words at most). Detail, payloads, rules and the code reference go in the table under the block, so the diagram stays readable and easy to edit.
- An edge carries the step number of the node it leads to (`-->|5|`); decision branches carry `yes` and `no`; labels only with `|…|`.
- Error paths: dashed `-.->|no E1|` to an `E<n>` node, and every dashed edge listed in one `linkStyle <indexes> stroke:#c62828,stroke-width:2px,color:#c62828` line. Edge indexes count from 0 in the order edges appear; `a & b --> c` counts one edge per pair.
- A store link has no direction: `s4 --- db`.
- At most 25 nodes per block. Over that, split by phase or by destination into several blocks, each with its own table.
- Each block is followed by a `| Step | What happens | Code |` table (a file and a symbol, never a line number): one row per numbered node or edge, `E<n>` rows for errors, `—` or `?` where the code does not show it.
- No versions, no secret values, no hosts with credentials.
- With `mmdc` on the PATH, render each block once to catch syntax errors; without it, read the block back for unbalanced quotes and brackets.

## Example: a flow with a decision and an error path

```mermaid
flowchart LR
  subgraph caller["Shop"]
    c1(["Checkout"])
  end
  subgraph api["orders-api"]
    s2["2 Validate order"]
    d3{"3 In stock?"}
    s4["4 Save order"]
    s5["5 Publish OrderPlaced"]
  end
  subgraph data["Stores and brokers"]
    db[("Orders DB")]
    t_ord[/"orders topic"/]
  end
  e1(["E1 409 Out of stock"])
  c1 -->|2| s2 --> d3
  d3 -->|yes| s4 --> s5
  d3 -.->|no E1| e1
  s4 --- db
  s5 -->|5| t_ord
  linkStyle 4 stroke:#c62828,stroke-width:2px,color:#c62828
```

| Step | What happens | Code |
|---|---|---|
| 2 | The order body is validated: lines, quantities, address | `src/Orders/Validate.cs` `ValidateOrder` |
| 3 | Stock is checked for every line | `src/Orders/Stock.cs` `Check` |
| 4 | The order is saved with status Placed | `src/Orders/Repo.cs` `Save` |
| 5 | `OrderPlaced` goes to the orders topic | `src/Orders/Publisher.cs` `Publish` |
| E1 | A line out of stock answers 409 with the line ids | `src/Orders/Stock.cs` `OutOfStock` |
