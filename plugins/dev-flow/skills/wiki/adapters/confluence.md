# Confluence adapter

Read-only. Through the official Atlassian (Rovo) MCP server, the one the Jira adapter uses, in the org's `.mcp.json` (default `atlassian`) or a claude.ai connector, as the source's `server` names it (`claude_ai_<name>`, G142). The site and cloud ID are in the org's `CLAUDE.local.md`; if missing, `getAccessibleAtlassianResources` lists them. If the server is not connected, tell the user to run `/mcp` and authenticate it. The names below were checked against the live server on 2026-12-21; when one is missing, pick by purpose from the server's list. Never call a tool that creates, edits or comments.

| Operation | Recipe |
|---|---|
| `search` | `searchConfluence` with `cql`: `text ~ "<terms>"`, `AND space IN (<keys>)` when the org's `CLAUDE.local.md` names spaces, `ORDER BY lastmodified DESC`. Return title, space, last update and link. |
| `read` | `getConfluenceContent` with `contentUrl` for a link or `contentId` for an id, `content_format: markdown` and `detail: full`. Return the title, the last update, the body and the link. |
