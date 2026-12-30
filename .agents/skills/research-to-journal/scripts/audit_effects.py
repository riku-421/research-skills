"""M32. Compare published effect copies with one designated analysis row per key."""
import argparse
import csv
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP, localcontext
import re
import sys

FIELDS = ('key', 'role', 'location', 'measure', 'level', 'estimate', 'lower', 'upper')
RATIOS = {'RR', 'OR', 'HR', 'IRR', 'PR'}
DIFFERENCES = {'MD', 'SMD', 'RD'}


def read_rows(stream):
    reader = csv.reader(stream, strict=True)
    if next(reader, []) != list(FIELDS):
        raise ValueError('需要表头 ' + ','.join(FIELDS))
    for cells in reader:
        values = [item.strip() for item in cells]
        line = reader.line_num
        if len(values) != len(FIELDS) or not all(v.isprintable() and v for v in values):
            raise ValueError(f'第 {line} 行列数、空值或字符错误')
        row = dict(zip(FIELDS, values))
        if row['role'] not in ('source', 'report'):
            raise ValueError(f'第 {line} 行 role 需要 source 或 report')
        if row['measure'] not in RATIOS | DIFFERENCES:
            raise ValueError(f'第 {line} 行 measure 未支持')
        for field in FIELDS[4:]:
            value = row[field]
            if len(value) > 40 or not re.fullmatch(r'[+-]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)', value):
                raise ValueError(f'第 {line} 行 {field} 需要普通十进制数')
            row[field] = Decimal(value)
        if not 1 < row['level'] < 100:
            raise ValueError(f'第 {line} 行 level 请用百分数值，如 95')
        yield row


def compare(source, report):
    for field in ('measure', 'level'):
        if source[field] != report[field]:
            yield f"{field} 不同，源表 {source[field]}，报告 {report[field]}"
    if source['measure'] != report['measure']:
        return
    null = 1 if source['measure'] in RATIOS else 0
    for field in FIELDS[5:]:
        if field != 'estimate' and source['level'] != report['level']:
            continue
        ref, shown = source[field], report[field]
        digits = shown.as_tuple().exponent
        if digits < ref.as_tuple().exponent:
            yield f'{field} 报告精度高于源表，需查未舍入结果'
        with localcontext() as ctx:
            ctx.prec = 90
            expected = ref.quantize(Decimal(1).scaleb(digits), rounding=ROUND_HALF_UP)
        if (ref < null < shown) or (shown < null < ref):
            yield f'{field} 方向相反，源表 {ref}，报告 {shown}'
        elif shown != expected:
            yield f'{field} 不符，源表 {ref}，按报告精度应为 {expected}，报告 {shown}'
        elif ref != null and shown == null:
            yield f'{field} 舍入后等于无效应值 {null}，请保留更多有效位'


def audit(stream):
    groups = defaultdict(list)
    issues = []
    for row in read_rows(stream):
        groups[row['key']].append(row)
        where = f"{row['key']} | {row['location']}"
        row['valid'] = True
        if not row['lower'] <= row['estimate'] <= row['upper']:
            row['valid'] = False
            issues.append(f'{where} | 核对 lower、estimate、upper 顺序')
        if row['measure'] in RATIOS and any(row[f] <= 0 for f in FIELDS[5:]):
            row['valid'] = False
            issues.append(f'{where} | 比值的 estimate、lower、upper 均须大于 0')
    if not groups:
        raise ValueError('无数据行')
    checked = 0
    for key, rows in groups.items():
        sources = [r for r in rows if r['role'] == 'source']
        reports = [r for r in rows if r['role'] == 'report']
        locations = ', '.join(r['location'] for r in rows)
        if not reports:
            issues.append(f'{key} | {locations} | 缺少 report')
        if len(sources) != 1:
            issues.append(f'{key} | {locations} | source 数量 {len(sources)}，应为 1，跳过比对')
            continue
        source = sources[0]
        for report in reports:
            if not source['valid'] or not report['valid']:
                issues.append(f"{key} | {source['location']} → {report['location']} | 数值异常，跳过比对")
                continue
            checked += 1
            for issue in compare(source, report):
                issues.append(f"{key} | {source['location']} → {report['location']} | {issue}")
    return checked, issues


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv_file')
    args = parser.parse_args(argv)
    try:
        with open(args.csv_file, encoding='utf-8-sig', newline='') as stream:
            checked, issues = audit(stream)
    except (OSError, ValueError, csv.Error) as exc:
        print(f'输入错误，未完成核查。{exc}', file=sys.stderr)
        return 2
    for issue in issues:
        print(issue)
    print(f'核对报告行 {checked}，疑点 {len(issues)}。仅核对录入值，不验证原始证据或统计方法。')
    return int(bool(issues))


if __name__ == '__main__':
    sys.exit(main())
