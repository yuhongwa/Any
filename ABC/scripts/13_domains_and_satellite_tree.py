"""Map reference domains and build a repeat-family NJ tree without inferring direction."""
import os
import sys,json,csv,importlib,collections
from pathlib import Path
from Bio import SeqIO,AlignIO,Phylo
from Bio.Phylo.TreeConstruction import DistanceCalculator,DistanceTreeConstructor
from Bio.Phylo.Consensus import bootstrap_trees,majority_consensus
from Bio.Align import MultipleSeqAlignment
from Bio.SeqRecord import SeqRecord
from Bio.Seq import Seq
import random
R=Path(os.environ.get("ABC_WORKSPACE", str(Path(__file__).resolve().parents[1])));sys.path.insert(0,str(Path(__file__).parent));m=importlib.import_module('04_analyze');D=m.D;A=m.A
targets={'REXdb_ID34','REXdb_ID12015','REXdb_ID11380'}
seqs={x.id:str(x.seq) for x in SeqIO.parse(str(D/'Viridiplantae_v4.0_ALL_DNA.fasta'),'fasta') if x.id in targets}
domains={x.id:str(x.seq) for x in SeqIO.parse(str(D/'Viridiplantae_v4.0.fasta'),'fasta') if x.id.split('__')[-1] in targets}
folder=A/'domain_mapping';folder.mkdir(exist_ok=True);m.writefa(seqs,folder/'reference_DNA.fna');m.writefa(domains,folder/'reference_domains.faa')
m.run(['makeblastdb','-in',folder/'reference_DNA.fna','-dbtype','nucl','-out',folder/'dna'])
m.run(['tblastn','-query',folder/'reference_domains.faa','-db',folder/'dna','-evalue','1e-5','-seg','no','-num_threads','2','-outfmt','6 qseqid sseqid pident length qstart qend sstart send evalue bitscore qlen slen'],folder/'tblastn.tsv')
mapped=[]
for l in (folder/'tblastn.tsv').read_text().splitlines():
    a=l.split('\t')
    if a[0].split('__')[-1]!=a[1]:continue
    mapped.append(dict(domain=a[0].split('__')[0],record=a[1],start=int(a[6]),end=int(a[7]),pident=float(a[2]),length=int(a[3]),qcoverage=(int(a[5])-int(a[4])+1)/int(a[10]),evalue=float(a[8])))
(folder/'mapped_domains.json').write_text(json.dumps(mapped,indent=2))
print('MAPPED DOMAINS',json.dumps(mapped),flush=True)
q=m.fa(D/'satellite_queries.fna')['Aes_pBs301_repeat'];m.writefa({'Aes_pBs301_repeat':q},folder/'wheat_repeat.fna');m.writefa({'CRW_ID59':seqs['REXdb_ID12015']},folder/'CRW_ID59.fna')
m.run(['water','-asequence',folder/'wheat_repeat.fna','-bsequence',folder/'CRW_ID59.fna','-gapopen','10','-gapextend','.5','-datafile','EDNAFULL','-outfile',folder/'wheat_CRW_water.txt','-auto'])
m.run(['dotmatcher','-asequence',folder/'wheat_repeat.fna','-bsequence',folder/'CRW_ID59.fna','-windowsize','10','-threshold','23','-graph','svg','-goutfile',folder/'wheat_CRW_dot','-auto'])
# Six deposited repeat clones, one homologous CRW segment. The tree is unrooted.
query=m.fa(D/'satellite_queries.fna');sub={k:v for k,v in query.items() if k.startswith('Wheat_')};sub['CRW_ID59_2284_2548']=seqs['REXdb_ID12015'][2283:2548]
t=A/'trees';m.writefa(sub,t/'satellite_family.fna');m.run(['mafft','--thread','2','--localpair','--maxiterate','1000',t/'satellite_family.fna'],t/'satellite_family.mafft.fna')
aln=AlignIO.read(str(t/'satellite_family.mafft.fna'),'fasta')
for rec in aln:rec.seq=rec.seq.upper()
inds=[i for i in range(aln.get_alignment_length()) if all(x.seq[i] in 'ACGT' for x in aln)]
assert len(inds)>50,'Too few homologous ungapped nucleotide sites for a family tree'
trim=MultipleSeqAlignment([SeqRecord(Seq(''.join(str(x.seq[i]) for i in inds)),id=x.id,description='') for x in aln]);AlignIO.write(trim,str(t/'satellite_family.complete_deletion.fna'),'fasta')
calc=DistanceCalculator('identity');constructor=DistanceTreeConstructor(calc,'nj');nj=constructor.build_tree(trim);Phylo.write(nj,str(t/'satellite_family.NJ.newick'),'newick')
random.seed(20261211);trees=list(bootstrap_trees(trim,1000,constructor));cons=majority_consensus(trees,cutoff=.5);Phylo.write(cons,str(t/'satellite_family.NJ_bootstrap_consensus.newick'),'newick')
(t/'satellite_family_summary.json').write_text(json.dumps(dict(sequences=len(trim),initial_alignment_sites=aln.get_alignment_length(),retained_sites=trim.get_alignment_length(),method='Neighbour joining; p-distance; complete deletion of gaps; 1000 site-resampling replicates',seed=20261211,root='Unrooted; homologous segment alone does not infer repeat-to-TE or TE-to-repeat direction'),indent=2))
print('NJ satellite family',len(trim),trim.get_alignment_length(),flush=True)
