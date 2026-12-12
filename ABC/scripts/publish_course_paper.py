"""Promote the checked course paper locally, preserving the previous document."""
from pathlib import Path
import hashlib,json,shutil
R=Path(__file__).resolve().parents[1]
audit=json.loads((R/'validation/course_paper_final/audit.json').read_text(encoding='utf8'))
assert audit['status']=='PASS_STRUCTURAL_AND_NUMERICAL' and audit['page_count']==18
source=R/'work/course_paper_final.docx';assert source.exists() and source.with_suffix('.pdf').exists()
target=R/'reports/ABC_课程论文_扩展版.docx'
backup=R/'reports/archive/ABC_课程论文_20261212_重写前.docx';backup.parent.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if not backup.exists():
    shutil.copy2(target,backup)
    if target.with_suffix('.pdf').exists():shutil.copy2(target.with_suffix('.pdf'),backup.with_suffix('.pdf'))
for destination in [target,R/'reports/ABC_课程论文_提交版.docx']:
    shutil.copy2(source,destination);shutil.copy2(source.with_suffix('.pdf'),destination.with_suffix('.pdf'))
record=dict(original_path=target.relative_to(R).as_posix(),submission_copy='reports/ABC_课程论文_提交版.docx',before_document=backup.relative_to(R).as_posix(),before_sha256=sha(backup),final_sha256=sha(target),pdf_sha256=sha(target.with_suffix('.pdf')),pages=18,references=26,figures=8,tables=8,identity_information='not supplied; no placeholders inserted',analyses='Frozen results unchanged; presentation and manuscript reorganized')
(R/'metadata/course_paper_revision.json').write_text(json.dumps(record,indent=2,ensure_ascii=False),encoding='utf8')
print(json.dumps(record,ensure_ascii=False))
