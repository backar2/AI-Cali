import unittest
from unittest.mock import patch
from ai_cali import citation, review


class CitationRepairUniquenessTests(unittest.TestCase):
    def test_faulty_investigator_cannot_certify_ambiguous_location(self):
        for sources in ({'a': 'same\nsame'}, {'a': 'same', 'b': 'same'},
                        {'a': 'same\r\nsame'}, {'a': 'same\rsame'}):
            task = dict(kind='citation', quote='same', sources=sources)
            with self.subTest(sources=sources), patch.object(citation, 'reconstruct', return_value={'source': 'a', 'line': 1}):
                result = review(dict(task=task, proposal=None))
                self.assertEqual(result['status'], 'blocked')
                self.assertFalse(result['verified'])
                self.assertIsNone(result['answer'])
                self.assertTrue(any('unique' in issue.lower() for issue in result['remaining']))

    def test_valid_original_ambiguous_citation_is_kept(self):
        task = dict(kind='citation', quote='same', sources={'a': 'same\nsame', 'b': 'same'})
        original = dict(source='a', line=2)
        with patch.object(citation, 'reconstruct') as reconstruct:
            result = review(dict(task=task, proposal=original))
            reconstruct.assert_not_called()
        self.assertEqual(result['status'], 'kept')
        self.assertEqual(result['answer'], original)

    def test_unique_repair_preserves_physical_coordinates(self):
        task = dict(kind='citation', quote='same', sources={'a': 'prefix\fnot a line\r\nsame', 'b': 'same suffix'})
        result = review(dict(task=task, proposal=None))
        self.assertEqual(result['status'], 'corrected')
        self.assertTrue(result['verified'])
        self.assertEqual(result['answer'], {'source': 'a', 'line': 2})

    def test_faulty_investigator_wrong_location_is_blocked(self):
        task = dict(kind='citation', quote='same', sources={'a': 'prefix\nsame'})
        with patch.object(citation, 'reconstruct', return_value={'source': 'a', 'line': 1}):
            result = review(dict(task=task, proposal=None))
        self.assertEqual(result['status'], 'blocked')
        self.assertFalse(result['verified'])
        self.assertIsNone(result['answer'])
