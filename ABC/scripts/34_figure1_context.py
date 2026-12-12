"""图1（修订）：把核酸命中放回元件结构。
a 三条参考元件：LTR（同向重复推断）、gag-pol ORF、REXdb 保守域、查询命中
b pBs301 vs CRW_ID59 10-mer 点阵
c pBs301 翻译后与 CRW Gag N 端的逐位比较（相同残基计数，滑窗）
d BAC AC213669.6 原生 5 kb 片段自身点阵
数据：results/hit_context/hit_context.json、domain_mapping、blast/FINAL_*；纯 matplotlib。
"""
import os
from pathlib import Path
import json, collections, sys
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Patch
sys.stdout.reconfigure(encoding='utf8')
R = Path(os.environ.get("ABC_WORKSPACE", str(Path(__file__).resolve().parents[1]))); D = R / 'data/inputs'; A = R / 'results'; O = R / 'figures'
plt.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['Arial', 'Liberation Sans', 'DejaVu Sans'],
                     'font.size': 7.5, 'axes.labelsize': 7.5, 'xtick.labelsize': 6.8, 'ytick.labelsize': 6.8,
                     'pdf.fonttype': 42, 'svg.fonttype': 'none', 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.linewidth': .7})

def fa(p):
    d, k = {}, None
    for l in p.read_text(encoding='utf8').splitlines():
        if l.startswith('>'): k = l[1:].split()[0]; d[k] = []
        elif k: d[k].append(l.strip().upper())
    return {k: ''.join(v) for k, v in d.items()}

HC = json.loads((A / 'hit_context' / 'hit_context.json').read_text(encoding='utf8'))
REF = fa(A / 'domain_mapping' / 'reference_DNA.fna')
Q = {x['id']: x['sequence'].upper() for x in json.loads((D / 'satellite_manifest.json').read_text(encoding='utf8'))}
HITS = [l.split('\t') for l in (A / 'blast' / 'FINAL_blastn_dust_yes.tsv').read_text(encoding='utf8').splitlines()]

C_LTR, C_ORF, C_DOM, C_HIT = '#D9D3C7', '#3F6E8C', '#8FA9B5', '#B4472F'
fig = plt.figure(figsize=(7.2, 7.4))
gs = fig.add_gridspec(3, 2, height_ratios=[1.25, 1, 1], hspace=.55, wspace=.32, left=.09, right=.98, bottom=.06, top=.965)
ax = fig.add_subplot(gs[0, :])

rows = [('REXdb_ID12015', 'Wheat_AB088402', 'CRW_ID59 (CRM)  |  Triticum monococcum  ←  wheat pBs301', 3),
        ('REXdb_ID11380', 'Zma_CRM4TR_candidate', 'CRM  |  Panicum hallii  ←  maize BAC tandem-repeat consensus (1369 nt)', 2),
        ('REXdb_ID34', 'Ath_CEN180_AS1', 'Ale (Ty1/copia)  |  Arabidopsis lyrata  ←  Arabidopsis CEN180', 1)]
for rid, q, title, y in rows:
    info = HC[rid]; L = info['length'] / 1000
    ax.plot([0, L], [y, y], color='#9A9A9A', lw=.8, zorder=1)
    for a, b in (info['LTR']['LTR5'], info['LTR']['LTR3']):
        ax.add_patch(Rectangle((a / 1000, y - .17), (b - a + 1) / 1000, .34, color=C_LTR, lw=0, zorder=1.5))
    o = info['ORF']
    ax.plot([o['start'] / 1000, o['end'] / 1000], [y + .25, y + .25], color=C_ORF, lw=1.1, zorder=2)
    ax.text(o['end'] / 1000 + .05, y + .25, f"ORF {o['aa']} aa", va='center', fontsize=6, color=C_ORF)
    for name, (a, b) in info['domains'].items():
        a, b = sorted([a, b]); s = name.split('-')[1]; s = {'PROT': 'PR', 'CHDCR': 'CHD'}.get(s, s)
        ax.add_patch(Rectangle((a / 1000, y - .09), (b - a + 1) / 1000, .18, color=C_DOM, lw=0, zorder=2))
        ax.text((a + b) / 2000, y + .05 + .0, '', fontsize=1)
        ax.text((a + b) / 2000, y, s, ha='center', va='center', fontsize=5.6, color='white', zorder=3, fontweight='bold')
    for h in HITS:
        if h[0] == q and h[1] == rid:
            a, b = sorted([int(h[8]), int(h[9])])
            ax.add_patch(Rectangle((a / 1000, y - .11), (b - a + 1) / 1000, .22, facecolor='none', edgecolor=C_HIT, lw=1.3, zorder=4))
    ax.text(0, y + .5, title, ha='left', fontsize=7)
ax.set_xlim(-.1, 8.4); ax.set_ylim(.45, 3.8); ax.set_yticks([]); ax.spines['left'].set_visible(False)
ax.set_xlabel('Position in REXdb nucleotide record (kb)')
ax.legend(handles=[Patch(color=C_LTR, label='LTR (direct repeat)'), Patch(color=C_DOM, label='REXdb conserved domain'),
                   plt.Line2D([], [], color=C_ORF, lw=1.2, label='Longest gag-pol ORF'),
                   Patch(facecolor='none', edgecolor=C_HIT, lw=1.3, label='BLASTN HSP of query')],
          ncol=4, frameon=False, loc='upper left', bbox_to_anchor=(0, 1.07), fontsize=6.5, handlelength=1.4)
ax.text(-.06, 1.06, 'a', transform=ax.transAxes, fontweight='bold', fontsize=9)

def kmer_pts(a, b, k=10):
    ix = collections.defaultdict(list)
    for j in range(len(b) - k + 1): ix[b[j:j + k]].append(j)
    return np.array([(i, j) for i in range(len(a) - k + 1) for j in ix.get(a[i:i + k], [])], dtype=int)

bx = fig.add_subplot(gs[1, 0])
p = kmer_pts(Q['Wheat_AB088402'], REF['REXdb_ID12015'][2199:2650])
bx.scatter(p[:, 0] + 1, p[:, 1] + 2200, s=.9, c='#3F6E8C', marker='.')
bx.axvspan(101, 148, color='#EFE6D2', zorder=0); bx.text(124, 2640, '(CAA)n', ha='center', va='top', fontsize=6, color='#7A6A45')
bx.set_xlim(1, 301); bx.set_ylim(2200, 2650)
bx.set_xlabel('pBs301 position (nt)'); bx.set_ylabel('CRW_ID59 position (nt)')
bx.text(-.2, 1.04, 'b', transform=bx.transAxes, fontweight='bold', fontsize=9)

cx = fig.add_subplot(gs[1, 1])
al = (A / 'hit_context' / 'pBs301_Gag_alignment.txt').read_text(encoding='utf8').splitlines()
al = al[3:]
qa = ''.join(l[7:] for l in al if l.startswith('pBs301 '))
ra = ''.join(l[7:] for l in al if l.startswith('CRW    '))
pos, same = [], []
g = HC['pBs301_translated_vs_Gag']['y_start'] - 1
for x, y in zip(qa, ra):
    if y != '-': g += 1
    if y != '-' and x != '-': pos.append(g); same.append(1 if x == y else 0)
pos = np.array(pos); same = np.array(same, float)
w = 9; sm = np.convolve(same, np.ones(w) / w, mode='same')
cx.bar(pos, same, width=1, color='#C9D6DC', lw=0)
cx.plot(pos, sm, color='#3F6E8C', lw=1.1)
gstart = HC['CRW_gag_domain_start_aa']
cx.axvline(gstart, color=C_HIT, lw=.8, ls='--'); cx.text(gstart - 2, 1.08, 'REXdb GAG\ndomain starts', ha='right', va='top', fontsize=6, color=C_HIT)
cx.set_xlim(35, 195); cx.set_ylim(0, 1.12)
cx.set_xlabel('Position in CRW_ID59 Gag (aa)'); cx.set_ylabel('Identical residue (9-aa mean)')
t = HC['pBs301_translated_vs_Gag']
cx.text(.665, .06, f"{t['identical']}/{t['length']} identical\nSW score {t['score']}\nshuffled max {t['shuffled_max_score_100']}",
        transform=cx.transAxes, ha='left', fontsize=6)
cx.text(-.2, 1.04, 'c', transform=cx.transAxes, fontweight='bold', fontsize=9)

dx = fig.add_subplot(gs[2, 0])
seg = HC['CRM4TR_candidate_on_ID11380']
parts = [(1, 308, "CRM 5' UTR\n(802–1106)", '#8FA9B5', .82), (309, 557, 'no hit', '#EEEEEE', .82), (558, 691, 'maize CRM4\nUTR', '#C9B38A', .33), (691, 1369, 'CRM LTR\n(169–801 / 6882–7541)', C_LTR, .82)]
for a, b, lab, col, ty in parts:
    dx.add_patch(Rectangle((a, .4), b - a + 1, .3, color=col, lw=0))
    dx.text((a + b) / 2, ty, lab, ha='center', va='bottom' if ty > .5 else 'top', fontsize=6, linespacing=1.1)
dx.set_xlim(0, 1380); dx.set_ylim(-.15, 1.2); dx.set_yticks([]); dx.spines['left'].set_visible(False)
dx.set_xlabel('Maize tandem-repeat consensus (nt)')
dx.text(-.2, 1.04, 'd', transform=dx.transAxes, fontweight='bold', fontsize=9)

ex = fig.add_subplot(gs[2, 1])
arr = next(iter(fa(D / 'array_5kb.fna').values())); p = kmer_pts(arr, arr)
ex.scatter((p[:, 0] + 1) / 1000, (p[:, 1] + 1) / 1000, s=.35, c='#3D6664', marker='.')
ex.set_xlim(0, 5); ex.set_ylim(0, 5); ex.set_aspect('equal')
ex.set_xlabel('AC213669.6 17,246–22,245 (kb)'); ex.set_ylabel('same segment (kb)')
ex.text(-.32, 1.04, 'e', transform=ex.transAxes, fontweight='bold', fontsize=9)

for ext in ('pdf', 'svg'):
    fig.savefig(O / f'图1_重复序列在元件中的位置.{ext}', facecolor='white')
fig.savefig(O / '图1_重复序列在元件中的位置.png', dpi=300, facecolor='white')
print('ok')
