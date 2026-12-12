"""把核酸命中放回元件结构中解释：LTR 边界、gag-pol ORF、翻译后比对、CRM4TR 候选的拼接关系。
只读取 results 已有结果与参考序列，纯 Python，无第三方依赖。
输出：results/hit_context/hit_context.json 与 pBs301_Gag_alignment.txt
"""
import os
from pathlib import Path
import json, sys
sys.stdout.reconfigure(encoding='utf8')
R = Path(os.environ.get("ABC_WORKSPACE", str(Path(__file__).resolve().parents[1])))
A = R / 'results'; D = R / 'data/inputs'
OUT = A / 'hit_context'; OUT.mkdir(exist_ok=True)


def fasta(p):
    d, k = {}, None
    for l in p.read_text(encoding='utf8').splitlines():
        l = l.strip()
        if l.startswith('>'):
            k = l[1:].split()[0]; d[k] = []
        elif k:
            d[k].append(l)
    return {k: ''.join(v).upper() for k, v in d.items()}


REF = fasta(A / 'domain_mapping' / 'reference_DNA.fna')
Q = {x['id']: x['sequence'].upper() for x in json.loads((D / 'satellite_manifest.json').read_text(encoding='utf8'))}
HITS = [l.rstrip('\n').split('\t') for l in (A / 'blast' / 'FINAL_blastn_dust_yes.tsv').read_text(encoding='utf8').splitlines()]
DOM = json.loads((A / 'domain_mapping' / 'mapped_domains.json').read_text())

# ---------- 1. LTR 边界：5' 端 1.5 kb 与 3' 端 1.5 kb 之间最长的同向对角线 ----------
def ltr_pair(s, win=1500, k=16):
    idx = {}
    for i in range(win):
        idx.setdefault(s[i:i + k], []).append(i)
    diag = {}
    for j in range(len(s) - win, len(s) - k):
        for i in idx.get(s[j:j + k], []):
            diag.setdefault(j - i, []).append(i)
    off, pts = max(diag.items(), key=lambda x: len(x[1]))
    # 合并偏移相差 ≤5 nt 的对角线（LTR 内小插缺会把对角线切成几段）
    near = [(d, p) for d, p in diag.items() if abs(d - off) <= 5 and len(p) >= 20]
    a = min(min(p) for _, p in near) + 1
    b = max(max(p) for _, p in near) + k
    return dict(offset=off, LTR5=[a, b], LTR3=[a + off, b + off], anchors=sum(len(p) for _, p in near))

# ---------- 2. 正链最长 ORF（终止子到终止子） ----------
STOP = {'TAA', 'TAG', 'TGA'}
B = 'TCAG'; AA = 'FFLLSSSSYY**CC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSSRRVVVVAAAADDEEGGGG'
CODE = {x + y + z: AA[16 * B.index(x) + 4 * B.index(y) + B.index(z)] for x in B for y in B for z in B}
def tr(s): return ''.join(CODE.get(s[i:i + 3], 'X') for i in range(0, len(s) - 2, 3))
def longest_orf(s):
    best = None
    for f in range(3):
        prev = f
        for i in range(f, len(s) - 2, 3):
            if s[i:i + 3] in STOP:
                atg = next((j for j in range(prev, i, 3) if s[j:j + 3] == 'ATG'), None)
                if atg is not None and (best is None or i - atg > best[1] - best[0]):
                    best = (atg, i + 3, f)
                prev = i + 3
    a, b, f = best
    return dict(start=a + 1, end=b, frame=f, aa=(b - a) // 3 - 1)

# ---------- 3. 蛋白局部比对（Smith-Waterman, BLOSUM62, gap 11/1） ----------
_B62 = """A 4 -1 -2 -2 0 -1 -1 0 -2 -1 -1 -1 -1 -2 -1 1 0 -3 -2 0
R -1 5 0 -2 -3 1 0 -2 0 -3 -2 2 -1 -3 -2 -1 -1 -3 -2 -3
N -2 0 6 1 -3 0 0 0 1 -3 -3 0 -2 -3 -2 1 0 -4 -2 -3
D -2 -2 1 6 -3 0 2 -1 -1 -3 -4 -1 -3 -3 -1 0 -1 -4 -3 -3
C 0 -3 -3 -3 9 -3 -4 -3 -3 -1 -1 -3 -1 -2 -3 -1 -1 -2 -2 -1
Q -1 1 0 0 -3 5 2 -2 0 -3 -2 1 0 -3 -1 0 -1 -2 -1 -2
E -1 0 0 2 -4 2 5 -2 0 -3 -3 1 -2 -3 -1 0 -1 -3 -2 -2
G 0 -2 0 -1 -3 -2 -2 6 -2 -4 -4 -2 -3 -3 -2 0 -2 -2 -3 -3
H -2 0 1 -1 -3 0 0 -2 8 -3 -3 -1 -2 -1 -2 -1 -2 -2 2 -3
I -1 -3 -3 -3 -1 -3 -3 -4 -3 4 2 -3 1 0 -3 -2 -1 -3 -1 3
L -1 -2 -3 -4 -1 -2 -3 -4 -3 2 4 -2 2 0 -3 -2 -1 -2 -1 1
K -1 2 0 -1 -3 1 1 -2 -1 -3 -2 5 -1 -3 -1 0 -1 -3 -2 -2
M -1 -1 -2 -3 -1 0 -2 -3 -2 1 2 -1 5 0 -2 -1 -1 -1 -1 1
F -2 -3 -3 -3 -2 -3 -3 -3 -1 0 0 -3 0 6 -4 -2 -2 1 3 -1
P -1 -2 -2 -1 -3 -1 -1 -2 -2 -3 -3 -1 -2 -4 7 -1 -1 -4 -3 -2
S 1 -1 1 0 -1 0 0 0 -1 -2 -2 0 -1 -2 -1 4 1 -3 -2 -2
T 0 -1 0 -1 -1 -1 -1 -2 -2 -1 -1 -1 -1 -2 -1 1 5 -2 -2 0
W -3 -3 -4 -4 -2 -2 -3 -2 -2 -3 -2 -3 -1 1 -4 -3 -2 11 2 -3
Y -2 -2 -2 -3 -2 -1 -2 -3 2 -1 -1 -2 -1 3 -3 -2 -2 2 7 -1
V 0 -3 -3 -3 -1 -2 -2 -3 -3 3 1 -2 1 -1 -2 -2 0 -3 -1 4"""
AAS = [r.split()[0] for r in _B62.splitlines()]
B62 = {(a, b): int(v) for r in _B62.splitlines() for a, b, v in [(r.split()[0], AAS[j], r.split()[1 + j]) for j in range(20)]}
def sc(a, b):
    if a == '*' or b == '*': return -4
    return B62.get((a, b), -1)
def sw(x, y, go=11, ge=1):
    n, m = len(x), len(y); NEG = -10 ** 9
    H = [[0] * (m + 1) for _ in range(n + 1)]; E = [[NEG] * (m + 1) for _ in range(n + 1)]; F = [[NEG] * (m + 1) for _ in range(n + 1)]
    T = [[0] * (m + 1) for _ in range(n + 1)]; best = (0, 0, 0)
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            E[i][j] = max(E[i][j - 1] - ge, H[i][j - 1] - go)
            F[i][j] = max(F[i - 1][j] - ge, H[i - 1][j] - go)
            d = H[i - 1][j - 1] + sc(x[i - 1], y[j - 1])
            h = max(0, d, E[i][j], F[i][j]); H[i][j] = h
            T[i][j] = 0 if h == 0 else 1 if h == d else 2 if h == E[i][j] else 3
            if h > best[0]: best = (h, i, j)
    s, i, j = best; ax, ay = [], []
    while i > 0 and j > 0 and H[i][j] > 0:
        t = T[i][j]
        if t == 1: ax.append(x[i - 1]); ay.append(y[j - 1]); i -= 1; j -= 1
        elif t == 2: ax.append('-'); ay.append(y[j - 1]); j -= 1
        else: ax.append(x[i - 1]); ay.append('-'); i -= 1
    ax, ay = ''.join(reversed(ax)), ''.join(reversed(ay))
    ident = sum(a == b and a != '-' for a, b in zip(ax, ay))
    return dict(score=s, x_start=i + 1, y_start=j + 1, aln_x=ax, aln_y=ay, length=len(ax), identical=ident)

res = {}
for rid in REF:
    s = REF[rid]
    res[rid] = dict(length=len(s), LTR=ltr_pair(s), ORF=longest_orf(s),
                    domains={g['domain']: [g['start'], g['end']] for g in DOM if g['record'] == rid and g['qcoverage'] >= .7})

# pBs301 / 6 个小麦族克隆：命中在 CRW 上的位置
crw = REF['REXdb_ID12015']; orf = res['REXdb_ID12015']['ORF']
wheat = [h for h in HITS if h[1] == 'REXdb_ID12015' and (h[0].startswith('Wheat_') or h[0].startswith('Aes_'))]
res['wheat_hits_on_CRW'] = sorted({(h[0], int(h[8]), int(h[9]), float(h[2]), int(h[3]), h[10]) for h in wheat})
gag = res['REXdb_ID12015']['domains'].get('Ty3-GAG')
a, b = 2284, 2548
res['pBs301_position'] = dict(hit=[a, b], ORF=[orf['start'], orf['end']], inside_ORF=orf['start'] <= a and b <= orf['end'],
                              codon_offset_from_ATG=(a - orf['start']) // 3 + 1, REXdb_GAG_domain=gag,
                              nt_upstream_of_GAG_domain=gag[0] - b - 1 if gag else None,
                              frame_matches_ORF=((a - orf['start']) % 3))
# 翻译后比对：pBs301 三个读码框 vs CRW gag-pol 多聚蛋白 N 端 300 aa
poly = tr(crw[orf['start'] - 1:orf['end']])
pb = Q['Wheat_AB088402']
best = max((dict(frame=f, **sw(tr(pb[f:]), poly[:300])) for f in range(3)), key=lambda r: r['score'])
best['stops_in_query_segment'] = best['aln_x'].count('*')
res['pBs301_translated_vs_Gag'] = {k: v for k, v in best.items() if not k.startswith('aln')}
# 对照：打乱 pBs301 后的最好得分（100 次，固定种子）
import random
rnd = random.Random(20261211); null = []
for _ in range(100):
    s = list(pb); rnd.shuffle(s); s = ''.join(s)
    null.append(max(sw(tr(s[f:]), poly[:300])['score'] for f in range(3)))
res['pBs301_translated_vs_Gag']['shuffled_max_score_100'] = max(null)
res['pBs301_translated_vs_Gag']['shuffled_mean_score_100'] = round(sum(null) / len(null), 1)
with (OUT / 'pBs301_Gag_alignment.txt').open('w', encoding='utf8') as f:
    f.write(f"pBs301 (AB088402.1) frame {best['frame']} translated vs CRW_ID59 gag-pol polyprotein (ORF {orf['start']}-{orf['end']})\n")
    f.write(f"SW BLOSUM62 gap 11/1; score {best['score']}; identical {best['identical']}/{best['length']}; query aa start {best['x_start']}, Gag aa start {best['y_start']}\n\n")
    for i in range(0, len(best['aln_x']), 60):
        x, y = best['aln_x'][i:i + 60], best['aln_y'][i:i + 60]
        f.write('pBs301 ' + x + '\n       ' + ''.join('|' if p == q and p != '-' else ' ' for p, q in zip(x, y)) + '\nCRW    ' + y + '\n\n')

# 其余 5 个小麦族克隆同样做翻译比对
res['wheat_clones_translated_vs_Gag'] = {}
for qid in ['Wheat_AB088402', 'Wheat_AB099945', 'Wheat_AB099946', 'Wheat_AB099947', 'Wheat_AB099948', 'Wheat_AB099949']:
    s = Q[qid]
    r = max((dict(frame=f, **sw(tr(s[f:]), poly[:300])) for f in range(3)), key=lambda r: r['score'])
    res['wheat_clones_translated_vs_Gag'][qid] = dict(length_nt=len(s), frame=r['frame'], score=r['score'], identical=r['identical'],
                                                     aln_len=r['length'], gag_aa_start=r['y_start'],
                                                     gag_aa_end=r['y_start'] + len(r['aln_y'].replace('-', '')) - 1,
                                                     stops=r['aln_x'].count('*'))
# Gag N 端在 REXdb GAG 保守域之前有多少氨基酸
res['CRW_gag_domain_start_aa'] = (gag[0] - orf['start']) // 3 + 1

# CRM4TR 候选：查询上的分段与元件坐标
c = sorted([(int(h[6]), int(h[7]), int(h[8]), int(h[9]), float(h[2]), h[10]) for h in HITS if h[0] == 'Zma_CRM4TR_candidate' and h[1] == 'REXdb_ID11380'])
res['CRM4TR_candidate_on_ID11380'] = c
cov = set()
for h in HITS:
    if h[0] == 'Zma_CRM4TR_candidate': cov.update(range(int(h[6]), int(h[7]) + 1))
res['CRM4TR_candidate_unmatched_positions'] = [i for i in range(1, 1370) if i not in cov]
u = res['CRM4TR_candidate_unmatched_positions']
res['CRM4TR_candidate_unmatched_span'] = [u[0], u[-1], len(u)] if u else None

# CEN180：命中相对 Ale 元件 LTR 的位置
ale = res['REXdb_ID34']['LTR']
res['CEN180_on_Ale'] = dict(hits=sorted({(int(h[8]), int(h[9])) for h in HITS if h[0] == 'Ath_CEN180_AS1' and h[1] == 'REXdb_ID34'}),
                           LTR5=ale['LTR5'], LTR3=ale['LTR3'])

(OUT / 'hit_context.json').write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf8')
print(json.dumps({k: v for k, v in res.items() if k != 'CRM4TR_candidate_unmatched_positions'}, ensure_ascii=False, indent=1))
