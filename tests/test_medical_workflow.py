"""Use the public, fictional examples as end-to-end CLI fixtures."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / '.agents/skills/research-to-journal'
GUIDE = (BASE / 'references/medical-manuscript.md').read_text(encoding='utf8')
SAMPLES = dict(re.findall(r'\*\*(\w+\.csv)\*\*[^\n]*\n\n```csv\n(.*?)```', GUIDE, re.S))


class MedicalWorkflow(unittest.TestCase):
    def test_opt_in_and_shared_instructions(self):
        marker = '## 医学论文专项 M31–M33'
        skill = (BASE / 'SKILL.md').read_text(encoding='utf8')
        workflows = (ROOT / 'workflows.md').read_text(encoding='utf8')
        self.assertIn(marker, skill)
        section = skill.split(marker, 1)[1]
        self.assertEqual(section, workflows.split(marker, 1)[1])
        for term in ('明确指定', '原件只读', '不默认读取上次项目', '不执行远端代码',
                     '新线索单列', '不冒充独立人工双审', 'references/medical-manuscript.md'):
            self.assertIn(term, section)
        for n in range(31, 34):
            self.assertIn(f'- M{n} ', section)
            self.assertIn(f'## M{n} ', GUIDE)
        for path in re.findall(r'scripts/\w+\.py', section):
            self.assertTrue((BASE / path).is_file())
            self.assertIn(path, GUIDE)

    def invoke(self, filename, script, *args, code=0):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        csv_file = root / filename
        csv_file.write_bytes(SAMPLES[filename].encode())
        result = subprocess.run([sys.executable, '-B', str(BASE / 'scripts' / script),
                                 filename, *args], cwd=root, capture_output=True, text=True,
                                encoding='utf8', timeout=15)
        self.assertEqual(result.returncode, code, result.stderr)
        self.assertEqual(csv_file.read_bytes(), SAMPLES[filename].encode())
        expected = {filename} | ({'new.svg'} if 'new.svg' in args else set())
        self.assertEqual({p.name for p in root.iterdir()}, expected)
        return result.stdout, root

    def test_passages(self):
        report, _ = self.invoke('passages.csv', 'check_revision.py', code=1)
        self.assertEqual(report.count('P2 |'), 2)
        self.assertNotIn('P1 |', report)
        self.assertNotIn('The value', report)

    def test_effects(self):
        report, _ = self.invoke('effects.csv', 'audit_effects.py', code=1)
        self.assertIn('Figure 1', report)
        self.assertIn('方向相反', report)
        self.assertNotIn('Abstract', report)

    def test_rates(self):
        _, root = self.invoke('rates.csv', 'proportion_figure.py', 'new.svg',
                              '--title', 'Follow-up at 6 months', '--interval', '95% CI')
        svg = ET.parse(root / 'new.svg')
        self.assertEqual(len(svg.findall('.//{*}circle')), 2)
        strings = [t.text for t in svg.findall('.//{*}text')]
        for label in ('20.00', '60.00', '13.34 – 28.88', '50.20 – 69.06'):
            self.assertIn(label, strings)
