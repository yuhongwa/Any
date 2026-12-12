"""Actual ML trees, single-panel vector figures. Only display roots are applied.

Contract: broader sampling preserves the CENH3/H3 and CRM splits, without
resolving the direction of origin. H3 controls alone are collapsed for display;
all inference retains every sequence. No synthetic observations are used.
"""
from pathlib import Path
import argparse,copy,json,os
from Bio import Phylo
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
R=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--analysis',type=Path,default=R/'results/expansion_v2');p.add_argument('--out',type=Path,default=R/'work/expansion_figures');p.add_argument('--integrated',action='store_true',help='Display one unified sample without change markers');args=p.parse_args()
A=args.analysis.resolve();O=args.out.resolve();O.mkdir(parents=True,exist_ok=True)
plt.rcParams.update({'font.family':'sans-serif','font.sans-serif':['DejaVu Sans'],'font.size':6,'pdf.fonttype':42,'svg.fonttype':'none','axes.linewidth':.5})
H=json.loads((R/'data/expansion_v2/histones_expanded_manifest.json').read_text(encoding='utf8'))
RT=json.loads((R/'data/expansion_v2/RT_expanded_manifest.json').read_text(encoding='utf8'))
S=json.loads((A/'expansion_summary.json').read_text(encoding='utf8'))
old={x['id'] for x in json.loads((R/'data/inputs/histone_manifest.json').read_text(encoding='utf8'))}
sources=[]
for name,manifest in [('histones_expanded',H),('RT_expanded',RT),('RT_cellular',RT)]:
    tree=Phylo.read(A/(name+'.treefile'),'newick');meta={x['id']:x for x in manifest}
    allids={x.name for x in tree.get_terminals()};supports={}
    for c in tree.get_nonterminals():
        if c.name and '/' in c.name:
            ids=frozenset(x.name for x in c.get_terminals());supports[ids]=c.name;supports[frozenset(allids-ids)]=c.name
    hist=name.startswith('histones');collapsed=[]
    if hist:
        hs=[x['id'] for x in H if x['kind']=='H3']
        tree.root_with_outgroup(tree.common_ancestor(hs),outgroup_branch_length=0.0)
        for c in tree.find_clades():
            if {x.name for x in c.get_terminals()}==set(hs):
                collapsed=hs;c.clades=[];c.name='H3_controls';break
    else:tree.root_at_midpoint()
    tree.ladderize();leaves=tree.get_terminals();ys={x:i for i,x in enumerate(leaves)}
    def y(c):
        if c not in ys:ys[c]=sum(y(k) for k in c.clades)/len(c.clades)
        return ys[c]
    y(tree.root);depth=tree.depths();maximum=max(depth.values())
    fig,ax=plt.subplots(figsize=(7.2,9.0 if hist else 10.4))
    fig.subplots_adjust(left=.035,right=.985,bottom=.075,top=.945)
    def label(t):
        if t.name=='H3_controls':return 'H3 controls (36 sequences; collapsed)', '#777777'
        m=meta[t.name];org=' '.join(m['organism'].split()[:2]);new=(t.name not in old) if hist else m['group']!='Original_reference'
        acc=m.get('accession','')
        if hist:
            group='Yeast' if m.get('group')=='Yeast' or t.name.startswith(('Sce_','Spo_')) else 'Alga' if t.name.startswith(('Cme_','Cre_','Vca_','Cva_','Ptr_')) else 'Other'
            color={'Yeast':'#C46B31','Alga':'#168B87','Other':'#465363'}[group]
            text=f'{org} {t.name.split("_",1)[-1]} {acc}'
        else:
            group=m['group'];color='#8058A5' if group=='Retrovirus' else '#C46B31' if group.startswith('Yeast_Ty') else '#168B87' if group=='Algal_LTR' else '#2B5C95' if m['clade']=='CRM' else '#6A7078'
            text=f'{t.name}  '+(m['accession'] if group=='Retrovirus' else org)
        return ('* ' if new and not args.integrated else '')+text,color
    for c in tree.find_clades():
        x=depth[c]
        if c.clades:
            ax.plot([x,x],[min(ys[z] for z in c.clades),max(ys[z] for z in c.clades)],color='#65717C',lw=.5)
            for child in c.clades:ax.plot([x,depth[child]],[ys[child]]*2,color='#65717C',lw=.5)
        else:
            text,color=label(c);ax.text(x+maximum*.018,ys[c],text,va='center',fontsize=6.2,color=color)
            sources.append(dict(figure=name,tip=c.name,label=text,display_y=ys[c],display_depth=x))
    # Key support labels use original unrooted bipartitions, never rerooted names.
    targets=[{x['id'] for x in H if x['kind']=='CENH3'}] if hist else [{x['id'] for x in RT if x['clade']=='CRM'}]+([{x['id'] for x in RT if x['group']=='Retrovirus'}] if name=='RT_expanded' else [])
    key_labels=['CENH3/H3'] if hist else ['CRM']+(['Retroviruses'] if name=='RT_expanded' else [])
    support_note='; '.join(label+': '+str(supports.get(frozenset(group),'not recovered')) for label,group in zip(key_labels,targets))
    ax.set_xlim(-maximum*.025,maximum*2.0);ax.set_ylim(-1,len(leaves)+1);ax.invert_yaxis();ax.axis('off')
    s=S['analyses'][name]
    title='CENH3 and H3 across eukaryotes' if hist else 'LTR retroelement and retroviral RT domains' if name=='RT_expanded' else 'Cellular RT domains (viral sequences excluded)'
    fig.text(.035,.978,title,fontsize=10,weight='bold',va='top')
    fig.text(.035,.955,f'{s["sequences"]} sequences; {s["retained_sites"]} retained sites; {s["model"]}',fontsize=7,va='top')
    scale=.1 if maximum<2 else .5
    ax.plot([0,scale],[len(leaves)-.05]*2,color='#333333',lw=1)
    ax.text(scale/2,len(leaves)+.6,f'{scale:g} substitutions/site',ha='center',fontsize=6.2)
    fig.text(.035,.047,('Yeast (orange); algae (teal); virus (purple). ' if args.integrated else '* New: yeast (orange), algae (teal), virus (purple). ')+support_note,fontsize=6.2)
    fig.text(.035,.027,'Key-split support: SH-aLRT / UFBoot (1,000 each). Display root gives no evolutionary direction.',fontsize=6)
    fig.canvas.draw()
    # One plot area: comparison-panel alignment is not applicable.
    (O/(name+'.alignment.json')).write_text(json.dumps(dict(status='NOT_APPLICABLE',reason='Single tree panel; no comparable panels',axes_bounds=list(ax.get_position().bounds)),indent=2))
    fig.savefig(O/(name+'.pdf'))
    fig.savefig(O/(name+'.svg'))
    fig.savefig(O/(name+'.png'),dpi=300)
    plt.close(fig)
(O/'source_data.json').write_text(json.dumps(sources,indent=2,ensure_ascii=False),encoding='utf8')
print('Exported 3 actual ML tree figures')
