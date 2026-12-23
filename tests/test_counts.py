import io
import runpy
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
audit = runpy.run_path(str(ROOT / '.agents/skills/research-to-journal/scripts/check_counts.py'))['audit']

class TestAudit(unittest.TestCase):
    def check(self, rows):
        return list(audit(io.StringIO('location,key,n,total,pct\n' + rows)))

    def test_example(self):
        with (ROOT / 'examples/counts.csv').open() as f:
            issues = list(audit(f))
        self.assertEqual(len(issues), 2)
        self.assertIn('60.00000%', issues[0])
        self.assertIn('18/30', issues[1])

    def test_rounding(self):
        self.assertEqual(self.check('A,x,1,3,33.3%\nB,y,2,3,67'), [])

    def test_invalid(self):
        self.assertEqual(len(self.check('A,x,0,0,0\nA,y,9,1,90')), 2)

    def test_empty(self):
        self.assertEqual(self.check(''), ['no data rows'])
