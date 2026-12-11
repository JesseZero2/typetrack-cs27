
# TypeTrack - CS-27
# Developer: John Nicole Adolfo
# Member 2 - Pipeline Diagnostics Tests
# Date: December 8, 2026
# Batch 4: Codex, for Jesse - retain strict safe-field checks with run metadata

import unittest

from unittest.mock import patch

from app import create_app
from extensions import db

from models import (
    User,
    Classroom,
    ClassMembership,
    PracticeText,
    TypingAttempt,
    PipelineRun
)

from pipeline.validate import as_utc


class TestPipelineDiagnostics(unittest.TestCase):
    """Test pipeline log retrieval and access permissions."""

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

            student = self.create_user(
                "Test Student",
                "student@example.com",
                "student"
            )

            another_student = self.create_user(
                "Another Student",
                "another@example.com",
                "student"
            )

            instructor = self.create_user(
                "Test Instructor",
                "instructor@example.com",
                "instructor"
            )

            another_instructor = self.create_user(
                "Another Instructor",
                "other.instructor@example.com",
                "instructor"
            )

            db.session.flush()

            classroom = Classroom(
                instructor_id=instructor.id,
                class_name="Typing Class",
                section="TEST"
            )

            other_classroom = Classroom(
                instructor_id=another_instructor.id,
                class_name="Other Typing Class",
                section="TEST-2"
            )

            passage = PracticeText(
                created_by=instructor.id,
                title="Practice Passage",
                content="Practice typing every single day.",
                difficulty="beginner",
                source="original"
            )

            db.session.add_all([
                classroom,
                other_classroom,
                passage
            ])

            db.session.flush()

            db.session.add_all([
                ClassMembership(
                    class_id=classroom.id,
                    student_id=student.id
                ),
                ClassMembership(
                    class_id=other_classroom.id,
                    student_id=another_student.id
                )
            ])

            db.session.commit()

            self.student_id = student.id
            self.other_student_id = another_student.id
            self.class_id = classroom.id
            self.other_class_id = other_classroom.id
            self.text_id = passage.id

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()
            db.engine.dispose()

    # ==========================================
    # Test helpers
    # ==========================================

    def create_user(self, name, email, role):
        user = User(
            full_name=name,
            email=email,
            role=role
        )

        user.set_password(self.password)

        db.session.add(user)

        return user

    def csrf_headers(self):
        response = self.client.get(
            "/api/auth/csrf"
        )

        self.assertEqual(
            response.status_code, 200
        )

        return {
            "X-CSRFToken":
                response.get_json()["csrf_token"]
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

        self.assertEqual(
            response.status_code,
            200,
            response.get_json()
        )

    def start_attempt(self, class_id=None):
        if class_id is None:
            class_id = self.class_id

        response = self.client.post(
            "/api/attempts",
            json={
                "mode": "practice",
                "duration_seconds": 30,
                "difficulty": "beginner",
                "text_id": self.text_id,
                "class_id": class_id
            },
            headers=self.csrf_headers()
        )

        self.assertEqual(
            response.status_code,
            201,
            response.get_json()
        )

        attempt_id = response.get_json()["id"]

        with self.app.app_context():
            attempt = db.session.get(
                TypingAttempt,
                attempt_id
            )

            deadline = as_utc(
                attempt.deadline_at
            )

        return attempt_id, deadline

    def submit_attempt(
        self,
        class_id=None,
        invalid=False
    ):
        """Execute the real web submission pipeline."""

        attempt_id, deadline = self.start_attempt(
            class_id
        )

        if invalid:
            data = {
                "events": [],
                "wpm": 999
            }
        else:
            data = {"events": []}

        with patch(
            "routes.attempts.submission_received_at",
            return_value=deadline
        ):
            response = self.client.put(
                f"/api/attempts/{attempt_id}",
                json=data,
                headers=self.csrf_headers()
            )

        expected_status = 400 if invalid else 200

        self.assertEqual(
            response.status_code,
            expected_status,
            response.get_json()
        )

        return attempt_id

    def latest_run(self):
        return self.client.get(
            "/api/pipeline/runs/latest"
        )

    def get_run_result(self):
        response = self.latest_run()

        self.assertEqual(
            response.status_code,
            200,
            response.get_json()
        )

        return response.get_json()

    # ==========================================
    # Authentication and empty-state tests
    # ==========================================

    def test_unauthenticated_pipeline_access(self):
        response = self.latest_run()

        self.assertEqual(
            response.status_code, 401
        )

    def test_no_pipeline_runs(self):
        self.login()

        response = self.latest_run()

        self.assertEqual(
            response.status_code, 404
        )

        self.assertEqual(
            response.get_json()["code"],
            "pipeline_run_not_found"
        )

    # ==========================================
    # Real pipeline result tests
    # ==========================================

    def test_latest_successful_run(self):
        self.login()

        self.submit_attempt()

        response = self.latest_run()

        self.assertEqual(
            response.status_code, 200
        )

        result = response.get_json()

        self.assertEqual(result["status"], "done")
        self.assertEqual(result["origin"], "web")

        stages = result["stages"]

        self.assertEqual(len(stages), 6)

        self.assertEqual(
            [stage["stage"] for stage in stages],
            [
                "acquire",
                "validate",
                "clean",
                "process",
                "store",
                "serve"
            ]
        )

        for stage in stages:
            self.assertEqual(
                stage["status"], "done"
            )

            self.assertEqual(
                stage["records_in"], 1
            )

            self.assertEqual(
                stage["records_out"], 1
            )

            self.assertEqual(
                stage["error_count"], 0
            )

            self.assertGreaterEqual(
                stage["runtime_ms"], 0
            )

        # Verify private response caching is disabled.
        self.assertEqual(
            response.headers.get("Cache-Control"),
            "no-store"
        )

        # Verify the API exposes only contract fields.
        self.assertEqual(
            set(result),
            {"id", "status", "origin", "stages", "started_at", "finished_at",
             "error_code", "error_message"}
        )

        expected_fields = {
            "ordinal",
            "stage",
            "status",
            "records_in",
            "records_out",
            "error_count",
            "runtime_ms",
            "message"
        }

        for stage in stages:
            self.assertEqual(
                set(stage), expected_fields
            )

    def test_latest_failed_run(self):
        self.login()

        self.submit_attempt()

        first = self.get_run_result()

        self.assertEqual(first["status"], "done")

        self.submit_attempt(invalid=True)

        latest = self.get_run_result()

        self.assertGreater(
            latest["id"], first["id"]
        )

        self.assertEqual(
            latest["status"], "failed"
        )

        self.assertEqual(
            [
                stage["status"]
                for stage in latest["stages"]
            ],
            [
                "done",
                "failed",
                "skipped",
                "skipped",
                "skipped",
                "skipped"
            ]
        )

        for stage in latest["stages"]:

            if stage["status"] == "skipped":

                self.assertEqual(
                    stage["runtime_ms"], 0
                )

                self.assertEqual(
                    stage["records_in"], 0
                )

                self.assertEqual(
                    stage["records_out"], 0
                )

    # ==========================================
    # Student permission tests
    # ==========================================

    def test_student_other_runs_denied(self):
        self.login()

        self.submit_attempt()

        self.login("another@example.com")

        response = self.latest_run()

        self.assertEqual(
            response.status_code, 404
        )

    def test_student_latest_own_run(self):
        self.login()

        self.submit_attempt()

        own_result = self.get_run_result()

        self.login("another@example.com")

        self.submit_attempt(
            class_id=self.other_class_id
        )

        other_result = self.get_run_result()

        self.assertGreater(
            other_result["id"],
            own_result["id"]
        )

        self.login("student@example.com")

        result = self.get_run_result()

        self.assertEqual(
            result,
            own_result
        )

    # ==========================================
    # Instructor permission tests
    # ==========================================

    def test_instructor_own_class_completed_run(self):
        self.login()

        self.submit_attempt()

        student_result = self.get_run_result()

        self.login("instructor@example.com")

        result = self.get_run_result()

        self.assertEqual(
            result,
            student_result
        )

    def test_instructor_other_class_denied(self):
        self.login()

        self.submit_attempt()

        self.login(
            "other.instructor@example.com"
        )

        response = self.latest_run()

        self.assertEqual(
            response.status_code, 404
        )

    def test_instructor_unfinished_attempt_run_denied(self):
        self.login()

        self.submit_attempt(invalid=True)

        result = self.get_run_result()

        self.assertEqual(
            result["status"], "failed"
        )

        self.login("instructor@example.com")

        response = self.latest_run()

        self.assertEqual(
            response.status_code, 404
        )

    def test_instructor_own_run(self):
        self.login("instructor@example.com")

        response = self.client.put(
            "/api/attempts/1",
            json={"events": []},
            headers=self.csrf_headers()
        )

        self.assertEqual(
            response.status_code, 403
        )

        result = self.get_run_result()

        self.assertEqual(
            result["status"], "failed"
        )

        self.assertEqual(
            result["stages"][0]["stage"],
            "acquire"
        )

        self.assertEqual(
            result["stages"][0]["status"],
            "failed"
        )

    # ==========================================
    # Latest ordering and running-state tests
    # ==========================================

    def test_latest_run_timestamp_tie(self):
        self.login()

        self.submit_attempt()
        self.submit_attempt()

        with self.app.app_context():
            runs = db.session.scalars(
                db.select(PipelineRun)
                .order_by(PipelineRun.id)
            ).all()

            self.assertEqual(len(runs), 2)

            # Create a deterministic timestamp tie.
            runs[1].started_at = runs[0].started_at

            expected_id = runs[1].id

            db.session.commit()

        result = self.get_run_result()

        self.assertEqual(
            result["id"], expected_id
        )

    def test_running_pipeline_state(self):
        self.login()

        # Controlled fixture for an interrupted
        # or not-yet-finished execution.
        with self.app.app_context():
            run = PipelineRun(
                actor_id=self.student_id,
                origin="web",
                status="running"
            )

            db.session.add(run)
            db.session.commit()

            run_id = run.id

        result = self.get_run_result()

        self.assertEqual(result["id"], run_id)

        self.assertEqual(
            result["status"], "running"
        )

        self.assertEqual(
            result["stages"], []
        )


if __name__ == "__main__":
    unittest.main()
