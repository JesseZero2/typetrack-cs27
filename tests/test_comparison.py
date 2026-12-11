# TypeTrack CS-27 - Codex, for Jesse: common scoring contract and honest evidence.
import json
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

from app import create_app
from extensions import db
from services.comparison_service import get_comparison_evidence
from services.scoring import calculate_scores

ROOT = Path(__file__).resolve().parents[1]


class TestEngineeredScoringContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = json.loads((ROOT / 'ai-slop/scoring-cases.json').read_text(encoding='utf-8'))

    def test_common_valid_cases(self):
        for case in self.cases['valid']:
            with self.subTest(case=case['name']):
                result = calculate_scores(*case['inputs'])
                self.assertEqual(result['wpm'], Decimal(case['wpm']))
                self.assertEqual(result['accuracy'], Decimal(case['accuracy']))
                self.assertEqual(result['incorrect_chars'], case['incorrect_chars'])
                for key, value in zip(('total_keystrokes', 'correct_keystrokes', 'correct_final_chars'), case['inputs']):
                    self.assertEqual(result[key], value)

    def test_common_invalid_cases(self):
        for values in self.cases['invalid']:
            with self.subTest(inputs=values), self.assertRaises(ValueError):
                calculate_scores(*values)

    def test_baseline_comparison_requires_genuine_output(self):
        provenance = json.loads((ROOT / 'ai-slop/provenance.json').read_text(encoding='utf-8'))
        if provenance['status'] == 'generation_pending':
            self.skipTest('Genuine baseline output and isolated adapter pending; no baseline result claimed.')
        self.fail('Add the isolated baseline adapter and actual comparable results before closing this evidence gap.')


class TestComparisonPage(unittest.TestCase):
    def setUp(self):
        self.app = create_app({'TESTING': True, 'SECRET_KEY': 'test-only-secret',
                               'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:'})
        self.client = self.app.test_client()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.engine.dispose()

    def test_public_page_has_ten_criteria_and_four_honest_pending_slots(self):
        response = self.client.get('/compare')
        self.assertEqual(response.status_code, 200)
        page = response.get_data(as_text=True)
        for row in get_comparison_evidence()['criteria']:
            self.assertIn(row['criterion'], page)
        self.assertEqual(page.count('class="evidence-slot"'), 4)
        self.assertIn('1440 × 900', page)
        self.assertIn('390 × 844', page)
        self.assertIn('no generated output', page)
        self.assertNotIn('<iframe', page)
        # Header branding is legitimate; pending comparison evidence must not
        # emit invented screenshots inside the actual page content.
        content = page.split('<main id="content"', 1)[1].split('</main>', 1)[0]
        self.assertNotIn('<img', content)

    def test_untrusted_evidence_is_autoescaped(self):
        evidence = get_comparison_evidence()
        evidence['criteria'][0]['engineered'] = '<script>alert("x")</script>'
        with patch('typetrack_ui.get_comparison_evidence', return_value=evidence):
            page = self.client.get('/compare').get_data(as_text=True)
        self.assertNotIn('<script>alert(', page)
        self.assertIn('&lt;script&gt;', page)

    def test_baseline_sources_are_outside_public_routes(self):
        for path in ('/ai-slop/prompt.txt', '/ai-slop/raw-output.txt',
                     '/typetrack-assets/../ai-slop/prompt.txt'):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 404)

    def test_provenance_does_not_invent_generation(self):
        provenance = json.loads((ROOT / 'ai-slop/provenance.json').read_text(encoding='utf-8'))
        self.assertFalse(provenance['historical_first_version'])
        for field in ('generated_on', 'generator', 'output_sha256', 'raw_output_file', 'comparison_results'):
            self.assertIsNone(provenance[field])
        self.assertFalse((ROOT / 'ai-slop/raw-output.txt').exists())


if __name__ == '__main__':
    unittest.main()
