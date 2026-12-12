"""Cache bibliographic records from Europe PMC, with DOI queries and provenance."""
from pathlib import Path
import json,urllib.parse,urllib.request,concurrent.futures
R=Path(__file__).resolve().parents[1];O=R/'data/expansion_v2/raw'
DOIS=['10.1073/pnas.0404318101','10.1111/j.1365-313X.2006.03024.x','10.1016/j.febslet.2015.04.009','10.1111/tpj.70153','10.1007/s00705-025-06353-y']
def fetch(doi):
    url='https://www.ebi.ac.uk/europepmc/webservices/rest/search?'+urllib.parse.urlencode(dict(query='DOI:'+doi,format='json',resultType='core'))
    target=O/('literature_'+doi.split('/')[-1]+'.json')
    if not target.exists():
        try:target.write_bytes(urllib.request.urlopen(url,timeout=12).read())
        except Exception:
            crossref='https://api.crossref.org/works/'+urllib.parse.quote(doi,safe='')
            raw=urllib.request.urlopen(crossref,timeout=20).read()
            (O/('crossref_'+doi.split('/')[-1]+'.json')).write_bytes(raw)
            x=json.loads(raw)['message'];year=x.get('published',x.get('issued'))['date-parts'][0][0]
            return dict(title=x['title'][0],authorString=', '.join(a.get('family','')+' '+a.get('given','') for a in x.get('author',[])),pubYear=str(year),doi=doi,pmid=None,pmcid=None,journalInfo=dict(journal=dict(title=x.get('container-title',[''])[0]),volume=x.get('volume'),issue=x.get('issue'),page=x.get('page')),query_url=crossref,cache='data/expansion_v2/raw/crossref_'+doi.split('/')[-1]+'.json')
    payload=json.loads(target.read_text());records=payload['resultList']['result']
    if not records:raise ValueError(doi)
    x=records[0]
    return {k:x.get(k) for k in ['title','authorString','pubYear','doi','pmid','pmcid','journalInfo']}|dict(query_url=url,cache=str(target.relative_to(R)))
if __name__=='__main__':
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(fetch,DOIS))
    (R/'metadata/expansion_literature.json').write_text(json.dumps(rows,indent=2,ensure_ascii=False),encoding='utf8')
    print(json.dumps([{k:x[k] for k in ['title','pubYear','doi']} for x in rows],ensure_ascii=False))
