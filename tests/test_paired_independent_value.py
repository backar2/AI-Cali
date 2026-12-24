import unittest
from itertools import product
from ai_cali import review
from ai_cali.paired import inspect


class PairedIndependentValueTests(unittest.TestCase):
    def test_value_diagnosis_independent_of_draft_counts(self):
        task = dict(kind='paired', both_success=300, old_only_success=35,
                    new_only_success=45, neither_success=20,
                    saving_per_avoided=12, loss_per_introduced=18, total_cost=80)
        for a, b, net in product((44, 45, 46), (34, 35, 36), (-176, -170, -164)):
            with self.subTest(a=a, b=b, net=net):
                draft = dict(avoided=a, introduced=b, net=net)
                findings, _ = inspect(task, draft)
                self.assertEqual(any('Reported net' in f for f in findings), net != -170)
                result = review(dict(task=task, proposal=draft))
                self.assertTrue(result['verified'])
                self.assertEqual(result['answer'], dict(avoided=45, introduced=35, net=-170))
                self.assertEqual(result['status'], 'kept' if draft == result['answer'] else 'corrected')

    def test_exhaustive_small_value_balances(self):
        for a, b, saving, loss, cost in product(range(4), range(4), range(3), range(3), range(2)):
            task = dict(kind='paired', both_success=1, old_only_success=b,
                        new_only_success=a, neither_success=0,
                        saving_per_avoided=saving, loss_per_introduced=loss, total_cost=cost)
            net = a*saving-b*loss-cost
            for da, db, dn in ((0,0,0), (1,1,0), (0,1,1), (1,0,-1)):
                draft = dict(avoided=a+da, introduced=b+db, net=net+dn)
                findings, _ = inspect(task, draft)
                self.assertEqual(any('Reported net' in f for f in findings), dn != 0)
                result = review(dict(task=task, proposal=draft))
                self.assertTrue(result['verified'])
                self.assertEqual(result['answer'], dict(avoided=a, introduced=b, net=net))
