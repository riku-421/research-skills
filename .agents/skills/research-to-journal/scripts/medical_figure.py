"""Draw checked, editable SVG figures from local aggregate CSV. No pooling."""
import argparse
import csv
import math
from pathlib import Path
import unicodedata
from xml.etree import ElementTree as ET


def width(s):
    return sum(2 if unicodedata.east_asian_width(c) in ('W','F') else 1 for c in s)


def validate_text(s, limit):
    if not s.strip() or width(s) > limit or not s.isprintable():
        raise ValueError('Use printable, non-empty, shorter labels')
    return s.strip()


def render(mode, src, title, measure='', ratio=False):
    reader = csv.reader(src, strict=True)
    forest = mode == 'forest'
    header = ['label','estimate','lower','upper'] if forest else ['label','n']
    if next(reader, None) != header:
        raise ValueError('Expected ' + ','.join(header))
    records = []
    for row in reader:
        if len(row) != len(header):
            raise ValueError('Column count mismatch')
        label = validate_text(row[0], 30)
        if forest:
            value, lo, hi = map(float, row[1:])
            if not all(map(math.isfinite, [value, lo, hi])) or not lo <= value <= hi or (ratio and lo <= 0):
                raise ValueError('Invalid estimate or interval')
            records.append((label, value, lo, hi))
        else:
            n = int(row[1])
            if n < 0 or (records and n > records[-1][1]) or (not records and not n):
                raise ValueError('Requires a nested, nonincreasing cohort with nonzero initial n')
            records.append((label, n))
    if not records or len(records) > 60:
        raise ValueError('Use 1 to 60 rows per figure')
    if not forest and (ratio or measure):
        raise ValueError('Use --measure and --ratio only with forest')
    height = 182 + 54 * len(records)
    svg = ET.Element('svg', xmlns='http://www.w3.org/2000/svg', width='1280', height=str(height),
                     viewBox=f'0 0 1280 {height}', role='img')
    ET.SubElement(svg,'title').text = validate_text(title, 72)

    def node(tag, **attrs):
        return ET.SubElement(svg, tag, {k.replace('_','-'): str(v) for k,v in attrs.items()})

    def text(x, y, s, size=18, color='#142f47', align='start'):
        node('text',x=x,y=y,font_size=size,fill=color,text_anchor=align,
             font_family='Arial, Noto Sans CJK SC, sans-serif').text = s

    def line(x1,y1,x2,y2,color='#bccbd4',w=1):
        node('line', x1=x1, y1=y1, x2=x2, y2=y2, stroke=color, stroke_width=w)

    node('rect', x=0, y=0, width=1280, height=height, fill='white')
    text(32,45,title,26)
    text(32,91,'Study / group' if forest else 'Stage',16)
    text(400,91,('Log scale' if ratio else 'Linear scale') if forest else 'Share of initial cohort',16)
    text(1240,91,validate_text(measure, 36) if forest else 'n    |    Initial %    |    Previous %',16,align='end')
    line(32,105,1240,105)
    if forest:
        transform = math.log if ratio else float
        ref = 1 if ratio else 0
        low = min([ref]+[r[2] for r in records])
        high = max([ref]+[r[3] for r in records])
        span = transform(high)-transform(low)
        if not math.isfinite(span) or span <= 0:
            raise ValueError('Degenerate axis')
        def x(v):
            return 400 + 450*((transform(v)-transform(low))/span)
        line(x(ref),106,x(ref),height-66)
        line(400,height-66,850,height-66)
        text(400,height-40,f'{low:.5g}',15,align='middle')
        text(850,height-40,f'{high:.5g}',15,align='middle')
        text(32,height-16,f'Reference = {ref}. Equal marker size does not indicate study weight.',14)
    for i, row in enumerate(records):
        y = 134 + 54*i
        text(32,y+6,row[0])
        if forest:
            _, value, lo, hi = row
            line(x(lo),y,x(hi),y,'#156961',3)
            for v in (lo,hi):
                line(x(v),y-6,x(v),y+6,'#156961',2)
            node('circle',cx=x(value),cy=y,r=6,fill='#174a72')
            note = f'{value:.6g}  [{lo:.6g}, {hi:.6g}]'
        else:
            n = row[1]
            base = records[0][1]
            prior = records[i-1][1] if i else 0
            node('rect',x=400,y=y-10,width=450,height=20,fill='#e6eff1')
            node('rect',x=400,y=y-10,width=450*n/base,height=20,fill='#156961')
            prev = f'{100*n/prior:.1f}%' if prior else '—'
            note = f'{n:,}    |    {100*n/base:.1f}%    |    {prev}'
        text(1240,y+6,note,16,align='end')
    return ET.tostring(svg,encoding='unicode')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=['cascade','forest'])
    parser.add_argument('source',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--title',required=True)
    parser.add_argument('--measure',default='')
    parser.add_argument('--ratio',action='store_true')
    opt = parser.parse_args()
    with opt.source.open(encoding='utf-8-sig',newline='') as f:
        content = render(opt.mode,f,opt.title,opt.measure,opt.ratio)
    with opt.output.open('x',encoding='utf-8') as f:
        f.write(content)


if __name__ == '__main__':
    main()
