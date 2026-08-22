# Development standards

## Branches and commits

Never develop directly on `main`. Start from an updated `main` and use:

```text
feature/garmin-provider
feature/fatsecret-oauth
fix/sync-idempotency
refactor/provider-contracts
docs/provider-onboarding
test/timezone-aggregation
chore/dependency-updates
hotfix/provider-token-leak
release/v0.2.0
```

Use Conventional Commits such as `feat(garmin): add webhook ingestion` or `fix(sync): deduplicate activities`. Open a pull request into `main`; merge only after review and green CI.

## Secrets

Real values never enter Git. `.env.example` contains names and empty placeholders only. Local values belong in ignored `.env`; production values belong in `/srv/vitals/shared/.env` or a future secret manager. Provider user tokens must be encrypted in PostgreSQL with `PROVIDER_TOKEN_ENCRYPTION_KEY` held outside the database.

Before every commit:

```bash
npm run security:secrets
npm run typecheck
npm run test
npm run build
```

## Garmin onboarding

1. Apply to the official Garmin Connect Developer Program for Health API and Activity API access.
2. Describe Vitals as a self-hosted personal health analytics product and request only the feeds in `SPEC.md`.
3. Review the commercial/license terms and obtain storage/retention authorization.
4. Configure approved credentials only in local/production secret storage.
5. Implement `packages/providers/garmin` using Garmin's gated documentation, synthetic fixtures, webhooks or ping/pull, idempotent provider IDs, and backfill support.

Garmin application access cannot be created from this repository; approval is an external prerequisite.

## FatSecret onboarding

1. Register an application on FatSecret Platform and confirm the selected API edition permits profile food-diary access and Vitals' intended retention.
2. Configure a callback such as `https://vitals.bvzk.io/api/v1/providers/fatsecret/callback`.
3. Use official 3-legged OAuth for the user's existing FatSecret account. Diary methods currently require OAuth 1.0 signed-and-delegated requests.
4. Store the consumer secret outside Git and delegated user token/secret encrypted in PostgreSQL.
5. Fetch food entries by date and aggregate only calories, protein, carbohydrate, fat, and fiber.
6. Do not retain nutrient payloads beyond FatSecret's permitted period until the agreement explicitly allows longitudinal storage.

The official published storable-data policy presently allows indefinite storage only for specified identifiers and auth values, not diary nutrient fields. Resolve this before shipping FatSecret history.
