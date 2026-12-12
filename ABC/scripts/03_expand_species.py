"""Expand coverage using accession-level CENH3 references from published tables.
Canonical H3 controls use bounded UniProt/NCBI queries, not the first histone-like hit.
"""
import os
import sys,json,time,xml.etree.ElementTree as E
from importlib import import_module
m=import_module('01_collect');D=m.DATA
sys.stdout.reconfigure(encoding='utf-8')
refs=[('Sbi','XP_002441290','Sorghum bicolor'),('Cam','BAP26970','Cenchrus americanus'),('Asa','BAQ19382','Avena sativa'),('Sof','ANC33050','Saccharum officinarum'),('Egu','XP_010931498','Elaeis guineensis'),('Pda','XP_008792454','Phoenix dactylifera'),('Mac','AKI32604','Musa acuminata'),('Aco','XP_020113817','Ananas comosus'),('Ace','BAL45432','Allium cepa'),('Peq','XP_020572267','Phalaenopsis equestris'),('Bra','NP_001288957','Brassica rapa'),('Dpu','AID21730','Daucus pusillus'),('Ppe','XP_007219168','Prunus persica'),('Vvi','XP_010661899','Vitis vinifera'),('Csa','XP_011659153','Cucumis sativus'),('Cmo','XP_022959605','Cucurbita moschata'),('Ssy','AUN88454','Secale sylvestre'),('Ssy','AUN88469','Secale sylvestre'),('Tae','AEH95350','Triticum aestivum')]
rows=json.loads((D/'histone_manifest.json').read_text(encoding='utf8'))
if not (D/'histones_15species.faa').exists(): (D/'histones_15species.faa').write_bytes((D/'histones.faa').read_bytes())
root=m.fetch('protein',[x[1] for x in refs],'expanded_CENH3')
missing=[]
for x in root.iter('GBSeq'):
    ac=x.findtext('GBSeq_accession-version');acc=ac.split('.')[0]
    matches=[t for t in refs if t[1]==acc]
    if not matches:continue
    short,_,expected=matches[0]
    assert expected.lower() in x.findtext('GBSeq_organism').lower(),(expected,x.findtext('GBSeq_organism'))
    label=short+'_CENH3'+('a' if acc=='AUN88454' else 'b' if acc=='AUN88469' else '')
    row=m.seqrow(x,label,'CENH3','Plant'); row['reference']='Frontiers 2021 supplementary accession table, doi:10.3389/fpls.2021.729734' if short!='Tae' else 'Published wheat CENH3 reference AEH95350'
    rows=[t for t in rows if t['id']!=label]+[row]
    source=next((f for f in x.findall('./GBSeq_feature-table/GBFeature') if f.findtext('GBFeature_key')=='source'),None)
    tax=None
    if source is not None:
        for q in source.findall('./GBFeature_quals/GBQualifier'):
            if q.findtext('GBQualifier_name')=='db_xref' and q.findtext('GBQualifier_value','').startswith('taxon:'):tax=int(q.findtext('GBQualifier_value').split(':')[1])
    if not any(t['id']==short+'_H3' for t in rows):
        try:
            hits=m.uniprot_query(f'organism_id:{tax} AND protein_name:"Histone H3" AND length:[130 TO 140] NOT protein_name:centromeric','expanded_H3_'+short)
            hits=sorted(hits,key=lambda t:(0 if 'reviewed (Swiss-Prot)' in t['entryType'] else 1,t['primaryAccession']))
            if hits: rows.append(m.urow(hits[0],short+'_H3','H3','Plant'))
            else: missing.append(dict(species=expected,control='H3',reason='No eligible UniProt entry in bounded query; omitted rather than substituted'))
        except Exception as e:missing.append(dict(species=expected,control='H3',reason=str(e)))
    print(label,ac,len(row['sequence']),flush=True)
for short,tax in [('Dre',7955),('Gga',9031),('Xtr',8364)]:
    hits=m.uniprot_query(f'organism_id:{tax} AND gene:CENPA','additional_animal_'+short)
    hits=sorted(hits,key=lambda t:(0 if 'reviewed (Swiss-Prot)' in t['entryType'] else 1,t['primaryAccession']))
    if hits:
        rows.append(m.urow(hits[0],short+'_CENH3','CENH3','Animal'))
        hs=m.uniprot_query(f'organism_id:{tax} AND protein_name:"Histone H3" AND length:[130 TO 140] NOT protein_name:centromeric','additional_animal_H3_'+short)
        hs=sorted(hs,key=lambda t:(0 if 'reviewed (Swiss-Prot)' in t['entryType'] else 1,t['primaryAccession']))
        if hs:rows.append(m.urow(hs[0],short+'_H3','H3','Animal'))
    else:missing.append(dict(species=short,control='CENH3',reason='No eligible UniProt gene:CENPA hit'))
# Stable de-duplication supports safe re-running.
rows=list({r['id']:r for r in rows}.values())
(D/'histone_manifest.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf8');m.fasta(rows,D/'histones.faa')
(m.ROOT/'validation'/'expanded_missing_controls.json').write_text(json.dumps(missing,ensure_ascii=False,indent=2),encoding='utf8')
print('FINAL',len(rows),'sequences',len(set(x['id'].split('_')[0] for x in rows)),'species',flush=True)
