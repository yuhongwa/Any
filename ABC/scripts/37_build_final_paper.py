"""课程论文定稿：在打磨版（35）基础上改写作风格——方法简述、结果少罗列数字、篇幅压缩。
复用 35 的数据读取、排版函数和附录；正文在此重写。
输出：reports/pku26gXr3_课程论文_定稿.docx
"""
import os
from pathlib import Path
import sys
SRC = (Path(__file__).resolve().parent / '35_build_polished_paper.py').read_text(encoding='utf8')
HEAD = SRC[:SRC.index('# ───────────────────────── 题名与摘要')]
APP = SRC[SRC.index('# ═════════════════════════ 附录'):]
HEAD = HEAD.replace("OUT = O / 'pku26gXr3_课程论文_打磨版.docx'", "OUT = O / 'pku26gXr3_课程论文_定稿.docx'")
exec(compile(HEAD, '35_head', 'exec'))

PB = (SEARCH['Wheat_AB088402']['subject_start'], SEARCH['Wheat_AB088402']['subject_end'])
COD = ((PB[0] - pos['ORF'][0]) // 3 + 1, (PB[1] - pos['ORF'][0]) // 3 + 1)
GAG0 = HC['CRW_gag_domain_start_aa']
W1 = wclones['Wheat_AB088402']


def center(text, size, bold=False, east='黑体', after=4):
    p = doc.add_paragraph(); p.paragraph_format.alignment = C; p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.line_spacing = 1.3
    r = p.add_run(text); set_font(r, size, bold, east); return p


def labeled(label, text, size=9.5):
    p = doc.add_paragraph(); pf = p.paragraph_format; pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf.line_spacing = 1.35; pf.space_after = Pt(4); pf.left_indent = Cm(.6); pf.right_indent = Cm(.6)
    r = p.add_run(label); set_font(r, size, True, '黑体'); add_runs(p, text, size); return p


# ───────────────────────── 题名与摘要 ─────────────────────────
center('《实用生物信息技术》课程论文', 11, False, '宋体', after=10)
center('植物着丝粒串联重复的转座子来源与CENH3演化', 17, True, after=4)
center('——基于序列相似性搜索、比对与系统发生分析', 12, False, '黑体', after=10)
center('姓名：__________　学号：__________　分组：pku26gX　　2026年12月', 10.5, False, '宋体', after=14)
labeled('摘要：', (
    '着丝粒的功能在真核生物中高度保守，它的DNA序列却在物种间快速更替。植物中已有少数着丝粒串联重复被报道源自LTR反转录转座子，'
    '但重复单元取自元件的哪一段，尚缺少逐例比较。本文选取小麦族pBs301、玉米CRM4TR两个已报道案例，以及拟南芥、水稻和玉米的三种主要着丝粒卫星，'
    '在REXdb植物转座子库中做相似性搜索，并把命中放回元件结构中定位；同时用逆转录酶（RT）结构域和CENH3构建跨真核系统树。'
    f'结果显示，pBs301来自CRW元件Gag蛋白N端的编码序列，翻译后与Gag的N端{W1["identical"]}%相同；玉米重复单元由CRM的LTR和下游非翻译区构成；'
    'CEN180与Ale元件的相似来自元件插入位点的侧翼；CentO和CentC没有可检出的转座子同源。'
    'RT树中CRM自成一支并跨越裸子植物与被子植物；CENH3可以与常规H3分开，被子植物CENH3聚为一支，界间关系受组蛋白折叠域位点数限制而未能解决。'
    '转座子至少可以通过编码区和LTR-非翻译区两种区段为着丝粒提供重复序列；由于REXdb保守域库不含Gag N端，检验编码区来源需要使用完整的多聚蛋白。'))
labeled('关键词：', '着丝粒；卫星DNA；LTR反转录转座子；CRM；CENH3；系统发生分析')
assert W1['aln_len'] == 100

# ───────────────────────── 一、研究背景 ─────────────────────────
H('一、研究背景')
P('着丝粒负责在细胞分裂时把姐妹染色单体拉向两极，这项功能几乎为所有真核生物所共有，承载它的DNA却变化极快。'
  '拟南芥、水稻和玉米的着丝粒分别以约178 bp的CEN180、155 bp的CentO和156 bp的CentC卫星为主，近缘物种之间的着丝粒卫星常常已经无法比对'
  + c('naish', 'chengz', 'ananiev') + '。功能保守而序列多变，被称为“着丝粒悖论”' + c('henikoff') + '。'
  '着丝粒的位置主要由表观标记决定：组蛋白H3变体CENH3（动物中称CENP-A）取代常规H3装配成着丝粒核小体，再招募动粒蛋白' + c('talbert') + '。')
P('植物着丝粒中还富集一类LTR反转录转座子，即Ty3/gypsy超家族chromovirus支系中的CRM（小麦中的同类元件称CRW），'
  '它们被认为借助整合酶末端的染色质结合结构域优先插入着丝粒' + c('neumann11', 'gorinsek') + '。卫星与转座子长期共处一地，'
  '已有两个案例显示前者可以由后者产生：小麦族的pBs301被报道源自一个Ty3/gypsy元件的“一部分”' + c('cheng03') + '，'
  '玉米的CRM4TR单元则取自CRM元件的LTR及其下游非翻译区（UTR），长约1370 nt' + c('sharma') + '。取自哪一段会影响后续的研究方法。'
  '来自gag、pol等编码区的重复，即使核酸已经分化，仍可能在蛋白水平被识别；来自LTR或UTR的重复只能依靠核酸相似性追踪。'
  '到更多物种中寻找卫星来源时，这决定了应当使用哪种检索策略。')
P('我的课题研究被子植物着丝粒的起源与演化，其中一个工作假设是：部分卫星家族由LTR反转录转座子的内部区段串联扩增而来。'
  '本报告用公开数据对这一假设做一次小规模检验，并把转座子的逆转录酶（RT）和着丝粒组蛋白CENH3放到真核生物范围内比较，回答三个问题：'
  '代表性植物着丝粒重复在转座子中有没有同源区段，落在元件的哪一部分；着丝粒偏好的CRM在植物及真菌、动物的Ty3/gypsy元件中处于什么位置；'
  'CENH3能否与常规H3区分，植物CENH3副本之间是什么关系。')

# ───────────────────────── 二、研究思路与方法 ─────────────────────────
H('二、研究思路与方法')
H('2.1　研究思路', 2)
P('三个问题各以一类课程方法为主（表1）。核酸部分把两个已报道案例和三种代表性卫星放在一起检索：前者检验流程能否找回已知关系，并进一步确定取材部位；'
  '后者用来观察同样的关系是否普遍存在。BLAST只给出命中坐标，要判断命中来自元件哪一段，还需要把它放回元件结构中，'
  '看它落在LTR、UTR、编码区，还是元件之外的侧翼序列。不同界的卫星DNA之间没有可比的同源性，跨真核比较因此放在蛋白层面：'
  'RT是LTR元件中最保守的结构域；CENH3与常规H3共享组蛋白折叠域，以同种常规H3为对照，检验二者能否分开。')
TCAP('表1　研究问题与方法')
TABLE(['问题', '材料', '方法'], [
    ['重复单元取自元件哪一段', '小麦族pBs301及5个同家族克隆、玉米CRM4TR所在BAC；CEN180、CentO、CentC', 'BLASTN、BLASTX；命中在元件结构中的定位；翻译比对、局部比对与点阵图'],
    ['CRM在Ty3/gypsy中的位置', '45条RT结构域（植物8个谱系，真菌与鱼类参照）', '多序列比对、最大似然树'],
    ['CENH3能否与H3区分', '36种真核生物的CENH3与常规H3；27条植物CENH3', 'BLASTP；组蛋白折叠域比对、最大似然树'],
], [4.0, 6.2, 5.6], size=8.5)

H('2.2　数据', 2)
TCAP('表2　数据与来源')
TABLE(['数据集', '内容', '来源'], [
    ['核酸查询', '13条：CEN180、CentO克隆及其共识、CentC；pBs301单元、所在克隆及注释区段，5个同家族克隆；玉米BAC中的候选重复共识', 'NCBI Nucleotide；文献' + c('cheng03', 'sharma')],
    ['转座子参考库', f'核酸记录{SCOPE["nucleotide_records"]:,}条（{SCOPE["nucleotide_bp"]:,} bp）；蛋白结构域{SCOPE["protein_domains"]:,}条', 'REXdb Viridiplantae v4.0' + c('rexdb')],
    ['RT结构域', '45条：植物8个谱系40条，真菌和鱼类chromovirus 5条，来自28种宿主', 'REXdb；GyDB' + c('gydb')],
    ['组蛋白', '36种真核生物66条：CENH3 38条，同种常规H3 28条', 'NCBI Protein、UniProtKB；文献' + c('kuo')],
], [2.6, 8.8, 4.4], size=8.5)
P('组蛋白涵盖25种植物（其中23种被子植物，分属10个目）、7种动物、2种酵母和2种囊泡虫，大麦与森林黑麦各保留α、β两个CENH3副本。'
  'RT结构域以固定随机种子在每个谱系内选取不同宿主。玉米候选重复用TRF' + c('trf') + '从Sharma等报道的BAC（AC213669.6）中识别，'
  '取其中一处周期1368 bp的阵列的共识（1369 nt）。逐条登录号见附录A，数据库检索与下载操作见附录B。', before=4)

H('2.3　分析流程', 2)
P('相似性搜索：用BLAST+' + c('blast') + '对核酸库做BLASTN（E≤10^−5^，比较DUST过滤开、关两种设置），对蛋白结构域库做BLASTX（E≤10^−3^），'
  '并以cereba元件RT编码区的300 nt片段作为技术阳性。以人CENP-A和拟南芥CENH3为查询，对66条组蛋白做BLASTP，观察CENH3与H3能否单凭得分区分。')
P('命中定位与比对：对最佳目标元件，以记录两端的同向重复确定LTR，找出最长的gag-pol开放阅读框（ORF），用TBLASTN回贴REXdb保守域，再判断命中所在的区段。'
  '落在编码区的命中按读码翻译，与Gag N端做Smith-Waterman比对，以碱基随机打乱的序列作对照。核酸局部比对和点阵图用EMBOSS的Water和dotmatcher' + c('emboss') + '。')
P('系统发生分析：蛋白序列用MAFFT（L-INS-i）比对' + c('mafft') + '、trimAl修剪' + c('trimal') + '；CENH3的N端尾部在谱系间差异过大，只保留以常规H3为锚定位的组蛋白折叠域（HFD）。'
  '用IQ-TREE 2' + c('iqtree') + '按BIC选择模型' + c('mf') + '并构建最大似然树，做1000次UFBoot' + c('ufb') + '和SH-aLRT' + c('shalrt') + '检验，'
  '以SH-aLRT≥80且UFBoot≥95为可靠分支，文中支持度写作“SH-aLRT/UFBoot”。软件版本与全部参数见附录D。')

# ───────────────────────── 三、结果 ─────────────────────────
H('三、结果')
H('3.1　相似性搜索总览', 2)
P(f'13个核酸查询中{len(BN_POS)}个在BLASTN中有命中，最佳目标都是LTR反转录转座子（表3）；CentO的克隆和共识以及CentC没有命中。'
  'BLASTX对13个查询全部阴性，技术阳性则准确命中RT结构域，说明流程本身能识别来自编码区的短片段。三组阳性命中在元件中的位置各不相同（图1a），下面分别说明。')
w5 = [SEARCH[q] for q in ('Wheat_AB099945', 'Wheat_AB099946', 'Wheat_AB099947', 'Wheat_AB099948', 'Wheat_AB099949')]
sw_ = lambda x: SEARCH[x]
TCAP('表3　代表性查询的最佳BLASTN结果及其在元件中的位置')
TABLE(['查询（长度）', '最佳目标', 'HSP长度／一致度', 'E值', '命中位置'], [
    ['pBs301（301 nt）', 'CRW_ID59，*T. monococcum*', f'{sw_("Wheat_AB088402")["hsp_length"]} bp／{sw_("Wheat_AB088402")["pident"]:.1f}%', e(sw_('Wheat_AB088402')['evalue']), 'Gag编码区'],
    ['5个同家族克隆', '均为CRW_ID59', f'{min(x["hsp_length"] for x in w5)}–{max(x["hsp_length"] for x in w5)} bp／{min(x["pident"] for x in w5):.0f}–{max(x["pident"] for x in w5):.0f}%',
     f'≤{e(max(w5, key=lambda x: float(x["evalue"]))["evalue"])}', 'Gag编码区'],
    ['玉米候选重复（1369 nt）', 'CRM，*P. hallii*', f'{sw_("Zma_CRM4TR_candidate")["hsp_length"]} bp／{sw_("Zma_CRM4TR_candidate")["pident"]:.1f}%', e(sw_('Zma_CRM4TR_candidate')['evalue']), 'LTR＋5′UTR'],
    ['CEN180（178 nt）', 'Ale，*A. lyrata*', f'{sw_("Ath_CEN180_AS1")["hsp_length"]} bp／{sw_("Ath_CEN180_AS1")["pident"]:.1f}%', e(sw_('Ath_CEN180_AS1')['evalue']), 'LTR之外的侧翼'],
    ['CentO、CentC', '无命中', '—', '—', '—'],
], [3.6, 3.7, 3.1, 2.4, 3.0], size=8.5, align=[Lf, Lf, C, C, Lf])
CAP('注：DUST开启时的最佳高分片段对（HSP）。全部13个查询及过滤开关对照见附录表C1，元件结构坐标见附录表C2。', before=2, after=6)

H('3.2　pBs301来自CRW元件的Gag编码区', 2)
P(f'pBs301及5个同家族克隆都以小麦CRW_ID59为最佳目标，命中集中在元件的同一段（{PB[0]}–{PB[1]}位附近）。这一段位于两条LTR之间的gag-pol ORF内部，'
  f'对应第{COD[0]}–{COD[1]}个密码子，与ORF处在同一读码框；REXdb定义的GAG保守域从Gag第{GAG0}位氨基酸才开始（图1a）。')
P(f'点阵图上，两者的对应被pBs301中扩展的(CAA)n微卫星打断（图1b）。按读码翻译后，pBs301与Gag N端{tg["length"]}个残基中的{tg["identical"]}个相同，'
  f'比对得分为{tg["score"]}，碱基打乱的对照序列最高只有{tg["shuffled_max_score_100"]}（图1c，比对全文见附录表C3）。'
  'Cheng和Murata所说的“元件的一部分”' + c('cheng03') + '，由此可以定位为Gag蛋白N端约90个氨基酸的编码序列。'
  '关闭DUST后新增的命中几乎都局限在(CAA)n内，CRW仍是唯一覆盖整个重复单元的目标。')

H('3.3　玉米候选重复由CRM的LTR和5′UTR构成', 2)
P('BAC AC213669.6中检出6处周期约1.37 kb的阵列，与CRM4TR的报道周期一致，自身点阵呈等间距的平行线（图1e）。候选共识的命中全部属于CRM谱系。'
  '以*P. hallii*的CRM为参照，共识的一部分对应元件的LTR，另一部分对应紧随LTR之后的UTR；串联阵列中前一单元的末端连着后一单元的开头，'
  '这样读下来，重复单元在元件上从LTR内部连续延伸到下游UTR（图1d）。所有命中都位于ORF上游，与Sharma等对CRM4TR“源自LTR-UTR区段”的描述一致' + c('sharma') + '。')

H('3.4　CEN180的命中来自元件插入位点的侧翼', 2)
P('CEN180命中*A. lyrata*的一条Ale元件，两处匹配都位于两条LTR之外，紧贴记录的两端（图1a）。REXdb从基因组截取元件时带有少量侧翼，'
  '这两段是Ale插入位点两侧的宿主DNA：这条Ale插在一个CEN180样卫星阵列内部，与CEN180本身没有同源关系。'
  '拟南芥完整着丝粒的组装中也能看到转座子插入CEN180阵列' + c('naish', 'wlod') + '。')

FIG(F / '图1_重复序列在元件中的位置.png', 15.8)
CAP('图1　着丝粒重复序列在LTR反转录转座子中的位置。a，三条参考元件的结构：浅褐色为LTR，蓝线为最长gag-pol ORF，灰蓝色为REXdb保守域，红框为BLASTN命中。'
    'b，pBs301与CRW_ID59的10-mer精确匹配点阵，浅黄区为(CAA)n。c，pBs301翻译后与CRW Gag N端的比对，竖条表示残基相同，曲线为9残基滑动平均，虚线为GAG保守域起点。'
    'd，玉米候选共识各区段的最佳匹配。e，AC213669.6中5 kb原始序列的自身点阵。')

H('3.5　CRM在RT树中自成一支', 2)
P(f'45条RT结构域的树中，8个植物谱系各自单系，CRM的支持度为{SUP["CRM"]}（表4，图2）。6条CRM来自火炬松、谷子和4种双子叶植物，'
  '说明这一偏好着丝粒的谱系至少在种子植物中已经普遍存在。植物谱系之间以及植物与真菌、鱼类元件之间的分支次序支持较弱，'
  '4个chromovirus谱系也没有聚为一支，这些深层关系超出了274个RT位点能分辨的范围。')
FIG(F / '图2_RT最大似然树.png', 11.0)
CAP('图2　45条RT结构域的最大似然树。以Ty1/copia定根；黑点表示SH-aLRT≥80且UFBoot≥95。标签为“谱系｜宿主（REXdb ID）”，红色为真菌及鱼类chromovirus参照。')

H('3.6　CENH3可以与常规H3区分', 2)
P(f'单凭BLASTP得分难以区分CENH3和常规H3：以人CENP-A为查询，排在第{BPH["first_h3_rank"]}位的已经是H3，{BPH["nC"]}条CENH3中有{BPH["c_below"]}条得分低于最高的H3。'
  f'建树后，两者分成两组（{SUP["cenh3_h3"]}，图3），合并完全相同的序列后结果不变；被子植物和动物的CENH3各自聚为一支（表4）。'
  '更远的类群没有得到可靠的关系：藻类、苔藓、疟原虫和四膜虫的CENH3交错排列，两种酵母也不成一组。修剪后的HFD只有90个位点，'
  '模型需要估计的参数已多于位点数，界间关系超出了这组数据的分辨能力。')
FIG(F / '图3_CENH3跨真核系统树.png', 11.5)
CAP('图3　跨真核CENH3与常规H3的最大似然树。基于90个HFD位点；28条H3折叠为一个末端，完整树见图S1。根置于CENH3与H3之间，仅用于展示；黑点标准同图2。')

H('3.7　小麦族CENH3副本的复制早于属间分化', 2)
P('植物CENH3单独建树时，被子植物、真双子叶植物以及各对近缘物种都得到支持（图4）。大麦和森林黑麦的CENH3按副本类型聚类：'
  '两个β副本相聚，两个α副本与普通小麦CENH3相聚，大麦自身的α与β分在两处（表4）。这一格局提示α/β复制发生在大麦属和黑麦属分化之前；'
  '两组支持度略低于预设标准，结论还需要更多小麦族物种来确认。大麦的两类CENH3都已在实验中定位于着丝粒' + c('sanei') + '。')
FIG(F / '图4_植物CENH3复制与分化.png', 11.5)
CAP('图4　25种植物27条CENH3的最大似然树。以莱茵衣藻定根；黑点标准同图2。')

TCAP('表4　主要分支的支持度（SH-aLRT/UFBoot）')
TABLE(['数据集', '分支', '支持度'], [
    ['RT结构域（45条）', 'CRM', SUP['CRM']], ['', 'Galadriel', SUP['Gal']], ['', '6个植物Ty3/gypsy谱系', SUP['plantTy3']],
    ['组蛋白（66条）', 'CENH3／常规H3', SUP['cenh3_h3']], ['', '被子植物CENH3', SUP['angioC']], ['', '动物CENH3', SUP['animalC']],
    ['植物CENH3（27条）', '大麦α＋森林黑麦α＋普通小麦', SUP['p_alpha']], ['', '大麦β＋森林黑麦β', SUP['p_beta']],
], [4.4, 7.0, 3.4], size=8.5, align=[Lf, Lf, C])
CAP('注：可靠标准为SH-aLRT≥80且UFBoot≥95。全部分支见附录表C4。', before=2)

# ───────────────────────── 四、讨论 ─────────────────────────
H('四、讨论')
H('4.1　转座子为着丝粒重复提供序列的两种方式', 2)
P('两个文献案例在本次分析中都被找回，取材部位也得以确定：pBs301来自Gag编码区，玉米重复来自LTR-UTR，二者都由CRM谱系元件提供。'
  '“卫星来自转座子”因此至少对应两种情形。LTR-UTR单元在元件中有天然的起止点，LTR之间的重组或复制滑移就能产生首尾相接的拷贝；'
  '编码区单元则需要ORF内部出现断点，pBs301中扩展的(CAA)n可能提供了这样的起点，这一点有待比较更多拷贝的连接处来检验。'
  'CEN180代表另一种关系，即转座子插入卫星阵列。它在BLAST结果表上同样表现为“卫星命中转座子”，只有放回元件结构才能与前两种区分。')

H('4.2　检索库决定能否看见编码区来源', 2)
P(f'pBs301的BLASTX阴性起初像是否定了编码区来源，原因其实在检索库：REXdb结构域库只收录各蛋白的保守核心' + c('rexdb') + f'，CRW的GAG保守域从第{GAG0}位开始，'
  f'pBs301对应的第{W1["gag_aa_start"]}–{W1["gag_aa_end"]}位不在库中。要在更多物种中筛查编码区来源的卫星，检索库应包含完整的gag-pol多聚蛋白，'
  '或者先定位ORF再做翻译比对；只用保守域库，会漏掉Gag N端这类低保守区段。')

H('4.3　局限与下一步', 2)
P('核酸部分以已知阳性案例为主，只能说明这些案例可以被重新识别和定位，不能用来估计植物卫星中有多少来源于转座子；CentO和CentC没有命中，'
  '也可能是形成时间太早、相似性已无法检出。玉米重复使用TRF共识，元件坐标依赖近缘物种的CRM记录；LTR和ORF边界由序列特征推断，端点可能有几bp误差。'
  '蛋白树在动物、真菌和原生生物中取样较稀，界间关系还受HFD位点数限制。')
P('下一步计划把这套定位流程用于更多物种的着丝粒卫星，以完整多聚蛋白为检索库，统计不同取材方式的比例；对编码区来源的家族，'
  '在近缘物种中比较重复单元连接处的断点和拷贝间的分化程度，并结合CENH3染色质免疫沉淀数据，判断这些阵列是否承担着丝粒功能。')

H('五、结论与收获')
P('小麦族pBs301取自CRW元件Gag蛋白N端的编码序列，玉米CRM4TR类重复取自CRM的LTR与UTR，转座子至少以这两种方式为着丝粒提供重复序列；'
  'CEN180与Ale元件的相似则来自插入位点的侧翼。CRM作为偏好着丝粒的谱系在种子植物中自成一支；CENH3可以依据HFD与常规H3区分，'
  '小麦族α/β副本的复制可能早于属间分化。')
P('这次分析让我体会到，BLAST给出的是坐标和分数，结论来自对坐标的解释。pBs301的BLASTX阴性看似否定了编码区来源，放回元件结构后结论正好相反；'
  'CEN180的命中只看E值是阳性，放回LTR边界才知道是侧翼。建树时，支持度要和位点数一起看：90个位点能分开CENH3与H3，却分不开界与界。'
  '在课题中追踪数百个基因组的卫星来源时，我会先界定元件结构，再选择检索库，最后用系统树确认同源关系。')

# ───────────────────────── 参考文献 ─────────────────────────
H('参考文献')
for i, k in enumerate(ORDER, 1):
    p = doc.add_paragraph(); pf = p.paragraph_format; pf.line_spacing = 1.2; pf.space_after = Pt(2)
    pf.left_indent = Cm(.75); pf.first_line_indent = Cm(-.75)
    r = p.add_run(f'[{i}] '); set_font(r, 9); add_runs(p, REFS[k], 9)
assert not [k for k in REFS if k not in ORDER], [k for k in REFS if k not in ORDER]


# ───────────────────────── 附录（复用35，截图改为两栏） ─────────────────────────
def SHOTGRID(shots, w=7.6):
    t = doc.add_table(rows=(len(shots) + 1) // 2, cols=2); t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.autofit = False
    for i, (fn, no, cap) in enumerate(shots):
        cell = t.rows[i // 2].cells[i % 2]; cell.width = Cm(w + .3)
        p = cell.paragraphs[0]; p.paragraph_format.alignment = C; p.paragraph_format.first_line_indent = Pt(0)
        p.add_run().add_picture(str(F / '数据库实操' / f'{fn}_annotated.png'), width=Cm(w))
        q = cell.add_paragraph(); qf = q.paragraph_format; qf.line_spacing = 1.15; qf.space_after = Pt(8); qf.first_line_indent = Pt(0)
        qf.alignment = WD_ALIGN_PARAGRAPH.LEFT
        r = q.add_run(f'图{no}　'); set_font(r, 8.5, True, '黑体', 'Arial'); add_runs(q, cap, 8.5)
        _border(cell, top=('nil', 0), bottom=('nil', 0), left=('nil', 0), right=('nil', 0))


old_loop = """for fn, no, cap in shots:
    FIG(F / '数据库实操' / f'{fn}_annotated.png', 12.8)
    CAP(f'图{no}　{cap}', after=10)"""
assert old_loop in APP
APP = APP.replace(old_loop, 'SHOTGRID(shots)')
APP = APP.replace('本文新增的命中定位（33）、图1（34）与本文生成（35）', '本文新增的命中定位（33）、图1（34）与本文生成（35、37）')
exec(compile(APP, '35_appendix', 'exec'))
