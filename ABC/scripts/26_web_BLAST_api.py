"""Reproduce the extra official NCBI BLAST demonstration.
Default: parse the saved raw ZIP. --submit creates a new small request and records RID.
The demonstration is separate from all local REXdb statistics.
"""
import os
from pathlib import Path
import urllib.request as U,urllib.parse as P,json,re,zipfile,xml.etree.ElementTree as E,sys
R=Path(os.environ.get("ABC_WORKSPACE", str(Path(__file__).resolve().parents[1])));raw=R/'data/inputs'/'raw';q=R/'validation';out=R/'results'/'webBLAST';out.mkdir(exist_ok=True)
sys.stdout.reconfigure(encoding='utf8')
if '--submit' in sys.argv:
    params=dict(CMD='Put',PROGRAM='blastn',DATABASE='nt',QUERY='AB088402.1',HITLIST_SIZE='10',EXPECT='1e-5',ENTREZ_QUERY='txid4573[ORGN] OR txid4565[ORGN]')
    url='https://blast.ncbi.nlm.nih.gov/Blast.cgi?'+P.urlencode(params);b=U.urlopen(url,timeout=90).read();(raw/'NCBI_webBLAST_submit.html').write_bytes(b)
    rid=re.search(r'RID\s*=\s*(\S+)',b.decode('utf8'));assert rid,'NCBI did not issue a RID'
    (q/'NCBI_webBLAST_request.json').write_text(json.dumps(dict(url=url,parameters=params,RID=rid.group(1)),indent=2));print('Submitted RID',rid.group(1),'Retrieve after the estimated wait; do not poll frequently.');sys.exit(0)
if '--retrieve' in sys.argv:
    rid=json.loads((q/'NCBI_webBLAST_request.json').read_text())['RID'];url='https://blast.ncbi.nlm.nih.gov/Blast.cgi?'+P.urlencode(dict(CMD='Get',RID=rid,FORMAT_TYPE='XML2'))
    b=U.urlopen(url,timeout=90).read()
    if b[:2]!=b'PK':print('Result not yet a ready XML2 ZIP; response preserved.');(raw/'NCBI_webBLAST_pending_response.txt').write_bytes(b);sys.exit(1)
    (raw/'NCBI_webBLAST_result.zip').write_bytes(b)
with zipfile.ZipFile(raw/'NCBI_webBLAST_result.zip') as z:
    assert z.testzip() is None
    for name in z.namelist():
        dst=(out/name).resolve();assert dst.is_relative_to(out.resolve());b=z.read(name);dst.write_bytes(b)
        if len(b)<1000:continue
        root=E.fromstring(b)
        for t in root.iter():t.tag=t.tag.rsplit('}',1)[-1]
        hits=[]
        for hit in root.iter('Hit'):
            desc=next(hit.iter('HitDescr'));hsp=next(hit.iter('Hsp'))
            row=dict(accession=next(desc.iter('accession')).text,title=next(desc.iter('title')).text)
            row.update({k:next(hsp.iter(k)).text for k in ['bit-score','evalue','identity','align-len','query-from','query-to','hit-from','hit-to']});hits.append(row)
        (out/'NCBI_webBLAST_hits.json').write_text(json.dumps(hits,ensure_ascii=False,indent=2),encoding='utf8');print('Saved real NCBI hits:',len(hits))
