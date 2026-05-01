import random
import logging
from datetime import datetime, timedelta
import aiosqlite

logger = logging.getLogger(__name__)

DB_PATH = "telemetry.db"

DEVICES = ["drone-alpha", "drone-beta", "drone-gamma", "drone-delta"]
STATUSES = ["idle", "flying", "charging", "error", "maintenance"]


async def get_db():
    db = await aiosqlite.connect(DB_PATH)
    db.row_factory = aiosqlite.Row
    return db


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

        # Index sur les colonnes filtrées fréquemment
        await db.execute("CREATE INDEX IF NOT EXISTS idx_device    ON events(device)")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_status    ON events(status)")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_timestamp ON events(timestamp)")

        count = (await db.execute_fetchall("SELECT COUNT(*) as c FROM events"))[0]["c"]
        if count > 0:
            return  # Déjà seedé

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

        # Les 3 pièges volontaires du sujet
        batch += [
            ("drone-alpha", "unknown", 72,  "2024-06-15T10:00:00", 48.8566, 2.3522, 1),  # status inconnu
            ("drone-beta",  "flying",  -5,  "2024-06-15T11:00:00", 48.8600, 2.3550, 1),  # batterie négative
            ("drone-gamma", "idle",    88,  "2025-12-31T23:59:00", 48.8700, 2.3600, 1),  # timestamp futur
        ]

        await db.executemany(
            "INSERT INTO events (device, status, battery_level, timestamp, latitude, longitude, is_anomaly) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            batch,
        )
        await db.commit()
        logger.info("Seeded %d events", len(batch))