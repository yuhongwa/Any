"""BLASTP the newly admitted histones/RTs against frozen reference databases."""
from pathlib import Path
import argparse,csv,gzip,json,shutil,subprocess,sys,os
R=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,default=R/'work/expansion_v2/blast');p.add_argument('--work',type=Path,default=R/'work/expansion_search');args=p.parse_args()
O=args.out.resolve();O.mkdir(parents=True,exist_ok=True)
W=args.work.resolve();W.mkdir(parents=True,exist_ok=True)
def run(args):
    p=subprocess.run(list(map(str,args)),capture_output=True,text=True)
    with (O/'commands.log').open('a',encoding='utf8') as f:f.write(json.dumps(list(map(str,args)))+'\n'+p.stdout+p.stderr+'\n')
    p.check_returncode()
hist=json.loads((R/'data/expansion_v2/histones_expanded_manifest.json').read_text(encoding='utf8'))
old={x['id'] for x in json.loads((R/'data/inputs/histone_manifest.json').read_text(encoding='utf8'))}
rt=json.loads((R/'data/expansion_v2/RT_expanded_manifest.json').read_text(encoding='utf8'))
protein=W/'REXdb_domains.faa'
with gzip.open(R/'data/external/Viridiplantae_v4.0.fasta.gz','rb') as a,protein.open('wb') as b:shutil.copyfileobj(a,b)
summary=[]
for module,rows,db in [('histones',[x for x in hist if x['id'] not in old],R/'data/inputs/histones.faa'),('RT',[x for x in rt if x['group']!='Original_reference'],protein)]:
    query=W/(module+'.faa');query.write_text(''.join('>'+x['id']+'\n'+x['sequence']+'\n' for x in rows))
    run(['makeblastdb','-in',db,'-dbtype','prot','-out',W/module])
    output=O/(module+'_blastp.tsv')
    run(['blastp','-query',query,'-db',W/module,'-seg','yes','-evalue','1e-5','-num_threads','2','-max_target_seqs','10','-outfmt','6 qseqid sseqid pident length qstart qend sstart send evalue bitscore qlen slen','-out',output])
    hits={}
    for line in output.read_text().splitlines():
        x=line.split('\t');hits.setdefault(x[0],[]).append(x)
    for row in rows:
        top=sorted(hits.get(row['id'],[]),key=lambda x:(float(x[8]),-float(x[9])))[0] if row['id'] in hits else None
        summary.append(dict(module=module,query=row['id'],accession=row['accession'],reference_scope='66 archived histones' if module=='histones' else 'REXdb Viridiplantae v4 protein domains',hits=len(hits.get(row['id'],[])),top_subject=top[1] if top else None,evalue=top[8] if top else None,identity_percent=float(top[2]) if top else None,alignment_length=int(top[3]) if top else None,note='Local similarity supports a related domain; not a function/ancestry test.'))
(O/'search_summary.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False),encoding='utf8')
print('Completed expansion BLASTP:',len(summary),'queries')
