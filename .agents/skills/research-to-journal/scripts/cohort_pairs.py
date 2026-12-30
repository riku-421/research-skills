"""Local M25 report linkage hints. No merges, no inference of independence."""
import argparse
import csv
from collections import defaultdict
from datetime import date
from pathlib import Path
import unicodedata

FIELDS = 'report_id registry project site start end frame team baseline'.split()
KEYS = ['registry', 'project', 'site', 'frame', 'team', 'baseline']
MISSING = {'', 'na', 'n/a', 'n.a.', 'nr', 'none', 'null', 'unknown', '未报告', '不详', '无', '-', '—', '未知', '未核'}


def normalize(value):
    token = ' '.join(unicodedata.normalize('NFKC', value).casefold().split())
    return '' if token in MISSING else token


def load(src):
    reader = csv.DictReader(src, strict=True)
    if reader.fieldnames != FIELDS:
        raise ValueError('Expected ' + ','.join(FIELDS))
    seen = set()
    records = []
    for n, raw in enumerate(reader, 1):
        if None in raw or None in raw.values():
            raise ValueError(f'Bad CSV row {n}')
        row = {k: normalize(v) for k, v in raw.items()}
        uid = row['report_id']
        if not uid or uid in seen or uid[0] in '=+-@' or not uid.isprintable():
            raise ValueError(f'Missing, duplicate or unsafe report_id at row {n}')
        seen.add(uid)
        row['report_id'] = raw['report_id'].strip()
        for key in ('start', 'end'):
            if row[key]:
                row[key] = date.fromisoformat(row[key])
        if row['start'] and row['end'] and row['start'] > row['end']:
            raise ValueError(f'Reversed window at row {n}')
        records.append(row)
    if not records:
        raise ValueError('No reports')
    return records


def window(a, b):
    if not all(r[k] for r in (a, b) for k in ('start', 'end')):
        return 'unknown'
    return 'overlap' if max(a['start'], b['start']) <= min(a['end'], b['end']) else 'separate'


def hints(rows):
    index = defaultdict(list)
    linked = set()
    for i, a in enumerate(rows):
        peers = set()
        for key in ('registry', 'project', 'site', 'frame'):
            if a[key]:
                peers.update(index[key, a[key]])
                index[key, a[key]].append(i)
        for j in sorted(peers):
            b = rows[j]
            shared = [k for k in KEYS if a[k] and a[k] == b[k]]
            delta = [k for k in KEYS if a[k] and b[k] and a[k] != b[k]]
            span = window(a, b)
            if not set(shared).intersection({'registry', 'project', 'frame'}):
                if span == 'separate' or (span == 'unknown' and 'team' not in shared):
                    continue
            linked.update((i, j))
            yield [b['report_id'], a['report_id'], '+'.join(shared), span, '+'.join(delta),
                   'pending', '', '', '']
    for i, row in enumerate(rows):
        if i not in linked:
            yield [row['report_id'], '', '', 'unknown', '', 'unlinked_review', '', '', '']


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path)
    p.add_argument('output', type=Path)
    opt = p.parse_args()
    with opt.source.open(encoding='utf-8-sig', newline='') as src:
        rows = load(src)
    with opt.output.open('x', encoding='utf-8-sig', newline='') as dst:
        writer = csv.writer(dst)
        writer.writerow('report_a report_b shared window differing decision evidence reviewer date'.split())
        writer.writerows(hints(rows))


if __name__ == '__main__':
    main()
