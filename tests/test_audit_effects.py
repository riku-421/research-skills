"""Fictional M32 consistency checks."""
from contextlib import redirect_stderr, redirect_stdout
import io
from pathlib import Path
import sys
import tempfile
import unittest

BASE = Path(__file__).resolve().parents[1] / '.agents/skills/research-to-journal'
sys.path.insert(0, str(BASE / 'scripts'))
import audit_effects as effects

HEADER = 'key,role,location,measure,level,estimate,lower,upper\n'
SOURCE = 'A,source,表一,RR,95,1.255,0.851,1.925\n'
REPORT = 'A,report,摘要,RR,95,1.26,0.85,1.93\n'


def check(rows):
    return effects.audit(io.StringIO(HEADER + rows))


class AuditEffects(unittest.TestCase):
    def test_decimal_rounding(self):
        self.assertEqual(check(REPORT + SOURCE + REPORT.replace('摘要', '主图')), (2, []))
        data = ('B,source,Table,MD,95,-1.235,-2.347,0.813\n'
                'B,report,Figure,MD,95,-1.24,-2.35,0.81\n')
        self.assertEqual(check(data), (1, []))

    def test_no_majority_vote(self):
        bad = REPORT.replace('1.26', '0.90')
        checked, issues = check(SOURCE + bad + bad.replace('摘要', '正文'))
        self.assertEqual((checked, len(issues)), (2, 2))
        for item, location in zip(issues, ('摘要', '正文')):
            for token in ('A', '表一', location, 'estimate', '方向相反'):
                self.assertIn(token, item)

    def test_measure_level_and_bounds(self):
        for old, new, field in [('RR', 'OR', 'measure'), ('95', '90', 'level'),
                                ('0.85', '0.88', 'lower'), ('1.93', '1.92', 'upper')]:
            with self.subTest(field=field):
                self.assertIn(field, check(SOURCE + REPORT.replace(old, new))[1][0])

    def test_source_count(self):
        for rows, expected in [(SOURCE, '缺少 report'), (REPORT, 'source 数量 0'),
                               (SOURCE * 2 + REPORT, 'source 数量 2')]:
            checked, issues = check(rows)
            self.assertEqual(checked, 0)
            self.assertIn(expected, issues[0])

    def test_precision_alerts(self):
        rows = SOURCE + REPORT.replace('1.26', '1.2550')
        self.assertIn('精度高于', check(rows)[1][0])
        rows = SOURCE.replace('0.851', '0.999') + REPORT.replace('0.85', '1.00')
        self.assertIn('无效应值', check(rows)[1][0])

    def test_invalid_bounds(self):
        for value in ('0', '-1', '2.0'):
            checked, issues = check(SOURCE + REPORT.replace('0.85', value))
            self.assertEqual(checked, 0)
            self.assertIn('lower', issues[0])

    def test_malformed(self):
        for raw in ('', HEADER, REPORT + 'x\n', SOURCE.replace('RR', 'beta'),
                    SOURCE.replace('source', 'test'), SOURCE.replace('95', '.95'),
                    REPORT.replace('1.26', 'NaN'), REPORT.replace('摘要', '')):
            with self.assertRaises(ValueError):
                effects.audit(io.StringIO(HEADER + raw))

    def test_cli_codes_and_bom(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'values.csv'
            for rows, code in [(SOURCE + REPORT, 0), (REPORT, 1), ('bad\n', 2)]:
                path.write_text(HEADER + rows, encoding='utf-8-sig')
                before = path.read_bytes()
                with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                    self.assertEqual(effects.main([str(path)]), code)
                self.assertEqual(path.read_bytes(), before)
                self.assertEqual(list(path.parent.iterdir()), [path])


if __name__ == '__main__':
    unittest.main()
