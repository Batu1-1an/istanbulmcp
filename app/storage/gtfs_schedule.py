"""A schedule snapshot is published atomically, separately from the geo index."""
from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path

from app.storage.db import connect

# Identifiers below are internal constants, never caller-supplied SQL.
TABLES = ("calendar", "calendar_dates", "routes", "stops", "trips", "stop_times")
STOP_TIME_COLUMNS = "trip_id, stop_id, stop_sequence, departure_seconds, timepoint, pickup_type"
STOP_COLUMNS = "stop_id, stop_name, lat, lon, stop_code, stop_desc, location_type"
SCHEMA = """
CREATE TABLE IF NOT EXISTS gtfs_schedule_calendar (
 service_id TEXT PRIMARY KEY, weekdays TEXT NOT NULL, start_date TEXT NOT NULL, end_date TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS gtfs_schedule_calendar_dates (
 service_id TEXT NOT NULL, date TEXT NOT NULL, exception_type INTEGER NOT NULL,
 PRIMARY KEY(service_id, date)
);
CREATE TABLE IF NOT EXISTS gtfs_schedule_routes (
 route_id TEXT PRIMARY KEY, line TEXT NOT NULL, route_name TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS gtfs_schedule_stops (
 stop_id TEXT PRIMARY KEY, stop_name TEXT NOT NULL, lat REAL, lon REAL,
 stop_code TEXT, stop_desc TEXT, location_type INTEGER
);
CREATE TABLE IF NOT EXISTS gtfs_schedule_trips (
 trip_id TEXT PRIMARY KEY, route_id TEXT NOT NULL, service_id TEXT NOT NULL,
 headsign TEXT NOT NULL, direction_id TEXT
);
CREATE TABLE IF NOT EXISTS gtfs_schedule_stop_times (
 trip_id TEXT NOT NULL, stop_id TEXT NOT NULL, stop_sequence INTEGER NOT NULL,
 departure_seconds INTEGER, timepoint INTEGER NOT NULL, pickup_type INTEGER NOT NULL,
 PRIMARY KEY(trip_id, stop_sequence)
);
CREATE TABLE IF NOT EXISTS gtfs_schedule_meta (
 id INTEGER PRIMARY KEY CHECK(id=1), snapshot_id TEXT NOT NULL, profile TEXT NOT NULL
);
"""
PUBLISHED_INDEX_SCHEMA = """
CREATE INDEX IF NOT EXISTS gtfs_schedule_departures
 ON gtfs_schedule_stop_times(stop_id, departure_seconds);
"""


def publish_schedule(database_path: Path, staged_path: Path, *, snapshot_id: str, profile: str) -> None:
    with closing(connect(database_path)) as conn:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.executescript(SCHEMA)
        conn.executescript(PUBLISHED_INDEX_SCHEMA)
        conn.execute("ATTACH DATABASE ? AS staged", (str(staged_path),))
        committed = False
        try:
            conn.execute("BEGIN IMMEDIATE")
            # Upgrade existing volumes in the same transaction as publication.
            # A failed refresh keeps both the previous schema and its rows.
            existing = {row["name"] for row in conn.execute("PRAGMA table_info(gtfs_schedule_stops)")}
            for name, kind in (("stop_code", "TEXT"), ("stop_desc", "TEXT"), ("location_type", "INTEGER")):
                if name not in existing:
                    conn.execute(f"ALTER TABLE gtfs_schedule_stops ADD COLUMN {name} {kind}")
            for table in TABLES:
                conn.execute(f"DELETE FROM gtfs_schedule_{table}")
                # Staging retains arrival_seconds for validation only. Publish
                # the existing six departure columns, without a DB migration.
                selected = STOP_TIME_COLUMNS if table == "stop_times" else STOP_COLUMNS if table == "stops" else "*"
                columns = f"({selected})" if selected != "*" else ""
                where = " WHERE departure_seconds IS NOT NULL" if table == "stop_times" else ""
                conn.execute(f"INSERT INTO gtfs_schedule_{table}{columns} SELECT {selected} FROM staged.gtfs_schedule_{table}{where}")
            conn.execute("DELETE FROM gtfs_schedule_meta")
            conn.execute("INSERT INTO gtfs_schedule_meta VALUES (1, ?, ?)", (snapshot_id, profile))
            conn.commit()
            committed = True
        except BaseException:
            conn.rollback()
            raise
        finally:
            conn.execute("DETACH DATABASE staged")
        if committed:
            conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")


def require_snapshot(conn: sqlite3.Connection, snapshot_id: str, profile: str) -> None:
    row = conn.execute("SELECT snapshot_id, profile FROM gtfs_schedule_meta WHERE id=1").fetchone()
    if row is None or row["snapshot_id"] != snapshot_id or row["profile"] != profile:
        raise ValueError("GTFS schedule snapshot was replaced; revalidation required")
