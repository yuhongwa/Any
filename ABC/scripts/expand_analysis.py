"""Versioned extension: yeast/algal histones and cellular/viral RT domains.

Inputs are cached accession-backed records; new results use deterministic
MAFFT refinement (--threadit 0). No viral sequence is included in HFD trees.
"""
from pathlib import Path
from collections import Counter, defaultdict
import argparse
import csv
import gzip
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from Bio import SeqIO, Phylo

ROOT=Path(__file__).resolve().parents[1]
D=ROOT/'data/expansion_v2';BASE=ROOT/'data/inputs'


def writefa(rows,path):
    path.write_text(''.join('>'+x['id']+'\n'+x['sequence']+'\n' for x in rows),encoding='utf8')


def inputs():
    original=json.loads((BASE/'histone_manifest.json').read_text(encoding='utf8'))
    selection=json.loads((D/'histone_selection.json').read_text(encoding='utf8'))
    added=[z for x in selection for z in x['included']]
    for x in added:
        if x['id']=='Cme_CENH3':
            x['annotation_basis']='CME099C / CYME_CME099C; 275 aa; DOI:10.1111/j.1365-313X.2006.03024.x'
    hist=original+added
    writefa(sorted(hist,key=lambda x:x['id']),D/'histones_expanded.faa')
    (D/'histones_expanded_manifest.json').write_text(json.dumps(hist,ensure_ascii=False,indent=2),encoding='utf8')
    rt=[dict(id=x.id,sequence=str(x.seq),group='Original_reference') for x in SeqIO.parse(BASE/'all_RT.faa','fasta')]
    oldrt=json.loads((BASE/'plant_RT_manifest.json').read_text(encoding='utf8'))
    clades={x['id']:x['clade'] for x in oldrt}
    hosts={x['id']:x['Species'] for x in oldrt}
    hosts.update({x['id']:x['organism'] for x in json.loads((BASE/'cross_RT_manifest.json').read_text(encoding='utf8'))})
    for x in rt:x.update(organism=hosts[x['id']],clade=clades.get(x['id'],'Fungal_fish_reference'))
    for target in json.loads((D/'pol_selection.json').read_text(encoding='utf8')):
        for x in target['included']:
            if not x['rt_domains']:continue
            f=sorted(x['rt_domains'],key=lambda z:z['start'])[0]
            seq=x['sequence'][f['start']-1:f['end']]
            if not set(seq)<=set('ACDEFGHIKLMNPQRSTVWY'):raise ValueError(x['id'])
            rt.append(dict(id=x['id']+'_RT',sequence=seq,group=x['group'],organism=x['organism'],clade=x['group'],accession=x['accession'],source_url=x['source_url'],coordinates_aa_1based=[f['start'],f['end']],domain_annotation=f['description']))
    info={x['REXdb_ID']:x for x in csv.DictReader((BASE/'Viridiplantae_v4.0_ALL_info-species-source_taxid').open(encoding='utf8'),delimiter='\t')}
    classification={a[0]:a[-1] for line in (BASE/'Viridiplantae_v4.0.classification').read_text().splitlines() if (a:=line.split('\t'))}
    candidates=defaultdict(list)
    species={'Chlamydomonas reinhardtii','Volvox carteri','Micromonas commoda','Chlorella vulgaris'}
    with gzip.open(ROOT/'data/external/Viridiplantae_v4.0.fasta.gz','rt',encoding='utf8') as stream:
        for record in SeqIO.parse(stream,'fasta'):
            if not record.id.startswith(('Ty1-RT__','Ty3-RT__')):continue
            rid=record.id.split('__')[1];meta=info.get(rid,{})
            if meta.get('Species') not in species:continue
            seq=str(record.seq)
            if 100<=len(seq)<=350 and set(seq)<=set('ACDEFGHIKLMNPQRSTVWY'):
                candidates[meta['Species']].append((rid,classification.get(rid,'unknown'),seq))
    for organism,items in sorted(candidates.items()):
        used=set();taken=0
        for rid,clade,seq in sorted(items):
            if clade in used:continue
            used.add(clade);taken+=1
            rt.append(dict(id='Alga_'+rid,sequence=seq,group='Algal_LTR',organism=organism,clade=clade,accession=rid,source_url='https://github.com/repeatexplorer/rexdb',domain_annotation='REXdb annotated RT domain'))
            if taken==2:break
    rt.sort(key=lambda x:x['id'])
    writefa(rt,D/'RT_expanded.faa');writefa([x for x in rt if x['group']!='Retrovirus'],D/'RT_cellular.faa')
    (D/'RT_expanded_manifest.json').write_text(json.dumps(rt,ensure_ascii=False,indent=2),encoding='utf8')
    rows=[]
    for x in added+[x for x in rt if x['group']!='Original_reference']:
        rows.append(dict(sequence_id=x['id'],organism=x['organism'],module=x.get('kind','RT'),group=x['group'],accession=x['accession'],length=len(x['sequence']),source_url=x.get('source_url',''),coordinates_aa_1based=json.dumps(x.get('coordinates_aa_1based',[])),sequence_sha256=hashlib.sha256(x['sequence'].encode()).hexdigest(),annotation_basis=x.get('annotation_basis',x.get('domain_annotation',x.get('evidence','')))))
    with (D/'added_sequences.tsv').open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter='\t');w.writeheader();w.writerows(rows)
    species_name=lambda x:{'Physcomitrella patens':'Physcomitrium patens','Brassica campestris':'Brassica rapa'}.get(' '.join(x['organism'].split()[:2]),' '.join(x['organism'].split()[:2]))
    counts=dict(histone_species=len({species_name(x) for x in hist}),CENH3_species=len({species_name(x) for x in hist if x['kind']=='CENH3'}),histone_sequences=len(hist),CENH3_sequences=sum(x['kind']=='CENH3' for x in hist),H3_sequences=sum(x['kind']=='H3' for x in hist),new_histone_records=len(added),new_CENH3_species=sorted(x['organism'] for x in added if x['kind']=='CENH3'),RT_sequences=len(rt),RT_viral_sequences=sum(x['group']=='Retrovirus' for x in rt),RT_new_algal_sequences=sum(x['group']=='Algal_LTR' for x in rt),RT_new_algal_hosts=sorted({x['organism'] for x in rt if x['group']=='Algal_LTR'}),RT_yeast_Ty_sequences=sum(x['group'].startswith('Yeast_Ty') for x in rt))
    (D/'sampling_summary.json').write_text(json.dumps(counts,ensure_ascii=False,indent=2),encoding='utf8')
    return hist,rt,counts


def run(out):
    hist,rt,counts=inputs()
    out.mkdir(parents=True,exist_ok=True);(out/'logs').mkdir(exist_ok=True)
    iq=os.environ.get('ABC_IQTREE') or shutil.which('iqtree2') or shutil.which('iqtree')
    trim=os.environ.get('ABC_TRIMAL') or shutil.which('trimal')
    if not iq or not trim:raise RuntimeError('Install IQ-TREE 2.4.0 and trimAl 1.5.1, or set ABC_IQTREE/ABC_TRIMAL')
    log=[]
    def command(args,stdout=None):
        start=time.time();p=subprocess.run(list(map(str,args)),capture_output=True,text=True)
        name=Path(args[0]).name+'_'+str(len(log))+'.log'
        (out/'logs'/name).write_text(p.stdout+'\n'+p.stderr,encoding='utf8')
        log.append(dict(command=list(map(str,args)),returncode=p.returncode,seconds=round(time.time()-start,3),log=name))
        (out/'commands.json').write_text(json.dumps(log,indent=2),encoding='utf8')
        if p.returncode:raise RuntimeError(p.stderr[-1500:])
        if stdout:stdout.write_text(p.stdout,encoding='utf8')
    results=dict(sampling=counts,analyses={})
    for name,input_file in [('histones_expanded',D/'histones_expanded.faa'),('RT_expanded',D/'RT_expanded.faa'),('RT_cellular',D/'RT_cellular.faa')]:
        print('EXPANDED',name,flush=True)
        alignment=out/(name+'.mafft.faa')
        command(['mafft','--thread','2','--threadit','0','--localpair','--maxiterate','1000',input_file],alignment)
        target=alignment
        if name.startswith('histones'):
            aligned={x.id:str(x.seq) for x in SeqIO.parse(alignment,'fasta')};ref=aligned['Hsa_H3'];pos=0;indices=[]
            for i,ch in enumerate(ref):
                if ch!='-':pos+=1
                if 45<=pos<=135:indices.append(i)
            target=out/(name+'.anchor.faa');writefa([dict(id=k,sequence=s[indices[0]:indices[-1]+1]) for k,s in aligned.items()],target)
        matrix=out/(name+'.trim.faa');command([trim,'-in',target,'-out',matrix,'-automated1'])
        records=list(SeqIO.parse(matrix,'fasta'));n=len(records);cols=len(records[0]);assert cols>=60,'Too few shared positions for an interpretable exploratory tree'
        command([iq,'-s',matrix,'-m','MFP','-B','1000','--alrt','1000','-bnni','-T','2','--seed','20261212','--keep-ident','--prefix',out/name])
        tree=Phylo.read(out/(name+'.treefile'),'newick');tips={x.name for x in tree.get_terminals()}
        groups={}
        if name.startswith('histones'):
            groups['CENH3']={x['id'] for x in hist if x['kind']=='CENH3'}
            groups['Yeast_CENH3']={x['id'] for x in hist if x['kind']=='CENH3' and (x.get('group')=='Yeast' or x['id'] in ['Sce_CENH3','Spo_CENH3'])}
        else:
            groups['CRM']={x['id'] for x in rt if x.get('clade')=='CRM'}
            if name=='RT_expanded':groups['Retroviruses']={x['id'] for x in rt if x['group']=='Retrovirus'}
        splits={}
        for label,ids in groups.items():
            found=None
            for clade in tree.get_nonterminals():
                s={x.name for x in clade.get_terminals()}
                if s==ids or s==tips-ids:
                    if clade.name and '/' in clade.name:found=list(map(float,clade.name.split('/')))
            splits[label]=dict(size=len(ids),support=found,split_present=found is not None)
        diagnostic=(out/(name+'.iqtree')).read_text()
        result=dict(sequences=n,retained_sites=cols,model=re.search(r'Best-fit model according to BIC: (\S+)',diagnostic).group(1),gap_fraction=sum(str(x.seq).count('-') for x in records)/(n*cols),splits=splits,bootstrap_replicates=(out/(name+'.ufboot')).read_text().count(';'),alignment_policy='MAFFT L-INS-i; --threadit 0; trimAl automated1',root_policy='unrooted; display root does not establish evolutionary direction')
        results['analyses'][name]=result
        (out/'expansion_summary.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(results,ensure_ascii=False,indent=2),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,default=ROOT/'work/expansion_v2');p.add_argument('--inputs-only',action='store_true');a=p.parse_args()
    if a.inputs_only: print(json.dumps(inputs()[2],ensure_ascii=False,indent=2))
    else:run(a.out.resolve())
