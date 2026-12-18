# Server icon and favicon

> **Read this when:** an MCP client shows no logo or an old logo for OmniDimension, or you change `app/routes/icons.py`, `app/static/` or `serverInfo`.

All guides: [README.md](README.md).

## What the server offers

| Route or field | What it returns |
|---|---|
| `/favicon.ico` | The 32x32 icon from `omnidim.io/favicon.ico` |
| `/apple-touch-icon.png` | The 180x180 PNG from `omnidim.io/apple-icon.png` |
| `serverInfo.icons` | One entry that points at `/apple-touch-icon.png` on this server's own origin |
| `icons` in `/.well-known/mcp/server-card.json` | The same entry as `serverInfo.icons`, from `server_icons()` |

Both routes need no sign-in and are cached for one day. `serverInfo` goes out in the `initialize` reply and in `_meta` of every 2026-07-28 reply.

## Claude uses none of these

Claude shows the favicon of the root domain, `omnidim.io`, through Google's favicon service. User reports in [anthropics/claude-ai-mcp#152](https://github.com/anthropics/claude-ai-mcp/issues/152) and [#838](https://github.com/anthropics/claude-ai-mcp/issues/838) say it ignores `serverInfo.icons` and the favicon of the MCP host. Anthropic has not documented this. To change the logo in Claude, change the favicon of `omnidim.io`.

## Check it in production

```bash
curl -sI -X GET https://mcp.omnidim.io/favicon.ico
curl -sL -o /dev/null -w "%{http_code}\n" "https://www.google.com/s2/favicons?domain=mcp.omnidim.io&sz=64"
curl -sL -o /dev/null -w "%{http_code}\n" "https://www.google.com/s2/favicons?domain=omnidim.io&sz=64"
```

The first and third return 200. The second returns 200 only after Google fetches the icon again.

To change the logo, replace both files in `app/static/`. If the PNG size changes, update `sizes` in `server_icons()`. A test compares the two.

## Decisions

- 2026-12-18: the server card lists the same icon as `serverInfo`, because agent-readiness scanners and registries read the card and showed a bare entry without it.
- 2026-12-17: serve the files from this server, not a link to `omnidim.io`, because the MCP spec tells clients to accept icons only from the server's own origin.
