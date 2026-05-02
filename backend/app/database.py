import random
import logging
from datetime import datetime, timedelta
from pathlib import Path
from contextlib import asynccontextmanager

import aiosqlite

logger = logging.getLogger(__name__)

DB_PATH = Path(__file__).parent / "telemetry.db"


def get_db_path() -> str:
    return str(DB_PATH)


DEVICES = ["drone-alpha", "drone-beta", "drone-gamma", "drone-delta"]
STATUSES = ["idle", "flying", "landing", "takeoff"]


@asynccontextmanager
async def get_db():
    db = await aiosqlite.connect(get_db_path())
    db.row_factory = aiosqlite.Row
    try:
        yield db
    finally:
        await db.close()


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row

        await db.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                device        TEXT    NOT NULL,
                status        TEXT    NOT NULL,
                battery_level REAL    NOT NULL,
                timestamp     TEXT    NOT NULL,
                latitude      REAL,
                longitude     REAL,
                is_anomaly    INTEGER NOT NULL DEFAULT 0
            )
        """)

        await db.execute("CREATE INDEX IF NOT EXISTS idx_device ON events(device)")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_status ON events(status)")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_timestamp ON events(timestamp)")

        cursor = await db.execute("SELECT COUNT(*) as c FROM events")
        row = await cursor.fetchone()
        count = row["c"]

        if count > 0:
            return

        logger.info("Seeding database...")

        now = datetime.utcnow()
        batch = []

        for _ in range(10_000):
            ts = now - timedelta(minutes=random.randint(0, 525_600))
            batch.append((
                random.choice(DEVICES),
                random.choice(STATUSES),
                round(random.uniform(0, 100), 1),
                ts.strftime("%Y-%m-%dT%H:%M:%S"),
                round(random.uniform(48.0, 49.0), 6),
                round(random.uniform(2.0, 3.0), 6),
                0,
            ))

        batch += [
            ("drone-alpha", "unknown", 72, "2024-06-15T10:00:00", 48.8566, 2.3522, 1),
            ("drone-beta", "flying", -5, "2024-06-15T11:00:00", 48.8600, 2.3550, 1),
            ("drone-gamma", "idle", 88, "2025-12-31T23:59:00", 48.8700, 2.3600, 1),
        ]

        await db.executemany(
            """INSERT INTO events
            (device, status, battery_level, timestamp, latitude, longitude, is_anomaly)
            VALUES (?, ?, ?, ?, ?, ?, ?)""",
            batch,
        )

        await db.commit()

        logger.info("Seeded %d events", len(batch))