# Confluence adapter

Read-only. Through the official Atlassian (Rovo) MCP server, the one the Jira adapter uses, in the org's `.mcp.json` (default `atlassian`) or a claude.ai connector, as the source's `server` names it (`claude_ai_<name>`, G142). The site and cloud ID are in the org's `CLAUDE.local.md`; if missing, `getAccessibleAtlassianResources` lists them. If the server is not connected, tell the user to run `/mcp` and authenticate it. The names below were checked against the live server on 2026-12-21; when one is missing, pick by purpose from the server's list. Never call a tool that creates, edits or comments.

| Operation | Recipe |
|---|---|
| `search` | `searchConfluence` with `cql`: `text ~ "<terms>"`, `AND space IN (<keys>)` when the org's `CLAUDE.local.md` names spaces, `ORDER BY lastmodified DESC`. Return title, space, last update and link. |
| `read` | `getConfluenceContent` with `contentUrl` for a link or `contentId` for an id, `content_format: markdown` and `detail: full`. Return the title, the last update, the version (`metadata.version.number`), the body and the link. |
| `changed` | `searchConfluence` with `cql`: `id IN (<ids, comma-separated>) AND lastmodified > "<YYYY-MM-DD>"` and `limit: 100`, following `cursor` while `hasMore`. Send at most 100 ids per call: a list of 311 fitted the 4,096-character CQL but the search service refused it (400, checked on 2026-12-21), while 100 passed. It returns only the pages that changed, with the last update but no version number; `diff` gives the current version. |
| `diff` | `executeRead` with `name: listConfluenceContentVersions` and `inputs: { contentId, limit: 1 }` for the current version, then `executeRead` with `name: diffConfluenceContentVersions` and `inputs: { contentId, from_version, to_version }` (markdown). Return the patch, the counts and `compareUrl`. Both names come from `discover` (G131). |
