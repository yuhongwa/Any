"""Coordinate-level nucleotide evidence; DNA homology is not a coding-origin test."""
import os
from pathlib import Path
import sys,json,csv,collections
import numpy as np
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.lines import Line2D
sys.stdout.reconfigure(encoding='utf8')
sys.path.insert(0,str(Path(os.environ.get("ABC_WORKSPACE", str(Path(__file__).resolve().parents[1])))/'tools'/'figure_QA'))
from figure_qc import require_matplotlib_panel_alignment
R=Path(os.environ.get("ABC_WORKSPACE", str(Path(__file__).resolve().parents[1])));D=R/'data/inputs';A=R/'results';O=R/'figures'
plt.rcParams.update({'font.family':'sans-serif','font.sans-serif':['Arial','DejaVu Sans'],'font.size':8,'axes.labelsize':8,'xtick.labelsize':7,'ytick.labelsize':7,'legend.fontsize':7,'pdf.fonttype':42,'ps.fonttype':42,'svg.fonttype':'none','savefig.dpi':300,'axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':.7})
def fa(p):
    out={};k=''
    for l in p.read_text(encoding='utf8').splitlines():
        if l.startswith('>'):k=l[1:].split()[0];out[k]=''
        elif k:out[k]+=l.strip().upper()
    return out
def rows(p):return [l.split('\t') for l in p.read_text(encoding='utf8').splitlines()]
queries=json.loads((D/'satellite_manifest.json').read_text(encoding='utf8'));seq={q['id']:q['sequence'] for q in queries};by={}
for dust in ['yes','no']:
    for a in rows(A/'blast'/('FINAL_blastn_dust_'+dust+'.tsv')):by.setdefault(('blastn',dust,a[0]),[]).append(a)
for seg in ['yes','no']:
    for a in rows(A/'blast'/('FINAL_blastx_seg_'+seg+'.tsv')):by.setdefault(('blastx',seg,a[0]),[]).append(a)
summary=[]
for q in queries:
    a=by.get(('blastn','yes',q['id']),[]);x=max(a,key=lambda r:float(r[11])) if a else None
    summary.append(dict(query=q['id'],length=len(q['sequence']),kind=q.get('kind',''),blastn_subjects_dust_on=len({r[1] for r in a}),blastn_subjects_dust_off=len({r[1] for r in by.get(('blastn','no',q['id']),[])}),best_subject=x[1] if x else '',pident=float(x[2]) if x else None,hsp_length=int(x[3]) if x else None,query_start=int(x[6]) if x else None,query_end=int(x[7]) if x else None,subject_start=int(x[8]) if x else None,subject_end=int(x[9]) if x else None,evalue=x[10] if x else '',query_coverage=(abs(int(x[7])-int(x[6]))+1)/len(q['sequence']) if x else None,blastx_subjects_seg_on=len({r[1] for r in by.get(('blastx','yes',q['id']),[])})))
(A/'satellite_search_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf8')
with (A/'卫星与元件检索详细表.tsv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(summary[0]),delimiter='\t');w.writeheader();w.writerows(summary)
domains=json.loads((A/'domain_mapping'/'mapped_domains.json').read_text());ref=fa(A/'domain_mapping'/'reference_DNA.fna')
fig=plt.figure(figsize=(7.2,5.6));gs=fig.add_gridspec(2,2,height_ratios=[1,1],hspace=.63,wspace=.34,left=.11,right=.98,bottom=.11,top=.95);ax=fig.add_subplot(gs[0,:]);bx=fig.add_subplot(gs[1,0]);cx=fig.add_subplot(gs[1,1])
settings=[('Wheat_AB088402','REXdb_ID12015','CRW_ID59 | Triticum monococcum',3),('Zma_CRM4TR_candidate','REXdb_ID11380','CRM | Panicum hallii',2),('Ath_CEN180_AS1','REXdb_ID34','Ale | Arabidopsis lyrata',1)]
for q,target,title,y in settings:
    ax.plot([0,len(ref[target])/1000],[y,y],color='#A3A7AB',lw=.8,zorder=1)
    for g in domains:
        if g['record']!=target or g['qcoverage']<.7:continue
        a,b=sorted([g['start'],g['end']]);ax.add_patch(Rectangle((a/1000,y-.09),(b-a+1)/1000,.18,color='#78969B',lw=0,zorder=2));s=g['domain'].split('-')[1];s='PR' if s=='PROT' else 'CR' if s=='CHDCR' else s
        if not (g['start']<100):ax.text((a+b)/2000,y+.16,s,ha='center',fontsize=6.7)
    for h in by.get(('blastn','yes',q),[]):
        if h[1]!=target:continue
        a,b=sorted([int(h[8]),int(h[9])]);ax.add_patch(Rectangle((a/1000,y-.095),(b-a+1)/1000,.19,color='#B45440',lw=0,zorder=3))
    ax.text(0,y+.43,title,ha='left',fontsize=7.3)
ax.set_xlim(-.12,8.05);ax.set_ylim(.6,3.75);ax.set_yticks([]);ax.set_xlabel('Position within reference DNA record (kb)');ax.spines['left'].set_visible(False)
ax.text(-.018/ax.get_position().width,1.04,'a',fontweight='bold',transform=ax.transAxes)
fig.legend(handles=[Line2D([],[],lw=5,color='#78969B',label='Mapped protein domain'),Line2D([],[],lw=5,color='#B45440',label='Satellite BLASTN HSP')],frameon=False,ncol=2,loc='upper right',bbox_to_anchor=(.99,.995),handlelength=1)
def exactmatches(a,b,k=10):
    ix=collections.defaultdict(list)
    for j in range(len(b)-k+1):ix[b[j:j+k]].append(j)
    pts=[(i,j) for i in range(len(a)-k+1) for j in ix.get(a[i:i+k],[])];return np.asarray(pts,dtype=int)
pts=exactmatches(seq['Wheat_AB088402'],ref['REXdb_ID12015'][2199:2650]);bx.scatter(pts[:,0]+1,pts[:,1]+2200,s=.8,c='#4C78A8',marker='.',rasterized=False);bx.set_xlim(1,301);bx.set_ylim(2200,2650);bx.set_xlabel('pBs301 repeat position (nt)');bx.set_ylabel('CRW_ID59 position (nt)');bx.text(-.018/bx.get_position().width,1.07,'b',fontweight='bold',transform=bx.transAxes)
arr=next(iter(fa(D/'array_5kb.fna').values()));pts=exactmatches(arr,arr);cx.scatter((pts[:,0]+1)/1000,(pts[:,1]+1)/1000,s=.45,c='#3D6664',marker='.',rasterized=False);cx.set_xlim(0,5);cx.set_ylim(0,5);cx.set_xlabel('BAC array slice position (kb)');cx.set_ylabel('BAC array slice position (kb)');cx.text(-.018/cx.get_position().width,1.07,'c',fontweight='bold',transform=cx.transAxes)
fig.canvas.draw();require_matplotlib_panel_alignment(fig,json_out=O/'图1_核酸同源与重复结构.alignment.json')
fig.savefig(O/'图1_核酸同源与重复结构.pdf',facecolor='white');fig.savefig(O/'图1_核酸同源与重复结构.svg',facecolor='white');fig.savefig(O/'图1_核酸同源与重复结构.png',dpi=300,facecolor='white');plt.close(fig)
print('Biological queries',len(summary)-1,'BLASTN positive queries',sum(x['blastn_subjects_dust_on']>0 for x in summary if not x['query'].startswith('Technical')),'BLASTX positive queries',sum(x['blastx_subjects_seg_on']>0 for x in summary if not x['query'].startswith('Technical')))
