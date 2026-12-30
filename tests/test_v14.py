"""Fictional local checks for research-to-journal v1.4."""
import io
import sys
import unittest
from importlib.util import find_spec
from pathlib import Path
from xml.etree import ElementTree as ET

BASE = Path(__file__).resolve().parents[1] / '.agents/skills/research-to-journal'
sys.path.insert(0, str(BASE/'scripts'))
import cohort_pairs as cohorts
import medical_figure as charts
import talk

HEADER = ','.join(cohorts.FIELDS) + '\n'


class Extensions(unittest.TestCase):
    def test_version(self):
        text = (BASE / 'SKILL.md').read_text(encoding='utf8')
        self.assertIn('v1.4', text)
        for n in range(1,31):
            self.assertIn(f'M{n:02d}',text)
        for guide in ['evidence','figures-talk','writing-review','m13']:
            path = f'references/{guide}.md'
            self.assertIn(path,text)
            self.assertTrue((BASE/path).is_file())

    def test_overlap_not_transitive(self):
        raw = ('A,r1,,Lake,2020-02-01,2020-04-01,,,12\n'
               'B,r1,,Hill,2020-02-01,2020-04-01,,,10\n'
               'C,r2,,Hill,2020-04-01,2020-06-01,,,9\n'
               'D,NR,,Hill,2021-04-01,2021-06-01,,,9\n')
        items = list(cohorts.hints(cohorts.load(io.StringIO(HEADER+raw))))
        self.assertEqual([r[:2] for r in items],[['A','B'],['B','C'],['D','']])
        self.assertIn('registry',items[1][4])
        self.assertEqual(items[-1][5],'unlinked_review')

    def test_missing_not_shared(self):
        rows = cohorts.load(io.StringIO(HEADER+'A,NR,未知,,,,,X,4\nB,NR,未知,,,,,X,4\n'))
        self.assertTrue(all(r[5]=='unlinked_review' for r in cohorts.hints(rows)))

    def test_bad_reports(self):
        for material in ['A,,,,2021-01-02,2021-01-01,,,\n','A,,,,,,,,\nA,,,,,,,,\n','=X,,,,,,,,\n']:
            with self.assertRaises(ValueError):
                cohorts.load(io.StringIO(HEADER+material))

    def test_flow(self):
        raw = io.StringIO('label,n\nStart,100\nCheck,40\nA & B,10\n')
        svg = charts.render('cascade',raw,'Nested group')
        ET.fromstring(svg)
        self.assertIn('10.0%    |    25.0%',svg)
        self.assertIn('A &amp; B',svg)

    def test_forest(self):
        raw = io.StringIO('label,estimate,lower,upper\nAlpha,1,0.5,2\n')
        svg = charts.render('forest',raw,'Interval','RR (95% CI)',True)
        root = ET.fromstring(svg)
        self.assertAlmostEqual(float(root.find('{*}circle').get('cx')),625)
        self.assertIn('Reference = 1',svg)

    def test_plot_guards(self):
        for counts in ['A,0','A,1\nB,2','A,-2']:
            with self.assertRaises(ValueError):
                charts.render('cascade',io.StringIO('label,n\n'+counts),'Test')
        for effect in ('1,0,2','1,2,3','nan,0.5,1','1,0.5,inf'):
            with self.assertRaises(ValueError):
                charts.render('forest',io.StringIO('label,estimate,lower,upper\nB,'+effect),'Test','OR',True)

    @unittest.skipUnless(find_spec('pptx'), 'optional python-pptx unavailable')
    def test_notes(self):
        from pptx import Presentation
        page = dict(title='虚构项目',points=['样例'],source='示例表一',notes='中文讲稿',seconds=45)
        deck,duration = talk.build([page,dict(page,title='局限')])
        out = io.BytesIO()
        deck.save(out)
        result = Presentation(io.BytesIO(out.getvalue()))
        self.assertEqual(duration,90)
        self.assertEqual(len(result.slides),2)
        self.assertIn('中文讲稿',result.slides[1].notes_slide.notes_text_frame.text)
        with self.assertRaises(ValueError):
            talk.build([dict(page,source='')])
