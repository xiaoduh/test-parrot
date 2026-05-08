from datetime import datetime
import unittest

from app.models.event import EventRaw


class EventRawTests(unittest.TestCase):
    def test_to_out_without_anomaly(self) -> None:
        raw = EventRaw.model_validate(
            {
                "id": 1,
                "device": "anafi",
                "status": "flying",
                "battery": 80,
                "timestamp": "2026-01-02T10:00:00+00:00",
            }
        )

        out = raw.to_out()

        self.assertFalse(out.is_anomaly)
        self.assertIsNone(out.anomaly_reason)

    def test_to_out_flags_all_expected_anomalies(self) -> None:
        raw = EventRaw.model_validate(
            {
                "id": 2,
                "device": "anafi",
                "status": "unknown",
                "battery": -5,
                "timestamp": "2025-12-31T23:59:00+00:00",
            }
        )

        out = raw.to_out()

        self.assertTrue(out.is_anomaly)
        self.assertIsNotNone(out.anomaly_reason)
        assert out.anomaly_reason is not None
        self.assertIn("battery is out of range (-5)", out.anomaly_reason)
        self.assertIn(
            "status does not match known values: 'unknown'", out.anomaly_reason
        )
        self.assertIn("timestamp is out of order", out.anomaly_reason)

    def test_naive_timestamp_is_treated_as_utc_for_validation(self) -> None:
        raw = EventRaw.model_validate(
            {
                "id": 3,
                "device": "disco",
                "status": "idle",
                "battery": 20,
                "timestamp": datetime(2025, 12, 31, 23, 59, 0),
            }
        )

        out = raw.to_out()
        self.assertTrue(out.is_anomaly)
        self.assertIsNotNone(out.anomaly_reason)
        assert out.anomaly_reason is not None
        self.assertIn("timestamp is out of order", out.anomaly_reason)


if __name__ == "__main__":
    unittest.main()
