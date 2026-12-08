# TypeTrack - CS-27
# Developer: John Nicole Adolfo
# Member 2 - Typing Attempt API Tests
# Date: December 8, 2026

import unittest
from datetime import timedelta

from app import create_app
from extensions import db
from models import (
    User,
    Classroom,
    ClassMembership,
    PracticeText,
    TypingAttempt
)


class TestAttemptAPI(unittest.TestCase):

    def setUp(self):
        self.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "test-only-secret",
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "WTF_CSRF_ENABLED": True
        })

        self.client = self.app.test_client()
        self.password = "TestPassword123!"

        with self.app.app_context():
            db.create_all()

            student = User(
                full_name="Test Student",
                email="student@example.com",
                role="student"
            )

            instructor = User(
                full_name="Test Instructor",
                email="instructor@example.com",
                role="instructor"
            )

            student.set_password(self.password)
            instructor.set_password(self.password)

            db.session.add_all([student, instructor])
            db.session.flush()

            classroom = Classroom(
                instructor_id=instructor.id,
                class_name="Typing Class",
                section="TEST"
            )

            passage = PracticeText(
                created_by=instructor.id,
                title="Practice Passage",
                content="Practice typing every single day.",
                difficulty="beginner",
                source="original"
            )

            benchmark = PracticeText(
                created_by=instructor.id,
                title="Beginner Benchmark",
                content="Learning requires time and patience.",
                difficulty="beginner",
                source="seed",
                benchmark_key="cs27-beginner",
                benchmark_revision=1
            )

            db.session.add_all([
                classroom, passage, benchmark
            ])

            db.session.flush()

            membership = ClassMembership(
                class_id=classroom.id,
                student_id=student.id
            )

            db.session.add(membership)
            db.session.commit()

            self.student_id = student.id
            self.class_id = classroom.id
            self.text_id = passage.id
            self.benchmark_id = benchmark.id

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()
            db.engine.dispose()

    def csrf_headers(self):
        response = self.client.get("/api/auth/csrf")

        self.assertEqual(response.status_code, 200)

        return {
            "X-CSRFToken": response.get_json()["csrf_token"]
        }

    def login(self, email="student@example.com"):
        response = self.client.post(
            "/api/auth/login",
            json={
                "email": email,
                "password": self.password
            },
            headers=self.csrf_headers()
        )

        self.assertEqual(response.status_code, 200)

    def practice_data(self):
        return {
            "mode": "practice",
            "duration_seconds": 30,
            "difficulty": "beginner",
            "text_id": self.text_id
        }

    def post_attempt(self, data):
        return self.client.post(
            "/api/attempts",
            json=data,
            headers=self.csrf_headers()
        )

    def test_start_practice(self):
        self.login()

        response = self.post_attempt(
            self.practice_data()
        )

        self.assertEqual(
            response.status_code, 201,
            response.get_json()
        )

        result = response.get_json()

        self.assertEqual(result["mode"], "practice")
        self.assertEqual(result["duration_seconds"], 30)
        self.assertEqual(len(result["target_text"]), 8000)

        with self.app.app_context():
            attempt = db.session.get(
                TypingAttempt, result["id"]
            )

            self.assertIsNotNone(attempt)
            self.assertEqual(attempt.status, "started")
            self.assertEqual(
                attempt.student_id, self.student_id
            )
            self.assertEqual(
                attempt.deadline_at - attempt.started_at,
                timedelta(seconds=30)
            )

    def test_start_ranked(self):
        self.login()

        response = self.post_attempt({
            "mode": "ranked",
            "duration_seconds": 60,
            "difficulty": "beginner",
            "class_id": self.class_id
        })

        self.assertEqual(
            response.status_code, 201,
            response.get_json()
        )

        with self.app.app_context():
            attempt = db.session.get(
                TypingAttempt,
                response.get_json()["id"]
            )

            self.assertEqual(
                attempt.text_id, self.benchmark_id
            )
            self.assertEqual(
                attempt.benchmark_key_snapshot,
                "cs27-beginner"
            )
            self.assertFalse(attempt.rank_eligible)

    def test_unauthenticated(self):
        response = self.post_attempt(
            self.practice_data()
        )

        self.assertEqual(response.status_code, 401)

    def test_instructor_forbidden(self):
        self.login("instructor@example.com")

        response = self.post_attempt(
            self.practice_data()
        )

        self.assertEqual(response.status_code, 403)

    def test_invalid_duration(self):
        self.login()

        data = self.practice_data()
        data["duration_seconds"] = 45

        response = self.post_attempt(data)

        self.assertEqual(response.status_code, 400)

    def test_unknown_score_field(self):
        self.login()

        data = self.practice_data()
        data["wpm"] = 999

        response = self.post_attempt(data)

        self.assertEqual(response.status_code, 400)

    def test_ranked_without_class(self):
        self.login()

        response = self.post_attempt({
            "mode": "ranked",
            "duration_seconds": 60,
            "difficulty": "beginner"
        })

        self.assertEqual(response.status_code, 400)

    def test_wrong_ranked_passage(self):
        self.login()

        response = self.post_attempt({
            "mode": "ranked",
            "duration_seconds": 60,
            "difficulty": "beginner",
            "class_id": self.class_id,
            "text_id": self.text_id
        })

        self.assertEqual(response.status_code, 400)

    def test_missing_passage(self):
        self.login()

        data = self.practice_data()
        data["text_id"] = 999999

        response = self.post_attempt(data)

        self.assertEqual(response.status_code, 404)

    def test_missing_csrf(self):
        self.login()

        response = self.client.post(
            "/api/attempts",
            json=self.practice_data()
        )

        self.assertEqual(response.status_code, 400)


if __name__ == "__main__":
    unittest.main()
