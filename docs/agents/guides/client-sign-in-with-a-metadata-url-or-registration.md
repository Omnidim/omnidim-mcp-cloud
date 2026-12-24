# How an MCP client identifies itself at sign-in

> **Read this when:** An AI app cannot start sign-in ("unknown client_id", "client metadata document ...", "redirect_uri does not match"), someone asks about CIMD, Client ID Metadata Documents, dynamic client registration (DCR) or the app name or verified host on the consent page, `/authorize` answers 429 or 503, or you change `app/services/client_metadata.py`, `app/services/authorize.py`, `app/services/authorize_limit.py` or `/register`.

A client names itself in one of two ways. Both end as a row in `oauth_client`, so consent, `/token`, refresh, revocation and `/mcp` treat them the same.

| | Metadata URL (CIMD) | Registration (DCR) |
|---|---|---|
| `client_id` | an HTTPS URL the client owns | a random string from `POST /register` |
| Who uses it | Claude, Claude Code, ChatGPT, VS Code | clients without a metadata document |
| Name and redirect addresses | read from the document at that URL | sent to `/register` |
| Redirect check | exact match, except the port of a loopback address | exact match |
| Name on the consent page | `client_name` from the document | the registered name |
| `verified_host` for the consent page | the host of the URL, such as `claude.ai` | null |

A `client_id` that contains `://` is a metadata URL. Clients choose this way when `/.well-known/oauth-authorization-server` has `"client_id_metadata_document_supported": true` and lists `none` in `token_endpoint_auth_methods_supported`.

## What happens on `/authorize` with a metadata URL

1. The URL must start with `https://`, be at most 512 characters, be in its normal form, and have a path. The host may hold only letters, digits, dots and hyphens, so an international name must be in its `xn--` form. A user, a port or a fragment is refused.
2. If the saved row is still inside its cache time, no request goes out.
3. The host is resolved to IPv4, on threads used for nothing else. Every address must be public, or the sign-in is refused. The request goes to the address that was checked, and the certificate is verified against the host name.
4. The whole fetch has 5 seconds and 5120 bytes. Only HTTP 200 with the type `application/json` or `application/<name>+json` counts. Redirects are not followed, and the server's own proxy settings are not used.
5. The document must be JSON with a `client_id` equal to the URL, a `client_name` of 1 to 100 visible characters, and at least one redirect address that is https or loopback http. It must not hold a `client_secret`. It must allow `none` in `token_endpoint_auth_method` or `token_endpoint_auth_methods_supported`.
6. The name and redirect addresses are saved in `oauth_client`. `metadata_json.metadata_expires_at` holds the end of the cache time.

Any failure in these steps answers 400 with `{"error": "invalid_client", "error_description": "<what is wrong>"}` and never redirects. A redirect address that is not in the document answers `invalid_request`.

**Limits on `/authorize`.** Both answer `temporarily_unavailable` with `Retry-After: 60`.

| Limit | Answer | Counted |
|---|---|---|
| 60 requests a minute from one address, for every kind of client | 429 | in Postgres, table `oauth_authorize_attempts`, over all app processes |
| 16 host lookups at once, 8 running and 8 waiting | 503 | per app process |

The address is the `X-Real-IP` header, or the connection's own address when there is no such header. Only a hash of the address is saved, and the purge job deletes it after a day.

**A NUL character** in any text the server would save or look up answers 400 `invalid_request`, on every route.

**Cache time** is the document's `Cache-Control: max-age`, at most 1 hour. Without a `max-age`, or with `no-store`, `no-cache` or `private`, the document is read on every sign-in. A failure is never saved, and an expired copy is never used in its place.

**Existing sign-ins** do not depend on the document. `/token` and `/mcp` use the saved row, so a client whose document goes offline keeps its tokens and only new sign-ins fail.

## Check it

```bash
curl -s https://mcp.omnidim.io/.well-known/oauth-authorization-server | grep -o '"client_id_metadata_document_supported":true'
claude mcp add --transport http omnidim https://mcp.omnidim.io/mcp
claude mcp login omnidim
```

The sign-in address Claude Code opens has `client_id=https%3A%2F%2Fclaude.ai%2Foauth%2Fclaude-code-client-metadata`. The log has `client_metadata_document_fetched`, or `client_metadata_document_refused` with the `reason`. `authorize_rate_limited` marks a request over the address limit.

## Deploy it

Migration `0007_client_id_url_length` changes the type of five `client_id` columns while the previous version still answers. In each app process, the first requests that reuse a database connection from before the migration fail with a server error and `InvalidCachedStatementError` in the log. The process then recovers by itself, and a process started after the migration never has the error. So a deploy can show a few of these between the migration and the restart, on any route that reads these tables. Migration `0008_authorize_attempts` only adds a table.

## Turn it off

Remove `client_id_metadata_document_supported` from `app/routes/wellknown.py`. Clients go back to registration once their copy of the metadata expires (1 hour). Tokens already issued keep working. Leave migration `0007_client_id_url_length` in place: its downgrade fails while a `client_id` longer than 64 characters exists.

To change a limit, edit `MAX_ATTEMPTS` in `app/services/authorize_limit.py` or `MAX_LOOKUPS` in `app/services/client_metadata.py`. Setting `MAX_ATTEMPTS` very high turns the address limit off.

## Decisions

- 2026-12-24: The few errors from migration 0007 are accepted. The version that runs during the migration already holds its prepared statements, so nothing in the new version can prevent them, and they clear by themselves.
- 2026-12-24: The host is limited to letters, digits, dots and hyphens, because the consent page shows it as the app's origin.
- 2026-12-24: The internal consent endpoint returns the host as `verified_host`, apart from `client_name`. A registered client picks its own name, so a host inside the name proves nothing. Only a metadata URL shows who controls the host.
- 2026-12-24: Host lookups have their own 8 threads, apart from tool calls. A lookup keeps its place until its thread ends.
- 2026-12-24: At 16 lookups the next one is refused at once, because a longer queue would pass the 5 second limit anyway. Clients with a fresh saved copy and registered clients need no lookup.
- 2026-12-24: 60 `/authorize` requests a minute from one address. One person's sign-in is one request, so an office that shares an address does not reach it, and it is far above normal traffic.
- 2026-12-24: The address limit is counted in Postgres, because app servers are stateless and several processes answer.
- 2026-12-24: The NUL answer lives in one error handler (`app/errors.py`) on the database error, so no route needs its own check.
- 2026-12-24: The saved copy lives in Postgres, not in memory, because app servers are stateless.
- 2026-12-24: IPv4 only. IPv6 has several forms that embed a private IPv4 address, and every known client document is on IPv4. A host with only IPv6 is refused.
- 2026-12-24: The first resolved address is used, with no retry on the others. The user can start sign-in again.
- 2026-12-24: Only port 443, so a `client_id` cannot be used to probe other ports.
- 2026-12-24: "Does not resolve" and "resolves to a private address" give the same error, so the endpoint does not reveal internal names.
- 2026-12-24: Any port matches for loopback redirects of metadata URL clients, because native apps pick a free port at each sign-in (RFC 8252 section 7.3). Registered clients keep the exact match, since they register the port they use.
- 2026-12-24: A document that offers `none` beside `private_key_jwt` is accepted and used with `none`. ChatGPT's document is like this. PKCE protects the code.
- 2026-12-24: Unknown fields, extra grant types and unusable redirect addresses in a document are ignored, because real documents describe the client for every server it talks to.
- 2026-12-24: `/authorize` never redirects on an error, because any caller can choose a redirect address through registration or a document (RFC 9700 section 4.11.2).
