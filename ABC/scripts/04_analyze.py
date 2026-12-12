"""Run real CPU analyses under WSL Ubuntu. No simulated alignments or trees.
Usage: bioenv/python 04_analyze.py [search|trees]
"""
import os
from pathlib import Path
import subprocess as S,sys,json,csv,time,re
from Bio import SeqIO
R=Path(os.environ.get("ABC_WORKSPACE", str(Path(__file__).resolve().parents[1]))); D=R/'data/inputs'; A=R/'results'; T=R/'tools'
import shutil
TRIM=Path(os.environ.get('ABC_TRIMAL') or shutil.which('trimal') or str(T/'trimAl_Linux_x86-64'/'trimal'))
IQ=Path(os.environ.get('ABC_IQTREE') or shutil.which('iqtree2') or shutil.which('iqtree') or str(T/'iqtree-2.4.0-Linux-intel'/'bin'/'iqtree2'))
def fa(path):return {x.id:str(x.seq) for x in SeqIO.parse(str(path),'fasta')}
def writefa(rows,path):path.write_text(''.join('>'+k+'\n'+v+'\n' for k,v in rows.items()))
def run(args,out=None):
    args=[str(x) for x in args];print('RUN',' '.join(args),flush=True)
    ts=time.time();p=S.run(args,capture_output=True,text=True,cwd=A/'trf' if Path(args[0]).name=='trf' else R)
    logs=A/'logs';logs.mkdir(exist_ok=True)
    with (logs/'commands.jsonl').open('a') as f:f.write(json.dumps(dict(command=args,elapsed_seconds=time.time()-ts,returncode=p.returncode,stdout=p.stdout if out is None else str(out),stderr=p.stderr))+'\n')
    if out:out.write_text(p.stdout)
    if p.returncode:raise RuntimeError(p.stderr[-3000:]+p.stdout[-1000:])
    return p.stdout
def main_search():
    b=A/'blast';b.mkdir(exist_ok=True)
    for name,f,typ in [('te',D/'TE_DNA.fna','nucl'),('rex',D/'Viridiplantae_v4.0.fasta','prot'),('cross',D/'cross_pol_and_gag.faa','prot')]:
        run(['makeblastdb','-in',f,'-dbtype',typ,'-out',b/name])
    fmt='6 qseqid sseqid pident length mismatch gapopen qstart qend sstart send evalue bitscore qlen slen'
    for dust in ['yes','no']:
        run(['blastn','-task','blastn','-query',D/'satellite_queries.fna','-db',b/'te','-evalue','1e-5','-word_size','7','-dust',dust,'-num_threads','2','-outfmt',fmt,'-max_target_seqs','100'],b/('satellite_blastn_dust_'+dust+'.tsv'))
    for seg in ['yes','no']:
        run(['blastx','-query',D/'satellite_queries.fna','-db',b/'rex','-evalue','1e-3','-seg',seg,'-num_threads','2','-outfmt',fmt,'-max_target_seqs','100'],b/('satellite_blastx_seg_'+seg+'.tsv'))
    run(['blastp','-query',D/'plant_RT.faa','-db',b/'cross','-evalue','1e-10','-seg','yes','-num_threads','2','-outfmt',fmt,'-max_target_seqs','50'],b/'RT_to_cross_pol.tsv')
    pol=fa(D/'cross_pol_and_gag.faa');meta=json.loads((D/'cross_protein_manifest.json').read_text()); chosen={}
    for l in (b/'RT_to_cross_pol.tsv').read_text().splitlines():
        x=l.split('\t'); sid=x[1];ac=sid.split('_')[0]
        if ac not in ['L35053','L34658','AF030881','AB062507','AF314096','AB028236','AF104899']:continue
        cov=(int(x[7])-int(x[6])+1)/int(x[12]);score=float(x[11])
        if cov<.75:continue
        if ac not in chosen or score>chosen[ac]['bitscore']:
            chosen[ac]=dict(id=ac+'_RT',sequence=pol[sid][int(x[8])-1:int(x[9])],protein=sid,start=int(x[8]),end=int(x[9]),bitscore=score,query=x[0],query_coverage=cov,evalue=float(x[10]),organism=next(r['organism'] for r in meta if r['id']==sid))
    (D/'cross_RT_manifest.json').write_text(json.dumps(list(chosen.values()),indent=2));rt=fa(D/'plant_RT.faa');rt.update({c['id']:c['sequence'] for c in chosen.values()});writefa(rt,D/'all_RT.faa')
    print('Cross reference domains',[(x['id'],len(x['sequence'])) for x in chosen.values()],flush=True)
    # Actual local alignments and native dotmatcher evidence.
    em=A/'emboss';em.mkdir(exist_ok=True); qs=fa(D/'satellite_queries.fna');tes=fa(D/'TE_DNA.fna')
    for q,t in [('Aes_pBs301_clone','AY040832.1'),('Aes_pBs301_repeat','AY040832.1'),('Zma_CRM4TR_candidate','AY129008.1')]:
        qp=em/(q+'.fa');tp=em/(t+'.fa');writefa({q:qs[q]},qp);writefa({t:tes[t]},tp)
        run(['water','-asequence',qp,'-bsequence',tp,'-gapopen','10','-gapextend','.5','-datafile','EDNAFULL','-outfile',em/(q+'_water.txt'),'-auto'])
        run(['dotmatcher','-asequence',qp,'-bsequence',tp,'-windowsize','10','-threshold','23','-graph','svg','-goutfile',em/(q+'_dot'),'-auto'])
    run(['dotmatcher','-asequence',D/'array_5kb.fna','-bsequence',D/'array_5kb.fna','-windowsize','10','-threshold','23','-graph','svg','-goutfile',em/'array_self_dot','-auto'])
    # Independently identify rice clone's tandem unit, retaining original .dat.
    rice=A/'trf'/'CentO_clone.fa';writefa({'AF058902.1':qs['Osa_CentO_clone']},rice)
    run([os.environ.get('ABC_TRF', 'trf'),rice,'2','7','7','80','10','50','2000','-d','-h'])
def trees():
    tr=A/'trees';tr.mkdir(exist_ok=True)
    # Executables are provided by the environment; do not chmod system tools.
    run(['makeblastdb','-in',D/'histones.faa','-dbtype','prot','-out',A/'blast'/'histones'])
    h=fa(D/'histones.faa');writefa({k:h[k] for k in ['Hsa_CENH3','Ath_CENH3']},D/'CENH3_blast_queries.faa')
    run(['blastp','-query',D/'CENH3_blast_queries.faa','-db',A/'blast'/'histones','-evalue','1e-5','-seg','yes','-num_threads','2','-outfmt','6 qseqid sseqid pident length qstart qend sstart send evalue bitscore qlen slen','-max_target_seqs','200'],A/'blast'/'CENH3_blastp.tsv')
    for name,f in [('histones',D/'histones.faa'),('RT',D/'all_RT.faa')]:
        aln=tr/(name+'.mafft.faa');run(['mafft','--thread','2','--localpair','--maxiterate','1000',f],aln)
        triminput=aln
        if name=='histones':
            a=fa(aln);ref=a['Hsa_H3'];pos=0;inds=[]
            for i,c in enumerate(ref):
                if c!='-':pos+=1
                if 45<=pos<=135:inds.append(i)
            triminput=tr/'histones.HFD_anchor.faa';writefa({k:v[inds[0]:inds[-1]+1] for k,v in a.items()},triminput)
            (tr/'histones_HFD_coordinates.json').write_text(json.dumps(dict(reference='Hsa_H3 P68431',residues='45-135 inclusive',alignment_columns_1based=[inds[0]+1,inds[-1]+1],rationale='Conserved H3 fold region; N-terminal tail excluded before automated column filtering'),indent=2))
        trimmed=tr/(name+'.trim.faa');run([TRIM,'-in',triminput,'-out',trimmed,'-automated1'])
        run([IQ,'-s',trimmed,'-m','MFP','-B','1000','--alrt','1000','-bnni','-T','2','--seed','20261211','--keep-ident','--prefix',tr/name])
    # A plant-only sensitivity tree avoids relying solely on the short pan-eukaryotic HFD alignment.
    meta=json.loads((D/'histone_manifest.json').read_text());ids={x['id'] for x in meta if x['group']=='Plant' and x['kind']=='CENH3'}
    a=fa(tr/'histones.mafft.faa');writefa({k:v for k,v in a.items() if k in ids},tr/'plant_CENH3.fullaln.faa')
    # Re-align unaligned plant proteins, then trim; this is a distinct sensitivity analysis.
    writefa({x['id']:x['sequence'] for x in meta if x['id'] in ids},tr/'plant_CENH3.faa')
    run(['mafft','--thread','2','--localpair','--maxiterate','1000',tr/'plant_CENH3.faa'],tr/'plant_CENH3.mafft.faa')
    run([TRIM,'-in',tr/'plant_CENH3.mafft.faa','-out',tr/'plant_CENH3.trim.faa','-automated1'])
    run([IQ,'-s',tr/'plant_CENH3.trim.faa','-m','MFP','-B','1000','--alrt','1000','-bnni','-T','2','--seed','20261211','--keep-ident','--prefix',tr/'plant_CENH3'])
if __name__=='__main__':
    if sys.argv[1]=='search':main_search()
    elif sys.argv[1]=='trees':trees()
