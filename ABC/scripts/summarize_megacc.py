"""Compare key unrooted splits, retaining support-unit/method differences."""
from pathlib import Path
import csv,json,shutil
from Bio import SeqIO,Phylo
R=Path(__file__).resolve().parents[1];O=R/'mega/04_MEGACC_results'
H=json.loads((R/'data/expansion_v2/histones_expanded_manifest.json').read_text(encoding='utf8'))
RT=json.loads((R/'data/expansion_v2/RT_expanded_manifest.json').read_text(encoding='utf8'))
summary=[]
for name,groups in [('histones_expanded',{'CENH3_H3':{x['id'] for x in H if x['kind']=='CENH3'}}),('RT_expanded',{'CRM':{x['id'] for x in RT if x['clade']=='CRM'},'Retroviruses':{x['id'] for x in RT if x['group']=='Retrovirus'}}),('wheat_family_7',{})]:
    path=O/(name+'_NJ_MEGA12.nwk');tree=Phylo.read(path,'newick');alltips={x.name for x in tree.get_terminals()};splits={}
    for label,group in groups.items():
        values=[c.confidence*100 for c in tree.get_nonterminals() if {x.name for x in c.get_terminals()} in (group,alltips-group) and c.confidence is not None]
        splits[label]=dict(split_present=bool(values),standard_bootstrap_percent=values[0] if values else None)
    aln=list(SeqIO.parse(R/'mega/02_alignments'/(name+'.fasta'),'fasta'))
    included=sum(all(str(x.seq)[i] not in '-?X' for x in aln) for i in range(len(aln[0])))
    for c in tree.get_nonterminals():
        if c.confidence is not None:c.confidence*=100
    Phylo.write(tree,O/(name+'_NJ_bootstrap_percent.nwk'),'newick',format_branch_length='%1.17g',format_confidence='%1.8g')
    summary.append(dict(name=name,taxa=len(alltips),input_sites=len(aln[0]),complete_deletion_sites_independently_counted=included,method='MEGA-CC12.0.15 Neighbor-joining; standard bootstrap 1000; complete deletion; Poisson for protein, p-distance for DNA',key_splits=splits,negative_branch_lengths=sum(x.branch_length is not None and x.branch_length<0 for x in tree.find_clades()),support_unit_original='fraction 0-1',support_unit_export='percent 0-100',random_seed='MEGA default; no user-specified seed in these settings; exact bootstrap values can vary'))
(O/'comparison_summary.json').write_text(json.dumps(summary,indent=2),encoding='utf8')
print(json.dumps(summary,indent=2))
