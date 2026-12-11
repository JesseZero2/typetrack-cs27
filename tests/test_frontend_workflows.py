# TypeTrack - CS-27
# Developer: Codex, for Jesse
# Activity: API/template workflow verification against disposable historical fixtures

import csv
import io
import unittest
from datetime import datetime
from unittest.mock import patch

from extensions import db
from models import Classroom, User, PracticeText
from tests.browser_fixture import create_browser_app, fixture_definition, PASSWORD


class TestFrontendWorkflows(unittest.TestCase):
    """Real Flask responses and fixtures; does not claim browser verification."""

    @classmethod
    def setUpClass(cls):
        cls.app = create_browser_app()
        with cls.app.app_context():
            owner = db.session.scalar(db.select(User).where(User.email == 'seed.instructor01@example.com'))
            classroom = db.session.scalar(db.select(Classroom).where(Classroom.instructor_id == owner.id).order_by(Classroom.id))
            cls.class_id, cls.join_code = classroom.id, classroom.join_code

    @classmethod
    def tearDownClass(cls):
        with cls.app.app_context():
            db.session.remove()
            db.drop_all()
            db.engine.dispose()

    def setUp(self):
        self.client = self.app.test_client()

    def write(self, method, path, body=None):
        token = self.client.get('/api/auth/csrf').get_json()['csrf_token']
        return getattr(self.client, method)(path, json=body, headers={'X-CSRFToken': token})

    def login(self, role):
        response = self.write('post', '/api/auth/login', {
            'email': f'seed.{role}01@example.com', 'password': PASSWORD
        })
        self.assertEqual(response.status_code, 200, response.get_json())

    def test_student_analytics_dictionary_and_page_contracts(self):
        self.login('student')
        classes = self.client.get('/api/classes?per_page=100').get_json()
        self.assertGreater(classes['total'], 20)
        passages = self.client.get('/api/practice-texts?difficulty=beginner&mode=practice&per_page=100').get_json()
        self.assertGreater(passages['total'], 20)
        for page in ['/student/dashboard', '/practice', '/progress', '/leaderboard', '/pipeline']:
            with self.subTest(page=page):
                self.assertEqual(self.client.get(page).status_code, 200)
        progress = self.client.get('/api/me/progress').get_json()
        self.assertGreaterEqual(progress['summary']['total_attempts'], 6)
        self.assertTrue(any(item['is_demo'] for item in progress['history']))
        for kind in ['wpm', 'accuracy', 'errors']:
            image = self.client.get(f'/api/me/charts/{kind}.png?difficulty=beginner')
            self.assertEqual(image.status_code, 200)
            self.assertEqual(image.mimetype, 'image/png')
            self.assertTrue(image.data.startswith(b'\x89PNG\r\n\x1a\n'))
            self.assertEqual(image.headers['Cache-Control'], 'no-store')
        with patch('services.dictionary_service.fetch_provider', side_effect=fixture_definition):
            dictionary = self.client.get('/api/dictionary/typing').get_json()
        self.assertTrue(dictionary['definitions'][0]['definition'])
        run = self.client.get('/api/pipeline/runs/latest').get_json()
        self.assertEqual(len(run['stages']), 6)
        self.assertTrue(all('records_in' in stage and 'records_out' in stage for stage in run['stages']))

    def test_instructor_statistics_roster_history_and_csv(self):
        self.login('instructor')
        for page in ['/instructor/dashboard', '/instructor/classes', '/instructor/practice-texts']:
            self.assertEqual(self.client.get(page).status_code, 200)
        path = f'/api/classes/{self.class_id}'
        roster = self.client.get(path + '/members?per_page=100').get_json()
        self.assertGreater(roster['total'], 20)
        self.assertTrue(all('is_demo' in item for item in roster['items']))
        statistics = self.client.get(path + '/statistics').get_json()
        self.assertEqual(statistics['summary']['student_count'], roster['total'])
        self.assertIsInstance(statistics['summary']['wpm_variance'], (float, int))
        history = self.client.get(path + '/attempts?per_page=1').get_json()
        self.assertEqual(len(history['attempts']), 1)
        report = self.client.get(path + '/report.csv')
        self.assertEqual(report.status_code, 200)
        self.assertEqual(report.mimetype, 'text/csv')
        self.assertIn('attachment;', report.headers['Content-Disposition'])
        records = list(csv.DictReader(io.StringIO(report.get_data(as_text=True))))
        self.assertEqual(len(records), history['pagination']['total'])
        self.assertEqual(report.headers['Cache-Control'], 'no-store')
        rankings = self.client.get(path + '/leaderboard?difficulty=beginner').get_json()
        self.assertIn('benchmark', rankings)
        self.assertTrue(all('is_demo' in entry for entry in rankings['leaderboard']))

    def test_registration_enrollment_logout_and_private_resources(self):
        registration = self.write('post', '/api/users', {'full_name': 'Disposable New Student',
                                  'email': 'new.browser@example.com', 'password': PASSWORD})
        self.assertEqual(registration.status_code, 201)
        self.assertEqual(self.write('post', '/api/auth/login', {'email': 'new.browser@example.com', 'password': PASSWORD}).status_code, 200)
        enrollment = self.write('post', '/api/class-memberships', {'join_code': self.join_code})
        self.assertEqual(enrollment.status_code, 201, enrollment.get_json())
        self.assertEqual(self.client.get('/api/classes').get_json()['total'], 1)
        self.assertEqual(self.client.get('/api/me/progress').get_json()['summary']['total_attempts'], 0)
        self.assertEqual(self.write('post', '/api/auth/logout', {}).status_code, 204)
        for resource in ['/api/me/progress', '/api/me/charts/wpm.png', f'/api/classes/{self.class_id}/report.csv']:
            self.assertEqual(self.client.get(resource).status_code, 401)

    def test_practice_and_ranked_submission_results(self):
        self.login('student')
        with self.app.app_context():
            text_id = db.session.scalar(db.select(PracticeText.id).where(PracticeText.title == 'Browser Passage 01'))
        for mode in ['practice', 'ranked']:
            data = {'mode': mode, 'duration_seconds': 60, 'difficulty': 'beginner', 'class_id': self.class_id}
            if mode == 'practice':
                data['text_id'] = text_id
            start = self.write('post', '/api/attempts', data)
            self.assertEqual(start.status_code, 201, start.get_json())
            attempt = start.get_json()
            target = attempt['target_text']
            events = [{'seq': index + 1, 't_ms': (index + 1) * 100, 'type': 'char',
                       'char': ('!' if index == 1 else char)} for index, char in enumerate(target[:20])]
            # Deterministic server receipt only in this test, like existing attempt tests.
            with patch('routes.attempts.submission_received_at', return_value=datetime.fromisoformat(attempt['deadline_at'])):
                submitted = self.write('put', f"/api/attempts/{attempt['id']}", {'events': events})
            self.assertEqual(submitted.status_code, 200, submitted.get_json())
            result = self.client.get(f"/api/attempts/{attempt['id']}").get_json()
            self.assertEqual(result['status'], 'completed')
            self.assertGreater(result['wpm'], 0)
            self.assertEqual(result['errors'][0]['error_count'], 1)
            self.assertEqual(self.client.get(f"/results/{attempt['id']}").status_code, 200)

    def test_passage_create_edit_delete_and_archive(self):
        self.login('instructor')
        body = {'title': 'Disposable CRUD passage', 'content': 'A valid disposable typing passage.', 'difficulty': 'beginner'}
        created = self.write('post', '/api/practice-texts', body)
        self.assertEqual(created.status_code, 201)
        identifier = created.get_json()['id']
        body['title'] = 'Edited disposable passage'
        self.assertEqual(self.write('put', f'/api/practice-texts/{identifier}', body).status_code, 200)
        self.assertEqual(self.write('delete', f'/api/practice-texts/{identifier}').status_code, 204)
        self.assertEqual(self.client.get(f'/api/practice-texts/{identifier}').status_code, 404)
        used_id = self.write('post', '/api/practice-texts', body).get_json()['id']
        self.login('student')
        started = self.write('post', '/api/attempts', {'mode': 'practice', 'duration_seconds': 30,
                             'difficulty': 'beginner', 'text_id': used_id})
        self.assertEqual(started.status_code, 201)
        self.assertEqual(self.write('delete', f"/api/attempts/{started.get_json()['id']}").status_code, 204)
        self.login('instructor')
        archived = self.write('delete', f'/api/practice-texts/{used_id}')
        self.assertEqual(archived.status_code, 200, archived.get_json())
        self.assertFalse(archived.get_json()['is_active'])


if __name__ == '__main__':
    unittest.main()
