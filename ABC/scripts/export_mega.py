"""Export unchanged raw sequences, aligned MEGA text and viewable ML trees."""
from pathlib import Path
import csv,hashlib,json,shutil
from Bio import SeqIO,Phylo
R=Path(__file__).resolve().parents[1];O=R/'mega'
for folder in ['01_raw_sequences','02_alignments','03_IQTREE_trees','04_MEGACC_results','settings']:(O/folder).mkdir(parents=True,exist_ok=True)
files=[]
def register(path,source,kind,n,sites=None):
    files.append(dict(file=path.relative_to(R).as_posix(),source=source.relative_to(R).as_posix(),kind=kind,sequences=n,sites=sites,sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
rawsets=[('histones_expanded_79',R/'data/expansion_v2/histones_expanded.faa','protein'),('RT_expanded_56',R/'data/expansion_v2/RT_expanded.faa','protein'),('RT_cellular_51',R/'data/expansion_v2/RT_cellular.faa','protein'),('histones_original_66',R/'data/inputs/histones.faa','protein'),('RT_original_45',R/'data/inputs/all_RT.faa','protein'),('satellite_queries_14_with_technical_control',R/'data/inputs/satellite_queries.fna','DNA'),('wheat_homologous_family_7',R/'results/reference/trees/satellite_family.fna','DNA')]
for name,source,kind in rawsets:
    n=len(list(SeqIO.parse(source,'fasta')))
    for extension in ['.fasta','.fasta.txt']:
        out=O/'01_raw_sequences'/(name+extension);shutil.copyfile(source,out);register(out,source,'raw_'+kind,n)
alignments=[]
for name in ['histones_expanded','RT_expanded','RT_cellular']:
    alignments.append((name,R/'results/expansion_v2'/(name+'.trim.faa'),'protein'))
for name in ['histones','RT','plant_CENH3']:
    alignments.append((name+'_original',R/'results/reference/trees'/(name+'.trim.faa'),'protein'))
alignments.append(('wheat_family_7',R/'results/reference/trees/satellite_family.complete_deletion.fna','DNA'))
for name,source,kind in alignments:
    records=list(SeqIO.parse(source,'fasta'));lengths={len(x.seq) for x in records};assert len(lengths)==1
    n,L=len(records),next(iter(lengths))
    out=O/'02_alignments'/(name+'.fasta');shutil.copyfile(source,out);register(out,source,'aligned_'+kind,n,L)
    content=['#MEGA',f'!Title {name};',f'!Format DataType={kind} Indel=- Missing=?;', '']
    for x in records:content.extend(['#'+x.id,str(x.seq),''])
    out=O/'02_alignments'/(name+'.meg');out.write_text('\n'.join(content),encoding='ascii');register(out,source,'MEGA_aligned_'+kind,n,L)
for name,source in [(n,R/'results/expansion_v2'/(n+'.treefile')) for n in ['histones_expanded','RT_expanded','RT_cellular']]+[(n+'_original',R/'results/reference/trees'/(n+'.treefile')) for n in ['histones','RT','plant_CENH3']]:
    out=O/'03_IQTREE_trees'/(name+'_original_dual_support.treefile');shutil.copyfile(source,out)
    tree=Phylo.read(source,'newick')
    for c in tree.get_nonterminals():
        if c.name and '/' in c.name:c.confidence=float(c.name.split('/')[1]);c.name=None
    nwk=O/'03_IQTREE_trees'/(name+'_UFBoot.nwk');Phylo.write(tree,nwk,'newick',format_branch_length='%1.17g',format_confidence='%1.8g')
    register(nwk,source,'IQTREE_ML_UFBoot_only',len(tree.get_terminals()))
rows=[]
for file,module in [(R/'data/expansion_v2/histones_expanded_manifest.json','histone'),(R/'data/expansion_v2/RT_expanded_manifest.json','RT')]:
    for x in json.loads(file.read_text(encoding='utf8')):
        rows.append(dict(sequence_id=x['id'],module=module,organism=x['organism'],type=x.get('kind',x.get('clade')),accession=x.get('accession',''),source_url=x.get('source_url','')))
with (O/'sequence_labels.tsv').open('w',encoding='utf8',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
(O/'export_manifest.json').write_text(json.dumps(files,indent=2),encoding='utf8')
print('MEGA export:',len(rawsets),'raw sets;',len(alignments),'alignments;',len(files),'registered files')
