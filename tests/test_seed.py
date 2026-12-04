# TypeTrack - CS-27
# Initial sample data tests
# ELEC4 Python Case Study Project

import unittest

from app import create_app
from extensions import db
from models import (
    User,
    Classroom,
    ClassMembership,
    PracticeText
)
from scripts.seed import seed_data


class TestSampleData(unittest.TestCase):

    def setUp(self):
        self.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "test-only-secret",
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"
        })

        self.context = self.app.app_context()
        self.context.push()
        self.addCleanup(self.context.pop)

        db.create_all()

    def tearDown(self):
        try:
            db.session.remove()
            db.drop_all()

        finally:
            db.session.remove()
            db.engine.dispose()

    def count_records(self, model):
        return db.session.scalar(
            db.select(db.func.count()).select_from(model)
        )

    def test_seed_record_counts(self):
        seed_data("TestSamplePassword123")

        self.assertEqual(self.count_records(User), 40)
        self.assertEqual(self.count_records(Classroom), 20)
        self.assertEqual(self.count_records(ClassMembership), 60)
        self.assertEqual(self.count_records(PracticeText), 30)

        for role in ("student", "instructor"):
            count = db.session.scalar(
                db.select(db.func.count())
                .select_from(User)
                .where(User.role == role)
            )

            self.assertEqual(count, 20)

    def test_seed_is_idempotent(self):
        existing = User(
            full_name="Existing Student",
            email="existing@example.com",
            role="student"
        )

        existing.set_password("ExistingPassword123")

        db.session.add(existing)
        db.session.commit()

        seed_data("TestSamplePassword123")
        seed_data("DifferentPassword123")

        self.assertEqual(self.count_records(User), 41)
        self.assertEqual(self.count_records(Classroom), 20)
        self.assertEqual(self.count_records(ClassMembership), 60)
        self.assertEqual(self.count_records(PracticeText), 30)

        self.assertTrue(
            existing.check_password("ExistingPassword123")
        )

        sample = db.session.execute(
            db.select(User).where(
                User.email == "seed.student01@example.com"
            )
        ).scalar_one()

        self.assertTrue(sample.is_demo)
        self.assertTrue(
            sample.check_password("TestSamplePassword123")
        )

        self.assertFalse(
            sample.check_password("DifferentPassword123")
        )

    def test_invalid_seed_password(self):
        with self.assertRaises(ValueError):
            seed_data("short")

        self.assertEqual(self.count_records(User), 0)


if __name__ == "__main__":
    unittest.main()
