"""Retrieve bounded public sequence records. Raw responses and SHA256 are retained.
Run with the Codex bundled Python on Windows; no third-party modules required.
"""
import os
from pathlib import Path
import urllib.request as U, urllib.parse as P, json, hashlib, time, csv, xml.etree.ElementTree as E, sys
from concurrent.futures import ThreadPoolExecutor
sys.stdout.reconfigure(encoding='utf-8')
ROOT=Path(os.environ.get("ABC_WORKSPACE", str(Path(__file__).resolve().parents[1]))); DATA=ROOT/'data/inputs'; RAW=DATA/'raw'; RAW.mkdir(exist_ok=True)
def get(url,name):
    p=RAW/name
    if not p.exists():
        for attempt in range(4):
            try:
                b=U.urlopen(U.Request(url,headers={'User-Agent':'CEN-course-reproducible/1.0'}),timeout=90).read()
                p.write_bytes(b); break
            except Exception as ex:
                if attempt==3: raise
                time.sleep(2+attempt*3)
    return p.read_bytes()
def search(db,term,name):
    url='https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?'+P.urlencode(dict(db=db,term=term,retmode='json',retmax=20))
    return json.loads(get(url,name+'.json'))['esearchresult']
def fetch(db,ids,name):
    url='https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?'+P.urlencode(dict(db=db,id=','.join(ids),rettype='gb',retmode='xml'))
    return E.fromstring(get(url,name+'.xml'))
def seqrow(x,label,kind,group):
    return dict(id=label,accession=x.findtext('GBSeq_accession-version'),organism=x.findtext('GBSeq_organism'),kind=kind,group=group,description=x.findtext('GBSeq_definition'),sequence=x.findtext('GBSeq_sequence','').upper(),source='NCBI GenBank/RefSeq')
def fasta(rows,path):
    with path.open('w',encoding='utf8') as f:
        for r in rows:
            f.write('>'+r['id']+'\n'+r['sequence']+'\n')
def uniprot_query(q,name):
    url='https://rest.uniprot.org/uniprotkb/search?'+P.urlencode(dict(query=q,format='json',size=25))
    return json.loads(get(url,name+'.json')).get('results',[])
def urow(x,label,kind,group):
    desc=x['proteinDescription']; n=desc.get('recommendedName',desc.get('submissionNames',[{}])[0]).get('fullName',{}).get('value','')
    return dict(id=label,accession=x['primaryAccession'],organism=x['organism']['scientificName'],kind=kind,group=group,description=n,sequence=x['sequence']['value'],source='UniProt '+x['entryType'])
if __name__=='__main__':
    rows=[]
    xml=E.parse(DATA/'NCBI_CENH3原始记录.xml')
    mapping={'NP_001105520.1':('Zma','Plant'),'NP_001407555.1':('Osa','Plant'),'NP_563627.1':('Ath','Plant'),'XP_006339687.1':('Stu','Plant'),'NP_001800.1':('Hsa','Animal'),'NP_523730.2':('Dme','Animal'),'NP_596473.1':('Spo','Fungi'),'NP_012875.2':('Sce','Fungi')}
    for x in xml.getroot().iter('GBSeq'):
        ac=x.findtext('GBSeq_accession-version')
        if ac in mapping:
            s,g=mapping[ac]; rows.append(seqrow(x,s+'_CENH3','CENH3',g))
    extra={'NP_031707.1':('Mmu','Animal'),'NP_499128.1':('Cel','Animal'),'XP_001350068.1':('Pfa','Alveolate'),'XP_001011273.1':('Tth','Alveolate'),'XP_024369047.1':('Ppa','Plant')}
    for x in fetch('protein',list(extra),'extra_cenh3').iter('GBSeq'):
        ac=x.findtext('GBSeq_accession-version'); s,g=extra[ac]; rows.append(seqrow(x,s+'_CENH3','CENH3',g))
    for ac,s in [('G1APU2','Hvu_CENH3a'),('G1APU3','Hvu_CENH3b'),('A8J8Q1','Cre_CENH3a')]:
        x=json.loads(get('https://rest.uniprot.org/uniprotkb/'+ac+'.json',ac+'.json'))
        rows.append(urow(x,s,'CENH3','Plant'))
    ch=uniprot_query('organism_id:3055 AND (gene:Cre02.g104800 OR gene:Cre02.g104800.t1.1)','chlamy_cenh3b')
    if ch: rows.append(urow(ch[0],'Cre_CENH3b','CENH3','Plant'))
    species=[('Ath',3702,'Plant'),('Osa',39947,'Plant'),('Zma',4577,'Plant'),('Hvu',4513,'Plant'),('Stu',4113,'Plant'),('Ppa',3218,'Plant'),('Cre',3055,'Plant'),('Hsa',9606,'Animal'),('Mmu',10090,'Animal'),('Dme',7227,'Animal'),('Cel',6239,'Animal'),('Sce',559292,'Fungi'),('Spo',284812,'Fungi'),('Pfa',36329,'Alveolate'),('Tth',312017,'Alveolate')]
    def hist(t):
        s,tax,g=t
        q=f'organism_id:{tax} AND protein_name:"Histone H3" AND length:[130 TO 140] NOT protein_name:centromeric'
        hits=uniprot_query(q,'H3_'+s)
        hits=sorted(hits,key=lambda x:(0 if 'reviewed (Swiss-Prot)' in x['entryType'] else 1,0 if x['sequence']['length']==136 else 1,x['primaryAccession']))
        if not hits: return {'missing':s,'query':q}
        return urow(hits[0],s+'_H3','H3',g)
    with ThreadPoolExecutor(max_workers=3) as pool: hs=list(pool.map(hist,species))
    rows.extend(x for x in hs if 'sequence' in x)
    (DATA/'histone_manifest.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf8')
    fasta(rows,DATA/'histones.faa')
    print('Histones:',[(x['id'],x['accession'],len(x['sequence']),x['description']) for x in rows],flush=True)
    print('MISSING H3:',[x for x in hs if 'missing' in x],flush=True)
    for term,name in [('"Arabidopsis thaliana"[Organism] AND ("180 bp" OR "180-bp" OR "centromeric satellite")','at_satellite'),('pBs301','wheat_pbs301'),('"Cheng"[Author] AND "Murata"[Author] AND 2003[Publication Date]','wheat_paper')]:
        try: print(name,search('nuccore',term,name),flush=True)
        except Exception as e: print(name,type(e).__name__,str(e),flush=True)
        time.sleep(.5)
    ids=['AF058902.1','L35053.1','L34658.1','AF030881.1','AY040832.1']
    x=fetch('nuccore',ids,'additional_DNA')
    for z in x.iter('GBSeq'): print('DNA',z.findtext('GBSeq_accession-version'),z.findtext('GBSeq_length'),z.findtext('GBSeq_definition'),flush=True)
    manifest=[]
    for p in RAW.iterdir(): manifest.append(dict(file=p.name,bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
    (ROOT/'validation'/'raw_download_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')
