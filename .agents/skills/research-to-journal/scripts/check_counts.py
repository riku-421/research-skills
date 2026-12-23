"""Audit displayed unweighted percentages and cross-section counts."""
import csv, sys
from decimal import Decimal as D, InvalidOperation

def audit(stream):
    rows = csv.DictReader(stream)
    if rows.fieldnames != ['location','key','n','total','pct']:
        raise ValueError('Expected location,key,n,total,pct')
    seen = {}
    count = 0
    for count, row in enumerate(rows, 1):
        try:
            loc, key, a, b, value = [s.strip() for s in row.values()]
            n, total = int(a), int(b)
            pct = D(value.removesuffix('%'))
            if not loc or not key or not 0 <= n <= total or total <= 0 or not pct.is_finite() or not 0 <= pct <= 100:
                raise ValueError
        except (ValueError, InvalidOperation, AttributeError):
            yield f'row {count+1}: invalid input'
            continue
        exact = D(100)*n/total
        if abs(exact-pct) > D('0.5').scaleb(min(0,pct.as_tuple().exponent)):
            yield f'{loc} {key}: {value} vs computed {exact:.5f}%'
        old = seen.setdefault(key, (n,total,loc))
        if old[:2] != (n,total):
            yield f'{loc} {key}: {n}/{total} vs {old[0]}/{old[1]} at {old[2]}'
    if not count:
        yield 'no data rows'

if __name__ == '__main__':
    with open(sys.argv[1], encoding='utf-8-sig', newline='') as stream:
        issues = list(audit(stream))
    print('\n'.join(issues) or 'No discrepancies detected in supplied counts')
