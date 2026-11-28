"""Synthetic fixtures matching verified Garmin envelopes; no personal data."""

import asyncio
import unittest
from unittest.mock import AsyncMock, patch

from server import (
    compare_health_periods,
    get_activity,
    get_health_data,
    run_cli,
    summarize_health,
)


class MetricTests(unittest.IsolatedAsyncioTestCase):
    async def test_range_chunking_and_envelopes(self):
        for metric, envelope in [
            ("hrv", "hrvSummaries"),
            ("weight", "dailyWeightSummaries"),
            ("daily_summary", "data"),
        ]:
            with (
                self.subTest(metric=metric),
                patch(
                    "server.run_cli",
                    new_callable=AsyncMock,
                    return_value={
                        envelope: [{"calendarDate": "2026-01-01", "userProfilePk": 123}]
                    },
                ) as cli,
            ):
                result = await get_health_data(metric, "2026-01-01", "2026-02-01")
                self.assertEqual(cli.await_count, 2)
                self.assertEqual(
                    cli.call_args_list[0].args[1:],
                    ("--start-date", "2026-01-01", "--end-date", "2026-01-28"),
                )
                self.assertNotIn("userProfilePk", result["records"][0])

    async def test_weight_goal_object_keeps_both_collections(self):
        with patch(
            "server.run_cli",
            new_callable=AsyncMock,
            return_value={"userGoals": [], "userGoalRanges": []},
        ):
            result = await get_health_data("weight_goals", "2026-01-01")
            self.assertEqual(result["records"][0]["userGoals"], [])
            self.assertIn("userGoalRanges", result["records"][0])

    async def test_daily_queries_and_resting_heart_rate(self):
        with patch(
            "server.run_cli",
            new_callable=AsyncMock,
            return_value={"restingHeartRate": 50, "heartRateValues": [[0, 60]]},
        ) as cli:
            result = await get_health_data(
                "resting_heart_rate", "2026-01-01", "2026-01-02"
            )
            self.assertEqual(
                result["records"],
                [
                    {"calendarDate": "2026-01-01", "restingHeartRate": 50},
                    {"calendarDate": "2026-01-02", "restingHeartRate": 50},
                ],
            )
            self.assertEqual(
                cli.call_args_list[0].args, ("heart-rate", "--date", "2026-01-01")
            )

    async def test_validation_before_upstream(self):
        with patch("server.run_cli", new_callable=AsyncMock) as cli:
            for metric, start, end in [
                ("heart_rate", "2026-01-01", "2026-02-01"),
                ("steps", "2026-02-30", "2026-03-01"),
                ("refresh-token", "2026-01-01", "2026-01-01"),
            ]:
                with self.assertRaises(ValueError):
                    await get_health_data(metric, start, end)
            with self.assertRaises(ValueError):
                await get_activity("--help")
            cli.assert_not_called()

    async def test_activity_pagination(self):
        with patch(
            "server.run_cli", new_callable=AsyncMock, return_value=[{"activityId": 1}]
        ):
            result = await get_health_data(
                "activities", "2026-01-01", limit=1, offset=5
            )
            self.assertEqual(result["next_offset"], 6)

    async def test_empty_not_zero_and_malformed(self):
        with patch("server.run_cli", new_callable=AsyncMock, return_value=[]):
            summary = await summarize_health(
                "steps", "totalSteps", "2026-01-01", "2026-01-02"
            )
            self.assertEqual(summary["count"], 0)
            self.assertIsNone(summary["mean"])
            self.assertIsNone(summary["sum"])
        for payload in [{"wrong": []}, ["bad"]]:
            with patch("server.run_cli", new_callable=AsyncMock, return_value=payload):
                with self.assertRaises(RuntimeError):
                    await get_health_data("hrv", "2026-01-01")

    async def test_aggregate_nested_missing_sentinels(self):
        rows = [{"heartRate": {"restingValue": v}} for v in [40, 60, None, -1, True]]
        with patch(
            "server.run_cli", new_callable=AsyncMock, return_value={"data": rows}
        ):
            result = await summarize_health(
                "daily_summary", "heartRate.restingValue", "2026-01-01", "2026-01-05"
            )
            self.assertEqual(result["mean"], 50)
            self.assertEqual(result["missing"], 3)

    async def test_signed_weight_change_is_opt_in(self):
        rows = [{"latestWeight": {"weightDelta": value}} for value in [-100, 0, 100]]
        with patch(
            "server.run_cli",
            new_callable=AsyncMock,
            return_value={"dailyWeightSummaries": rows},
        ):
            result = await summarize_health(
                "weight",
                "latestWeight.weightDelta",
                "2026-01-01",
                "2026-01-03",
                include_negative=True,
            )
            self.assertEqual(result["count"], 3)
            self.assertEqual(result["mean"], 0)

    async def test_comparison(self):
        with patch(
            "server.summarize_health",
            new_callable=AsyncMock,
            side_effect=[{"mean": 60}, {"mean": 40}],
        ):
            result = await compare_health_periods(
                "hrv",
                "lastNightAvg",
                "2026-02-01",
                "2026-02-02",
                "2026-01-01",
                "2026-01-02",
            )
            self.assertEqual(result["mean_change"], 20)
            self.assertEqual(result["percent_change"], 50)

    async def test_cli_failure_redacts_stderr(self):
        proc = AsyncMock(returncode=1)
        proc.communicate.return_value = (b"", b"SECRET health payload")
        with patch("server.asyncio.create_subprocess_exec", return_value=proc):
            with self.assertRaisesRegex(RuntimeError, "Garmin request failed") as error:
                await run_cli("steps")
            self.assertNotIn("SECRET", str(error.exception))

    async def test_timeout_reaps_child(self):
        proc = AsyncMock(returncode=None)
        proc.kill = lambda: None

        async def timeout(coroutine, **kwargs):
            coroutine.close()
            raise asyncio.TimeoutError

        with (
            patch("server.asyncio.create_subprocess_exec", return_value=proc),
            patch("server.asyncio.wait_for", side_effect=timeout),
        ):
            with self.assertRaisesRegex(RuntimeError, "timed out"):
                await run_cli("steps")
            proc.communicate.assert_awaited_once()
