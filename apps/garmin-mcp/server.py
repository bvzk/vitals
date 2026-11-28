"""Read-only Garmin tools. Credentials and health records never enter logs or storage."""

import asyncio
import json
import math
import os
from datetime import date, datetime, timedelta
from typing import Literal
from zoneinfo import ZoneInfo

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

# Verified against Garmin Personal API SDK 1.1.0 commands.py and live response shapes.
Metric = Literal[
    "hrv",
    "sleep",
    "heart_rate",
    "resting_heart_rate",
    "stress",
    "body_battery",
    "steps",
    "spo2",
    "weight",
    "vo2_max",
    "fitness_age",
    "activities",
    "hydration",
    "nutrition",
    "daily_summary",
    "sleep_detail",
    "hrv_detail",
    "weight_goals",
    "wellness_activities",
    "menstrual_cycle",
    "menstrual_day",
]
COMMANDS = {
    "hrv": ("hrv-summaries", "range", "hrvSummaries"),
    "sleep": ("sleep-summaries", "range", None),
    "heart_rate": ("heart-rate", "date", None),
    "resting_heart_rate": ("heart-rate", "date", None),
    "stress": ("stress", "range", None),
    "body_battery": ("body-battery", "range", None),
    "steps": ("steps", "range", None),
    "spo2": ("spo2", "date", None),
    "weight": ("weight-measurements", "range", "dailyWeightSummaries"),
    "vo2_max": ("vo2-max", "range", None),
    "fitness_age": ("fitness-age", "date", None),
    "activities": ("activities", "activities", None),
    "hydration": ("hydration", "range", None),
    "nutrition": ("food-logs", "date", None),
    "daily_summary": ("daily-summaries", "range", "data"),
    "sleep_detail": ("sleep", "date", None),
    "hrv_detail": ("hrv", "date", None),
    "weight_goals": ("effective-weight-goals", "range", None),
    "wellness_activities": ("wellness-activity-summaries", "range", None),
    "menstrual_cycle": ("menstrual-cycle-summary", "date", None),
    "menstrual_day": ("menstrual-cycle-day-view", "date_with_today", None),
}
_PRIVATE_KEYS = {
    "userProfilePk",
    "userProfilePK",
    "userProfileId",
    "displayName",
    "uuid",
    "samplePk",
    "ownerId",
    "ownerDisplayName",
    "ownerFullName",
    "ownerProfileImageUrlLarge",
    "ownerProfileImageUrlMedium",
    "ownerProfileImageUrlSmall",
    "email",
    "emailAddress",
}
_cli_lock = asyncio.Lock()


def today() -> str:
    return (
        datetime.now(ZoneInfo(os.environ.get("APP_TIMEZONE", "Europe/Lisbon")))
        .date()
        .isoformat()
    )


def validate_range(start_date: str, end_date: str):
    start, end = date.fromisoformat(start_date), date.fromisoformat(end_date)
    if start.isoformat() != start_date or end.isoformat() != end_date:
        raise ValueError("Use YYYY-MM-DD")
    if end < start or (end - start).days > 365:
        raise ValueError(
            "Date range must contain 1-366 days; split longer histories into windows"
        )
    return start, end


def sanitize(value):
    if isinstance(value, dict):
        return {k: sanitize(v) for k, v in value.items() if k not in _PRIVATE_KEYS}
    if isinstance(value, list):
        return [sanitize(v) for v in value]
    return value


async def run_cli(command: str, *args: str):
    # Serialize the SDK's bearer cache writes and bound upstream concurrency.
    async with _cli_lock:
        options = ["--quiet", "--timeout", "30"]
        if os.environ.get("GARMIN_API_KEY_FILE"):
            options += ["--api-key-file", os.environ["GARMIN_API_KEY_FILE"]]
        if os.environ.get("GARMIN_TOKEN_CACHE_FILE"):
            options += [
                "--bearer-token-cache-file",
                os.environ["GARMIN_TOKEN_CACHE_FILE"],
            ]
        proc = await asyncio.create_subprocess_exec(
            "gc-personal",
            *options,
            command,
            *args,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            stdout, _ = await asyncio.wait_for(proc.communicate(), timeout=90)
        except (asyncio.TimeoutError, asyncio.CancelledError) as exc:
            if proc.returncode is None:
                proc.kill()
            await proc.communicate()
            if isinstance(exc, asyncio.CancelledError):
                raise
            raise RuntimeError("Garmin request timed out") from None
        if proc.returncode:
            raise RuntimeError(
                "Garmin request failed; data may be unavailable or credentials need renewal"
            )
        try:
            return json.loads(stdout)
        except (ValueError, UnicodeError):
            raise RuntimeError("Unexpected Garmin response") from None


def records(payload, envelope=None):
    if envelope and isinstance(payload, dict):
        if envelope not in payload:
            raise RuntimeError("Unexpected Garmin response envelope")
        payload = payload[envelope]
    if not isinstance(payload, list) or any(not isinstance(r, dict) for r in payload):
        raise RuntimeError("Unexpected Garmin response records")
    return payload


async def fetch(command: str, start_date: str, end_date: str):
    """Compatibility helper used by the original normalized HRV and sleep tools."""
    metric = "hrv" if command == "hrv-summaries" else "sleep"
    result = await get_health_data(metric, start_date, end_date)
    return result["records"]


async def get_hrv(start_date: str, end_date: str) -> list[dict]:
    """Nightly HRV in milliseconds, inclusive dates. At most 366 days per call."""
    return [
        {
            k: r.get(k)
            for k in ("calendarDate", "lastNightAvg", "weeklyAvg", "status", "baseline")
        }
        for r in await fetch("hrv-summaries", start_date, end_date)
    ]


async def get_sleep(start_date: str, end_date: str) -> list[dict]:
    """Daily sleep stages in seconds, sleep score and overnight measurements."""
    keys = (
        "calendarDate",
        "sleepTimeSeconds",
        "deepSleepSeconds",
        "remSleepSeconds",
        "lightSleepSeconds",
        "awakeSleepSeconds",
        "avgHeartRate",
        "avgSleepStress",
        "averageSpO2Value",
        "lowestSpO2Value",
        "averageRespirationValue",
    )
    return [
        {
            **{k: r.get(k) for k in keys},
            "sleepScore": (r.get("sleepScores") or {}).get("overall", {}).get("value"),
        }
        for r in await fetch("sleep-summaries", start_date, end_date)
    ]


async def get_health_data(
    metric: Metric,
    start_date: str | None = None,
    end_date: str | None = None,
    offset: int = 0,
    limit: int = 100,
) -> dict:
    """Read Garmin health records, retaining SDK field names and units. Dates are inclusive.

    Defaults to today in APP_TIMEZONE. Range metrics support 366 days; daily-detail metrics
    support 31 days per call. Split older histories into windows. Activities use offset/limit
    pagination; continue with next_offset until null. Empty records mean no returned data,
    not a zero measurement. Resting heart rate is bpm; use daily_summary for respiration,
    intensity minutes, calories, floors and other daily metrics. Nutrition is Garmin food-logs.
    Weight is returned in Garmin's original units, without guessed conversions.
    """
    if metric not in COMMANDS:
        raise ValueError("Unsupported health metric")
    if (
        type(offset) is not int
        or offset < 0
        or type(limit) is not int
        or not 1 <= limit <= 100
    ):
        raise ValueError("offset must be nonnegative and limit must be 1-100")
    start_date = start_date or today()
    end_date = end_date or start_date
    start, end = validate_range(start_date, end_date)
    command, kind, envelope = COMMANDS[metric]
    if kind.startswith("date") and (end - start).days >= 31:
        raise ValueError("Daily-detail metrics support at most 31 days per call")
    result = []
    if kind == "activities":
        payload = await run_cli(
            command,
            "--start-date",
            start_date,
            "--end-date",
            end_date,
            "--start",
            str(offset),
            "--limit",
            str(limit),
        )
        result = records(payload)
    else:
        while start <= end:
            stop = min(start + timedelta(days=27), end) if kind == "range" else start
            args = (
                ["--start-date", start.isoformat(), "--end-date", stop.isoformat()]
                if kind == "range"
                else ["--date", start.isoformat()]
            )
            if kind == "date_with_today":
                args += ["--today-date", today()]
            payload = await run_cli(command, *args)
            if kind == "range":
                if metric == "weight_goals":
                    if not isinstance(payload, dict) or "userGoals" not in payload:
                        raise RuntimeError("Unexpected Garmin weight goal response")
                    result.append(
                        {
                            "startDate": start.isoformat(),
                            "endDate": stop.isoformat(),
                            **payload,
                        }
                    )
                else:
                    result.extend(records(payload, envelope))
            elif payload is not None:
                if not isinstance(payload, dict):
                    raise RuntimeError("Unexpected Garmin daily response")
                row = {**payload, "calendarDate": start.isoformat()}
                if metric == "resting_heart_rate":
                    row = {k: row.get(k) for k in ("calendarDate", "restingHeartRate")}
                result.append(row)
            start = stop + timedelta(days=1)
    return {
        "metric": metric,
        "start_date": start_date,
        "end_date": end_date,
        "records": sanitize(result),
        "next_offset": offset + len(result)
        if kind == "activities" and len(result) == limit
        else None,
    }


async def get_activity(activity_id: str, workouts: bool = False) -> dict:
    """Read one activity's full details or workouts. Obtain its ID from activities first."""
    if not activity_id.isascii() or not activity_id.isdigit() or len(activity_id) > 24:
        raise ValueError("activity_id must be a numeric Garmin activity ID")
    return {
        "activity_id": activity_id,
        "data": sanitize(
            await run_cli("activity-workouts" if workouts else "activity", activity_id)
        ),
    }


async def get_reference_data(
    kind: Literal["activity_types", "heart_rate_zones", "profile_settings"],
) -> dict:
    """Read current Garmin activity types, heart rate zones or profile settings."""
    commands = {
        "activity_types": "activity-types",
        "heart_rate_zones": "heart-rate-zones",
        "profile_settings": "profile-settings",
    }
    if kind not in commands:
        raise ValueError("Unsupported reference data")
    return {"kind": kind, "data": sanitize(await run_cli(commands[kind]))}


async def summarize_health(
    metric: Metric,
    field: str,
    start_date: str,
    end_date: str,
    include_negative: bool = False,
) -> dict:
    """Aggregate a numeric field in its original units across returned records.

    Inspect get_health_data first to choose an exact dotted field path, e.g. totalSteps,
    values.overallStressLevel, heartRate.restingValue, latestWeight.weight or lastNightAvg.
    Missing, null and boolean values are excluded. Negative values are excluded by default
    as Garmin sentinels. Set include_negative=True for signed fields such as weightDelta.
    count is measurements,
    not days. sum is arithmetic only; do not interpret a sum of scores/rates as a health total.
    Activities require pagination and cannot be aggregated here. No interpolation is performed.
    """
    if metric == "activities":
        raise ValueError(
            "Page activities using get_health_data; aggregation requires complete records"
        )
    if (
        not field
        or len(field) > 120
        or any(not p.isidentifier() or p.startswith("_") for p in field.split("."))
    ):
        raise ValueError("Use a dotted numeric field path")
    rows = (await get_health_data(metric, start_date, end_date))["records"]
    values = []
    for row in rows:
        value = row
        for part in field.split("."):
            value = value.get(part) if isinstance(value, dict) else None
        if (
            type(value) in (int, float)
            and math.isfinite(value)
            and (include_negative or value >= 0)
        ):
            values.append(value)
    return {
        "metric": metric,
        "field": field,
        "start_date": start_date,
        "end_date": end_date,
        "count": len(values),
        "missing": len(rows) - len(values),
        "returned_records": len(rows),
        "requested_days": (
            date.fromisoformat(end_date) - date.fromisoformat(start_date)
        ).days
        + 1,
        "sum": sum(values) if values else None,
        "mean": sum(values) / len(values) if values else None,
        "min": min(values) if values else None,
        "max": max(values) if values else None,
    }


async def compare_health_periods(
    metric: Metric,
    field: str,
    start_date: str,
    end_date: str,
    comparison_start: str,
    comparison_end: str,
    include_negative: bool = False,
) -> dict:
    """Compare means of one numeric field across explicit inclusive date ranges.

    Absolute and percentage changes are current period minus comparison period. Null means
    no data or a zero comparison mean. Counts expose different measurement coverage.
    Set include_negative=True only for signed fields such as weightDelta.
    """
    # Validate both periods before contacting Garmin.
    validate_range(start_date, end_date)
    validate_range(comparison_start, comparison_end)
    current = await summarize_health(
        metric, field, start_date, end_date, include_negative
    )
    previous = await summarize_health(
        metric, field, comparison_start, comparison_end, include_negative
    )
    delta = (
        current["mean"] - previous["mean"]
        if current["mean"] is not None and previous["mean"] is not None
        else None
    )
    return {
        "current": current,
        "comparison": previous,
        "mean_change": delta,
        "percent_change": delta / previous["mean"] * 100
        if delta is not None and previous["mean"]
        else None,
    }


def register_tools(app):
    for fn in (
        get_hrv,
        get_sleep,
        get_health_data,
        get_activity,
        get_reference_data,
        summarize_health,
        compare_health_periods,
    ):
        app.tool(
            annotations=ToolAnnotations(
                readOnlyHint=True,
                destructiveHint=False,
                idempotentHint=True,
                openWorldHint=True,
            ),
            meta={"securitySchemes": [{"type": "oauth2", "scopes": ["health:read"]}]},
        )(fn)


mcp = FastMCP("Vitals Garmin")
register_tools(mcp)
if __name__ == "__main__":
    mcp.run(transport="stdio")
