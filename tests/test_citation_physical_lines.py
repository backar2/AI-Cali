import ast
import unittest
from ai_cali import review


class CitationPhysicalLinesTests(unittest.TestCase):
    def test_python_source_coordinates(self):
        for ending in ('\n', '\r\n', '\r'):
            for char in ('\f', '\v', '\x85', '\u2028', '\u2029', '\x1c', '\x1d', '\x1e'):
                with self.subTest(ending=ending, char=char):
                    source = '# first' + char + 'comment' + ending + 'x = 1'
                    line = ast.parse(source).body[0].lineno
                    self.assertEqual(line, 2)
                    task = dict(kind='citation', quote='x = 1', sources={'a.py': source})
                    for proposed, status in ((2, 'kept'), (3, 'corrected')):
                        result = review(dict(task=task, proposal=dict(source='a.py', line=proposed)))
                        self.assertEqual(result['status'], status)
                        self.assertTrue(result['verified'])
                        self.assertEqual(result['answer'], dict(source='a.py', line=line))

    def test_non_newline_character_inside_quote(self):
        quote = '# first\fcomment'
        task = dict(kind='citation', quote=quote, sources={'a.py': quote + '\npass'})
        result = review(dict(task=task, proposal=dict(source='a.py', line=1)))
        self.assertEqual(result['status'], 'kept')

    def test_physical_line_endings_not_allowed_in_quote(self):
        for quote in ('a\nb', 'a\rb', 'a\r\nb', 'a\n'):
            task = dict(kind='citation', quote=quote, sources={'a': quote})
            self.assertEqual(review(dict(task=task, proposal=dict(source='a', line=1)))['status'], 'blocked')
