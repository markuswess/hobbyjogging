import sqlite3
import tempfile
import unittest
from pathlib import Path

from hobbyjogging_core import SCHEMA_VERSION, connect, migrate, open_database
from hobbyjogging_core.db.schema import INITIAL_SCHEMA_SQL
from hobbyjogging_core.db.writer import (
    ACTIVITY_COLUMNS,
    ACTIVITY_REQUIRED_COLUMNS,
)


EXPECTED_TABLES = {
    "activities",
    "activity_equipment",
    "activity_field_sources",
    "activity_intervals",
    "activity_laps",
    "activity_manual_fields",
    "activity_sources",
    "activity_social",
    "activity_tags",
    "activity_workout_methods",
    "activity_workout_targets",
    "activity_zone_times",
    "data_migrations",
    "equipment",
    "equipment_source_links",
    "event_workout_methods",
    "event_workout_targets",
    "event_zone_times",
    "events",
    "fit_scan_files",
    "import_runs",
    "maintenance_runs",
    "source_records",
    "wellness_days",
    "zone_configs",
}


class SchemaMigrationTests(unittest.TestCase):

    def setUp(self):
        self.conn = connect(":memory:")
        self.addCleanup(self.conn.close)

    def test_migrate_creates_schema_and_sets_version(self):
        version = migrate(self.conn)

        self.assertEqual(SCHEMA_VERSION, version)
        self.assertEqual(
            SCHEMA_VERSION,
            self.conn.execute("PRAGMA user_version").fetchone()[0],
        )

        tables = {
            row["name"]
            for row in self.conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        self.assertTrue(EXPECTED_TABLES.issubset(tables))

        columns = {
            row["name"]
            for row in self.conn.execute("PRAGMA table_info(activities)")
        }
        self.assertIn("elapsed_s", columns)
        self.assertIn("excluded_at", columns)
        self.assertIn("moving_s", columns)
        self.assertIn("vo2max_garmin", columns)
        self.assertIn("vo2max_runalyze", columns)

        event_columns = {
            row["name"]
            for row in self.conn.execute("PRAGMA table_info(events)")
        }
        self.assertIn("training_load", event_columns)
        self.assertIn("excluded_at", event_columns)
        self.assertIn("zone_kind", event_columns)

        record_columns = {
            row["name"]
            for row in self.conn.execute("PRAGMA table_info(source_records)")
        }
        self.assertIn("excluded_at", record_columns)

        tag_columns = {
            row["name"]
            for row in self.conn.execute("PRAGMA table_info(activity_tags)")
        }
        self.assertEqual(
            {
                "activity_id",
                "tag",
                "source",
                "source_record_id",
                "is_manual",
                "created_at",
            },
            tag_columns,
        )

        social_columns = {
            row["name"]
            for row in self.conn.execute(
                "PRAGMA table_info(activity_social)"
            )
        }
        self.assertEqual(
            {
                "activity_id",
                "source",
                "title",
                "description",
                "external_id",
                "url",
                "source_record_id",
                "is_manual",
                "updated_at",
            },
            social_columns,
        )

        manual_columns = {
            row["name"]
            for row in self.conn.execute(
                "PRAGMA table_info(activity_manual_fields)"
            )
        }
        self.assertEqual(
            {
                "activity_id",
                "field_name",
                "value_json",
                "owner_source",
                "note",
                "edited_at",
            },
            manual_columns,
        )

        device_columns = {
            row["name"]
            for row in self.conn.execute("PRAGMA table_info(devices)")
        }
        self.assertIn("excluded_at", device_columns)

        interval_columns = {
            row["name"]
            for row in self.conn.execute(
                "PRAGMA table_info(activity_intervals)"
            )
        }
        self.assertIn("source", interval_columns)

        lap_columns = {
            row["name"]
            for row in self.conn.execute("PRAGMA table_info(activity_laps)")
        }
        self.assertIn("source", lap_columns)

    def test_activity_required_columns_match_the_schema(self):
        migrate(self.conn)

        required = {
            row["name"]
            for row in self.conn.execute("PRAGMA table_info(activities)")
            if row["notnull"] and row["name"] in ACTIVITY_COLUMNS
        }

        self.assertEqual(ACTIVITY_REQUIRED_COLUMNS, required)

    def test_migrates_v30_laps_to_a_sourced_key(self):
        from hobbyjogging_core.db.migrations import MIGRATIONS

        self.conn.executescript(INITIAL_SCHEMA_SQL)
        for version in range(2, 31):
            self.conn.executescript(MIGRATIONS[version])
        self.conn.execute("PRAGMA user_version = 30")
        self.conn.execute(
            "INSERT INTO activities (id, local_date, sport) "
            "VALUES ('a1', '2026-10-01', 'run')"
        )
        self.conn.execute(
            "INSERT INTO activity_laps (activity_id, lap_index, duration_s) "
            "VALUES ('a1', 1, 60)"
        )
        self.conn.commit()

        version = migrate(self.conn)

        self.assertEqual(SCHEMA_VERSION, version)
        row = self.conn.execute(
            "SELECT lap_index, duration_s, source FROM activity_laps"
        ).fetchone()
        self.assertEqual((1, 60, ""), tuple(row))
        self.conn.execute(
            "INSERT INTO activity_laps "
            "(activity_id, lap_index, duration_s, source) "
            "VALUES ('a1', 1, 30, 'sheet_test')"
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute(
                "INSERT INTO activity_laps (activity_id, lap_index) "
                "VALUES ('a1', 1)"
            )

    def test_migrates_v1_activity_rows_to_elapsed_time(self):
        self.conn.executescript(INITIAL_SCHEMA_SQL)
        self.conn.execute(
            "INSERT INTO activities (id, local_date, sport) "
            "VALUES ('a1', '2026-10-01', 'run')"
        )
        self.conn.execute("PRAGMA user_version = 1")
        self.conn.commit()

        version = migrate(self.conn)
        row = self.conn.execute(
            "SELECT elapsed_s FROM activities WHERE id = 'a1'"
        ).fetchone()

        self.assertEqual(SCHEMA_VERSION, version)
        self.assertEqual(0, row["elapsed_s"])

    def test_migrates_v4_database_to_v5(self):
        from hobbyjogging_core.db.migrations import MIGRATIONS

        self.conn.executescript(INITIAL_SCHEMA_SQL)
        for version in (2, 3, 4):
            self.conn.executescript(MIGRATIONS[version])
        self.conn.execute(
            "INSERT INTO activities (id, local_date, sport) "
            "VALUES ('a1', '2026-10-01', 'run')"
        )
        self.conn.execute("PRAGMA user_version = 4")
        self.conn.commit()

        version = migrate(self.conn)

        self.assertEqual(SCHEMA_VERSION, version)
        row = self.conn.execute(
            "SELECT vo2max_garmin, vo2max_runalyze FROM activities "
            "WHERE id = 'a1'"
        ).fetchone()
        self.assertIsNone(row["vo2max_garmin"])
        self.assertIsNone(row["vo2max_runalyze"])
        self.conn.execute(
            "INSERT INTO activity_tags (activity_id, tag, source) "
            "VALUES ('a1', 'race', 'manual')"
        )
        self.assertEqual(
            1,
            self.conn.execute("SELECT COUNT(*) FROM activity_tags").fetchone()[0],
        )

    def test_migrates_v5_database_to_v6_with_backfill(self):
        from hobbyjogging_core.db.migrations import MIGRATIONS

        self.conn.executescript(INITIAL_SCHEMA_SQL)
        for version in (2, 3, 4, 5):
            self.conn.executescript(MIGRATIONS[version])
        self.conn.execute("PRAGMA user_version = 5")

        self.conn.execute(
            """
            INSERT INTO source_records (
                id, source, record_type, external_id, checksum, payload_json
            ) VALUES (1, 'intervals', 'activity', 'i1', 'c1',
                      '{"moving_time": 1055, "elapsed_time": 1056}')
            """
        )
        self.conn.execute(
            "INSERT INTO activities (id, local_date, sport, source_record_id) "
            "VALUES ('a1', '2026-03-14', 'run', 1)"
        )
        self.conn.execute(
            "INSERT INTO activity_sources "
            "(activity_id, source_record_id, match_method, is_primary) "
            "VALUES ('a1', 1, 'external_id', 1)"
        )
        self.conn.execute(
            """
            INSERT INTO source_records (
                id, source, record_type, external_id, checksum, payload_json
            ) VALUES (2, 'intervals', 'event', 'e1', 'c2',
                      '{"moving_time": 3450, "icu_training_load": 62}')
            """
        )
        self.conn.execute(
            "INSERT INTO events (id, source_record_id, local_date, name, type) "
            "VALUES ('e1', 2, '2026-04-01', '5x6 LT1', 'run')"
        )
        self.conn.commit()

        version = migrate(self.conn)

        self.assertEqual(SCHEMA_VERSION, version)
        activity = self.conn.execute(
            "SELECT moving_s FROM activities WHERE id = 'a1'"
        ).fetchone()
        self.assertEqual(1055, activity["moving_s"])

        event = self.conn.execute(
            "SELECT duration_s, training_load FROM events WHERE id = 'e1'"
        ).fetchone()
        self.assertEqual(3450, event["duration_s"])
        self.assertEqual(62, event["training_load"])

    def test_migrates_v6_database_to_v7(self):
        from hobbyjogging_core.db.migrations import MIGRATIONS

        self.conn.executescript(INITIAL_SCHEMA_SQL)
        for version in (2, 3, 4, 5, 6):
            self.conn.executescript(MIGRATIONS[version])
        self.conn.execute("PRAGMA user_version = 6")
        self.conn.execute(
            "INSERT INTO events (id, local_date, name, type) "
            "VALUES ('e1', '2026-10-02', 'Town race', 'race')"
        )
        self.conn.commit()

        version = migrate(self.conn)

        self.assertEqual(SCHEMA_VERSION, version)
        row = self.conn.execute(
            "SELECT excluded_at FROM events WHERE id = 'e1'"
        ).fetchone()
        self.assertIsNone(row["excluded_at"])

    def test_migrates_v7_database_to_v8(self):
        from hobbyjogging_core.db.migrations import MIGRATIONS

        self.conn.executescript(INITIAL_SCHEMA_SQL)
        for version in (2, 3, 4, 5, 6, 7):
            self.conn.executescript(MIGRATIONS[version])
        self.conn.execute("PRAGMA user_version = 7")
        self.conn.execute(
            "INSERT INTO events (id, local_date, name, type) "
            "VALUES ('e1', '2026-10-02', 'Town race', 'race')"
        )
        self.conn.commit()

        version = migrate(self.conn)

        self.assertEqual(SCHEMA_VERSION, version)
        row = self.conn.execute(
            "SELECT zone_kind FROM events WHERE id = 'e1'"
        ).fetchone()
        self.assertEqual("", row["zone_kind"])
        self.conn.execute(
            "INSERT INTO event_zone_times "
            "(event_id, zone_index, zone_label, seconds) "
            "VALUES ('e1', 1, 'Z1', 600)"
        )
        self.assertEqual(
            1,
            self.conn.execute(
                "SELECT COUNT(*) FROM event_zone_times"
            ).fetchone()[0],
        )

    def test_migrates_v9_database_to_v10(self):
        from hobbyjogging_core.db.migrations import MIGRATIONS

        self.conn.executescript(INITIAL_SCHEMA_SQL)
        for version in (2, 3, 4, 5, 6, 7, 8, 9):
            self.conn.executescript(MIGRATIONS[version])
        self.conn.execute("PRAGMA user_version = 9")
        self.conn.commit()

        version = migrate(self.conn)

        self.assertEqual(SCHEMA_VERSION, version)
        self.conn.execute(
            "INSERT INTO data_migrations (id, details_json) "
            "VALUES ('workout_classification_v1', '{}')"
        )
        self.conn.execute(
            "INSERT INTO maintenance_runs (task, kind, status) "
            "VALUES ('workout_classification_v1', 'backfill', 'ok')"
        )
        self.assertEqual(
            1,
            self.conn.execute("SELECT COUNT(*) FROM data_migrations").fetchone()[0],
        )
        self.assertEqual(
            1,
            self.conn.execute(
                "SELECT COUNT(*) FROM maintenance_runs"
            ).fetchone()[0],
        )

    def test_migrates_v8_database_to_v9(self):
        from hobbyjogging_core.db.migrations import MIGRATIONS

        self.conn.executescript(INITIAL_SCHEMA_SQL)
        for version in (2, 3, 4, 5, 6, 7, 8):
            self.conn.executescript(MIGRATIONS[version])
        self.conn.execute("PRAGMA user_version = 8")
        self.conn.execute(
            "INSERT INTO activities (id, local_date, sport) "
            "VALUES ('a1', '2026-10-01', 'run')"
        )
        self.conn.execute(
            "INSERT INTO events (id, local_date, name, type) "
            "VALUES ('e1', '2026-10-02', 'Town race', 'race')"
        )
        self.conn.commit()

        version = migrate(self.conn)

        self.assertEqual(SCHEMA_VERSION, version)
        self.conn.execute(
            "INSERT INTO activity_workout_methods "
            "(activity_id, method, source) VALUES ('a1', 'intervals', 'manual')"
        )
        self.conn.execute(
            "INSERT INTO activity_workout_targets "
            "(activity_id, target, source) VALUES ('a1', 'vo2max', 'manual')"
        )
        self.conn.execute(
            "INSERT INTO event_workout_methods "
            "(event_id, method, source) VALUES ('e1', 'race', 'manual')"
        )
        self.conn.execute(
            "INSERT INTO event_workout_targets "
            "(event_id, target, source) VALUES ('e1', 'other', 'manual')"
        )
        self.assertEqual(
            1,
            self.conn.execute(
                "SELECT COUNT(*) FROM activity_workout_methods"
            ).fetchone()[0],
        )

    def test_migrate_is_idempotent(self):
        migrate(self.conn)
        version = migrate(self.conn)

        self.assertEqual(SCHEMA_VERSION, version)

    def test_foreign_keys_are_enabled(self):
        self.assertEqual(
            1,
            self.conn.execute("PRAGMA foreign_keys").fetchone()[0],
        )

    def test_equipment_usage_view_aggregates_every_link(self):
        migrate(self.conn)
        self.conn.execute(
            "INSERT INTO equipment (id, type, name, target_distance_m) "
            "VALUES ('shoe-1', 'shoe', 'Pegasus 40', 800000)"
        )
        self.conn.execute(
            "INSERT INTO equipment (id, type, name) "
            "VALUES ('trailer-1', 'other', 'Thule')"
        )
        self.conn.execute(
            "INSERT INTO activities (id, local_date, sport, distance_m, duration_s) "
            "VALUES ('a1', '2026-10-01', 'run', 10000, 3600)"
        )
        self.conn.executemany(
            "INSERT INTO activity_equipment "
            "(activity_id, equipment_id, role) VALUES (?, ?, ?)",
            [
                ("a1", "shoe-1", "primary"),
                ("a1", "trailer-1", "secondary"),
            ],
        )

        for equipment_id in ("shoe-1", "trailer-1"):
            usage = self.conn.execute(
                "SELECT * FROM equipment_usage WHERE equipment_id = ?",
                (equipment_id,),
            ).fetchone()

            self.assertEqual(1, usage["activity_count"])
            self.assertEqual(10000, usage["distance_m"])
            self.assertEqual(3600, usage["duration_s"])
            self.assertEqual("2026-10-01", usage["first_used_on"])
            self.assertEqual("2026-10-01", usage["last_used_on"])

    def test_source_records_are_unique_per_source_type_and_external_id(self):
        migrate(self.conn)
        values = ("intervals", "activity", "i123", "checksum")

        self.conn.execute(
            "INSERT INTO source_records (source, record_type, external_id, checksum) "
            "VALUES (?, ?, ?, ?)",
            values,
        )

        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute(
                "INSERT INTO source_records "
                "(source, record_type, external_id, checksum) "
                "VALUES (?, ?, ?, ?)",
                values,
            )

    def test_cascades_activity_children(self):
        migrate(self.conn)
        self.conn.execute(
            "INSERT INTO activities (id, local_date, sport) "
            "VALUES ('a1', '2026-10-01', 'run')"
        )
        self.conn.execute(
            "INSERT INTO activity_laps (activity_id, lap_index) VALUES ('a1', 1)"
        )
        self.conn.execute("DELETE FROM activities WHERE id = 'a1'")

        count = self.conn.execute(
            "SELECT COUNT(*) FROM activity_laps"
        ).fetchone()[0]
        self.assertEqual(0, count)

    def test_activity_equipment_allows_only_one_primary_item(self):
        migrate(self.conn)
        self.conn.execute(
            "INSERT INTO activities (id, local_date, sport) "
            "VALUES ('a1', '2026-10-01', 'run')"
        )
        self.conn.execute(
            "INSERT INTO equipment (id, type, name) VALUES "
            "('shoe-1', 'shoe', 'Pegasus 40'), "
            "('shoe-2', 'shoe', 'Boston 12')"
        )
        self.conn.execute(
            "INSERT INTO activity_equipment (activity_id, equipment_id) "
            "VALUES ('a1', 'shoe-1')"
        )

        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute(
                "INSERT INTO activity_equipment (activity_id, equipment_id) "
                "VALUES ('a1', 'shoe-2')"
            )

    def test_manual_field_source_can_have_no_source_record(self):
        migrate(self.conn)
        self.conn.execute(
            "INSERT INTO activities (id, local_date, sport) "
            "VALUES ('a1', '2026-10-01', 'run')"
        )
        self.conn.execute(
            "INSERT INTO activity_field_sources "
            "(activity_id, field_name, source, is_manual) "
            "VALUES ('a1', 'training_load', 'manual', 1)"
        )

        count = self.conn.execute(
            "SELECT COUNT(*) FROM activity_field_sources"
        ).fetchone()[0]
        self.assertEqual(1, count)

    def test_migrate_rejects_newer_schema(self):
        self.conn.execute("PRAGMA user_version = 999")
        self.conn.commit()

        with self.assertRaises(RuntimeError):
            migrate(self.conn)

    def test_open_database_creates_parent_directory_and_migrates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "nested" / "training.db"
            conn = open_database(path)
            self.addCleanup(conn.close)

            self.assertTrue(path.exists())
            self.assertEqual(
                SCHEMA_VERSION,
                conn.execute("PRAGMA user_version").fetchone()[0],
            )


if __name__ == "__main__":
    unittest.main()
