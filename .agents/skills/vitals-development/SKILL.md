---
name: vitals-development
description: Enforce Vitals engineering, Git branching, secret-handling, provider-adapter, database, testing, CI/CD, and release standards. Use for every change to the Vitals repository, especially Garmin or FatSecret integration, health-data processing, migrations, deployment, security review, pull requests, and releases.
---

# Vitals Development

## Start safely

1. Read `AGENTS.md`, `SPEC.md`, and the relevant code before changing anything.
2. Confirm the worktree state and preserve unrelated user changes.
3. Create or use a branch matching the change:
   - `feature/<kebab-case>` for product work.
   - `fix/<kebab-case>` for defects.
   - `refactor/`, `docs/`, `test/`, or `chore/` for non-feature work.
   - `hotfix/` only for urgent production fixes; `release/v<semver>` for release preparation.
4. Never implement directly on `main`. Keep commits focused and use Conventional Commits.

## Protect secrets and health data

- Never add real secrets or sensitive data to Git, including API credentials, OAuth tokens, passwords, cookies, private keys, Garmin session files, FatSecret delegated tokens, health exports, provider payloads, logs, database dumps, or screenshots.
- Use empty placeholders in `.env.example`; use ignored `.env` locally and `/srv/vitals/shared/.env` or an approved secret manager in production.
- Read secrets from environment variables at runtime. Never hardcode, echo, serialize, expose to the browser, include in errors, or persist in sync payload logs.
- Encrypt provider tokens at rest with an application encryption key stored outside the database. Store only metadata needed for rotation/revocation in ordinary columns.
- Use synthetic fixtures. Redact identifiers and measurements in diagnostics. Run `npm run security:secrets` before every commit.
- If a secret enters Git, stop, revoke/rotate it, purge Git history as appropriate, and document the incident without reproducing the value.

## Integrate providers

- Read `references/providers.md` completely before Garmin or FatSecret work.
- Use official APIs or documented exports only. Do not scrape login pages, replay browser cookies, or use reverse-engineered private endpoints.
- Keep provider behavior inside `packages/providers/<provider>` behind core interfaces. Core code must not import provider-specific response types.
- Persist raw/imported, normalized, and derived data separately. Make sync idempotent using provider IDs and stable unique constraints.
- Treat absent metrics as missing. Never convert missing data to zero. Aggregate dates in the user timezone and store timestamps in UTC.
- Record consent scope, sync cursor/window, retention class, provenance, and deletion/revocation state.
- Do not broaden OAuth scopes beyond the metrics required by `SPEC.md`.

## Deliver changes

1. Add tests for normalization, idempotency, missing fields, timezones, retries, and rate limits.
2. Review migrations for reversibility, indexes, constraints, retention, and exposure of sensitive columns.
3. Run `npm run security:secrets`, `npm run typecheck`, `npm run test`, `npm run build`, and `docker compose config`.
4. Update `.env.example` and docs with variable names only, never values.
5. Open a pull request into `main`; require green CI and review. Deploy only through GitHub Actions.

## Stop conditions

Stop and request direction when official API access, provider terms, retention rights, OAuth scopes, consent language, or credential storage requirements are unclear. Do not substitute an unofficial API to unblock delivery.
