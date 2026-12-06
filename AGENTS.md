# AGENTS.md: omnidim-mcp-cloud

Rules for anyone changing this repo, people and coding agents alike.

## Guides: check them first

How-it-works guides for this repo are plain Markdown files in `docs/agents/guides/`, one per
area, each named for what it covers. They are not Claude Code skills, so they load only when a task
needs them, and anyone on the team can read them.

**Before you change code or answer a question about this repo, open
`docs/agents/guides/README.md` and read every guide whose "Read it when" matches the task.** For
this repo a guide outranks any workspace or personal skill with a similar name.

A change in an area keeps its guide true in the same PR. A new area gets a new guide:
`docs/agents/guides/<what-it-covers-in-plain-words>.md`: a `# Title`, a
`> **Read this when:**` line saying what it covers and when to read it, then the body. Add its
row to `docs/agents/guides/README.md`. Longer references and scripts go in a folder of the same
name next to it.
Do not add `.claude/skills/` to this repo.

## What this repo is

The hosted FastAPI service behind `mcp.omnidim.io`. It is an OAuth 2.1 authorization server for MCP clients (Claude, ChatGPT, Grok Build and others) plus a Streamable HTTP MCP transport.

[omnidim-mcp-server](https://github.com/Omnidim/omnidim-mcp-server) is the npm stdio variant. The two serve the same tools from the same spec, so a tool rule changed here changes there too.

## Run the checks

```bash
docker compose up -d postgres
uv sync --extra dev
uv run alembic upgrade head
uv run ruff check . && uv run mypy app && uv run pytest
```

CI runs the same four steps. Every one passes before a change reaches `main`.

## Tests

- Every behavior change ships with a test. Tests live in `tests/`.
- Endpoint tests use `httpx.AsyncClient` with `ASGITransport(app=create_app())`.
- A new endpoint adds a happy-path test, an auth-failure test and a malformed-input test.
- `alembic upgrade head` succeeds from an empty database. A migration that removes a column adds a downgrade test.

## Where the tools come from

- `app/_generated/tools.py` is generated from the [published OpenAPI spec](https://docs.omnidim.io/openapi.yaml) by `scripts/regen.py`. Never edit it by hand. Change the spec or the generator.
- Each operation's `x-mcp` block sets its tool title, hints and visibility. Operations that share `merge: {tool, action}` become one tool with an `action` field. `scripts/regen.py` builds it and `app/services/dispatcher.py` routes each action, with no code change here.
- `internal-openapi.yaml` holds operator-only operations that the public spec leaves out. The regen stops if one of them also appears in the public spec.
- Playbooks (`readGuide`, MCP prompts) and `omnidim://` guides are markdown files in [Omnidim/skills](https://github.com/Omnidim/skills). Edit them there, never in `app/vendor/omnidim-skills/`. The `skills-sync` workflow copies them in.

## Architecture rules

These change only by an explicit decision, recorded in `docs/adr/`.

- **Stateless app servers.** All state is in Postgres. No in-memory token caches, no session affinity, no local files.
- **Own database.** Never share a database with the backend API, so a bug here cannot take calls down.
- **No plaintext secrets at rest.** Access tokens, refresh tokens, authorization codes and client secrets are stored as SHA-256 hashes. The upstream API key a grant uses is stored encrypted.
- **PKCE S256 only.** A database CHECK constraint refuses `plain`.
- **JSON logs.** structlog with a stdlib bridge, so uvicorn, gunicorn and SQLAlchemy logs share one format.

## Code

- Type hints everywhere. `mypy --strict` runs in CI.
- Parse request bodies and upstream responses into typed models where they enter. Code inside trusts them.
- Queries use SQLAlchemy. `session.execute(text("SELECT ..."))` is fine when the SQL reads better.
- No comments. Put the why in a name, a test, an ADR or the commit message.
- User-facing strings (errors, discovery documents, README) carry no marketing words and no em dashes. Every URL in them must exist: API keys are at `https://omnidim.io/api-management`, authentication docs at `https://docs.omnidim.io/docs/get-started/authentication`.

## Pull requests and releases

- PRs are squash-merged, so the PR title becomes the commit and the changelog line. Write it as a conventional commit a user can read: `feat:` lands under Added, `fix:` under Fixed, `perf:` under Changed. `ci`, `test`, `build`, `docs`, `chore` and `refactor` stay out of the changelog. The `pr-title` check refuses other formats.
- Mark a breaking change with `!` (`feat!:`) and say how to migrate in the PR body.
- Never edit `CHANGELOG.md`, a version number or a `v*` tag by hand. release-please writes all three.
- Merging the release PR deploys to production. The flow is in `docs/adr/0001-release-and-deploy.md`.
- Migrations stay compatible with the previous app version, which keeps running during a deploy.
