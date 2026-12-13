import tempfile
import unittest
from dataclasses import replace
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

from hobbyjogging_core.model import (
    ActivityMetrics,
    ActivitySocial,
    ActivityWeather,
    Device,
    Event,
    FieldProvenance,
    Interval,
    Lap,
    ReviewItem,
    WellnessDay,
)
from hobbyjogging_report.dashboard import (
    build_dashboard,
    format_build_timing,
)
from hobbyjogging_report.dashboard.cache import (
    FRAGMENT_VERSION,
    FragmentCache,
    fragment_cache_path,
    fragment_fingerprint,
)
from hobbyjogging_report.links import ActivityLinks
from hobbyjogging_report.sessions import (
    SessionActivityInputs,
    SessionRenderContext,
)

from support import FakeSource, activity_factory

TODAY = date(2026, 12, 13)
run = activity_factory()


class FragmentCacheTests(unittest.TestCase):

    def test_get_put_and_prune(self):
        with tempfile.TemporaryDirectory() as tmp:
            with FragmentCache(Path(tmp) / "fragments.sqlite") as cache:
                cache.put("a", "fp-a", "<p>a</p>")
                cache.put("b", "fp-b", "<p>b</p>")

                self.assertEqual("<p>a</p>", cache.get("a", "fp-a"))
                self.assertIsNone(cache.get("a", "other"))
                self.assertEqual(2, cache.count())

                cache.prune(["a"])

                self.assertEqual(1, cache.count())
                self.assertIsNone(cache.get("b", "fp-b"))

    def test_a_version_bump_drops_everything(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "fragments.sqlite"

            with FragmentCache(path) as cache:
                cache.put("a", "fp", "<p>a</p>")

            with patch(
                "hobbyjogging_report.dashboard.cache.FRAGMENT_VERSION",
                FRAGMENT_VERSION + 1,
            ):
                with FragmentCache(path) as cache:
                    self.assertEqual(0, cache.count())
                    self.assertIsNone(cache.get("a", "fp"))

    def test_two_sources_get_different_cache_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            first = fragment_cache_path(
                None,
                cache_dir=tmp,
                cache_key="db-one",
            )
            second = fragment_cache_path(
                None,
                cache_dir=tmp,
                cache_key="db-two",
            )

            self.assertNotEqual(first, second)

    def test_timing_lists_the_fragment_cache(self):
        text = format_build_timing(
            {"pages": 1.0},
            {},
            {"hits": 3, "misses": 2, "fragments": 5, "size_bytes": 2048},
        )

        self.assertIn("3 hits, 2 misses, 5 fragments, 2 KiB", text)

    def test_timing_reports_a_disabled_cache(self):
        text = format_build_timing(
            {"pages": 1.0},
            {},
            {"disabled": 1},
        )

        self.assertIn("fragment cache: disabled", text)


class FragmentBuildTests(unittest.TestCase):

    def _source(self, *, name="Morning"):
        return FakeSource(
            [
                run(
                    id="a",
                    date=TODAY,
                    name=name,
                    distance_m=10000,
                    duration_s=3600,
                    pace_zone_times=[600, 600, 1200, 600],
                ),
                run(
                    id="b",
                    date=TODAY.replace(day=12),
                    name="Evening",
                    distance_m=8000,
                    duration_s=3000,
                ),
            ]
        )

    def test_a_no_change_build_reuses_every_fragment(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "site"
            first = {}
            build_dashboard(
                self._source(),
                out,
                today=TODAY,
                cache_dir=Path(tmp) / "cache",
                cache_key="test-db",
                cache_stats=first,
            )
            second = {}
            build_dashboard(
                self._source(),
                out,
                today=TODAY,
                cache_dir=Path(tmp) / "cache",
                cache_key="test-db",
                cache_stats=second,
            )

            self.assertEqual(0, first["hits"])
            self.assertEqual(2, first["misses"])
            self.assertEqual(2, second["hits"])
            self.assertEqual(0, second["misses"])
            self.assertGreater(second["size_bytes"], 0)

    def test_one_changed_activity_renders_one_fragment(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "site"
            cache = Path(tmp) / "cache"
            build_dashboard(
                self._source(),
                out,
                today=TODAY,
                cache_dir=cache,
                cache_key="test-db",
            )
            stats = {}
            build_dashboard(
                self._source(name="Changed"),
                out,
                today=TODAY,
                cache_dir=cache,
                cache_key="test-db",
                cache_stats=stats,
            )

            self.assertEqual(1, stats["hits"])
            self.assertEqual(1, stats["misses"])

    def test_no_cache_reads_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "site"
            cache = Path(tmp) / "cache"
            stats = {}
            build_dashboard(
                self._source(),
                out,
                today=TODAY,
                cache_dir=cache,
                cache_key="test-db",
                no_cache=True,
                cache_stats=stats,
            )

            self.assertEqual({"disabled": 1}, stats)
            self.assertFalse(cache.exists())

    def test_a_corrupt_cache_file_is_recreated(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "site"
            cache_dir = Path(tmp) / "cache"
            path = fragment_cache_path(
                None,
                cache_dir=cache_dir,
                cache_key="test-db",
            )
            path.parent.mkdir(parents=True)
            path.write_bytes(b"not a sqlite database")
            stats = {}
            build_dashboard(
                self._source(),
                out,
                today=TODAY,
                cache_dir=cache_dir,
                cache_key="test-db",
                cache_stats=stats,
            )

            self.assertEqual(0, stats["hits"])
            self.assertEqual(2, stats["misses"])
            with FragmentCache(path) as cache:
                self.assertEqual(2, cache.count())

    def test_rebuild_ignores_hits_but_rewrites_every_fragment(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "site"
            cache = Path(tmp) / "cache"
            build_dashboard(
                self._source(),
                out,
                today=TODAY,
                cache_dir=cache,
                cache_key="test-db",
            )
            stats = {}
            build_dashboard(
                self._source(),
                out,
                today=TODAY,
                cache_dir=cache,
                cache_key="test-db",
                rebuild=True,
                cache_stats=stats,
            )

            self.assertEqual(0, stats["hits"])
            self.assertEqual(2, stats["misses"])

    def test_demo_build_does_not_use_the_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "site"
            cache = Path(tmp) / "cache"
            stats = {}
            build_dashboard(
                self._source(),
                out,
                today=TODAY,
                cache_dir=cache,
                cache_key="test-db",
                demo_label="Synthetic",
                cache_stats=stats,
            )

            self.assertEqual({"disabled": 1}, stats)
            self.assertFalse(cache.exists())


class SessionPreloadTests(unittest.TestCase):

    def test_batched_days_match_the_per_day_lookups(self):
        source = FakeSource(
            wellness=[WellnessDay(date=TODAY, hrv=50.0)],
            events=[Event(id="e", date=TODAY, type="run")],
        )
        context = SessionRenderContext(
            baseline=lambda _day: None,
            open_review=[],
            devices={},
        )
        context.preload(source, TODAY - timedelta(days=1), TODAY)

        self.assertEqual(
            source.events(TODAY, TODAY),
            context.events_for(source, TODAY),
        )
        self.assertEqual([], context.events_for(source, TODAY - timedelta(days=1)))
        self.assertEqual(
            source.wellness(TODAY, TODAY)[0],
            context.wellness_for(source, TODAY),
        )
        self.assertIsNone(
            context.wellness_for(source, TODAY - timedelta(days=1))
        )


class FingerprintTests(unittest.TestCase):

    def _inputs(self):
        return SessionActivityInputs(
            activity=run(
                id="a",
                date=TODAY,
                name="Morning",
                distance_m=10000,
                duration_s=3600,
            ),
            intervals=[Interval(group_id="g", duration_s=600, distance_m=2000)],
            laps=[Lap(index=1, duration_s=600, distance_m=2000)],
            test_splits=[Lap(index=1, duration_s=300, distance_m=1000)],
            links=ActivityLinks(intervals="https://intervals.example/a"),
            resting_hr=50.0,
            resting_hr_estimated=False,
            planned_events=[Event(id="e", date=TODAY, type="run")],
            planned_hrefs={"e": "../event/e.html"},
            weather=ActivityWeather(temp_c=10.0),
            metrics=ActivityMetrics(cadence=80.0),
            device=Device(id="d", name="Watch"),
            wellness=WellnessDay(date=TODAY, hrv=50.0),
            review_items=[
                ReviewItem(id=1, category="field_conflict", activity_id="a")
            ],
            review_hrefs={1: "../../health.html"},
            social=[
                ActivitySocial(activity_id="a", source="strava", title="Morning")
            ],
            provenance=[
                FieldProvenance(
                    activity_id="a",
                    field="name",
                    source="strava",
                )
            ],
        )

    def test_each_rendered_input_changes_the_hash(self):
        inputs = self._inputs()
        baseline = fragment_fingerprint(inputs)
        mutations = [
            replace(
                inputs,
                activity=replace(inputs.activity, name="Changed"),
            ),
            replace(inputs, intervals=[]),
            replace(inputs, laps=[]),
            replace(inputs, test_splits=[]),
            replace(
                inputs,
                links=ActivityLinks(garmin="https://garmin.example/a"),
            ),
            replace(inputs, resting_hr=51.0),
            replace(inputs, resting_hr_estimated=True),
            replace(inputs, planned_events=[]),
            replace(inputs, planned_hrefs={}),
            replace(inputs, weather=ActivityWeather(temp_c=11.0)),
            replace(inputs, metrics=ActivityMetrics(cadence=81.0)),
            replace(inputs, device=None),
            replace(inputs, wellness=None),
            replace(inputs, review_items=[]),
            replace(inputs, review_hrefs={}),
            replace(inputs, social=[]),
            replace(inputs, provenance=[]),
        ]

        for mutation in mutations:
            self.assertNotEqual(
                baseline,
                fragment_fingerprint(mutation),
            )
