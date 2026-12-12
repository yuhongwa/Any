"""Collapse exact HFD haplotypes to assess dependence on duplicate controls."""
import os
from pathlib import Path
import sys,json,importlib,collections
from Bio import Phylo
R=Path(os.environ.get("ABC_WORKSPACE", str(Path(__file__).resolve().parents[1])));sys.path.insert(0,str(Path(__file__).parent));m=importlib.import_module('04_analyze');A=m.A;D=m.D;t=A/'trees'
aln=m.fa(t/'histones.trim.faa');meta={x['id']:x for x in json.loads((D/'histone_manifest.json').read_text())};groups=collections.defaultdict(list)
for k,v in aln.items():groups[v].append(k)
rep={};cen=set();mapping=[]
for s,ids in groups.items():
    assert len({meta[k]['kind'] for k in ids})==1,'Identical HFD across biological classes needs explicit treatment'
    k=sorted(ids)[0];rep[k]=s
    if meta[k]['kind']=='CENH3':cen.add(k)
    mapping.append(dict(representative=k,members=ids,kind=meta[k]['kind']))
m.writefa(rep,t/'histones_unique_HFD.faa');(t/'histones_unique_HFD_groups.json').write_text(json.dumps(mapping,indent=2))
m.run([m.IQ,'-s',t/'histones_unique_HFD.faa','-m','LG+G4','-B','1000','--alrt','1000','-bnni','-T','2','--seed','20261211','--prefix',t/'histones_unique_HFD'])
tree=Phylo.read(str(t/'histones_unique_HFD.treefile'),'newick');allids={x.name for x in tree.get_terminals()};result=None
for c in tree.get_nonterminals():
    n={x.name for x in c.get_terminals()}
    if n==cen or n==allids-cen:
        if c.name and '/' in c.name: result=list(map(float,c.name.split('/')))
(t/'histones_unique_HFD_summary.json').write_text(json.dumps(dict(original_sequences=len(aln),unique_sequences=len(rep),CENH3_representatives=len(cen),alignment_sites=len(next(iter(aln.values()))),model='LG+G4',CENH3_H3_split_support=result),indent=2));print('Sensitivity',len(rep),result,flush=True)
