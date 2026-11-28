"""Read-only local MCP bridge. No credentials or health records are logged."""
import asyncio
import json
from datetime import date, timedelta
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Vitals Garmin")

def validate_range(start_date: str, end_date: str):
    start, end = date.fromisoformat(start_date), date.fromisoformat(end_date)
    if start.isoformat() != start_date or end.isoformat() != end_date:
        raise ValueError("Use YYYY-MM-DD")
    if end < start or (end-start).days > 365:
        raise ValueError("Date range must contain 1–366 days")
    return start, end

async def fetch(command: str, start_date: str, end_date: str):
    start, end = validate_range(start_date, end_date)
    rows = []
    while start <= end:
        stop = min(start + timedelta(days=27), end)
        proc = await asyncio.create_subprocess_exec(
            "gc-personal", "--quiet", command, "--start-date", start.isoformat(),
            "--end-date", stop.isoformat(), stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE)
        try:
            stdout, _ = await asyncio.wait_for(proc.communicate(), timeout=90)
        except asyncio.TimeoutError:
            proc.kill()
            await proc.communicate()
            raise RuntimeError("Garmin request timed out") from None
        if proc.returncode:
            raise RuntimeError("Garmin request failed; verify local credentials and CLI")
        payload = json.loads(stdout)
        records = payload.get("hrvSummaries", []) if isinstance(payload, dict) else payload
        if not isinstance(records, list):
            raise RuntimeError("Unexpected Garmin response")
        rows.extend(records)
        start = stop + timedelta(days=1)
    return rows

@mcp.tool()
async def get_hrv(start_date: str, end_date: str) -> list[dict]:
    """Nightly HRV in milliseconds, inclusive dates."""
    return [{k: r.get(k) for k in ("calendarDate", "lastNightAvg", "weeklyAvg", "status", "baseline")}
            for r in await fetch("hrv-summaries", start_date, end_date)]

@mcp.tool()
async def get_sleep(start_date: str, end_date: str) -> list[dict]:
    """Daily sleep stages in seconds, sleep score and overnight measurements."""
    keys = ("calendarDate", "sleepTimeSeconds", "deepSleepSeconds", "remSleepSeconds",
            "lightSleepSeconds", "awakeSleepSeconds", "avgHeartRate", "avgSleepStress",
            "averageSpO2Value", "lowestSpO2Value", "averageRespirationValue")
    return [{**{k: r.get(k) for k in keys},
             "sleepScore": (r.get("sleepScores") or {}).get("overall", {}).get("value")}
            for r in await fetch("sleep-summaries", start_date, end_date)]

if __name__ == "__main__":
    mcp.run(transport="stdio")
