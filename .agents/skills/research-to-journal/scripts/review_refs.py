"""List candidate reference pairs. Never modify the input."""
import csv, re, sys, unicodedata
from collections import defaultdict
from pathlib import Path

def keys(row):
    d = re.sub(r'^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)', '', row['doi'].strip().lower())
    p = re.sub(r'^pmid:\s*', '', row['pmid'].strip().lower())
    t = unicodedata.normalize('NFKC', row['title']).casefold()
    return (d if re.fullmatch(r'10\.\d{4,9}/\S+', d) else '',
            p if re.fullmatch(r'[1-9][0-9]*', p) else '',
            ''.join(c for c in t if c.isalnum()))

def review(src, dst):
    reader = csv.DictReader(src)
    fields = ['source','title','doi','pmid','year']
    if reader.fieldnames != fields:
        raise ValueError('Expected ' + ','.join(fields))
    out = csv.writer(dst)
    out.writerow(['record_a','record_b','match','flags'])
    index, entries = defaultdict(list), []
    pairs = missing = 0
    for i, row in enumerate(reader, 1):
        if None in row or None in row.values():
            raise ValueError(f'Malformed record {i}')
        k = keys(row)
        y = row['year'].strip()
        matches = defaultdict(list)
        if not any(k):
            missing += 1
        for field, val in zip(('doi','pmid','title'), k):
            if val:
                for j in index[field, val]:
                    matches[j].append(field)
                index[field, val].append(i)
        for j, hits in sorted(matches.items()):
            old, year = entries[j-1]
            flags = [label + '_diff' for label, a, b in
                     zip(('doi','pmid','title','year'), old+(year,), k+(y,))
                     if a and b and a != b]
            out.writerow([j,i,'+'.join(hits),'+'.join(flags) or 'review'])
            pairs += 1
        entries.append((k,y))
    return {'records':len(entries),'pairs':pairs,'no_match_key':missing}

if __name__ == '__main__':
    if sys.argv[1:2] == ['--m13']:
        from m13_candidates import main
        sys.exit(main(sys.argv[2:]))
    src, dst = map(Path, sys.argv[1:])
    with src.open(encoding='utf-8-sig',newline='') as a, dst.open('x',encoding='utf-8-sig',newline='') as b:
        print(review(a,b))
