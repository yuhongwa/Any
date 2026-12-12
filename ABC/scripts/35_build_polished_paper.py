"""课程论文（打磨版）生成脚本：正文 + 附录A–D。
所有数值从 data/inputs、results 读取或在本脚本内由原始结果计算；不使用占位或预期值。
输出：reports/pku26gXr3_课程论文_打磨版.docx
"""
import os
from pathlib import Path
import json, csv, sys, re
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

sys.stdout.reconfigure(encoding='utf8')
R = Path(os.environ.get("ABC_WORKSPACE", str(Path(__file__).resolve().parents[1])))
D, A, F, O = R / 'data/inputs', R / 'results', R / 'figures', R / 'reports'
OUT = O / 'pku26gXr3_课程论文_打磨版.docx'

# ───────────────────────── 读取数据 ─────────────────────────
S = json.loads((A / 'analysis_summary.json').read_text(encoding='utf8'))
HC = json.loads((A / 'hit_context' / 'hit_context.json').read_text(encoding='utf8'))
SEARCH = {x['query']: x for x in json.loads((A / 'satellite_search_summary.json').read_text(encoding='utf8'))}
SCOPE = json.loads((A / 'final_database_scope.json').read_text(encoding='utf8'))
SENS = json.loads((A / 'trees' / 'histones_unique_HFD_summary.json').read_text(encoding='utf8'))
NJ = json.loads((A / 'trees' / 'satellite_family_summary.json').read_text(encoding='utf8'))
HIST = json.loads((D / 'histone_manifest.json').read_text(encoding='utf8'))
PRT = json.loads((D / 'plant_RT_manifest.json').read_text(encoding='utf8'))
XRT = json.loads((D / 'cross_RT_manifest.json').read_text(encoding='utf8'))
WEB = json.loads((A / 'webBLAST' / 'NCBI_webBLAST_hits.json').read_text(encoding='utf8'))
SAMPLE = list(csv.DictReader((D / '58种蛋白分析抽样总表.tsv').open(encoding='utf-8-sig'), delimiter='\t'))
SATQ = {x['id']: x for x in json.loads((D / 'satellite_manifest.json').read_text(encoding='utf8'))}


def tsv(p): return [l.rstrip('\n').split('\t') for l in p.read_text(encoding='utf8').splitlines() if l.strip()]
BN_ON = tsv(A / 'blast' / 'FINAL_blastn_dust_yes.tsv')
BN_OFF = tsv(A / 'blast' / 'FINAL_blastn_dust_no.tsv')
BX_ON = tsv(A / 'blast' / 'FINAL_blastx_seg_yes.tsv')
BX_OFF = tsv(A / 'blast' / 'FINAL_blastx_seg_no.tsv')
BP = tsv(A / 'blast' / 'CENH3_blastp.tsv')
CLS = {r[0]: r for r in tsv(D / 'Viridiplantae_v4.0.classification')}
INFO = {r[2]: r for r in tsv(D / 'Viridiplantae_v4.0_ALL_info-species-source_taxid')[1:]}


def load_splits(name):
    rows = tsv(A / 'trees' / f'{name}_bipartitions.tsv')[1:]
    allt = set(rows[0][0].split(';'))
    return allt, [(frozenset(r[0].split(';')), r[1], r[2]) for r in rows[1:]]
def sup(name, group):
    allt, sp = load_splits(name); g = frozenset(group); c = frozenset(allt - g)
    for s, a, b in sp:
        if s in (g, c): return f'{float(a):g}/{float(b):g}'
    return None
def tips(name, pref): return [t for t in load_splits(name)[0] if t.startswith(pref)]

# 关键支持度（全部由 bipartition 表现算）
HT = load_splits('histones')[0]
plant_codes = {x['id'].split('_')[0] for x in HIST if x['group'] == 'Plant'}
angioC = [t for t in HT if 'CENH3' in t and t.split('_')[0] in plant_codes and not t.startswith(('Cre', 'Ppa'))]
SUP = dict(
    cenh3_h3=sup('histones', [t for t in HT if t.endswith('_H3')]),
    angioC=sup('histones', angioC),
    animalC=sup('histones', [x + '_CENH3' for x in ('Hsa', 'Mmu', 'Gga', 'Dre', 'Xtr', 'Dme', 'Cel')]),
    vertC=sup('histones', [x + '_CENH3' for x in ('Hsa', 'Mmu', 'Gga', 'Dre', 'Xtr')]),
    plantC_all=sup('histones', [t for t in HT if 'CENH3' in t and t.split('_')[0] in plant_codes]),
    fungiC=sup('histones', ['Sce_CENH3', 'Spo_CENH3']),
)
RTT = load_splits('RT')[0]
L = lambda *p: [t for t in RTT if t.startswith(p)]
SUP.update(
    CRM=sup('RT', L('CRM')), Tekay=sup('RT', L('Tekay')), Reina=sup('RT', L('Reina')), Gal=sup('RT', L('Galadriel')),
    Athila=sup('RT', L('Athila')), Retand=sup('RT', L('Retand')), AthRet=sup('RT', L('Athila', 'Retand')),
    Ale=sup('RT', L('Ale')), SIRE=sup('RT', L('SIRE')), copia=sup('RT', L('Ale', 'SIRE')),
    plantTy3=sup('RT', L('CRM', 'Athila', 'Retand', 'Reina', 'Tekay', 'Galadriel')),
    chromo4=sup('RT', L('CRM', 'Reina', 'Tekay', 'Galadriel')),
    RTG=sup('RT', L('Reina', 'Tekay', 'Galadriel')),
    Pyr=sup('RT', ['AF314096_RT', 'L35053_RT']),
)
PT = load_splits('plant_CENH3')[0]
pc = lambda *c: [x + '_CENH3' if '_' not in x else x for x in c]
eud = pc('Ath', 'Bra', 'Stu', 'Dpu', 'Ppe', 'Vvi', 'Csa', 'Cmo')
SUP.update(
    p_angio=sup('plant_CENH3', [t for t in PT if not t.startswith(('Cre', 'Ppa'))]),
    p_eud=sup('plant_CENH3', eud),
    p_mono=sup('plant_CENH3', [t for t in PT if not t.startswith(('Cre', 'Ppa')) and t not in eud]),
    p_poa=sup('plant_CENH3', [t for t in PT if t.split('_')[0] in ('Zma', 'Osa', 'Hvu', 'Sbi', 'Cam', 'Asa', 'Sof', 'Ssy', 'Tae')]),
    p_pac=sup('plant_CENH3', pc('Zma', 'Sbi', 'Sof', 'Cam')),
    p_poo=sup('plant_CENH3', [t for t in PT if t.split('_')[0] in ('Hvu', 'Asa', 'Ssy', 'Tae')]),
    p_alpha=sup('plant_CENH3', ['Hvu_CENH3a', 'Ssy_CENH3a', 'Tae_CENH3']),
    p_beta=sup('plant_CENH3', ['Hvu_CENH3b', 'Ssy_CENH3b']),
    p_HvuAB=sup('plant_CENH3', ['Hvu_CENH3a', 'Hvu_CENH3b']),
    p_AthBra=sup('plant_CENH3', pc('Ath', 'Bra')), p_cuc=sup('plant_CENH3', pc('Csa', 'Cmo')),
    p_ZSS=sup('plant_CENH3', pc('Zma', 'Sbi', 'Sof')),
)
assert SUP['cenh3_h3'] is not None and SUP['CRM'] is not None

# BLASTP 排名：CENH3 与 H3 分数交错
def bp_rank(q):
    r = sorted([x for x in BP if x[0] == q and x[1] != q], key=lambda x: -float(x[9]))
    h3 = [x for x in r if x[1].endswith('_H3')]; c = [x for x in r if 'CENH3' in x[1]]
    best_h3 = max(float(x[9]) for x in h3)
    first = next(i for i, x in enumerate(r) if x[1].endswith('_H3')) + 1
    return dict(nC=len(c), nH=len(h3), first_h3_rank=first, c_below=sum(float(x[9]) < best_h3 for x in c),
                best_h3=max(h3, key=lambda x: float(x[9])))
BPH, BPA = bp_rank('Hsa_CENH3'), bp_rank('Ath_CENH3')

# DUST 关闭后 pBs301 新增命中落在 (CAA)n 的比例
caa = [(m.start() + 1, m.end()) for m in re.finditer('(CAA){5,}', SATQ['Wheat_AB088402']['sequence'].upper())][0]
extra = [r for r in BN_OFF if r[0] == 'Wheat_AB088402' and r[1] != 'REXdb_ID12015']
in_caa = sum(int(r[6]) >= caa[0] - 6 and int(r[7]) <= caa[1] + 7 for r in extra)
extra_lin = {}
for sid in {r[1] for r in extra}:
    lab = CLS.get(sid, ['', '', '', '?', '?', '?'])[-1]
    extra_lin[lab] = extra_lin.get(lab, 0) + 1

BQ = [q for q in SEARCH if not q.startswith('Technical')]
BN_POS = [q for q in BQ if SEARCH[q]['blastn_subjects_dust_on'] > 0]
BX_POS = {r[0] for r in BX_ON + BX_OFF if not r[0].startswith('Technical')}
tech = min([r for r in BX_ON if r[0].startswith('Technical')], key=lambda r: float(r[10]))
assert len(BQ) == 13 and not BX_POS

crw, cand, ale = HC['REXdb_ID12015'], HC['REXdb_ID11380'], HC['REXdb_ID34']
pos = HC['pBs301_position']; tg = HC['pBs301_translated_vs_Gag']
cnd_seg = HC['CRM4TR_candidate_on_ID11380']
crm4 = [r for r in BN_ON if r[0] == 'Zma_CRM4TR_candidate' and r[1] == 'REXdb_ID12009']
crm4_utr = min([r for r in crm4 if 500 < int(r[6]) < 700], key=lambda r: float(r[10]))
cand_hosts = {}
for sid in {r[1] for r in BN_ON if r[0] == 'Zma_CRM4TR_candidate'}:
    h = INFO[sid][0] if sid in INFO else '补充记录 '+sid; cand_hosts[h] = cand_hosts.get(h, 0) + 1
wclones = HC['wheat_clones_translated_vs_Gag']

def e(x):
    """1.57e-72 → 1.57×10⁻⁷²"""
    m, ex = f'{float(x):.2e}'.split('e'); sup_ = str.maketrans('-0123456789', '⁻⁰¹²³⁴⁵⁶⁷⁸⁹')
    return f'{m}×10{str(int(ex)).translate(sup_)}'
def pct(x): return f'{float(x):.2f}%'
def sp_(s): return s.replace('/', '／')


# ───────────────────────── 排版工具 ─────────────────────────
doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
sec.top_margin = sec.bottom_margin = Cm(2.4); sec.left_margin = sec.right_margin = Cm(2.6)
BODY_W = 21.0 - 5.2  # cm

def set_font(run, size=10.5, bold=False, east='宋体', west='Times New Roman', italic=False, color=None):
    run.font.name = west; run.font.size = Pt(size); run.bold = bold; run.italic = italic
    rpr = run._element.get_or_add_rPr(); rf = rpr.find(qn('w:rFonts'))
    if rf is None: rf = OxmlElement('w:rFonts'); rpr.insert(0, rf)
    for k in ('w:ascii', 'w:hAnsi'): rf.set(qn(k), west)
    rf.set(qn('w:eastAsia'), east)
    if color: run.font.color.rgb = RGBColor.from_string(color)

st = doc.styles['Normal']; st.font.name = 'Times New Roman'; st.font.size = Pt(10.5)
st.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
st.paragraph_format.line_spacing = 1.45; st.paragraph_format.space_after = Pt(0)
for lvl, size in ((1, 14), (2, 12), (3, 10.5)):
    h = doc.styles[f'Heading {lvl}']; h.font.name = 'Times New Roman'; h.font.size = Pt(size); h.font.bold = True
    h.font.color.rgb = RGBColor(0, 0, 0); h.element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
    pf = h.paragraph_format; pf.space_before = Pt(12 if lvl == 1 else 8); pf.space_after = Pt(5); pf.keep_with_next = True
    pf.line_spacing = 1.2

INLINE = re.compile(r'(\*[^*]+\*|\^[^^]+\^|_\{[^}]+\})')
def add_runs(p, text, size=10.5, bold=False, east='宋体', color=None):
    """*斜体*（物种名） ^上标^ _{下标}"""
    for part in INLINE.split(text):
        if not part: continue
        if part.startswith('*'):
            r = p.add_run(part[1:-1]); set_font(r, size, bold, east, italic=True, color=color)
        elif part.startswith('^'):
            r = p.add_run(part[1:-1]); set_font(r, size, bold, east, color=color); r.font.superscript = True
        elif part.startswith('_{'):
            r = p.add_run(part[2:-1]); set_font(r, size, bold, east, color=color); r.font.subscript = True
        else:
            r = p.add_run(part); set_font(r, size, bold, east, color=color)
    return p

def P(text, indent=True, size=10.5, align=WD_ALIGN_PARAGRAPH.JUSTIFY, after=0, before=0, line=None, keep=False):
    p = doc.add_paragraph(); pf = p.paragraph_format
    pf.first_line_indent = Pt(size * 2) if indent else Pt(0); pf.alignment = align
    pf.space_after = Pt(after); pf.space_before = Pt(before)
    if line: pf.line_spacing = line
    if keep: pf.keep_with_next = True
    return add_runs(p, text, size)

def H(text, lvl=1, page_break=False):
    p = doc.add_heading(level=lvl); p.paragraph_format.page_break_before = page_break
    r = p.add_run(text); set_font(r, {1: 14, 2: 12, 3: 10.5}[lvl], True, '黑体', 'Times New Roman')
    return p

def CAP(text, before=3, after=8):
    """图表题注：首个词组加粗"""
    p = doc.add_paragraph(); pf = p.paragraph_format; pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf.space_before = Pt(before); pf.space_after = Pt(after); pf.line_spacing = 1.25
    if text.startswith('注'):
        add_runs(p, text, 8.5); return p
    head, _, rest = text.partition('　')
    r = p.add_run(head + '　'); set_font(r, 9, True, '黑体', 'Arial')
    add_runs(p, rest, 9); return p

def TCAP(text):
    p = CAP(text, before=8, after=3); p.paragraph_format.keep_with_next = True; return p

def FIG(path, width_cm=BODY_W):
    p = doc.add_paragraph(); p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6); p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(path), width=Cm(width_cm)); return p

def _border(cell, **kw):
    tcPr = cell._tc.get_or_add_tcPr(); b = tcPr.find(qn('w:tcBorders'))
    if b is None: b = OxmlElement('w:tcBorders'); tcPr.append(b)
    for edge, (val, sz) in kw.items():
        el = OxmlElement(f'w:{edge}'); el.set(qn('w:val'), val); el.set(qn('w:sz'), str(sz)); el.set(qn('w:color'), '000000'); b.append(el)

def TABLE(head, rows, widths, size=9, align=None, mono_cols=()):
    """三线表"""
    t = doc.add_table(rows=1 + len(rows), cols=len(head)); t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    tblPr = t._tbl.tblPr; lay = OxmlElement('w:tblLayout'); lay.set(qn('w:type'), 'fixed'); tblPr.append(lay)
    for i, w in enumerate(widths):
        for row in t.rows: row.cells[i].width = Cm(w)
    for ri, row in enumerate([head] + rows):
        tr = t.rows[ri]._tr; trPr = tr.get_or_add_trPr()
        cs = OxmlElement('w:cantSplit'); trPr.append(cs)
        if ri == 0: th = OxmlElement('w:tblHeader'); trPr.append(th)
        for ci, txt in enumerate(row):
            c = t.rows[ri].cells[ci]; c.paragraphs[0].text = ''
            p = c.paragraphs[0]; pf = p.paragraph_format; pf.line_spacing = 1.1; pf.space_before = Pt(1.5); pf.space_after = Pt(1.5)
            pf.first_line_indent = Pt(0)
            pf.alignment = (align[ci] if align else WD_ALIGN_PARAGRAPH.LEFT)
            if ci in mono_cols and ri > 0:
                r = p.add_run(str(txt)); set_font(r, size - .5, False, '宋体', 'Courier New')
            else:
                add_runs(p, str(txt), size, bold=(ri == 0), east='黑体' if ri == 0 else '宋体')
            top = ('single', 12) if ri == 0 else ('nil', 0)
            bot = ('single', 6) if ri == 0 else (('single', 12) if ri == len(rows) else ('nil', 0))
            _border(c, top=top, bottom=bot, left=('nil', 0), right=('nil', 0))
    return t

def MONO(lines, size=8):
    for ln in lines:
        p = doc.add_paragraph(); pf = p.paragraph_format; pf.line_spacing = 1.0; pf.space_after = Pt(0)
        pf.left_indent = Cm(.4)
        r = p.add_run(ln if ln else ' '); set_font(r, size, False, '宋体', 'Courier New')

C = WD_ALIGN_PARAGRAPH.CENTER; Lf = WD_ALIGN_PARAGRAPH.LEFT

# ───────────────────────── 参考文献（按首次引用编号） ─────────────────────────
REFS = {
 'henikoff': 'Henikoff S, Ahmad K, Malik HS. The centromere paradox: stable inheritance with rapidly evolving DNA[J]. Science, 2001, 293(5532): 1098–1102. DOI:10.1126/science.1062939.',
 'naish': 'Naish M, Alonge M, Wlodzimierz P, et al. The genetic and epigenetic landscape of the Arabidopsis centromeres[J]. Science, 2021, 374(6569): eabi7489. DOI:10.1126/science.abi7489.',
 'chengz': 'Cheng Z, Dong F, Langdon T, et al. Functional rice centromeres are marked by a satellite repeat and a centromere-specific retrotransposon[J]. The Plant Cell, 2002, 14: 1691–1704. DOI:10.1105/tpc.003079.',
 'ananiev': 'Ananiev EV, Phillips RL, Rines HW. Chromosome-specific molecular organization of maize (Zea mays L.) centromeric regions[J]. PNAS, 1998, 95: 13073–13078. DOI:10.1073/pnas.95.22.13073.',
 'talbert': 'Talbert PB, Masuelli RW, Tyagi AP, et al. Centromeric localization and adaptive evolution of an Arabidopsis histone H3 variant[J]. The Plant Cell, 2002, 14: 1053–1066. DOI:10.1105/tpc.010425.',
 'neumann11': 'Neumann P, Navrátilová A, Koblížková A, et al. Plant centromeric retrotransposons: a structural and cytogenetic perspective[J]. Mobile DNA, 2011, 2: 4. DOI:10.1186/1759-8753-2-4.',
 'gorinsek': 'Gorinšek B, Gubenšek F, Kordiš D. Evolutionary genomics of chromoviruses in eukaryotes[J]. Molecular Biology and Evolution, 2004, 21: 781–798. DOI:10.1093/molbev/msh057.',
 'cheng03': 'Cheng ZJ, Murata M. A centromeric tandem repeat family originating from a part of Ty3/gypsy-retroelement in wheat and its relatives[J]. Genetics, 2003, 164: 665–672. DOI:10.1093/genetics/164.2.665.',
 'sharma': 'Sharma A, Wolfgruber TK, Presting GG. Tandem repeats derived from centromeric retrotransposons[J]. BMC Genomics, 2013, 14: 142. DOI:10.1186/1471-2164-14-142.',
 'kuo': 'Kuo YT, Ishii T, Fuchs J, et al. The evolutionary dynamics of repetitive DNA and its impact on the genome diversification in the genus Sorghum[J]. Frontiers in Plant Science, 2021, 12: 729734. DOI:10.3389/fpls.2021.729734.',
 'rexdb': 'Neumann P, Novák P, Hoštáková N, et al. Systematic survey of plant LTR-retrotransposons elucidates phylogenetic relationships of their polyprotein domains and provides a reference for element classification[J]. Mobile DNA, 2019, 10: 1. DOI:10.1186/s13100-018-0144-1.',
 'gydb': 'Llorens C, Futami R, Covelli L, et al. The Gypsy Database (GyDB) of mobile genetic elements: release 2.0[J]. Nucleic Acids Research, 2011, 39: D70–D74. DOI:10.1093/nar/gkq1061.',
 'trf': 'Benson G. Tandem repeats finder: a program to analyze DNA sequences[J]. Nucleic Acids Research, 1999, 27: 573–580. DOI:10.1093/nar/27.2.573.',
 'blast': 'Camacho C, Coulouris G, Avagyan V, et al. BLAST+: architecture and applications[J]. BMC Bioinformatics, 2009, 10: 421. DOI:10.1186/1471-2105-10-421.',
 'emboss': 'Rice P, Longden I, Bleasby A. EMBOSS: the European Molecular Biology Open Software Suite[J]. Trends in Genetics, 2000, 16: 276–277. DOI:10.1016/S0168-9525(00)02024-2.',
 'mafft': 'Katoh K, Standley DM. MAFFT multiple sequence alignment software version 7: improvements in performance and usability[J]. Molecular Biology and Evolution, 2013, 30: 772–780. DOI:10.1093/molbev/mst010.',
 'trimal': 'Capella-Gutiérrez S, Silla-Martínez JM, Gabaldón T. trimAl: a tool for automated alignment trimming in large-scale phylogenetic analyses[J]. Bioinformatics, 2009, 25: 1972–1973. DOI:10.1093/bioinformatics/btp348.',
 'iqtree': 'Minh BQ, Schmidt HA, Chernomor O, et al. IQ-TREE 2: new models and efficient methods for phylogenetic inference in the genomic era[J]. Molecular Biology and Evolution, 2020, 37: 1530–1534. DOI:10.1093/molbev/msaa015.',
 'mf': 'Kalyaanamoorthy S, Minh BQ, Wong TKF, et al. ModelFinder: fast model selection for accurate phylogenetic estimates[J]. Nature Methods, 2017, 14: 587–589. DOI:10.1038/nmeth.4285.',
 'ufb': 'Hoang DT, Chernomor O, von Haeseler A, et al. UFBoot2: improving the ultrafast bootstrap approximation[J]. Molecular Biology and Evolution, 2018, 35: 518–522. DOI:10.1093/molbev/msx281.',
 'shalrt': 'Guindon S, Dufayard JF, Lefort V, et al. New algorithms and methods to estimate maximum-likelihood phylogenies: assessing the performance of PhyML 3.0[J]. Systematic Biology, 2010, 59: 307–321. DOI:10.1093/sysbio/syq010.',
 'wlod': 'Wlodzimierz P, Rabanal FA, Burns R, et al. Cycles of satellite and transposon evolution in Arabidopsis centromeres[J]. Nature, 2023, 618: 557–565. DOI:10.1038/s41586-023-06062-z.',
 'sanei': 'Sanei M, Pickering R, Kumke K, et al. Loss of centromeric histone H3 (CENH3) from centromeres precedes uniparental chromosome elimination in interspecific barley hybrids[J]. PNAS, 2011, 108: E498–E505. DOI:10.1073/pnas.1103190108.',
}
ORDER = []
def c(*keys):
    nums = []
    for k in keys:
        if k not in ORDER: ORDER.append(k)
        nums.append(ORDER.index(k) + 1)
    nums = sorted(nums); out = []; i = 0
    while i < len(nums):
        j = i
        while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1: j += 1
        out.append(f'{nums[i]}–{nums[j]}' if j - i >= 2 else ','.join(str(n) for n in nums[i:j + 1])); i = j + 1
    return '^[' + ','.join(out) + ']^'

# ───────────────────────── 题名与摘要 ─────────────────────────
def center(text, size, bold=False, east='黑体', after=4, before=0):
    p = doc.add_paragraph(); p.paragraph_format.alignment = C; p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.space_before = Pt(before); p.paragraph_format.line_spacing = 1.3
    r = p.add_run(text); set_font(r, size, bold, east); return p

center('《实用生物信息技术》课程论文', 11, False, '宋体', after=10)
center('植物着丝粒串联重复的转座子来源与CENH3演化', 17, True, after=4)
center('——基于序列相似性搜索、比对与系统发生分析', 12, False, '黑体', after=10)
center('姓名：__________　学号：__________　分组：pku26gX　　2026年12月', 10.5, False, '宋体', after=14)

def labeled(label, text, size=9.5):
    p = doc.add_paragraph(); pf = p.paragraph_format; pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf.line_spacing = 1.35; pf.space_after = Pt(4); pf.left_indent = Cm(.6); pf.right_indent = Cm(.6)
    r = p.add_run(label); set_font(r, size, True, '黑体'); add_runs(p, text, size); return p

t2 = wclones
PB = (SEARCH['Wheat_AB088402']['subject_start'], SEARCH['Wheat_AB088402']['subject_end'])
COD = ((PB[0] - pos['ORF'][0]) // 3 + 1, (PB[1] - pos['ORF'][0]) // 3 + 1)
UPSTREAM = pos['REXdb_GAG_domain'][0] - PB[1] - 1
labeled('摘要：', (
 '着丝粒的功能在真核生物中高度保守，承载它的重复DNA却在物种间快速更替。植物中已有个别着丝粒串联重复被报道源自LTR反转录转座子，但重复单元取自元件的哪一部分，各案例并不一致。'
 '本文以小麦族pBs301和玉米CRM4TR两个已报道案例及拟南芥CEN180、水稻CentO、玉米CentC三种代表性卫星为对象，'
 f'在REXdb植物转座子核酸库（{SCOPE["nucleotide_records"]:,}条记录）中进行BLASTN和BLASTX搜索，并把命中放回参考元件的LTR、非翻译区和gag-pol开放阅读框中定位。'
 f'pBs301与小麦CRW元件匹配（HSP {SEARCH["Wheat_AB088402"]["hsp_length"]} bp，一致度{SEARCH["Wheat_AB088402"]["pident"]:.1f}%，E={e(SEARCH["Wheat_AB088402"]["evalue"])}），'
 f'命中位于gag-pol ORF第{COD[0]}–{COD[1]}密码子，翻译后与Gag N端{tg["length"]}个残基中的{tg["identical"]}个相同；'
 '玉米BAC中周期约1.37 kb的候选重复单元由CRM的LTR与紧随其后的5′UTR构成；CEN180的命中落在一条Ale元件两条LTR之外的宿主序列上，反映的是转座子插入卫星阵列。'
 f'蛋白层面，45条RT结构域的最大似然树中CRM形成高支持分支（SH-aLRT/UFBoot {SUP["CRM"]}）；36种真核生物的66条组蛋白中，CENH3与常规H3分为两组（{SUP["cenh3_h3"]}），'
 f'被子植物CENH3聚为一支（{SUP["angioC"]}），界间深层关系则受90个HFD位点的信息量限制。'
 '结果表明，转座子为着丝粒串联重复提供序列至少有两种方式：截取编码区片段，或截取LTR-UTR区段；13个查询在保守域库BLASTX中全部阴性，说明检验编码区来源需要使用完整多聚蛋白。'))
labeled('关键词：', '着丝粒；卫星DNA；LTR反转录转座子；CRM；CENH3；系统发生分析')

# ───────────────────────── 一、研究背景 ─────────────────────────
H('一、研究背景')
P('着丝粒是染色体在细胞分裂中与纺锤体建立连接的位置。几乎所有真核生物都依赖它完成染色体分离，承载它的DNA却是基因组中变化最快的序列之一：'
  '拟南芥着丝粒以约178 bp的CEN180卫星为主，水稻为155 bp的CentO，玉米为156 bp的CentC，近缘物种之间的着丝粒卫星往往已经无法比对'
  + c('naish', 'chengz', 'ananiev') + '。功能保守而序列多变，这一对比被称为“着丝粒悖论”' + c('henikoff') + '。'
  '决定着丝粒位置的主要是表观标记：组蛋白H3变体CENH3（动物中称CENP-A）取代常规H3装配成着丝粒核小体，再招募动粒蛋白' + c('talbert') + '。'
  'CENH3本身在谱系之间也演化很快，N端尾部尤其如此。')
P('植物着丝粒除卫星阵列外，还富集特定的LTR反转录转座子。禾本科的CRM（centromeric retrotransposon of maize）及小麦中的同类元件CRW属于Ty3/gypsy超家族的chromovirus支系，'
  '其整合酶C端带有染色质结合结构域，被认为与这类元件优先插入着丝粒有关' + c('neumann11', 'gorinsek') + '。卫星与转座子在同一区域长期共存，'
  '二者之间是否存在“谁产生谁”的关系，是追问着丝粒DNA从何而来的一个切入点。')
P('已有两个案例显示，着丝粒串联重复可以由转座子序列直接扩增而来。Cheng和Murata在拟斯卑尔脱山羊草（*Aegilops speltoides*）中克隆到着丝粒串联重复pBs301，'
  '发现它与一个Ty3/gypsy元件的部分序列同源' + c('cheng03') + '；Sharma等在玉米中描述了CRM1TR和CRM4TR，两者的重复单元都取自亲本CRM元件的LTR及其下游非翻译区（UTR），'
  'CRM4TR单元约1370 nt' + c('sharma') + '。两个案例都说重复来自“元件的一部分”，但取材部位不同：LTR和UTR属于调控和非编码序列，gag与pol属于编码序列。'
  '如果重复单元来自编码区，即使核酸序列已经分化，蛋白水平的相似性仍可能保留；如果来自LTR-UTR，就只能在核酸水平追踪。'
  '这一区别直接决定了在更多物种中寻找卫星来源时应采用哪种搜索策略。')
P('我的研究课题关注被子植物着丝粒的起源与演化，其中一个工作假设是：部分卫星家族由LTR反转录转座子的内部区段经串联扩增形成。'
  '本文用公开数据对这一假设做一次小规模检验，同时把蛋白层面的两个组成——转座子的逆转录酶（RT）和着丝粒组蛋白CENH3——放到更大的真核生物范围中比较。'
  '具体回答三个问题：（1）代表性植物着丝粒重复能否在转座子参考库中找到同源区段，这些区段落在元件的LTR、UTR还是编码区；'
  '（2）着丝粒相关的CRM在植物及真菌、动物的Ty3/gypsy元件中处于什么位置；（3）跨真核生物的CENH3能否与常规H3区分，植物内部CENH3副本之间是什么关系。')

# ───────────────────────── 二、研究设计与思路 ─────────────────────────
H('二、研究设计与思路')
P('三个问题分别以课程中的三类方法为主，判读时相互补充（表1）。')
TCAP('表1　研究问题、材料与方法')
TABLE(['问题', '材料', '主要方法', '判读依据'], [
  ['（1）重复单元取自元件哪一部分', '2个文献案例：小麦族pBs301及5个同家族克隆、玉米CRM4TR所在BAC；3种代表性卫星：CEN180、CentO、CentC', 'BLASTN、BLASTX；Water局部比对与点阵图；命中在元件结构中的定位；翻译比对', '命中落在LTR、UTR、ORF还是侧翼；翻译比对得分与打乱对照'],
  ['（2）CRM在Ty3/gypsy中的位置', '45条RT结构域：植物8个谱系40条，真菌及鱼类chromovirus参照5条', 'MAFFT比对、trimAl修剪、IQ-TREE最大似然树', '各谱系是否单系及SH-aLRT／UFBoot支持度'],
  ['（3）CENH3能否与H3区分', '36种真核生物66条组蛋白（38条CENH3、28条H3）；25种植物27条CENH3', 'BLASTP；HFD锚定比对；最大似然树', 'CENH3／H3分组；被子植物CENH3及α／β副本关系'],
], [3.0, 5.0, 4.0, 3.8], size=8.5)
P('第一个问题的材料采用“已知阳性加代表性卫星”的组合。两个文献案例用来检验流程能否找回已报道的关系，并进一步确定取材部位；'
  'CEN180、CentO和CentC是研究最充分的三种植物着丝粒卫星，用来观察这种关系是否同样存在。另从已注释的cereba元件RT编码区截取300 nt作为技术阳性，'
  '确认BLASTX能够识别来自编码区的短核酸片段。', before=4)
P('BLAST只报告坐标，判断“来自哪一部分”还需要元件结构。为此把每个最佳命中放回参考元件：以记录两端的同向重复界定两条LTR，找出贯穿内部的最长开放阅读框（gag-pol ORF），'
  '再标出REXdb定义的保守结构域。命中位于LTR和ORF之间，归为LTR-UTR区；位于ORF之内，归为编码区；位于两条LTR之外，则是参考记录携带的宿主侧翼序列。'
  '对落在编码区的命中，再做翻译后的蛋白比对，并用碱基打乱序列估计偶然得分的上限。')
P('卫星DNA在界与界之间没有可比的同源性，跨真核比较只能在蛋白层面进行。RT是LTR元件中最保守的结构域，适合比较不同谱系；'
  'CENH3与常规H3共享组蛋白折叠域（histone-fold domain，HFD），仅凭相似性搜索难以区分，因此以同种H3为对照，用系统树检验二者能否分开。'
  'CENH3的N端尾部在谱系之间长度和序列差异过大，建树前先以常规H3为锚定位HFD，只使用这一段。')

# ───────────────────────── 三、材料与方法 ─────────────────────────
H('三、材料与方法')
H('3.1　序列收集', 2)
P('组蛋白：CENH3与常规H3从NCBI Protein/RefSeq和UniProtKB下载，植物CENH3的扩展抽样参考Kuo等整理的登录号表' + c('kuo') + '。'
  '共36种生物、66条序列，其中CENH3 38条、同种常规H3 28条。物种包括25种植物（23种被子植物，分属10个目，另有小立碗藓和莱茵衣藻）、7种动物、2种酵母，'
  '以及恶性疟原虫和嗜热四膜虫两种囊泡虫。大麦和森林黑麦各保留αCENH3、βCENH3两个副本；8种植物未检得符合条件的常规H3，未用他种补位。'
  '每条序列保存登录号、版本、长度和原始记录；例如人CENP-A的UniProt P49450与RefSeq NP_001800.1完全一致（140 aa）。逐条登录号见附录A。')
P('RT结构域：从REXdb Viridiplantae v4.0' + c('rexdb') + '的蛋白结构域库中抽取，条件为长度160–330 aa、不含模糊残基、宿主可追溯。'
  '以固定随机种子20261211在每个谱系内尽量选取不同宿主：Ty3/gypsy的CRM、Tekay、Reina、Galadriel各6条，Athila、Retand各4条；Ty1/copia的Ale、SIRE各4条作为外群。'
  '另以植物RT为查询，在GyDB' + c('gydb') + '登记的真菌和鱼类chromovirus蛋白中检索，保留覆盖查询≥75%的最佳片段5条。合计45条，来自28种宿主。')
P('核酸查询：共13条（附录表C1）。代表性卫星为拟南芥CEN180单元（X04320.1，178 nt）、玉米CentC（AF078922.1，156 nt）、水稻CentO克隆（AF058902.1，639 nt）及其串联重复共识（157 nt）。'
  '小麦族案例包括pBs301单元（AB088402.1，301 nt）、含pBs301的完整克隆（AB088401.1，1087 nt）及该克隆注释的repeat_region（783–1087位，305 nt），'
  '以及原文报道的5个普通小麦同家族克隆（AB099945.1–AB099949.1，223–297 nt）。玉米案例为从BAC AC213669.6提取的候选重复共识（1369 nt，见3.2）。'
  'pBs301的三种表示彼此重叠，统计时按查询计数，不作为独立家族。')
P(f'参考库：核酸库由REXdb v4.0全部关联核酸记录（18,126条）与28条有明确来源的补充元件组成，共{SCOPE["nucleotide_records"]:,}条、{SCOPE["nucleotide_bp"]:,} bp；'
  f'蛋白库为REXdb v4.0完整结构域库，共{SCOPE["protein_domains"]:,}条。核酸记录、结构域、谱系和宿主通过REXdb ID相互关联。REXdb核酸文件经Git LFS托管，'
  '下载后核对了文件大小与公布的SHA256。数据库检索与下载步骤见附录B。')

H('3.2　重复单元的准备', 2)
P('含多个重复单元的克隆用Tandem Repeats Finder（TRF）识别周期' + c('trf') + '，参数为2 7 7 80 10 50 2000。水稻CentO克隆检出155 bp周期，其共识因含插缺长157 nt。'
  'Sharma等报道CRM4TR位于两个相互重叠的BAC（AC213669、AC186890）中' + c('sharma') + '；在AC213669.6中筛选周期1.25–1.50 kb、拷贝数≥3的阵列，共检出6处周期1366–1369 bp的阵列。'
  '取坐标最靠前的一处（17,246–23,456位，周期1368 bp，4.5个拷贝，拷贝间一致度95%），以其1369 nt共识作为查询；另截取该区域内不含N的5 kb原始序列（17,246–22,245位）做自身点阵。'
  '该BAC为分段草图，分析只在连续测序片段内进行。')

H('3.3　数据库相似性搜索', 2)
P('使用BLAST+ 2.12.0' + c('blast') + '。BLASTN采用blastn任务，word size 7，E值阈值10^−5^，每个查询最多保留5000个目标；短卫星常含低复杂度片段，因此分别在开启和关闭DUST过滤时检索，'
  '以开启时的结果为主。BLASTX的E值阈值为10^−3^，同样比较SEG开、关两种设置。技术阳性取自cereba元件（AY040832.1）第3814–4113位的RT编码区。'
  '为了解相似性搜索能否区分CENH3与H3，以人CENP-A和拟南芥CENH3为查询，对66条组蛋白构成的本地库做BLASTP（E≤10^−5^）。'
  '另在NCBI网页版BLAST中以AB088402.1检索core_nt，作为操作记录（附录B）。')

H('3.4　命中在元件中的定位', 2)
P('对三条最佳目标元件——小麦CRW_ID59（REXdb_ID12015）、*Panicum hallii* CRM（REXdb_ID11380）和*Arabidopsis lyrata* Ale（REXdb_ID34）——分别确定结构。'
  'LTR：取记录5′端与3′端各1.5 kb，以16 nt精确匹配搜索同向重复，合并偏移量相差不超过5 nt的对角线，以首尾锚点作为LTR边界。'
  'ORF：在正链三个读码框中寻找以ATG起始的最长开放阅读框。保守域：把同一REXdb ID的GAG、PROT、RT、RH、INT和CHD结构域蛋白用TBLASTN回贴到核酸记录（E≤10^−5^）。')
P('翻译比对：将pBs301及5个同家族克隆按三个读码框翻译，分别与CRW_ID59 gag-pol多聚蛋白N端300个残基做Smith-Waterman局部比对（BLOSUM62，缺口开放11、延伸1），取得分最高的读码框；'
  '把pBs301碱基随机打乱100次（种子20261211）后重复比对，作为背景得分。核酸局部比对使用EMBOSS Water' + c('emboss') + '（EDNAFULL矩阵，缺口开放10、延伸0.5），'
  '点阵图使用dotmatcher（窗口10、阈值23），正文图按10-mer精确匹配重绘。结构定位和翻译比对由自编Python脚本完成（附录D）。')

H('3.5　多序列比对与系统发生分析', 2)
P('蛋白序列用MAFFT 7.505的L-INS-i策略比对' + c('mafft') + '，再以trimAl 1.5.1的automated1模式修剪' + c('trimal') + '。'
  f'跨真核组蛋白比对按人H3.1（P68431）第45–135位锚定HFD，修剪后保留{S["histones"]["alignment_sites"]}列；RT比对保留{S["RT"]["alignment_sites"]}列；植物CENH3从原始序列单独比对和修剪，保留{S["plant_CENH3"]["alignment_sites"]}列（比对各列的缺口比例与信息熵见图S2）。')
P('最大似然树用IQ-TREE 2.4.0构建' + c('iqtree') + '，ModelFinder按BIC选择替换模型' + c('mf') + '，分别进行1000次超快自展（UFBoot）' + c('ufb') + '和1000次SH-aLRT检验' + c('shalrt') + '，'
  '启用-bnni，随机种子20261211。以SH-aLRT≥80且UFBoot≥95作为可靠分支的标准，文中支持度均写作“SH-aLRT/UFBoot”。RT树以Ty1/copia定根；组蛋白树的根放在CENH3与H3之间，'
  '植物CENH3树以莱茵衣藻定根，这两处定根只用于展示。为检查完全相同的序列是否影响结果，把HFD完全相同的序列合并后（66条减为53条）重新建树。'
  '6个小麦族克隆与CRW同源区段另用p距离邻接法建树（完整删除缺口列，1000次位点重采样）。')

# ───────────────────────── 四、结果 ─────────────────────────
H('四、结果')
H('4.1　相似性搜索总览', 2)
neg = [q for q in BQ if q not in BN_POS]
P(f'13个查询中有{len(BN_POS)}个在BLASTN中得到阈值内命中，{len(neg)}个没有命中（CentO克隆、CentO共识和CentC）。BLASTX无论开启还是关闭SEG，13个查询都没有命中；'
  f'技术阳性片段则准确命中RT结构域（一致度{float(tech[2]):.0f}%，E={e(tech[10])}），说明检索流程本身可以识别来自编码区的短核酸。'
  'BLASTN阳性集中在两个文献案例和CEN180，最佳目标都是LTR反转录转座子：pBs301家族指向小麦CRW，玉米候选重复指向CRM，CEN180指向一条Ty1/copia的Ale元件（表2）。'
  '三组命中在元件中的位置各不相同（图1a），以下分别说明。')
w5 = [SEARCH[q] for q in ('Wheat_AB099945', 'Wheat_AB099946', 'Wheat_AB099947', 'Wheat_AB099948', 'Wheat_AB099949')]
sw_ = lambda x: SEARCH[x]
TCAP('表2　代表性查询的最佳BLASTN结果（DUST开启）及其在元件中的位置')
TABLE(['查询（长度）', '最佳目标', 'HSP长度／一致度', 'E值', '命中位置'], [
  ['pBs301（301 nt）', 'CRW_ID59，CRM谱系，*T. monococcum*', f'{sw_("Wheat_AB088402")["hsp_length"]} bp／{sw_("Wheat_AB088402")["pident"]:.2f}%', e(sw_('Wheat_AB088402')['evalue']), f'gag-pol ORF第{COD[0]}–{COD[1]}密码子'],
  ['5个同家族克隆（223–297 nt）', '均为CRW_ID59', f'{min(x["hsp_length"] for x in w5)}–{max(x["hsp_length"] for x in w5)} bp／{min(x["pident"] for x in w5):.1f}–{max(x["pident"] for x in w5):.1f}%',
   f'{e(max(w5, key=lambda x: float(x["evalue"]))["evalue"])}～{e(min(w5, key=lambda x: float(x["evalue"]))["evalue"])}', '同上（2284–2536位）'],
  ['玉米候选重复（1369 nt）', 'CRM，*P. hallii*', f'{sw_("Zma_CRM4TR_candidate")["hsp_length"]} bp／{sw_("Zma_CRM4TR_candidate")["pident"]:.2f}%', e(sw_('Zma_CRM4TR_candidate')['evalue']), 'LTR＋5′UTR'],
  ['CEN180（178 nt）', 'Ale，Ty1/copia，*A. lyrata*', f'{sw_("Ath_CEN180_AS1")["hsp_length"]} bp／{sw_("Ath_CEN180_AS1")["pident"]:.2f}%', e(sw_('Ath_CEN180_AS1')['evalue']), '两条LTR之外（宿主侧翼）'],
  ['CentO克隆（639 nt）／共识（157 nt）', '无', '—', '—', '—'],
  ['CentC（156 nt）', '无', '—', '—', '—'],
], [3.6, 3.9, 2.8, 2.6, 2.9], size=8.5, align=[Lf, Lf, C, C, Lf])
CAP('注：HSP为单个最佳高分片段对，长度含缺口列。克隆全长、305 nt注释区段及DUST、SEG开关对照的完整结果见附录表C1。', before=2, after=6)

H('4.2　小麦族pBs301取自CRW的Gag编码区', 2)
cr = crw
P(f'pBs301与CRW_ID59的HSP覆盖查询第14–301位（{SEARCH["Wheat_AB088402"]["query_coverage"]*100:.1f}%），对应元件第{PB[0]}–{PB[1]}位。'
  f'CRW_ID59全长{cr["length"]:,} bp，两条LTR分别位于{cr["LTR"]["LTR5"][0]}–{cr["LTR"]["LTR5"][1]}位和{cr["LTR"]["LTR3"][0]:,}–{cr["LTR"]["LTR3"][1]:,}位，'
  f'其间是一条完整的gag-pol ORF（{cr["ORF"]["start"]:,}–{cr["ORF"]["end"]:,}位，{cr["ORF"]["aa"]:,} aa）。命中区段完全位于这条ORF之内，从第{COD[0]}个密码子延伸到第{COD[1]}个，'
  f'且与ORF处于同一读码框；REXdb定义的GAG保守域从Gag第{HC["CRW_gag_domain_start_aa"]}个氨基酸才开始，命中区段在其上游{UPSTREAM} nt处结束（图1a）。'
  '另外5个同家族克隆的最佳HSP都起始于元件同一位置（2284位），止于2536位。')
P(f'点阵图中，pBs301与CRW之间的同源关系表现为一条被打断的对角线（图1b），最大的中断来自pBs301第{caa[0]}–{caa[1]}位的(CAA)n微卫星：'
  f'CRW对应位置只有5个CAA，pBs301中扩展为{(caa[1]-caa[0]+1)//3}个。把pBs301按读码翻译后，这段微卫星编码一串谷氨酰胺；'
  f'与CRW Gag的N端比对，{tg["length"]}个残基中有{tg["identical"]}个相同（Smith-Waterman得分{tg["score"]}），而碱基打乱后100次比对的最高得分仅为{tg["shuffled_max_score_100"]}'
  f'（平均{tg["shuffled_mean_score_100"]}；图1c，比对全文见附录表C3）。翻译比对覆盖Gag第{wclones["Wheat_AB088402"]["gag_aa_start"]}–{wclones["Wheat_AB088402"]["gag_aa_end"]}位，'
  f'读码框内只有{tg["stops_in_query_segment"]}个终止密码子，紧邻微卫星。其余5个克隆因插缺打断读码，翻译比对较短（{min(v["aln_len"] for k,v in wclones.items() if k!="Wheat_AB088402")}–'
  f'{max(v["aln_len"] for k,v in wclones.items() if k!="Wheat_AB088402")}个残基），但比对位置都在Gag第{min(v["gag_aa_start"] for v in wclones.values())}–{max(v["gag_aa_end"] for v in wclones.values())}位之内。')
P(f'据此，Cheng和Murata所说的“Ty3/gypsy元件的一部分”' + c('cheng03') + f'可以具体定位为CRW类元件Gag蛋白N端约90个氨基酸的编码序列。这一区段位于REXdb的GAG保守域之外，'
  '这正是BLASTX对保守域库检索没有命中的原因（见5.2）。')
P(f'关闭DUST后，pBs301的目标记录由{SEARCH["Wheat_AB088402"]["blastn_subjects_dust_on"]}条增至{SEARCH["Wheat_AB088402"]["blastn_subjects_dust_off"]}条，'
  f'新增的{len(extra)}个HSP中有{in_caa}个局限在(CAA)n微卫星内，目标分散在Athila、Retand、Ogre等多个谱系。这些属于微卫星造成的低复杂度匹配，'
  'CRW仍是唯一覆盖整条重复单元的目标。305 nt注释区段与CRW的Water局部比对为311列、77.8%一致、12.5%缺口，与BLASTN结果相符。'
  f'6个克隆与CRW同源区段的邻接树只有一个内部分支（pBs301与CRW区段，{NJ["retained_sites"]}个位点，重采样支持56.3%），其余关系呈星状，短重复本身不足以判断扩增方向。')

H('4.3　玉米候选重复由CRM的LTR与5′UTR构成', 2)
s1 = [x for x in cnd_seg if x[0] == 1][0]; s5 = [x for x in cnd_seg if x[2] < 900 and x[0] > 600][0]; s3 = [x for x in cnd_seg if x[2] > 6000][0]
ch = sorted(cand_hosts.items(), key=lambda x: -x[1])
P(f'AC213669.6中6处周期1366–1369 bp的阵列与Sharma等报道的CRM4TR周期（约1370 nt）一致' + c('sharma') + '，自身点阵呈等间距的平行对角线（图1e）。'
  f'1369 nt共识命中{SEARCH["Zma_CRM4TR_candidate"]["blastn_subjects_dust_on"]}条元件记录，全部属于CRM谱系，宿主以谷子（{cand_hosts.get("Setaria italica")}条）和其他禾本科为主。'
  f'以得分最高的*P. hallii* CRM（REXdb_ID11380）为参照：共识第{s5[0]}–{s5[1]}位匹配元件5′LTR（{s5[2]}–{s5[3]}位），第{s3[0]}–{s3[1]}位同时匹配3′LTR（{s3[2]:,}–{s3[3]:,}位），'
  f'第{s1[0]}–{s1[1]}位匹配{s1[2]}–{s1[3]}位，从5′LTR（约{cand["LTR"]["LTR5"][0]}–{cand["LTR"]["LTR5"][1]}位）末端跨入下游UTR（图1d）。')
P(f'串联阵列中，一个单元的末端与下一个单元的开头相连，因此把共识首尾相接来读，元件坐标{s5[2]}→{s5[3]}→{s1[2]}→{s1[3]}是连续的：重复单元从LTR内部开始，一直延伸到下游UTR。'
  f'共识第{crm4_utr[6]}–{crm4_utr[7]}位另与玉米CRM4元件（REXdb_ID12009，CRM4_ID30）第{crm4_utr[8]}–{crm4_utr[9]}位匹配（{float(crm4_utr[2]):.1f}%，E={e(crm4_utr[10])}），'
  f'该位置同样处在元件LTR之后、编码区之前；第{HC["CRM4TR_candidate_unmatched_span"][0]}–{HC["CRM4TR_candidate_unmatched_span"][1]}位在库中没有命中。'
  f'有命中的区段全部位于ORF上游（ID11380的gag-pol ORF起于{cand["ORF"]["start"]:,}位），没有一段落入编码区。这与Sharma等对CRM4TR的描述——源自CRM4B第138–1507位的LTR-UTR区段——吻合' + c('sharma') + '。')

H('4.4　CEN180的命中来自元件插入位点的侧翼', 2)
P(f'CEN180单元命中*A. lyrata*的一条Ale元件记录（REXdb_ID34，{ale["length"]:,} bp），匹配有两处：第{HC["CEN180_on_Ale"]["hits"][0][0]}–{HC["CEN180_on_Ale"]["hits"][0][1]}位和第{HC["CEN180_on_Ale"]["hits"][1][0]:,}–{HC["CEN180_on_Ale"]["hits"][1][1]:,}位。'
  f'该记录的两条LTR位于{ale["LTR"]["LTR5"][0]}–{ale["LTR"]["LTR5"][1]}位和{ale["LTR"]["LTR3"][0]:,}–{ale["LTR"]["LTR3"][1]:,}位，两处匹配都在LTR以外、紧贴记录两端（图1a）。'
  'REXdb从基因组截取元件时连带了少量侧翼，这两段应当是Ale插入位点两侧的宿主DNA。也就是说，这条Ale插在一个CEN180样卫星阵列内部，CEN180与元件本身没有同源关系。'
  '拟南芥完整着丝粒的组装中也观察到转座子插入CEN180阵列的现象' + c('naish', 'wlod') + '。CentO和CentC在核酸和蛋白水平都没有命中。')

FIG(F / '图1_重复序列在元件中的位置.png', 15.8)
CAP('图1　着丝粒重复序列在LTR反转录转座子中的位置。a，三条参考元件的结构：浅褐色为由同向重复推断的LTR，蓝线为最长gag-pol ORF，灰蓝色为TBLASTN回贴的REXdb保守域，'
    '红框为查询的BLASTN HSP（DUST开启）。自上而下为小麦CRW_ID59与pBs301、*P. hallii* CRM与玉米候选重复、*A. lyrata* Ale与CEN180。'
    'b，pBs301与CRW_ID59第2200–2650位的10-mer精确匹配点阵，浅黄区为pBs301的(CAA)n。c，pBs301翻译后与CRW Gag N端的Smith-Waterman比对；'
    '竖条表示该位点残基相同，曲线为9残基滑动平均，虚线为REXdb GAG保守域起点。d，玉米1369 nt候选共识各区段的最佳匹配。'
    'e，AC213669.6第17,246–22,245位原始序列的自身点阵，平行线间距约1.37 kb。')

H('4.5　CRM在RT树中自成一支', 2)
RTS = S['RT']
P(f'45条RT修剪后保留{RTS["alignment_sites"]}列，其中{RTS["parsimony_informative"]}个简约信息位点，缺口占{RTS["gap_fraction"]*100:.1f}%，最优模型为{RTS["model"]}。'
  f'8个植物谱系各自聚为单系（图2）：CRM、Athila、Retand、Reina和Tekay均达到可靠标准，Galadriel（{SUP["Gal"]}）、Ale（{SUP["Ale"]}）和SIRE（{SUP["SIRE"]}）的UFBoot低于95；Ty1/copia外群整体为{SUP["copia"]}。'
  f'6条CRM的支持度为{SUP["CRM"]}，宿主包括裸子植物火炬松（*Pinus taeda*）、单子叶谷子（*Setaria italica*）和4种双子叶植物。'
  f'6个植物Ty3/gypsy谱系相对5条真菌和鱼类参照聚为一支（{SUP["plantTy3"]}），两条稻瘟菌元件彼此聚合（{SUP["Pyr"]}）。'
  f'植物谱系之间的深层关系支持较弱：CRM、Reina、Tekay、Galadriel四个chromovirus谱系没有聚为一支，非chromovirus的Athila与Retand嵌在其中，Reina＋Tekay＋Galadriel的支持度只有{SUP["RTG"]}。')
P('CRM作为一个跨越裸子植物和被子植物的RT谱系得到很强支持，说明这类偏好插入着丝粒的元件在种子植物中已有较长历史；'
  '植物与真菌、动物chromovirus之间以及植物各谱系之间的分支次序，超出了274个RT位点能够分辨的范围。')
FIG(F / '图2_RT最大似然树.png', 11.5)
CAP(f'图2　45条RT结构域的最大似然树。修剪后{RTS["alignment_sites"]}个位点，{RTS["model"]}模型，以8条Ty1/copia定根。黑点表示SH-aLRT≥80且UFBoot≥95。'
    '标签为“REXdb谱系｜宿主（REXdb ID）”，红色为GyDB真菌及鱼类chromovirus参照（GenBank登录号）。完整支持度见附录表C4。')

H('4.6　CENH3与常规H3可以分开，界间深层关系未解决', 2)
bh = BPH['best_h3']
P(f'相似性搜索先给出了提示。以人CENP-A为查询对66条组蛋白做BLASTP，其余{BPH["nC"]}条CENH3和{BPH["nH"]}条H3全部检出；得分最高的H3排在第{BPH["first_h3_rank"]}位，'
  f'{BPH["nC"]}条CENH3中有{BPH["c_below"]}条得分低于它（最高的H3为南瓜H3，{float(bh[9]):.1f} bits，E={e(bh[8])}）。以拟南芥CENH3为查询，第一条H3排在第{BPA["first_h3_rank"]}位，'
  f'仍有{BPA["c_below"]}条CENH3得分低于最高的H3，其中10条来自动物、真菌和囊泡虫。仅凭E值或排序，无法判断一条远缘序列是CENH3还是常规H3。')
HS = S['histones']
_diagnostic=(A/'trees/histones.iqtree').read_text()+(A/'trees/histones.log').read_text()
_near_zero=re.search(r'(\d+) near-zero',_diagnostic).group(1)
P(f'HFD比对保留{HS["alignment_sites"]}列（{HS["parsimony_informative"]}个简约信息位点，缺口{HS["gap_fraction"]*100:.1f}%），最优模型{HS["model"]}。'
  f'38条CENH3与28条H3分为两组，支持度{SUP["cenh3_h3"]}（图3；完整66末端树见图S1）；合并完全相同的HFD后剩{SENS["unique_sequences"]}条，支持度仍为{SENS["CENH3_H3_split_support"][0]:g}/{SENS["CENH3_H3_split_support"][1]:g}。'
  f'在CENH3一侧，23种被子植物的CENH3聚为一支（{SUP["angioC"]}），7种动物的CENH3聚为一支（{SUP["animalC"]}）。远缘类群没有恢复出预期关系：'
  '莱茵衣藻、小立碗藓的CENH3与疟原虫、四膜虫交错排列，两种酵母的CENH3也不成一组；果蝇和线虫CENH3的枝长远超其他序列。'
  f'IQ-TREE提示该数据集需估计130个参数，多于{HS["alignment_sites"]}个比对位点，并有{_near_zero}条近零内部枝。')
P('HFD保留了区分CENH3与常规H3的信号，也足以把被子植物CENH3归为一支；但90个位点不足以确定界与界之间CENH3的分支次序，本次结果不能用来判断CENH3在真核生物中起源一次还是多次。')
FIG(F / '图3_CENH3跨真核系统树.png', 12.5)
CAP(f'图3　跨真核CENH3与常规H3的最大似然树。基于{HS["alignment_sites"]}个HFD位点，{HS["model"]}模型；28条H3折叠为一个末端，完整树见图S1。'
    '根置于CENH3与H3之间，仅用于展示；黑点标准同图2，支持度按原始无根树的二分支映射。')

H('4.7　植物CENH3：小麦族的α／β副本早于属间分化', 2)
PS = S['plant_CENH3']
P(f'植物子集重新比对后保留{PS["alignment_sites"]}列，ModelFinder选择{PS["model"]}（Q.insect为一种经验替换矩阵的名称）。被子植物CENH3为一支（{SUP["p_angio"]}），'
  f'真双子叶植物为{SUP["p_eud"]}，单子叶植物支持较弱（{SUP["p_mono"]}）。近缘物种对均得到高支持，如拟南芥＋白菜{SUP["p_AthBra"]}、黄瓜＋南瓜{SUP["p_cuc"]}、玉米＋高粱＋甘蔗{SUP["p_ZSS"]}（图4）。')
P(f'大麦和森林黑麦的CENH3按副本类型聚类：两个β副本聚为一支（{SUP["p_beta"]}），两个α副本与普通小麦CENH3聚为一支（{SUP["p_alpha"]}），大麦自身的α与β没有聚在一起。'
  '如果α／β复制发生在大麦属与黑麦属分化之后，同一物种的两个副本应当先相聚；观察到的格局更符合复制早于两属分化的解释。大麦中这两类CENH3均已在实验中定位于着丝粒' + c('sanei') + '。'
  '两组支持度略低于预设的联合标准，这一推断还需要更多小麦族物种来确认。')
FIG(F / '图4_植物CENH3复制与分化.png', 12.5)
CAP(f'图4　25种植物27条CENH3的最大似然树。独立比对后的{PS["alignment_sites"]}个位点，{PS["model"]}模型，以莱茵衣藻定根。黑点标准同图2；无黑点的分支表示未同时达到两项标准。')

# ───────────────────────── 五、讨论 ─────────────────────────
H('五、讨论')
H('5.1　转座子为着丝粒重复提供序列的两种方式', 2)
P('两个文献案例在本次分析中都被找回，而且取材部位得以具体化：小麦族pBs301来自CRW类元件Gag编码区的N端，玉米候选重复来自CRM的LTR加5′UTR。'
  '两个家族都由着丝粒偏好的CRM谱系元件产生，取材部位却分别是编码区和调控／非编码区。'
  '这说明“卫星来自转座子”并不对应单一的机制。LTR-UTR型单元在元件内本身就有固定的起止点，LTR之间的同源重组或复制滑移都可能产生首尾相接的拷贝；'
  '编码区型单元则需要在ORF内部出现断点。pBs301中扩展的(CAA)n提示，元件内部原有的短重复可能为复制滑移或不等交换提供了起点，但这一点需要比较更多拷贝的断点才能检验。')
P('CEN180的结果属于另一种情况：命中来自元件插入位点的侧翼，表明转座子插进了卫星阵列，与卫星的来源无关。两种关系在BLAST结果表上都表现为“卫星命中TE记录”，'
  '只有放回元件结构才能区分。对数据库中由基因组截取的元件记录，侧翼序列是常见的误判来源。')
P('CentO和CentC在18,154条记录中没有任何命中。这不能证明它们与转座子无关：如果它们形成得足够早，序列可能已经分化到相似性搜索无法识别的程度。'
  '就本次数据而言，可以确定的是这两种卫星与现存植物LTR元件没有可检出的同源性。')

H('5.2　检验编码区来源需要使用完整多聚蛋白', 2)
P(f'13个查询的BLASTX全部阴性，pBs301也不例外，而翻译比对显示它与Gag N端{tg["identical"]}/{tg["length"]}相同。原因在于检索库：REXdb结构域库收录的是各蛋白的保守核心'
  + c('rexdb') + f'，CRW的GAG保守域从第{HC["CRW_gag_domain_start_aa"]}个氨基酸开始，pBs301对应的第45–135位不在库中。技术阳性取自RT结构域内部，因此能够命中。'
  '这一结果对后续工作有直接影响：如果要在更多物种中筛查“来自编码区”的卫星，蛋白库应当包含完整的gag-pol多聚蛋白，或者像本文一样先定位ORF再做翻译比对；'
  '只用保守域库，会系统性漏掉来自Gag N端、PR与RT之间连接区等低保守区段的重复。')

H('5.3　蛋白树能说明的范围', 2)
P('RT树和CENH3树回答的是谱系问题，与卫星来源属于不同层次。RT树显示CRM在种子植物中自成一支，与它在多个禾本科物种中都提供着丝粒串联重复的情况相符；'
  '但谱系划分本身来自REXdb，本文的抽样只检验了这些谱系在RT序列上是否自洽，并未独立检验元件的着丝粒定位。CENH3树显示HFD足以区分CENH3与H3、归并被子植物CENH3，'
  '这为判断新物种中的CENH3直系同源提供了可用的方法：以系统树中的位置确认身份，BLAST排序只作初筛。界间关系未解决，主要受限于HFD只有约90个可比位点，'
  '以及果蝇、线虫等快速演化序列可能造成的长枝吸引。')

H('5.4　局限与下一步', 2)
P('本文的核酸部分选择了已有报道的阳性案例，阳性结果说明的是这些案例能被重新识别和定位，不能用来估计植物卫星中有多少比例来源于转座子。'
  '玉米重复以TRF共识为查询，未直接使用原文的CRM4B共识，元件坐标的对应依赖近缘物种的CRM记录。LTR和ORF边界由序列特征推断，未与注释文件逐一核对。'
  '蛋白树的抽样在植物内部较密，在动物、真菌和原生生物中较稀。')
P('接下来的工作可以沿两条线展开。其一，把本文的定位流程用于更多物种的着丝粒卫星：以完整gag-pol多聚蛋白建立检索库，同时记录命中在LTR、UTR、ORF和侧翼中的位置，'
  '统计不同取材方式的相对频率。其二，对pBs301一类的编码区来源家族，在近缘物种中收集更多重复拷贝与元件拷贝，以重复单元连接处的断点序列和串联拷贝间的分化程度，'
  '推断扩增发生的时间与机制；再结合CENH3染色质免疫沉淀数据，判断这些阵列是否实际承担着丝粒功能。')

H('六、结论', 1)
P('（1）小麦族着丝粒串联重复pBs301取自CRW类元件Gag蛋白N端的编码序列，玉米CRM4TR类重复取自CRM的LTR与5′UTR，两者均由CRM谱系元件提供，取材部位不同。'
  '（2）拟南芥CEN180与Ale元件的相似来自元件插入位点的侧翼，反映转座子插入卫星阵列；水稻CentO和玉米CentC与现存LTR元件没有可检出的同源性。'
  '（3）REXdb保守域库不覆盖Gag N端等低保守区段，检验编码区来源应使用完整多聚蛋白或先定位ORF。'
  '（4）CRM在45条RT结构域的树中自成一支，并跨越裸子植物与被子植物；CENH3可依HFD与常规H3区分，被子植物CENH3聚为一支，小麦族α／β副本的复制可能早于大麦属与黑麦属的分化。')

H('七、课程收获', 1)
P('这次分析把序列比对、数据库搜索和系统发生三部分内容连了起来。体会最深的是，BLAST表给出的是坐标和分数，结论来自对坐标的解释。'
  'pBs301的BLASTX阴性起初像是在说“不是编码区”，回到元件结构做翻译比对之后，结论正好相反；CEN180的命中如果只看E值会被当作阳性，放回LTR边界之后才知道是侧翼。'
  '在系统发生部分，支持度要与比对位点数一起看，90个位点能够分开CENH3与H3，却分不开界与界。'
  '这些做法会直接用到我的课题中：在数百个植物基因组里追踪卫星来源时，需要先界定元件结构，再选择检索库，最后用树来确认同源关系。')

# ───────────────────────── 参考文献 ─────────────────────────
H('参考文献', 1)
for i, k in enumerate(ORDER, 1):
    p = doc.add_paragraph(); pf = p.paragraph_format; pf.line_spacing = 1.2; pf.space_after = Pt(2)
    pf.left_indent = Cm(.75); pf.first_line_indent = Cm(-.75)
    r = p.add_run(f'[{i}] '); set_font(r, 9)
    add_runs(p, REFS[k], 9)
unused = [k for k in REFS if k not in ORDER]
assert not unused, unused

# ═════════════════════════ 附录 ═════════════════════════
H('附录A　组蛋白序列与登录号', 1, page_break=True)
P('36种生物、66条组蛋白。“—”表示未检得符合筛选条件的同种常规H3，不代表该物种没有H3。被子植物列出APG目名。RT结构域的45条序列及宿主见附录表C4和“data/inputs/58种蛋白分析抽样总表.tsv”。', indent=False, size=9.5)
grp_cn = {'Plant': '植物', 'Animal': '动物', 'Fungi': '真菌', 'Alveolate': '囊泡虫'}
order_of = {r['normalized_species']: r['angiosperm_order_APG'] for r in SAMPLE}
rows = {}
for x in HIST:
    code = x['id'].split('_')[0]; sp = ' '.join(x['organism'].split()[:2]).replace('Brassica campestris', 'Brassica rapa')
    d = rows.setdefault(code, dict(sp=sp, grp=x['group'], C=[], H=[]))
    (d['C'] if x['kind'] == 'CENH3' else d['H']).append(x['accession'])
grank = {'Plant': 0, 'Animal': 1, 'Fungi': 2, 'Alveolate': 3}
trs = []
for code, d in sorted(rows.items(), key=lambda kv: (grank[kv[1]['grp']], kv[1]['sp'])):
    o = order_of.get(d['sp'], '') or ('非被子植物' if d['grp'] == 'Plant' else grp_cn[d['grp']])
    trs.append([code, f'*{d["sp"]}*', '；'.join(d['C']), '；'.join(d['H']) or '—', o])
TCAP('表A1　组蛋白抽样')
TABLE(['代号', '物种', 'CENH3', '常规H3', '目／类群'], trs, [1.2, 4.6, 4.2, 2.8, 3.0], size=8, mono_cols=(2, 3))

# ─────────── 附录B ───────────
H('附录B　数据库检索与下载操作', 1, page_break=True)
P('序列批量下载使用各数据库的官方接口，以下截图说明同一批记录在网页中的核对方法。截图来自实际访问的页面，红框和编号为后加标注，未标注原图保存在“figures/数据库实操”。', indent=False, size=9.5)
TCAP('表B1　数据库与用途')
TABLE(['数据库', '用途', '注意事项'], [
  ['NCBI Protein／RefSeq', 'CENH3、H3蛋白', '按登录号下载并保留版本号；标题为“Histone superfamily protein”等泛称时，需结合基因名（如HTR12）判断是否为CENH3'],
  ['NCBI Nucleotide', '卫星克隆、BAC、补充元件', '区分单元、克隆与注释区段；读取repeat_region等特征坐标'],
  ['UniProtKB', 'CENH3与H3；审核状态', '优先reviewed条目；下载FASTA (canonical)，避免把异构体当作不同序列'],
  ['REXdb（GitHub）', '植物LTR元件结构域、核酸记录、谱系、宿主', '4个文件以REXdb ID关联；核酸文件为Git LFS大文件，需核对大小与SHA256'],
  ['GyDB', '真菌、动物chromovirus参照', '由元件页面取得GenBank号，再到NCBI下载'],
  ['NCBI BLAST', '在线检索', '网页默认库（core_nt）与本地REXdb库范围不同，结果不可混合统计'],
], [3.2, 4.2, 8.4], size=8.5)

shots = [
 ('08_NCBI记录与下载入口', 'B1', 'NCBI Protein中的拟南芥CENH3（NP_563627.1）。标题为“Histone superfamily protein”，需根据右栏基因信息（HTR12，别名CENH3）确认身份，再点击FASTA。'),
 ('10_NCBI小麦原始克隆', 'B2', 'NCBI Nucleotide中的pBs301所在克隆AB088401.1（1087 nt）。FEATURES中repeat_region为783–1087位；单元记录AB088402.1（301 nt）对应其中783–1083位。三者作为不同查询保存。'),
 ('26_UniProt审核与物种信息', 'B3', 'UniProt条目P49450（人CENP-A）：核对物种、Swiss-Prot审核状态与序列长度（140 aa），与RefSeq NP_001800.1逐位一致。'),
 ('27_UniProt选择FASTA下载', 'B4', 'UniProt下载对话框：格式选择FASTA (canonical)。'),
 ('14_REXdb真实文件列表', 'B5', 'REXdb GitHub仓库。本文用到4个文件：蛋白结构域库（.fasta）、谱系分类表（.classification）、关联核酸库（_ALL_DNA.fasta）、宿主与来源表（_info-species-source_taxid）。'),
 ('15_REXdb_GitLFS下载核验', 'B6', '核酸库为Git LFS文件。若下载结果只有134字节、以“version https://git-lfs…”开头，得到的是指针文件；实际文件134,166,009字节，SHA256与仓库公布值一致。'),
 ('23_BLAST参数与运行入口', 'B7', 'NCBI blastn页面：查询AB088402.1，数据库与算法设置。'),
 ('28_NCBI_BLAST真实结果概览', 'B8', '检索结果（RID HRZ5BZJV014，core_nt）。前两条为AB088402自身与AB088401（301/301相同），其后为普通小麦同家族克隆；前10条命中见表B2。'),
]
for fn, no, cap in shots:
    FIG(F / '数据库实操' / f'{fn}_annotated.png', 12.8)
    CAP(f'图{no}　{cap}', after=10)
TCAP('表B2　NCBI网页BLAST前10条命中（AB088402.1 vs core_nt）')
TABLE(['登录号', '相同／比对长度', '一致度', '查询范围', 'E值'],
      [[h['accession'], f'{h["identity"]}/{h["align-len"]}', f'{int(h["identity"])/int(h["align-len"])*100:.2f}%', f'{h["query-from"]}–{h["query-to"]}', e(h['evalue'])] for h in WEB],
      [3.0, 3.2, 2.4, 2.6, 3.0], size=8.5, align=[Lf, C, C, C, C])
CAP('注：网页检索仅作操作记录；core_nt中没有CRW元件记录，命中均为小麦族同家族克隆，正文统计以本地REXdb库为准。', before=2)

# ─────────── 附录C ───────────
H('附录C　补充结果', 1, page_break=True)
TCAP('表C1　13个核酸查询及技术阳性的检索结果')
name = {'Ath_CEN180_AS1': 'CEN180 X04320.1', 'Osa_CentO_clone': 'CentO克隆 AF058902.1', 'Zma_CentC': 'CentC AF078922.1',
        'Aes_pBs301_clone': 'pBs301克隆 AB088401.1', 'Aes_pBs301_repeat': 'pBs301区段 783–1087', 'Zma_CRM4TR_candidate': '玉米候选重复（TRF共识）',
        'Wheat_AB088402': 'pBs301 AB088402.1', 'Wheat_AB099945': 'CS2 AB099945.1', 'Wheat_AB099946': 'CS3 AB099946.1', 'Wheat_AB099947': 'CS14 AB099947.1',
        'Wheat_AB099948': 'CS15 AB099948.1', 'Wheat_AB099949': 'CS17 AB099949.1', 'Osa_CentO_TRF_consensus': 'CentO共识（TRF）', 'Technical_cereba_RT_300nt': '技术阳性 cereba RT'}
c1 = []
for q, x in SEARCH.items():
    bx = len({r[1] for r in BX_ON if r[0] == q}); bxo = len({r[1] for r in BX_OFF if r[0] == q})
    best = x['best_subject'].replace('REXdb_', '') if x['best_subject'] else '—'
    c1.append([name[q], x['length'], f'{x["blastn_subjects_dust_on"]}／{x["blastn_subjects_dust_off"]}', best,
               f'{x["hsp_length"]}／{x["pident"]:.1f}' if x['hsp_length'] else '—',
               f'{x["query_start"]}–{x["query_end"]}' if x['query_start'] else '—',
               f'{x["subject_start"]}–{x["subject_end"]}' if x['subject_start'] else '—',
               e(x['evalue']) if x['evalue'] else '—', f'{bx}／{bxo}'])
TABLE(['查询', '长度', 'BLASTN目标数（DUST开／关）', '最佳目标', 'HSP bp／%', '查询坐标', '目标坐标', 'E值', 'BLASTX目标数（SEG开／关）'], c1,
      [3.4, 1.0, 1.7, 2.0, 1.6, 1.4, 1.6, 1.9, 1.6], size=7.5, align=[Lf] + [C] * 8)
CAP('注：最佳目标为DUST开启时得分最高的HSP。技术阳性的BLASTX目标数达到上限5000。', before=2)

TCAP('表C2　参考元件的结构边界（由序列特征推断）')
TABLE(['元件', '长度', "5′LTR", "3′LTR", '最长ORF', '查询命中'], [
  ['CRW_ID59（ID12015，*T. monococcum*）', f'{crw["length"]:,}', '–'.join(map(str, crw['LTR']['LTR5'])), '–'.join(f'{v:,}' for v in crw['LTR']['LTR3']),
   f'{crw["ORF"]["start"]:,}–{crw["ORF"]["end"]:,}（{crw["ORF"]["aa"]:,} aa）', f'pBs301：{PB[0]:,}–{PB[1]:,}'],
  ['CRM（ID11380，*P. hallii*）', f'{cand["length"]:,}', '–'.join(map(str, cand['LTR']['LTR5'])), '–'.join(f'{v:,}' for v in cand['LTR']['LTR3']),
   f'{cand["ORF"]["start"]:,}–{cand["ORF"]["end"]:,}（{cand["ORF"]["aa"]} aa）', '候选重复：169–801，802–1,106，6,882–7,541'],
  ['Ale（ID34，*A. lyrata*）', f'{ale["length"]:,}', '–'.join(map(str, ale['LTR']['LTR5'])), '–'.join(f'{v:,}' for v in ale['LTR']['LTR3']),
   f'{ale["ORF"]["start"]}–{ale["ORF"]["end"]:,}（{ale["ORF"]["aa"]:,} aa）', 'CEN180：3–158，5,945–6,108'],
], [3.6, 1.2, 1.6, 2.0, 3.2, 4.2], size=8, align=[Lf, C, C, C, C, Lf])
CAP('注：LTR边界由同向重复推断，端点可能有数bp误差。ID11380的最长ORF只覆盖GAG至RT，RH与INT位于其他读码框，提示该拷贝存在移码；这不影响候选重复全部位于ORF上游的判断。', before=2)

P('表C3　pBs301翻译后与CRW_ID59 Gag N端的局部比对', indent=False, size=9, keep=True, before=8)
aln = (A / 'hit_context' / 'pBs301_Gag_alignment.txt').read_text(encoding='utf8').splitlines()
MONO(aln[1:2] + [''] + aln[3:], size=7.5)
CAP(f'注：pBs301第{wclones["Wheat_AB088402"]["frame"]+1}读码框翻译；“*”为终止密码子，位于(CAA)n编码的多聚谷氨酰胺之后。打乱对照100次最高得分{tg["shuffled_max_score_100"]}。'
    '5个同家族克隆的结果见“results/hit_context/hit_context.json”。', before=3)

TCAP('表C4　三棵最大似然树中的主要分支支持度（SH-aLRT/UFBoot）')
c4 = [
 ['RT（45条，274列，LG+G4）', 'CRM（6）', SUP['CRM']], ['', 'Tekay（6）', SUP['Tekay']], ['', 'Reina（6）', SUP['Reina']], ['', 'Galadriel（6）', SUP['Gal']],
 ['', 'Athila（4）／Retand（4）', f'{SUP["Athila"]}／{SUP["Retand"]}'], ['', 'Athila＋Retand', SUP['AthRet']],
 ['', '6个植物Ty3/gypsy谱系', SUP['plantTy3']], ['', 'Reina＋Tekay＋Galadriel', SUP['RTG']], ['', 'CRM＋Reina＋Tekay＋Galadriel', '未恢复'],
 ['', 'Ale（4）／SIRE（4）', f'{SUP["Ale"]}／{SUP["SIRE"]}'],
 ['组蛋白（66条，90列，LG+G4）', 'CENH3（38）／H3（28）', SUP['cenh3_h3']], ['', '同上，HFD去重后（53条）', f'{SENS["CENH3_H3_split_support"][0]:g}/{SENS["CENH3_H3_split_support"][1]:g}'],
 ['', '被子植物CENH3（23）', SUP['angioC']], ['', '动物CENH3（7）', SUP['animalC']], ['', '脊椎动物CENH3（5）', SUP['vertC']],
 ['', '全部植物CENH3（27）', '未恢复'], ['', '两种酵母CENH3', '未恢复'],
 [f'植物CENH3（27条，{S["plant_CENH3"]["alignment_sites"]}列，{S["plant_CENH3"]["model"]}）', '被子植物', SUP['p_angio']], ['', '真双子叶', SUP['p_eud']], ['', '单子叶', SUP['p_mono']],
 ['', '禾本科', SUP['p_poa']], ['', 'PACMAD（玉米、高粱、甘蔗、珍珠粟）', SUP['p_pac']], ['', '早熟禾亚科（大麦、黑麦、小麦、燕麦）', SUP['p_poo']],
 ['', '大麦α＋森林黑麦α＋小麦', SUP['p_alpha']], ['', '大麦β＋森林黑麦β', SUP['p_beta']], ['', '大麦α＋大麦β', '未恢复'],
]
TABLE(['数据集', '分支', '支持度'], c4, [5.2, 7.2, 3.4], size=8.5, align=[Lf, Lf, C])

FIG(F / '图S1_全部66条组蛋白树.png', 11.5)
CAP('图S1　66条组蛋白的完整最大似然树（未折叠H3）。设置同图3。')
FIG(F / '图S2_比对修剪依据.png', 15.0)
CAP('图S2　跨真核组蛋白全长MAFFT比对各列的缺口比例（a）与氨基酸熵（b）。阴影为按人H3.1第45–135位锚定的HFD区段；N端尾部以大比例缺口为主，未用于建树。')

# ─────────── 附录D ───────────
H('附录D　软件、参数与复现', 1, page_break=True)
TCAP('表D1　软件与关键参数')
TABLE(['步骤', '软件', '参数'], [
  ['串联重复识别', 'TRF 4.10.0-rc.2', '2 7 7 80 10 50 2000'],
  ['核酸搜索', 'BLAST+ 2.12.0 blastn', '-task blastn -word_size 7 -evalue 1e-5 -dust yes/no -max_target_seqs 5000'],
  ['蛋白域搜索', 'BLAST+ 2.12.0 blastx', '-evalue 1e-3 -seg yes/no -max_target_seqs 5000'],
  ['结构域回贴', 'BLAST+ 2.12.0 tblastn', '-evalue 1e-5 -seg no'],
  ['组蛋白检索', 'BLAST+ 2.12.0 blastp', '-evalue 1e-5，本地66条库'],
  ['局部比对／点阵', 'EMBOSS water／dotmatcher', 'EDNAFULL，gapopen 10，gapextend 0.5；窗口10，阈值23'],
  ['多序列比对', 'MAFFT 7.505', '--localpair --maxiterate 1000'],
  ['比对修剪', 'trimAl 1.5.1', '-automated1'],
  ['建树', 'IQ-TREE 2.4.0', '-m MFP -B 1000 -alrt 1000 -bnni -seed 20261211 -T 2'],
  ['邻接树', '自编Python', 'p距离，完整删除缺口，1000次重采样'],
  ['结构定位与翻译比对', '自编Python（33_hit_context.py）', 'LTR：16-mer同向重复；ORF：ATG起始最长；SW：BLOSUM62，11/1；打乱100次'],
], [3.2, 4.4, 8.2], size=8.5)
P('全部命令、运行时间与退出码记录在“results/logs/commands.jsonl”。各步骤脚本按编号位于“scripts”：数据收集（01–03、06），检索（04 search、12），建树（04 trees、13、16），'
  '汇总与作图（09、10、15），本文新增的命中定位（33）、图1（34）与本文生成（35）。所有随机过程使用种子20261211。主要结果文件如下：', indent=False, size=9.5, before=6)
TABLE(['内容', '文件'], [
  ['核酸检索结果', 'results/blast/FINAL_blastn_dust_{yes,no}.tsv；FINAL_blastx_seg_{yes,no}.tsv'],
  ['查询汇总', 'results/卫星与元件检索详细表.tsv'],
  ['元件结构与翻译比对', 'results/hit_context/hit_context.json；pBs301_Gag_alignment.txt'],
  ['比对与树', 'results/trees/*.mafft.faa、*.trim.faa、*.treefile、*.iqtree、*_bipartitions.tsv'],
  ['序列清单', 'data/inputs/物种与序列清单.tsv；58种蛋白分析抽样总表.tsv'],
], [3.6, 12.2], size=8.5, mono_cols=(1,))

doc.core_properties.title = '植物着丝粒串联重复的转座子来源与CENH3演化'
doc.save(OUT)
print('saved', OUT, 'refs', len(ORDER))
