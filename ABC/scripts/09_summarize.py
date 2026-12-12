"""Extract measured values and preserve unrooted bipartition support tables."""
import os
from pathlib import Path
import json,csv,re,collections
from Bio import Phylo,SeqIO
R=Path(os.environ.get("ABC_WORKSPACE", str(Path(__file__).resolve().parents[1])));D=R/'data/inputs';A=R/'results';O=R/'validation'
meta=json.loads((D/'histone_manifest.json').read_text()); hist={x['id']:x for x in meta}
def support(c):
    s=c.name or ''
    if '/' in s:
        try:a,b=map(float,s.split('/'));return [a,b]
        except ValueError:pass
    return None
def splitinfo(t,tips):
    allnames={c.name for c in t.get_terminals()}; comp=allnames-tips
    for c in t.get_nonterminals():
        names={x.name for x in c.get_terminals()}
        if names==tips or names==comp:return dict(split_present=True,support=support(c),size=len(tips))
    return dict(split_present=False,support=None,size=len(tips))
def export(c):return dict(name=c.name or '',length=c.branch_length or 0,confidence=c.confidence,support=getattr(c,'_original_edge_support',None),children=[export(x) for x in c.clades])
results=dict(histone_sequences=len(meta),histone_species=len({x['id'].split('_')[0] for x in meta}),histone_types=dict(collections.Counter(x['kind'] for x in meta)),species_groups=dict(collections.Counter(next(x['group'] for x in meta if x['id'].startswith(s+'_')) for s in {x['id'].split('_')[0] for x in meta})))
tree_data={};rtm=json.loads((D/'plant_RT_manifest.json').read_text());rtclasses={x['id']:x['clade'] for x in rtm}
cross=json.loads((D/'cross_RT_manifest.json').read_text());rtclasses.update({x['id']:'Fungal/vertebrate reference' for x in cross})
for name in ['histones','RT','plant_CENH3']:
    folder=A/'trees';t=Phylo.read(str(folder/(name+'.treefile')),'newick'); tips={x.name for x in t.get_terminals()}
    aln=list(SeqIO.parse(str(folder/(name+'.trim.faa')),'fasta'));L=len(aln[0]);seqs=[str(x.seq) for x in aln];cols=list(zip(*seqs))
    stats=dict(tips=len(tips),alignment_sites=L,variable_sites=sum(len(set(c)-{'-'})>1 for c in cols),parsimony_informative=sum(sum(n>=2 for n in collections.Counter(x for x in c if x!='-').values())>=2 for c in cols),gap_fraction=sum(s.count('-') for s in seqs)/(L*len(seqs)))
    text=(folder/(name+'.iqtree')).read_text();stats['model']=re.search(r'Best-fit model according to BIC: (\S+)',text).group(1)
    splits=[];edge_support={}
    for c in t.get_nonterminals():
        ns={x.name for x in c.get_terminals()};s=support(c)
        splits.append(dict(tips=';'.join(sorted(ns)),SHaLRT=s[0] if s else None,UFBoot=s[1] if s else None))
        if s:edge_support[frozenset(ns)]=s;edge_support[frozenset(tips-ns)]=s
    with (folder/(name+'_bipartitions.tsv')).open('w') as f:
        w=csv.DictWriter(f,fieldnames=['tips','SHaLRT','UFBoot'],delimiter='\t');w.writeheader();w.writerows(splits)
    if name=='histones':
        cen={x['id'] for x in meta if x['kind']=='CENH3'};h3=tips-cen
        stats['all_CENH3_split']=splitinfo(t,cen);stats['all_H3_split']=splitinfo(t,h3)
        for g in ['Plant','Animal','Fungi','Alveolate']:stats[g+'_CENH3_split']=splitinfo(t,{x['id'] for x in meta if x['kind']=='CENH3' and x['group']==g})
        # Display a midpoint root only, not a claim about ancestral direction.
        if stats['all_H3_split']['split_present']:
            edge=next(c for c in t.get_nonterminals() if {z.name for z in c.get_terminals()} in [h3,cen])
            t.root_with_outgroup(edge,outgroup_branch_length=(edge.branch_length or 0)/2);stats['display_root']='Root drawn on separating CENH3/H3 edge for display; evolutionary polarity unresolved'
        else:t.root_at_midpoint();stats['display_root']='Midpoint; rooting does not infer origin'
    elif name=='RT':
        for g in ['CRM','Tekay','Reina','Galadriel','Athila','Retand','Ale','SIRE']:stats[g+'_split']=splitinfo(t,{x['id'] for x in rtm if x['clade']==g})
        copia={x['id'] for x in rtm if x['clade'] in ['Ale','SIRE']};stats['copia_split']=splitinfo(t,copia)
        if stats['copia_split']['split_present']:t.root_with_outgroup(list(copia));stats['display_root']='Ty1/copia reference root'
        else:t.root_at_midpoint();stats['display_root']='Midpoint; sampled copia not monophyletic'
    else:
        stats['Hordeum_alpha_beta_split']=splitinfo(t,{'Hvu_CENH3a','Hvu_CENH3b'})
        stats['Hordeum_Secale_alpha_split']=splitinfo(t,{'Hvu_CENH3a','Ssy_CENH3a'})
        stats['Hordeum_Secale_beta_split']=splitinfo(t,{'Hvu_CENH3b','Ssy_CENH3b'})
        t.root_with_outgroup('Cre_CENH3a');stats['display_root']='Chlamydomonas reference root (sensitivity analysis)'
    # Support belongs to an unrooted edge, not a node label. Biopython rerooting
    # does not remap such labels; recover values using the original bipartitions.
    for c in t.get_nonterminals():c._original_edge_support=edge_support.get(frozenset(x.name for x in c.get_terminals()))
    t.ladderize();tree_data[name]=export(t.root);results[name]=stats
(A/'tree_plot_data.json').write_text(json.dumps(tree_data,indent=2));(A/'analysis_summary.json').write_text(json.dumps(results,indent=2))
print(json.dumps(results,indent=2))
with (D/'物种与序列清单.tsv').open('w',encoding='utf-8-sig') as f:
    w=csv.writer(f,delimiter='\t');w.writerow(['sequence_id','species','type','source_accession','length_aa','group','source','description'])
    for x in meta:w.writerow([x['id'],x['organism'],x['kind'],x['accession'],len(x['sequence']),x['group'],x['source'],x['description']])
