"""Collect verification evidence, scan for credential-shaped strings, freeze hashes.

Run once before staging a release. No credentials are printed. The manifest
excludes itself, ignored work/env/tool directories and runtime bytecode.
"""
from pathlib import Path
import csv,hashlib,json,re,shutil,subprocess,zipfile
R=Path(__file__).resolve().parents[1];V=R/'validation/reproduction';V.mkdir(parents=True,exist_ok=True)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
for name,source in [('frozen_alignment','replay'),('fresh_alignment','reproduce')]:
    w=R/'work'/source
    shutil.copy2(w/'comparison.json',V/(name+'_comparison.json'))
    for file in ['run_status.json','results/analysis_summary.json']:
        shutil.copy2(w/file,V/(name+'_'+Path(file).name))
    logs=V/(name+'_logs');logs.mkdir(exist_ok=True)
    for p in (w/'results/logs').glob('*'):
        if p.is_file():shutil.copy2(p,logs/p.name)
    matrices=V/(name+'_matrices');matrices.mkdir(exist_ok=True)
    for n in ['histones','RT','plant_CENH3']:
        for suffix in ['.trim.faa','.treefile']:
            shutil.copy2(w/'results/trees'/(n+suffix),matrices/(n+suffix))
# Repository-owned code is LF; frozen data bytes are deliberately preserved.
protected={'data','results','figures','reports','validation','metadata','archive'}
for parent in [R,R/'scripts',R/'tests',R/'docs']:
    for path in parent.iterdir():
        if path.is_file() and path.suffix not in ['.gz','.zip','.docx','.pdf','.png']:
            raw=path.read_bytes()
            if b'\r\n' in raw:path.write_bytes(raw.replace(b'\r\n',b'\n'))
paths=subprocess.check_output(['git','-C',str(R.parent),'ls-files','--others','--cached','--exclude-standard','-z','--','ABC'],encoding='utf8').split('\0')
files=sorted({R.parent/p for p in paths if p and (R.parent/p).is_file()})
patterns=[re.compile(rb'sk-[A-Za-z0-9]{20,}'),re.compile(rb'gh[pousr]_[A-Za-z0-9]{25,}'),re.compile(rb'-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----')]
findings=[]
def scan(raw,label):
    if any(p.search(raw) for p in patterns):findings.append(label)
for p in files:
    if p.suffix.lower()=='.zip':
        with zipfile.ZipFile(p) as z:
            for member in z.namelist():scan(z.read(member),str(p.relative_to(R))+'!'+member)
    elif p.suffix.lower() not in ['.png','.pdf','.docx','.gz']:scan(p.read_bytes(),str(p.relative_to(R)))
if findings:raise RuntimeError('Credential-shaped content requires review in: '+', '.join(findings))
out=R/'metadata/files.sha256.tsv'
with out.open('w',encoding='utf8',newline='') as f:
    writer=csv.writer(f,delimiter='\t',lineterminator='\n');writer.writerow(['path','bytes','sha256'])
    for p in files:
        if p!=out:writer.writerow([p.relative_to(R).as_posix(),p.stat().st_size,sha(p)])
print(json.dumps(dict(files=len(files),total_bytes=sum(x.stat().st_size for x in files),credential_scan='No matching API-token/private-key patterns; not an exhaustive security audit',manifest=str(out))))
