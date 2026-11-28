# Garmin MCP

Read-only Garmin Personal API tools for local stdio clients and an authenticated remote Streamable HTTP server. The remote server uses Auth0 RS256 JWTs, verifies the exact owner and ChatGPT client, and requires `health:read` before any tool runs. It uses the existing Vitals VPS and does not change the dashboard or database.

## Local setup

From the repository root:

```sh
python3.12 -m venv .venv-garmin
source .venv-garmin/bin/activate
pip install -r apps/garmin-mcp/requirements.txt
python apps/garmin-mcp/server.py
```

Keep the Garmin key in `~/.config/garmin/connect-personal-api-key`. For a custom location, set `GARMIN_API_KEY_FILE`. Set `GARMIN_TOKEN_CACHE_FILE` to select the SDK bearer cache location. Neither belongs in Git. A stdio client's PATH must include the virtual environment's `bin` directory.

For remote HTTP, configure the variables in `.env.example`, then run `python apps/garmin-mcp/remote.py`. Never serve `server.py` as an unauthenticated HTTP endpoint.

## Tools

| Tool | Purpose |
| --- | --- |
| `get_hrv` | Normalized nightly HRV, milliseconds |
| `get_sleep` | Sleep stages, seconds, score and overnight measurements |
| `get_health_data` | All supported date-based metrics, SDK fields and units |
| `get_activity` | Activity details or workouts by numeric activity ID |
| `get_reference_data` | Activity types, heart rate zones and current profile settings |
| `summarize_health` | Count, sum, mean, min and max of a numeric dotted field |
| `compare_health_periods` | Absolute and percentage changes in means |

`get_health_data` accepts `hrv`, `sleep`, `heart_rate`, `resting_heart_rate`, `stress`, `body_battery`, `steps`, `spo2`, `weight`, `vo2_max`, `fitness_age`, `activities`, `hydration`, `nutrition`, `daily_summary`, `sleep_detail`, `hrv_detail`, `weight_goals`, `wellness_activities`, `menstrual_cycle` and `menstrual_day`.

Dates are inclusive `YYYY-MM-DD`. An omitted start date means today in `APP_TIMEZONE`, which defaults to Europe/Lisbon. An omitted end date means the start date. Requests cover at most 366 days, split internally into 28-day chunks. Daily-detail metrics cover at most 31 days. Older history remains accessible through successive windows. Activity pagination returns `next_offset`; continue until it is null.

Use `daily_summary` for calories, respiration, floors and intensity minutes. Resting heart rate is bpm. Weight remains in Garmin's source units. Aggregation does not infer or convert units. Choose the numeric field after inspecting the records, for example `totalSteps`, `values.overallStressLevel`, `heartRate.restingValue`, `generic.vo2MaxPreciseValue` or `latestWeight.weight` when present. Do not sum rates or scores as if they were totals. Negative values, booleans, nulls and nonfinite numbers are excluded by default. Set `include_negative=true` for signed fields such as `latestWeight.weightDelta`; do not enable it for fields that use negative sentinels. Counts represent returned measurements, not guaranteed daily coverage. `missing` counts returned records lacking the selected numeric field; `requested_days` and `returned_records` expose coverage. Activity aggregation requires complete pagination and is deliberately rejected by the summary tool.

Empty data means Garmin returned no measurements. Unsupported devices, unsynced days, unavailable account features and revoked API credentials can cause missing data or upstream errors. Nutrition depends on Garmin food logs; the server cannot create missing nutrition or hydration history. Original FIT-file downloads and token-management commands are not exposed as MCP tools.

## Verification

```sh
.venv-garmin/bin/python -W error -m unittest discover -s apps/garmin-mcp -p 'test_*.py'
docker build -f apps/garmin-mcp/Dockerfile.remote -t vitals/garmin-mcp:review apps/garmin-mcp
```

Tests use generated RSA keys and synthetic records. They cover signatures, issuer, audience, owner, client, expiry, scope, JWKS caching and failures, HTTP challenges, host/origin checks, official MCP client initialization and calls, SDK envelopes, date chunking, pagination, aggregation and error redaction.

See [remote deployment and ChatGPT setup](../../docs/GARMIN-MCP-REMOTE.md).
