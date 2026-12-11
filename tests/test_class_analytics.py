# TypeTrack - CS-27
# Developer: Codex, for Jesse
# Activity: Classroom authorization, benchmark ranking and statistics tests

from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

from sqlalchemy import event

from extensions import db
from models import User, ClassMembership, PracticeText
from services.class_analytics_service import PopulationStatistics
from tests.analytics_helpers import AnalyticsTestCase


class TestClassAnalyticsSecurity(AnalyticsTestCase):
    resources = ("leaderboard", "statistics", "attempts", "report.csv")

    def test_anonymous_all_resources(self):
        for resource in self.resources:
            self.assert_api_error(self.url(resource), 401)

    def test_student_owner_only_resources_denied(self):
        self.login()
        for resource in self.resources[1:]:
            self.assert_api_error(self.url(resource), 403)

    def test_unenrolled_student_cannot_view_leaderboard(self):
        self.login("other")
        self.assert_api_error(self.url("leaderboard"), 404, code="class_not_found")

    def test_other_instructor_cannot_access_class(self):
        self.login("owner2")
        for resource in self.resources:
            self.assert_api_error(self.url(resource), 404, code="class_not_found")

    def test_inactive_owner_all_resources(self):
        self.login("instructor")
        with self.app.app_context():
            db.session.get(User, self.instructor_id).is_active = False
            db.session.commit()
        for resource in self.resources:
            self.assert_api_error(self.url(resource), 401)

    def test_inactive_member_leaderboard(self):
        self.login()
        with self.app.app_context():
            db.session.get(User, self.student_id).is_active = False
            db.session.commit()
        self.assert_api_error(self.url("leaderboard"), 401)

    def test_missing_and_overflow_class_ids(self):
        self.login("instructor")
        for resource in self.resources:
            self.assert_api_error(self.url(resource, 2147483647), 404)
            for identifier in (2147483648, 9223372036854775808):
                self.assert_api_error(self.url(resource, identifier), 400,
                                      code="invalid_id")

    def test_invalid_and_duplicate_class_filters(self):
        self.login("instructor")
        for resource in self.resources:
            for query in ({"difficulty": ""}, {"difficulty": "expert"},
                          {"difficulty": "BEGINNER"}):
                self.assert_api_error(self.url(resource), 400, query,
                                      "invalid_difficulty")
            self.assert_api_error(self.url(resource), 400,
                                  [("difficulty", "beginner")] * 2,
                                  "invalid_query")

    def test_unknown_parameters_by_resource(self):
        self.login("instructor")
        for resource in self.resources:
            keys = ["unknown", "class_id", "mode", "from", "to"]
            if resource in ("leaderboard", "statistics"):
                keys += ["student_id", "page", "per_page"]
            if resource == "report.csv":
                keys += ["page", "per_page"]
            for key in keys:
                self.assert_api_error(self.url(resource), 400, {key: "1"},
                                      "invalid_query")

    def test_all_resources_are_read_only(self):
        self.result(mode="ranked", rank_eligible=True)
        self.result(status="started")
        self.login("instructor")
        with self.app.app_context():
            before = self.snapshot()
            statements = []

            def record(conn, cursor, statement, params, context, many):
                statements.append(statement.lstrip().upper())

            event.listen(db.engine, "before_cursor_execute", record)
            try:
                with patch.object(db.session, "commit",
                                  side_effect=AssertionError("Unexpected commit")):
                    for resource in self.resources:
                        response = self.client.get(self.url(resource), buffered=True)
                        self.assertEqual(response.status_code, 200)
                        response.close()
            finally:
                event.remove(db.engine, "before_cursor_execute", record)
            self.assertTrue(statements)
            self.assertTrue(all(s.startswith("SELECT") for s in statements))
            self.assertEqual(self.snapshot(), before)


class TestClassLeaderboard(AnalyticsTestCase):
    def ranked(self, **kwargs):
        return self.result(mode="ranked", rank_eligible=True, **kwargs)

    def test_empty_leaderboard_and_benchmark_metadata(self):
        self.login()
        result = self.get_json("leaderboard")
        self.assertEqual(result["leaderboard"], [])
        self.assertEqual(result["benchmark"], {
            "benchmark_key": "cs27-beginner", "benchmark_revision": 1,
            "difficulty": "beginner", "scoring_version": "v1",
            "duration_seconds": 60
        })

    def test_owner_and_enrolled_student_can_view(self):
        self.ranked()
        self.login()
        member = self.get_json("leaderboard")
        self.login("instructor")
        self.assertEqual(member, self.get_json("leaderboard"))

    def test_best_attempt_per_student(self):
        self.ranked(wpm="20", accuracy="99")
        self.ranked(wpm="60", accuracy="90", is_demo=True)
        self.ranked(wpm="60", accuracy="95", is_demo=True)
        self.ranked(wpm="50", accuracy="100", student_id=self.other_id)
        self.login()
        rows = self.get_json("leaderboard")["leaderboard"]
        self.assertEqual([r["student_id"] for r in rows],
                         [self.student_id, self.other_id])
        self.assertEqual([r["rank"] for r in rows], [1, 2])
        self.assertEqual(rows[0]["wpm"], 60.0)
        self.assertEqual(rows[0]["accuracy"], 95.0)
        self.assertIs(rows[0]["is_demo"], True)
        self.assertEqual(set(rows[0]), {
            "rank", "student_id", "full_name", "wpm", "accuracy", "is_demo"
        })

    def test_completion_time_then_id_break_ties(self):
        self.ranked(wpm="50", student_id=self.other_id,
                    completed_at=self.day + timedelta(seconds=1))
        self.ranked(wpm="50")
        self.login()
        self.assertEqual(self.get_json("leaderboard")["leaderboard"][0]
                         ["student_id"], self.student_id)

    def test_identical_timestamp_ties_use_earliest_id(self):
        self.ranked(wpm="50", student_id=self.other_id)
        self.ranked(wpm="50")
        self.login()
        self.assertEqual([r["student_id"] for r in
                          self.get_json("leaderboard")["leaderboard"]],
                         [self.other_id, self.student_id])

    def test_ineligible_and_unfinished_results_excluded(self):
        self.ranked(wpm="20")
        self.result(mode="ranked", rank_eligible=False, wpm="999")
        self.result(mode="ranked", accuracy="89", wpm="999")
        self.result(mode="practice", wpm="999")
        for status in ("started", "cancelled", "expired"):
            self.result(mode="ranked", status=status)
        self.login()
        rows = self.get_json("leaderboard")["leaderboard"]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["wpm"], 20)

    def test_class_benchmark_revision_and_version_separation(self):
        self.ranked(wpm="20")
        self.ranked(wpm="999", class_id=self.other_class_id)
        self.ranked(wpm="999", benchmark_key_snapshot="different-key")
        self.ranked(wpm="999", benchmark_revision_snapshot=2)
        self.ranked(wpm="999", scoring_version="v2")
        self.ranked(wpm="999", difficulty="advanced")
        self.login()
        rows = self.get_json("leaderboard")["leaderboard"]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["wpm"], 20)
        advanced = self.get_json("leaderboard", {"difficulty": "advanced"})
        self.assertEqual(advanced["leaderboard"][0]["wpm"], 999)
        self.assertEqual(advanced["benchmark"]["benchmark_key"], "cs27-advanced")

    def test_new_active_revision_does_not_mix_old_results(self):
        self.ranked(wpm="100")
        self.ranked(wpm="20", benchmark_revision_snapshot=2)
        with self.app.app_context():
            db.session.get(PracticeText, self.benchmarks["beginner"]).is_active = False
            db.session.add(PracticeText(
                created_by=self.instructor_id, title="Revised benchmark",
                content="A revised fixed benchmark passage.",
                difficulty="beginner", benchmark_key="cs27-beginner",
                benchmark_revision=2
            ))
            db.session.commit()
        self.login()
        result = self.get_json("leaderboard")
        self.assertEqual(result["benchmark"]["benchmark_revision"], 2)
        self.assertEqual(result["leaderboard"][0]["wpm"], 20)

    def test_missing_active_benchmark(self):
        with self.app.app_context():
            db.session.get(PracticeText, self.benchmarks["beginner"]).is_active = False
            db.session.commit()
        self.login()
        self.assert_api_error(self.url("leaderboard"), 404,
                              code="benchmark_not_found")

    def test_ambiguous_active_benchmark(self):
        with self.app.app_context():
            db.session.add(PracticeText(
                created_by=self.instructor_id, title="Conflicting benchmark",
                content="Another active benchmark passage.", difficulty="beginner",
                benchmark_key="cs27-beginner", benchmark_revision=2
            ))
            db.session.commit()
        self.login()
        self.assert_api_error(self.url("leaderboard"), 409,
                              code="benchmark_ambiguous")

    def test_demo_user_marker_and_earned_history_preserved(self):
        self.ranked(student_id=self.other_id)
        with self.app.app_context():
            db.session.get(User, self.other_id).is_demo = True
            db.session.commit()
        self.login()
        row = self.get_json("leaderboard")["leaderboard"][0]
        self.assertEqual(row["student_id"], self.other_id)
        self.assertTrue(row["is_demo"])


class TestClassStatistics(AnalyticsTestCase):
    def test_empty_class_retains_enrolled_students(self):
        self.enroll_other()
        self.login("instructor")
        result = self.get_json("statistics")
        self.assertEqual(result["summary"], {
            "student_count": 2, "attempt_count": 0, "mean_wpm": None,
            "mean_accuracy": None, "wpm_variance": None, "accuracy_variance": None
        })
        self.assertEqual(len(result["students"]), 2)
        self.assertTrue(all(r["attempt_count"] == 0 and r["mean_wpm"] is None
                            for r in result["students"]))

    def test_single_observation_zero_variance(self):
        self.result(wpm="40", accuracy="90")
        self.login("instructor")
        summary = self.get_json("statistics")["summary"]
        self.assertEqual(summary["attempt_count"], 1)
        self.assertEqual(summary["mean_wpm"], 40)
        self.assertEqual(summary["mean_accuracy"], 90)
        self.assertEqual(summary["wpm_variance"], 0)
        self.assertEqual(summary["accuracy_variance"], 0)

    def test_weighted_means_and_population_variance(self):
        self.result(wpm="10", accuracy="70")
        self.result(wpm="20", accuracy="80")
        self.result(wpm="60", accuracy="100", student_id=self.other_id)
        self.login("instructor")
        result = self.get_json("statistics")
        summary = result["summary"]
        self.assertEqual(summary["attempt_count"], 3)
        self.assertEqual(summary["mean_wpm"], 30)
        self.assertAlmostEqual(summary["mean_accuracy"], 250 / 3)
        self.assertAlmostEqual(summary["wpm_variance"], 1400 / 3)
        self.assertAlmostEqual(summary["accuracy_variance"], 1400 / 9)
        students = {r["student_id"]: r for r in result["students"]}
        self.assertEqual(students[self.student_id]["mean_wpm"], 15)
        self.assertEqual(students[self.student_id]["attempt_count"], 2)
        self.assertEqual(students[self.other_id]["mean_wpm"], 60)

    def test_difficulty_and_class_scoping(self):
        self.result(wpm="20", difficulty="advanced", is_demo=True)
        self.result(wpm="100", difficulty="beginner")
        self.result(wpm="999", difficulty="advanced", class_id=self.other_class_id)
        self.result(wpm="999", difficulty="advanced", class_id=None)
        self.result(status="started", difficulty="advanced")
        self.login("instructor")
        result = self.get_json("statistics", {"difficulty": "advanced"})
        self.assertEqual(result["summary"]["attempt_count"], 1)
        self.assertEqual(result["summary"]["mean_wpm"], 20)
        self.assertTrue(result["students"][0]["is_demo"])

    def test_current_membership_and_historical_contributors(self):
        self.result(wpm="20")
        with self.app.app_context():
            db.session.execute(db.delete(ClassMembership).where(
                ClassMembership.student_id == self.student_id
            ))
            db.session.commit()
        self.login("instructor")
        result = self.get_json("statistics")
        self.assertEqual(result["summary"]["student_count"], 0)
        self.assertEqual(result["summary"]["attempt_count"], 1)
        self.assertEqual(result["students"][0]["student_id"], self.student_id)

    def test_population_variance_stable_for_close_large_values(self):
        values = (Decimal("999999.9997"), Decimal("999999.9998"),
                  Decimal("999999.9999"))
        stats = PopulationStatistics()
        for value in values:
            stats.add(value, Decimal("99.9999"))
        self.assertAlmostEqual(stats.mean(0), 999999.9998)
        self.assertAlmostEqual(stats.variance(0), 2e-8 / 3, places=18)
        self.assertEqual(stats.variance(1), 0)

    def test_zero_results_are_observations(self):
        self.result(wpm="0", accuracy="0")
        self.login("instructor")
        summary = self.get_json("statistics")["summary"]
        self.assertEqual(summary["attempt_count"], 1)
        self.assertEqual(summary["mean_wpm"], 0)
        self.assertEqual(summary["mean_accuracy"], 0)

    def test_both_modes_and_inactive_historical_users(self):
        self.result(wpm="20", mode="practice")
        self.result(wpm="60", mode="ranked")
        with self.app.app_context():
            db.session.get(User, self.student_id).is_active = False
            db.session.commit()
        self.login("instructor")
        summary = self.get_json("statistics")["summary"]
        self.assertEqual(summary["attempt_count"], 2)
        self.assertEqual(summary["mean_wpm"], 40)
