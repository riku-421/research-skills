"""Fictional inputs only. No downloads."""
import csv
import itertools
import json
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import m13_candidates as m

HEADER = 'source,title,doi,pmid,year\n'


def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))


class Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.out = self.home/'output'

    def call(self,*args,code=0):
        r = subprocess.run([sys.executable,'-B',str(ROOT/'review_refs.py'),*map(str,args)],
                           capture_output=True)
        self.assertEqual(r.returncode,code,r.stderr)
        return r

    def check(self,files,*args,code=0):
        paths = []
        for name,data in files.items():
            path = self.home/name
            path.write_bytes(data if isinstance(data,bytes) else data.encode())
            paths.append(path)
        before = [p.read_bytes() for p in paths]
        self.call('--m13',*paths,'--out',self.out,*args,code=code)
        self.assertEqual(before,[p.read_bytes() for p in paths])
        self.log = json.loads((self.out/'run.json').read_text(encoding='utf8'))
        if code:
            self.assertEqual(self.log['status'],'incomplete')
            self.assertFalse((self.out/'pairs.csv').exists())
            self.assertFalse((self.out/'pairs.partial').exists())
            return
        self.rows = read(self.out/'records.csv')
        self.pairs = read(self.out/'pairs.csv') if (self.out/'pairs.csv').exists() else []
        self.assertEqual(len(self.rows),self.log['records'])
        self.assertEqual(self.log['automatic_removals'],0)
        self.assertTrue(all(p['decision']=='pending' for p in self.pairs))
        for name,h in self.log['outputs'].items():
            self.assertEqual(m.digest((self.out/name).read_bytes()),h)

    def test_seven_patterns(self):
        self.check({f:(ROOT/'examples'/f).read_bytes() for f in ['wanfang.txt','cnki.enw']},
                   '--expect','14')
        self.assertEqual(len(self.pairs),7)
        self.assertEqual([(p['record_no_a'],p['record_no_b']) for p in self.pairs],
                         [(str(i),str(i)) for i in range(1,8)])
        self.assertEqual(self.log['reason_counts'],{'cross_metadata':7})
        self.assertEqual(self.log['flag_counts']['partial_locator'],3)
        self.assertEqual(self.log['flag_counts']['pages_diff'],2)
        self.assertFalse(any(b'example.invalid' in p.read_bytes() for p in self.out.iterdir()))

    def test_conflicts_one_pair_multiple_hits(self):
        self.check({'a.csv':HEADER+'a,雪 湖,10.0000/mock1,101,2023\nb,雪湖,10.0000/mock2,101,2022\n'})
        self.assertEqual(len(self.pairs),1)
        p = self.pairs[0]
        self.assertEqual(p['match'],'pmid+title')
        self.assertEqual(p['flags'],'doi_diff+year_diff')
        self.assertEqual(p['priority'],'conflict')
        self.assertNotEqual(p['doi_a'],p['doi_b'])

    def test_alias_and_version(self):
        self.check({'a.enw':'%0 Preprint\n%T 虚构研究\n%Q Ocean Foam\n%M PMID:12\n'
                  '%0 Journal Article\n%T Ocean foam.\n%M PMID:13\n'})
        self.assertEqual(self.pairs[0]['match'],'alt_title')
        self.assertIn('pmid_diff',self.pairs[0]['flags'])
        self.assertIn('version_check',self.pairs[0]['flags'])

    def test_near_and_negative(self):
        self.check({'a.csv':HEADER+'a,七彩浮岛的蓝鲸声学信号长期观察记录与变化分析,,,2001\n'
                    'b,七彩浮岛的蓝鲸声学信号长期观察记录及变化分析,,,2002\n'
                    'c,七彩浮岛,,,2001\nd,七彩岛,,,2001\n'})
        self.assertEqual(len(self.pairs),1)
        self.assertEqual(self.pairs[0]['match'],'near_title')
        self.assertIn('year_diff',self.pairs[0]['flags'])

    def test_mixed_encoding_multiline_missing(self):
        self.check({'one.txt':'题名：碧湖\n作者：甲\n年份：2019\n题名：红岩\n'.encode('gb18030'),
                    'two.enw':'\ufeff%0 Book\n%T 碧\0\n湖\n%W Test\n%0 Book\n%R Bad ID\n'})
        self.assertEqual(self.log['files'][0]['encoding'],'gb18030')
        self.assertEqual(self.log['files'][1]['controls_removed'],1)
        self.assertEqual(self.rows[2]['line_start'],'1')
        self.assertEqual(self.rows[2]['line_end'],'4')
        self.assertIn('no_exact_key',self.rows[3]['warnings'])
        self.assertIn('invalid_doi',self.rows[3]['warnings'])
        self.assertEqual(len(self.pairs),1)

    def test_weak_metadata_not_enough(self):
        self.check({'a.txt':'%0 Book\n%T 春之谷\n%D 2011\n%P 17\n%V 12\n'
                            '%0 Book\n%T Another valley\n%D 2011\n%P 17\n%V 14\n'})
        self.assertFalse(self.pairs)

    def test_missing_vs_contradictory_issue(self):
        self.check({'a.txt':'%0 Book\n%T 雾岛帆船\n%D 2003\n%P 21-28\n%V 4\n%N 7\n'
                            '%0 Book\n%T Empty delta\n%D 2003\n%P 21-28\n%V 4\n%N 9\n'
                            '%0 Book\n%T Amber tide\n%D 2003\n%P 21-28\n%V 4\n'})
        self.assertEqual([(p['record_no_a'],p['record_no_b']) for p in self.pairs],[('1','3')])
        self.assertIn('partial_locator',self.pairs[0]['flags'])

    def test_collision_stays_pending(self):
        self.check({'a.txt':'%0 Book\n%T 一条鲸鱼\n%D 2002\n%V 11\n%N 4\n%P 17\n%R 10.0000/x\n'
                            '%0 Book\n%T Glass roof\n%D 2002\n%V 11\n%N 4\n%P 17\n%R 10.0000/y\n'})
        self.assertEqual(self.pairs[0]['priority'],'conflict')
        self.assertEqual(len(self.rows),2)

    def test_doi_no_title_and_formula(self):
        self.check({'a.csv':HEADER+'=SUM(1),,https://doi.org/10.0000/MOCK?secret=q,,\n'
                    'b,=1+1,doi:10.0000/mock,,\n'})
        self.assertEqual(self.pairs[0]['match'],'doi')
        self.assertTrue(self.rows[0]['source'].startswith("'"))
        self.assertTrue(self.pairs[0]['title_b'].startswith("'"))
        self.assertNotIn('secret',str(self.rows))

    def test_multivalue_doi_and_missing_linkage(self):
        self.check({'a.enw':'%0 Book\n%T Alpha\n%R 10.0000/mock1\n%R 10.0000/mock2\n'
                           '%0 Book\n%T Beta\n%R 10.0000/mock2\n'})
        self.assertEqual(self.rows[0]['doi_key'],'')
        self.assertIn('multiple_doi',self.rows[0]['warnings'])
        self.assertIn('sparse_linkage',self.rows[0]['warnings'])
        self.assertFalse(self.pairs)

    def test_multiline_csv_utf16_and_repeat(self):
        data = (HEADER+'tag1,"two\nlines",,,2013\n').encode('utf-16')
        self.check({'a.csv':data,'b.csv':data})
        self.assertTrue(self.log['files'][1]['same_bytes_as_previous'])
        self.assertEqual(self.rows[0]['line_end'],'3')
        self.assertEqual(self.rows[0]['uid'],'F001-R0000001')
        self.assertEqual(len(self.pairs),1)

    def test_repeated_title(self):
        self.check({'b.enw':'%0 Book\n%T A\n%T B\n'},code=2)
        self.assertIn('repeated_title',self.log['error'])

    def test_malformed(self):
        self.check({'a.enw':'%T Header missing\n'},code=2)

    def test_bad_csv(self):
        self.check({'a.csv':HEADER+'a,b,c,d\n'},code=2)

    def test_inventory_and_no_overwrite(self):
        self.check({'a.csv':HEADER+'a,Fake,,,\n'},'--inventory')
        self.assertEqual(self.log['status'],'inventory_only')
        prev = (self.out/'run.json').read_bytes()
        self.call('--m13',self.home/'a.csv','--out',self.out,code=2)
        self.assertEqual(prev,(self.out/'run.json').read_bytes())

    def test_count_guard(self):
        self.check({'a.csv':HEADER+'a,,bad,,\n'},'--expect','2',code=2)
        self.assertEqual(self.log['error'],'record_count_mismatch')

    def test_limit(self):
        self.check({'a.csv':HEADER+'a,Fake,,,\n'*3},'--max-pairs','1',code=2)
        self.assertEqual(self.log['error'],'pair_limit')

    def test_comparison_limit(self):
        self.check({'a.csv':HEADER+'a,Fake,,,\n'*3},'--max-checks','1',code=2)
        self.assertEqual(self.log['error'],'comparison_limit')

    def test_old_interface(self):
        inp = self.home/'x.csv'
        inp.write_text(HEADER+'a,West,,,\nb,west,,,\n',encoding='utf8')
        self.call(inp,self.out)
        self.assertEqual(read(self.out),[dict(record_a='1',record_b='2',match='title',flags='review')])

    def test_prefix_filter_vs_full_pairs(self):
        rng = random.Random(130)
        rows = []
        for i in range(120):
            token = list('randomfictionalmoonlight')
            for _ in range(i%9):
                token[rng.randrange(len(token))] = rng.choice('abcdef')
            if i%3==1:
                token = token[:-5]
            rows.append(m.record(dict(file_no=1,filename='fake'),i+1,i,i,
                                 {'title':[''.join(token)]},[]))
        for threshold in [60,80,92,100]:
            opt = SimpleNamespace(dice=threshold,min_chars=10,max_pairs=10000,max_checks=10000)
            expected = set()
            for a,b in itertools.combinations(rows,2):
                g,h = m.grams(a['main']),m.grams(b['main'])
                if 200*len(g & h) >= threshold*(len(g)+len(h)):
                    expected.add((a['uid'],b['uid']))
            actual = [(p['uid_a'],p['uid_b']) for p in m.pairs(rows,opt,{})]
            self.assertEqual(len(actual),len(expected))
            self.assertEqual(set(actual),expected)


if __name__ == '__main__':
    unittest.main(verbosity=2)
