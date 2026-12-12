"""Two archived CENH3 queries against the complete frozen histone set."""
import importlib
m=importlib.import_module('04_analyze')
m.run(['makeblastdb','-in',m.D/'histones.faa','-dbtype','prot','-out',m.A/'blast'/'histones'])
h=m.fa(m.D/'histones.faa')
m.writefa({k:h[k] for k in ['Hsa_CENH3','Ath_CENH3']},m.D/'CENH3_blast_queries.faa')
m.run(['blastp','-query',m.D/'CENH3_blast_queries.faa','-db',m.A/'blast'/'histones','-evalue','1e-5','-seg','yes','-num_threads','2','-outfmt','6 qseqid sseqid pident length qstart qend sstart send evalue bitscore qlen slen','-max_target_seqs','200'],m.A/'blast'/'CENH3_blastp.tsv')
