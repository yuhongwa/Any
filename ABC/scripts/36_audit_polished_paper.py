"""对打磨版课程论文做数值核验：从原始结果文件独立取值，检查正文是否包含对应字符串。"""
import os
from pathlib import Path
import json, subprocess, sys, re
sys.stdout.reconfigure(encoding='utf8')
R = Path(os.environ.get("ABC_WORKSPACE", str(Path(__file__).resolve().parents[1]))); A = R / 'results'; D = R / 'data/inputs'
DOCX = R / 'reports' / 'pku26gXr3_课程论文_打磨版.docx'

from docx import Document
doc = Document(DOCX)
parts = [p.text for p in doc.paragraphs]
for t in doc.tables:
    for row in t.rows:
        for c in row.cells: parts.append(c.text)
T = '\n'.join(parts)

S = json.loads((A / 'analysis_summary.json').read_text(encoding='utf8'))
HC = json.loads((A / 'hit_context' / 'hit_context.json').read_text(encoding='utf8'))
SE = {x['query']: x for x in json.loads((A / 'satellite_search_summary.json').read_text(encoding='utf8'))}
SC = json.loads((A / 'final_database_scope.json').read_text(encoding='utf8'))
NJ = json.loads((A / 'trees' / 'satellite_family_summary.json').read_text(encoding='utf8'))
SENS = json.loads((A / 'trees' / 'histones_unique_HFD_summary.json').read_text(encoding='utf8'))
iq = (A / 'trees' / 'histones.iqtree').read_text(encoding='utf8')
lg = (A / 'trees' / 'histones.iqtree').read_text(encoding='utf8') + (A / 'trees' / 'histones.log').read_text(encoding='utf8') + ((A / 'trees_run.log').read_text(encoding='utf8', errors='ignore') if (A/'trees_run.log').exists() else '')
nj = (A / 'trees' / 'satellite_family.NJ_bootstrap_consensus.newick').read_text()
water = (A / 'domain_mapping' / 'wheat_CRW_water.txt').read_text()

def sup(x): return f'{x[0]:g}/{x[1]:g}'
checks = [
 ('核酸库记录数', f'{SC["nucleotide_records"]:,}'), ('核酸库bp', f'{SC["nucleotide_bp"]:,}'), ('蛋白域数', f'{SC["protein_domains"]:,}'),
 ('pBs301 HSP长', f'{SE["Wheat_AB088402"]["hsp_length"]} bp'), ('pBs301一致度', f'{SE["Wheat_AB088402"]["pident"]:.2f}%'),
 ('pBs301 E', '1.57×10⁻⁷²'), ('CEN180 HSP', f'{SE["Ath_CEN180_AS1"]["hsp_length"]} bp／{SE["Ath_CEN180_AS1"]["pident"]:.2f}%'),
 ('候选 HSP', f'{SE["Zma_CRM4TR_candidate"]["hsp_length"]} bp／{SE["Zma_CRM4TR_candidate"]["pident"]:.2f}%'),
 ('候选目标数', f'命中{SE["Zma_CRM4TR_candidate"]["blastn_subjects_dust_on"]}条'),
 ('DUST开/关', f'由{SE["Wheat_AB088402"]["blastn_subjects_dust_on"]}条增至{SE["Wheat_AB088402"]["blastn_subjects_dust_off"]}条'),
 ('CRW ORF', f'{HC["REXdb_ID12015"]["ORF"]["start"]:,}–{HC["REXdb_ID12015"]["ORF"]["end"]:,}位，{HC["REXdb_ID12015"]["ORF"]["aa"]:,} aa'),
 ('CRW LTR5', '–'.join(map(str, HC['REXdb_ID12015']['LTR']['LTR5']))),
 ('Ale LTR', f'{HC["REXdb_ID34"]["LTR"]["LTR5"][0]}–{HC["REXdb_ID34"]["LTR"]["LTR5"][1]}位和{HC["REXdb_ID34"]["LTR"]["LTR3"][0]:,}–{HC["REXdb_ID34"]["LTR"]["LTR3"][1]:,}位'),
 ('翻译比对', f'{HC["pBs301_translated_vs_Gag"]["length"]}个残基中有{HC["pBs301_translated_vs_Gag"]["identical"]}个相同'),
 ('SW得分', f'得分{HC["pBs301_translated_vs_Gag"]["score"]}'), ('打乱最高', f'最高得分仅为{HC["pBs301_translated_vs_Gag"]["shuffled_max_score_100"]}'),
 ('GAG起点aa', f'第{HC["CRW_gag_domain_start_aa"]}个氨基酸'),
 ('候选未命中段', f'第{HC["CRM4TR_candidate_unmatched_span"][0]}–{HC["CRM4TR_candidate_unmatched_span"][1]}位'),
 ('RT位点', f'{S["RT"]["alignment_sites"]}列'), ('RT简约', f'{S["RT"]["parsimony_informative"]}个简约信息位点'), ('RT模型', S['RT']['model']),
 ('CRM支持', sup(S['RT']['CRM_split']['support'])), ('Galadriel', sup(S['RT']['Galadriel_split']['support'])),
 ('组蛋白位点', f'{S["histones"]["alignment_sites"]}列'), ('CENH3/H3', sup(S['histones']['all_CENH3_split']['support'])),
 ('动物CENH3', sup(S['histones']['Animal_CENH3_split']['support'])), ('去重53', f'剩{SENS["unique_sequences"]}条'),
 ('植物CENH3位点', f'{S["plant_CENH3"]["alignment_sites"]}列'), ('植物模型', S['plant_CENH3']['model']),
 ('β副本', sup(S['plant_CENH3']['Hordeum_Secale_beta_split']['support'])),
 ('NJ位点', f'{NJ["retained_sites"]}个位点'), ('NJ支持', '{:g}%'.format(float(re.search(r'\)([\d.]+):', nj).group(1)))),
 ('参数130', '130个参数'), ('近零枝', re.search(r'(\d+) near-zero', lg).group(1) + '条近零内部枝'),
 ('Water', re.search(r'Length: (\d+)', water).group(1) + '列、' + re.search(r'\(([\d.]+)%\)', water).group(1) + '%一致'),
]
assert 'Number of parameters (K, model parameters and branch lengths): 130' in iq
bad = [(n, v) for n, v in checks if v not in T]
for n, v in checks: print(('OK  ' if v in T else 'MISS') + f'  {n}: {v}')
leftover = re.findall(r'【[^】]*】|TBD|待填|\bXX\b', T)
print('占位残留:', leftover)
sys.exit(1 if bad or leftover else 0)
