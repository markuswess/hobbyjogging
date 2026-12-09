import json
import unittest
from types import SimpleNamespace

from hobbyjogging_core import TrainingWriter, connect, migrate

from hobbyjogging_import.actions import (
    accept_suggestion,
    classify_workout,
    create_from_item,
    exclude_activity,
    ignore_item,
    link_candidate,
    pick_value,
    resolve_item,
    trust_intervals,
)


class ActionTests(unittest.TestCase):

    def setUp(self):
        self.conn = connect(":memory:")
        self.addCleanup(self.conn.close)
        migrate(self.conn)
        self.writer = TrainingWriter(self.conn)
        self.run_id = self.writer.start_import_run("test")
        self.source_record_id = self.writer.upsert_source_record(
            source="fit",
            record_type="activity",
            external_id="run.fit:1",
            checksum="c1",
            import_run_id=self.run_id,
        )
        self.writer.upsert_activity(
            "a1",
            {
                "local_date": "2026-10-01",
                "sport": "run",
                "started_at_utc": "2026-10-01T06:00:00Z",
                "duration_s": 3600,
                "elapsed_s": 3700,
                "distance_m": 10000,
            },
            source="fit",
            source_record_id=self.source_record_id,
        )
        self.writer.link_activity_source(
            "a1",
            self.source_record_id,
            match_method="created",
        )
        self.conn.commit()

    def _item(self, category="quality", **context):
        self._fingerprints = getattr(self, "_fingerprints", 0) + 1
        item_id, _ = self.writer.record_review_item(
            category=category,
            detail="test item",
            context=context,
            fingerprint=f"fp-{category}-{self._fingerprints}",
            activity_id="a1",
            source_record_id=self.source_record_id,
            import_run_id=self.run_id,
        )
        self.conn.commit()
        return self.writer.review_item(item_id)

    def _edit_log(self, field=None):
        rows = self.conn.execute(
            "SELECT entity_kind, entity_id, field, old_json, new_json, note "
            "FROM edit_log ORDER BY id"
        ).fetchall()
        if field is None:
            return [tuple(row) for row in rows]
        return [tuple(row) for row in rows if row["field"] == field]

    def _status(self, item_id):
        return self.conn.execute(
            "SELECT status FROM review_items WHERE id = ?", (item_id,)
        ).fetchone()["status"]

    def test_resolve_and_ignore_log_the_review_status(self):
        first = self._item()
        second = self._item()

        resolve_item(self.writer, first)
        ignore_item(self.writer, second)

        self.assertEqual("resolved", self._status(first["id"]))
        self.assertEqual("ignored", self._status(second["id"]))
        log = self._edit_log("status")
        self.assertEqual(2, len(log))
        self.assertEqual(
            [("review_item", str(first["id"]), "open", "resolved")],
            [(row[0], row[1], json.loads(row[3]), json.loads(row[4]))
             for row in log[:1]],
        )

    def test_exclude_activity_hides_it_and_closes_its_items(self):
        item = self._item()

        result = exclude_activity(self.writer, "a1", item_id=item["id"])

        self.assertEqual("excluded", result.action)
        self.assertEqual(1, result.resolved_items)
        row = self.conn.execute(
            "SELECT excluded_at FROM activities WHERE id = 'a1'"
        ).fetchone()
        self.assertIsNotNone(row["excluded_at"])
        self.assertEqual("resolved", self._status(item["id"]))
        self.assertEqual(1, len(self._edit_log("excluded_at")))

    def test_pick_value_writes_the_manual_value_and_resolves(self):
        item = self._item(
            category="field_conflict",
            field="distance_m",
            current={"source": "fit", "value": 10000},
            incoming={"source": "intervals", "value": 10500},
        )

        result = pick_value(
            self.writer,
            item,
            "distance_m",
            10500.0,
            note="triage: picked incoming value",
        )

        self.assertEqual(10500.0, result.application.new)
        row = self.conn.execute(
            "SELECT distance_m FROM activities WHERE id = 'a1'"
        ).fetchone()
        self.assertEqual(10500.0, row["distance_m"])
        self.assertEqual("resolved", self._status(item["id"]))
        self.assertTrue(self._edit_log("distance_m"))

    def test_accept_suggestion_writes_the_suggested_sport(self):
        item = self._item(
            category="consistency",
            rule="trail",
            suggested="trail_run",
        )

        result = accept_suggestion(self.writer, item)

        self.assertEqual("trail_run", result.application.new)
        row = self.conn.execute(
            "SELECT sport FROM activities WHERE id = 'a1'"
        ).fetchone()
        self.assertEqual("trail_run", row["sport"])
        self.assertEqual("resolved", self._status(item["id"]))

    def test_accept_suggestion_rejects_a_foreign_item(self):
        with self.assertRaises(ValueError):
            accept_suggestion(self.writer, self._item(category="quality"))

    def test_create_from_item_creates_and_resolves(self):
        source_id = self.writer.upsert_source_record(
            source="strava",
            record_type="activity",
            external_id="strava-9",
            checksum="c9",
            import_run_id=self.run_id,
        )
        item = self._item(
            category="create_activity",
            source="strava",
            source_record_id=source_id,
            values={
                "local_date": "2026-10-02",
                "sport": "run",
                "duration_s": 1800,
                "distance_m": 5000,
            },
        )

        result = create_from_item(self.writer, item)

        self.assertEqual("created", result.action)
        row = self.conn.execute(
            "SELECT sport, distance_m FROM activities WHERE id = ?",
            (result.activity_id,),
        ).fetchone()
        self.assertEqual("run", row["sport"])
        self.assertEqual(5000, row["distance_m"])
        self.assertEqual("resolved", self._status(item["id"]))
        self.assertEqual(1, len(self._edit_log("created")))

    def test_create_from_item_without_values_raises(self):
        item = self._item(category="create_activity", source="strava")

        with self.assertRaises(ValueError):
            create_from_item(self.writer, item)

    def test_link_candidate_relinks_the_source_record(self):
        item = self._item(
            category="ambiguous_match",
            external_id="ext-1",
            candidates=[{"activity_id": "a1"}],
        )

        result = link_candidate(self.writer, item, "a1")

        self.assertEqual("linked", result.action)
        self.assertEqual("resolved", self._status(item["id"]))
        link = self.conn.execute(
            "SELECT activity_id FROM activity_sources "
            "WHERE source_record_id = ?",
            (self.source_record_id,),
        ).fetchone()
        self.assertEqual("a1", link["activity_id"])
        self.assertEqual(1, len(self._edit_log("link")))

    def test_classify_workout_writes_manual_sets_and_logs(self):
        item = self._item(category="workout_classification")

        result = classify_workout(
            self.writer,
            item,
            ["intervals"],
            ["threshold"],
        )

        self.assertEqual("classified", result.action)
        methods = self.conn.execute(
            "SELECT method FROM activity_workout_methods "
            "WHERE activity_id = 'a1'"
        ).fetchall()
        self.assertEqual(["intervals"], [row["method"] for row in methods])
        self.assertEqual("resolved", self._status(item["id"]))
        self.assertEqual(
            {"methods", "targets"},
            {row[2] for row in self._edit_log() if row[0] == "activity"},
        )

    def test_trust_intervals_records_the_forced_owner(self):
        source_id = self.writer.upsert_source_record(
            source="intervals",
            record_type="activity",
            external_id="i1",
            checksum="ci1",
            import_run_id=self.run_id,
        )
        self.writer.link_activity_source(
            "a1",
            source_id,
            match_method="created",
        )
        item = self._item(
            category="field_conflict",
            field="distance_m",
            current={"source": "fit", "value": 10000},
            incoming={"source": "intervals", "value": 10500},
        )
        self.conn.commit()

        def fake_reimport(activity_id):
            self.writer.upsert_activity(
                activity_id,
                {"distance_m": 10500},
                source="intervals",
                source_record_id=source_id,
                force=True,
            )
            return SimpleNamespace(activities_imported=1)

        result = trust_intervals(self.writer, item, reimport=fake_reimport)

        self.assertEqual("i1", result.external_id)
        self.assertEqual(10500.0, self.conn.execute(
            "SELECT distance_m FROM activities WHERE id = 'a1'"
        ).fetchone()["distance_m"])
        owners = self.conn.execute(
            "SELECT owner_source FROM activity_manual_fields "
            "WHERE activity_id = 'a1' AND field_name = 'distance_m'"
        ).fetchone()
        self.assertEqual("intervals", owners["owner_source"])
        self.assertEqual(1, result.resolved)
        self.assertEqual("resolved", self._status(item["id"]))
        self.assertEqual(1, len(self._edit_log("owner:distance_m")))

    def test_trust_intervals_needs_a_linked_intervals_activity(self):
        item = self._item(category="field_conflict", field="distance_m")

        with self.assertRaises(ValueError):
            trust_intervals(self.writer, item)


if __name__ == "__main__":
    unittest.main()
