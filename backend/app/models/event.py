from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

KNOWN_STATUSES = {"flying", "landing", "idle", "takeoff"}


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
    Internal model (DB layer).
    Responsible for detecting anomalies but NOT rejecting data.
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
    def normalize_battery(cls, v: Any) -> int:
        return int(v)

    @model_validator(mode="after")
    def detect_anomalies(self) -> "EventRaw":
        reasons: list[str] = []

        # Battery anomalies
        if self.battery < 0:
            reasons.append(f"battery negative ({self.battery})")
        elif self.battery > 100:
            reasons.append(f"battery above 100 ({self.battery})")

        # Status anomalies
        if self.status not in KNOWN_STATUSES:
            reasons.append(f"unknown status '{self.status}'")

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
            anomaly_reason="; ".join(self._anomaly_reasons)
            if self._anomaly_reasons
            else None,
        )


class EventListResponse(BaseModel):
    items: list[EventOut]
    total: int
    limit: int
    offset: int
    anomaly_count: int = 0


class ByStatusEntry(BaseModel):
    status: str
    count: int


class StatsOut(BaseModel):
    total: int
    avg_battery: float
    by_status: list[ByStatusEntry]