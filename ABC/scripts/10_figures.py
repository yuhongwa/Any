"""Publication-style figures from measured sequence analyses only.
PDF/SVG editable, PNG 300 dpi. No simulated measurements.
"""
import os
from pathlib import Path
import sys,json,collections,copy,csv
import numpy as np
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.lines import Line2D
R=Path(os.environ.get("ABC_WORKSPACE", str(Path(__file__).resolve().parents[1])));D=R/'data/inputs';A=R/'results';O=R/'figures';O.mkdir(exist_ok=True)
sys.stdout.reconfigure(encoding='utf8')
from figure_qc import require_matplotlib_panel_alignment
if Path(r'C:\Windows\Fonts\msyh.ttc').exists():font_manager.fontManager.addfont(r'C:\Windows\Fonts\msyh.ttc')
plt.rcParams.update({'font.family':'sans-serif','font.sans-serif':['Arial','Microsoft YaHei','DejaVu Sans'],'font.size':8,'axes.labelsize':8,'xtick.labelsize':7,'ytick.labelsize':7,'legend.fontsize':7,'pdf.fonttype':42,'ps.fonttype':42,'svg.fonttype':'none','axes.spines.top':False,'axes.spines.right':False,'savefig.dpi':300,'axes.linewidth':.7})
tree=json.loads((A/'tree_plot_data.json').read_text(encoding='utf8'));hm={x['id']:x for x in json.loads((D/'histone_manifest.json').read_text(encoding='utf8'))};rtm={x['id']:x for x in json.loads((D/'plant_RT_manifest.json').read_text(encoding='utf8'))};cross={x['id']:x for x in json.loads((D/'cross_RT_manifest.json').read_text(encoding='utf8'))}
col={'Plant':'#23836F','Animal':'#4C78A8','Fungi':'#BC7C28','Alveolate':'#9971AF','H3':'#888888','CRM':'#23836F','Tekay':'#4C78A8','Reina':'#BC7C28','Galadriel':'#9971AF','Athila':'#6F747A','Retand':'#6F747A','Ale':'#9CA9BC','SIRE':'#9CA9BC','Reference':'#AD5846'}
def save(fig,name,multi=False):
    fig.canvas.draw()
    if multi:require_matplotlib_panel_alignment(fig,json_out=O/(name+'.alignment.json'))
    fig.savefig(O/(name+'.pdf'),facecolor='white')
    fig.savefig(O/(name+'.svg'),facecolor='white')
    fig.savefig(O/(name+'.png'),dpi=300,facecolor='white')
    plt.close(fig)
def leaves(c):
    if not c['children']:return [c['name']]
    return sum((leaves(x) for x in c['children']),[])
def label(n,mode):
    if n=='H3_controls_collapsed':return 'Non-centromeric H3 controls (n = 28)'
    if mode=='RT':
        if n in rtm:return rtm[n]['clade']+' | '+rtm[n]['Species']+' ('+n.split('_')[-1]+')'
        if n in cross:return cross[n]['organism']+' ('+n.split('_')[0]+')'
    x=hm[n];name=x['organism'].replace(' Japonica Group','').replace(' subsp. vulgare','').replace(' S288C','').replace(' 3D7','').replace(' SB210','').replace(' var. zebrina','')
    suffix='H3' if x['kind']=='H3' else ('CENH3α' if n.endswith('CENH3a') and not n.startswith('Cre') else 'CENH3β' if n.endswith('CENH3b') else 'CENH3.1' if n.startswith('Cre') else 'CENH3')
    return name+' '+suffix
def color(n,mode):
    if n=='H3_controls_collapsed':return col['H3']
    if mode=='RT':return col[rtm[n]['clade']] if n in rtm else col['Reference']
    return col['H3'] if hm[n]['kind']=='H3' else col[hm[n]['group']]
def plot_tree(ax,node,mode,font=7.0):
    tips=leaves(node);ys={n:len(tips)-i for i,n in enumerate(tips)};coords={};maxx=0
    def layout(c,x):
        nonlocal maxx
        x+=c['length'];maxx=max(maxx,x)
        y=ys[c['name']] if not c['children'] else np.mean([layout(k,x)[1] for k in c['children']])
        coords[id(c)]=(x,y);return x,y
    layout(node,0);xtext=maxx*.025
    def draw(c,parentx=None):
        x,y=coords[id(c)]
        if parentx is not None:ax.plot([parentx,x],[y,y],color='#565D62',lw=.65,zorder=1)
        if c['children']:
            children=[coords[id(k)][1] for k in c['children']];ax.plot([x,x],[min(children),max(children)],color='#565D62',lw=.65,zorder=1)
            s=c.get('support')
            if s and s[0]>=80 and s[1]>=95:ax.scatter([x],[y],s=8,c='#222222',zorder=3)
            for k in c['children']:draw(k,x)
        else:
            ax.annotate(label(c['name'],mode),xy=(x,y),xytext=(6,0),textcoords='offset points',va='center',ha='left',fontsize=font,color=color(c['name'],mode))
    draw(node);ax.set_ylim(0,len(tips)+1);ax.set_xlim(-maxx*.02,maxx*1.08);ax.axis('off')
    # Scale bar in substitutions/site, outside the tip rows.
    scale=.2 if maxx>.8 else .1
    scalex=maxx*.1
    ax.plot([scalex,scalex+scale],[-.1,-.1],color='#444',lw=1,clip_on=False)
    ax.text(scalex+scale/2,-.8,str(scale)+' substitutions/site',ha='center',va='top',fontsize=7)
    return tips
def trees():
    fig,ax=plt.subplots(figsize=(7.2,8.6));fig.subplots_adjust(left=.035,right=.55,bottom=.095,top=.955)
    plot_tree(ax,copy.deepcopy(tree['RT']),'RT',6.9)
    handles=[Line2D([],[],marker='s',ls='',ms=5,color=col[k],label=k) for k in ['CRM','Tekay','Reina','Galadriel']]+[Line2D([],[],marker='s',ls='',ms=5,color=col['Athila'],label='Athila / Retand'),Line2D([],[],marker='s',ls='',ms=5,color=col['Ale'],label='Ty1/copia'),Line2D([],[],marker='s',ls='',ms=5,color=col['Reference'],label='Fungal / fish reference')]
    fig.legend(handles=handles,loc='lower center',ncol=4,frameon=False,bbox_to_anchor=(.5,.005),columnspacing=1)
    save(fig,'图2_RT最大似然树')
    # Full topology saved as a separate supplementary figure.
    fig,ax=plt.subplots(figsize=(7.2,10.2));fig.subplots_adjust(left=.035,right=.56,bottom=.065,top=.985);plot_tree(ax,copy.deepcopy(tree['histones']),'histones',6.7);save(fig,'图S1_全部66条组蛋白树')
    c=copy.deepcopy(tree['histones']);collapsed=[]
    def collapse(k):
        ns=leaves(k)
        if len(ns)>1 and all(hm[n]['kind']=='H3' for n in ns):
            collapsed.append(ns);k['name']='H3_controls_collapsed';k['children']=[];return
        for z in k['children']:collapse(z)
    collapse(c);assert len(collapsed)==1 and len(collapsed[0])==28
    fig,ax=plt.subplots(figsize=(7.2,7.3));fig.subplots_adjust(left=.035,right=.55,bottom=.09,top=.97);plot_tree(ax,c,'histones',7.2)
    fig.legend(handles=[Line2D([],[],marker='s',ls='',ms=5,color=col[k],label=k) for k in ['Plant','Animal','Fungi','Alveolate','H3']],loc='lower center',ncol=5,frameon=False,bbox_to_anchor=(.5,.005));save(fig,'图3_CENH3跨真核系统树')
    fig,ax=plt.subplots(figsize=(7.2,6.0));fig.subplots_adjust(left=.035,right=.55,bottom=.075,top=.98);plot_tree(ax,copy.deepcopy(tree['plant_CENH3']),'plant',7.4);save(fig,'图4_植物CENH3复制与分化')
def fa(path):
    out={};k=''
    for l in path.read_text(encoding='utf8').splitlines():
        if l.startswith('>'):k=l[1:].split()[0];out[k]=''
        elif k:out[k]+=l
    return out
def alignment():
    h=fa(A/'trees'/'histones.mafft.faa');ref=h['Hsa_H3'];loc=[];p=0
    for i,c in enumerate(ref):
        if c!='-':p+=1
        if 45<=p<=135:loc.append(i)
    a=np.array([list(v) for v in h.values()]);gap=(a=='-').mean(axis=0);ent=[]
    for c in a.T:
        count=collections.Counter(x for x in c if x!='-');freq=np.array(list(count.values()),float);freq/=sum(freq);ent.append(-sum(freq*np.log2(freq)))
    fig,axs=plt.subplots(2,1,figsize=(7.2,3.8),sharex=True,gridspec_kw={'hspace':.22});fig.subplots_adjust(left=.10,right=.98,top=.9,bottom=.15)
    for ax,values,title in zip(axs,[gap,ent],['Gap fraction','Amino-acid entropy (bits)']):
        ax.plot(np.arange(len(values))+1,values,color='#4C78A8',lw=.9);ax.axvspan(loc[0]+1,loc[-1]+1,color='#23836F',alpha=.12,zorder=0);ax.set_ylabel(title);ax.set_xlim(1,len(values))
    axs[0].text(.01,1.08,'a',transform=axs[0].transAxes,fontweight='bold');axs[1].text(.01,1.08,'b',transform=axs[1].transAxes,fontweight='bold');axs[0].set_ylim(-.02,1.02);axs[-1].set_xlabel('Column in full-length MAFFT alignment')
    axs[0].text((loc[0]+loc[-1])/2,1.08,'H3 fold anchor',ha='center',fontsize=8,transform=axs[0].get_xaxis_transform())
    save(fig,'图S2_比对修剪依据',True)
    with (A/'alignment_column_QC.tsv').open('w',encoding='utf8') as f:
        w=csv.writer(f,delimiter='\t');w.writerow(['alignment_column','gap_fraction','entropy_bits']);w.writerows(zip(range(1,len(gap)+1),gap,ent))
if __name__=='__main__':trees();alignment();print('Measured tree and alignment figures exported')
