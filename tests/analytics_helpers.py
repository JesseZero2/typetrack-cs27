# TypeTrack - CS-27
# Developer: Codex, for Jesse
# Activity: Isolated analytics fixtures, reusing progress test setup

import unittest

from extensions import db
from models import User, Classroom, ClassMembership, PracticeText, TypingAttempt
from tests import test_progress as progress_fixtures


class AnalyticsTestCase(unittest.TestCase):
    """Reuse fixture methods without inheriting or rerunning progress tests."""

    setUpClass = classmethod(
        progress_fixtures.TestStudentProgress.setUpClass.__func__
    )
    tearDown = progress_fixtures.TestStudentProgress.tearDown
    create_user = progress_fixtures.TestStudentProgress.create_user
    login = progress_fixtures.TestStudentProgress.login
    add_attempt = progress_fixtures.TestStudentProgress.add_attempt

    def setUp(self):
        progress_fixtures.TestStudentProgress.setUp(self)
        with self.app.app_context():
            other_owner = User(
                full_name="Other Instructor", email="owner2@example.com",
                role="instructor", password_hash=self.password_hash
            )
            db.session.add(other_owner)
            db.session.flush()
            other_class = Classroom(
                instructor_id=other_owner.id, class_name="Other Class",
                section="OTHER"
            )
            db.session.add(other_class)
            db.session.add(ClassMembership(
                class_id=self.class_id, student_id=self.student_id
            ))
            self.benchmarks = {}
            for difficulty in ("beginner", "intermediate", "advanced"):
                benchmark = PracticeText(
                    created_by=self.instructor_id, title=f"Benchmark {difficulty}",
                    content="A fixed benchmark passage for testing.",
                    difficulty=difficulty, source="seed",
                    benchmark_key=f"cs27-{difficulty}", benchmark_revision=1
                )
                db.session.add(benchmark)
                db.session.flush()
                self.benchmarks[difficulty] = benchmark.id
            db.session.commit()
            self.other_class_id = other_class.id

    def result(self, *, class_id="default", incorrect_chars=None, **kwargs):
        updates = {}
        for key in ("benchmark_key_snapshot", "benchmark_revision_snapshot",
                    "scoring_version"):
            if key in kwargs:
                updates[key] = kwargs.pop(key)
        identifier = self.add_attempt(**kwargs)
        with self.app.app_context():
            attempt = db.session.get(TypingAttempt, identifier)
            attempt.class_id = self.class_id if class_id == "default" else class_id
            for key, value in updates.items():
                setattr(attempt, key, value)
            if incorrect_chars is not None:
                attempt.incorrect_chars = incorrect_chars
                attempt.correct_keystrokes = 1000 - incorrect_chars
            db.session.commit()
        return identifier

    def enroll_other(self):
        with self.app.app_context():
            db.session.add(ClassMembership(
                class_id=self.class_id, student_id=self.other_id
            ))
            db.session.commit()

    def url(self, resource, class_id=None):
        return f"/api/classes/{class_id or self.class_id}/{resource}"

    def get_json(self, resource, query=None, class_id=None):
        response = self.client.get(self.url(resource, class_id), query_string=query)
        self.assertEqual(response.status_code, 200, response.get_json())
        self.assertEqual(response.headers["Cache-Control"], "no-store")
        return response.get_json()

    def assert_api_error(self, path, status, query=None, code=None):
        response = self.client.get(path, query_string=query)
        self.assertEqual(response.status_code, status, response.get_json())
        self.assertEqual(response.headers["Cache-Control"], "no-store")
        self.assertEqual(set(response.get_json()), {"error", "code"})
        if code:
            self.assertEqual(response.get_json()["code"], code)

    def snapshot(self):
        return {
            table.name: db.session.execute(
                db.select(table).order_by(*table.primary_key.columns)
            ).all()
            for table in db.metadata.sorted_tables
        }
