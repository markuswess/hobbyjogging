import json
import os
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

import fitdecode
from fitdecode.utils import compute_crc

from hobbyjogging_import.cli import build_parser
from hobbyjogging_import.config import default_fit_dir, resolve_fit_path
from hobbyjogging_import.fit import (
    FitDataProcessor,
    canonical_sport,
    fit_file_to_dict,
    format_duration,
    format_fit_file,
    format_pace,
    format_speed,
    parse_fit_file,
    read_fit_file_id,
    summarize_fit_messages,
)

UTC = timezone.utc
# A committed real Garmin file (2020-09-09, 11 laps, VO2max 62.98). It carries
# GPS and HR, so it is a deliberate, privacy-reviewed fixture, not local data.
SAMPLE_FIT = Path(__file__).resolve().parent / "fixtures" / "sample-run.fit"


def _sample_messages():
    start = datetime(2026, 11, 1, 9, 35, 8, tzinfo=UTC)
    finish = datetime(2026, 11, 1, 10, 18, 1, tzinfo=UTC)

    file_id = {
        "type": "activity",
        "manufacturer": "garmin",
        "garmin_product": "enduro",
        "serial_number": 3386253273,
        "time_created": datetime(2026, 11, 1, 9, 35, 7, tzinfo=UTC),
    }
    activity = {
        "timestamp": finish,
        "local_timestamp": datetime(2026, 11, 1, 11, 18, 1, tzinfo=UTC),
    }
    session = {
        "start_time": start,
        "sport": "running",
        "sub_sport": "generic",
        "sport_profile_name": "Run",
        "total_elapsed_time": 2562.121,
        "total_timer_time": 2562.121,
        "total_moving_time": 2500.0,
        "total_distance": 10166.61,
        "avg_heart_rate": 151,
        "max_heart_rate": 169,
        "total_ascent": 41,
        "total_calories": 628,
        "first_lap_index": 0,
        "num_laps": 1,
    }
    lap = {
        "start_time": start,
        "total_timer_time": 325.873,
        "total_distance": 1179.55,
        "avg_heart_rate": 123,
        "max_heart_rate": 132,
        "total_ascent": 2,
    }

    return file_id, activity, session, lap


class FitSummaryTests(unittest.TestCase):

    def test_maps_session_and_lap(self):
        file_id, activity, session, lap = _sample_messages()

        summary = summarize_fit_messages(
            Path("sample.fit"),
            file_id,
            activity,
            [session],
            [lap],
            record_count=10,
        )

        self.assertEqual("activity", summary.file_type)
        self.assertEqual("garmin", summary.manufacturer)
        self.assertEqual("enduro", summary.product)
        self.assertEqual("2026-11-01T09:35:07Z", summary.time_created)
        self.assertEqual(10, summary.record_count)
        self.assertEqual(1, len(summary.sessions))

        mapped = summary.sessions[0]

        self.assertEqual("2026-11-01T09:35:08Z", mapped.start_time_utc)
        self.assertEqual("2026-11-01T10:35:08+01:00", mapped.local_start)
        self.assertEqual(60, mapped.tz_offset_min)
        self.assertEqual("run", mapped.canonical_sport)
        self.assertEqual("Run", mapped.name)
        self.assertEqual(2562.121, mapped.duration_s)
        self.assertEqual(2500.0, mapped.moving_s)
        self.assertEqual(10166.61, mapped.distance_m)
        self.assertEqual(151, mapped.avg_hr)
        self.assertEqual(169, mapped.max_hr)
        self.assertEqual(41, mapped.ascent_m)
        self.assertEqual(628, mapped.calories)
        self.assertEqual(1, len(mapped.laps))

        lap_summary = mapped.laps[0]

        self.assertEqual(1, lap_summary.index)
        self.assertEqual(325.873, lap_summary.duration_s)
        self.assertEqual(1179.55, lap_summary.distance_m)
        self.assertEqual(123, lap_summary.avg_hr)
        self.assertEqual(132, lap_summary.max_hr)
        self.assertEqual(2, lap_summary.elevation_gain_m)

    def test_maps_session_average_metrics(self):
        file_id, activity, session, lap = _sample_messages()
        session.update(
            {
                "avg_running_cadence": 86,
                "avg_step_length": 1290.0,
                "avg_vertical_oscillation": 94.2,
                "avg_stance_time": 238.6,
                "avg_stance_time_percent": 34.57,
                "avg_stance_time_balance": 48.21,
                "avg_vertical_ratio": 7.36,
                "enhanced_avg_respiration_rate": 33.67,
                "avg_power": 250.0,
                "total_training_effect": 3.7,
            }
        )

        summary = summarize_fit_messages(
            Path("sample.fit"),
            file_id,
            activity,
            [session],
            [lap],
        )
        mapped = summary.sessions[0]

        self.assertEqual(172.0, mapped.cadence)
        self.assertEqual(1.29, mapped.stride_m)
        self.assertEqual(94.2, mapped.vertical_oscillation_mm)
        self.assertEqual(238.6, mapped.stance_time_ms)
        self.assertEqual(34.57, mapped.stance_time_pct)
        self.assertEqual(48.21, mapped.stance_balance_pct)
        self.assertEqual(7.36, mapped.vertical_ratio_pct)
        self.assertEqual(33.67, mapped.respiration_bpm)
        self.assertEqual(250.0, mapped.power_w)
        self.assertEqual(3.7, mapped.training_effect)

    def test_ride_cadence_is_not_doubled(self):
        file_id, activity, session, lap = _sample_messages()
        session.update(
            {
                "sport": "cycling",
                "avg_cadence": 86,
                "avg_step_length": 1290.0,
            }
        )

        summary = summarize_fit_messages(
            Path("sample.fit"),
            file_id,
            activity,
            [session],
            [lap],
        )
        mapped = summary.sessions[0]

        self.assertEqual(86.0, mapped.cadence)
        self.assertIsNone(mapped.stride_m)

    def test_maps_vo2max_to_single_session(self):
        file_id, activity, session, lap = _sample_messages()

        summary = summarize_fit_messages(
            Path("sample.fit"),
            file_id,
            activity,
            [session],
            [lap],
            vo2max_garmin=[65.283935546875],
        )

        self.assertAlmostEqual(
            65.283935546875,
            summary.sessions[0].vo2max_garmin,
        )

    def test_vo2max_values_follow_sessions_when_counts_match(self):
        start = datetime(2026, 11, 1, 9, 0, tzinfo=UTC)
        sessions = [
            {
                "start_time": start,
                "sport": "running",
                "first_lap_index": 0,
                "num_laps": 0,
            },
            {
                "start_time": datetime(2026, 11, 1, 10, 0, tzinfo=UTC),
                "sport": "cycling",
                "first_lap_index": 0,
                "num_laps": 0,
            },
        ]

        summary = summarize_fit_messages(
            Path("sample.fit"),
            {"type": "activity"},
            {},
            sessions,
            [],
            vo2max_garmin=[60.1, 61.2],
        )

        self.assertEqual(60.1, summary.sessions[0].vo2max_garmin)
        self.assertEqual(61.2, summary.sessions[1].vo2max_garmin)

    def test_file_level_vo2max_goes_to_last_session(self):
        start = datetime(2026, 11, 1, 9, 0, tzinfo=UTC)
        sessions = [
            {
                "start_time": start,
                "sport": "running",
                "first_lap_index": 0,
                "num_laps": 0,
            },
            {
                "start_time": datetime(2026, 11, 1, 10, 0, tzinfo=UTC),
                "sport": "cycling",
                "first_lap_index": 0,
                "num_laps": 0,
            },
        ]

        summary = summarize_fit_messages(
            Path("sample.fit"),
            {"type": "activity"},
            {},
            sessions,
            [],
            vo2max_garmin=[65.28],
        )

        self.assertIsNone(summary.sessions[0].vo2max_garmin)
        self.assertEqual(65.28, summary.sessions[1].vo2max_garmin)

    def test_slices_laps_for_multiple_sessions(self):
        start = datetime(2026, 11, 1, 9, 0, tzinfo=UTC)
        file_id = {"type": "activity"}
        sessions = [
            {
                "start_time": start,
                "sport": "running",
                "first_lap_index": 0,
                "num_laps": 1,
            },
            {
                "start_time": datetime(2026, 11, 1, 10, 0, tzinfo=UTC),
                "sport": "cycling",
                "first_lap_index": 1,
                "num_laps": 1,
            },
        ]
        laps = [
            {"start_time": start, "total_timer_time": 60},
            {
                "start_time": datetime(2026, 11, 1, 10, 0, tzinfo=UTC),
                "total_timer_time": 120,
            },
        ]

        summary = summarize_fit_messages(
            Path("sample.fit"),
            file_id,
            {},
            sessions,
            laps,
        )

        self.assertEqual(2, len(summary.sessions))
        self.assertEqual(1, len(summary.sessions[0].laps))
        self.assertEqual(1, len(summary.sessions[1].laps))
        self.assertEqual(2, summary.sessions[1].laps[0].index)
        self.assertEqual(120, summary.sessions[1].laps[0].duration_s)

    def test_non_activity_file_has_no_sessions(self):
        summary = summarize_fit_messages(
            Path("monitoring.fit"),
            {"type": "monitoring_b"},
            {},
            [],
            [],
        )

        self.assertEqual([], summary.sessions)
        self.assertIn(
            "No activity session found.",
            format_fit_file(summary),
        )

    def test_json_output_is_serializable(self):
        file_id, activity, session, lap = _sample_messages()
        summary = summarize_fit_messages(
            Path("sample.fit"),
            file_id,
            activity,
            [session],
            [lap],
            vo2max_garmin=[65.28],
        )

        payload = json.dumps(fit_file_to_dict(summary))
        self.assertIn('"canonical_sport": "run"', payload)
        self.assertIn('"vo2max_garmin": 65.28', payload)

    def test_formats_vo2max(self):
        file_id, activity, session, lap = _sample_messages()
        summary = summarize_fit_messages(
            Path("sample.fit"),
            file_id,
            activity,
            [session],
            [lap],
            vo2max_garmin=[65.283935546875],
        )

        self.assertIn(
            "VO2max: 65.28 mL/kg/min",
            format_fit_file(summary),
        )

    def test_formats_summary(self):
        file_id, activity, session, lap = _sample_messages()
        summary = summarize_fit_messages(
            Path("sample.fit"),
            file_id,
            activity,
            [session],
            [lap],
        )

        output = format_fit_file(summary)

        self.assertIn("Device: Garmin Enduro (serial 3386253273)", output)
        self.assertIn("Sport: running / generic -> run", output)
        self.assertIn("Pace: 4:12/km", output)
        self.assertIn("Laps: 1", output)


class FitFormattingTests(unittest.TestCase):

    def test_canonical_sport(self):
        self.assertEqual("run", canonical_sport("running", "generic"))
        self.assertEqual(
            "trail_run",
            canonical_sport("running", "trail"),
        )
        self.assertEqual("ride", canonical_sport("cycling", "road"))
        self.assertEqual("other", canonical_sport("other"))
        self.assertEqual(
            "gravel_ride",
            canonical_sport("cycling", "gravel_cycling"),
        )
        self.assertEqual("mtb_ride", canonical_sport("cycling", "mountain"))
        self.assertEqual(
            "treadmill_run",
            canonical_sport("running", "treadmill"),
        )
        self.assertEqual(
            "openwaterswim",
            canonical_sport("swimming", "open_water"),
        )

    def test_format_duration(self):
        self.assertEqual("0:00", format_duration(0))
        self.assertEqual("42:42", format_duration(2562.121))
        self.assertEqual("1:02:03", format_duration(3723))

    def test_format_pace(self):
        self.assertEqual("4:12/km", format_pace(2562.121, 10166.61))
        self.assertEqual("-", format_pace(0, 1000))
        self.assertEqual("-", format_pace(100, 0))

    def test_format_speed(self):
        self.assertEqual("14.3 km/h", format_speed(2562.121, 10166.61))
        self.assertEqual("-", format_speed(0, 1000))
        self.assertEqual("-", format_speed(100, 0))


class FitConfigTests(unittest.TestCase):

    def test_default_fit_dir(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(Path("data/fit"), default_fit_dir())

    def test_fit_dir_from_environment(self):
        with patch.dict(
            os.environ,
            {"HOBBYJOGGING_FIT_DIR": "~/fit-files"},
            clear=True,
        ):
            self.assertEqual(
                Path("~/fit-files").expanduser(),
                default_fit_dir(),
            )

    def test_resolves_filename_from_fit_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            sample = Path(tmp) / "sample.fit"
            sample.write_bytes(b"")

            with patch.dict(
                os.environ,
                {"HOBBYJOGGING_FIT_DIR": tmp},
                clear=True,
            ):
                self.assertEqual(sample, resolve_fit_path("sample.fit"))


class FitCliTests(unittest.TestCase):

    def test_inspect_argument(self):
        args = build_parser().parse_args(
            ["fit", "--inspect", "data/fit/sample.fit"]
        )

        self.assertEqual(Path("data/fit/sample.fit"), args.inspect)
        self.assertFalse(args.json)

    def test_import_arguments(self):
        args = build_parser().parse_args(
            [
                "fit",
                "--from",
                "2026-10-01",
                "--to",
                "2026-10-02",
                "--recursive",
                "--dry-run",
                "--limit",
                "5",
                "data/fit",
            ]
        )

        self.assertIsNone(args.inspect)
        self.assertFalse(args.json)
        self.assertTrue(args.recursive)
        self.assertTrue(args.dry_run)
        self.assertEqual(5, args.limit)
        self.assertEqual("2026-10-01", args.start.isoformat())
        self.assertEqual("2026-10-02", args.end.isoformat())
        self.assertEqual([Path("data/fit")], args.paths)

    def test_limit_zero_parses_and_is_checked_at_runtime(self):
        args = build_parser().parse_args(["fit", "--limit", "0", "data/fit"])

        self.assertEqual(0, args.limit)


class FitSampleTests(unittest.TestCase):

    def test_reads_real_sample_file_id(self):
        file_id = read_fit_file_id(SAMPLE_FIT)

        self.assertEqual("activity", file_id["type"])
        self.assertEqual("garmin", file_id["manufacturer"])

    def test_parses_real_vo2max_without_rounding(self):
        summary = parse_fit_file(SAMPLE_FIT)

        self.assertEqual(1, len(summary.sessions))
        self.assertAlmostEqual(
            62.98323059082031,
            summary.sessions[0].vo2max_garmin,
        )
        self.assertIn(
            "VO2max: 62.98 mL/kg/min",
            format_fit_file(summary),
        )

    def test_parses_real_sample(self):
        summary = parse_fit_file(SAMPLE_FIT)

        self.assertEqual("activity", summary.file_type)
        self.assertEqual(1, len(summary.sessions))

        session = summary.sessions[0]

        self.assertEqual("run", session.canonical_sport)
        self.assertEqual("2020-09-09T07:39:48Z", session.start_time_utc)
        self.assertEqual("2020-09-09T09:39:48+02:00", session.local_start)
        self.assertEqual(11, len(session.laps))
        self.assertEqual(125, session.avg_hr)
        self.assertAlmostEqual(48.185733, session.start_latitude, places=6)
        self.assertAlmostEqual(16.36302, session.start_longitude, places=5)
        self.assertEqual(10624.38, session.distance_m)


class HrArrayMessageTests(unittest.TestCase):
    """A Garmin ``hr`` message with an array-valued event_timestamp."""

    def test_the_hr_array_timestamp_parses(self):
        path = self._fit_file()

        summary = parse_fit_file(path)
        file_id = read_fit_file_id(path)

        self.assertEqual("activity", summary.file_type)
        self.assertEqual("garmin", summary.manufacturer)
        self.assertEqual("activity", file_id["type"])

    def test_the_fixture_really_carries_an_array_timestamp(self):
        path = self._fit_file()

        arrays = [
            field.value
            for frame in self._frames(path)
            if frame.frame_type == fitdecode.FIT_FRAME_DATA
            and frame.name == "hr"
            for field in frame.fields
            if field.name == "event_timestamp"
            and isinstance(field.value, tuple)
        ]

        self.assertEqual(1, len(arrays))
        self.assertEqual(8, len(arrays[0]))

    def _frames(self, path):
        with fitdecode.FitReader(
            str(path), processor=FitDataProcessor()
        ) as fit:
            return list(fit)

    def _fit_file(self) -> Path:
        target = tempfile.NamedTemporaryFile(suffix=".fit", delete=False)
        target.write(
            _fit_bytes(
                _file_id_frames(),
                _record_frames(),
                _hr_scalar_frames(),
                _hr_array_frames(),
            )
        )
        target.close()
        self.addCleanup(os.unlink, target.name)
        return Path(target.name)


def _crc(data: bytes) -> bytes:
    return compute_crc(data).to_bytes(2, "little")


def _fit_bytes(*frames: bytes) -> bytes:
    """Wrap decoded messages in a FIT header and CRC footer."""
    body = b"".join(frames)
    header = (
        bytes([14, 0x10])
        + (2132).to_bytes(2, "little")
        + len(body).to_bytes(4, "little")
        + b".FIT"
    )
    header += _crc(header)
    body = header + body
    return body + _crc(body)


def _definition(local: int, global_num: int, fields) -> bytes:
    out = bytes([0x40 | local, 0, 0]) + global_num.to_bytes(2, "little")
    out += bytes([len(fields)])
    for number, size, base_type in fields:
        out += bytes([number, size, base_type])
    return out


def _data(local: int, payload: bytes) -> bytes:
    return bytes([local]) + payload


def _file_id_frames() -> bytes:
    definition = _definition(
        0,
        0,
        [
            (0, 1, 0x00),
            (1, 2, 0x84),
            (2, 2, 0x84),
            (3, 4, 0x8C),
            (4, 4, 0x86),
        ],
    )
    payload = (
        bytes([4])
        + (1).to_bytes(2, "little")
        + (1).to_bytes(2, "little")
        + (12345).to_bytes(4, "little")
        + (1000000000).to_bytes(4, "little")
    )
    return definition + _data(0, payload)


def _record_frames() -> bytes:
    definition = _definition(3, 20, [(253, 4, 0x86)])
    return definition + _data(3, (1000000000).to_bytes(4, "little"))


def _hr_scalar_frames() -> bytes:
    definition = _definition(1, 132, [(9, 4, 0x86)])
    return definition + _data(1, (1000000000).to_bytes(4, "little"))


def _hr_array_frames() -> bytes:
    definition = _definition(
        1,
        132,
        [(10, 12, 0x0D), (9, 32, 0x86), (6, 8, 0x02)],
    )
    payload = (
        bytes(range(12))
        + b"".join((3208589 + i).to_bytes(4, "little") for i in range(8))
        + bytes([140] * 8)
    )
    return definition + _data(1, payload)


if __name__ == "__main__":
    unittest.main()
