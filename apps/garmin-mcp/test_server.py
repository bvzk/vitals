import unittest
from unittest.mock import AsyncMock, patch

from server import get_hrv, get_sleep, validate_range


class DateTests(unittest.TestCase):
    def test_valid(self):
        start, end = validate_range("2026-01-01", "2026-01-28")
        self.assertEqual((end - start).days, 27)

    def test_invalid(self):
        for start, end in [
            ("2026-02-30", "2026-03-01"),
            ("2026-02-01", "2026-01-01"),
            ("2024-01-01", "2026-01-01"),
        ]:
            with self.subTest(start=start, end=end):
                with self.assertRaises(ValueError):
                    validate_range(start, end)


class NormalizationTests(unittest.IsolatedAsyncioTestCase):
    async def test_hrv(self):
        with patch("server.fetch", new_callable=AsyncMock) as fetch:
            fetch.return_value = [
                {"calendarDate": "2026-01-01", "lastNightAvg": 45, "userProfilePk": 123}
            ]
            rows = await get_hrv("2026-01-01", "2026-01-01")
            self.assertEqual(rows[0]["lastNightAvg"], 45)
            self.assertNotIn("userProfilePk", rows[0])
            self.assertIsNone(rows[0]["weeklyAvg"])

    async def test_sleep(self):
        with patch("server.fetch", new_callable=AsyncMock) as fetch:
            fetch.return_value = [
                {
                    "calendarDate": "2026-01-01",
                    "sleepTimeSeconds": 27000,
                    "sleepScores": {"overall": {"value": 85}},
                },
                {},
            ]
            rows = await get_sleep("2026-01-01", "2026-01-02")
            self.assertEqual(rows[0]["sleepScore"], 85)
            self.assertEqual(rows[0]["sleepTimeSeconds"], 27000)
            self.assertIsNone(rows[1]["sleepScore"])


if __name__ == "__main__":
    unittest.main()
