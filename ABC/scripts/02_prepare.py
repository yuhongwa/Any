"""Build documented study sets. No selection on BLAST or phylogenetic outcome."""
import os
from pathlib import Path
import sys,json,csv,random,re,time,xml.etree.ElementTree as E
from importlib import import_module
m=import_module('01_collect'); ROOT=m.ROOT; D=m.DATA
sys.stdout.reconfigure(encoding='utf-8')
def fa(path):
    out={}; k=None
    for l in path.read_text(encoding='utf8').splitlines():
        if l.startswith('>'): k=l[1:].split()[0];out[k]=''
        elif k: out[k]+=l.strip()
    return out
def qual(f): return {x.findtext('GBQualifier_name'):x.findtext('GBQualifier_value','') for x in f.findall('./GBFeature_quals/GBQualifier')}
def allxml(paths):
    out={}
    for p in paths:
        for z in E.parse(p).getroot().iter('GBSeq'): out[z.findtext('GBSeq_accession-version')]=z
    return out
if __name__=='__main__':
    rows=json.loads((D/'histone_manifest.json').read_text(encoding='utf8'))
    human=json.loads((D/'raw'/'P68431.json').read_text()); rows=[m.urow(human,'Hsa_H3','H3','Animal') if x['id']=='Hsa_H3' else x for x in rows]
    z=next(E.parse(D/'raw'/'barley_h3_records.xml').getroot().iter('GBSeq'));rows.append(m.seqrow(z,'Hvu_H3','H3','Plant'))
    (D/'histone_manifest.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf8');m.fasta(rows,D/'histones.faa')
    print('Histones',len(rows),'species',len(set(x['id'].split('_')[0] for x in rows)),flush=True)
    # Further GyDB/primary-paper accessions, never inferred from names alone.
    m.fetch('nuccore',['AB062507.1','AF314096.1','AB028236.1','AF104899.1'],'cross_kingdom_DNA')
    x=allxml([D/'raw'/'additional_DNA.xml',D/'raw'/'cross_kingdom_DNA.xml',D/'raw'/'wheat_positive.xml',D/'raw'/'cen180_short_records.xml',D/'NCBI_玉米DNA原始记录.xml'])
    pol=[]; features=[]
    for ac,z in x.items():
        for f in z.findall('./GBSeq_feature-table/GBFeature'):
            q=qual(f)
            if f.findtext('GBFeature_key')=='CDS' and 'translation' in q:
                label=ac.split('.')[0]+'_'+q.get('protein_id','CDS').split('.')[0]
                pol.append(dict(id=label,sequence=q['translation'],accession=ac,protein_accession=q.get('protein_id'),organism=z.findtext('GBSeq_organism'),location=f.findtext('GBFeature_location'),product=q.get('product','')))
            features.append(dict(accession=ac,key=f.findtext('GBFeature_key'),location=f.findtext('GBFeature_location'),qualifiers=q))
    m.fasta(pol,D/'cross_pol_and_gag.faa'); (D/'cross_protein_manifest.json').write_text(json.dumps(pol,indent=2),encoding='utf8');(D/'genbank_features.json').write_text(json.dumps(features,ensure_ascii=False,indent=2),encoding='utf8')
    # Fixed seed, length/ambiguity checks, spread across source species within each clade.
    seqs=fa(D/'Viridiplantae_v4.0.fasta'); classes={a[0]:a[1:] for l in (D/'Viridiplantae_v4.0.classification').read_text().splitlines() if (a:=l.split('\t'))}
    with (D/'Viridiplantae_v4.0_ALL_info-species-source_taxid').open(encoding='utf8') as f: info={r['REXdb_ID']:r for r in csv.DictReader(f,delimiter='\t')}
    rng=random.Random(20261211); chosen=[]
    for clade,n in [('CRM',6),('Tekay',6),('Reina',6),('Galadriel',6),('Athila',4),('Retand',4),('Ale',4),('SIRE',4)]:
        candidates=[(k,s) for k,s in seqs.items() if k.split('__')[0] in ['Ty3-RT','Ty1-RT'] and classes.get(k.split('__')[1],[])[-1:]==[clade] and 160<=len(s)<=330 and set(s)<=set('ACDEFGHIKLMNPQRSTVWY') and k.split('__')[1] in info]
        rng.shuffle(candidates); used=set(); take=[]
        for k,s in candidates:
            rid=k.split('__')[1]; host=info[rid]['Species']
            if host in used: continue
            take.append((k,s));used.add(host)
            if len(take)==n:break
        for k,s in take:
            rid=k.split('__')[1];chosen.append(dict(id=clade+'_'+rid.replace('REXdb_ID','R'),sequence=s,clade=clade,original_id=k,**info[rid]))
    m.fasta(chosen,D/'plant_RT.faa');(D/'plant_RT_manifest.json').write_text(json.dumps(chosen,ensure_ascii=False,indent=2),encoding='utf8')
    allrt=[dict(id=k,sequence=s) for k,s in seqs.items() if k.startswith(('Ty3-RT__','Ty1-RT__'))];m.fasta(allrt,D/'REXdb_LTR_RT.faa')
    # Bound the nucleotide library before any query; choose 4 per lineage with fetchable GenBank coordinate provenance.
    te=[]
    for clade,n in [('CRM',8),('Tekay',3),('Reina',3),('Galadriel',3),('Athila',3),('Retand',3),('Ale',3),('SIRE',3)]:
        pool=[(rid,i) for rid,i in info.items() if classes.get(rid,[])[-1:]==[clade] and i['Data.source'].lower()=='genbank' and re.search(r'__[A-Z]+\d+\.\d+__\d+-\d+$',i['prelim.ID'])]
        rng.shuffle(pool); used=set()
        for rid,i in pool:
            if i['Species'] in used: continue
            parts=i['prelim.ID'].split('__'); ac=parts[-2]; a,b=map(int,parts[-1].split('-'))
            if abs(a-b)>30000 or abs(a-b)<2000: continue
            used.add(i['Species']);te.append(dict(id=clade+'_'+rid.replace('REXdb_ID','R'),clade=clade,accession=ac,start=min(a,b),end=max(a,b),strand=1 if a<b else 2,organism=i['Species'],source='REXdb v4.0 source coordinates'))
            if len(used)==n:break
    for t in te:
        url='https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?'+m.P.urlencode(dict(db='nuccore',id=t['accession'],seq_start=t['start'],seq_stop=t['end'],strand=t['strand'],rettype='fasta',retmode='text'))
        try:
            b=m.get(url,'TE_'+t['id']+'.fasta').decode('utf8'); t['sequence']=''.join(b.splitlines()[1:]).upper()
            assert len(t['sequence'])==t['end']-t['start']+1 and set(t['sequence'])<=set('ACGTRYSWKMBDHVN')
        except Exception as e: t['error']=str(e)
        time.sleep(.38)
    for ac in ['AY129008.1','AY040832.1','L35053.1','L34658.1','AF030881.1','AB062507.1','AF314096.1','AB028236.1','AF104899.1']:
        z=x[ac];te.append(dict(id=ac,accession=ac,sequence=z.findtext('GBSeq_sequence').upper(),organism=z.findtext('GBSeq_organism'),source='GenBank full record',description=z.findtext('GBSeq_definition')))
    (D/'TE_DNA_manifest.json').write_text(json.dumps(te,ensure_ascii=False,indent=2),encoding='utf8');m.fasta([t for t in te if t.get('sequence')],D/'TE_DNA.fna')
    satellites=[m.seqrow(x['X04320.1'],'Ath_CEN180_AS1','satellite','Plant'),m.seqrow(x['AF058902.1'],'Osa_CentO_clone','satellite_clone','Plant'),m.seqrow(x['AF078922.1'],'Zma_CentC','satellite','Plant'),m.seqrow(x['AB088401.1'],'Aes_pBs301_clone','repeat_with_flank','Plant')]
    sat=dict(satellites[-1]);sat.update(id='Aes_pBs301_repeat',sequence=sat['sequence'][782:1087],coordinates='AB088401.1:783-1087 (1-based inclusive)');satellites.append(sat)
    # Select earliest BAC tandem array with period 1.25-1.5 kb and >=3 units, not on similarity strength.
    trf=next((ROOT/'results'/'trf').glob('*.dat')); alltr=[];ac=''
    for l in trf.read_text().splitlines():
        if l.startswith('Sequence:'): ac=l.split()[1].split('|')[0]
        a=l.split()
        if a and a[0].isdigit(): alltr.append(dict(accession=ac,start=int(a[0]),end=int(a[1]),period=int(a[2]),copies=float(a[3]),consensus=a[13],match_percent=int(a[5])))
    candidates=[t for t in alltr if 1250<=t['period']<=1500 and t['copies']>=3]
    candidates.sort(key=lambda t:(t['accession'],t['start']))
    # BAC AC213669 first is the paper's named CRM4TR example; select lowest coordinate in that BAC.
    c=next(t for t in sorted(candidates,key=lambda t:t['start']) if t['accession']=='AC213669.6')
    satellites.append(dict(id='Zma_CRM4TR_candidate',accession=c['accession'],sequence=c['consensus'],kind='TRF_consensus',coordinates=f"{c['start']}-{c['end']}",source='TRF period filter in paper-named BAC; family assignment requires homology'))
    m.fasta(satellites,D/'satellite_queries.fna');(D/'satellite_manifest.json').write_text(json.dumps(satellites,ensure_ascii=False,indent=2),encoding='utf8');(ROOT/'results'/'trf'/'arrays.json').write_text(json.dumps(alltr,indent=2),encoding='utf8')
    # Native gap-free array segment only; do not cross draft BAC N blocks.
    seq=x[c['accession']].findtext('GBSeq_sequence').upper()[c['start']-1:c['start']+4999]; assert set(seq)<=set('ACGT')
    m.fasta([dict(id='AC213669_17246_22245',sequence=seq)],D/'array_5kb.fna')
    print('Plant RT',len(chosen),'TE records',len(te),'fetch failures',[(t['id'],t['error']) for t in te if 'error' in t],flush=True)
    print('Satellite queries',[(s['id'],len(s['sequence'])) for s in satellites],flush=True)
