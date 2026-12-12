"""Render every final report page and make four-page contact sheets for visual inspection."""
import os
from pathlib import Path
import fitz,json,sys
from PIL import Image,ImageDraw,ImageFont
sys.stdout.reconfigure(encoding='utf8');R=Path(os.environ.get("ABC_WORKSPACE", str(Path(__file__).resolve().parents[1])));Q=R/'validation'/'报告渲染';Q.mkdir(exist_ok=True)
reports=[]
for p in (R/'reports').glob('*.pdf'):
    d=fitz.open(p);pages=[];texts=[]
    for i,pg in enumerate(d):
        text=pg.get_text();texts.append(text);name=Q/(p.stem+f'_{i+1:02d}.png');pg.get_pixmap(matrix=fitz.Matrix(1.5,1.5)).save(str(name));pages.append(name)
        lines=[x for x in text.splitlines() if x.strip() and x.strip()!='《实用生物信息技术》个人总结报告' and not x.strip().startswith('—')]
        assert len(lines)>=3,('Possible blank/orphan page',p.name,i+1,lines)
        print(p.name,i+1,len(text),lines[0][:55],flush=True)
    (Q/(p.stem+'_text.txt')).write_text('\n\n'.join(texts),encoding='utf8')
    font=ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc',20)
    for j in range(0,len(pages),4):
        canvas=Image.new('RGB',(1820,2600),'#dce1e5');draw=ImageDraw.Draw(canvas)
        for k,path in enumerate(pages[j:j+4]):
            img=Image.open(path).convert('RGB');img.thumbnail((895,1260));x=10+(k%2)*910;y=30+(k//2)*1300;canvas.paste(img,(x,y));draw.text((x,y-27),f'{p.stem} | p.{j+k+1}',font=font,fill='black')
        canvas.save(Q/(p.stem+f'_核验拼图{j//4+1}.png'))
    reports.append(dict(file=p.name,pages=len(d),all_pages_rendered=True))
(R/'validation'/'report_render_checks.json').write_text(json.dumps(reports,ensure_ascii=False,indent=2),encoding='utf8')
