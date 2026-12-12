"""Final broad database searches after validating the complete LFS payload.
Technical positive controls are labelled separately and never counted as origin evidence.
"""
import os
from pathlib import Path
import sys,json,csv,re,hashlib,importlib,collections
R=Path(os.environ.get("ABC_WORKSPACE", str(Path(__file__).resolve().parents[1])));sys.path.insert(0,str(Path(__file__).parent));m=importlib.import_module('04_analyze');D=m.D;A=m.A
assert json.loads((R/'validation'/'REXdb_DNA_payload.json').read_text())['verified']
qs=json.loads((D/'satellite_manifest.json').read_text());qs=[q for q in qs if not q['id'].startswith(('Osa_CentO_TRF','Technical_'))]
for l in (A/'trf'/'CentO_clone.fa.2.7.7.80.10.50.2000.dat').read_text().splitlines():
    a=l.split()
    if a and a[0].isdigit() and int(a[2])==155:
        qs.append(dict(id='Osa_CentO_TRF_consensus',accession='AF058902.1',sequence=a[13],kind='TRF_consensus',coordinates=f'{a[0]}-{a[1]}',source='TRF 155-bp period; consensus has indels and is 157 nt'));break
# Choose a source-cereba RT segment via the prior protein-domain alignment, not an arbitrary low-complexity gag tail.
lines=[l.split('\t') for l in (A/'blast'/'RT_to_cross_pol.tsv').read_text().splitlines() if '\tAY040832_AAK94516\t' in l]
top=max(lines,key=lambda a:float(a[11]));pstart=int(top[8]);parent=m.fa(D/'TE_DNA.fna')['AY040832.1'];start=1399+(pstart-1)*3
qs.append(dict(id='Technical_cereba_RT_300nt',accession='AY040832.1',sequence=parent[start-1:start+299],kind='TECHNICAL_POSITIVE_CONTROL',coordinates=f'{start}-{start+299}',source='Synthetic extraction of a real annotated source segment; validates search, not evolutionary origin'))
mf=importlib.import_module('01_collect');mf.fasta(qs,D/'satellite_queries.fna');(D/'satellite_manifest.json').write_text(json.dumps(qs,ensure_ascii=False,indent=2))
combined=D/'REXdb_DNA_plus_curated_TE.fna'
with combined.open('wb') as out:
    with (D/'Viridiplantae_v4.0_ALL_DNA.fasta').open('rb') as f:
        import shutil;shutil.copyfileobj(f,out)
    out.write(b'\n');out.write((D/'TE_DNA.fna').read_bytes())
b=A/'blast';m.run(['makeblastdb','-in',combined,'-dbtype','nucl','-out',b/'full_te'])
fmt='6 qseqid sseqid pident length mismatch gapopen qstart qend sstart send evalue bitscore qlen slen qseq sseq'
for dust in ['yes','no']:
    m.run(['blastn','-task','blastn','-query',D/'satellite_queries.fna','-db',b/'full_te','-evalue','1e-5','-word_size','7','-dust',dust,'-num_threads','2','-outfmt',fmt,'-max_target_seqs','5000'],b/('FINAL_blastn_dust_'+dust+'.tsv'))
for seg in ['yes','no']:
    m.run(['blastx','-query',D/'satellite_queries.fna','-db',b/'rex','-evalue','1e-3','-seg',seg,'-num_threads','2','-outfmt',fmt,'-max_target_seqs','5000'],b/('FINAL_blastx_seg_'+seg+'.tsv'))
manifest=dict(nucleotide_records=sum(1 for l in combined.open() if l.startswith('>')),nucleotide_bp=sum(len(l.strip()) for l in combined.open() if not l.startswith('>')),protein_domains=sum(1 for l in (D/'Viridiplantae_v4.0.fasta').open() if l.startswith('>')),queries=[dict(id=q['id'],length=len(q['sequence']),kind=q.get('kind')) for q in qs])
(A/'final_database_scope.json').write_text(json.dumps(manifest,indent=2));print(json.dumps(manifest,indent=2),flush=True)
