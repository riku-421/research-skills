"""M33. Plot reviewed single-group counts with supplied intervals in percent.

One independent study per row, one outcome, time window and interval method
per figure. This renderer does not estimate intervals, pool or weight studies.
"""
import argparse
import csv
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import re
import unicodedata as ud
from xml.sax.saxutils import escape

FIELDS = 'study_id,label,n,total,lower_pct,upper_pct,source'.split(',')


def clean(value):
    if not value.strip() or any(ud.category(c).startswith('C') for c in value):
        raise ValueError("Missing text or control character")
    return ' '.join(value.split())


def read_rows(stream):
    reader = csv.reader(stream, strict=True)
    if next(reader, None) != FIELDS:
        raise ValueError('Expected CSV header ' + ','.join(FIELDS))
    rows, ids, labels = [], set(), set()
    for raw in reader:
        if len(raw) != len(FIELDS):
            raise ValueError(f'Line {reader.line_num}: expected seven fields')
        study, label, n, total, lo, hi, source = map(clean, raw)
        missing = {'-', 'na', 'n/a', 'nr', 'none', 'null', 'nan', '?', '未知', '待核', '未报告'}
        if any(v.casefold() in missing for v in (study, label, source)):
            raise ValueError(f'Line {reader.line_num}: incomplete study, label or source')
        key = ud.normalize('NFKC', study).casefold()
        name = ud.normalize('NFKC', label).casefold()
        if key in ids or name in labels:
            raise ValueError(f'Line {reader.line_num}: duplicate study ID or display label')
        ids.add(key)
        labels.add(name)
        if not all(re.fullmatch(r'[0-9]{1,12}', x) for x in (n, total)):
            raise ValueError(f'Line {reader.line_num}: use unsigned counts up to 12 digits')
        if not all(re.fullmatch(r'[0-9]{1,3}(?:\.[0-9]{1,6})?', x) for x in (lo, hi)):
            raise ValueError(f'Line {reader.line_num}: use plain percentages with up to six decimals')
        n, total, lo, hi = int(n), int(total), Decimal(lo), Decimal(hi)
        if not 0 <= n <= total or total == 0:
            raise ValueError(f'Line {reader.line_num}: require 0 <= n <= total and total > 0')
        if not (0 <= lo < hi <= 100 and lo * total <= 100 * n <= hi * total):
            raise ValueError(f'Line {reader.line_num}: check interval bounds, units and rounding')
        if len(label) > 160 or len(rows) >= 80:
            raise ValueError('Split the figure or shorten study labels')
        rows.append((label, f'{n} / {total}', Decimal(100 * n) / total, lo, hi))
    if not rows:
        raise ValueError('No studies')
    return rows


def wrap(text, width):
    """Budget space in em, including full-width CJK glyphs."""
    def size(char):
        return 0.68 if char in 'abcdefghijklnopqrstuvxyz0123456789 .,()-/' else 1.08

    lines, line, used = [], '', 0
    for token in re.findall(r'[A-Za-z0-9._/-]+|.', text):
        token_size = sum(map(size, token))
        if line and used + token_size > width:
            lines.append(line.rstrip())
            line, used = '', 0
        if not line and token == ' ':
            continue
        for char in token:
            if used + size(char) > width:
                lines.append(line)
                line, used = '', 0
            line += char
            used += size(char)
    return lines + [line.rstrip()]


def point(p, lo, hi):
    # Do not round the displayed estimate beyond a narrow supplied interval.
    for digits in range(2, 7):
        rounded = p.quantize(Decimal(1).scaleb(-digits), rounding=ROUND_HALF_UP)
        if lo <= rounded <= hi:
            break
    if rounded == 0 and p > 0:
        return '<0.01'
    if rounded == 100 and p < 100:
        return '>99.99'
    return str(rounded)


def render(stream, title, interval):
    title, interval = clean(title), clean(interval)
    if len(title) > 180 or len(interval) > 24:
        raise ValueError('Shorten the title or interval heading')
    rows = read_rows(stream)
    headings = wrap(title, 43)
    y = 68 + 32 * len(headings)
    top = y + 18
    label_width = 312
    counts_right = label_width + max(116, 18 + max(len(r[1]) for r in rows) * 11)
    left, right = counts_right + 42, counts_right + 462
    width = right + max(368, 200 + len(interval) * 18)
    blocks, bottom = [], top
    for label, count, p, lo, hi in rows:
        lines = wrap(label, 15)
        h = 26 + len(lines) * 24
        blocks.append((bottom, h, lines, count, p, lo, hi))
        bottom += h
    height = bottom + 52
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" font-family="Arial, Noto Sans CJK SC, sans-serif">',
        f'<title>{escape(title)}</title>',
        f'<desc>Observed proportions, n / N. Supplied {escape(interval)} in percent. No pooling.</desc>',
        '<rect width="100%" height="100%" fill="white"/>'
    ]

    def text(x, y, value, anchor='start', size=17, weight=400, color='#173547'):
        svg.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" '
                   f'font-weight="{weight}" fill="{color}">{escape(str(value))}</text>')

    def x(pct):
        return round(left + (right - left) * float(pct) / 100, 4)

    for i, line in enumerate(headings):
        text(24, 40 + i * 32, line, size=25, weight=700)
    svg.append(f'<rect x="12" y="{y-28}" width="{width-24}" height="46" fill="#e1f0ef"/>')
    for pos, heading, anchor in [(24, 'Study', 'start'), (counts_right, 'n / N', 'end'),
                                 ((left + right) / 2, 'Proportion (%)', 'middle'),
                                 (right + 108, '%', 'end'), (right + 136, interval + ' (%)', 'start')]:
        text(pos, y, heading, anchor, 16, 700)
    for start, h, *_ in blocks[1::2]:
        svg.append(f'<rect x="12" y="{start}" width="{width-24}" height="{h}" fill="#f5f8fa"/>')
    for tick in range(0, 101, 20):
        svg.append(f'<path d="M{x(tick)} {top} V{bottom}" stroke="#c7d4da"/>')
        text(x(tick), bottom + 27, tick, 'middle', 16)
    svg.append(f'<path d="M{left} {bottom} H{right}" stroke="#617785"/>')
    for i, (start, h, lines, count, p, lo, hi) in enumerate(blocks, 1):
        mid = start + h // 2
        svg.append(f'<g id="row-{i}">')
        for j, line in enumerate(lines):
            text(24, start + 31 + 24 * j, line)
        text(counts_right, mid + 6, count, 'end')
        text(right + 108, mid + 6, point(p, lo, hi), 'end', 17, 700)
        text(right + 136, mid + 6, f'{lo} – {hi}')
        svg.append(f'<path d="M{x(lo)} {mid} H{x(hi)} M{x(lo)} {mid-6} v12 M{x(hi)} {mid-6} v12" '
                   'fill="none" stroke="#174456" stroke-width="2.5"/>')
        svg.append(f'<circle cx="{x(p)}" cy="{mid}" r="5.5" fill="#007769" stroke="white"/>')
        svg.append('</g>')
    return '\n'.join(svg + ['</svg>', ''])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv_file', type=Path)
    parser.add_argument('new_svg', type=Path)
    parser.add_argument('--title', required=True)
    parser.add_argument('--interval', required=True, help='Short interval heading, e.g. 95%% CI')
    args = parser.parse_args()
    if args.new_svg.suffix.lower() != '.svg':
        parser.error('Use a new .svg output path')
    try:
        with args.csv_file.open(encoding='utf-8-sig', newline='') as stream:
            image = render(stream, args.title, args.interval)
        with args.new_svg.open('x', encoding='utf-8', newline='') as out:
            out.write(image)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
