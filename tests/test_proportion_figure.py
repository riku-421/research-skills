"""Fictional M33 studies. No private data, network or third-party packages."""
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree as ET

SCRIPTS = Path(__file__).resolve().parents[1] / '.agents/skills/research-to-journal/scripts'
sys.path.insert(0, str(SCRIPTS))
import proportion_figure as plot

HEADER = 'study_id,label,n,total,lower_pct,upper_pct,source\n'
ROW = 'A,East,1,4,1.2,78,private-table-3\n'


def draw(body):
    return plot.render(io.StringIO(HEADER + body), 'Test & <title>', '95% CI')


class Proportions(unittest.TestCase):
    def test_scale_and_endpoints(self):
        svg = draw('B,First,0,7,0,50,s1\n' + ROW + 'C,Last,2,2,30,100,s3\n')
        root = ET.fromstring(svg)
        x0, x25, x100 = [float(c.get('cx')) for c in root.findall('.//{*}circle')]
        self.assertGreater(x100, x0)
        self.assertAlmostEqual((x25 - x0) / (x100 - x0), 0.25)
        for word in ['25.00', '0.00', '100.00', '1 / 4', '1.2 – 78', '95% CI']:
            self.assertIn(word, svg)
        for word in ['private-table-3', 'Reference =', '<script>']:
            self.assertNotIn(word, svg)

    def test_labels(self):
        label = '示例社区' * 8
        svg = draw(f'B,{label},5,10,30,70,Table1\nC,<script>&,5,10,30,70,Table2\n')
        root = ET.fromstring(svg)
        self.assertNotIn('<script>', svg)
        self.assertIn('&lt;script&gt;&amp;', svg)
        self.assertIn('Test &amp; &lt;title&gt;', svg)
        first = root.find('{*}g')
        texts = [t.text for t in first.findall('{*}text')]
        self.assertEqual(''.join(texts[:-3]), label)
        self.assertGreater(len(texts), 4)

    def test_percent_precision(self):
        self.assertIn('33.3333', draw('A,East,1,3,33.3333,33.3334,t\n'))
        self.assertIn('&lt;0.01', draw('A,East,1,100000,0,1,t\n'))
        self.assertIn('&gt;99.99', draw('A,East,99999,100000,98,100,t\n'))

    def test_reject_unusable_inputs(self):
        for row in ['', ROW + 'ａ,West,1,4,0,80,x', ROW + 'B,EAST,2,4,20,80,x',
                    'A,Name,1,4,20,40', 'A,,1,4,20,40,x', 'A,Name,1,4,20,40,',
                    'A,Name,1,4,20,40,NR', 'A,Na\x01me,1,4,20,40,x', ',Name,1,4,20,40,x']:
            with self.subTest(row=row), self.assertRaises(ValueError):
                draw(row)
        for counts in ['0,0,0,1', '-1,10,0,1', '2,1,0,100', '1.0,5,0,100',
                       '2,4,0.2,0.8', '2,4,-5,66', '2,4,0,101', '1,2,51,90',
                       '1,2,50,50', '1,2,90,10', '1,2,0,inf', '1,2,nan,70',
                       '1,2,0.0000001,89', '1,2,0,9e1']:
            with self.subTest(counts=counts), self.assertRaises(ValueError):
                draw(f'A,Name,{counts},x')
        for data in ['header\n' + ROW, HEADER + ROW]:
            with self.assertRaises(ValueError):
                plot.render(io.StringIO(data), 'Test', '' if data.startswith('study') else 'CI')

    def test_cli_exclusive_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, dst = Path(tmp) / 'fake.csv', Path(tmp) / 'figure.svg'
            command = [sys.executable, '-B', plot.__file__, str(src), str(dst),
                       '--title', 'Demo', '--interval', '95% CI']
            src.write_text(HEADER, encoding='utf-8')
            self.assertNotEqual(subprocess.run(command, capture_output=True).returncode, 0)
            self.assertFalse(dst.exists())
            src.write_text(HEADER + ROW, encoding='utf-8-sig')
            subprocess.run(command, check=True)
            ET.parse(dst)
            self.assertNotIn(str(src), dst.read_text(encoding='utf-8'))
            dst.write_bytes(b'original')
            self.assertNotEqual(subprocess.run(command, capture_output=True).returncode, 0)
            self.assertEqual(dst.read_bytes(), b'original')


if __name__ == '__main__':
    unittest.main()
