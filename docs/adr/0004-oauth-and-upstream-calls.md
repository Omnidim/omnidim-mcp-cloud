# 0004. How the server stores credentials and calls the API

## Context

This service holds OAuth grants for many users and calls the OmniDimension API on their behalf. A leak, a confused redirect or a stale grant has real cost.

## Decision

- **Hashes, not a slow hash.** Tokens, codes and client secrets are 48-byte `token_urlsafe` values, about 256 bits. SHA-256 is enough: brute force is not the threat. Lookups go by hash, and secrets compared in code use `hmac.compare_digest`.
- **The upstream API key is encrypted at rest**, because the server must send it upstream on every tool call.
- **No `software_statement`.** RFC 7591 section 3.1.1 requires verifying its signature, and the server has no trusted issuer to verify against, so registration refuses it.
- **A client can identify itself with an HTTPS URL** (OAuth Client ID Metadata Document). The server reads the document from public addresses only, refuses redirects and never falls back to an old copy. Dynamic registration stays for clients that use it. Rules and limits are in the [sign-in guide](../agents/guides/client-sign-in-with-a-metadata-url-or-registration.md).
- **Local revocation commits first.** Revoking a grant commits locally, then revokes the upstream key as a best effort with a short retry. An upstream failure never leaves a grant usable here.
- **Every redirect back to the client carries `iss`** (RFC 9207), so a client can bind the response to this issuer.
- **Path values are percent-encoded.** A `../` or `?` in an argument must not reach an endpoint outside the tool surface.
- **Header arguments are applied before the credential**, so no argument can replace the `Authorization` header.
- **Upstream error bodies stay out of tool results**, because they can carry stack traces. A tool whose 5xx response is actionable for the user opts in with `relay_server_errors`.
- **Old tool names stay callable but unlisted** after a merge, so clients built before it keep working.

## Consequences

- A database dump exposes no usable token.
- Changing the upstream key cipher needs a re-encryption migration.
