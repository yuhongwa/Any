"""Build the integrated Chinese course paper from frozen evidence.

The manuscript contains one study, without a chronological revision narrative.
No analysis is rerun by this builder. Original documents remain untouched until
the rendered draft has passed the separate submission audit.
"""
from pathlib import Path
from collections import defaultdict,Counter
import argparse,ast,csv,json,re
from docx import Document
from docx.shared import Cm,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT,WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RTYPE

R=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,default=R/'work/course_paper_final.docx');args=parser.parse_args()
def load(p):return json.loads((R/p).read_text(encoding='utf8'))
H=load('data/expansion_v2/histones_expanded_manifest.json')
RT=load('data/expansion_v2/RT_expanded_manifest.json')
S=load('results/expansion_v2/expansion_summary.json')
HC=load('results/reference/hit_context/hit_context.json')
SAT={x['query']:x for x in load('results/reference/satellite_search_summary.json')}
M={x['name']:x for x in load('mega/04_MEGACC_results/comparison_summary.json')}
scope=load('results/reference/final_database_scope.json')
st=ast.parse((R/'scripts/35_build_polished_paper.py').read_text(encoding='utf8'))
BIB=ast.literal_eval(next(x.value for x in st.body if isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='REFS' for t in x.targets)))
BIB.update({
'candida':'Sanyal K, Baum M, Carbon J. Centromeric DNA sequences in the pathogenic yeast Candida albicans are all different and unique[J]. Proceedings of the National Academy of Sciences, 2004, 101(31): 11374–11379. DOI:10.1073/pnas.0404318101.',
'red_marker':'Maruyama S, Kuroiwa H, Miyagishima S, et al. Centromere dynamics in the primitive red alga Cyanidioschyzon merolae[J]. The Plant Journal, 2007, 49(6): 1122–1129. DOI:10.1111/j.1365-313X.2006.03024.x.',
'red_cen':'Kanesaki Y, Imamura S, Matsuzaki M, Tanaka K. Identification of centromere regions in chromosomes of a unicellular red alga, Cyanidioschyzon merolae[J]. FEBS Letters, 2015, 589(11): 1219–1224. DOI:10.1016/j.febslet.2015.04.009.',
'chlamy':'Liu D, Wang M, Gent JI, et al. Two CENH3 paralogs in the green alga Chlamydomonas reinhardtii have a redundantly essential function and associate with ZeppL-LINE1 elements[J]. The Plant Journal, 2025, 122(2): e70153. DOI:10.1111/tpj.70153.',
'retrovirus':'Mayer J, Blanco-Melo D, Coffin JM, et al. 2024 taxonomy update for the family Retroviridae[J]. Archives of Virology, 2025, 170: 164. DOI:10.1007/s00705-025-06353-y.',
'mega':'Kumar S, Stecher G, Suleski M, et al. MEGA12: Molecular Evolutionary Genetic Analysis Version 12 for Adaptive and Green Computing[J]. Molecular Biology and Evolution, 2024, 41(12): msae263. DOI:10.1093/molbev/msae263.'})
ORDER=[];MD=[]
doc=Document();sec=doc.sections[0]
sec.page_width=Cm(21);sec.page_height=Cm(29.7)
sec.top_margin=sec.bottom_margin=Cm(2.4);sec.left_margin=sec.right_margin=Cm(2.5)
sec.header_distance=Cm(1.0);sec.footer_distance=Cm(1.0)
def fmt(run,size=12,bold=False,east='宋体',italic=False):
    run.font.name='Times New Roman';run.font.size=Pt(size);run.bold=bold;run.italic=italic;run.font.color.rgb=RGBColor(0,0,0)
    rp=run._r.get_or_add_rPr();rp.rFonts.set(qn('w:eastAsia'),east)
    for k in ['asciiTheme','hAnsiTheme','eastAsiaTheme','cstheme']:
        rp.rFonts.attrib.pop(qn('w:'+k),None)
for name in ['Normal','Title','Heading 1','Heading 2','Heading 3','Caption']:
    style=doc.styles[name];style.font.name='Times New Roman';style.font.color.rgb=RGBColor(0,0,0)
    style.element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'宋体' if name=='Normal' else '黑体')
normal=doc.styles['Normal'];normal.font.size=Pt(12);normal.paragraph_format.line_spacing=1.5;normal.paragraph_format.space_after=Pt(0)
for name in ['Heading 1','Heading 2','Heading 3']:
    pf=doc.styles[name].paragraph_format;pf.keep_with_next=True;pf.space_before=Pt(10);pf.space_after=Pt(5);pf.line_spacing=1.2
footer=sec.footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
fmt(footer.add_run('— '),9);field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');footer._p.append(field);fmt(footer.add_run(' —'),9)
header=sec.header.paragraphs[0];header.alignment=WD_ALIGN_PARAGRAPH.CENTER;fmt(header.add_run('《实用生物信息技术》课程论文'),9)
def ref(p,key):
    if key not in ORDER:ORDER.append(key)
    n=ORDER.index(key)+1;r=p.add_run();fmt(r,9);r.font.superscript=True
    for typ in ['begin']:
        z=OxmlElement('w:fldChar');z.set(qn('w:fldCharType'),typ);r._r.append(z)
    z=OxmlElement('w:instrText');z.set(qn('xml:space'),'preserve');z.text=f' REF paper_ref_{n} \\h \\* MERGEFORMAT ';r._r.append(z)
    z=OxmlElement('w:fldChar');z.set(qn('w:fldCharType'),'separate');r._r.append(z)
    z=OxmlElement('w:t');z.text=f'[{n}]';r._r.append(z)
    z=OxmlElement('w:fldChar');z.set(qn('w:fldCharType'),'end');r._r.append(z)
def hyperlink(p,label,url,size):
    h=OxmlElement('w:hyperlink');h.set(qn('r:id'),p.part.relate_to(url,RTYPE.HYPERLINK,is_external=True))
    r=OxmlElement('w:r');pr=OxmlElement('w:rPr')
    fonts=OxmlElement('w:rFonts');fonts.set(qn('w:ascii'),'Times New Roman');fonts.set(qn('w:hAnsi'),'Times New Roman');fonts.set(qn('w:eastAsia'),'宋体');pr.append(fonts)
    color=OxmlElement('w:color');color.set(qn('w:val'),'000000');pr.append(color)
    sz=OxmlElement('w:sz');sz.set(qn('w:val'),str(int(size*2)));pr.append(sz)
    u=OxmlElement('w:u');u.set(qn('w:val'),'none');pr.append(u)
    r.append(pr);t=OxmlElement('w:t');t.text=label;r.append(t);h.append(r);p._p.append(h)
def inline(p,text,size=12):
    for part in re.split(r'(\[\[[a-zA-Z0-9_]+\]\])',text):
        if part.startswith('[['):ref(p,part[2:-2])
        elif part:
            for chunk in re.split(r'(https?://[^\s]+)',part):
                if chunk.startswith(('http://','https://')):hyperlink(p,chunk,chunk,size)
                elif chunk:fmt(p.add_run(chunk),size)
def para(text,size=12,indent=True,after=0,keep=False):
    p=doc.add_paragraph();pf=p.paragraph_format;pf.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
    pf.first_line_indent=Pt(size*2 if indent else 0);pf.space_after=Pt(after);pf.keep_with_next=keep
    if size<=10.5:pf.line_spacing=1.25
    inline(p,text,size)
    MD.append(text);return p
def heading(text,level=1,newpage=False):
    p=doc.add_paragraph(style='Heading '+str(level));p.paragraph_format.page_break_before=newpage
    fmt(p.add_run(text),14 if level==1 else 12,True,'黑体');MD.append('#'*(level+1)+' '+text);return p
def caption(text,keep=False):
    p=para(text,10,False,5,keep);p.paragraph_format.line_spacing=1.2;return p
def border(cell,side):
    tcpr=cell._tc.get_or_add_tcPr();b=tcpr.find(qn('w:tcBorders'))
    if b is None:b=OxmlElement('w:tcBorders');tcpr.append(b)
    z=OxmlElement('w:'+side);z.set(qn('w:val'),'single');z.set(qn('w:sz'),'5');z.set(qn('w:color'),'000000');b.append(z)
def table(headers,rows,widths,size=9):
    t=doc.add_table(rows=1+len(rows),cols=len(headers));t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=False
    for i,values in enumerate([headers]+rows):
        tr=t.rows[i]._tr;pr=tr.get_or_add_trPr();pr.append(OxmlElement('w:cantSplit'))
        if i==0:pr.append(OxmlElement('w:tblHeader'))
        for j,value in enumerate(values):
            c=t.rows[i].cells[j];c.width=Cm(widths[j]);c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.TOP
            p=c.paragraphs[0];p.paragraph_format.line_spacing=1.2;p.paragraph_format.space_before=Pt(3);p.paragraph_format.space_after=Pt(3)
            inline(p,str(value),size)
            if i==0:
                for r in p.runs:r.bold=True
                border(c,'top');border(c,'bottom')
            if i==len(rows):border(c,'bottom')
    MD.extend(['| '+' | '.join(headers)+' |','| '+' | '.join(['---']*len(headers))+' |']+['| '+' | '.join(map(str,row))+' |' for row in rows])
    return t
def fig(path,text,width=15.4,newpage=False):
    p=doc.add_paragraph();pf=p.paragraph_format;pf.page_break_before=newpage;pf.alignment=WD_ALIGN_PARAGRAPH.CENTER;pf.line_spacing=1;pf.space_after=Pt(2);pf.keep_with_next=True
    p.add_run().add_picture(str(R/path),width=Cm(width));caption(text);MD.append(f'![{text}](../{path})')
def support(name,key):return '/'.join(f'{v:g}' for v in S['analyses'][name]['splits'][key]['support'])
def species(x):
    name=' '.join(x['organism'].split()[:2]);return {'Brassica campestris':'Brassica rapa','Physcomitrella patens':'Physcomitrium patens'}.get(name,name)
def group(x):
    code=x['id'].split('_')[0]
    if x['group'] in ['Fungi','Yeast']:return '酵母'
    if x['group']=='Animal':return '动物'
    if x['group']=='Alveolate':return '囊泡虫'
    if code in ['Cre','Vca','Cva']:return '绿藻'
    if code=='Cme':return '红藻'
    if code=='Ptr':return '硅藻'
    return '陆地植物'
species_rows=defaultdict(lambda:defaultdict(list))
for x in H:species_rows[(group(x),species(x))][x['kind']].append(x['accession'])
assert len(species_rows)==44 and sum(bool(v['CENH3']) for v in species_rows.values())==41

# The title and abstract are distilled from the completed results.
for text,size in [('植物着丝粒重复序列的转座子关联',17),('与CENH3的跨真核比较',17)]:
    p=doc.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.space_after=Pt(3);p.paragraph_format.line_spacing=1.2;fmt(p.add_run(text),size,True,'黑体')
MD.append('# 植物着丝粒重复序列的转座子关联与CENH3的跨真核比较')
para('摘要：着丝粒能够维持染色体稳定分离，其DNA组成却在物种间差异很大。为考察植物着丝粒重复与反转录转座子的关系，本研究结合数据库相似性搜索、元件结构定位和系统发生分析，比较小麦族pBs301、玉米CRM4TR类候选重复及三种代表性卫星，并对44种真核生物的79条组蛋白和56条RT结构域建树。pBs301与CRW元件Gag N端编码区具有核酸及翻译层面的相似性；玉米候选重复的部分区段对应CRM的LTR与非翻译区；CEN180的匹配则位于Ale元件的侧翼。不同匹配位置表明，卫星命中转座子记录并不必然意味着卫星由该元件内部产生。RT树中CRM形成可辨识分支，排除病毒后仍保留；组蛋白树能够区分CENH3与H3，但未稳定恢复远缘类群关系。结果支持部分植物串联重复与LTR元件存在可追溯的序列联系，尚不足以解释真核着丝粒的统一起源。',10.5,False,6)
para('关键词：着丝粒；卫星DNA；LTR反转录转座子；逆转录酶；CENH3；系统发生分析',10.5,False,7)

heading('1　研究背景')
para('拟南芥、水稻和玉米都依靠着丝粒完成染色体分离，主要着丝粒卫星却分别属于CEN180、CentO和CentC家族。功能相近而DNA序列快速更替，构成了着丝粒研究中的一个基本问题：承担同一功能的染色体区域，为什么能够由不同序列组成？[[naish]][[chengz]][[ananiev]][[henikoff]]着丝粒组蛋白H3变体CENH3在植物中标记着丝粒染色质，动物中的对应名称为CENP-A；因此，研究DNA来源还需要同时考虑这一蛋白标记。[[talbert]]')
para('LTR反转录转座子是追踪植物重复序列来源的重要线索。CRM等谱系常见于着丝粒附近，但“富集在同一区域”与“具有序列衍生关系”需要分别检验。[[neumann11]]小麦族pBs301和玉米CRM4TR已被报道与Ty3/gypsy元件有关，适合用于检验能否找回已知关系，并确定重复单元对应元件的哪一部分。[[cheng03]][[sharma]]相反，转座子也可能插入既有卫星阵列，使卫星与一条转座子记录的侧翼发生匹配。仅依据BLAST命中或E值，很难区分这两种情形。')
para('酵母和藻类提供了不同的着丝粒背景。白色念珠菌各染色体的着丝粒序列彼此独特，红藻Cyanidioschyzon merolae的CENH3结合区也不依赖共同的重复单元；衣藻的CENH3则被报道与非LTR的ZeppL-LINE1元件关联。[[candida]][[red_cen]][[chlamy]]这些例子提示，蛋白标记的保留与DNA重复的更替未必遵循同一过程。病毒不具有本研究讨论的细胞着丝粒，但其RT可作为逆转录元件的蛋白域参照。')
para('本研究围绕三个问题展开：代表性植物重复能否匹配LTR元件，匹配位于编码区、LTR还是侧翼；CRM在植物、酵母、藻类及病毒RT比较中是否保持可辨识的分支；CENH3的保守折叠域能否区分CENH3与H3，并恢复不同真核类群之间的关系。核酸分析用于追踪局部序列联系，蛋白分析用于比较跨物种同源域，二者不拼接为同一套系统树。')

heading('2　材料与方法')
heading('2.1　序列来源与取样',2)
para('核酸查询共14条，其中13条为生物材料，1条为技术阳性对照。生物材料包括pBs301及同家族克隆、玉米CRM4TR类候选重复、拟南芥CEN180、水稻CentO及玉米CentC；同一家族的克隆和共识不作为独立起源事件计数。AB088402.1为301 nt，精确对应AB088401.1的783–1083位；原克隆注释的783–1087位重复区长305 nt，二者分别保留。玉米候选共识从BAC AC213669.6的串联阵列用TRF获得，长1369 nt；它是重新识别的候选序列，并非直接取得的原论文完整单体。[[trf]]')
para(f'本地核酸检索库含{scope["nucleotide_records"]:,}条记录、{scope["nucleotide_bp"]:,} bp，蛋白域库含{scope["protein_domains"]:,}条记录，主体为REXdb Viridiplantae v4.0，并包含核酸检索所需的整理参照。[[rexdb]]REXdb的谱系分类和宿主来源表与序列库配套使用；真菌和鱼类RT参照另结合GyDB记录核对。[[gydb]]数据库入口和登录号见附录A、B。')
counts=[]
for g in ['陆地植物','绿藻','红藻','硅藻','酵母','动物','囊泡虫']:
    rows=[v for (gg,sp),v in species_rows.items() if gg==g]
    counts.append([g,len(rows),sum(len(v['CENH3']) for v in rows),sum(len(v['H3']) for v in rows)])
caption('表1　组蛋白取样范围',True);table(['类群','物种数','CENH3序列数','H3序列数'],counts+[['合计',44,43,36]],[4.3,3.3,4.2,4.2],10)
para('组蛋白共79条，来自44种真核生物，其中41种有纳入的CENH3，团藻、小球藻和三角褐指藻仅有H3对照。藻类在这里按取样对象分组，不视为单一系统发生类群。红藻M1UPI1依据CYME_CME099C基因名、275 aa长度和原始功能研究确认为CENH3，不能只按条目中的“H3 variant”名称判定。[[red_marker]]大麦和森林黑麦保留两个CENH3副本；株系名及旧分类名统一后按物种去重。')
para('RT共56条，包括8个植物LTR谱系的40条、真菌与鱼类参照5条、酵母Ty1/Ty3各1条、衣藻和团藻共4条，以及HIV-1、MLV、RSV、HTLV-1和PFV的5条病毒参照。病毒和Ty1/Ty3的RT按UniProt条目注释坐标从完整蛋白截取，REXdb序列直接使用已注释的域；病毒名称采用条目及株系名称，不自动等同于更新后的ICTV物种名。[[retrovirus]]')

heading('2.2　数据库检索与元件结构定位',2)
para('使用BLAST+ 2.12.0做本地相似性搜索。[[blast]]BLASTN阈值为E≤10⁻⁵，分别开启和关闭DUST；BLASTX阈值为E≤10⁻³，并以cereba RT编码区的300 nt片段作技术阳性。注释核对时，13条酵母及藻类组蛋白查询对照66条整理的组蛋白参照，11条酵母、藻类及病毒RT查询对照完整REXdb蛋白域库；BLASTP均使用SEG，阈值E≤10⁻⁵。在线NCBI的core_nt结果仅用于记录核验，不混入本地库的命中计数。')
para('对代表性核酸目标，先根据记录两端的同向重复推定LTR边界，再在正链三个读码框内寻找以ATG起始的最长ORF，并用TBLASTN回贴REXdb蛋白域。将BLASTN坐标放回这套结构，判断匹配发生在LTR、非翻译区、预测编码区还是元件侧翼。结构边界来自序列推断，不能替代基因表达或蛋白功能证据。')
para('pBs301按三个读码框翻译后，与CRW预测Gag N端进行Smith–Waterman比对，使用BLOSUM62、缺口开放11和延伸1；以原碱基组成随机打乱100次的序列作为背景对照，种子为20261211。核酸局部比对采用EMBOSS Water，EDNAFULL矩阵、缺口开放10和延伸0.5；点阵图用于检查连续匹配与串联结构。[[emboss]]')

heading('2.3　多序列比对与系统发生分析',2)
para('蛋白序列以MAFFT 7.505的L-INS-i策略比对，迭代部分设--threadit 0，再以trimAl 1.5.1的automated1修剪。[[mafft]][[trimal]]组蛋白N端在远缘物种间差异较大，因此以人H3.1的45–135位为锚定区提取HFD，最终保留89列。含病毒RT比对保留151列；去掉5条病毒参照后重新比对和修剪，保留221列，用于检查远缘参照对CRM分支的影响。')
para('使用IQ-TREE 2.4.0构建最大似然树，由ModelFinder按BIC选择模型。[[iqtree]][[mf]]分别执行1000次UFBoot和1000次SH-aLRT，并启用-bnni，种子为20261212。[[ufb]][[shalrt]]文中双值支持度均按SH-aLRT/UFBoot顺序书写，以80/95为相应的参考阈值。支持度先按无根树的二分割读取；显示时改变根的位置不用于确定演化先后。')
para('另用MEGA-CC 12.0.15做邻接法（NJ）对照：蛋白采用Poisson距离，小麦7条同源DNA片段采用p距离，均设1000次常规bootstrap和Complete deletion。[[mega]]完全删除缺口后，组蛋白与RT分别剩79列和90列，DNA保留195列。该对照同时改变推断方法和缺口处理，不能据此单独评价NJ与最大似然的优劣；常规bootstrap也不与UFBoot直接等同。')

heading('3　结果')
heading('3.1　同为转座子命中，对应的结构位置不同',2)
pos=sum(v['blastn_subjects_dust_on']>0 for k,v in SAT.items() if not k.startswith('Technical_'))
para(f'13条生物查询中，{pos}条在本地BLASTN检索中有命中。小麦族pBs301及相关克隆主要匹配CRW，玉米候选重复匹配CRM，CEN180匹配一条Ale记录；CentO克隆、其共识及CentC没有达到阈值的命中（表2）。这些结果分属不同家族的内部查询比较，不能把命中条数作为独立演化事件数。')
caption('表2　代表性核酸查询的最佳BLASTN匹配',True)
table(['查询','目标记录','HSP长度／一致度','E值','结构位置'],[
['pBs301（301 nt）','CRW，REXdb_ID12015','288 bp／80.208%','1.57×10⁻⁷²','Gag N端预测编码区'],
['玉米候选重复（1369 nt）','CRM，REXdb_ID11380','642 bp／76.791%','1.69×10⁻¹²⁴','LTR及非翻译区'],
['CEN180（178 nt）','Ale，REXdb_ID34','165 bp／78.182%','2.33×10⁻²⁹','LTR外侧的侧翼'],
['CentO、CentC','无阈值内命中','—','—','—']],[3.0,3.4,3.3,2.8,3.5],9)
caption('注：DUST开启；HSP为最高分局部匹配，不表示全长覆盖。命中坐标均针对相应REXdb记录。')
para('pBs301的最佳HSP覆盖查询14–301位，在CRW上位于2284–2544位，落在预测gag-pol ORF内部。翻译比对中，100个比对列有68个残基相同，得分323；100条碱基打乱对照的最高分为46。对应区段位于Gag N端，而REXdb保守GAG域从第182位氨基酸才开始。这一位置差异解释了为何核酸及翻译比对能检出联系，而对保守域库的BLASTX为阴性。pBs301的翻译序列含一个终止符，因此上述结果支持序列同源，不能据此认为卫星仍编码功能性Gag。')
para('玉米候选重复的最佳HSP只覆盖查询的46.3%，并非全长匹配。多条HSP将候选单元的不同部分对应到CRM的LTR及紧邻的非翻译区，但全库合并匹配后仍有249 nt未被覆盖。结果与文献提出的LTR–UTR关联相符，尚未重现原论文对完整单体与亲本的高一致性关系。CRM4TR在原研究中位于周着丝粒区，不能将本候选重复直接作为功能着丝粒的金标准。[[sharma]]')
para('CEN180的两段匹配分别落在Ale记录3–158位和5945–6108位，均在推定LTR边界之外。匹配因此更符合宿主侧翼序列被一并收入转座子记录的情形，不能作为CEN180由Ale内部衍生的证据。拟南芥着丝粒中转座子与卫星阵列相互嵌套的组装结果，也说明解释命中时需要保留元件边界。[[wlod]]')
para('13条生物查询在BLASTX中均未命中，RT技术对照则被检出。以pBs301为例，DUST关闭后目标记录数由1增至36，但许多匹配局限于低复杂度区段。过滤开关会改变命中数量；是否支持同源联系，还取决于覆盖范围与结构位置。')
fig('figures/图1_重复序列在元件中的位置.png','图1　重复序列与LTR元件的局部关系。a，元件的预测LTR、ORF及蛋白域，红框为BLASTN匹配；b，pBs301与CRW的10-mer点阵；c，翻译序列与Gag N端的匹配；d，玉米候选单元各区段对应的位置；e，BAC原始区段的自身点阵。图中边界为计算推定，不能单凭ORF位置认定编码功能。')

heading('3.2　CRM分支在不同RT取样下保留',2)
para(f'56条RT的最优模型为{S["analyses"]["RT_expanded"]["model"]}，CRM的6条参照共同成支，支持度为{support("RT_expanded","CRM")}（图2）。这6条参照来自不同种子植物，说明本次取样中的CRM能够依据RT域与其他谱系区分；它并不表示所有CRM拷贝都定位在功能着丝粒。')
para(f'排除病毒后，51条RT重新比对的最优模型为LG+G4，CRM支持为{support("RT_cellular","CRM")}，分支仍被恢复（附录图C1）。这项对照使CRM的区分不依赖病毒参照的存在。与此同时，共享位点由151列变为221列，表明远缘序列会影响能够用于推断的同源位置。')
para(f'5条病毒RT在最大似然树中共同成支，支持为{support("RT_expanded","Retroviruses")}；但MEGA NJ对照中的常规bootstrap为78.18%。两者还伴随151列与90列的位点差异，因此这里不能只把支持度变化归于建树算法。病毒与LTR元件共享RT同源域，并不足以判断某一现存病毒是植物元件或着丝粒的直接祖先。')

heading('3.3　CENH3与H3可区分，远缘分支次序仍不稳定',2)
para('79条组蛋白的HFD比对保留89列，最优模型为Q.insect+G4。43条CENH3与36条H3形成可区分的两组，分支支持为97.5/97（图3）。MEGA NJ在进一步删除含缺口列后也恢复该分割，常规bootstrap为93.5%。两种方法共同支持这批序列中CENH3与H3的区分，但尚不能用短HFD准确重建所有宿主类群的关系。')
para('6种酵母CENH3没有形成单一分支，红藻、绿藻及其他远缘序列之间的关系也没有稳定解决。相似性搜索同样提示了注释的困难：红藻CENH3 M1UPI1在参照组蛋白库中的最高分命中是大麦H3，101 aa比对的一致度为66.337%，E=7.34×10⁻⁴⁶。最高分命中反映保守域相似性，不能替代基因信息和功能研究来认定CENH3。')
caption('表3　最大似然分析与MEGA NJ对照',True)
table(['数据与方法','实际使用位点','主要分支','支持度'],[
['HFD，最大似然','89','CENH3/H3','97.5/97'],
['HFD，NJ','79','CENH3/H3','93.5%'],
['含病毒RT，最大似然','151','CRM；病毒参照','98.1/99；99.3/100'],
['含病毒RT，NJ','90','CRM；病毒参照','98.5%；78.18%'],
['无病毒RT，最大似然','221','CRM','94.8/100']],[4.5,2.6,3.7,5.2],9.5)
caption('注：双值为SH-aLRT/UFBoot；百分比为MEGA常规bootstrap。模型、缺口处理和有效位点均可能不同，不作单一因素的算法优劣比较。')
fig('figures/paper_final/RT_expanded.png','图2　56条RT结构域的最大似然树。基于151个位点，LG+R5模型。蓝色为CRM，橙色为酵母Ty1/Ty3，青色为藻类RT，紫色为病毒参照；主要分支支持见图下注。展示根不代表演化方向。',newpage=True)
fig('figures/paper_final/histones_expanded.png','图3　44种真核生物79条组蛋白的HFD最大似然树。基于89个位点，Q.insect+G4模型。36条H3仅在显示时折叠，推断仍使用全部序列；橙色为酵母，青色为藻类。根置于CENH3/H3分割处仅为展示。',newpage=True)

heading('4　讨论',newpage=True)
heading('4.1　追踪重复来源，首先要解释匹配位置',2)
para('三组核酸阳性结果说明，相似性搜索必须与元件结构一起解读。pBs301的联系涉及预测编码区，玉米候选涉及LTR及非翻译区，CEN180则主要对应元件侧翼。它们都能产生显著的BLASTN命中，却不支持同一种形成过程。前两类为重复与元件内部区段的联系提供线索，后一类则要求考虑转座子插入已有卫星阵列的解释。')
para('检索库的组成同样会改变结论。REXdb保守域库适合元件分类，但不覆盖完整多聚蛋白；pBs301对应的Gag N端正好位于保守GAG域之外。因此，BLASTX阴性只说明在该库和阈值下没有检出匹配，不能单独否定编码区来源。反过来，翻译相似性和预测ORF位置也不能证明卫星具有当前编码功能，或直接确定从元件到卫星的历史方向。')
para('玉米案例仍缺少完整亲本与重复单元的连续对应。最佳局部匹配较强，但不能用其一致度替代完整单元的一致度。后续应在同一基因组中取得候选阵列和可能的亲本拷贝，比较单体边界、连接处与插入关系，再讨论形成方向；当前结果不用于估计所有植物卫星的转座子来源比例。')
heading('4.2　重复序列的来源不等于着丝粒功能的来源',2)
para('CENH3/H3分割与DNA组成的差异可以同时存在。白色念珠菌和红藻的研究表明，功能着丝粒并不一定依赖共同卫星；衣藻关联的ZeppL-LINE1又属于非LTR元件。[[candida]][[red_cen]][[chlamy]]因此，植物中某个重复家族与CRM的联系，不能直接推广为所有真核着丝粒的共同起源。本研究没有重新分析ChIP数据，文献中的功能定位仅用于解释背景和核对注释。')
para('RT树与HFD树也回答不同层面的问题。前者比较逆转录元件的保守蛋白域，后者比较着丝粒组蛋白家族，二者均为基因或蛋白域树。短HFD、谱系间速率差异和不完整的副本取样，使远缘枝次序对方法较敏感。酵母没有聚成单支，并不等于CENH3独立起源；病毒参照形成分支，也不等于病毒产生了细胞着丝粒。要讨论起源，需要更密集的同源取样、可靠物种树以及基因组结构证据相互约束。')

heading('5　结论与课程学习体会')
para('核酸检索支持pBs301与CRW编码区、玉米候选与CRM LTR–UTR的部分联系，而CEN180主要匹配元件侧翼。RT和HFD树分别保留CRM及CENH3/H3分割，远缘分支仍不稳定。现有结果解释的是具体序列的联系，尚未建立真核着丝粒的统一起源。')
para('课程分析中，局部匹配的覆盖、元件边界和有效比对位点都直接影响结论。后续研究应在同一基因组内追踪重复阵列与亲本拷贝，再结合CENH3占据判断其功能。相似性搜索、比对与建树相互核对后，才能判断证据支持到哪一层。')

# References follow first citation order, with working black superscript REF fields.
heading('参考文献')
for n,key in enumerate(ORDER,1):
    p=doc.add_paragraph();pf=p.paragraph_format;pf.line_spacing=1.2;pf.space_after=Pt(5);pf.left_indent=Cm(.8);pf.first_line_indent=Cm(-.8)
    start=OxmlElement('w:bookmarkStart');start.set(qn('w:id'),str(3000+n));start.set(qn('w:name'),f'paper_ref_{n}');p._p.append(start)
    fmt(p.add_run(f'[{n}]'),10)
    end=OxmlElement('w:bookmarkEnd');end.set(qn('w:id'),str(3000+n));p._p.append(end)
    prefix,doi=BIB[key].rsplit('DOI:',1)
    fmt(p.add_run(' '+prefix),10);hyperlink(p,'DOI:'+doi.rstrip('.'),'https://doi.org/'+doi.rstrip('.'),10);fmt(p.add_run('.'),10)
    MD.append(f'[{n}] {BIB[key]}')

heading('附录A　取样物种与序列记录',newpage=True)
para('表A1按物种列出全部组蛋白输入。表内“未纳入”仅表示本研究没有使用该类型记录，不表示该物种缺少相应基因；Brassica campestris按Brassica rapa汇总，Physcomitrella patens按Physcomitrium patens汇总。完整株系名称和序列保留在数据清单。',10.5,False)
gorder=['陆地植物','绿藻','红藻','硅藻','酵母','动物','囊泡虫']
caption('表A1　44种真核生物的组蛋白记录',True)
table(['类群','物种','CENH3登录号','H3登录号'],[[g,sp,', '.join(v['CENH3']) or '未纳入',', '.join(v['H3']) or '未纳入'] for (g,sp),v in sorted(species_rows.items(),key=lambda z:(gorder.index(z[0][0]),z[0][1]))],[1.8,5.2,4.5,4.5],9)
heading('A2　核酸输入与RT参照',2)
para('13条生物核酸查询及技术对照的登录号、截取依据、长度见data/inputs/satellite_manifest.json，实际序列见satellite_queries.fna。301 nt的pBs301、305 nt的注释重复区和1087 nt的所在克隆分别保留；不能将三个长度当作不同物种的独立重复单元。',10.5,False)
caption('表A2　酵母及病毒RT的截取坐标',True)
labels={'Sc_Ty1_RT':'酵母Ty1','Sc_Ty3_RT':'酵母Ty3','HIV1_RT':'HIV-1 (HXB2)','MLV_RT':'MLV (Moloney)','RSV_RT':'RSV (Prague C)','HTLV1_RT':'HTLV-1 (ATK1)','PFV_RT':'PFV'}
rr=[x for x in RT if 'coordinates_aa_1based' in x]
table(['参照','蛋白登录号','坐标（aa，闭区间）','RT长度（aa）'],[[labels[x['id']],x['accession'],'–'.join(map(str,x['coordinates_aa_1based'])),len(x['sequence'])] for x in rr],[4.4,3.8,4.4,3.4],10)
para('其余RT的完整56条清单见data/expansion_v2/RT_expanded_manifest.json。藻类4条域来自衣藻与团藻两个宿主，不计作4个物种。衣藻第二CENH3副本未纳入，团藻、小球藻和三角褐指藻仅提供H3对照。',10.5,False)

heading('附录B　数据库检索与下载操作',newpage=True)
caption('表B1　数据库用途与检索入口',True)
table(['数据库','用途','检索与核对事项'],[
['NCBI Nucleotide\nhttps://www.ncbi.nlm.nih.gov/nuccore/','核酸记录、BAC和重复克隆','按登录号检索；记录版本、FEATURES坐标与FASTA。'],
['NCBI Protein\nhttps://www.ncbi.nlm.nih.gov/protein/','RefSeq等蛋白记录','同时核对物种、基因名、蛋白长度；不能仅依据模糊标题。'],
['UniProtKB\nhttps://www.uniprot.org/','组蛋白及病毒/酵母多聚蛋白','保存条目JSON、FASTA和RT feature；有无审核状态分别记录。'],
['REXdb\nhttps://github.com/repeatexplorer/rexdb','LTR蛋白域、对应核酸和宿主分类','使用v4.0配套文件；核酸Git LFS指针不是实际序列文件。'],
['GyDB\nhttps://gydb.org/','逆转录元件参照注释','结合关联GenBank记录核对蛋白域与宿主。']],[4.7,3.8,7.5],9)
para('下列图片为保存的真实数据库页面，红框用于标示关键字段。页面布局可能随网站更新而变化；复现分析应使用已保存的记录与版本，而非假设当前检索排名不变。',10.5,False)
for fn,text in [
('08_NCBI记录与下载入口','图B1　NCBI Protein记录。核对拟南芥CENH3的登录号NP_563627.1、物种与HTR12基因信息，再查看FASTA。'),
('26_UniProt审核与物种信息','图B2　UniProtKB的人CENP-A记录P49450。检查物种、审核状态和长度，保存条目及FASTA。'),
('14_REXdb真实文件列表','图B3　REXdb文件列表。蛋白域库、核酸库、谱系表与宿主来源表配套使用。'),
('28_NCBI_BLAST真实结果概览','图B4　AB088402.1的NCBI网页BLAST结果。自匹配与所在克隆的匹配用于记录核验，不计作新的同源起源事件。')]:
    fig('figures/数据库实操/'+fn+'_annotated.png',text,14.8,newpage=fn in ['08_NCBI记录与下载入口','14_REXdb真实文件列表'])

heading('附录C　分析参数、文件与MEGA操作',newpage=True)
caption('表C1　核心分析参数',True)
table(['步骤','软件与版本','设置'],[
['串联重复识别','TRF 4.10.0rc2','2 7 7 80 10 50 2000'],
['核酸相似性','BLAST+ 2.12.0','blastn E≤10⁻⁵，DUST开/关；blastx E≤10⁻³。'],
['多序列比对','MAFFT 7.505','L-INS-i；--thread 2 --threadit 0 --localpair --maxiterate 1000。'],
['修剪','trimAl 1.5.1','-automated1；HFD先按人H3.1第45–135位锚定。'],
['最大似然','IQ-TREE 2.4.0','MFP/BIC；1000 UFBoot；1000 SH-aLRT；-bnni；2线程；种子20261212。'],
['邻接法','MEGA-CC 12.0.15','蛋白Poisson、DNA p-distance；Complete deletion；1000次Standard Bootstrap。']],[3.0,4.2,8.8],9.5)
para('全部序列、原始数据库响应、比对矩阵、树、命令日志及SHA-256见项目仓库：https://github.com/yuhongwa/Any/tree/master/ABC 。本研究使用公开数据，没有新产生的测序项目号；metadata/projects.tsv仅列来源记录确实提供的BioProject或BioSample。',10.5,False)
caption('表C2　可复现文件位置',True)
table(['内容','相对项目根目录的路径'],[
['原始记录与核酸查询','data/inputs/；metadata/accessions.tsv'],
['79条组蛋白与56条RT','data/expansion_v2/；added_sequences.tsv'],
['BLAST及元件定位','results/reference/blast/；results/reference/hit_context/；results/expansion_v2/blast/'],
['最大似然比对与树','results/expansion_v2/*.trim.faa、*.treefile、*.ufboot、*.iqtree'],
['MEGA输入与结果','mega/01_raw_sequences/；02_alignments/；04_MEGACC_results/'],
['环境与文件核验','environment.yml；metadata/software.tsv；metadata/files.sha256.tsv']],[4.0,12.0],9)
para('在项目根目录激活分析环境后，可按以下顺序重算。第一条只核对冻结文件；第二、三条重新进行建树与BLASTP；输出置于work目录。完整的核酸检索流程与数据库解压见docs/REPRODUCING.md。',10.5,False)
for line in ['python scripts/workflow.py verify','python scripts/expand_analysis.py --out work/paper','python scripts/expansion_search.py --out work/paper/blast','python scripts/expand_figures.py --analysis work/paper --out work/fig --integrated']:
    p=para(line,9,False);p.paragraph_format.line_spacing=1.15
    p.paragraph_format.alignment=WD_ALIGN_PARAGRAPH.LEFT
    for r in p.runs:r.font.name='Consolas'
heading('C2　用MEGA查看和重做结果',2)
para('记事本可打开01_raw_sequences中的.fasta.txt；MEGA导入同名.fasta时，蛋白选Protein，核酸选DNA。02_alignments中的.meg已完成比对，可直接选择Phylogeny → Construct/Test Neighbor-Joining Tree，采用表C1参数。NJ与ML树分别位于04_MEGACC_results和03_IQTREE_trees，使用Tree Explorer的Display Newick Tree from File导入。',10.5,False)
para('MEGA原始支持度为0–1比例，bootstrap_percent.nwk仅改为百分比展示；常规bootstrap与UFBoot分开解释，共识树只用于查看拓扑。复跑可能有支持度末位差异，应结合保存矩阵与命令日志核对。',10.5,False)
fig('figures/paper_final/RT_cellular.png','图C1　排除病毒后重新比对的51条RT最大似然树。221个位点，LG+G4模型；CRM分支支持为94.8/100。它是改变取样后的分析，不直接与含病毒树的枝长比较。',newpage=True)

doc.core_properties.title='植物着丝粒重复序列的转座子关联与CENH3的跨真核比较'
doc.core_properties.subject='实用生物信息技术课程论文'
doc.core_properties.author='';doc.core_properties.last_modified_by=''
doc.core_properties.comments=''
out=args.out.resolve();out.parent.mkdir(parents=True,exist_ok=True);doc.save(out)
md='\n\n'.join(MD)
for key in ORDER:md=md.replace('[['+key+']]',f'[{ORDER.index(key)+1}]')
(R/'docs/course_paper_final.md').write_text(md,encoding='utf8')
(R/'work/course_paper_build.json').write_text(json.dumps(dict(output=str(out),references=len(ORDER),reference_keys=ORDER,tables=len(doc.tables),figures=len(doc.inline_shapes),characters=len(md),histone_species=len(species_rows),CENH3_species=sum(bool(v['CENH3']) for v in species_rows.values())),indent=2),encoding='utf8')
print('Saved',out,'references',len(ORDER),'figures',len(doc.inline_shapes),'tables',len(doc.tables))
