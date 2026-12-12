"""Audit the coherent course paper; render every PDF page for visual review."""
from pathlib import Path
import argparse,json,re
from docx import Document
import fitz
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--docx',type=Path,default=R/'work/course_paper_final.docx');p.add_argument('--out',type=Path,default=R/'validation/course_paper_final');args=p.parse_args()
args.out.mkdir(parents=True,exist_ok=True)
doc=Document(args.docx)
texts=[x.text for x in doc.paragraphs]+[c.text for t in doc.tables for row in t.rows for c in row.cells]
text='\n'.join(texts);xml=doc._element.xml
for term in ['新增','扩展','补充分析','修订版','打磨版','pku26gX','待填','TBD','【待']:
    assert term not in text,'Editorial marker: '+term
for term in ['79条','44种','41种','43条CENH3','36条H3','56条','97.5/97','98.1/99','94.8/100','93.5%','78.18%','249 nt','一个终止符']:
    assert term in text,'Missing checked fact: '+term
assert 'Error! Reference source not found' not in text
assert '错误!未找到引用源' not in text
bookmarks=set(doc._element.xpath('.//w:bookmarkStart/@w:name'))
references=re.findall(r' REF (paper_ref_\d+)',xml)
assert references and all(x in bookmarks for x in references)
bib=[x for x in doc.paragraphs if re.match(r'^\[\d+\]',x.text)]
assert len(bib)==len({x for x in references})==26
assert len(doc.inline_shapes)==8
evidence=json.loads((R/'results/expansion_v2/expansion_summary.json').read_text(encoding='utf8'))
for name,key in [('histones_expanded','CENH3'),('RT_expanded','CRM'),('RT_cellular','CRM')]:
    values=evidence['analyses'][name]['splits'][key]['support']
    assert '/'.join(f'{v:g}' for v in values) in text
mega=json.loads((R/'mega/04_MEGACC_results/comparison_summary.json').read_text(encoding='utf8'))
for item in mega:
    for label,split in item['key_splits'].items():
        value=split['standard_bootstrap_percent']
        if value is not None:assert f'{value:g}%' in text
bad_fonts=[]
for paragraph in doc.paragraphs:
    for run in paragraph.runs:
        if run.font.superscript and run.text:
            if run.font.color.rgb is not None and str(run.font.color.rgb)!='000000':bad_fonts.append(run.text)
assert not bad_fonts
pdf=fitz.open(args.docx.with_suffix('.pdf'));render=R/'work/course_paper_render';render.mkdir(exist_ok=True)
pages=[]
for i,page in enumerate(pdf):
    pix=page.get_pixmap(matrix=fitz.Matrix(1.3,1.3),alpha=False);pix.save(render/f'page-{i+1:02}.png')
    blocks=page.get_text('blocks');outside=[b[:4] for b in blocks if b[0]<-1 or b[1]<-1 or b[2]>page.rect.width+1 or b[3]>page.rect.height+1]
    pages.append(dict(page=i+1,characters=len(page.get_text()),outside_page_blocks=outside,text=page.get_text()[:120]))
    assert not outside,(i+1,outside)
    assert len(page.get_text())>60,('Unexpected near-blank page',i+1)
for start in range(0,len(pdf),6):
    im=Image.new('RGB',(1260,1240),'#ddd');draw=ImageDraw.Draw(im)
    for j,entry in enumerate(pages[start:start+6]):
        image=Image.open(render/f'page-{entry["page"]:02}.png');image.thumbnail((404,580));x=(j%3)*420+8;y=(j//3)*620+26
        im.paste(image,(x,y));draw.text((x,y-20),str(entry['page']),fill='black')
    im.save(render/f'contact-{start//6+1}.png')
record=dict(status='PASS_STRUCTURAL_AND_NUMERICAL',pages=pages,page_count=len(pdf),references=len(bib),citation_fields=len(references),figures=len(doc.inline_shapes),tables=len(doc.tables),editorial_markers='absent',personal_information='not supplied; no placeholders',visual_review='Required separately; not inferred from this automatic audit')
(args.out/'audit.json').write_text(json.dumps(record,indent=2,ensure_ascii=False),encoding='utf8')
(args.out/'extracted_text.txt').write_text('\n'.join(page.get_text() for page in pdf),encoding='utf8')
print(json.dumps({k:v for k,v in record.items() if k not in ['pages']},ensure_ascii=False))
