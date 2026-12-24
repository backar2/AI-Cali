import unittest
from ai_cali import review


class CitationFeedbackTests(unittest.TestCase):
    def test_null_is_not_evidence_of_absence_or_ambiguity(self):
        for source, status in [('start\nexact', 'corrected'), ('start', 'blocked'), ('exact\nexact', 'blocked')]:
            task = dict(kind='citation', quote='exact', sources={'doc': source})
            result = review(dict(task=task, proposal=None))
            self.assertEqual(result['findings'], ['No citation location supplied; existence and uniqueness are not established by this answer.'])
            self.assertEqual(result['status'], status)
            self.assertEqual(result['verified'], status == 'corrected')
            if status == 'blocked':
                self.assertIsNone(result['answer'])
