"""Package the complete useful course handoff, excluding rebuildable caches and browser state."""
import os
from pathlib import Path
import zipfile,json,hashlib,sys
sys.stdout.reconfigure(encoding='utf8');R=Path(os.environ.get("ABC_WORKSPACE", str(Path(__file__).resolve().parents[1])));dst=R/'课程分析_报告代码与真实结果.zip'
allowed_analysis={'.tsv','.json','.jsonl','.txt','.log','.dat','.fa','.fna','.faa','.aln','.treefile','.contree','.iqtree','.bionj','.mldist','.newick','.nwk','.ufboot','.svg','.gz','.nex','.phy'}
selected=[]
for p in R.rglob('*'):
    if not p.is_file() or p==dst:continue
    rel=p.relative_to(R);parts=rel.parts;top=parts[0]
    if '__pycache__' in parts or 'ncbi_browser_profile' in parts or 'REXdb_DNA_ranges' in parts or '报告渲染' in parts:continue
    if p.name=='REXdb_DNA_plus_curated_TE.fna' or p.name.startswith(('render_probe','browser_probe','probe_','BLAST_debug')):continue
    if top=='results' and p.suffix not in allowed_analysis:continue
    if top=='validation' and p.suffix not in {'.json','.txt','.log'}:continue
    if top=='tools' and not ('iqtree-2.4.0-Linux-intel' in str(rel) or 'trimAl_Linux_x86-64' in str(rel) or 'figure_QA' in parts):continue
    if len(parts)==1 and p.suffix!='.md':continue
    selected.append(p)
with zipfile.ZipFile(dst,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for p in selected:z.write(p,str(p.relative_to(R)))
with zipfile.ZipFile(dst) as z:
    assert z.testzip() is None;names=z.namelist()
    assert 'reports/pku26gXr3_实测版.docx' in names and 'data/inputs/Viridiplantae_v4.0_ALL_DNA.fasta' in names
with dst.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
meta=dict(archive=dst.name,bytes=dst.stat().st_size,files=len(selected),sha256=h,zip_crc_verified=True,includes_full_public_reference_databases=True,excluded=['rebuildable BLAST indexes','duplicate combined nucleotide library','byte-range download cache','browser profile/cookies','large per-page rendering previews'])
(R/'validation'/'delivery_archive.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps(meta,ensure_ascii=False,indent=2),flush=True)
