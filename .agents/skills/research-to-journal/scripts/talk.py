"""Optional editable PPTX from reviewed slide content. Requires python-pptx."""
import argparse
import json
from pathlib import Path
import unicodedata


def checked(value, max_width):
    if not isinstance(value, str) or not value.strip() or not value.isprintable():
        raise ValueError('Use a single non-empty printable line')
    if sum(2 if unicodedata.east_asian_width(c) in 'WF' else 1 for c in value) > max_width:
        raise ValueError('Split long slide text before exporting')
    return value


def build(slides):
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.util import Inches, Pt

    if not isinstance(slides, list) or not slides:
        raise ValueError('Expected a nonempty array')
    deck = Presentation()
    deck.slide_width, deck.slide_height = Inches(13.333), Inches(7.5)
    total = 0
    for i, item in enumerate(slides, 1):
        title = checked(item['title'], 42)
        source = checked(item['source'], 90)
        points = item['points']
        notes = item['notes']
        seconds = item['seconds']
        if not isinstance(points, list) or not 1 <= len(points) <= 4:
            raise ValueError('Expected one to four points per slide')
        if type(seconds) is not int or seconds <= 0 or not isinstance(notes, str) or not notes.strip():
            raise ValueError('Expected positive seconds and speaking notes')
        total += seconds
        slide = deck.slides.add_slide(deck.slide_layouts[6])

        def line(x, y, width, height, content, size, color, bold=False):
            shape = slide.shapes.add_textbox(*map(Inches, (x,y,width,height)))
            frame = shape.text_frame
            frame.word_wrap = True
            frame.auto_size = None
            frame.margin_top = frame.margin_bottom = Pt(0)
            p = frame.paragraphs[0]
            p.text = content
            p.font.name = 'Arial'
            p.font.size = Pt(size)
            p.font.bold = bold
            p.font.color.rgb = RGBColor.from_string(color)

        line(.66,.42,11.9,.4,f'{i:02d} / {len(slides):02d}     {seconds} 秒',14,'13655E',True)
        line(.66,1.02,12,1.07,title,29,'102D44',True)
        for j, part in enumerate(points,1):
            y = 2.24+(j-1)*1.06
            line(.67,y,.78,.65,f'{j:02d}',18,'13655E',True)
            line(1.51,y-.02,11.17,.96,checked(part,64),19,'223C54')
        line(.66,6.83,12,.62,source,12,'465F71')
        slide.notes_slide.notes_text_frame.text = f'{seconds} 秒\n{notes}\n{source}'
    return deck, total


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('output',type=Path)
    opt = p.parse_args()
    deck, total = build(json.loads(opt.source.read_text(encoding='utf-8-sig')))
    with opt.output.open('xb') as dst:
        deck.save(dst)
    print(f'{len(deck.slides)} slides, {total} seconds')
