"""Verify the merged report's media, tables, pagination and rendered pages."""
import os
from pathlib import Path
from collections import Counter
import hashlib
import json
import sys
import zipfile
import fitz
from docx import Document
from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding='utf8')
ROOT = Path(os.environ.get("ABC_WORKSPACE", str(Path(__file__).resolve().parents[1])))
Q = ROOT / 'validation' / '合并文档'
P = ROOT / 'reports' / 'pku26gXr3_课程报告_含复现附件.docx'
doc = Document(P)
sources = [Document(ROOT / 'reports' / name) for name in
           ['pku26gXr3_实测版.docx', '数据库实操与复现说明.docx']]


def media(document):
    return Counter(hashlib.sha256(rel.target_part.blob).hexdigest()
                   for rel in document.part.rels.values()
                   if rel.reltype.endswith('/image'))


assert media(doc) == media(sources[0]) + media(sources[1])
assert len(doc.inline_shapes) == 14
assert len(doc.tables) == sum(len(x.tables) for x in sources) == 7
with zipfile.ZipFile(P) as archive:
    assert archive.testzip() is None
pdf = fitz.open(P.with_suffix('.pdf'))
assert len(pdf) == 23
pages, texts = [], []
for i, page in enumerate(pdf):
    text = page.get_text()
    assert len(text) > 120, ('Blank/orphan page', i + 1)
    texts.append(text)
    target = Q / f'merged_{i+1:02d}.png'
    page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5)).save(target)
    pages.append(target)
assert '附件A' in texts[9]
assert '附件B' in texts[10]
assert '数据取得及分析日期' in texts[9]
assert '数据取得及分析日期' not in texts[10]
font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 22)
for j in range(0, len(pages), 4):
    canvas = Image.new('RGB', (1820, 2600), '#dce1e5')
    draw = ImageDraw.Draw(canvas)
    for k, path in enumerate(pages[j:j+4]):
        im = Image.open(path).convert('RGB')
        im.thumbnail((895, 1260))
        x, y = 10 + k % 2 * 910, 30 + k // 2 * 1300
        canvas.paste(im, (x, y))
        draw.text((x, y - 27), f'Page {j+k+1}', font=font, fill='black')
    canvas.save(Q / f'contact_{j//4+1:02d}.png')
(Q / 'merged_text.txt').write_text('\n\n'.join(texts), encoding='utf8')
checks = dict(pages=23, inline_images=14, tables=7,
              image_binary_hashes_preserved=True, docx_crc_pass=True,
              attachmentA_page=10, attachmentB_page=11,
              empty_or_orphan_pages=False,
              docx_sha256=hashlib.sha256(P.read_bytes()).hexdigest())
(Q / 'merge_checks.json').write_text(json.dumps(checks, ensure_ascii=False, indent=2), encoding='utf8')
print(json.dumps(checks, ensure_ascii=False, indent=2))
