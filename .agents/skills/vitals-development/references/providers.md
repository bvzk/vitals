# Provider integration reference

## Garmin

- Use the official Garmin Connect Developer Program Health API for all-day health/body data and Activity API for workout data.
- Access requires an approved Garmin application; commercial use may require a license.
- Support Garmin's documented push or ping/pull architecture. Acknowledge webhooks quickly, validate authenticity per gated documentation, enqueue processing, and deduplicate deliveries.
- Request only required feeds: body composition, daily summaries, heart rate/HRV where available, sleep, stress, Body Battery, and activities.
- Map unavailable values to missing fields and retain provider provenance.
- Until approved documentation and credentials exist, implement contracts, synthetic fixtures, and documented file import only. Never use Garmin passwords, browser cookies, or unofficial Connect endpoints.

Official entry points:

- `https://developer.garmin.com/gc-developer-program/`
- `https://developer.garmin.com/gc-developer-program/health-api/`

## FatSecret

- Food diary access is user-specific. The official authentication guide currently identifies signed-and-delegated diary requests as OAuth 1.0 only; do not assume OAuth 2.0 client credentials can read a user's diary.
- Use 3-legged OAuth for an existing FatSecret account. Store delegated token and secret encrypted at rest, never in Git or logs.
- Read diary entries by date, normalize numeric strings, sum daily calories/protein/carbohydrate/fat/fiber, and discard unnecessary item-level content.
- FatSecret dates use days since 1970-01-01; apply the user's timezone rules.
- FatSecret's published policy says most user data may not be cached beyond 24 hours unless explicitly listed as indefinitely storable. IDs and auth token/secret are listed; nutrient payload fields are not. Do not persist nutrition history until the applicable agreement/edition or written permission allows it.
- Without confirmed storage rights, fetch on demand with a <=24-hour cache and clearly mark longitudinal FatSecret analytics unavailable.

Official entry points:

- `https://platform.fatsecret.com/docs/guides/authentication`
- `https://platform.fatsecret.com/docs/v2/food_entries.get`
- `https://platform.fatsecret.com/docs/guides/storable-data`

## Credential variables

Use names only in `.env.example`:

```text
GARMIN_CLIENT_ID
GARMIN_CLIENT_SECRET
GARMIN_WEBHOOK_SECRET
FATSECRET_CONSUMER_KEY
FATSECRET_CONSUMER_SECRET
FATSECRET_CALLBACK_URL
PROVIDER_TOKEN_ENCRYPTION_KEY
```

Per-user access tokens belong encrypted in the database, not in process-wide environment variables.
