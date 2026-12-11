# TypeTrack CS-27 - Codex, for Jesse: contracts and academic documentation integrity.
import re
import unittest
from pathlib import Path

from app import create_app
from extensions import db

ROOT = Path(__file__).resolve().parents[1]


class TestAcademicDocumentation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.readme = (ROOT / 'README.md').read_text(encoding='utf-8')

    def test_seventeen_sections_in_required_order(self):
        headings = re.findall(r'^#{1,2} (\d+)\. (.+)$', self.readme, re.M)
        self.assertEqual([int(n) for n, _ in headings], list(range(1, 18)))
        required = ['TypeTrack', 'Problem', 'Features', 'Tech Stack', 'Architecture',
                    'Pipeline', 'Topics', 'RESTful API', 'External APIs', 'Installation',
                    'Environment', 'Database', 'Testing', 'Deployment', 'Comparison',
                    'AI Usage', 'Contributors']
        for (_, title), keyword in zip(headings, required):
            self.assertIn(keyword, title)

    def test_pipeline_diagram_identical_to_guide(self):
        def flow(text):
            return next(block for block in re.findall(r'```mermaid\n(.*?)```', text, re.S)
                        if block.startswith('flowchart LR'))
        guide = (ROOT / 'docs/pipeline.md').read_text(encoding='utf-8')
        self.assertEqual(flow(self.readme), flow(guide))

    def test_all_twenty_nine_registered_operations_documented(self):
        app = create_app({'TESTING': True, 'SECRET_KEY': 'test-only-secret',
                          'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:'})
        try:
            operations = set()
            for rule in app.url_map.iter_rules():
                if not rule.rule.startswith('/api/'):
                    continue
                path = re.sub(r'<int:\w+>', '{id}', rule.rule)
                path = re.sub(r'<(\w+)>', r'{\1}', path)
                for method in rule.methods - {'HEAD', 'OPTIONS'}:
                    operations.add((method, path))
            table = self.readme.split('## 8. RESTful API', 1)[1].split('### Student progress', 1)[0]
            documented = set(re.findall(r'^\| (GET|POST|PUT|DELETE) \| `([^`]+)` \|', table, re.M))
            self.assertEqual(len(operations), 29)
            self.assertEqual(documented, operations)
        finally:
            with app.app_context():
                db.session.remove()
                db.engine.dispose()

    def test_environment_example_and_module_list_stay_consistent(self):
        example = (ROOT / '.env.example').read_text(encoding='utf-8')
        for key in re.findall(r'^(\w+)=', example, re.M):
            self.assertIn('`' + key + '`', self.readme)
        for line in (ROOT / 'requirements.txt').read_text(encoding='utf-8').splitlines():
            if line.strip():
                self.assertIn(line, self.readme)

    def test_local_markdown_links_point_to_existing_files(self):
        for target in re.findall(r'\]\(([^)]+)\)', self.readme):
            if target.startswith(('https://', 'http://', '#', '/')):
                continue
            with self.subTest(target=target):
                self.assertTrue((ROOT / target.split('#')[0]).exists(), target)

    def test_all_syllabus_concepts_and_confirmed_contributor_are_mapped(self):
        mapping = self.readme.split('## 7. Course Topics Map', 1)[1].split('## 8.', 1)[0]
        for concept in ('Input handling', '// and %', '**', 'if-elif-else',
                        'while, for, break and continue', 'Lists, tuples and dictionaries',
                        'Sets', 'try/except/else/finally', 'Recursion', 'Constructors',
                        'Protected and private', 'Inheritance', 'Polymorphism', 'Git and GitHub'):
            self.assertIn(concept, mapping)
        self.assertIn('https://github.com/adolfojohn29-blip', self.readme)
        self.assertIn('No verified historical', (ROOT / 'docs/comparison.json').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
