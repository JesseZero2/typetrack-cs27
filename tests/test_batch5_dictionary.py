# TypeTrack CS-27 - Codex, for Jesse. Bounded recursion in real provider normalization.
import unittest
from unittest.mock import patch

from services.dictionary_service import (
    iter_definition_records, normalize_provider_payload,
    DictionaryServiceError
)
from services.analytics_filters import parse_record_id, MAX_RECORD_ID
from exceptions import ApiError
from tests.analytics_helpers import AnalyticsTestCase


class TestDictionaryRecursion(unittest.TestCase):
    def entry(self):
        return {'word': 'hello', 'phonetic': '/hello/', 'meanings': [
            {'partOfSpeech': 'noun', 'definitions': [{'definition': 'A greeting.'}, {'definition': 'A salutation.'}]},
            {'partOfSpeech': 'verb', 'definitions': [{'definition': 'To greet.'}, {'definition': 'Extra.'}]}
        ]}

    def test_real_recursive_tree_preserves_order(self):
        records = list(iter_definition_records(self.entry()))
        self.assertEqual([x['part_of_speech'] for x in records], ['noun', 'noun', 'verb', 'verb'])
        self.assertEqual(records[-1]['definition'], 'Extra.')

    def test_leaf_base_case(self):
        self.assertEqual(list(iter_definition_records({'definition': ' A greeting. '}, (), 'noun')),
                         [{'part_of_speech': 'noun', 'definition': 'A greeting.'}])

    def test_empty_and_invalid_branches(self):
        for node in [None, [], '', {}, {'meanings': 'wrong'}, {'meanings': [None, [], {'partOfSpeech': 'noun', 'definitions': 'wrong'}]}]:
            with self.subTest(node=node):
                self.assertEqual(list(iter_definition_records(node)), [])

    def test_schema_depth_protection(self):
        with self.assertRaises(ValueError):
            list(iter_definition_records(self.entry(), ('meanings',) * 100))
        cycle = {'meanings': [], 'partOfSpeech': 'noun'}
        cycle['meanings'].append(cycle)
        self.assertEqual(list(iter_definition_records(cycle)), [])

    def test_malformed_deep_definition_is_not_harvested(self):
        node = {'word': 'hello', 'meanings': [{'partOfSpeech': 'noun', 'definitions': [[{'definition': 'Wrong nesting'}]]}]}
        with self.assertRaises(DictionaryServiceError):
            normalize_provider_payload('hello', [node])

    def test_normalizer_keeps_limit_deduplication_and_length(self):
        entry = self.entry()
        entry['meanings'][0]['definitions'].insert(0, {'definition': 'A greeting.'})
        result = normalize_provider_payload('hello', [entry])
        self.assertEqual(len(result['definitions']), 3)
        self.assertEqual([d['definition'] for d in result['definitions']], ['A greeting.', 'A salutation.', 'To greet.'])
        entry['meanings'] = [{'partOfSpeech': 'n' * 100, 'definitions': [{'definition': 'd' * 1200}]}]
        result = normalize_provider_payload('hello', [entry])
        self.assertEqual(len(result['definitions'][0]['definition']), 1000)
        self.assertEqual(len(result['definitions'][0]['part_of_speech']), 40)

    def test_portable_id_limit_is_same_boundary(self):
        self.assertEqual(MAX_RECORD_ID, 2147483647)
        self.assertEqual(parse_record_id(str(MAX_RECORD_ID)), MAX_RECORD_ID)
        with self.assertRaises(ApiError):
            parse_record_id(str(MAX_RECORD_ID + 1))


class TestRecursiveDictionaryIntegration(AnalyticsTestCase):
    def test_api_provider_normalization_cache_and_scoping(self):
        self.login()
        raw = [TestDictionaryRecursion().entry()]
        with patch('services.dictionary_service.requests.get') as get:
            get.return_value.status_code = 200
            get.return_value.json.return_value = raw
            response = self.client.get('/api/dictionary/hello')
            self.assertEqual(response.status_code, 200)
            self.assertEqual(len(response.get_json()['definitions']), 3)
            self.assertFalse(response.get_json()['cached'])
            self.assertEqual(self.client.get('/api/dictionary/hello').status_code, 200)
            self.assertEqual(get.call_count, 1)
