import json
import tempfile
import unittest
import warnings
import zipfile
from datetime import date
from pathlib import Path

from hobbyjogging_core import connect, migrate
from hobbyjogging_import.strava import gear_keys, read_export
from hobbyjogging_import.strava_import import StravaCsvImporter

ACTIVITIES_HEADER = (
    "Activity ID,Activity Date,Activity Name,Activity Type,"
    "Activity Description,Elapsed Time,Distance,Gear,Private,Commute\n"
)


def _activity_row(
    external_id="123",
    date="Oct 01, 2026, 8:05:00 AM",
    name="Bakery run",
    sport="Run",
    description="Race you to the bakery",
    elapsed=3600,
    distance="10.0",
    gear="Pegasus",
):
    return (
        f'{external_id},"{date}",{name},{sport},"{description}",'
        f"{elapsed},{distance},{gear},0,0\n"
    )


class StravaExportTests(unittest.TestCase):

    def test_reads_english_activities_and_gear(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "activities.csv").write_text(
                ACTIVITIES_HEADER + _activity_row(),
                encoding="utf-8",
            )
            (root / "shoes.csv").write_text(
                "Shoe Name,Shoe Brand,Shoe Model\n"
                "Pegasus,Nike,Pegasus 40\n",
                encoding="utf-8",
            )

            export = read_export(root)

        self.assertEqual(1, len(export.activities))
        activity = export.activities[0]
        self.assertEqual("123", activity.external_id)
        self.assertEqual("2026-10-01", activity.local_date)
        self.assertEqual(10000, activity.distance_m)
        self.assertEqual("Pegasus", activity.gear)
        self.assertEqual(
            "https://www.strava.com/activities/123",
            activity.url,
        )

        self.assertEqual(1, len(export.gear))
        gear = export.gear[0]
        self.assertEqual("shoe", gear.type)
        self.assertEqual("Pegasus", gear.name)
        self.assertEqual("Nike", gear.brand)
        self.assertEqual("Pegasus 40", gear.model)

    def test_wide_export_uses_the_metres_distance_column(self):
        # The 2026 export repeats Distance: the first copy is the display unit
        # (km here), the second is metres. Gear lives in Activity Gear.
        header = (
            "Activity ID,Activity Date,Activity Name,Activity Type,"
            "Activity Description,Elapsed Time,Distance,Activity Gear,Gear,"
            "Elapsed Time,Moving Time,Distance\n"
        )
        row = (
            '123,"Oct 01, 2026, 8:05:00 AM",Bakery run,Run,"Race you",'
            "3600,10.0,Pegasus,,3600.0,3500.0,10000.0\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "activities.csv").write_text(
                header + row,
                encoding="utf-8",
            )

            export = read_export(root)

        activity = export.activities[0]
        self.assertEqual(10000, activity.distance_m)
        self.assertEqual(3600, activity.elapsed_s)
        self.assertEqual("Pegasus", activity.gear)

    def test_wide_export_reads_a_swim_distance_in_metres(self):
        # Swims show metres in both copies; the second is still the metres one.
        header = (
            "Activity ID,Activity Date,Activity Name,Activity Type,"
            "Elapsed Time,Distance,Moving Time,Distance\n"
        )
        row = '123,"Sep 12, 2023, 7:00:00 AM",Swim,Swim,992,318,992.0,317.8\n'
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "activities.csv").write_text(
                header + row,
                encoding="utf-8",
            )

            export = read_export(root)

        self.assertEqual(317.8, export.activities[0].distance_m)

    def test_reads_german_gear_headers(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "activities.csv").write_text(
                ACTIVITIES_HEADER + _activity_row(),
                encoding="utf-8",
            )
            (root / "shoes.csv").write_text(
                "Schuhname,Schuhmarke,Schuhmodell\n"
                "Pegasus,Nike,Pegasus 40\n",
                encoding="utf-8",
            )

            export = read_export(root)

        self.assertEqual("Pegasus", export.gear[0].name)
        self.assertEqual("Nike", export.gear[0].brand)

    def test_a_shoe_without_a_name_is_named_by_brand_and_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "activities.csv").write_text(
                ACTIVITIES_HEADER + _activity_row(),
                encoding="utf-8",
            )
            (root / "shoes.csv").write_text(
                "Schuhname,Schuhmarke,Schuhmodell\n"
                ",Lunge,Classic Run Gelb\n"
                ",,\n",
                encoding="utf-8",
            )

            export = read_export(root)

        self.assertEqual(1, len(export.gear))
        shoe = export.gear[0]
        self.assertEqual("Lunge Classic Run Gelb", shoe.name)
        self.assertEqual("Lunge", shoe.brand)
        self.assertEqual("Classic Run Gelb", shoe.model)

    def test_gear_keys_cover_the_short_and_full_labels(self):
        self.assertEqual(
            [
                "name:wanderbock",
                "name:lowa orange",
                "name:lowa orange wanderbock",
            ],
            gear_keys("Wanderbock", "Lowa", "Orange"),
        )
        self.assertEqual(
            ["name:lunge classic run gelb"],
            gear_keys("Lunge Classic Run Gelb"),
        )

    def test_reads_german_activity_headers(self):
        # The German export puts the gear *name* in Aktivitätsausrüstung and a
        # numeric gear id in Ausrüstung; the name column must win.
        header = (
            "Aktivitäts-ID,Aktivitätsdatum,Name der Aktivität,Aktivitätsart,"
            "Aktivitätsbeschreibung,Aktivitätsausrüstung,Verstrichene Zeit,"
            "Bewegungszeit,Distanz,Distanz,Max. Herzfrequenz,Höhenzunahme,"
            "Ausrüstung,Privat,Pendeln\n"
        )
        row = (
            '123,"01.10.2026, 08:05:00",Bakery run,Run,'
            '"Race you to the bakery",Pegasus,3600,3500,10.0,10000.0,182,'
            "120.5,24852305.0,0,0\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "activities.csv").write_text(
                header + row,
                encoding="utf-8",
            )

            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                export = read_export(root)

        self.assertEqual([], [str(item.message) for item in caught])
        activity = export.activities[0]
        self.assertEqual("Bakery run", activity.name)
        self.assertEqual("Race you to the bakery", activity.description)
        self.assertEqual("Run", activity.sport)
        self.assertEqual("2026-10-01", activity.local_date)
        self.assertEqual(3600, activity.elapsed_s)
        self.assertEqual(3500, activity.moving_s)
        self.assertEqual(10000, activity.distance_m)
        self.assertEqual(182, activity.max_hr)
        self.assertEqual(120.5, activity.elevation_gain_m)
        self.assertEqual("Pegasus", activity.gear)

    def test_warns_when_a_known_column_has_no_alias(self):
        header = (
            "Aktivitäts-ID,Aktivitätsdatum,Aktivitätsart,Verstrichene Zeit,"
            "Distanz\n"
        )
        row = '123,"01.10.2026, 08:05:00",Run,3600,10.0\n'
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "activities.csv").write_text(
                header + row,
                encoding="utf-8",
            )

            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                read_export(root)

        messages = [str(item.message) for item in caught]
        self.assertTrue(any("no title column" in text for text in messages))

    def test_warns_for_every_missing_known_column(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "activities.csv").write_text(
                "Aktivitäts-ID\n123\n",
                encoding="utf-8",
            )

            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                read_export(root)

        messages = [str(item.message) for item in caught]
        for label in ("date", "title", "sport", "distance"):
            self.assertTrue(
                any(f"no {label} column" in text for text in messages),
                f"missing warning for {label}: {messages}",
            )

    def test_reads_a_zip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "export.zip"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr(
                    "activities.csv",
                    ACTIVITIES_HEADER + _activity_row(),
                )
                archive.writestr(
                    "shoes.csv",
                    "Shoe Name,Shoe Brand,Shoe Model\n"
                    "Pegasus,Nike,Pegasus 40\n",
                )

            export = read_export(path)

        self.assertEqual(1, len(export.activities))
        self.assertEqual(1, len(export.gear))

    def test_rejects_an_export_without_activities(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                read_export(Path(tmp))


class StravaImportTests(unittest.TestCase):

    def setUp(self):
        self.conn = connect(":memory:")
        self.addCleanup(self.conn.close)
        migrate(self.conn)
        self.conn.execute(
            """
            INSERT INTO activities (
                id, local_date, started_at_utc, tz_offset_min, sport,
                name, description, elapsed_s, duration_s, distance_m
            ) VALUES (
                'a1', '2026-10-01', '2026-10-01T06:00:00Z', 120, 'run',
                'Morning run', 'Easy', 3600, 3500, 10000
            )
            """
        )
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def _export(self, row=None, shoes=None):
        (self.root / "activities.csv").write_text(
            ACTIVITIES_HEADER + (row or _activity_row()),
            encoding="utf-8",
        )
        if shoes is not None:
            (self.root / "shoes.csv").write_text(shoes, encoding="utf-8")
        return self.root

    def _social(self):
        return self.conn.execute(
            "SELECT title, description, url FROM activity_social "
            "WHERE activity_id = 'a1' AND source = 'strava'"
        ).fetchall()

    def test_writes_social_without_touching_the_canonical_fields(self):
        summary = StravaCsvImporter(self.conn).import_export(self._export())

        self.assertEqual(1, summary.social_written)
        self.assertEqual(1, summary.social_created)
        rows = self._social()
        self.assertEqual(1, len(rows))
        self.assertEqual("Bakery run", rows[0]["title"])
        self.assertEqual("Race you to the bakery", rows[0]["description"])

        activity = self.conn.execute(
            "SELECT name, description FROM activities WHERE id = 'a1'"
        ).fetchone()
        self.assertEqual("Morning run", activity["name"])
        self.assertEqual("Easy", activity["description"])

    def test_unmatched_rows_write_nothing(self):
        row = _activity_row(
            external_id="999",
            date="Oct 05, 2026, 8:05:00 AM",
            name="Other run",
        )
        summary = StravaCsvImporter(self.conn).import_export(self._export(row))

        self.assertEqual(0, summary.social_written)
        self.assertEqual(1, summary.unmatched)
        self.assertEqual([], self._social())

    def test_rerun_is_idempotent(self):
        importer = StravaCsvImporter(self.conn)
        importer.import_export(self._export())
        importer.import_export(self._export())

        self.assertEqual(1, len(self._social()))
        count = self.conn.execute(
            "SELECT COUNT(*) FROM source_records "
            "WHERE source = 'strava' AND record_type = 'social'"
        ).fetchone()[0]
        self.assertEqual(1, count)

    def test_dry_run_writes_nothing(self):
        summary = StravaCsvImporter(self.conn).import_export(
            self._export(),
            dry_run=True,
        )

        self.assertEqual(1, summary.social_written)
        self.assertEqual([], self._social())
        self.assertEqual(
            0,
            self.conn.execute(
                "SELECT COUNT(*) FROM source_records WHERE source = 'strava'"
            ).fetchone()[0],
        )

    def test_existing_gear_is_linked_not_rewritten(self):
        self.conn.execute(
            """
            INSERT INTO equipment (id, type, name, brand, model)
            VALUES ('sheet:equipment:1', 'shoe', 'Pegasus', 'Old', 'Old')
            """
        )
        shoes = (
            "Shoe Name,Shoe Brand,Shoe Model\n"
            "Pegasus,Nike,Pegasus 40\n"
        )
        summary = StravaCsvImporter(self.conn).import_export(
            self._export(shoes=shoes)
        )

        self.assertEqual(1, summary.gear_linked)
        self.assertEqual(0, summary.gear_created)
        gear = self.conn.execute(
            "SELECT name, brand, model FROM equipment "
            "WHERE id = 'sheet:equipment:1'"
        ).fetchone()
        self.assertEqual("Pegasus", gear["name"])
        self.assertEqual("Old", gear["brand"])
        self.assertEqual("Old", gear["model"])

        link = self.conn.execute(
            "SELECT equipment_id FROM activity_equipment "
            "WHERE activity_id = 'a1' AND source = 'strava'"
        ).fetchone()
        self.assertEqual("sheet:equipment:1", link["equipment_id"])

    def test_an_empty_name_shoe_is_created_from_brand_and_model(self):
        row = _activity_row(gear="Lunge Classic Run Gelb")
        shoes = (
            "Shoe Name,Shoe Brand,Shoe Model\n"
            ",Lunge,Classic Run Gelb\n"
        )
        summary = StravaCsvImporter(self.conn).import_export(
            self._export(row, shoes=shoes)
        )

        self.assertEqual(1, summary.gear_created)
        gear = self.conn.execute(
            "SELECT type, name, brand, model FROM equipment "
            "WHERE id = 'strava:gear:lunge-classic-run-gelb'"
        ).fetchone()
        self.assertEqual("shoe", gear["type"])
        self.assertEqual("Lunge Classic Run Gelb", gear["name"])
        self.assertEqual("Lunge", gear["brand"])
        self.assertEqual("Classic Run Gelb", gear["model"])

        link = self.conn.execute(
            "SELECT equipment_id FROM activity_equipment "
            "WHERE activity_id = 'a1' AND source = 'strava'"
        ).fetchone()
        self.assertEqual(
            "strava:gear:lunge-classic-run-gelb",
            link["equipment_id"],
        )

    def test_a_short_named_shoe_links_through_its_full_activity_label(self):
        self.conn.execute(
            """
            INSERT INTO equipment (id, type, name, brand, model)
            VALUES (
                'strava:gear:wanderbock', 'shoe', 'Wanderbock',
                'Lowa', 'Orange'
            )
            """
        )
        row = _activity_row(gear="Lowa Orange Wanderbock")
        shoes = (
            "Shoe Name,Shoe Brand,Shoe Model\n"
            "Wanderbock,Lowa,Orange\n"
        )
        summary = StravaCsvImporter(self.conn).import_export(
            self._export(row, shoes=shoes)
        )

        self.assertEqual(1, summary.gear_linked)
        self.assertEqual(0, summary.gear_created)
        self.assertEqual(
            1,
            self.conn.execute("SELECT COUNT(*) FROM equipment").fetchone()[0],
        )
        link = self.conn.execute(
            "SELECT equipment_id FROM activity_equipment "
            "WHERE activity_id = 'a1' AND source = 'strava'"
        ).fetchone()
        self.assertEqual("strava:gear:wanderbock", link["equipment_id"])

    def test_unknown_gear_creates_a_row_and_links_the_activity(self):
        row = _activity_row(gear="Cloudsurfer")
        shoes = (
            "Shoe Name,Shoe Brand,Shoe Model\n"
            "Cloudsurfer,On,Cloudsurfer 2\n"
        )
        summary = StravaCsvImporter(self.conn).import_export(
            self._export(row, shoes=shoes)
        )

        self.assertEqual(1, summary.gear_created)
        gear = self.conn.execute(
            "SELECT type, name, brand, model FROM equipment "
            "WHERE id = 'strava:gear:cloudsurfer'"
        ).fetchone()
        self.assertEqual("shoe", gear["type"])
        self.assertEqual("Cloudsurfer", gear["name"])
        self.assertEqual("On", gear["brand"])
        self.assertEqual("Cloudsurfer 2", gear["model"])

        link = self.conn.execute(
            "SELECT equipment_id FROM activity_equipment "
            "WHERE activity_id = 'a1' AND source = 'strava'"
        ).fetchone()
        self.assertEqual("strava:gear:cloudsurfer", link["equipment_id"])

    def test_auto_detects_a_utc_export(self):
        row = _activity_row(date="Oct 01, 2026, 6:05:00 AM")
        summary = StravaCsvImporter(self.conn).import_export(self._export(row))

        self.assertEqual("utc", summary.date_zone)
        self.assertEqual(1, summary.social_written)
        self.assertEqual(1, len(self._social()))

    def test_forced_local_zone_does_not_match_a_utc_row(self):
        row = _activity_row(date="Oct 01, 2026, 6:05:00 AM")
        summary = StravaCsvImporter(self.conn).import_export(
            self._export(row),
            date_zone="local",
        )

        self.assertEqual("local", summary.date_zone)
        self.assertEqual(0, summary.social_written)
        self.assertEqual(1, summary.unmatched)

    def test_rejects_an_unknown_date_zone(self):
        with self.assertRaises(ValueError):
            StravaCsvImporter(self.conn).import_export(
                self._export(),
                date_zone="nope",
            )

    def test_create_policy_creates_an_activity(self):
        row = _activity_row(
            external_id="999",
            date="Oct 05, 2026, 8:05:00 AM",
            name="Bakery run",
        )

        summary = StravaCsvImporter(
            self.conn,
            create="create",
        ).import_export(self._export(row))

        self.assertEqual(1, summary.activities_created)
        self.assertEqual(1, summary.social_written)
        self.assertEqual(
            2,
            self.conn.execute("SELECT COUNT(*) FROM activities").fetchone()[0],
        )
        created = self.conn.execute(
            "SELECT id, sport, distance_m FROM activities WHERE id != 'a1'"
        ).fetchone()
        self.assertEqual("run", created["sport"])
        self.assertEqual(10000.0, created["distance_m"])
        self.assertEqual(
            1,
            self.conn.execute(
                "SELECT COUNT(*) FROM activity_sources WHERE activity_id = ?",
                (created["id"],),
            ).fetchone()[0],
        )

    def test_review_policy_queues_a_create_item(self):
        row = _activity_row(
            external_id="999",
            date="Oct 05, 2026, 8:05:00 AM",
            name="Bakery run",
        )

        summary = StravaCsvImporter(
            self.conn,
            create="review",
        ).import_export(self._export(row))

        self.assertEqual(1, summary.reviewed)
        self.assertEqual(
            1,
            self.conn.execute("SELECT COUNT(*) FROM activities").fetchone()[0],
        )
        item = self.conn.execute(
            "SELECT context_json FROM review_items "
            "WHERE category = 'create_activity'"
        ).fetchone()
        self.assertIsNotNone(item)
        self.assertEqual(
            "strava",
            json.loads(item["context_json"])["source"],
        )

    def test_text_targets_write_the_canonical_fields(self):
        self.conn.execute(
            "UPDATE activities SET name = '', description = '' "
            "WHERE id = 'a1'"
        )
        self.conn.commit()

        StravaCsvImporter(
            self.conn,
            title="name",
            description="description",
        ).import_export(self._export())

        row = self.conn.execute(
            "SELECT name, description FROM activities WHERE id = 'a1'"
        ).fetchone()
        self.assertEqual("Bakery run", row["name"])
        self.assertEqual("Race you to the bakery", row["description"])

    def test_text_targets_replace_a_garmin_owner(self):
        self.conn.execute(
            """
            INSERT INTO activity_field_sources (
                activity_id, field_name, source, value_json
            ) VALUES
                ('a1', 'name', 'fit', '"Morning run"'),
                ('a1', 'description', 'fit', '"Easy"')
            """
        )
        self.conn.commit()

        summary = StravaCsvImporter(
            self.conn,
            title="name",
            description="description",
        ).import_export(self._export())

        row = self.conn.execute(
            "SELECT name, description FROM activities WHERE id = 'a1'"
        ).fetchone()
        self.assertEqual("Bakery run", row["name"])
        self.assertEqual("Race you to the bakery", row["description"])
        owners = {
            source_row["field_name"]: source_row["source"]
            for source_row in self.conn.execute(
                "SELECT field_name, source FROM activity_field_sources "
                "WHERE activity_id = 'a1'"
            )
        }
        self.assertEqual("strava", owners["name"])
        self.assertEqual("strava", owners["description"])
        self.assertEqual(1, summary.social_written)
        self.assertEqual(1, len(self._social()))

    def test_date_range_filter(self):
        summary = StravaCsvImporter(self.conn).import_export(
            self._export(),
            start=date(2026, 10, 2),
        )

        self.assertEqual(0, summary.activities_seen)
        self.assertEqual([], self._social())


if __name__ == "__main__":
    unittest.main()
