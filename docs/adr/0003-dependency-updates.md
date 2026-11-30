# 0003. Dependabot batches weekly and auto-merges only non-major bumps

## Context

One PR per package per week buries reviewers. Packages that must move together fail when split. CI passing does not mean a major upgrade is wanted.

## Decision

- Dependabot opens one grouped PR per week per ecosystem. Majors are grouped separately, so one major cannot hold back the routine bumps.
- `dependabot-auto-merge.yml` auto-merges non-major groups only. `fetch-metadata` reports the highest bump in a group, so a group with one major waits for a person.
- Auto-merge waits on the required checks and never overrides a red one.

## Consequences

- Routine bumps land without a person. Majors always get a review.
- Branch protection with required checks is what makes this safe, not the workflow.
