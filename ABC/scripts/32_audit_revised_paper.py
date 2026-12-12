"""Check the final revision against frozen numeric results and render all pages."""
import os
from pathlib import Path
from collections import Counter
import hashlib
import json
import re
import sys
import zipfile
import fitz
from docx import Document
from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding='utf8')
R = Path(os.environ.get("ABC_WORKSPACE", str(Path(__file__).resolve().parents[1])))
Q = R / 'validation' / '文字修订'
V = Q / '逐页预览'
V.mkdir(exist_ok=True)
P = R / 'reports' / 'pku26gXr3_课程论文_修订版_含附录.docx'
doc = Document(P)
old = Document(R / 'reports' / 'pku26gXr3_课程报告_含复现附件.docx')
text = '\n'.join(p.text for p in doc.paragraphs)
checks = []


def check(name, condition, detail=''):
    checks.append(dict(check=name, passed=bool(condition), detail=detail))
    assert condition, (name, detail)


check('docx_crc', zipfile.ZipFile(P).testzip() is None)
check('six_scientific_figures_and_ten_screenshots', len(doc.inline_shapes) == 16)
check('nine_tables', len(doc.tables) == 9)
media = lambda d: {hashlib.sha256(x.target_part.blob).hexdigest() for x in d.part.rels.values() if x.reltype.endswith('/image')}
check('original_image_parts_preserved', media(old) <= media(doc))
links = lambda d: {x.target_ref for x in d.part.rels.values() if x.reltype.endswith('/hyperlink')}
check('original_source_links_preserved', links(old) <= links(doc))
summary = json.loads((R / 'results' / 'analysis_summary.json').read_text(encoding='utf8'))
check('reported_histone_n', summary['histone_sequences'] == 66 and summary['histone_species'] == 36)
check('reported_hfd_support', summary['histones']['all_CENH3_split']['support'] == [93.3, 98.0])
check('reported_rt_support', summary['RT']['CRM_split']['support'] == [99.9, 100.0])
check('reported_plant_support', summary['plant_CENH3']['Hordeum_Secale_beta_split']['support'] == [89.8, 83.0])
check('reference_count', sum(bool(re.match(r'^\[\d+\]', p.text)) for p in doc.paragraphs) == 16)
main = text.split('参考文献')[0]
citations = []
for group in re.findall(r'\[(\d+(?:[–,]\d+)*)\]', main):
    for token in group.split(','):
        citations.extend(range(int(token.split('–')[0]), int(token.split('–')[-1]) + 1))
order = list(dict.fromkeys(citations))
check('citations_in_first_use_order', order == list(range(1, 17)), str(order))
check('distinguishes_conserved_domain_and_cds', '保守域而非完整编码区' in text)
check('crm4tr_pericentromere_boundary', '周着丝粒区' in text and '1.8 Mb' in text)
check('pbs301_length_period_boundary', '301 nt只表示本次查询长度' in text)
check('no_hypothetical_results_placeholders', not any(x in text for x in ['[Evidence needed', '预期结果', '待填实验结果']))
pdf = fitz.open(P.with_suffix('.pdf'))
page_paths, page_info = [], []
for i, page in enumerate(pdf):
    t = page.get_text()
    images = page.get_images(full=True)
    # Source-only large-tree pages carry little text and a full-page image.
    check(f'page_{i+1}_has_content', len(t) > 120 or bool(images), f'{len(t)} characters, {len(images)} images')
    target = V / f'page_{i+1:02d}.png'
    page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5)).save(target)
    page_paths.append(target)
    page_info.append(dict(page=i+1, text_characters=len(t), images=len(images), opening=t.splitlines()[2:4]))
font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 22)
for j in range(0, len(page_paths), 4):
    canvas = Image.new('RGB', (1820, 2600), '#dce1e5')
    draw = ImageDraw.Draw(canvas)
    for k, path in enumerate(page_paths[j:j+4]):
        image = Image.open(path).convert('RGB')
        image.thumbnail((895, 1260))
        x, y = 10 + k % 2 * 910, 30 + k // 2 * 1300
        canvas.paste(image, (x, y))
        draw.text((x, y - 27), f'Page {j+k+1}', font=font, fill='black')
    canvas.save(V / f'contact_{j//4+1:02d}.png')
(Q / '最终正文提取.txt').write_text('\n\n'.join(p.get_text() for p in pdf), encoding='utf8')
result = dict(status='PASS', pages=len(pdf), checks=checks, page_info=page_info,
              docx_sha256=hashlib.sha256(P.read_bytes()).hexdigest(),
              pdf_sha256=hashlib.sha256(P.with_suffix('.pdf').read_bytes()).hexdigest())
(Q / 'revised_paper_checks.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf8')
print(json.dumps(dict(status=result['status'], pages=len(pdf), checks=len(checks)), ensure_ascii=False))
for x in page_info:
    print(x['page'], x['text_characters'], ' | '.join(x['opening']))
