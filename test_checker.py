"""Tests for MindCheck."""

import json
import subprocess
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from checker import (  # noqa: E402
    COPING_TOOLS,
    DEMO_CHECKINS,
    DEMO_PEER_NOTES,
    DEMO_REJECTIONS,
    DISCLAIMER,
    PEER_TAGS,
    STAGES,
    CheckIn,
    Rejection,
    checkin_streak,
    checkin_trend,
    coping_tools_for_band,
    coping_tools_for_score,
    demo_checkin_today,
    peer_board,
    reframe_rejection,
    rejection_summary,
    score_checkin,
    validate_scale,
    wellbeing_band,
    wellbeing_score,
)

HERE = Path(__file__).parent.parent


def _checkin(day, mood, energy, stress, note=""):
    return CheckIn(date(2026, 12, day), mood, energy, stress, note=note)


class TestScaleValidation(unittest.TestCase):
    def test_valid_scales_accepted(self):
        for value in (1, 2, 3, 4, 5, "3", " 5 "):
            self.assertEqual(validate_scale(value, "mood"), int(value))

    def test_out_of_range_raises(self):
        for bad in (0, 6, -1, 10):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    validate_scale(bad, "mood")

    def test_non_numeric_raises(self):
        for bad in ("", "high", "3.5", None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    validate_scale(bad, "energy")

    def test_checkin_rejects_bad_scale(self):
        with self.assertRaises(ValueError):
            CheckIn(date(2026, 12, 28), 0, 3, 3)
        with self.assertRaises(ValueError):
            CheckIn(date(2026, 12, 28), 3, 3, 6)


class TestWellbeingScore(unittest.TestCase):
    def test_perfect_day_scores_100(self):
        self.assertEqual(
            wellbeing_score(CheckIn(date(2026, 12, 28), 5, 5, 1)), 100)

    def test_hardest_day_scores_20_not_zero(self):
        self.assertEqual(
            wellbeing_score(CheckIn(date(2026, 12, 28), 1, 1, 5)), 20)

    def test_stress_is_flipped(self):
        # Same mood and energy, lower stress scores higher.
        low_stress = wellbeing_score(
            CheckIn(date(2026, 12, 28), 3, 3, 1))
        high_stress = wellbeing_score(
            CheckIn(date(2026, 12, 28), 3, 3, 5))
        self.assertGreater(low_stress, high_stress)
        self.assertEqual(low_stress, 73)
        self.assertEqual(high_stress, 47)

    def test_middling_day(self):
        # Mood 3, energy 3, stress 4 -> calm 2 -> (3+3+2)/15*100 = 53.
        self.assertEqual(
            wellbeing_score(CheckIn(date(2026, 12, 28), 3, 3, 4)), 53)

    def test_demo_checkin_today_scores_53(self):
        self.assertEqual(wellbeing_score(demo_checkin_today()), 53)


class TestBands(unittest.TestCase):
    def test_band_boundaries(self):
        self.assertEqual(wellbeing_band(100)[0], "IN A GOOD PLACE")
        self.assertEqual(wellbeing_band(80)[0], "IN A GOOD PLACE")
        self.assertEqual(wellbeing_band(79)[0], "DOING OKAY")
        self.assertEqual(wellbeing_band(60)[0], "DOING OKAY")
        self.assertEqual(wellbeing_band(59)[0], "HOLDING ON")
        self.assertEqual(wellbeing_band(40)[0], "HOLDING ON")
        self.assertEqual(wellbeing_band(39)[0], "RUNNING ON EMPTY")
        self.assertEqual(wellbeing_band(20)[0], "RUNNING ON EMPTY")

    def test_every_band_has_a_non_empty_reading(self):
        for score in (20, 40, 60, 80, 100):
            band, reading = wellbeing_band(score)
            self.assertTrue(reading)
            self.assertIn(band, COPING_TOOLS)

    def test_low_band_reading_mentions_professional(self):
        _band, reading = wellbeing_band(25)
        self.assertIn("professional", reading)


class TestScoreCheckin(unittest.TestCase):
    def test_result_explains_the_maths(self):
        result = score_checkin(CheckIn(date(2026, 12, 28), 3, 3, 4))
        self.assertEqual(result.score, 53)
        self.assertEqual(result.band, "HOLDING ON")
        self.assertIn("(3 + 3 + 2) / 15 x 100", result.explanation)
        self.assertIn("53/100", result.explanation)
        self.assertTrue(result.reading)
        self.assertEqual(len(result.tools), 3)

    def test_good_day_gets_good_place_tools(self):
        result = score_checkin(CheckIn(date(2026, 12, 28), 5, 5, 1))
        self.assertEqual(result.band, "IN A GOOD PLACE")
        names = [t["name"] for t in result.tools]
        self.assertIn("Bank a small win", names)

    def test_hard_day_gets_rest_and_grounding_tools(self):
        result = score_checkin(CheckIn(date(2026, 12, 28), 1, 1, 5))
        self.assertEqual(result.band, "RUNNING ON EMPTY")
        names = [t["name"] for t in result.tools]
        self.assertIn("Rest first — no applications today", names)
        self.assertIn("Grounding: 5-4-3-2-1", names)


class TestCopingTools(unittest.TestCase):
    def test_every_band_has_three_tools(self):
        for band, tools in COPING_TOOLS.items():
            with self.subTest(band=band):
                self.assertEqual(len(tools), 3)

    def test_every_tool_has_steps_or_prompts(self):
        for band, tools in COPING_TOOLS.items():
            for tool in tools:
                with self.subTest(band=band, tool=tool["name"]):
                    self.assertIn(tool["kind"],
                                  ("breathing exercise",
                                   "reframing prompt",
                                   "small-win action"))
                    self.assertTrue(tool.get("steps")
                                    or tool.get("prompts"))

    def test_every_band_has_a_breathing_tool_except_good_place(self):
        # The lowest three bands all include a breathing exercise;
        # the top band is about banking wins, not calming down.
        for band in ("DOING OKAY", "HOLDING ON", "RUNNING ON EMPTY"):
            kinds = [t["kind"] for t in coping_tools_for_band(band)]
            self.assertIn("breathing exercise", kinds)

    def test_tools_for_score_matches_band(self):
        for score, band in ((90, "IN A GOOD PLACE"), (70, "DOING OKAY"),
                            (50, "HOLDING ON"), (30, "RUNNING ON EMPTY")):
            tools = coping_tools_for_score(score)
            self.assertEqual(tools, COPING_TOOLS[band])

    def test_score_out_of_range_raises(self):
        for bad in (19, 101, 0):
            with self.assertRaises(ValueError):
                coping_tools_for_score(bad)

    def test_unknown_band_raises(self):
        with self.assertRaises(ValueError):
            coping_tools_for_band("FEELING GREAT")


class TestTrend(unittest.TestCase):
    def test_demo_week_is_improving(self):
        trend = checkin_trend(DEMO_CHECKINS)
        self.assertEqual(trend.direction, "IMPROVING")
        self.assertEqual(trend.checkins_used, 7)
        self.assertEqual(trend.earlier_average, 42.3)
        self.assertEqual(trend.later_average, 70.0)
        self.assertEqual(trend.change, 27.7)

    def test_declining_trend(self):
        checkins = [
            _checkin(22, 5, 5, 1),
            _checkin(23, 5, 4, 2),
            _checkin(24, 2, 2, 5),
            _checkin(25, 1, 1, 5),
        ]
        trend = checkin_trend(checkins)
        self.assertEqual(trend.direction, "DECLINING")

    def test_stable_trend_within_threshold(self):
        checkins = [
            _checkin(22, 3, 3, 3),
            _checkin(23, 3, 3, 3),
            _checkin(24, 3, 3, 4),
            _checkin(25, 3, 3, 3),
        ]
        trend = checkin_trend(checkins)
        self.assertEqual(trend.direction, "STABLE")

    def test_one_checkin_is_not_enough_data(self):
        trend = checkin_trend([_checkin(22, 3, 3, 3)])
        self.assertEqual(trend.direction, "NOT ENOUGH DATA")
        self.assertIsNone(trend.change)

    def test_no_checkins_is_not_enough_data(self):
        trend = checkin_trend([])
        self.assertEqual(trend.direction, "NOT ENOUGH DATA")
        self.assertEqual(trend.checkins_used, 0)

    def test_trend_uses_last_n_only(self):
        checkins = ([_checkin(d, 1, 1, 5) for d in (20, 21)]
                    + [_checkin(d, 5, 5, 1) for d in (22, 23, 24, 25)])
        trend = checkin_trend(checkins, n=4)
        self.assertEqual(trend.checkins_used, 4)
        self.assertEqual(trend.direction, "STABLE")

    def test_n_below_two_raises(self):
        with self.assertRaises(ValueError):
            checkin_trend(DEMO_CHECKINS, n=1)


class TestStreak(unittest.TestCase):
    def test_demo_week_is_a_seven_day_streak(self):
        streak = checkin_streak(DEMO_CHECKINS)
        self.assertEqual(streak.total_checkins, 7)
        self.assertEqual(streak.current_streak, 7)
        self.assertEqual(streak.longest_streak, 7)

    def test_gap_breaks_the_current_streak(self):
        checkins = [_checkin(22, 3, 3, 3), _checkin(23, 3, 3, 3),
                    _checkin(25, 3, 3, 3)]
        streak = checkin_streak(checkins)
        self.assertEqual(streak.current_streak, 1)
        self.assertEqual(streak.longest_streak, 2)

    def test_empty_list_has_zero_streak(self):
        streak = checkin_streak([])
        self.assertEqual(streak.current_streak, 0)
        self.assertEqual(streak.longest_streak, 0)

    def test_same_day_twice_counts_once(self):
        checkins = [
            CheckIn(date(2026, 12, 22), 3, 3, 3),
            CheckIn(date(2026, 12, 22), 4, 4, 2),
            CheckIn(date(2026, 12, 23), 3, 3, 3),
        ]
        streak = checkin_streak(checkins)
        self.assertEqual(streak.current_streak, 2)
        self.assertEqual(streak.total_checkins, 3)


class TestPeerBoard(unittest.TestCase):
    def test_demo_board_has_eight_notes(self):
        self.assertEqual(len(DEMO_PEER_NOTES), 8)

    def test_every_demo_note_is_labelled_demo(self):
        for note in DEMO_PEER_NOTES:
            with self.subTest(author=note.author):
                self.assertIn("(DEMO)", note.author)
                self.assertTrue(note.text)
                self.assertTrue(note.tag)

    def test_board_returns_all_notes_by_default(self):
        self.assertEqual(len(peer_board()), 8)

    def test_board_filters_by_tag(self):
        notes = peer_board("rejection")
        self.assertEqual(len(notes), 2)
        self.assertTrue(all(n.tag == "rejection" for n in notes))
        self.assertEqual(len(peer_board("interview")), 2)
        self.assertEqual(len(peer_board("rest")), 1)

    def test_unknown_tag_returns_empty(self):
        self.assertEqual(peer_board("nonexistent"), [])

    def test_peer_tags_cover_the_board(self):
        self.assertEqual(PEER_TAGS,
                         ["encouragement", "interview", "rejection",
                          "rest", "small win", "streak"])


class TestRejections(unittest.TestCase):
    def test_demo_log_summary(self):
        summary = rejection_summary(DEMO_REJECTIONS)
        self.assertEqual(summary.applications, 6)
        self.assertEqual(summary.interviews, 3)
        self.assertEqual(summary.rejections, 4)
        self.assertEqual(summary.no_replies, 2)
        self.assertEqual(summary.response_rate, 50.0)
        self.assertEqual(summary.rejection_rate, 66.7)
        self.assertEqual(summary.furthest_stage, "final round")

    def test_response_rate_is_interviews_over_applications(self):
        entries = [
            Rejection("A (DEMO)", "Role", date(2026, 12, 20),
                      "interview", "rejected"),
            Rejection("B (DEMO)", "Role", date(2026, 12, 21),
                      "application", "no reply"),
            Rejection("C (DEMO)", "Role", date(2026, 12, 22),
                      "application", "no reply"),
            Rejection("D (DEMO)", "Role", date(2026, 12, 23),
                      "application", "no reply"),
        ]
        summary = rejection_summary(entries)
        self.assertEqual(summary.response_rate, 25.0)

    def test_empty_log_has_zero_rates(self):
        summary = rejection_summary([])
        self.assertEqual(summary.applications, 0)
        self.assertEqual(summary.response_rate, 0.0)
        self.assertIsNone(summary.furthest_stage)
        self.assertIn("No rejections logged yet", summary.reframe)

    def test_no_interviews_reframe_points_at_cv(self):
        entries = [Rejection("A (DEMO)", "Role", date(2026, 12, 20),
                             "application", "no reply")]
        summary = rejection_summary(entries)
        self.assertIn("CV", summary.reframe)

    def test_interview_rejection_reframe_says_cv_worked(self):
        entry = Rejection("A (DEMO)", "Role", date(2026, 12, 20),
                          "interview", "rejected")
        self.assertIn("CV and the early rounds worked",
                      reframe_rejection(entry))

    def test_final_round_is_furthest_stage(self):
        entries = [
            Rejection("A (DEMO)", "Role", date(2026, 12, 20),
                      "interview", "rejected"),
            Rejection("B (DEMO)", "Role", date(2026, 12, 21),
                      "final round", "rejected"),
        ]
        summary = rejection_summary(entries)
        self.assertEqual(summary.furthest_stage, "final round")

    def test_invalid_stage_raises(self):
        with self.assertRaises(ValueError):
            Rejection("A (DEMO)", "Role", date(2026, 12, 20),
                      "phone call", "rejected")

    def test_invalid_outcome_raises(self):
        with self.assertRaises(ValueError):
            Rejection("A (DEMO)", "Role", date(2026, 12, 20),
                      "interview", "ghosted")

    def test_every_demo_rejection_is_labelled_demo(self):
        for entry in DEMO_REJECTIONS:
            with self.subTest(employer=entry.employer):
                self.assertIn("(DEMO)", entry.employer)
                self.assertIn(entry.stage, STAGES)


class TestDisclaimer(unittest.TestCase):
    def test_disclaimer_says_not_medical_advice(self):
        self.assertIn("not medical advice", DISCLAIMER)
        self.assertIn("not a substitute for", DISCLAIMER)
        self.assertIn("helpline", DISCLAIMER)


class TestDemoCheckins(unittest.TestCase):
    def test_demo_week_has_seven_checkins(self):
        self.assertEqual(len(DEMO_CHECKINS), 7)

    def test_demo_week_scores_span_bands(self):
        scores = [wellbeing_score(c) for c in DEMO_CHECKINS]
        self.assertEqual(scores, [33, 47, 47, 60, 67, 80, 73])
        bands = {wellbeing_band(s)[0] for s in scores}
        self.assertEqual(bands, {"RUNNING ON EMPTY", "HOLDING ON",
                                 "DOING OKAY", "IN A GOOD PLACE"})

    def test_demo_checkins_are_consecutive_days(self):
        days = [c.day for c in DEMO_CHECKINS]
        self.assertEqual(days, sorted(days))
        for earlier, later in zip(days, days[1:]):
            self.assertEqual((later - earlier).days, 1)


class TestCliSmoke(unittest.TestCase):
    def test_cli_example_runs(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"), "--example"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("Wellbeing score: 53/100 — HOLDING ON",
                      result.stdout)
        self.assertIn("IMPROVING", result.stdout)
        self.assertIn("7 day(s) in a row", result.stdout)
        self.assertIn("Peer-support board (DEMO", result.stdout)
        self.assertIn("Response rate: 50.0%", result.stdout)
        self.assertIn("DEMO data", result.stdout)
        self.assertIn("not medical advice", result.stdout)

    def test_cli_example_json_runs(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"), "--example", "--json"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        data = json.loads(result.stdout)
        self.assertTrue(data["demo"])
        self.assertEqual(data["checkin"]["score"], 53)
        self.assertEqual(data["checkin"]["band"], "HOLDING ON")
        self.assertEqual(data["trend"]["direction"], "IMPROVING")
        self.assertEqual(data["streak"]["current_streak"], 7)
        self.assertEqual(len(data["peer_notes"]), 8)
        self.assertEqual(data["rejection_summary"]["response_rate"], 50.0)
        self.assertIn("not medical advice", data["disclaimer"])

    def test_cli_direct_flags_run(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"),
             "--mood", "5", "--energy", "5", "--stress", "1"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("Wellbeing score: 100/100 — IN A GOOD PLACE",
                      result.stdout)

    def test_cli_board_flag_runs(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"), "--board"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("Adaeze (DEMO)", result.stdout)

    def test_cli_board_tag_filter_runs(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"),
             "--board", "--tag", "rest"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("Yusuf (DEMO)", result.stdout)
        self.assertNotIn("Adaeze (DEMO)", result.stdout)

    def test_cli_rejections_flag_runs(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"), "--rejections"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("Response rate: 50.0%", result.stdout)
        self.assertIn("Golden Gate Retail (DEMO)", result.stdout)

    def test_cli_invalid_scale_fails(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"),
             "--mood", "9", "--energy", "3", "--stress", "3"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertNotEqual(result.returncode, 0)

    def test_cli_missing_scale_fails(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"), "--mood", "3"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
