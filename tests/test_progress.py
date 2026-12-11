# TypeTrack - CS-27
# Student progress API tests
# ELEC4 Python Case Study Project

import os
import unittest

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import patch

from sqlalchemy import event
from sqlalchemy.exc import SQLAlchemyError

from app import create_app
from exceptions import ApiError
from extensions import db
from models import User, Classroom, PracticeText, TypingAttempt
from services.analytics_service import get_student_progress


class TestStudentProgress(unittest.TestCase):
    """Exercise progress using isolated stored-result fixtures."""

    @classmethod
    def setUpClass(cls):
        cls.password = "ProgressTestPassword123!"
        user = User()
        user.set_password(cls.password)
        cls.password_hash = user.password_hash

    def setUp(self):
        # Do not load private configuration or connect to an existing database.
        with patch.dict(os.environ, {
            "APP_ENV": "development",
            "DATABASE_URL": "sqlite:///:memory:"
        }), patch("app.load_dotenv"):
            self.app = create_app({
                "TESTING": True,
                "SECRET_KEY": "test-only-secret",
                "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
                "WTF_CSRF_ENABLED": True
            })

        self.client = self.app.test_client()
        self.day = datetime(2026, 12, 5, tzinfo=timezone.utc)

        with self.app.app_context():
            db.create_all()

            student = self.create_user("student", "Student")
            other = self.create_user("other", "Other Student")
            instructor = self.create_user("instructor", "Instructor")
            db.session.flush()

            classroom = Classroom(
                instructor_id=instructor.id,
                class_name="Progress Test Class",
                section="TEST"
            )
            passage = PracticeText(
                created_by=instructor.id,
                title="Progress Test Passage",
                content="Practice typing with a steady rhythm.",
                difficulty="beginner"
            )
            db.session.add_all([classroom, passage])
            db.session.commit()

            self.student_id = student.id
            self.other_id = other.id
            self.instructor_id = instructor.id
            self.class_id = classroom.id
            self.text_id = passage.id

    def tearDown(self):
        with self.app.app_context():
            try:
                db.session.remove()
                db.drop_all()
            finally:
                db.session.remove()
                db.engine.dispose()

    def create_user(self, account, name):
        user = User(
            full_name=name,
            email=f"{account}@example.com",
            password_hash=self.password_hash,
            role="instructor" if account == "instructor" else "student"
        )
        db.session.add(user)
        return user

    def login(self, account="student"):
        csrf = self.client.get("/api/auth/csrf").get_json()["csrf_token"]
        response = self.client.post(
            "/api/auth/login",
            json={
                "email": f"{account}@example.com",
                "password": self.password
            },
            headers={"X-CSRFToken": csrf}
        )
        self.assertEqual(response.status_code, 200, response.get_json())

    def add_attempt(
        self,
        completed_at=None,
        wpm="40",
        accuracy="90",
        student_id=None,
        mode="practice",
        difficulty="beginner",
        status="completed",
        rank_eligible=False,
        is_demo=False
    ):
        """Create stored metrics without invoking or changing scoring rules."""

        if completed_at is None:
            completed_at = self.day

        with self.app.app_context():
            attempt = TypingAttempt(
                student_id=student_id or self.student_id,
                class_id=self.class_id if mode == "ranked" else None,
                text_id=self.text_id,
                mode=mode,
                status=status,
                target_text_snapshot="Practice typing with a steady rhythm.",
                difficulty_snapshot=difficulty,
                benchmark_key_snapshot=(
                    f"cs27-{difficulty}" if mode == "ranked" else None
                ),
                benchmark_revision_snapshot=1 if mode == "ranked" else None,
                duration_seconds=60,
                started_at=completed_at - timedelta(seconds=60),
                deadline_at=completed_at,
                rank_eligible=rank_eligible,
                is_demo=is_demo
            )

            if status == "completed":
                attempt.completed_at = completed_at
                attempt.elapsed_ms = 60000
                attempt.typed_text = "Practice"
                attempt.event_json = "[]"
                attempt.total_keystrokes = 1000
                attempt.correct_keystrokes = 900
                attempt.incorrect_chars = 100
                attempt.correct_final_chars = 200
                attempt.wpm = Decimal(wpm)
                attempt.accuracy = Decimal(accuracy)

            db.session.add(attempt)
            db.session.commit()
            return attempt.id

    def progress(self, query=None):
        response = self.client.get("/api/me/progress", query_string=query)
        self.assertEqual(response.status_code, 200, response.get_json())
        return response.get_json()

    def assert_error(self, query, code):
        response = self.client.get("/api/me/progress", query_string=query)
        self.assertEqual(response.status_code, 400, response.get_json())
        self.assertEqual(response.get_json()["code"], code)
        self.assertEqual(response.headers["Cache-Control"], "no-store")

    def test_anonymous_access(self):
        response = self.client.get("/api/me/progress")
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.get_json()["code"], "authentication_required")
        self.assertEqual(response.headers["Cache-Control"], "no-store")

    def test_instructor_access_denied(self):
        self.login("instructor")
        for query in (None, {"student_id": self.student_id}):
            response = self.client.get("/api/me/progress", query_string=query)
            self.assertEqual(response.status_code, 403)
            self.assertEqual(response.get_json()["code"], "forbidden")
            self.assertEqual(response.headers["Cache-Control"], "no-store")

    def test_inactive_account(self):
        self.login()
        with self.app.app_context():
            db.session.get(User, self.student_id).is_active = False
            db.session.commit()
        response = self.client.get("/api/me/progress")
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.get_json()["code"], "authentication_required")
        self.assertEqual(response.headers["Cache-Control"], "no-store")

    def test_service_enforces_active_student(self):
        with self.app.app_context():
            instructor = db.session.get(User, self.instructor_id)
            with self.assertRaises(ApiError) as forbidden:
                get_student_progress(instructor)
            self.assertEqual(forbidden.exception.status, 403)

            student = db.session.get(User, self.student_id)
            student.is_active = False
            with self.assertRaises(ApiError) as inactive:
                get_student_progress(student)
            self.assertEqual(inactive.exception.status, 401)
            db.session.rollback()

    def test_empty_history(self):
        self.login()
        self.assertEqual(self.progress(), {
            "summary": {
                "best_wpm": None,
                "average_accuracy": None,
                "total_attempts": 0,
                "wpm_change": None
            },
            "history": [],
            "pagination": {
                "page": 1, "per_page": 20, "total": 0,
                "total_pages": 0, "has_next": False, "has_prev": False
            }
        })

    def test_single_attempt(self):
        identifier = self.add_attempt(wpm="42.1250", accuracy="97.1234")
        self.login()
        result = self.progress()
        self.assertEqual(result["summary"], {
            "best_wpm": 42.125,
            "average_accuracy": 97.1234,
            "total_attempts": 1,
            "wpm_change": None
        })
        self.assertEqual(result["history"][0]["id"], identifier)

    def test_known_multiple_attempt_scores(self):
        self.add_attempt(wpm="20", accuracy="80")
        self.add_attempt(self.day + timedelta(days=1), "60", "100")
        self.add_attempt(self.day + timedelta(days=2), "35", "90")
        self.login()
        self.assertEqual(self.progress()["summary"], {
            "best_wpm": 60.0,
            "average_accuracy": 90.0,
            "total_attempts": 3,
            "wpm_change": 15.0
        })

    def test_zero_scores_are_available_metrics(self):
        self.add_attempt(wpm="0", accuracy="0")
        self.login()
        summary = self.progress()["summary"]
        self.assertEqual(summary["best_wpm"], 0.0)
        self.assertEqual(summary["average_accuracy"], 0.0)
        self.assertIsNone(summary["wpm_change"])

    def test_negative_wpm_change(self):
        self.add_attempt(wpm="60")
        self.add_attempt(self.day + timedelta(days=1), wpm="40")
        self.login()
        self.assertEqual(self.progress()["summary"]["wpm_change"], -20.0)

    def test_student_data_isolation(self):
        own = self.add_attempt(wpm="20", accuracy="80")
        other = self.add_attempt(
            self.day + timedelta(days=1), "500", "100",
            student_id=self.other_id
        )
        self.login()
        result = self.progress()
        self.assertEqual([r["id"] for r in result["history"]], [own])
        self.assertEqual(result["summary"]["best_wpm"], 20.0)
        self.assertEqual(result["summary"]["average_accuracy"], 80.0)
        self.assertIsNone(result["summary"]["wpm_change"])
        self.assertEqual(result["pagination"]["total"], 1)

        self.login("other")
        result = self.progress()
        self.assertEqual([r["id"] for r in result["history"]], [other])
        self.assertEqual(result["summary"]["best_wpm"], 500.0)

    def test_completed_only_and_no_expiration(self):
        completed = self.add_attempt()
        excluded = [self.add_attempt(status=s) for s in (
            "started", "cancelled", "expired"
        )]
        self.login()
        result = self.progress()
        self.assertEqual([r["id"] for r in result["history"]], [completed])
        self.assertEqual(result["summary"]["total_attempts"], 1)
        with self.app.app_context():
            statuses = [db.session.get(TypingAttempt, i).status for i in excluded]
            self.assertEqual(statuses, ["started", "cancelled", "expired"])

    def test_mode_filter(self):
        practice = self.add_attempt(wpm="20")
        ranked = self.add_attempt(wpm="60", mode="ranked")
        self.login()
        for mode, identifier, best in (
            ("practice", practice, 20.0), ("ranked", ranked, 60.0)
        ):
            with self.subTest(mode=mode):
                result = self.progress({"mode": mode})
                self.assertEqual([r["id"] for r in result["history"]], [identifier])
                self.assertEqual(result["summary"]["best_wpm"], best)

    def test_difficulty_filter_uses_snapshot(self):
        identifiers = {
            d: self.add_attempt(difficulty=d)
            for d in ("beginner", "intermediate", "advanced")
        }
        self.login()
        for difficulty, identifier in identifiers.items():
            with self.subTest(difficulty=difficulty):
                result = self.progress({"difficulty": difficulty})
                self.assertEqual([r["id"] for r in result["history"]], [identifier])
                self.assertEqual(result["history"][0]["difficulty"], difficulty)
                self.assertEqual(result["summary"]["total_attempts"], 1)

    def test_from_date_includes_midnight(self):
        self.add_attempt(self.day - timedelta(microseconds=1), wpm="100")
        included = self.add_attempt(self.day, wpm="20")
        self.login()
        result = self.progress({"from": "2026-12-05"})
        self.assertEqual([r["id"] for r in result["history"]], [included])
        self.assertEqual(result["summary"]["best_wpm"], 20.0)

    def test_to_date_includes_final_microsecond(self):
        end = self.day + timedelta(days=1) - timedelta(microseconds=1)
        included = self.add_attempt(end, wpm="20")
        self.add_attempt(self.day + timedelta(days=1), wpm="100")
        self.login()
        result = self.progress({"to": "2026-12-05"})
        self.assertEqual([r["id"] for r in result["history"]], [included])
        self.assertEqual(result["summary"]["best_wpm"], 20.0)

    def test_date_filter_uses_completion_not_start(self):
        included = self.add_attempt(self.day + timedelta(seconds=20))
        self.login()
        result = self.progress({"from": "2026-12-05", "to": "2026-12-05"})
        self.assertEqual([r["id"] for r in result["history"]], [included])

    def test_combined_filters(self):
        first = self.add_attempt(wpm="20", mode="ranked", difficulty="advanced")
        last = self.add_attempt(
            self.day + timedelta(hours=1), "40", "100",
            mode="ranked", difficulty="advanced"
        )
        self.add_attempt(wpm="100", difficulty="advanced")
        self.add_attempt(wpm="100", mode="ranked")
        self.add_attempt(self.day - timedelta(days=1), "100", mode="ranked",
                         difficulty="advanced")
        self.add_attempt(self.day + timedelta(days=1), "100", mode="ranked",
                         difficulty="advanced")
        self.login()
        result = self.progress({
            "mode": "ranked", "difficulty": "advanced",
            "from": "2026-12-05", "to": "2026-12-05", "per_page": "1"
        })
        self.assertEqual([r["id"] for r in result["history"]], [last])
        self.assertNotEqual(first, last)
        self.assertEqual(result["summary"], {
            "best_wpm": 40.0, "average_accuracy": 95.0,
            "total_attempts": 2, "wpm_change": 20.0
        })
        self.assertTrue(result["pagination"]["has_next"])

    def test_calendar_extremes_do_not_overflow(self):
        maximum = datetime.max.replace(tzinfo=timezone.utc)
        identifier = self.add_attempt(maximum)
        self.login()
        result = self.progress({"from": "0001-01-01", "to": "9999-12-31"})
        self.assertEqual(result["history"][0]["id"], identifier)
        self.assertEqual(result["history"][0]["completed_at"],
                         "9999-12-31T23:59:59.999999+00:00")

    def test_invalid_modes(self):
        self.login()
        for value in ("", "all", "Practice", "practice' OR 1=1 --"):
            with self.subTest(value=value):
                self.assert_error({"mode": value}, "invalid_mode")

    def test_invalid_difficulties(self):
        self.login()
        for value in ("", "all", "expert", "BEGINNER"):
            with self.subTest(value=value):
                self.assert_error({"difficulty": value}, "invalid_difficulty")

    def test_invalid_calendar_dates(self):
        self.login()
        values = (
            "", "2026-02-29", "2026-13-01", "2026-12-32", "0000-01-01",
            "10000-01-01", "20261205", "2026-W49-6", "2026-1-1",
            "2026-12-05T00:00:00Z", "2026-12-05+08:00", " 2026-12-05"
        )
        for key in ("from", "to"):
            for value in values:
                with self.subTest(key=key, value=value):
                    self.assert_error({key: value}, "invalid_date")

    def test_reversed_date_range(self):
        self.login()
        self.assert_error({"from": "2026-12-06", "to": "2026-12-05"},
                          "invalid_date_range")

    def test_unknown_parameters(self):
        self.login()
        for key in ("status", "class_id", "sort", "limit"):
            with self.subTest(key=key):
                self.assert_error({key: "1"}, "invalid_query")

    def test_student_id_injection(self):
        self.add_attempt(student_id=self.other_id)
        self.login()
        for key in ("student_id", "user_id", "student_id[]"):
            with self.subTest(key=key):
                self.assert_error({key: str(self.other_id)}, "invalid_query")
        self.assertEqual(self.progress()["summary"]["total_attempts"], 0)

    def test_duplicate_parameters(self):
        self.login()
        parameters = {
            "mode": "practice", "difficulty": "beginner",
            "from": "2026-12-05", "to": "2026-12-05",
            "page": "1", "per_page": "20"
        }
        for key, value in parameters.items():
            with self.subTest(key=key):
                self.assert_error([(key, value), (key, value)], "invalid_query")

    def test_invalid_pagination_and_integer_overflow(self):
        self.login()
        values = (
            "", "0", "-1", "+1", "01", "1.5", "1e2", " 1", "1 ",
            "true", "1_000", "\u0661", "2147483648", "9" * 5000
        )
        for key in ("page", "per_page"):
            for value in values:
                with self.subTest(key=key, value=value[:30]):
                    self.assert_error({key: value}, "invalid_pagination")
        self.assert_error({"page": "1000001"}, "invalid_pagination")
        self.assert_error({"per_page": "101"}, "invalid_pagination")

    def test_default_page_size_and_maximum_page_size(self):
        for i in range(101):
            self.add_attempt(self.day + timedelta(seconds=i))
        self.login()
        result = self.progress()
        self.assertEqual(len(result["history"]), 20)
        self.assertEqual(result["pagination"]["total_pages"], 6)
        result = self.progress({"per_page": "100"})
        self.assertEqual(len(result["history"]), 100)
        self.assertEqual(result["pagination"]["total_pages"], 2)
        self.assertTrue(result["pagination"]["has_next"])

    def test_pagination(self):
        identifiers = [self.add_attempt(self.day + timedelta(seconds=i))
                       for i in range(5)]
        self.login()
        result = self.progress({"page": "2", "per_page": "2"})
        self.assertEqual([r["id"] for r in result["history"]],
                         [identifiers[2], identifiers[1]])
        self.assertEqual(result["pagination"], {
            "page": 2, "per_page": 2, "total": 5,
            "total_pages": 3, "has_next": True, "has_prev": True
        })
        result = self.progress({"page": "3", "per_page": "2"})
        self.assertEqual([r["id"] for r in result["history"]], [identifiers[0]])
        self.assertFalse(result["pagination"]["has_next"])

    def test_out_of_range_page_preserves_summary(self):
        self.add_attempt()
        self.login()
        result = self.progress({"page": "1000000", "per_page": "100"})
        self.assertEqual(result["history"], [])
        self.assertEqual(result["summary"]["total_attempts"], 1)
        self.assertEqual(result["pagination"]["total_pages"], 1)
        self.assertFalse(result["pagination"]["has_next"])
        self.assertTrue(result["pagination"]["has_prev"])

    def test_deterministic_timestamp_and_id_sorting(self):
        first = self.add_attempt(wpm="20")
        later = self.add_attempt(self.day + timedelta(days=1), wpm="50")
        same_time = self.add_attempt(self.day, wpm="30")
        last = self.add_attempt(self.day + timedelta(days=1), wpm="60")
        self.login()
        result = self.progress()
        self.assertEqual([r["id"] for r in result["history"]],
                         [last, later, same_time, first])
        self.assertEqual(result["summary"]["wpm_change"], 40.0)

    def test_summary_independent_of_pagination(self):
        for i, (wpm, accuracy) in enumerate((("20", "80"), ("60", "100"),
                                               ("35", "90"))):
            self.add_attempt(self.day + timedelta(days=i), wpm, accuracy)
        self.login()
        expected = self.progress()["summary"]
        for page in (1, 2, 3, 4):
            with self.subTest(page=page):
                result = self.progress({"page": str(page), "per_page": "1"})
                self.assertEqual(result["summary"], expected)

    def test_numeric_timestamp_and_public_field_serialization(self):
        completed = self.day.replace(hour=12, microsecond=123456)
        self.add_attempt(completed, "42.1250", "97.1234", mode="ranked",
                         difficulty="advanced", rank_eligible=True, is_demo=True)
        self.login()
        result = self.progress()
        row = result["history"][0]
        self.assertEqual(set(row), {
            "id", "completed_at", "mode", "difficulty", "wpm", "accuracy",
            "rank_eligible", "is_demo"
        })
        self.assertEqual(row["completed_at"], "2026-12-05T12:00:00.123456+00:00")
        self.assertEqual(datetime.fromisoformat(row["completed_at"]), completed)
        for value in (row["wpm"], row["accuracy"],
                      result["summary"]["best_wpm"],
                      result["summary"]["average_accuracy"]):
            self.assertIsInstance(value, (int, float))
        self.assertIs(type(row["id"]), int)
        self.assertIs(row["rank_eligible"], True)
        self.assertIs(row["is_demo"], True)
        self.assertEqual(row["difficulty"], "advanced")

    def test_cache_control_and_json_content_type(self):
        self.login()
        response = self.client.get("/api/me/progress")
        self.assertEqual(response.headers["Cache-Control"], "no-store")
        self.assertEqual(response.mimetype, "application/json")

    def test_database_error_uses_existing_api_convention(self):
        self.login()
        with patch("routes.progress.get_student_progress",
                   side_effect=SQLAlchemyError("test database failure")):
            with self.assertLogs(self.app.logger, level="ERROR"):
                response = self.client.get("/api/me/progress")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.get_json()["code"], "database_unavailable")
        self.assertEqual(response.headers["Cache-Control"], "no-store")

    def test_endpoint_is_read_only(self):
        self.add_attempt()
        self.add_attempt(status="started")
        self.login()

        with self.app.app_context():
            def snapshot():
                return {
                    table.name: db.session.execute(
                        db.select(table).order_by(*table.primary_key.columns)
                    ).all()
                    for table in db.metadata.sorted_tables
                }

            before = snapshot()
            statements = []

            def record_sql(connection, cursor, statement, parameters,
                           context, executemany):
                statements.append(statement.lstrip().upper())

            event.listen(db.engine, "before_cursor_execute", record_sql)
            try:
                with patch.object(db.session, "commit",
                                  side_effect=AssertionError("Unexpected commit")):
                    self.progress({"per_page": "1"})
                    self.progress({"page": "2"})
                    self.assert_error({"student_id": "1"}, "invalid_query")
            finally:
                event.remove(db.engine, "before_cursor_execute", record_sql)

            self.assertTrue(statements)
            self.assertTrue(all(s.startswith("SELECT") for s in statements))
            self.assertEqual(snapshot(), before)


if __name__ == "__main__":
    unittest.main()
