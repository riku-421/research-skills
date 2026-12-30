"""M31. Flag changed numeric strings and author-specified protected text in aligned passages."""
import argparse
import csv
import re
import sys
import unicodedata

HEADER = ['anchor', 'before', 'after', 'locked']
NUMBER = re.compile(
    r'(?:[<>≤≥≈=]\s*)?(?:[+±-]\s*)?'
    r'(?:(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?|\.\d+)'
    r'(?:[Ee][+-]?\d+)?(?:\s*[%‰])?'
)


def numbers(text):
    text = unicodedata.normalize('NFKC', text).replace('−', '-')
    text = text.replace('>=', '≥').replace('<=', '≤')
    return [re.sub(r'\s+', '', item) for item in NUMBER.findall(text)]


def audit(stream):
    reader = csv.reader(stream, strict=True)
    if next(reader, None) != HEADER:
        raise ValueError('需要表头 ' + ','.join(HEADER))
    anchors, issues = set(), []
    for row in reader:
        line = reader.line_num
        if len(row) != len(HEADER):
            raise ValueError(f'第 {line} 行列数错误')
        anchor, before, after, locked = (cell.strip() for cell in row)
        if not anchor or not anchor.isprintable() or anchor in anchors:
            raise ValueError(f'第 {line} 行定位符空缺、重复或含控制字符')
        anchors.add(anchor)
        if not before and not after:
            raise ValueError(f'第 {line} 行没有对照文字')
        if not before or not after:
            issues.append((anchor, '新增段落，核对证据' if after else '删去段落，核对遗漏'))
        if numbers(before) != numbers(after):
            issues.append((anchor, '数字、符号、精度或顺序变化'))
        if locked:
            for index, term in enumerate(locked.split('|'), 1):
                term = term.strip()
                if not term:
                    raise ValueError(f'第 {line} 行有空保护项')
                if term not in before:
                    issues.append((anchor, f'保护项 {index} 未在原稿找到'))
                elif before.count(term) != after.count(term):
                    issues.append((anchor, f'保护项 {index} 次数变化'))
    if not anchors:
        raise ValueError('无数据行')
    return len(anchors), issues


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv_file')
    args = parser.parse_args(argv)
    try:
        with open(args.csv_file, encoding='utf-8-sig', newline='') as stream:
            count, issues = audit(stream)
    except (OSError, ValueError, csv.Error) as exc:
        print(f'未完成核查。{exc}', file=sys.stderr)
        return 2
    for anchor, issue in issues:
        print(f'{anchor} | {issue}')
    print(f'对照 {count} 处，提示 {len(issues)} 项。未判断语义或核实原文。')
    return int(bool(issues))


if __name__ == '__main__':
    sys.exit(main())
