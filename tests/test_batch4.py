# TypeTrack CS-27 - Codex, for Jesse: presentation, authorization and diagrams.
import json
import unittest
import re
from datetime import timedelta
from pathlib import Path

from extensions import db
from models import PracticeText, PipelineRun, PipelineStageLog
from tests.analytics_helpers import AnalyticsTestCase
from tests.frontend_runtime import FrontendRuntime

ROOT = Path(__file__).resolve().parents[1]


class TestPresentation(unittest.TestCase):
    def setUp(self):
        self.js = FrontendRuntime()
        self.js.load('format.js')

    def tearDown(self):
        self.js.close()

    def test_precision_counts_signs_and_negative_zero(self):
        result = self.js.json("(()=>{const f=__mods['format.js'];return [f.wpm(12.3456),f.percent(98.7654),f.variance(1.23456),f.count(123),f.change(2.3456),f.change(-2.3456),f.change(-0.0001),f.wpm(-0),f.percent(0),f.count(0)];})()")
        self.assertEqual(result, ['12.3', '98.77%', '1.23', '123', '+2.3', '-2.3', '0.0', '0.0', '0.00%', '0'])
        self.assertEqual(self.js.json("[__mods['format.js'].wpm(1.15),__mods['format.js'].percent(1.005),__mods['format.js'].variance(0.005)]"),
                         ['1.2', '1.01%', '0.01'])

    def test_missing_nonfinite_and_non_numeric_are_unavailable(self):
        result = self.js.json("(()=>{const f=__mods['format.js'];return [null,undefined,'',false,'12',NaN,Infinity,-Infinity].map(v=>[f.wpm(v),f.percent(v),f.variance(v),f.count(v),f.change(v)]);})()")
        self.assertTrue(all(row == ['—'] * 5 for row in result))
        self.assertEqual(self.js.eval("__mods['format.js'].count(1.5)"), '—')

    def test_explicit_timezone_and_midnight_boundary(self):
        self.assertEqual(self.js.eval("__mods['format.js'].dateTime('2026-12-11T16:30:00+00:00')"),
                         '12 Dec 2026, 00:30:00 PHT (UTC+08:00)')
        self.assertEqual(self.js.eval("__mods['format.js'].dateTime('2026-12-12T00:30:00+08:00')"),
                         '12 Dec 2026, 00:30:00 PHT (UTC+08:00)')

    def test_ambiguous_invalid_missing_dates_are_not_reinterpreted(self):
        for value in [None, '', '2026-12-11T00:00:00', '2026-02-30T00:00:00Z', 'invalid']:
            with self.subTest(value=value):
                self.assertEqual(self.js.eval('__mods["format.js"].dateTime(' + json.dumps(value) + ')'), '—')

    def test_eligibility_and_available_reason(self):
        rows = [{'mode': 'practice', 'rank_eligible': False}, {'mode': 'ranked', 'rank_eligible': True},
                {'mode': 'ranked', 'rank_eligible': False, 'eligibility_reason': 'Accuracy below 90%'},
                {'mode': 'ranked', 'rank_eligible': False}, {}]
        result = self.js.json(json.dumps(rows) + '.map(__mods["format.js"].eligibility)')
        self.assertEqual(result, ['Not ranked (practice)', 'Eligible', 'Ineligible: Accuracy below 90%', 'Ineligible', '—'])

    def test_characters_distinguish_whitespace_and_unavailable(self):
        result = self.js.json(json.dumps([' ', '\t', '\n', '\r', '\x00', '\u200b', None, '', '<script>']) + '.map(__mods["format.js"].character)')
        self.assertEqual(result[:6], ['Space (U+0020)', 'Tab (U+0009)', 'Newline (U+000A)', 'Carriage return (U+000D)', '[U+0000]', '[U+200B]'])
        self.assertEqual(result[6:], ['Unavailable', 'Empty value (not a recorded gap)', '<script>'])
        self.assertEqual(self.js.json(json.dumps(['\u00ad', '\u061c', '\u2007']) + '.map(__mods["format.js"].character)'),
                         ['[U+00AD]', '[U+061C]', '[U+2007]'])

    def test_untrusted_character_text_uses_text_nodes(self):
        self.js.load('dom.js')
        self.js.eval("get('#table');__mods['dom.js'].table('#table',[['Actual',r=>__mods['format.js'].character(r.actual_char)]],[{actual_char:'<img src=x onerror=alert(1)>'}]);")
        self.assertEqual(self.js.eval("get('#table').children[0].children[1].children[0].children[0].children[0].textContent"), '<img src=x onerror=alert(1)>')
        self.assertEqual(self.js.eval("get('#table').children[0].children[1].children[0].children[0].children[0].children.length"), 0)

    def test_error_types_do_not_all_mean_session_expired(self):
        self.js.load('dom.js')
        for code, text in [('forbidden', 'You do not have permission'), ('class_not_found', 'Classroom not found'),
                           ('benchmark_not_found', 'Benchmark unavailable'), ('database_unavailable', 'Database operation unavailable')]:
            self.js.eval("get('#error');__mods['dom.js'].report('#error'," + json.dumps({'status': 403, 'code': code, 'message': text}) + ');')
            self.assertEqual(self.js.eval("get('#error').textContent"), text)
            self.assertNotIn('session expired', self.js.eval("get('#error').textContent"))

    def test_pipeline_empty_failure_and_error_states(self):
        for selector in ['refresh-pipeline', 'pipeline-status', 'pipeline-metrics', 'pipeline-stages', 'pipeline-times', 'pipeline-error']:
            self.js.eval('get(' + json.dumps('#' + selector) + ')')
        self.js.load('pipeline.js')
        self.js.run("fetchImpl=async()=>response({error:'No execution',code:'pipeline_run_not_found'},404);await __mods['pipeline.js'].initPipeline();")
        self.assertIn('No authorized pipeline run yet', self.js.eval("get('#pipeline-status').textContent"))
        self.assertEqual(self.js.eval("get('#pipeline-stages').children.length"), 0)
        self.js.run("fetchImpl=async()=>response({id:1,status:'failed',origin:'web',error_code:'invalid_events',error_message:'Rejected event stream',stages:[{ordinal:2,stage:'validate',status:'failed',records_in:1,records_out:0,error_count:1,runtime_ms:2},{ordinal:3,stage:'clean',status:'skipped',records_in:0,records_out:0,error_count:0,runtime_ms:0}]});await __mods['pipeline.js'].initPipeline();")
        self.assertIn('Rejected event stream', self.js.eval("get('#pipeline-error').textContent"))
        self.assertIn('Status: skipped', self.js.eval("get('#pipeline-stages').textContent"))
        self.assertEqual(self.js.eval("get('#pipeline-stages').children.length"), 2)


class TestBatch4Contracts(AnalyticsTestCase):
    def test_owner_same_session_statistics_csv_and_populated_leaderboard(self):
        identifier = self.result(mode='ranked', rank_eligible=True, is_demo=True, wpm='54.37', accuracy='96.12')
        self.result(mode='ranked', rank_eligible=False, wpm='99')
        self.result(mode='ranked', status='started')
        self.result(mode='ranked', rank_eligible=True, class_id=self.other_class_id, wpm='100')
        self.login('instructor')
        self.assertEqual(self.client.get(self.url('statistics')).status_code, 200)
        with self.client.get(self.url('report.csv'), buffered=True) as report:
            self.assertEqual(report.status_code, 200)
        result = self.get_json('leaderboard', {'difficulty': 'beginner'})
        self.assertEqual(len(result['leaderboard']), 1)
        self.assertEqual(result['leaderboard'][0]['wpm'], 54.37)
        self.assertTrue(result['leaderboard'][0]['is_demo'])
        self.assertEqual(result['leaderboard'][0]['student_id'], self.student_id)
        self.assertIsInstance(identifier, int)

    def test_leaderboard_anonymous_cross_owner_and_real_empty(self):
        self.assert_api_error(self.url('leaderboard'), 401, code='authentication_required')
        self.login('owner2')
        self.assert_api_error(self.url('leaderboard'), 404, code='class_not_found')
        self.login('instructor')
        result = self.get_json('leaderboard')
        self.assertEqual(result['leaderboard'], [])
        self.assertEqual(result['benchmark']['benchmark_key'], 'cs27-beginner')

    def test_custom_sort_across_pages_with_tie_and_utc_metadata(self):
        with self.app.app_context():
            identifiers = []
            for i in range(25):
                passage = PracticeText(created_by=self.instructor_id, title=f'Custom {i}',
                                       content='A valid custom passage for sorting.', difficulty='beginner',
                                       created_at=self.day + timedelta(days=365 + i // 2),
                                       updated_at=self.day + timedelta(days=365 + i // 2))
                db.session.add(passage)
                db.session.flush()
                identifiers.append(passage.id)
            db.session.commit()
        self.login('instructor')
        pages = [self.client.get('/api/practice-texts', query_string={'scope': 'owned', 'page': p, 'per_page': 10}).get_json() for p in (1, 2, 3)]
        combined = [item for page in pages for item in page['items']]
        self.assertEqual([item['id'] for item in combined[:25]], list(reversed(identifiers)))
        self.assertTrue(all(item['created_at'].endswith('+00:00') and item['updated_at'].endswith('+00:00') for item in combined))
        detail = self.client.get(f'/api/practice-texts/{identifiers[-1]}').get_json()
        self.assertEqual(detail['created_at'], combined[0]['created_at'])

    def test_architecture_one_source_and_mandatory_components(self):
        with self.client.get('/architecture') as response:
            self.assertEqual(response.status_code, 200)
            html = response.get_data(as_text=True)
        self.assertEqual(html.replace('\r\n', '\n'), (ROOT / 'docs/architecture.html').read_text(encoding='utf-8'))
        for term in ['TypeTrack System Architecture', 'Live', 'Inactive', 'Simulated', 'Planned',
                     'Student', 'Instructor', 'Hosting and delivery', 'Frontend', 'Python backend',
                     'class_memberships', 'character_errors', 'pipeline_stage_logs', 'dictionary_cache',
                     'GitHub', 'Render', 'HTTPS', 'SQLAlchemy', 'Free Dictionary API',
                     '1. Student completes', '2. Instructor manages', 'prefers-color-scheme',
                     'max-width:650px', 'Unfinished and unverified', 'development-mode SQLite']:
            with self.subTest(term=term):
                self.assertIn(term, html)

    def test_pipeline_diagram_and_stored_run_order_metadata(self):
        with self.app.app_context():
            run = PipelineRun(actor_id=self.student_id, origin='web', status='failed',
                              started_at=self.day, finished_at=self.day + timedelta(seconds=1),
                              error_code='invalid_events', error_message='Rejected event stream')
            db.session.add(run)
            db.session.flush()
            for ordinal, name in enumerate(['acquire', 'validate', 'clean', 'process', 'store', 'serve'], 1):
                db.session.add(PipelineStageLog(run_id=run.id, stage=name, ordinal=ordinal,
                               status='done' if ordinal == 1 else 'failed' if ordinal == 2 else 'skipped',
                               records_in=1 if ordinal <= 2 else 0, records_out=1 if ordinal == 1 else 0,
                               error_count=1 if ordinal == 2 else 0, runtime_ms=1 if ordinal <= 2 else 0))
            db.session.commit()
        self.login()
        data = self.client.get('/api/pipeline/runs/latest').get_json()
        self.assertEqual(data['error_code'], 'invalid_events')
        self.assertTrue(data['started_at'].endswith('+00:00'))
        self.assertEqual([s['ordinal'] for s in data['stages']], list(range(1, 7)))
        self.assertEqual([s['status'] for s in data['stages']], ['done', 'failed'] + ['skipped'] * 4)
        html = self.client.get('/pipeline').get_data(as_text=True)
        for name in ['Acquire', 'Validate', 'Clean', 'Process', 'Store', 'Serve', 'Pipeline / Diagnostics', 'skipped']:
            self.assertIn(name, html)

    def test_documentation_pipeline_flowcharts_match(self):
        diagrams = []
        for filename in ['README.md', 'docs/pipeline.md']:
            source = (ROOT / filename).read_text(encoding='utf-8')
            diagrams.append(next(body.strip() for body in re.findall(r'```mermaid\n(.*?)```', source, re.S)
                                 if '1 Acquire: authorized submission' in body))
        self.assertEqual(*diagrams)
        for term in ['invalid stream', 'rollback', 'skipped', 'Separate dictionary lookup']:
            self.assertIn(term, diagrams[0])

    def test_shared_catalog_is_not_class_assignment_and_class_access_stays_enforced(self):
        with self.app.app_context():
            other = PracticeText(created_by=self.instructor_id, title='Shared passage',
                                 content='This active passage belongs to the shared catalog.', difficulty='beginner')
            db.session.add(other)
            db.session.commit()
            text_id = other.id
        self.login('other')  # Not enrolled in the instructor's class.
        self.assertEqual(self.client.get(f'/api/practice-texts/{text_id}').status_code, 200)
        token = self.client.get('/api/auth/csrf').get_json()['csrf_token']
        response = self.client.post('/api/attempts', json={'mode': 'practice', 'difficulty': 'beginner',
                                    'text_id': text_id, 'class_id': self.class_id, 'duration_seconds': 30},
                                    headers={'X-CSRFToken': token})
        self.assertEqual(response.status_code, 404)


if __name__ == '__main__':
    unittest.main()
