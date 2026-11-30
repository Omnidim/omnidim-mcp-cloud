# 0001. Merging the release PR is the only way to deploy

## Context

A production deploy must come from a tested, tagged commit. Nobody deploys from a laptop, and CI must never hold standing access to the production host.

## Decision

- release-please keeps one release PR open. Merging it makes `ci.yml` tag `vX.Y.Z` and create the GitHub release. That merge is the deploy approval.
- The `publish` job builds the image on a GitHub-hosted runner and pushes it to GHCR. The production host never builds. It only pulls and restarts.
- The `production` environment accepts only `v*` tags. A tag created with `GITHUB_TOKEN` starts no new workflow run, so `ci.yml` starts `deploy.yml` on the tag with `workflow_dispatch`, the one event that token may start. It then waits, so a failed deploy turns the release run red.
- `deploy.yml` assumes a role that can run one deploy command, for one tag, on one host. Migrate, restart, readiness check and rollback run on the host.
- The deploy job times out at 15 minutes, because the host command times out at 10. A longer run is a stuck poll.
- `InvocationDoesNotExist` is normal for a few seconds after `send-command`. Any other error is real.
- Only the command status decides the result. A failed log fetch must not turn a good deploy red.
- To redeploy a version, run `deploy.yml` by hand on its tag: `gh workflow run deploy.yml --ref vX.Y.Z`.

Staging follows the same shape on every push to the `staging` branch:

- The exact commit that deploys is tested first. A red test means no image.
- The deploy role is assumed only after tests pass, so installs and tests never hold it.
- Postgres runs as a plain container rather than a `services:` block, so the job runs the same on any runner.
- Account, runner and host ids live in GitHub variables, not in this repo.

## Consequences

- A deploy needs a release PR merge by the maintainers team. Nothing else can start one.
- CI never holds an SSH key or a broad cloud role.
- A redeploy of an old version is one command, and works only from v0.14.1 on, the first tag with `deploy.yml`.
