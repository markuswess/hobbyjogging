import http.client
import json
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.parse import urlencode

from hobbyjogging_core import TrainingWriter, open_database

from hobbyjogging_import.app.server import make_server


class BrushTests(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.database = Path(self.temp_dir.name) / "brush.db"
        conn = open_database(self.database)
        writer = TrainingWriter(conn)
        run_id = writer.start_import_run("test")
        source_id = writer.upsert_source_record(
            source="fit",
            record_type="activity",
            external_id="run.fit:1",
            checksum="c1",
            import_run_id=run_id,
        )
        writer.upsert_activity(
            "a1",
            {
                "local_date": "2026-10-01",
                "sport": "run",
                "started_at_utc": "2026-10-01T06:00:00Z",
                "duration_s": 3600,
                "distance_m": 10000,
            },
            source="fit",
            source_record_id=source_id,
        )
        writer.link_activity_source("a1", source_id, match_method="created")
        self.quality_id, _ = writer.record_review_item(
            category="quality",
            detail="no timing data",
            context={"rule": "zero_duration"},
            fingerprint="fp-quality",
            activity_id="a1",
            source_record_id=source_id,
            import_run_id=run_id,
        )
        self.conflict_id, _ = writer.record_review_item(
            category="field_conflict",
            detail="distance differs",
            context={
                "field": "distance_m",
                "current": {"source": "fit", "value": 10000},
                "incoming": {"source": "intervals", "value": 10500},
            },
            fingerprint="fp-conflict",
            activity_id="a1",
            source_record_id=source_id,
            import_run_id=run_id,
        )
        conn.commit()
        conn.close()

        self.server = make_server(self.database)
        self.port = self.server.server_port
        self.csrf = self.server.csrf
        self.thread = threading.Thread(
            target=self.server.serve_forever,
            daemon=True,
        )
        self.thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    # -- helpers -----------------------------------------------------------

    def _request(self, method, path, form=None, headers=None):
        body = urlencode(form).encode() if form is not None else None
        merged = {
            "Cookie": f"brush_csrf={self.csrf}",
            "Origin": f"http://127.0.0.1:{self.port}",
        }
        if form is not None:
            merged["Content-Type"] = "application/x-www-form-urlencoded"
        merged.update(headers or {})
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        conn.request(method, path, body=body, headers=merged)
        response = conn.getresponse()
        data = response.read().decode("utf-8", "replace")
        result = (response.status, dict(response.getheaders()), data)
        conn.close()
        return result

    def _post(self, item_id, action, **form):
        form.setdefault("csrf", self.csrf)
        return self._request("POST", f"/item/{item_id}/{action}", form=form)

    def _db(self):
        return open_database(self.database)

    def _status(self, item_id):
        conn = self._db()
        try:
            return conn.execute(
                "SELECT status FROM review_items WHERE id = ?", (item_id,)
            ).fetchone()["status"]
        finally:
            conn.close()

    # -- tests -------------------------------------------------------------

    def test_the_queue_lists_open_items_and_carries_the_token(self):
        status, _, body = self._request("GET", "/")

        self.assertEqual(200, status)
        self.assertIn("Review queue", body)
        self.assertIn("no timing data", body)

    def test_the_item_page_shows_the_detail(self):
        status, _, body = self._request(
            "GET",
            f"/item/{self.quality_id}",
        )

        self.assertEqual(200, status)
        self.assertIn("no timing data", body)
        self.assertIn("resolve", body)
        self.assertIn(f'name="csrf" value="{self.csrf}"', body)

    def test_the_item_page_has_source_links(self):
        conn = self._db()
        writer = TrainingWriter(conn)
        run_id = writer.start_import_run("links")
        intervals = writer.upsert_source_record(
            source="intervals",
            record_type="activity",
            external_id="i123",
            checksum="ci",
            import_run_id=run_id,
        )
        writer.link_activity_source("a1", intervals, match_method="created")
        strava = writer.upsert_source_record(
            source="strava",
            record_type="social",
            external_id="s42",
            checksum="cs",
            import_run_id=run_id,
        )
        writer.upsert_activity_social(
            "a1",
            source="strava",
            source_record_id=strava,
            external_id="s42",
            url="https://www.strava.com/activities/s42",
        )
        runalyze = writer.upsert_source_record(
            source="runalyze",
            record_type="activity",
            external_id="100021005",
            checksum="cr",
            import_run_id=run_id,
        )
        writer.link_activity_source("a1", runalyze, match_method="created")
        conn.commit()
        conn.close()

        status, _, body = self._request(
            "GET",
            f"/item/{self.quality_id}",
        )

        self.assertEqual(200, status)
        self.assertIn("https://intervals.icu/activities/i123", body)
        self.assertIn("https://www.strava.com/activities/s42", body)
        self.assertIn("https://runalyze.com/activity/100021005", body)

    def test_a_resolved_item_can_be_revisited_and_reopened(self):
        status, _, _ = self._post(self.quality_id, "resolve")
        self.assertEqual(303, status)

        status, _, body = self._request("GET", "/?status=resolved")
        self.assertEqual(200, status)
        self.assertIn("no timing data", body)
        self.assertIn("1 resolved", body)

        status, _, body = self._request("GET", "/")
        self.assertEqual(200, status)
        self.assertNotIn("no timing data", body)

        status, _, body = self._request("GET", f"/item/{self.quality_id}")
        self.assertEqual(200, status)
        self.assertIn("status resolved", body)
        self.assertIn(
            f'action="/item/{self.quality_id}/reopen"',
            body,
        )
        self.assertNotIn(
            f'action="/item/{self.quality_id}/resolve"',
            body,
        )

        status, _, _ = self._post(self.quality_id, "resolve")
        self.assertEqual(400, status)

        status, _, _ = self._post(self.quality_id, "reopen")
        self.assertEqual(303, status)
        self.assertEqual("open", self._status(self.quality_id))

        status, _, body = self._request("GET", "/")
        self.assertEqual(200, status)
        self.assertIn("no timing data", body)

    def test_a_post_without_a_csrf_token_is_refused(self):
        status, _, _ = self._request(
            "POST",
            f"/item/{self.quality_id}/resolve",
            form={"note": "x"},
        )

        self.assertEqual(403, status)
        self.assertEqual("open", self._status(self.quality_id))

    def test_a_foreign_origin_is_refused(self):
        status, _, _ = self._request(
            "POST",
            f"/item/{self.quality_id}/resolve",
            form={"csrf": self.csrf},
            headers={"Origin": "http://evil.test"},
        )

        self.assertEqual(403, status)
        self.assertEqual("open", self._status(self.quality_id))

    def test_a_foreign_host_is_refused(self):
        status, _, _ = self._request(
            "GET",
            "/",
            headers={"Host": "evil.test"},
        )

        self.assertEqual(403, status)

    def test_resolve_redirects_and_logs_the_status(self):
        status, headers, _ = self._post(self.quality_id, "resolve")

        self.assertEqual(303, status)
        self.assertTrue(
            headers["Location"].startswith(f"/item/{self.quality_id}?msg=")
        )
        self.assertEqual("resolved", self._status(self.quality_id))
        conn = self._db()
        try:
            row = conn.execute(
                "SELECT entity_kind, field, new_json FROM edit_log "
                "ORDER BY id DESC LIMIT 1"
            ).fetchone()
        finally:
            conn.close()
        self.assertEqual(
            ("review_item", "status", json.dumps("resolved")),
            (row["entity_kind"], row["field"], row["new_json"]),
        )

    def test_exclude_hides_the_activity(self):
        status, _, _ = self._post(
            self.quality_id,
            "exclude",
            activity_id="a1",
        )

        self.assertEqual(303, status)
        conn = self._db()
        try:
            row = conn.execute(
                "SELECT excluded_at FROM activities WHERE id = 'a1'"
            ).fetchone()
        finally:
            conn.close()
        self.assertIsNotNone(row["excluded_at"])

    def test_pick_writes_the_incoming_value(self):
        status, _, _ = self._post(
            self.conflict_id,
            "pick",
            field="distance_m",
            choice="incoming",
        )

        self.assertEqual(303, status)
        conn = self._db()
        try:
            row = conn.execute(
                "SELECT distance_m FROM activities WHERE id = 'a1'"
            ).fetchone()
        finally:
            conn.close()
        self.assertEqual(10500.0, row["distance_m"])
        self.assertEqual("resolved", self._status(self.conflict_id))

    def test_an_unknown_item_is_not_found(self):
        status, _, _ = self._request("GET", "/item/9999")

        self.assertEqual(404, status)

        status, _, _ = self._post(9999, "resolve")

        self.assertEqual(400, status)

    def test_the_parser_accepts_the_brush_command(self):
        from hobbyjogging_import.cli import build_parser

        args = build_parser().parse_args(
            ["brush", "--no-open", "--port", "9001"]
        )

        self.assertEqual("brush", args.command)
        self.assertEqual(9001, args.port)
        self.assertTrue(args.no_open)

    # -- batch -------------------------------------------------------------

    def _post_pairs(self, path, pairs):
        body = urlencode(pairs).encode()
        headers = {
            "Cookie": f"brush_csrf={self.csrf}",
            "Origin": f"http://127.0.0.1:{self.port}",
            "Content-Type": "application/x-www-form-urlencoded",
        }
        conn = http.client.HTTPConnection(
            "127.0.0.1", self.port, timeout=5
        )
        conn.request("POST", path, body=body, headers=headers)
        response = conn.getresponse()
        data = response.read().decode("utf-8", "replace")
        result = (response.status, dict(response.getheaders()), data)
        conn.close()
        return result

    def _batch(self, action, ids, note=""):
        pairs = [("csrf", self.csrf), ("action", action), ("note", note)]
        pairs += [("item_ids", str(item_id)) for item_id in ids]
        return pairs

    def test_the_queue_offers_batch_checkboxes(self):
        _, _, body = self._request("GET", "/")

        self.assertIn('name="item_ids"', body)
        self.assertIn('action="/batch/preview"', body)
        self.assertIn("<option value=\"resolve\">resolve</option>", body)

    def test_a_batch_preview_lists_the_selection(self):
        status, _, body = self._post_pairs(
            "/batch/preview",
            self._batch("resolve", [self.quality_id, self.conflict_id]),
        )

        self.assertEqual(200, status)
        self.assertIn("Batch preview: resolve", body)
        self.assertIn("2 of 2 selected item(s) will be written", body)
        self.assertIn("apply 2 item(s)", body)

    def test_a_batch_preview_marks_ineligible_items(self):
        status, _, body = self._post_pairs(
            "/batch/preview",
            self._batch("accept", [self.quality_id]),
        )

        self.assertEqual(200, status)
        self.assertIn("no suggestion", body)
        self.assertIn("0 of 1 selected item(s) will be written", body)

    def test_a_batch_apply_writes_and_manifests(self):
        status, headers, _ = self._post_pairs(
            "/batch/apply",
            self._batch("resolve", [self.quality_id, self.conflict_id]),
        )

        self.assertEqual(303, status)
        self.assertTrue(headers["Location"].startswith("/?msg="))
        self.assertEqual("resolved", self._status(self.quality_id))
        self.assertEqual("resolved", self._status(self.conflict_id))

        manifests = list(
            (self.database.parent / "brush-manifests").glob("*.json")
        )
        self.assertEqual(1, len(manifests))
        manifest = json.loads(manifests[0].read_text())
        self.assertEqual("resolve", manifest["action"])
        self.assertEqual(
            {"applied": 2, "failed": 0, "skipped": 0},
            manifest["counts"],
        )
        self.assertEqual(2, len(manifest["items"]))

    def test_a_batch_apply_skips_the_ineligible_and_counts_them(self):
        status, _, _ = self._post_pairs(
            "/batch/apply",
            self._batch("accept", [self.quality_id]),
        )

        self.assertEqual(303, status)
        manifest = json.loads(
            next(
                (self.database.parent / "brush-manifests").glob("*.json")
            ).read_text()
        )
        self.assertEqual(
            {"applied": 0, "failed": 0, "skipped": 1},
            manifest["counts"],
        )
        self.assertEqual("open", self._status(self.quality_id))

    def test_a_batch_apply_needs_a_csrf_token(self):
        status, _, _ = self._post_pairs(
            "/batch/apply",
            [("action", "resolve"), ("item_ids", str(self.quality_id))],
        )

        self.assertEqual(403, status)
        self.assertEqual("open", self._status(self.quality_id))

    def test_an_unknown_batch_action_is_refused(self):
        status, _, _ = self._post_pairs(
            "/batch/preview",
            self._batch("delete-everything", [self.quality_id]),
        )

        self.assertEqual(400, status)

    def test_an_empty_batch_is_refused(self):
        status, _, _ = self._post_pairs(
            "/batch/preview",
            self._batch("resolve", []),
        )

        self.assertEqual(400, status)

    # -- dossier and health ------------------------------------------------

    def test_the_dossier_shows_owners_sources_tags_and_history(self):
        conn = self._db()
        try:
            conn.execute(
                "INSERT INTO activity_tags (activity_id, tag, source) "
                "VALUES ('a1', 'kanal', 'intervals')"
            )
            conn.execute(
                "INSERT INTO edit_log "
                "(entity_kind, entity_id, field, old_json, new_json, source) "
                "VALUES ('activity', 'a1', 'distance_m', '1', '2', 'manual')"
            )
            conn.commit()
        finally:
            conn.close()

        status, _, body = self._request("GET", "/activity/a1")

        self.assertEqual(200, status)
        self.assertIn("Field owners", body)
        self.assertIn("distance_m", body)
        self.assertIn("Sources", body)
        self.assertIn("run.fit:1", body)
        self.assertIn("kanal [intervals]", body)
        self.assertIn("Edit history", body)

    def test_the_item_page_links_to_the_dossier(self):
        _, _, body = self._request("GET", f"/item/{self.quality_id}")

        self.assertIn('href="/activity/a1"', body)

    def test_the_health_page_counts_the_gaps(self):
        status, _, body = self._request("GET", "/health")

        self.assertEqual(200, status)
        self.assertIn("Coverage gaps", body)
        self.assertIn("no device", body)
        self.assertIn("no gear", body)
        self.assertIn("Open review items", body)
        self.assertIn("Source freshness", body)

    def test_an_unknown_activity_is_not_found(self):
        status, _, _ = self._request("GET", "/activity/nope")

        self.assertEqual(404, status)

    # -- parity ------------------------------------------------------------

    def test_the_browser_and_the_service_write_the_same_rows(self):
        import shutil

        from hobbyjogging_import.actions import resolve_item
        from hobbyjogging_core import TrainingWriter

        copy = Path(self.temp_dir.name) / "parity.db"
        shutil.copy(self.database, copy)

        status, _, _ = self._post(
            self.quality_id,
            "resolve",
            note="parity",
        )
        self.assertEqual(303, status)

        conn = open_database(copy)
        try:
            writer = TrainingWriter(conn)
            item = writer.review_item(self.quality_id)
            resolve_item(writer, item, note="parity")
            conn.commit()
        finally:
            conn.close()

        self.assertEqual(
            self._snapshot(self.database),
            self._snapshot(copy),
        )

    def _snapshot(self, database):
        conn = open_database(database)
        try:
            statuses = [
                tuple(row)
                for row in conn.execute(
                    "SELECT id, status FROM review_items ORDER BY id"
                )
            ]
            log = [
                tuple(row)
                for row in conn.execute(
                    "SELECT entity_kind, entity_id, field, old_json, "
                    "new_json, source, note FROM edit_log ORDER BY id"
                )
            ]
            return statuses, log
        finally:
            conn.close()


if __name__ == "__main__":
    unittest.main()
