# TypeTrack - CS-27
# Developer: Codex, for Jesse
# Activity: Isolated frontend contract and JavaScript regressions

import shutil
import subprocess
import unittest
from pathlib import Path

from extensions import db
from models import User, ClassMembership
from tests.analytics_helpers import AnalyticsTestCase


ROOT = Path(__file__).resolve().parents[1]


class TestFrontendContracts(AnalyticsTestCase):
    def test_homepage_uses_real_keyboard_module(self):
        response = self.client.get('/')
        html = response.get_data(as_text=True)
        self.assertIn('type="module" src="/typetrack-assets/js/keyboard.js"', html)
        self.assertNotIn("type = 'module'", html)
        with self.client.get('/typetrack-assets/js/keyboard.js') as asset:
            self.assertEqual(asset.status_code, 200)

    def test_benchmark_metadata_and_protection(self):
        self.login('instructor')
        result = self.client.get('/api/practice-texts?mode=ranked').get_json()
        self.assertEqual(len(result['items']), 3)
        for item in result['items']:
            self.assertEqual(item['benchmark_revision'], 1)
            self.assertEqual(item['benchmark_key'], 'cs27-' + item['difficulty'])
            detail = self.client.get('/api/practice-texts/' + str(item['id'])).get_json()
            self.assertEqual(detail['benchmark_key'], item['benchmark_key'])
        token = self.client.get('/api/auth/csrf').get_json()['csrf_token']
        response = self.client.put(
            '/api/practice-texts/' + str(self.benchmarks['beginner']),
            json={'title': 'Changed'}, headers={'X-CSRFToken': token}
        )
        self.assertEqual(response.status_code, 409)

    def test_roster_demo_metadata_and_second_page(self):
        with self.app.app_context():
            for number in range(21):
                student = User(full_name=f'Fixture {number}', email=f'fixture{number}@example.com',
                               password_hash=self.password_hash, role='student', is_demo=True)
                db.session.add(student)
                db.session.flush()
                db.session.add(ClassMembership(class_id=self.class_id, student_id=student.id))
            db.session.commit()
        self.login('instructor')
        result = self.client.get(self.url('members') + '?page=2').get_json()
        self.assertEqual(result['total'], 22)
        self.assertEqual(len(result['items']), 2)
        for item in result['items']:
            self.assertEqual(set(item), {'student_id', 'full_name', 'is_demo'})
            self.assertTrue(item['is_demo'])


class TestFrontendJavaScript(unittest.TestCase):
    """Node checks actual modules with a small DOM double; these are not browser checks."""

    def run_check(self, name):
        executable = shutil.which('node')
        if not executable:
            self.skipTest('Node.js unavailable; JavaScript functional checks require Node')
        result = subprocess.run(
            [executable, '--experimental-vm-modules', 'tests/frontend_checks.mjs', name],
            cwd=ROOT, text=True, encoding='utf-8', capture_output=True
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_javascript_syntax(self):
        executable = shutil.which('node')
        if not executable:
            self.skipTest('Node.js unavailable')
        for path in sorted((ROOT / 'typetrack_ui/static/js').glob('*.js')):
            with self.subTest(module=path.name):
                result = subprocess.run([executable, '--input-type=module', '--check'],
                                        input=path.read_text(encoding='utf-8'),
                                        capture_output=True, text=True, encoding='utf-8')
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_complete_paginated_lists(self):
        self.run_check('lists')

    def test_csrf_and_session_errors_never_replay_writes(self):
        self.run_check('security')

    def test_results_and_pipeline_contracts(self):
        self.run_check('contracts')

    def test_latest_progress_filter_wins(self):
        self.run_check('stale')

    def test_paginated_class_roster_and_passage_consumers(self):
        self.run_check('consumers')

    def test_accessible_empty_and_expired_states(self):
        self.run_check('states')

    def test_keyboard_loaded_before_module(self):
        self.run_check('keyboard')

    def test_target_limit_backspaces_and_sequence(self):
        self.run_check('typing')

    def test_invalid_recovered_events_cannot_submit(self):
        self.run_check('recovery')


if __name__ == '__main__':
    unittest.main()
