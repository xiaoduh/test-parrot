from datetime import datetime, timezone
from pydantic import BaseModel, ConfigDict, PrivateAttr, model_validator

KNOWN_STATUSES = {"flying", "landing", "idle", "takeoff"}
SEED_BASELINE_TIMESTAMP = datetime(2026, 1, 1, tzinfo=timezone.utc)


class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    device: str
    status: str
    battery: int
    timestamp: datetime
    is_anomaly: bool = False
    anomaly_reason: str | None = None


class EventRaw(BaseModel):
    """Used internally when reading rows from SQLite — validates and flags anomalies."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    device: str
    status: str
    battery: int
    timestamp: datetime
    _anomaly_reasons: list[str] = PrivateAttr(default_factory=list)

    @model_validator(mode="after")
    def flag_anomalies(self) -> "EventRaw":
        reasons = []
        if self.battery < 0 or self.battery > 100:
            reasons.append(f"battery is out of range ({self.battery})")
        status_normalized = self.status.strip().lower()
        if status_normalized not in KNOWN_STATUSES:
            reasons.append(f"status does not match known values: '{self.status}'")
        event_ts = self.timestamp
        if event_ts.tzinfo is None:
            event_ts = event_ts.replace(tzinfo=timezone.utc)
        if event_ts < SEED_BASELINE_TIMESTAMP:
            reasons.append("timestamp is out of order")
        self._anomaly_reasons = reasons
        return self

    def to_out(self) -> EventOut:
        out_timestamp = self.timestamp
        if out_timestamp.tzinfo is None:
            out_timestamp = out_timestamp.replace(tzinfo=timezone.utc)
        reasons = self._anomaly_reasons
        return EventOut(
            id=self.id,
            device=self.device,
            status=self.status,
            battery=self.battery,
            timestamp=out_timestamp,
            is_anomaly=bool(reasons),
            anomaly_reason="\n".join(reasons) if reasons else None,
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