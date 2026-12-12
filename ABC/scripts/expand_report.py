"""Integrate the verified extension into the retained course paper, with Appendix E.

The baseline report and all original results remain unchanged. Run after
expand_analysis.py, expansion_search.py and expand_figures.py.
"""
from pathlib import Path
import argparse,csv,html,json,re
from docx import Document
from docx.shared import Cm,Pt,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH
R=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--analysis',type=Path,default=R/'results/expansion_v2');p.add_argument('--figures',type=Path,default=R/'figures/expansion_v2');p.add_argument('--out',type=Path,default=R/'work/ABC_课程论文_扩展版.docx');args=p.parse_args()
doc=Document(R/'reports/pku26gXr3_课程论文_定稿.docx')
S=json.loads((args.analysis/'expansion_summary.json').read_text(encoding='utf8'))
L=json.loads((R/'metadata/expansion_literature.json').read_text(encoding='utf8'))
B=json.loads((args.analysis/'blast/search_summary.json').read_text(encoding='utf8'))
H=json.loads((R/'data/expansion_v2/histones_expanded_manifest.json').read_text(encoding='utf8'))
RT=json.loads((R/'data/expansion_v2/RT_expanded_manifest.json').read_text(encoding='utf8'))
base_refs=max(int(m[1]) for p in doc.paragraphs if (m:=re.match(r'^\[(\d+)\]',p.text)))
NUM={x['doi']:base_refs+i+1 for i,x in enumerate(L)}
def font(run,size=10.5,bold=False):
    run.font.name='Times New Roman';run.font.size=Pt(size);run.bold=bold;run.font.color.rgb=RGBColor(0,0,0)
    run._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'宋体')
def citation(p,doi):
    n=NUM[doi];r=p.add_run();font(r,9);r.font.superscript=True
    field=OxmlElement('w:fldChar');field.set(qn('w:fldCharType'),'begin');r._r.append(field)
    x=OxmlElement('w:instrText');x.set(qn('xml:space'),'preserve');x.text=f' REF exp_ref{n} \\h ';r._r.append(x)
    x=OxmlElement('w:fldChar');x.set(qn('w:fldCharType'),'separate');r._r.append(x)
    x=OxmlElement('w:t');x.text=f'[{n}]';r._r.append(x)
    x=OxmlElement('w:fldChar');x.set(qn('w:fldCharType'),'end');r._r.append(x)
def para(text='',before=None,heading=None,cites=(),break_before=False):
    p=doc.add_paragraph(style='Heading '+str(heading) if heading else None)
    pf=p.paragraph_format;pf.line_spacing=1.4;pf.space_after=Pt(5);pf.page_break_before=break_before
    if not heading:pf.first_line_indent=Pt(21);pf.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
    else:pf.keep_with_next=True;pf.space_before=Pt(9)
    font(p.add_run(text),12 if heading else 10.5,bool(heading))
    for doi in cites:citation(p,doi)
    if before is not None:before.addprevious(p._p)
    return p
def table(headers,rows,widths,before=None,size=8.5):
    t=doc.add_table(rows=1,cols=len(headers));t.autofit=False
    for j,h in enumerate(headers):t.rows[0].cells[j].text=h
    for vals in rows:
        cells=t.add_row().cells
        for c,v in zip(cells,vals):c.text=str(v)
    for i,row in enumerate(t.rows):
        pr=row._tr.get_or_add_trPr();pr.append(OxmlElement('w:cantSplit'))
        if i==0:pr.append(OxmlElement('w:tblHeader'))
        for j,c in enumerate(row.cells):
            c.width=Cm(widths[j])
            for p in c.paragraphs:
                p.paragraph_format.line_spacing=1.15;p.paragraph_format.space_after=Pt(4)
                for r in p.runs:font(r,size,i==0)
            borders=OxmlElement('w:tcBorders')
            if i in [0,1,len(t.rows)-1]:
                for side in (['top','bottom'] if i==0 else ['top'] if i==1 else ['bottom']):
                    b=OxmlElement('w:'+side);b.set(qn('w:val'),'single');b.set(qn('w:sz'),'5');borders.append(b)
            c._tc.get_or_add_tcPr().append(borders)
    if before is not None:before.addprevious(t._tbl)
    return t
def anchor(prefix):return next(p._p for p in doc.paragraphs if p.text.startswith(prefix))
def support(a,key):return '/'.join(f'{x:g}' for x in S['analyses'][a]['splits'][key]['support'])
cs=support('histones_expanded','CENH3');crm=support('RT_expanded','CRM');virus=support('RT_expanded','Retroviruses');cell=support('RT_cellular','CRM')
kw=anchor('关键词')
para('扩展分析补充了酵母、红藻、绿藻与硅藻的组蛋白，以及酵母Ty1/Ty3和5种逆转录病毒的RT结构域。组蛋白样本增至44种真核生物、79条序列；RT样本增至56条。CENH3/H3与CRM的主要分支在扩展后仍可检出，界间分化和起源方向则未得到解决。',kw)
methods=anchor('三、结果')
para('2.4　酵母、藻类与逆转录病毒的扩展比较',methods,2)
para('扩展取样旨在区分两件事：CENH3作为蛋白家族是否跨越不同着丝粒结构而保留，以及LTR元件的RT与逆转录病毒RT有何关系。前一问题加入酵母和藻类的CENH3/H3，后一问题加入酵母Ty1、Ty3和病毒RT。病毒不进入组蛋白分析；不同物种的LTR非编码序列也不强行跨界比对。',methods)
para('从UniProtKB保存完整条目JSON与蛋白序列，按条目给出的RT结构域坐标截取，另从REXdb选取衣藻和团藻各2条不同谱系的RT。红藻M1UPI1的名称仅为H3变体，因而结合CYME_CME099C基因名、275 aa长度及原始研究确认其CENH3身份。普通H3、CENH3和缺失记录分别登记，不能用H3代替尚未取得的CENH3。',methods,cites=['10.1111/j.1365-313X.2006.03024.x'])
para('新增13条组蛋白以原66条组蛋白为BLASTP参照；新增11条RT以完整REXdb蛋白域库为参照，阈值E≤10⁻⁵、SEG开启，最多报告10个目标。随后分别重建79条组蛋白、56条RT、去掉病毒后的51条RT最大似然树。MAFFT采用L-INS-i并设--threadit 0，减少迭代比对的线程不确定性；trimAl使用automated1。ModelFinder按BIC选模，IQ-TREE 2设随机种子20261212，执行1000次UFBoot及1000次SH-aLRT，并启用-bnni。根的位置仅为展示方便，不用来确定演化先后。',methods)
results=anchor('四、讨论')
para('3.8　扩展取样保留主要分支，未解决跨界起源',results,2)
para('组蛋白新增4种酵母的CENH3/H3，以及红藻Cyanidioschyzon merolae的CENH3/H3；团藻、小球藻和三角褐指藻目前只取得可靠注释的H3对照。加上原有酿酒酵母、裂殖酵母和衣藻，组蛋白分析覆盖44种真核生物，其中41种具有本次纳入的CENH3。统计按物种去重，株系名和旧分类名不另算物种。',results)
para('BLASTP说明相似性排名不能单独承担功能注释。例如，红藻CENH3 M1UPI1在原组蛋白库中的最高分命中是大麦H3，一致度66.337%，覆盖101 aa，E=7.34×10⁻⁴⁶。它与H3共享保守折叠域，因而这一命中并不推翻其CENH3身份；基因名和原始功能研究比单个最高分命中更有区分力。Ty1/Ty3在REXdb中存在高度相似参照，属于流程检查，不能作为新发现。',results)
para(f'扩展组蛋白树保留89个位点，最优模型为Q.insect+G4。43条CENH3与36条H3仍形成可区分的两组，分支支持为{cs}。6种酵母CENH3未形成单一分支。这说明扩大取样后，HFD可以区分CENH3/H3，却不足以稳定重建真核生物各大类群间的关系；不能把该树直接当作物种树，也不能因酵母不聚为一支就判断CENH3多次独立起源。完整树见附录E。',results)
para('表5　扩展取样的最大似然分析',results).paragraph_format.keep_with_next=True
table(['分析','序列数／位点','BIC最优模型','主要分支支持度'],[
['扩展CENH3/H3','79／89','Q.insect+G4','CENH3/H3 '+cs],
['含病毒RT','56／151','LG+R5','CRM '+crm+'；病毒 '+virus],
['不含病毒RT','51／221','LG+G4','CRM '+cell]], [3.7,2.8,3.1,6.2],results)
para(f'RT树在加入5种病毒后保留151个位点，CRM支持为{crm}，5个病毒参照共同成支（{virus}）。去掉病毒后，重做比对和修剪保留221个位点，CRM仍成支（{cell}）。这项对照表明CRM分支不依赖病毒的加入；同时，共享位点数随取样明显变化，病毒与LTR元件之间的深层次关系应谨慎解释。两棵RT树均未定根，不能判定植物LTR元件来自哪一种现存病毒。',results)
discussion=anchor('五、结论')
para('4.4　着丝粒起源需要区分蛋白、重复序列与染色体结构',discussion,2)
para('酵母和藻类使“卫星DNA就是着丝粒”的前提受到检验。白色念珠菌的着丝粒是不同染色体各自独特的区域序列；红藻C. merolae的CENH3结合区也不依赖共同的卫星重复。这些已发表结果说明，CENH3标记的功能可以保存，承载它的DNA组织方式却可以不同。因此，植物中某个卫星家族的转座子来源，不能直接推广为所有真核着丝粒的统一起源。',discussion,cites=['10.1073/pnas.0404318101','10.1016/j.febslet.2015.04.009'])
para('衣藻还提供了LTR以外的例子：2025年的功能研究报道两个CENH3副本与ZeppL-LINE1元件关联。LINE1属于非LTR反转录转座子，这一证据应与植物CRM分开讨论。本次只保留已有的一个衣藻CENH3副本，未把尚未可靠取得的第二副本列为已分析数据。下一步若要比较着丝粒形成机制，应按物种补齐功能定位区间，再对LTR、非LTR元件和卫星分别统计，而不是先假定它们有相同来源。',discussion,cites=['10.1111/tpj.70153'])
para('病毒RT的加入检验的是保守蛋白域的演化关系。逆转录病毒的命名采用条目中的病毒及株系名称，并保留登录号，避免与更新后的ICTV物种名混淆。病毒不提供CENH3，也没有在本项目中被当作具有着丝粒的细胞。RT同源、DNA重复来源和功能着丝粒建立属于三个证据层次，本次结果尚不能把三者连接成一条有方向的起源路线。',discussion,cites=['10.1007/s00705-025-06353-y'])
# Add numbered bibliography entries without altering original citation anchors.
refs_end=anchor('附录A')
for x in L:
    n=NUM[x['doi']];title=html.unescape(re.sub('<[^>]+>','',x['title']));title=' '.join(title.split())
    p=para('',refs_end);p.paragraph_format.first_line_indent=Pt(0)
    st=OxmlElement('w:bookmarkStart');st.set(qn('w:id'),str(8000+n));st.set(qn('w:name'),f'exp_ref{n}');p._p.append(st)
    font(p.add_run(f'[{n}]'),9)
    en=OxmlElement('w:bookmarkEnd');en.set(qn('w:id'),str(8000+n));p._p.append(en)
    font(p.add_run(f' {x["authorString"]}. {title}[J]. {x["pubYear"]}. DOI:{x["doi"]}.'),9)
para('附录E　酵母、藻类与逆转录病毒扩展分析',heading=1,break_before=True)
para('E1　新增材料与未取得的序列',heading=2)
para('表E1列出实际进入分析的新增材料。每条序列的完整株系名、原始响应、长度、截取坐标和SHA-256见data/expansion_v2/added_sequences.tsv；全部输入FASTAs、原始JSON与筛选日志随仓库提供。下表坐标为原蛋白1-based闭区间。REXdb条目已经是RT域，不再根据完整多聚蛋白坐标截取。')
rows=list(csv.DictReader((R/'data/expansion_v2/added_sequences.tsv').open(encoding='utf8'),delimiter='\t'))
viral_labels={'HIV1_RT':'HIV-1 (HXB2)','MLV_RT':'MLV (Moloney)','RSV_RT':'RSV (Prague C)','HTLV1_RT':'HTLV-1 (ATK1)','PFV_RT':'PFV（条目旧名）'}
para('表E1　新增序列及RT截取区间').paragraph_format.keep_with_next=True
table(['物种或参照','类型／登录号','长度(aa)／原蛋白坐标'],[
[viral_labels.get(x['sequence_id'],' '.join(x['organism'].split()[:2])),x['module']+' '+x['accession'],x['length']+(' / '+x['coordinates_aa_1based'] if x['coordinates_aa_1based']!='[]' else '')] for x in rows],[5.6,4.4,5.8])
para('S. paradoxus在本次限定检索中未取得合适CENH3记录；团藻、小球藻和三角褐指藻仅取得H3对照。这些记录表示“本次未取得”，不表示该物种生物学上缺少CENH3。红藻新增序列按CME099C识别；未采用仅含“H3”关键词、实际是甲基转移酶的条目。藻类RT新增4条来自衣藻和团藻两个宿主，不能算作4个物种。')
para('E2　实际系统树',heading=2,break_before=True)
for name,caption in [
('histones_expanded','图E1　扩展CENH3/H3树。推断使用79条序列；仅在绘图时把36条H3折叠，保留43条CENH3。橙色为酵母，青色为藻类，星号标出新增序列。折叠不改变建树输入。'),
('RT_expanded','图E2　含5种逆转录病毒的RT树。56条序列，151个位点。病毒标签采用UniProt条目名称；它们仅为RT参照。蓝色为CRM，橙色为酵母Ty1/Ty3，青色为藻类，紫色为病毒。'),
('RT_cellular','图E3　排除病毒后重新比对和建树的敏感性分析。51条序列，221个位点；CRM分支仍可检出。两幅RT图的位点数、模型和比例尺不同，不直接比较其枝长大小。')]:
    p=doc.add_paragraph();p.paragraph_format.page_break_before=name!='histones_expanded';p.paragraph_format.space_after=Pt(2)
    p.add_run().add_picture(str(args.figures/(name+'.png')),width=Cm(15.2))
    p=para(caption);p.paragraph_format.first_line_indent=Pt(0)
para('E3　离线复现、版本与证据边界',heading=2,break_before=True)
para('在仓库ABC目录激活environment.yml所列环境后，运行以下命令。原始响应已缓存，分析阶段不需要重新访问UniProt或NCBI。重跑结果进入work目录；已发布基准结果位于results/reference和results/expansion_v2。不要覆盖两个基准目录。')
for cmd in ['python scripts/workflow.py verify','python scripts/workflow.py run --workspace work/reproduce --use-frozen-alignments','python scripts/workflow.py compare --workspace work/reproduce','python scripts/expand_analysis.py --out work/expansion_v2']:
    p=para(cmd);p.paragraph_format.first_line_indent=Pt(0)
    for r in p.runs:r.font.name='Consolas';r.font.size=Pt(8.5)
para('复现核验发现，原MAFFT多线程迭代会改变少量比对列；使用保存矩阵重建后，4个主要BLAST结果表逐字节一致，主要树的矩阵一致，但多线程bootstrap仍有数值差异：CENH3/H3由93.3/98变为93.3/97，动物CENH3由90.3/63变为90.3/55。原值和重跑值均保留在validation/reproduction，不以覆盖结果的方式掩盖差异。扩展分析固定了MAFFT迭代线程，仍不把短HFD树的深层枝当作稳定的物种关系。')
para('本项目没有新增测序项目，故不存在新申请的BioProject号。metadata/projects.tsv只填写原记录实际提供的项目号；新增UniProt/REXdb记录以蛋白登录号和库版本追溯，未推断项目号。数据库实操截图沿用已记录的真实页面及红框，不为扩展数据伪造人工点击截图。')
doc.core_properties.title='植物着丝粒重复来源与CENH3演化：含酵母、藻类和逆转录病毒扩展分析'
mapping={'00_原始文档':'docs/source_documents','01_数据':'data/inputs','02_代码':'scripts','03_分析':'results/reference','04_科研图':'figures','05_报告':'reports','06_核验':'validation/reference'}
for node in doc._element.xpath('.//w:t'):
    if node.text:
        for source,target in mapping.items():node.text=node.text.replace(source,target)
for section in doc.sections:
    footer=section.footer
    if not ''.join(p.text for p in footer.paragraphs).strip():
        p=footer.paragraphs[0];p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        font(p.add_run('— '),9)
        f=OxmlElement('w:fldSimple');f.set(qn('w:instr'),'PAGE');p._p.append(f)
        font(p.add_run(' —'),9)
out=args.out.resolve();out.parent.mkdir(parents=True,exist_ok=True);doc.save(out)
print('Saved',out,'new records',len(rows),'references',base_refs+len(L))
