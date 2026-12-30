"""Fictional local edits, with no patient details."""
import csv
import io
from pathlib import Path
import sys
import unittest

BASE = Path(__file__).resolve().parents[1] / '.agents/skills/research-to-journal'
sys.path.insert(0, str(BASE/'scripts'))
import check_revision as edits


def check(*rows):
    data = io.StringIO()
    csv.writer(data).writerows([edits.HEADER, *rows])
    data.seek(0)
    return edits.audit(data)


class RevisionTest(unittest.TestCase):
    def test_mixed(self):
        self.assertEqual(check(['P1', '差值 −２.０，P＜０.０１', 'MD -2.0, P < 0.01', ''],
                               ['P2', 'A≥12%\nB', 'A >= 12% B', 'A|B']), (2, []))

    def test_changes(self):
        for a, b in [('1.20','1.2'),('12%','12'),('2/40','40/2'),('−3','3'),
                     ('P<0.05','P>0.05'), ('1e-3','1e3'),('4/10','4/11'),
                     ('P < .05', 'P > .05'), ('.5 mg', '5 mg')]:
            with self.subTest(a=a,b=b):
                self.assertTrue(check(['A1',a,b,''])[1])

    def test_protected(self):
        count, flags = check(['R1','may improve','will improve','may|unknown'],
                             ['R2','a a','a','a'], ['R3','','new',''], ['R4','old','',''])
        self.assertEqual(count, 4)
        self.assertEqual([x[0] for x in flags], ['R1','R1','R2','R3','R4'])
        self.assertNotIn('unknown', str(flags))

    def test_bad_input(self):
        for args in [[], [['x','a']], [['','a','b','']], [['a','','','']],
                     [['a','x','x','x|']], [['a','a','b','']]*2]:
            with self.assertRaises(ValueError):
                check(*args)
        with self.assertRaises(ValueError):
            edits.audit(io.StringIO('wrong\n'))
