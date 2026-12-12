"""Prepare report and reproducibility appendix for a lossless Word InsertFile merge."""
import os
from pathlib import Path
import sys
from docx import Document

sys.stdout.reconfigure(encoding='utf8')
ROOT = Path(os.environ.get("ABC_WORKSPACE", str(Path(__file__).resolve().parents[1])))
OUT = ROOT / 'validation' / '合并文档'
OUT.mkdir(exist_ok=True)


def replace_text(paragraph, text):
    # Keep the original title/run formatting, including Chinese fonts.
    if paragraph.runs:
        paragraph.runs[0].text = text
        for run in paragraph.runs[1:]:
            run.text = ''
    else:
        paragraph.add_run(text)


main = Document(ROOT / 'reports' / 'pku26gXr3_实测版.docx')
for p in main.paragraphs:
    if p.text.startswith('附表A'):
        replace_text(p, '附件A　36个组蛋白物种及实际登录号')
# InsertFile writes at the final paragraph mark: reserve a separate paragraph
# so the first appendix title cannot join the report's final submission note.
boundary = main.add_paragraph()
boundary.paragraph_format.page_break_before = True
main.save(OUT / '正文及附件A.docx')

guide = Document(ROOT / 'reports' / '数据库实操与复现说明.docx')
replace_text(guide.paragraphs[0], '附件B　数据库实操与分析复现说明')
guide.paragraphs[0].paragraph_format.page_break_before = True
replace_text(guide.paragraphs[1], '对应正文所用序列、相似性搜索、比对与系统发生分析')
index = 0
for p in guide.paragraphs:
    if p.style.name == 'Heading 1':
        index += 1
        label = p.text.split('、', 1)[-1]
        replace_text(p, f'B.{index}　{label}')
    elif p.style.name == 'Heading 2' and p.text == '复现命令示例':
        replace_text(p, 'B.13.1　复现命令示例')
guide.save(OUT / '附件B.docx')
print('Prepared report and appendix; original documents unchanged.')
