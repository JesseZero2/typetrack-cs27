# TypeTrack CS-27 - Codex, for Jesse: explicitly opted-in DISPOSABLE PostgreSQL tests.
# Intentionally not named test_*.py: ordinary SQLite discovery must never contact PG.
import os
import secrets
import unittest
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import patch

from flask_migrate import upgrade
from sqlalchemy import inspect, func
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError

from app import create_app
from config import normalize_database_url
from extensions import db
from models import User, Classroom, PracticeText, TypingAttempt, PipelineRun, DictionaryCache
from scripts.seed import seed_data
from services.historical_seed import seed_history
from services.attempt_service import utc_string


def disposable_postgres_url(environment):
    """Require a separate test URL, exact purpose acknowledgement and test DB name."""
    raw = environment.get('TYPETRACK_TEST_POSTGRES_URL')
    if not raw or environment.get('TYPETRACK_TEST_POSTGRES_DISPOSABLE') != 'YES':
        raise RuntimeError('Explicit disposable PostgreSQL test configuration is required.')
    normalized = normalize_database_url(raw, production=True)
    name = make_url(normalized).database
    if (not name.startswith('typetrack_test_')
            or name != environment.get('TYPETRACK_TEST_DATABASE_NAME')):
        raise RuntimeError('The separately acknowledged database must have a typetrack_test_ name.')
    return normalized


class TestDisposablePostgresRuntime(unittest.TestCase):
    """Run only after the operator designates a NEW empty test database; never drop it."""

    @classmethod
    def setUpClass(cls):
        url = disposable_postgres_url(os.environ)
        with patch.dict(os.environ, {'APP_ENV':'production', 'DATABASE_URL':url,
                                    'SECRET_KEY':'disposable-test-only-secret', 'PYTHON_DOTENV_DISABLED':'1'}):
            cls.app = create_app({'TESTING':True, 'WTF_CSRF_ENABLED':True})
        cls.password = secrets.token_urlsafe(24)
        with cls.app.app_context():
            try:
                inspector = inspect(db.engine)
                schemas = [s for s in inspector.get_schema_names()
                           if s != 'information_schema' and not s.startswith('pg_')]
                if any(inspector.get_table_names(schema=s) or inspector.get_view_names(schema=s)
                       for s in schemas):
                    raise RuntimeError('Refusing to change a nonempty disposable test database.')
            except Exception:
                db.engine.dispose()
                raise RuntimeError('Disposable PostgreSQL preflight failed; no schema changes attempted.') from None
            upgrade()
            seed_data(cls.password)
            first = seed_history()
            if first['created'] != 120:
                raise AssertionError('The disposable fixture did not execute 120 historical pipelines.')
            owner = db.session.scalar(db.select(User).where(User.email == 'seed.instructor01@example.com'))
            cls.class_id = db.session.scalar(db.select(Classroom.id).where(Classroom.instructor_id == owner.id))

    @classmethod
    def tearDownClass(cls):
        with cls.app.app_context():
            db.session.remove()
            db.engine.dispose()
        # Deliberately no drop/reset/delete. Owner disposes of this test DB separately.

    def setUp(self):
        self.client = self.app.test_client()

    def get(self, path):
        return self.client.get(path, base_url='https://localhost')

    def write(self, method, path, body):
        token = self.get('/api/auth/csrf').get_json()['csrf_token']
        return getattr(self.client, method)(path, json=body, base_url='https://localhost',
                                           headers={'X-CSRFToken':token})

    def login(self, role):
        response = self.write('post', '/api/auth/login',
                              {'email':f'seed.{role}01@example.com', 'password':self.password})
        self.assertEqual(response.status_code, 200)

    def test_01_migrations_and_repeatable_sample_data(self):
        with self.app.app_context():
            self.assertEqual(db.engine.dialect.name, 'postgresql')
            self.assertEqual(db.engine.dialect.driver, 'psycopg')
            self.assertIn('alembic_version', inspect(db.engine).get_table_names())
            self.assertEqual(len(db.metadata.tables), 9)
            seed_data(self.password)
            repeated = seed_history()
            self.assertEqual((repeated['created'], repeated['skipped']), (0, 120))
            for role in ('student','instructor'):
                self.assertEqual(db.session.scalar(db.select(func.count()).select_from(User).where(User.role == role)), 20)

    def test_02_registration_membership_and_passage_crud(self):
        self.assertEqual(self.write('post', '/api/users', {'full_name':'Postgres Fixture Student',
                          'email':'postgres.fixture@example.com', 'password':self.password}).status_code, 201)
        self.login('instructor')
        classroom = self.write('post', '/api/classes', {'class_name':'PG Runtime Fixture','section':'DISPOSABLE'})
        self.assertEqual(classroom.status_code, 201)
        passage = self.write('post', '/api/practice-texts', {'title':'PG Runtime Passage',
                             'content':'A disposable PostgreSQL typing passage.', 'difficulty':'beginner'})
        self.assertEqual(passage.status_code, 201)
        path = '/api/practice-texts/' + str(passage.get_json()['id'])
        self.assertEqual(self.write('put', path, {'title':'Updated Runtime Passage',
                          'content':'An updated disposable PostgreSQL passage.', 'difficulty':'beginner'}).status_code, 200)
        self.assertEqual(self.write('delete', path, None).status_code, 204)
        self.login('student')
        self.assertEqual(self.write('post', '/api/class-memberships',
                          {'join_code':classroom.get_json()['join_code']}).status_code, 201)

    def test_03_student_queries_charts_and_ranked_pipeline(self):
        self.login('student')
        self.assertEqual(self.get('/api/me/progress?per_page=2').status_code, 200)
        for kind in ('wpm','accuracy','errors'):
            with self.get('/api/me/charts/' + kind + '.png?difficulty=beginner') as response:
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.data.startswith(b'\x89PNG\r\n\x1a\n'))
        started = self.write('post', '/api/attempts', {'mode':'ranked','difficulty':'beginner',
                             'duration_seconds':60,'class_id':self.class_id})
        self.assertEqual(started.status_code, 201)
        data = started.get_json()
        events = [{'seq':i+1,'t_ms':(i+1)*100,'type':'char','char':c}
                  for i,c in enumerate(data['target_text'][:100])]
        clock = datetime.fromisoformat(data['deadline_at'])
        with patch('routes.attempts.submission_received_at', return_value=clock):
            response = self.write('put', '/api/attempts/' + str(data['id']), {'events':events})
            duplicate = self.write('put', '/api/attempts/' + str(data['id']), {'events':events})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(duplicate.status_code, 409)
        self.assertTrue(response.get_json()['rank_eligible'])
        with self.app.app_context():
            attempt = db.session.get(TypingAttempt, data['id'])
            self.assertEqual(attempt.wpm, Decimal('20.0000'))
            self.assertEqual(attempt.accuracy, Decimal('100.0000'))
            self.assertTrue(utc_string(attempt.completed_at).endswith('+00:00'))
            run = db.session.scalar(db.select(PipelineRun).where(PipelineRun.attempt_id == attempt.id))
            self.assertEqual(len(run.stage_logs), 6)

    def test_04_instructor_analytics_history_and_complete_csv(self):
        self.login('instructor')
        base = f'/api/classes/{self.class_id}/'
        for part in ('statistics','attempts','leaderboard','members'):
            self.assertEqual(self.get(base + part).status_code, 200)
        summary = self.get(base + 'statistics').get_json()['summary']
        self.assertGreater(summary['attempt_count'], 0)
        self.assertIsInstance(summary['wpm_variance'], (float,int))
        with self.get(base + 'report.csv') as response:
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.mimetype, 'text/csv')
            self.assertIn('benchmark_revision', response.get_data(as_text=True))
        self.assertEqual(self.get('/api/pipeline/runs/latest').status_code, 200)

    def test_05_cache_upsert_uses_postgres_branch(self):
        self.login('student')
        raw = [{'word':'hello','meanings':[{'partOfSpeech':'noun','definitions':[{'definition':'A fixture greeting.'}]}]}]
        with patch('services.dictionary_service.requests.get') as get:
            get.return_value.status_code = 200
            get.return_value.json.return_value = raw
            self.assertFalse(self.get('/api/dictionary/hello').get_json()['cached'])
            self.assertTrue(self.get('/api/dictionary/hello').get_json()['cached'])
            with self.app.app_context():
                entry = db.session.get(DictionaryCache, 'hello')
                entry.fetched_at = datetime.now(timezone.utc) - timedelta(days=2)
                entry.expires_at = datetime.now(timezone.utc) - timedelta(days=1)
                db.session.commit()
            self.assertFalse(self.get('/api/dictionary/hello').get_json()['cached'])
            self.assertEqual(get.call_count, 2)

    def test_06_integrity_rollback_preserves_existing_rows(self):
        with self.app.app_context():
            count = db.session.scalar(db.select(func.count()).select_from(User))
            existing = db.session.scalar(db.select(User).limit(1))
            duplicate = User(full_name='Duplicate Fixture',email=existing.email,role='student',password_hash=existing.password_hash)
            db.session.add(duplicate)
            with self.assertRaises(IntegrityError):
                db.session.flush()
            db.session.rollback()
            self.assertEqual(db.session.scalar(db.select(func.count()).select_from(User)), count)


if __name__ == '__main__':
    unittest.main()
