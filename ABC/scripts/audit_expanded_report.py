"""Word structural/content checks and a page-by-page PDF inventory/render."""
from pathlib import Path
import json,re
from docx import Document
import fitz
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parents[1];O=R/'validation/expanded_report';O.mkdir(parents=True,exist_ok=True)
doc=Document(R/'reports/ABC_课程论文_扩展版.docx')
if 'paper_ref_' in doc._element.xml:
    import subprocess,sys
    subprocess.run([sys.executable,str(R/'scripts/audit_submission_paper.py'),'--docx',str(R/'reports/ABC_课程论文_扩展版.docx')],check=True)
    raise SystemExit(0)
text='\n'.join(p.text for p in doc.paragraphs)+'\n'+'\n'.join(c.text for t in doc.tables for row in t.rows for c in row.cells)
checks={s:s in text for s in ['79条','44种','41种','97.5/97','98.1/99','94.8/100','99.3/100','89个位点','151个位点','221个位点','附录E','M1UPI1','Q59LN9','P04585','不能判定植物LTR元件来自哪一种现存病毒']}
assert all(checks.values()),checks
xml=doc._element.xml
assert len(re.findall(r'w:name="exp_ref\d+"',xml))==5
assert len(re.findall(r'REF exp_ref',xml))>=5
assert 'Error! Reference source not found' not in text
pdf=fitz.open(R/'reports/ABC_课程论文_扩展版.pdf');pages=[]
render=R/'work/expanded_report_render';render.mkdir(parents=True,exist_ok=True)
for i,p in enumerate(pdf):
    blocks=p.get_text('blocks');outside=[b[:4] for b in blocks if b[0]<-1 or b[1]<-1 or b[2]>p.rect.width+1 or b[3]>p.rect.height+1]
    path=render/f'page-{i+1:02}.png';p.get_pixmap(matrix=fitz.Matrix(1.3,1.3),alpha=False).save(path)
    pages.append(dict(page=i+1,characters=len(p.get_text()),outside_page_blocks=outside,render=str(path.relative_to(R))))
for begin in range(0,len(pdf),6):
    canvas=Image.new('RGB',(3*420,2*620),'#dddddd');draw=ImageDraw.Draw(canvas)
    for j,entry in enumerate(pages[begin:begin+6]):
        im=Image.open(R/entry['render']);im.thumbnail((404,580));x=(j%3)*420+8;y=(j//3)*620+26;canvas.paste(im,(x,y));draw.text((x,y-20),str(entry['page']),fill='black')
    canvas.save(render/f'contact-{begin//6+1}.png')
record=dict(structural_checks=checks,pages=pages,page_count=len(pdf),outside_page_blocks=sum(len(x['outside_page_blocks']) for x in pages),visual_inspection='See retained QA review note; automatic checks do not assess prose or inferential support.')
(O/'audit.json').write_text(json.dumps(record,indent=2,ensure_ascii=False),encoding='utf8')
print(json.dumps(dict(pages=len(pdf),structural_checks='PASS',outside_page_blocks=record['outside_page_blocks'])))
