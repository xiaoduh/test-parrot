from datetime import datetime
from typing import Any, Optional
from pydantic import BaseModel, ConfigDict, field_validator, model_validator

KNOWN_STATUSES = {"idle", "flying", "charging", "error", "maintenance"}


class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    device: str
    status: str
    battery: int
    timestamp: datetime
    is_anomaly: bool = False
    anomaly_reason: Optional[str] = None


class EventRaw(BaseModel):
    """
    Internal model used for validation + anomaly detection
    before mapping to API output.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    device: str
    status: str
    battery: int
    timestamp: datetime

    _anomaly_reasons: list[str] = []

    @field_validator("battery", mode="before")
    @classmethod
    def validate_battery(cls, v: Any) -> int:
        try:
            return int(v)
        except (TypeError, ValueError):
            return -1  # force anomaly downstream

    @model_validator(mode="after")
    def detect_anomalies(self) -> "EventRaw":
        reasons: list[str] = []

        # Battery check
        if self.battery < 0 or self.battery > 100:
            reasons.append(f"battery_out_of_range:{self.battery}")

        # Status check
        if self.status not in KNOWN_STATUSES:
            reasons.append(f"unknown_status:{self.status}")

        # Timestamp sanity check (future dates)
        if isinstance(self.timestamp, datetime):
            if self.timestamp > datetime.utcnow():
                reasons.append(f"timestamp_future:{self.timestamp.isoformat()}")

        self._anomaly_reasons = reasons
        return self

    def to_out(self) -> EventOut:
        return EventOut(
            id=self.id,
            device=self.device,
            status=self.status,
            battery=self.battery,
            timestamp=self.timestamp,
            is_anomaly=bool(self._anomaly_reasons),
            anomaly_reason="; ".join(self._anomaly_reasons) if self._anomaly_reasons else None,
        )


class EventListResponse(BaseModel):
    items: list[EventOut]
    total: int
    limit: int
    offset: int
    anomaly_count: int


class StatusCount(BaseModel):
    status: str
    count: int


class StatsOut(BaseModel):
    total: int
    avg_battery: float
    by_status: list[StatusCount]