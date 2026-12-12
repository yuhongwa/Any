"""Write the course report from verified outputs, preserving the supplied template's A4 style.
No anticipated-result placeholders are used. Only student identity fields remain blank.
"""
import os
from pathlib import Path
from collections import defaultdict
from copy import deepcopy
import json,csv,sys
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
sys.stdout.reconfigure(encoding='utf8')
R=Path(os.environ.get("ABC_WORKSPACE", str(Path(__file__).resolve().parents[1])));D=R/'data/inputs';A=R/'results';F=R/'figures';O=R/'reports';O.mkdir(exist_ok=True)
H=json.loads((D/'histone_manifest.json').read_text(encoding='utf8'));RT=json.loads((D/'plant_RT_manifest.json').read_text(encoding='utf8'));CROSS=json.loads((D/'cross_RT_manifest.json').read_text());S=json.loads((A/'analysis_summary.json').read_text());SEARCH={x['query']:x for x in json.loads((A/'satellite_search_summary.json').read_text(encoding='utf8'))};SCOPE=json.loads((A/'final_database_scope.json').read_text());SENS=json.loads((A/'trees'/'histones_unique_HFD_summary.json').read_text());NJ=json.loads((A/'trees'/'satellite_family_summary.json').read_text())
order={'Arabidopsis':'Brassicales','Brassica':'Brassicales','Boechera':'Brassicales','Capsella':'Brassicales','Eutrema':'Brassicales','Oryza':'Poales','Zea':'Poales','Hordeum':'Poales','Sorghum':'Poales','Cenchrus':'Poales','Avena':'Poales','Saccharum':'Poales','Ananas':'Poales','Secale':'Poales','Triticum':'Poales','Setaria':'Poales','Solanum':'Solanales','Elaeis':'Arecales','Phoenix':'Arecales','Musa':'Zingiberales','Allium':'Asparagales','Phalaenopsis':'Asparagales','Daucus':'Apiales','Prunus':'Rosales','Fragaria':'Rosales','Malus':'Rosales','Vitis':'Vitales','Cucumis':'Cucurbitales','Cucurbita':'Cucurbitales','Aquilegia':'Ranunculales','Citrus':'Sapindales','Eucalyptus':'Myrtales','Gossypium':'Malvales','Manihot':'Malpighiales','Salix':'Malpighiales','Medicago':'Fabales','Mimulus':'Lamiales'}
def norm(name):
    name=' '.join(name.split()[:2]);return {'Brassica campestris':'Brassica rapa','Physcomitrella patens':'Physcomitrium patens'}.get(name,name)
taxa=defaultdict(lambda:dict(original_names=set(),CENH3=[],H3=[],RT=[],group=''))
for x in H:
    n=norm(x['organism']);taxa[n]['original_names'].add(x['organism']);taxa[n][x['kind']].append(x['accession']);taxa[n]['group']=x['group']
for x in RT:
    n=norm(x['Species']);taxa[n]['original_names'].add(x['Species']);taxa[n]['RT'].append(x['original_id']);taxa[n]['group']='Plant'
for x in CROSS:
    n=norm(x['organism']);taxa[n]['original_names'].add(x['organism']);taxa[n]['RT'].append(x['id']);taxa[n]['group']='Fungi' if 'rubripes' not in n else 'Animal'
assert len(taxa)==58 and len({x['id'].split('_')[0] for x in H})==36
with (D/'58种蛋白分析抽样总表.tsv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f,delimiter='\t');w.writerow(['normalized_species','original_names','group','angiosperm_order_APG','CENH3_accessions','H3_accessions','RT_domain_ids'])
    for n,x in sorted(taxa.items()):w.writerow([n,'; '.join(sorted(x['original_names'])),x['group'],order.get(n.split()[0],''),';'.join(x['CENH3']),';'.join(x['H3']),';'.join(x['RT'])])
(A/'taxon_sampling_summary.json').write_text(json.dumps(dict(combined_protein_species=58,histone_species=36,RT_host_species=28,plant_histone_species=25,angiosperm_histone_species=23,angiosperm_histone_orders=10,combined_angiosperm_orders=len({order[n.split()[0]] for n in taxa if n.split()[0] in order}),alias_merge={'Brassica campestris':'Brassica rapa'},alias_reference='https://npgsweb.ars-grin.gov/gringlobal/taxon/taxonomydetail?id=7636'),ensure_ascii=False,indent=2),encoding='utf8')

def font(run,size=12,bold=False,east='宋体',color=None):
    run.font.name='Times New Roman';run.font.size=Pt(size);run.bold=bold
    rp=run._element.get_or_add_rPr();rf=rp.rFonts
    if rf is None:rf=OxmlElement('w:rFonts');rp.insert(0,rf)
    rf.set(qn('w:eastAsia'),east)
    if color:run.font.color.rgb=RGBColor.from_string(color)
def newdoc(label):
    doc=Document(R/'docs/source_documents'/'pku26gXr3.docx')
    for c in list(doc._element.body):
        if c.tag!=qn('w:sectPr'):doc._element.body.remove(c)
    normal=doc.styles['Normal'];normal.font.name='Times New Roman';normal.font.size=Pt(12);normal.paragraph_format.line_spacing=1.5;normal.paragraph_format.first_line_indent=Pt(24);normal.paragraph_format.space_after=Pt(3)
    for sec in doc.sections:
        sec.page_width=Inches(8.268);sec.page_height=Inches(11.693);sec.top_margin=Inches(.90);sec.bottom_margin=Inches(.90);sec.left_margin=Inches(1.05);sec.right_margin=Inches(1.05)
        hp=sec.header.paragraphs[0];hp.clear();hp.paragraph_format.first_line_indent=0;hp.alignment=WD_ALIGN_PARAGRAPH.RIGHT;font(hp.add_run(label),9,color='666666')
        fp=sec.footer.paragraphs[0];fp.clear();fp.paragraph_format.first_line_indent=0;fp.alignment=WD_ALIGN_PARAGRAPH.CENTER
        font(fp.add_run('— '),9);fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');fp._p.append(fld);font(fp.add_run(' —'),9)
    return doc
def para(doc,text,size=12,indent=True,bold=False):
    p=doc.add_paragraph();pf=p.paragraph_format;pf.line_spacing=1.5 if size==12 else 1.2;pf.first_line_indent=Pt(24) if indent else Pt(0);pf.space_after=Pt(3);pf.widow_control=True;font(p.add_run(text),size,bold);return p
def heading(doc,text,level=1):
    p=doc.add_paragraph(style='Heading '+str(level));p.paragraph_format.first_line_indent=0;p.paragraph_format.line_spacing=1.15;p.paragraph_format.space_before=Pt(9);p.paragraph_format.space_after=Pt(5);p.paragraph_format.keep_with_next=True;font(p.add_run(text),14 if level==1 else 12,True,'黑体');return p
def pageheading(doc,text,level=1):
    p=heading(doc,text,level);p.paragraph_format.page_break_before=True;return p
def title(doc,text,size=16):
    p=doc.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.first_line_indent=0;p.paragraph_format.line_spacing=1.2;p.paragraph_format.space_after=Pt(7);font(p.add_run(text),size,True,'黑体');return p
def table(doc,headers,rows,widths,size=9):
    t=doc.add_table(rows=1,cols=len(headers));t.autofit=False
    for c,w in zip(t.columns,widths):c.width=Inches(w)
    for i,s in enumerate(headers):t.rows[0].cells[i].text=s
    for row in rows:
        for cell,s in zip(t.add_row().cells,row):cell.text=str(s)
    for ri,row in enumerate(t.rows):
        trp=row._tr.get_or_add_trPr();ns=OxmlElement('w:cantSplit');trp.append(ns)
        if ri==0:
            rep=OxmlElement('w:tblHeader');trp.append(rep)
        for ci,c in enumerate(row.cells):
            c.width=Inches(widths[ci])
            for p in c.paragraphs:
                p.paragraph_format.first_line_indent=0;p.paragraph_format.line_spacing=1.05;p.paragraph_format.space_after=Pt(1.5 if size<=8 else 3);p.paragraph_format.space_before=Pt(1.5 if size<=8 else 3)
                for rr in p.runs:font(rr,size,ri==0)
            if ri==0:
                sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'EDF1F3');c._tc.get_or_add_tcPr().append(sh)
    pr=t._tbl.tblPr;bd=OxmlElement('w:tblBorders')
    for tag in ['top','bottom','left','right','insideH','insideV']:
        el=OxmlElement('w:'+tag);el.set(qn('w:val'),'single' if tag in ['top','bottom'] else 'nil');el.set(qn('w:sz'),'8');el.set(qn('w:color'),'667079');bd.append(el)
    pr.append(bd);return t
def caption(doc,text):
    p=para(doc,text,9,False);p.paragraph_format.line_spacing=1.2;p.paragraph_format.space_before=Pt(4);p.paragraph_format.space_after=Pt(6);return p
def picture(doc,p,width=6.1,crop=None):
    pp=doc.add_paragraph();pp.alignment=WD_ALIGN_PARAGRAPH.CENTER;pp.paragraph_format.first_line_indent=0;pp.paragraph_format.line_spacing=1;pp.paragraph_format.space_after=0;pp.paragraph_format.keep_with_next=True
    sh=pp.add_run().add_picture(str(p),width=Inches(width))
    if crop:
        # Word displays a crop while retaining the untouched full PNG in the DOCX.
        W,H,left,top,right,bottom=crop;cw=W-left-right;ch=H-top-bottom
        sh.height=Inches(width*ch/cw)
        pic=sh._inline.graphic.graphicData.pic
        sr=OxmlElement('a:srcRect')
        for k,v in [('l',left/W),('t',top/H),('r',right/W),('b',bottom/H)]:sr.set(k,str(round(100000*v)))
        pic.blipFill.insert(1,sr)
        pic.spPr.xfrm.ext.cx=Inches(width);pic.spPr.xfrm.ext.cy=Inches(width*ch/cw)
    return sh
def note(doc,text):return para(doc,text,9.5,False)
def link(doc,label,url):
    p=doc.add_paragraph();p.paragraph_format.first_line_indent=0;p.paragraph_format.line_spacing=1.1
    h=OxmlElement('w:hyperlink');h.set(qn('r:id'),p.part.relate_to(url,'http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink',is_external=True));rr=OxmlElement('w:r');pr=OxmlElement('w:rPr');co=OxmlElement('w:color');co.set(qn('w:val'),'1D527C');pr.append(co);sz=OxmlElement('w:sz');sz.set(qn('w:val'),'19');pr.append(sz);rr.append(pr);tt=OxmlElement('w:t');tt.text=label;rr.append(tt);h.append(rr);p._p.append(h);return p

doc=newdoc('《实用生物信息技术》个人总结报告')
title(doc,'《实用生物信息技术》个人总结报告',16)
title(doc,'植物着丝粒重复DNA的LTR关联及CENH3演化',13)
title(doc,'——基于序列比对、相似性搜索与跨真核系统发生的分析',12)
para(doc,'姓名：________　学号：________　分组：pku26gX　　2026年12月',10.5,False)
para(doc,'摘要：着丝粒功能相对保守，其DNA序列却具有高度多样性。围绕植物卫星重复与LTR反转录转座子的关系，本次收集核酸查询及跨真核组蛋白序列，完成BLAST、局部和多序列比对，并构建系统树。组蛋白与RT两个蛋白模块合计覆盖58个去重物种。小麦pBs301重复与CRW元件检出显著核酸同源；全部13个生物学核酸查询均未获得阈值内的BLASTX命中。CRM在抽样RT树中形成高支持度分支，CENH3与非着丝粒H3也形成明确分离，但短HFD比对不足以解决真核深层关系。结果支持部分着丝粒重复与LTR元件共享序列素材，尚不能据此确定编码区来源或演化方向。',10.5,False)
para(doc,'关键词：着丝粒；卫星DNA；LTR反转录转座子；CENH3；系统发生',10.5,False)
heading(doc,'一、研究背景')
para(doc,'同样参与染色体分离，拟南芥、水稻和玉米的着丝粒却承载着不同的重复DNA。拟南芥的主要卫星单体约为178 bp，水稻CentO和玉米CentC的典型周期分别约为155 bp和156 bp。与这些快速变化的DNA相比，着丝粒组蛋白CENH3保留着可比对的组蛋白折叠域。功能上的相似与序列上的差异，构成了研究着丝粒起源时需要解释的基本现象[1]。')
para(doc,'我的研究课题关注植物着丝粒的起源与演化，其中一个问题是：卫星阵列的重复单位，是否可以从转座子中获得？小麦族中已有与Ty3/gypsy元件相关的串联重复报道，玉米也发现了与CRM序列相关的串联重复[2–3]。这些实例提供了可检验的线索，但不能直接推广为“所有卫星都来自LTR的gag/pol编码区”。某一卫星命中TE记录，还可能与非编码区、邻近侧翼或嵌套重复有关。')
para(doc,'因此，本次把问题分成三个层次：先检验卫星与元件是否存在显著序列相似，再判断匹配与元件保守蛋白结构域的位置关系，最后把CRM及CENH3放到更广的真核背景中比较。卫星DNA的比较限定在具有可检验同源性的植物材料内；跨真核分析则使用RT和CENH3蛋白，避免把彼此无明确同源关系的卫星强行排成一张树[4–5]。')

heading(doc,'二、数据与方法')
heading(doc,'2.1　物种选择与数据来源',2)
para(doc,'组蛋白组从原有的8个物种扩展至36个物种，共66条蛋白，其中CENH3为38条、非着丝粒H3对照为28条。25种植物中有23种被子植物，覆盖10个目，并加入小立碗藓和莱茵衣藻；其余为7种动物、2种真菌和2种囊泡类代表。大麦和野生黑麦分别保留α、β两类CENH3。8种新增植物未获得满足本次筛选条件的H3对照，其缺失在清单中明确标注，未用其他物种代替。')
table(doc,['序列组','实际规模','来源与选择依据'],[
['组蛋白','36种；38条CENH3＋28条H3','NCBI Protein/RefSeq、UniProt；新增植物参考文献[6]的登录号清单'],
['RT结构域','28种宿主；45条序列','REXdb v4.0的40条植物RT＋5条真菌/鱼类参照；固定随机种子，按谱系及宿主分散抽样'],
['植物重复DNA','5组材料；13个生物学查询','NCBI原始克隆、注释区段及TRF共识；另加1个技术阳性对照'],
['核酸检索库','18,154条；132,016,141 bp','REXdb关联核酸记录18,126条，补充28条有来源的TE核酸记录'],
['蛋白结构域库','83,096条','REXdb Viridiplantae v4.0完整蛋白结构域库']],[1.0,1.65,3.45])
caption(doc,'表1　实际分析规模。物种数、序列数与查询数分别统计；多个克隆不重复计为多个物种。两个蛋白模块合并为58种，Brassica campestris按种级异名并入B. rapa。该数量不代表背景库中所有宿主物种。')
para(doc,'所有序列保留来源、登录号、版本、物种、长度和原始响应。REXdb核酸文件使用Git LFS托管，实际取得134,166,009字节的数据文件，并与库中公布的SHA256完全一致。元件类别通过REXdb ID关联分类表和宿主来源表，而不是根据文件名猜测。人CENP-A的UniProt P49450与RefSeq NP_001800.1也核验为完全相同的140 aa序列。')
heading(doc,'2.2　重复序列提取及相似性搜索',2)
para(doc,'卫星材料包括拟南芥AS1（X04320.1，178 nt）、玉米CentC（AF078922.1，156 nt）、水稻CentO克隆（AF058902.1，639 nt）及小麦族重复。CentO克隆经TRF检出约155 bp周期，产生157 nt共识；周期与带有插缺的共识长度分别记录。小麦AB088402.1是301 nt序列，完整对应AB088401.1的783–1083位；后者的repeat_region注释为783–1087，共305 nt，二者作为不同查询保存。玉米另取文献[3]所用BAC AC213669.6，以TRF筛选1.25–1.50 kb周期、至少3个拷贝的阵列，得到1369 nt候选共识。')
para(doc,'BLASTN 2.12.0+采用blastn任务、word size 7、E≤10⁻⁵，分别开启与关闭DUST；BLASTX对完整REXdb蛋白库检索，E≤10⁻³，并比较SEG开关。命中上限为每个查询5000条目标记录。另从已注释的cereba RT区提取300 nt作为技术阳性对照，只检查流程能否检出已知编码片段，不把该对照计入卫星来源证据[11]。')
para(doc,'局部比对使用EMBOSS Water，矩阵EDNAFULL，gap open 10、gap extend 0.5；EMBOSS dotmatcher采用窗口10、阈值23[13]。排版用点阵另由10-mer精确匹配重绘，不进行平滑或插值。参考元件的蛋白结构域以同一REXdb ID的蛋白序列通过TBLASTN回定位；该结果只代表保守结构域范围，不等同于完整CDS边界。CENH3的BLASTP使用本次66条组蛋白组成的局部参照库，不能当作对Swiss-Prot或完整蛋白组的穷尽检索。')
heading(doc,'2.3　多序列比对与系统树',2)
para(doc,'蛋白先以MAFFT 7.505的L-INS-i策略比对，再用trimAl 1.5.1的automated1修剪[8–9]。跨真核组蛋白比对先按人H3.1（P68431）的45–135位锚定折叠域，排除不可稳定比较的N端尾部；最终保留90列。RT保留274列，缺口占30.97%。植物CENH3单独重新比对后保留111列，作为较近缘范围内的补充分析。')
para(doc,'IQ-TREE 2.4.0以ModelFinder按BIC选模，运行1000次UFBoot与1000次SH-aLRT，并启用-bnni；随机种子固定为20261211，使用2个CPU线程。以SH-aLRT≥80且UFBoot≥95作为图中高支持度标记[10]。主分析保留所有物种标签；将完全相同的HFD合并后另作敏感性分析。对于6个小麦族重复克隆和1个CRW同源片段，采用核酸比对、完整删除含缺口列、p距离邻接法及1000次位点重采样，检验短重复内部关系。展示根和演化起源的方向分开解释。')

pageheading(doc,'三、分析结果')
heading(doc,'3.1　重复DNA检出核酸同源，尚无编码区来源的直接证据',2)
para(doc,'扩展核酸库后，301 nt的pBs301序列与Triticum monococcum的CRW_ID59（REXdb_ID12015）显著匹配：HSP长288 bp，一致度80.21%，E=1.57×10⁻⁷²。305 nt注释区段的对应数值为292 bp、80.48%和1.07×10⁻⁷⁴，两组数值未混用。主要查询结果见表2。')
table(doc,['查询','最佳目标','HSP长／一致度','E值'],[
['pBs301，301 nt','CRW_ID59 / ID12015','288 bp / 80.21%','1.57×10⁻⁷²'],
['CEN180，178 nt','Ale / ID34','165 bp / 78.18%','2.33×10⁻²⁹'],
['CRM4TR候选，1369 nt','CRM / ID11380','642 bp / 76.79%','1.69×10⁻¹²⁴'],
['CentO共识，157 nt','无阈值内命中','—','—'],
['CentC，156 nt','无阈值内命中','—','—']],[1.55,1.8,1.65,1.1],8.5)
caption(doc,'表2　DUST开启时的最佳单个BLASTN HSP。最佳HSP不等同于全长覆盖；完整克隆、其他小麦克隆、开关对照及所有坐标另存详细表。')
picture(doc,F/'图1_核酸同源与重复结构.png',5.8)
caption(doc,'图1　核酸相似性与重复结构。a，红色为实际BLASTN匹配，灰蓝色为TBLASTN回定位的保守蛋白域，未绘制完整CDS或LTR边界。b，301 nt pBs301与CRW局部区域的10-mer精确匹配点阵。c，BAC AC213669.6第17,246–22,245位的原生5 kb片段自身点阵；平行条带显示约1.37 kb串联周期，不能据此认定功能着丝粒。')
note(doc,'全部13个生物学查询均无E≤10⁻³的BLASTX命中；技术阳性成功命中RT（99%氨基酸一致度，E=1.44×10⁻⁷⁰）。保守域匹配不能代替完整CDS边界，来源解释见第四节。')

pageheading(doc,'3.2　CRM在跨宿主RT分析中形成高支持度分支',2)
para(doc,'45条RT序列采用LG+G4模型。6条CRM形成独立分支，SH-aLRT/UFBoot为99.9/100；宿主包括拟南芥、谷子、陆地棉近缘种及火炬松等，说明本次CRM抽样并不限于被子植物。Tekay与Reina也达到双重阈值，而Galadriel为96.8/84，未达到预设的联合标准。元件树的这一结果不等于宿主系统树，也不能证明所有CRM均定位于着丝粒。')
picture(doc,F/'图2_RT最大似然树.png',6.1)
caption(doc,'图2　RT最大似然树。45条序列、274个修剪后位点，LG+G4模型；8条Ty1/copia为参照根。黑点表示SH-aLRT≥80且UFBoot≥95；完整支持度见原始Newick和二分支表。宿主及REXdb谱系以文字和颜色共同标识；真菌、鱼类序列为比较参照。')

pageheading(doc,'3.3　CENH3与H3分离，但深层关系仍受短序列限制',2)
para(doc,'跨真核分析中，38条CENH3与28条非着丝粒H3形成分离，其SH-aLRT/UFBoot为93.3/98。完全相同的HFD合并后剩53条独特序列，该分支支持度仍为93.3/98。局部BLASTP中，人CENP-A既能命中其他CENH3，也能显著命中H3，说明“能搜到组蛋白同源”不足以单独确认CENH3身份。')
picture(doc,F/'图3_CENH3跨真核系统树.png',6.1)
caption(doc,'图3　跨真核CENH3与非着丝粒H3的关系。主图折叠28条H3，完整66末端树见图S1。保留90个HFD位点，使用LG+G4模型；根放在CENH3/H3分离边，仅为展示。黑点阈值同图2。支持度按原始无根树二分支重新映射，未随重定根移动节点标签。')
para(doc,'这90个位点并未稳定恢复所有真核类群：植物、真菌及囊泡类CENH3在本次树中均未全部形成各自单一分支，动物分支的UFBoot也仅为63。IQ-TREE提示66末端分析的参数数目130超过比对长度90，并有16条近零内部枝。因此，本图不能作为“所有真核着丝粒仅起源一次”的充分证据。')

pageheading(doc,'3.4　植物内部的旁系同源关系不同于同物种配对',2)
para(doc,'27条植物CENH3独立比对后保留111个位点，ModelFinder选择Q.insect+I+G4；模型名称表示经验替换矩阵，不表示这些序列被鉴定成昆虫蛋白。大麦α、β并未组成二者独有的分支；大麦与野生黑麦的β形成89.8/83支持度的分支，未达到联合高支持阈值。该格局与较早复制后保留不同旁系同源的解释相容[7]，但本次短序列分析不足以独立确定复制年代。')
picture(doc,F/'图4_植物CENH3复制与分化.png',6.1)
caption(doc,'图4　植物CENH3补充分析。27条序列、111个位点，莱茵衣藻作为参照根；大麦和野生黑麦的α、β标签保留。黑点阈值同图2；缺乏黑点的分支不表示零支持，而表示未同时达到两个阈值。')
para(doc,'核酸层面，6个小麦族重复克隆与CRW同源区段的比对经完整删除缺口后保留195位点。1000次重采样的NJ多数规则树只保留一个56.3%的内部支持分支，其余关系未得到稳定解决。这进一步说明，序列相似性可以得到检验，而仅凭这组短重复的树，仍不能决定“元件产生卫星”或相反方向。')

pageheading(doc,'四、总结与讨论')
para(doc,'本次实践获得的直接证据，是部分植物重复DNA与LTR元件记录存在显著核酸同源，而不是所有代表性卫星都能追溯到同一类编码序列。小麦pBs301与CRW的匹配在低复杂度过滤开启时仍然保留；但关闭DUST后，305 nt区段的目标记录数由1增至36，说明短重复检索对复杂度处理十分敏感，新增命中不能不经审查就视为新的来源事件。')
para(doc,'局部比对也提示不能混用统计量。对305 nt区段与CRW，Water得到311列、242/311（77.8%）一致，缺口占12.5%；BLASTN最优HSP则为292列、80.48%。两者的局部范围和罚分不同，应分别注明，不能拼接成同一组结果。')
para(doc,'最需要区分的是三个层次：检出相似片段、解释其结构位置、判断演化方向。CEN180虽然命中TE记录，却位于记录两端；pBs301虽然与CRW显著相似，却未得到本次阈值内的BLASTX支持。保守域以外可能仍属于完整编码区，也可能是非编码或侧翼序列，必须继续补足完整基因边界和结构信息。玉米候选的串联结构已得到验证，但本次没有取得原文的CRM4B共识，不能把与另一CRM片段的76.79%一致度写成复现了原文95–98%的全长关系。')
para(doc,'蛋白分析提供了互补视角：CRM在较广宿主抽样中仍形成明确谱系，CENH3与H3的区别也能从折叠域中恢复；但TE树和单个组蛋白基因树都不能直接替代物种树，更不能把分支长短换算成着丝粒的起源年代。后续需要增加独立核基因作为宿主系统发生参照，补充完整LTR及gag/pol边界，并把序列关联与CENH3占据等功能证据结合。')
para(doc,'这次课程分析最直接的收获，是将“比对、搜索和建树”连成一条可核查的证据链。数据库名称并不保证记录内容恰好等于分析对象；单体、克隆、注释区段和共识需要分别处理；较高的一致度或支持度，也需要结合搜索范围、同源性及比对信息量解释。保留这些边界，比让结果符合预期更有助于推进着丝粒起源课题。')
heading(doc,'参考文献')
refs=[
'[1] Talbert PB, Masuelli RW, Tyagi AP, et al. Centromeric localization and adaptive evolution of an Arabidopsis histone H3 variant[J]. The Plant Cell, 2002, 14:1053–1066. DOI:10.1105/tpc.010425.',
'[2] Cheng ZJ, Murata M. A centromeric tandem repeat family originating from a part of Ty3/gypsy-retroelement in wheat and its relatives[J]. Genetics, 2003, 164:665–672. DOI:10.1093/genetics/164.2.665.',
'[3] Sharma A, Wolfgruber TK, Presting GG. Tandem repeats derived from centromeric retrotransposons[J]. BMC Genomics, 2013, 14:142. DOI:10.1186/1471-2164-14-142.',
'[4] Gorinšek B, Gubenšek F, Kordiš D. Evolutionary genomics of chromoviruses in eukaryotes[J]. Molecular Biology and Evolution, 2004, 21:781–798. DOI:10.1093/molbev/msh057.',
'[5] Neumann P, Novák P, Hoštáková N, et al. Systematic survey of plant LTR-retrotransposons elucidates phylogenetic relationships of their polyprotein domains and provides a reference for element classification[J]. Mobile DNA, 2019, 10:1. DOI:10.1186/s13100-018-0144-1.',
'[6] Kuo YT, Ishii T, Fuchs J, et al. The evolutionary dynamics of repetitive DNA and its impact on the genome diversification in the genus Sorghum[J]. Frontiers in Plant Science, 2021, 12:729734. DOI:10.3389/fpls.2021.729734.',
'[7] Sanei M, Pickering R, Kumke K, et al. Loss of centromeric histone H3 (CENH3) from centromeres precedes uniparental chromosome elimination in interspecific barley hybrids[J]. PNAS, 2011, 108:E498–E505. DOI:10.1073/pnas.1103190108.',
'[8] Katoh K, Standley DM. MAFFT multiple sequence alignment software version 7: improvements in performance and usability[J]. Molecular Biology and Evolution, 2013, 30:772–780. DOI:10.1093/molbev/mst010.',
'[9] Capella-Gutiérrez S, Silla-Martínez JM, Gabaldón T. trimAl: a tool for automated alignment trimming in large-scale phylogenetic analyses[J]. Bioinformatics, 2009, 25:1972–1973. DOI:10.1093/bioinformatics/btp348.',
'[10] Minh BQ, Schmidt HA, Chernomor O, et al. IQ-TREE 2: new models and efficient methods for phylogenetic inference in the genomic era[J]. Molecular Biology and Evolution, 2020, 37:1530–1534. DOI:10.1093/molbev/msaa015.',
'[11] Altschul SF, Madden TL, Schäffer AA, et al. Gapped BLAST and PSI-BLAST: a new generation of protein database search programs[J]. Nucleic Acids Research, 1997, 25:3389–3402. DOI:10.1093/nar/25.17.3389.',
'[12] Benson G. Tandem repeats finder: a program to analyze DNA sequences[J]. Nucleic Acids Research, 1999, 27:573–580. DOI:10.1093/nar/27.2.573.',
'[13] Rice P, Longden I, Bleasby A. EMBOSS: the European Molecular Biology Open Software Suite[J]. Trends in Genetics, 2000, 16:276–277. DOI:10.1016/S0168-9525(00)02024-2.'
]
for s in refs:para(doc,s,9,False)
pageheading(doc,'附表A　36个组蛋白物种及实际登录号')
note(doc,'“—”表示本次未取得满足筛选条件的H3对照。CENH3条目包含数据库注释及文献引用序列，不表示本次对每个物种都完成了功能实验。被子植物目名按APG体系列出；其他类群不套用APG。全部RT宿主、原始物种名、序列长度和来源见配套TSV。')
sp=defaultdict(list)
for x in H:sp[x['id'].split('_')[0]].append(x)
rr=[]
for code,xs in sorted(sp.items(),key=lambda z:({'Plant':0,'Animal':1,'Fungi':2,'Alveolate':3}[z[1][0]['group']],norm(z[1][0]['organism']))):
    n=norm(xs[0]['organism']);rr.append([code,n,'\n'.join(x['accession'] for x in xs if x['kind']=='CENH3'),'\n'.join(x['accession'] for x in xs if x['kind']=='H3') or '—',order.get(n.split()[0],{'Plant':'非被子植物','Animal':'动物','Fungi':'真菌','Alveolate':'囊泡类'}[xs[0]['group']])])
table(doc,['代号','物种','CENH3','H3对照','目／类群'],rr,[.42,1.78,1.32,1.15,1.43],8)
note(doc,'数据取得及分析日期：2026-12-11。姓名、学号和分组需在提交前填写，并按真实分组编号重命名；正文无待填写的实验数值。')
main=O/'pku26gXr3_实测版.docx';doc.save(main)

# Companion walkthrough keeps database navigation and engineering detail outside the course narrative.
g=newdoc('数据库实操与分析复现说明')
title(g,'数据库实操与分析复现说明',16)
para(g,'配套《植物着丝粒重复DNA的LTR关联及CENH3演化》课程报告',12,False)
para(g,'这份说明对应本次实际使用的数据与结果。网页由Chrome真实访问，红框和编号由脚本叠加，未标注原图另外保存。序列主要通过官方API取得；界面截图解释相同记录的核验和下载入口，不把截图演示混作完整检索。',11,False)
heading(g,'一、到哪个数据库找什么')
dbrows=[
['NCBI Protein / RefSeq','CENH3、H3和文献指定蛋白','按登录号下载GenPept/XML与FASTA；核对物种、gene/CDS及版本。标题泛称histone时不能仅靠标题判定CENH3。'],
['NCBI Nucleotide / GenBank','卫星克隆、BAC、完整TE与核酸注释','保存原始GenBank/XML。核对单体与克隆是否相同，读取repeat_region、CDS和序列坐标。'],
['UniProtKB','审核状态、蛋白名称、基因别名、同种H3对照','优先reviewed；未审核条目保留状态。FASTA canonical与含异构体集合不同，不能不区分地混用。'],
['REXdb / RepeatExplorer','植物LTR蛋白域、核酸记录、谱系与宿主来源','本次v4.0；4个文件须用REXdb ID关联。DNA是Git LFS大文件，不能把134字节指针当作FASTA。'],
['GyDB','跨宿主LTR元件名称与GenBank号','用元件页定位MAGGY、Skippy、MGLR3、MarY1等参照，再从GenBank下载实际序列。'],
['文献补充材料','CENH3登录号、实验背景与已知重复实例','Kuo 2021补表支持植物抽样；Cheng 2003和Sharma 2013限定阳性案例的材料与证据边界。'],
['NCBI BLAST网页 / URLAPI','公开数据库检索及结果解释','本次额外演示301 nt pBs301查询；服务器实际使用core_nt。它与本地REXdb检索是两套不同搜索范围。']]
table(g,['数据库','本次用途','需要核对的信息'],dbrows,[1.1,1.65,3.35],9)
for label,url in [('NCBI Protein','https://www.ncbi.nlm.nih.gov/protein/'),('NCBI Nucleotide','https://www.ncbi.nlm.nih.gov/nuccore/'),('UniProtKB','https://www.uniprot.org/'),('REXdb官方说明','https://repeatexplorer.org/tools/rexdb/'),('REXdb实际文件目录','https://github.com/repeatexplorer/rexdb'),('GyDB元件目录','https://gydb.org/index.php?title=Elements'),('NCBI BLAST URLAPI参数','https://blast.ncbi.nlm.nih.gov/doc/blast-help/urlapi.html')]:link(g,label,url)
pageheading(g,'二、物种代表性与排除记录')
para(g,'组蛋白分析覆盖36种，RT分析覆盖28种宿主，按种级名称和异名合并后共58种。被子植物组蛋白覆盖十字花目、禾本目、茄目、棕榈目、姜目、天门冬目、伞形目、蔷薇目、葡萄目和葫芦目。RT另含火炬松、地中海柏和江南卷柏等参照，因此“加入更多植物”没有简单变成只增加禾本科。',11,False)
para(g,'抽样不是对全部真核生物的均匀普查：没有声称覆盖所有被子植物目，也未包含所有CENH3旁系同源。莱茵衣藻只收入有明确对应关系的CENH3.1；本次未取得可直接核对的CENH3.2正确序列，未把旧版错误模型加入树。Pyret与Gmr1虽然取得核酸记录，但未通过本次已注释蛋白/RT域覆盖筛选，未计入45条RT建树序列。',11,False)
table(g,['范围','代表材料','本次比较目的'],[
['禾本科及凤梨科','水稻、玉米、大麦、野生黑麦、小麦、高粱、珍珠粟、燕麦、甘蔗、菠萝等','比较近缘CENH3与禾本科重复来源案例'],
['其他被子植物','拟南芥、白菜、马铃薯、油棕、海枣、香蕉、洋葱、蝴蝶兰、桃、葡萄、黄瓜、南瓜等','扩大不同目与单、真双子叶代表性'],
['非被子植物','小立碗藓、莱茵衣藻；RT另含火炬松、地中海柏、江南卷柏','提供藻类、苔藓、石松及裸子植物参照'],
['动物','人、小鼠、果蝇、秀丽线虫、斑马鱼、鸡、西部爪蟾；RT另含河豚','比较CENH3及跨宿主LTR元件'],
['真菌及囊泡类','酿酒酵母、裂殖酵母、稻瘟菌相关参照、尖孢镰刀菌、松茸、疟原虫、四膜虫','扩大真核谱系参照，识别深分支限制']],[1.1,3.0,2.0],9)
note(g,'完整抽样文件：data/inputs/58种蛋白分析抽样总表.tsv；data/inputs/物种与序列清单.tsv。缺失H3详见validation/expanded_missing_controls.json。物种名称原文保留，Brassica campestris合并到Brassica rapa的依据为USDA GRIN条目7636。')

shots=[
('三、NCBI：先确认记录，再下载序列','08_NCBI记录与下载入口_annotated.png','打开NP_563627.1，先核对Arabidopsis thaliana、RefSeq版本及HTR12/AT1G01370别名，再点击FASTA。这里的蛋白标题是Histone superfamily protein，不能据这一泛称误删已知CENH3。','https://www.ncbi.nlm.nih.gov/protein/NP_563627.1',(1440,1050,100,0,100,180)),
('四、NCBI：FASTA中的长度与标识','09_NCBI真实FASTA序列_annotated.png','FASTA首行以“>”开头，后面是178 aa序列。核酸与蛋白必须分开保存；保存时保留版本号。可通过Send to导出，也可使用官方E-utilities接口取得同一记录。','https://www.ncbi.nlm.nih.gov/protein/NP_563627.1?report=fasta',(1440,1050,115,0,100,650)),
('五、NCBI：克隆不等于单个卫星单体','10_NCBI小麦原始克隆_annotated.png','AB088401.1为1087 nt的克隆记录。与之对应的AB088402.1单体为301 nt，完整对应其783–1083位；repeat_region另标为783–1087，共305 nt。本次分别保存这三种对象，并在结果表中分开统计。','https://www.ncbi.nlm.nih.gov/nuccore/AB088401.1',(1440,1050,100,0,100,180)),
('六、UniProt：审核状态与同一蛋白的交叉核验','26_UniProt审核与物种信息_annotated.png','检索P49450，核对CENPA、Homo sapiens及reviewed (Swiss-Prot)。与本次使用的RefSeq NP_001800.1比较，两者140 aa序列完全一致。reviewed是数据库审核状态，不等同于本次重新做了实验。','https://www.uniprot.org/uniprotkb/P49450/entry',None),
('七、UniProt：选择正确的下载格式','27_UniProt选择FASTA下载_annotated.png','点击Download，格式选择FASTA (canonical)，避免把多个异构体当成不同物种。浏览器下载事件在本机未完成，最终通过下方官方FASTA接口取得同一条目，并完成RefSeq交叉校验。','https://rest.uniprot.org/uniprotkb/P49450.fasta',None),
('八、REXdb：四个文件如何对应','14_REXdb真实文件列表_annotated.png','蛋白域FASTA用于BLASTX及RT抽样；classification给出谱系；ALL_DNA是关联核酸记录；info-species-source_taxid给出宿主、来源及TaxID。四者通过REXdb_ID连接，不能只下载一个文件就解释元件来源。','https://github.com/repeatexplorer/rexdb',(1440,1050,100,280,360,190)),
('九、REXdb：识别Git LFS指针','15_REXdb_GitLFS下载核验_annotated.png','本次核酸文件真实大小134,166,009字节。若只下载到134字节、内容以version https://git-lfs.github.com/spec/v1开头，拿到的是指针。真实文件的SHA256为5e605b14df5a7e6de27a4139b7c5604b6f0a2cfa6f17e16584bfeb0042ae62d4；本次核验一致。','https://github.com/repeatexplorer/rexdb/blob/main/Viridiplantae_v4.0_ALL_DNA.fasta',None),
('十、BLAST：真实的数据库查询填写','22_BLAST数据库检索界面_annotated.png','在Nucleotide BLAST中输入AB088402.1，也可粘贴FASTA。注意选择的是数据库搜索还是双序列比较。本次主要统计来自固定本地库；网页额外演示与本地统计分别保留。','https://blast.ncbi.nlm.nih.gov/Blast.cgi?PAGE=Nucleotides',None),
('十一、BLAST：参数与检索范围','23_BLAST参数与运行入口_annotated.png','数据库、物种限制和blastn/megablast策略都会影响结果。本次网页演示最终通过官方URLAPI提交，查询为AB088402.1、PROGRAM=blastn、HITLIST_SIZE=10；请求参数原文另存。不能把网页默认数据库和本地18,154条记录的库视为相同范围。','https://blast.ncbi.nlm.nih.gov/doc/blast-help/urlapi.html',None),
('十二、BLAST：读取真实的官方结果','28_NCBI_BLAST真实结果概览_annotated.png','真实任务RID为HRZ5BZJV014，服务器返回数据库core_nt，共保留10条命中。概览图底部显示前几条结果，完整统计见下表。首条为AB088402本身，301/301位点相同；AB088401对应783–1083位，也为301/301。自命中用于确认记录和坐标，不能当成LTR来源证据。RID为临时链接，原始XML2响应已离线保存。','https://blast.ncbi.nlm.nih.gov/Blast.cgi?CMD=Get&RID=HRZ5BZJV014',(1440,1050,80,280,80,0))
]
for h,fn,tx,url,crop in shots:
    p=F/'数据库实操'/fn
    if not p.exists():raise FileNotFoundError('Missing actual screenshot: '+str(p))
    pageheading(g,h);para(g,tx,11,False);link(g,'本页对应的官方入口',url);picture(g,p,6.1,crop);caption(g,'真实网页截图；红框和编号为后加标注。部分图片在Word中裁去导航空白，完整未裁原图和未标注图均保留在figures/数据库实操。')
    if h.startswith('十二'):
        webhits=json.loads((A/'webBLAST'/'NCBI_webBLAST_hits.json').read_text(encoding='utf8'))
        wr=[[x['accession'],x['identity']+'/'+x['align-len'],f"{100*int(x['identity'])/int(x['align-len']):.2f}%",x['query-from']+'–'+x['query-to'],f"{float(x['evalue']):.2e}"] for x in webhits]
        table(g,['目标登录号','一致位点／列数','一致度','查询范围','E值'],wr,[1.2,1.25,.9,1.25,1.5],8)
        caption(g,'官方XML2响应的10个目标记录，每个目标列出首个HSP；仅为额外网页演示，不并入本地REXdb统计。')

pageheading(g,'十三、本地分析如何复现')
para(g,'数据分析运行在本机WSL Ubuntu，未调用山东服务器GPU或启动模型训练。工具为BLAST+ 2.12.0、MAFFT 7.505、trimAl 1.5.1、IQ-TREE 2.4.0、TRF 4.10.0-rc.2与EMBOSS。Python分析和作图代码分别位于scripts，命令、耗时、退出码及标准错误保存在results/logs/commands.jsonl。',11,False)
table(g,['阶段','实际入口','主要产物'],[
['收集','01_collect.py；02_prepare.py；03_expand_species.py','原始XML/JSON/FASTA、蛋白及宿主清单'],
['核酸库','06_expand_dna.py；必要时06b_resume_dna.py','真实LFS文件及哈希核验'],
['初检／最终检索','04_analyze.py search；12_full_search.py','BLASTN/X/P原始TSV、正负及复杂度对照'],
['建树','04_analyze.py trees；13_domains_and_satellite_tree.py；16_HFD_sensitivity.py','MAFFT、trimAl、3组主ML树、1组敏感性ML树、NJ重采样树'],
['图与文字','09_summarize.py；10_figures.py；15_satellite_figure.py；19_build_reports.py','统计表、PDF/SVG/PNG、课程报告与本手册']],[.85,2.6,2.65],9)
heading(g,'复现命令示例',2)
for cmd in ['wsl -d Ubuntu -- bash -lc "/home/think/miniconda3/envs/bioenv/bin/python /mnt/d/Awang/Course/ABC/Cen/scripts/04_analyze.py search"','wsl -d Ubuntu -- bash -lc "/home/think/miniconda3/envs/bioenv/bin/python /mnt/d/Awang/Course/ABC/Cen/scripts/04_analyze.py trees"','最终核酸统计以12_full_search.py生成的FINAL_blastn/FINAL_blastx文件为准；初选28条核酸库的结果保留作过程记录，不与最终结果混用。']:para(g,cmd,9,False)
para(g,'关键检查：本次13个生物学核酸查询BLASTX均为阴性，技术阳性为阳性；CENH3的物种分类、重复单位及蛋白域边界均不能从高分命中直接推出。主分析保持全部物种标签，HFD精确去重分析另存53个代表及成员对应表。原始数据、旧文档和过程结果均保留。',11,False)
guide=O/'数据库实操与复现说明.docx';g.save(guide)
print('Written',main,guide,'Taxa union',len(taxa),flush=True)
