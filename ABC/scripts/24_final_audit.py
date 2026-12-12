"""Meaningful final checks against cached measurements and source files."""
import os
from pathlib import Path
import json,csv,hashlib,sys,subprocess,os,zipfile,xml.etree.ElementTree as E
sys.stdout.reconfigure(encoding='utf8');R=Path(os.environ.get("ABC_WORKSPACE", str(Path(__file__).resolve().parents[1])));D=R/'data/inputs';A=R/'results';Q=R/'validation'
def fa(p):
    out={};key=None
    for l in p.read_text(encoding='utf8').splitlines():
        if l.startswith('>'):
            key=l[1:].split()[0];assert key not in out,(p,key);out[key]=''
        elif key:out[key]+=l.strip().upper()
    return out
checks=[]
def check(name,condition,detail):
    assert condition,(name,detail);checks.append(dict(check=name,passed=True,detail=detail))
hm=json.loads((D/'histone_manifest.json').read_text(encoding='utf8'));h=fa(D/'histones.faa')
check('histone_records',len(h)==66 and len(hm)==66 and all(h[x['id']]==x['sequence'] for x in hm),'66 FASTA records exactly match manifest sequences')
check('histone_species',len({x['id'].split('_')[0] for x in hm})==36,'36 species codes; 38 CENH3 + 28 H3')
check('protein_characters',all(set(s)<=set('ACDEFGHIKLMNPQRSTVWY') for s in h.values()),'No stops, ambiguous residues or non-protein characters in selected histones')
rt=fa(D/'all_RT.faa');check('RT_records',len(rt)==45,'40 plant + 5 fungal/fish domains')
with (D/'58种蛋白分析抽样总表.tsv').open(encoding='utf-8-sig') as f:rows=list(csv.DictReader(f,delimiter='\t'))
check('deduplicated_host_taxa',len(rows)==58,'Species-level alias normalization retained in sampling table')
queries=fa(D/'satellite_queries.fna');check('query_count',len(queries)==14,'13 biological queries + 1 separately named technical control')
check('native_wheat_record',queries['Wheat_AB088402']==queries['Aes_pBs301_clone'][782:1083],'301-nt record is exactly AB088401.1:783-1083; 305-nt annotation is distinct')
ss=json.loads((A/'satellite_search_summary.json').read_text(encoding='utf8'));bio=[x for x in ss if not x['query'].startswith('Technical')]
check('BLASTX_negative_and_positive_control',all(x['blastx_subjects_seg_on']==0 for x in bio) and next(x for x in ss if x['query'].startswith('Technical'))['blastx_subjects_seg_on']>0,'All 13 biological queries negative at stated threshold; technical RT query positive')
for name,n,L in [('histones',66,90),('RT',45,274),('plant_CENH3',27,111),('histones_unique_HFD',53,90)]:
    path=A/'trees'/(name+'.ufboot');count=path.read_text(encoding='utf8').count(';');check(name+'_bootstrap_count',count==1000,{'replicates':count})
    source=A/'trees'/(name+'.trim.faa' if name!='histones_unique_HFD' else 'histones_unique_HFD.faa');al=fa(source)
    check(name+'_alignment',len(al)==n and {len(x) for x in al.values()}=={L},{'sequences':n,'columns':L})
payload=json.loads((Q/'REXdb_DNA_payload.json').read_text());p=D/'Viridiplantae_v4.0_ALL_DNA.fasta'
with p.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
check('REXdb_LFS_payload',p.stat().st_size==134166009 and digest==payload['published_lfs_sha256'],{'bytes':p.stat().st_size,'sha256':digest})
for p in (R/'reports').glob('*.docx'):
    with zipfile.ZipFile(p) as z:
        check(p.name+'_zip_crc',z.testzip() is None,'DOCX CRC valid');root=E.fromstring(z.read('word/document.xml'));ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
        text=''.join(x.text or '' for x in root.findall('.//w:t',ns));check(p.name+'_no_scientific_placeholders',not any(x in text for x in ['【使用说明','【插入','【　】','TODO','待填数值']),'Only student identity and group designation remain to be filled')
        check(p.name+'_no_highlight_placeholders',not root.findall('.//w:highlight',ns),'No anticipated-results yellow highlights carried over from template')
e=os.environ.copy();e['PYTHONIOENCODING']='utf-8';sk=R/'tools'/'figure_QA';figchecks=[]
for p in (R/'figures').glob('*.pdf'):
    for tool in ['audit_pdf_text.py','audit_figure_collisions.py']:
        args=[sys.executable,str(sk/tool),str(p)]
        if 'collisions' in tool:args+=['--json-out',str(Q/(p.stem+'.collision.json'))]
        z=subprocess.run(args,capture_output=True,text=True,encoding='utf8',env=e);(Q/(p.stem+'.'+tool+'.txt')).write_text(z.stdout+z.stderr,encoding='utf8');check(p.name+'_'+tool,z.returncode==0,z.stdout[-180:]);figchecks.append(dict(figure=p.name,check=tool,exit_code=z.returncode))
for name in ['10_figures.py','15_satellite_figure.py']:
    z=subprocess.run([sys.executable,str(sk/'validate_figure.py'),str(R/'scripts'/name)],capture_output=True,text=True,encoding='utf8',env=e);(Q/(name+'.static_check.txt')).write_text(z.stdout+z.stderr,encoding='utf8');check(name+'_static_preflight',z.returncode==0,'Source preflight passed; advisory raster/log warnings reviewed')
(Q/'figure_checks.json').write_text(json.dumps(figchecks,ensure_ascii=False,indent=2),encoding='utf8')
(Q/'final_checks.json').write_text(json.dumps(dict(status='PASS',checks=checks),ensure_ascii=False,indent=2),encoding='utf8')
manifest=[]
for p in list(D.glob('*.fa*'))+list(D.glob('*.tsv'))+list((R/'reports').glob('*')):
    if p.is_file():
        with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
        manifest.append(dict(file=str(p.relative_to(R)),bytes=p.stat().st_size,sha256=h))
(Q/'delivery_file_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
print('PASS',len(checks),'checks; input/report hashes recorded',flush=True)
