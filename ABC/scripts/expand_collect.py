"""Collect a separately versioned yeast/algal/retroviral comparison set.

Only accession-backed annotated histone variants and explicitly annotated RT
domains are admitted. Missing candidates remain in the selection log.
"""
from pathlib import Path
import concurrent.futures
import gzip
import hashlib
import json
import time
import urllib.parse
import urllib.request

R=Path(__file__).resolve().parents[1]
O=R/'data/expansion_v2';RAW=O/'raw';RAW.mkdir(parents=True,exist_ok=True)


def get(url, name):
    path=RAW/name
    if path.exists(): return path.read_bytes()
    error=None
    for attempt in range(3):
        try:
            req=urllib.request.Request(url,headers={'User-Agent':'ABC-course-comparative-genomics/0.2'})
            data=urllib.request.urlopen(req,timeout=35).read()
            path.write_bytes(data)
            return data
        except Exception as exc:
            error=exc
            time.sleep(1+attempt)
    raise error


def query(q, name):
    url='https://rest.uniprot.org/uniprotkb/search?'+urllib.parse.urlencode(dict(query=q,format='json',size=100))
    return json.loads(get(url,name+'.json')).get('results',[])


def title(x):
    p=x.get('proteinDescription',{})
    return p.get('recommendedName',p.get('submissionNames',[{}])[0]).get('fullName',{}).get('value','')


TARGETS=[
 ('Cal','Candida albicans',5476,'Yeast'),
 ('Cgl','Nakaseomyces glabratus',5478,'Yeast'),
 ('Kla','Kluyveromyces lactis',28985,'Yeast'),
 ('Yli','Yarrowia lipolytica',4952,'Yeast'),
 ('Spa','Saccharomyces paradoxus',27291,'Yeast'),
 ('Vca','Volvox carteri',3067,'Green_alga'),
 ('Cva','Chlorella variabilis',554065,'Green_alga'),
 ('Cme','Cyanidioschyzon merolae',45157,'Red_alga'),
 ('Ptr','Phaeodactylum tricornutum',2850,'Diatom'),
]


def histones(t):
    short,name,tax,group=t
    q=f'taxonomy_id:{tax} AND (protein_name:"Histone H3" OR gene:CSE4 OR gene:CENH3 OR gene:CENPA OR gene:CME099C)'
    try:
        hits=query(q,'histones_taxonomy_'+short)
        cen=[x for x in hits if ('centromer' in title(x).lower() and ('histone' in title(x).lower() or 'h3' in title(x).lower())) or any(g.get('geneName',{}).get('value','').upper() in ['CSE4','CENH3','CENPA','CME099C'] for g in x.get('genes',[])) or any('CME099C' in str(g) for g in x.get('genes',[]))]
        controls=[x for x in hits if title(x).lower().startswith('histone h3') and not any(w in title(x).lower() for w in ['centromer','methyltransferase','demethylase']) and 125<=x['sequence']['length']<=145]
        order=lambda x:(0 if x['entryType'].startswith('UniProtKB reviewed') else 1,x['primaryAccession'])
        cen.sort(key=order);controls.sort(key=order)
        rows=[]
        for kind, selected in [('CENH3',cen[:1]),('H3',controls[:1])]:
            for x in selected:
                seq=x['sequence']['value']
                if not 90<=len(seq)<=500 or not set(seq)<=set('ACDEFGHIKLMNPQRSTVWY'):continue
                rows.append(dict(id=short+'_'+kind,accession=x['primaryAccession'],organism=x['organism']['scientificName'],kind=kind,group=group,description=title(x),sequence=seq,source='UniProt '+x['entryType'],source_url='https://www.uniprot.org/uniprotkb/'+x['primaryAccession']+'/entry',evidence='database annotation; experimental literature must be considered separately'))
        return dict(target=name,taxon_id=tax,query=q,eligible_CENH3=len(cen),eligible_H3=len(controls),included=rows)
    except Exception as e:return dict(target=name,error=str(e),included=[])


POL_TARGETS=[
 ('Sc_Ty1','organism_id:559292 AND (protein_name:"Ty1" OR gene:TY1B) AND protein_name:"Pol"','Yeast_Ty1'),
 ('Sc_Ty3','organism_id:559292 AND (protein_name:"Ty3" OR gene:TY3B) AND protein_name:"Pol"','Yeast_Ty3'),
 ('HIV1','accession:P04585','Retrovirus'),
 ('MLV','accession:P03355','Retrovirus'),
 ('RSV','accession:P03354','Retrovirus'),
 ('HTLV1','accession:P03362','Retrovirus'),
 ('PFV','accession:P14350','Retrovirus'),
]


def pols(t):
    short,q,group=t
    try:
        hits=query(q,'pol_'+short)
        hits.sort(key=lambda x:(0 if x['entryType'].startswith('UniProtKB reviewed') else 1,x['primaryAccession']))
        hits=[x for x in hits if not any(w in title(x).lower() for w in ['truncated','fragment'])]
        rows=[]
        for x in hits[:1]:
            features=[]
            for f in x.get('features',[]):
                desc=f.get('description','').lower()
                if f['type']=='Domain' and ('reverse transcriptase' in desc or 'rna-directed dna polymerase' in desc):
                    a=f['location']['start']['value'];b=f['location']['end']['value']
                    features.append(dict(start=a,end=b,description=f.get('description'),type=f['type']))
            rows.append(dict(id=short,accession=x['primaryAccession'],organism=x['organism']['scientificName'],group=group,description=title(x),sequence=x['sequence']['value'],rt_domains=features,source_url='https://www.uniprot.org/uniprotkb/'+x['primaryAccession']+'/entry'))
        return dict(target=short,query=q,included=rows)
    except Exception as e:return dict(target=short,error=str(e),included=[])


def main():
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        hs=list(pool.map(histones,TARGETS));ps=list(pool.map(pols,POL_TARGETS))
    (O/'histone_selection.json').write_text(json.dumps(hs,ensure_ascii=False,indent=2),encoding='utf8')
    (O/'pol_selection.json').write_text(json.dumps(ps,ensure_ascii=False,indent=2),encoding='utf8')
    for x in hs:
        print(x['target'],[(z['id'],z['accession'],len(z['sequence']),z['description']) for z in x['included']],x.get('error',''),flush=True)
    for x in ps:
        print(x['target'],[(z['accession'],z['description'],z['organism'],z['rt_domains']) for z in x['included']],x.get('error',''),flush=True)


if __name__=='__main__':main()
