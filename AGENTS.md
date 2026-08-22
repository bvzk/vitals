# Vitals agent rules

Use the repo-local `vitals-development` skill for every implementation, provider integration, database, security, CI/CD, or release task.

Non-negotiable rules:

- Never commit credentials, tokens, cookies, session files, private keys, personal health exports, production database dumps, or real provider payloads.
- Use placeholders only in `.env.example`. Store local secrets in ignored `.env`; production secrets live in `/srv/vitals/shared/.env` or an approved secret manager.
- Never print secrets in commands, logs, tests, fixtures, screenshots, comments, issues, commits, or chat output. Redact provider responses before sharing.
- Use official provider APIs and documented export/import paths. Do not implement credential scraping or reverse-engineered private Garmin/FatSecret endpoints.
- Preserve the raw/imported → normalized → derived separation and treat missing data as `null`, never `0`.
- Work from a named branch: `feature/`, `fix/`, `refactor/`, `docs/`, `test/`, `chore/`, `release/`, or `hotfix/`. Do not develop directly on `main`.
- Require passing typecheck, tests, build, secret scan, and migration review before merge.
- Keep commits focused and use Conventional Commits.

Read `.agents/skills/vitals-development/SKILL.md` for the full workflow.
