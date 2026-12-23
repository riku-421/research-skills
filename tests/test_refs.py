import io, runpy, unittest
from pathlib import Path
review = runpy.run_path(str(Path(__file__).resolve().parents[1] / '.agents/skills/research-to-journal/scripts/review_refs.py'))['review']

class References(unittest.TestCase):
    def check(self, rows):
        dest = io.StringIO()
        info = review(io.StringIO('source,title,doi,pmid,year\n'+rows),dest)
        return info, dest.getvalue()

    def test_conflict(self):
        info, data = self.check('a,Topic,doi:10.1000/AA,1,2020\nb,topic,https://doi.org/10.1000/aa,2,2021')
        self.assertEqual(info['pairs'],1)
        self.assertIn('doi+title,pmid_diff+year_diff', data)

    def test_unicode(self):
        self.assertIn('title,doi_diff', self.check('a,研究Ａ,10.1000/x,,\nb,研究 A,10.1000/y,,')[1])

    def test_missing(self):
        info,_ = self.check('a,,,,\nb,,N/A,unknown,')
        self.assertEqual(info,dict(records=2,pairs=0,no_match_key=2))

    def test_pairs(self):
        self.assertEqual(self.check('a,,,PMID: 12,\nb,,,12,\nc,,,12,')[0]['pairs'],3)

    def test_bad_row(self):
        with self.assertRaises(ValueError):
            self.check('a,b,c')
