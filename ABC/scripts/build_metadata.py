"""Create accession, project and source manifests from the preserved records."""
from pathlib import Path
import csv
import hashlib
import json
import re
import sys
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
D=ROOT/'data/inputs';M=ROOT/'metadata';M.mkdir(exist_ok=True)
REX_COMMIT='ffa319b8471070c633bec500700e4ead7be0232f'


def write(name,fields,rows):
    with (M/name).open('w',encoding='utf8',newline='') as stream:
        w=csv.DictWriter(stream,fieldnames=fields,delimiter='\t');w.writeheader();w.writerows(rows)


def main():
    native={}
    for path in D.rglob('*.xml'):
        try:tree=ET.parse(path)
        except ET.ParseError:continue
        for node in tree.iter('GBSeq'):
            accession=node.findtext('GBSeq_accession-version')
            if not accession:continue
            txt=ET.tostring(node,encoding='unicode')
            native[accession]=dict(raw_file=path.relative_to(ROOT).as_posix(),
                                   bioprojects=sorted(set(re.findall(r'PRJ[END][AB]\d+',txt))),
                                   biosamples=sorted(set(re.findall(r'SAM[END][AG]\d+',txt))),
                                   organism=node.findtext('GBSeq_organism',''),
                                   source_update_date=node.findtext('GBSeq_update-date',''))
    rows=[]
    for filename,kind in [('histone_manifest.json','histone'),('TE_DNA_manifest.json','TE_DNA'),('satellite_manifest.json','query'),('cross_RT_manifest.json','RT_reference')]:
        for x in json.loads((D/filename).read_text(encoding='utf8')):
            accession=x.get('accession') or x.get('protein','').split('_')[0] or x.get('id','')
            if kind=='RT_reference':
                accession=next((a for a in native if a.split('.')[0]==accession),accession)
            source=x.get('source','')
            database='UniProt' if source.startswith('UniProt') else 'NCBI'
            info=native.get(accession,{})
            if database=='UniProt':url='https://www.uniprot.org/uniprotkb/'+accession+'/entry';download='https://rest.uniprot.org/uniprotkb/'+accession+'.fasta'
            else:
                db='protein' if kind=='histone' else 'nuccore'
                url='https://www.ncbi.nlm.nih.gov/'+db+'/'+accession
                download='https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db='+db+'&id='+accession+'&rettype=fasta&retmode=text'
            seq=x.get('sequence','').upper()
            rows.append(dict(sequence_id=x.get('id',''),module=kind,database=database,accession=accession,
                             organism=x.get('organism',info.get('organism','')),coordinates=(x.get('protein','')+':aa '+str(x['start'])+'-'+str(x['end']) if kind=='RT_reference' else x.get('coordinates','') or (str(x.get('start',''))+'-'+str(x.get('end','')) if x.get('start') else '')),
                             record_url=url,download_url=download,bioproject=';'.join(info.get('bioprojects',[])),biosample=';'.join(info.get('biosamples',[])),
                             project_status='present_in_cached_record' if info.get('bioprojects') else 'not_reported_in_cached_record',
                             raw_record=info.get('raw_file','data/inputs/raw (UniProt query cache)' if database=='UniProt' else ''),
                             sequence_sha256=hashlib.sha256(seq.encode()).hexdigest() if seq else '',
                             derivation=x.get('source',''),source_update_date=info.get('source_update_date','')))
    for x in json.loads((D/'plant_RT_manifest.json').read_text(encoding='utf8')):
        rows.append(dict(sequence_id=x['id'],module='RT_reference',database='REXdb',accession=x['original_id'],organism=x['Species'],coordinates='',record_url=f'https://github.com/repeatexplorer/rexdb/blob/{REX_COMMIT}/Viridiplantae_v4.0.fasta',download_url=f'https://raw.githubusercontent.com/repeatexplorer/rexdb/{REX_COMMIT}/Viridiplantae_v4.0.fasta',bioproject='',biosample='',project_status='not_reported_in_REXdb_metadata',raw_record='data/inputs/plant_RT_manifest.json',sequence_sha256=hashlib.sha256(x['sequence'].encode()).hexdigest(),derivation=x.get('prelim.ID',''),source_update_date=''))
    fields=['sequence_id','module','database','accession','organism','coordinates','record_url','download_url','bioproject','biosample','project_status','raw_record','sequence_sha256','derivation','source_update_date']
    write('accessions.tsv',fields,rows)
    projects=[dict(sequence_id=r['sequence_id'],accession=r['accession'],bioproject=r['bioproject'],biosample=r['biosample'],status=r['project_status']) for r in rows]
    write('projects.tsv',['sequence_id','accession','bioproject','biosample','status'],projects)
    sources=[]
    compressed={Path(x['target']).name:x for x in json.loads((M/'compressed_inputs.json').read_text())}
    for file in ['Viridiplantae_v4.0.fasta','Viridiplantae_v4.0_ALL_DNA.fasta','Viridiplantae_v4.0.classification','Viridiplantae_v4.0_ALL_info-species-source_taxid']:
        url=(f'https://media.githubusercontent.com/media/repeatexplorer/rexdb/{REX_COMMIT}/{file}' if file.endswith('_ALL_DNA.fasta') else f'https://raw.githubusercontent.com/repeatexplorer/rexdb/{REX_COMMIT}/{file}')
        path=D/file
        digest=compressed[file]['sha256'] if file in compressed else hashlib.sha256(path.read_bytes()).hexdigest()
        sources.append(dict(resource=file,version='REXdb Viridiplantae v4.0',upstream_commit=REX_COMMIT,url=url,sha256_uncompressed=digest,local_path=compressed[file]['archive'] if file in compressed else path.relative_to(ROOT).as_posix(),publication_doi='10.1186/s13100-018-0144-1'))
    write('external_sources.tsv',list(sources[0]),sources)
    (M/'source_summary.json').write_text(json.dumps(dict(records=len(rows),records_with_bioproject=sum(bool(x['bioproject']) for x in rows),project_id_policy='Only IDs actually present in cached source records are populated; no project IDs are inferred',REXdb_commit=REX_COMMIT),ensure_ascii=False,indent=2),encoding='utf8')
    print('Metadata:',len(rows),'records;',sum(bool(x['bioproject']) for x in rows),'have cached BioProject IDs')


if __name__=='__main__':main()
