"""Reproducible synthetic load, no real records or network. Run from any directory."""
import csv
import json
import random
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def benchmark(n):
    rng = random.Random(42681)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        paths = [work/'a.txt',work/'b.enw']
        tokens = ['quartz','cliff','moon','maple','relic','ridge','desert','harbor','cove',
                  'falcon','seabird','moss','candle','meadow','mist','wind','iron','cotton',
                  'river','dove','petal','night','water','winter','light','station','hill']
        population = '霜雪蓝湖云青棉灯梦帆海星谷港岛飘阳木莲舟雾风山石柳'
        for ix,path in enumerate(paths):
            with path.open('w',encoding='utf-8') as f:
                for i in range(n//2 if ix==0 else n-n//2):
                    # Deliberately aligned years/volumes/issue/pages for the first 80.
                    # Identifiers and titles do not link these 80 pairs.
                    k = i if i<80 else 100+i+ix*n
                    page = 100+7*(k//180)
                    title = ('来自虚构观察站的' + ''.join(rng.choices(population,k=14))
                             if ix==0 else 'Fictional observations at ' + ' '.join(rng.sample(tokens,7)))
                    f.write(f'%0 Journal Article\n%T {title}\n%D {2000+k%15}\n'
                            f'%V {5+k%15}\n%N {1+(k//15)%12}\n%P {page}-{page+5}\n')
        before = time.perf_counter()
        subprocess.run([sys.executable,'-B',str(ROOT/'m13_candidates.py'),*map(str,paths),
                        '--expect',str(n),'--out',str(work/'result')],check=True,stdout=subprocess.PIPE)
        seconds = time.perf_counter()-before
        out = work/'result'
        log = json.loads((out/'run.json').read_text(encoding='utf8'))
        with (out/'pairs.csv').open(encoding='utf-8-sig',newline='') as f:
            pairs = list(csv.DictReader(f))
        with (out/'records.csv').open(encoding='utf-8-sig',newline='') as f:
            count = sum(1 for _ in csv.DictReader(f))
        assert count == log['records'] == n and log['status']=='complete'
        assert len(pairs)==log['pairs'] and log['automatic_removals']==0
        targets = {(f'F001-R{i:07d}',f'F002-R{i:07d}') for i in range(1,81)}
        found = {(p['uid_a'],p['uid_b']) for p in pairs if 'cross_metadata' in p['match']}
        assert found == targets and all(p['decision']=='pending' for p in pairs), (len(found),list(found-targets)[:2],list(targets-found)[:2],log)
        return dict(records=n,seconds=round(seconds,3),targets_found=len(found),
                    extra_candidates=len(pairs)-len(targets),
                    **{k:log[k] for k in ['python','engine_sha256','possible_pairs','compared',
                                         'pairs','reason_counts','automatic_removals']})


if __name__=='__main__':
    print(json.dumps([benchmark(n) for n in (6784,9079)],indent=2))
