"""Revise the course paper from verified results; retain original media and appendices.

This changes prose and organization only. It does not rerun or select analyses.
"""
import os
from pathlib import Path
from copy import deepcopy
import ast
import csv
import json
import re
import sys
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

sys.stdout.reconfigure(encoding='utf8')
R = Path(os.environ.get("ABC_WORKSPACE", str(Path(__file__).resolve().parents[1])))
Q = R / 'validation' / '文字修订'
Q.mkdir(exist_ok=True)
F = R / 'figures'
source = R / 'reports' / 'pku26gXr3_课程报告_含复现附件.docx'
doc = Document(source)
old = doc.paragraphs

# Reuse the project's checked formatting helpers without executing its old builder.
code = ast.parse((R / 'scripts' / '19_build_reports.py').read_text(encoding='utf8'))
functions = ast.Module(body=[x for x in code.body if isinstance(x, ast.FunctionDef)], type_ignores=[])
exec(compile(functions, 'existing_report_formatting', 'exec'), globals())


def replace(p, text):
    if p.runs:
        p.runs[0].text = text
        for run in p.runs[1:]:
            run.text = ''
    else:
        p.add_run(text)


# Improve the retained appendix wording and repair a misleading monomer label.
updates = {
    63: '附录A　组蛋白物种与序列登录号',
    64: '本表列出36个组蛋白抽样物种及实际使用的序列。“—”表示未取得符合本次筛选条件的同种H3对照；不代表该物种没有H3。H3对照包含H3.1、H3.2和H3.3等非着丝粒变体。CENH3名称依据数据库注释和文献，功能证据强度随条目而异。被子植物列出APG目名；其余物种列出所属类群。',
    65: '序列收集及原始计算日期：2026-12-11。全部58个蛋白分析宿主的清单、RT标识和原始物种名见data/inputs/58种蛋白分析抽样总表.tsv。',
    66: '附录B　数据库检索与分析复现',
    67: '序列核验、数据库操作与本地分析入口',
    68: '本附录记录正文所用数据的查找、核验和分析方法。截图来自实际访问的数据库页面，红框及编号为后加标注，未标注原图另存。批量序列通过官方接口下载；网页截图用于说明同一记录的核验入口。正式统计采用固定的本地数据库，额外的NCBI网页检索另行报告。',
    78: '组蛋白与RT分别覆盖36和28个宿主物种，按种级名称和异名合并后共58种；这一并集不等于58种均有CENH3。组蛋白抽样中，23种被子植物覆盖十字花目、禾本目、茄目、棕榈目、姜目、天门冬目、伞形目、蔷薇目、葡萄目和葫芦目。RT抽样另含裸子植物及石松类，扩展了元件比较的宿主范围。',
    79: '本次采用文献和数据库可追溯的代表性抽样，未对真核生物或被子植物各目作均匀取样，也未穷尽每种生物的CENH3副本。莱茵衣藻只纳入可直接核对的CENH3.1；未取得可靠对应序列的CENH3.2未入树。Pyret和Gmr1已取得核酸记录，但未通过注释蛋白或RT域覆盖筛选，因此不在45条RT建树序列中。',
    92: 'AB088401.1保存1087 nt克隆序列，AB088402.1保存其中的301 nt片段，完整对应前者783–1083位。GenBank另将783–1087位标为305 nt的repeat_region；三种对象分别保存。301 nt是查询片段长度，不能直接解释为阵列中每个重复单位的长度；原研究描述的主要串联部分约250 bp。',
    102: '在Download中把格式改为FASTA (canonical)，导出条目的代表蛋白序列；若研究目标涉及特定异构体，应另核对其标识。本机浏览器下载事件未完成，因此实际通过下方官方FASTA接口取得P49450，并与RefSeq序列交叉核验。',
    127: '本次额外网页检索的RID为HRZ5BZJV014，服务器返回数据库core_nt，保留10个目标记录。AB088402自身为301/301位点一致；AB088401的对应区段为783–1083位。这些结果用于核对片段身份和坐标，未作为独立的LTR来源证据。RID会过期，原始XML2响应及解析结果已离线保存；本表不并入正文的本地库统计。',
    133: '原始分析在本机WSL Ubuntu中以CPU运行。主要软件为BLAST+ 2.12.0、MAFFT 7.505、trimAl 1.5.1、IQ-TREE 2.4.0、TRF 4.10.0-rc.2及EMBOSS。序列、脚本、命令记录和结果分目录保存；results/logs/commands.jsonl记录实际命令、耗时、退出码及标准错误。复现时应使用相同输入和数据库版本，再核对附录C的关键数值。',
    135: 'wsl -d Ubuntu -- bash -lc "/home/think/miniconda3/envs/bioenv/bin/python /mnt/d/Awang/Course/ABC/Cen/scripts/04_analyze.py search"\nwsl -d Ubuntu -- bash -lc "/home/think/miniconda3/envs/bioenv/bin/python /mnt/d/Awang/Course/ABC/Cen/scripts/12_full_search.py"',
    137: '下列search命令重现初检；正文最终核酸结果还须运行12_full_search.py，输出以FINAL_blastn和FINAL_blastx开头。trees命令生成三组主最大似然分析；HFD去重敏感性分析与核酸邻接树分别由16_HFD_sensitivity.py和13_domains_and_satellite_tree.py生成。',
    138: '核对时先检查数据库记录数、输入序列数和比对列数，再比对HSP坐标及树的支持度。13个生物学查询未检出阈值内的BLASTX命中，技术阳性可命中RT保守域。保留物种标签的66条主分析与53条HFD去重分析分开保存；它们回答的是同一分离关系是否依赖完全重复序列，而非重新估计物种数。',
}
for index, text in updates.items():
    replace(old[index], text)
for row in doc.tables[-1].rows:
    if row.cells[0].text == '图与文字':
        cell = row.cells[1]
        replace(cell.paragraphs[0], cell.text + '；30_revise_course_paper.py')
old[66].style = doc.styles['Heading 1']
for index in [135, 136]:
    old[index].alignment = WD_ALIGN_PARAGRAPH.LEFT
for p in old[63:]:
    if p.text.startswith('真实网页截图；红框和编号'):
        replace(p, '实操截图。红框及编号为后加标注；Word中仅裁去部分外围空白，完整截图及未标注原图保存在figures/数据库实操。')
    if p.text.startswith('B.13.1'):
        p.paragraph_format.keep_with_next = True

body = doc._element.body
start = list(body).index(old[63]._p)
appendix_nodes = [deepcopy(x) for x in list(body)[start:] if x.tag != qn('w:sectPr')]
for node in list(body):
    if node.tag != qn('w:sectPr'):
        body.remove(node)
for section in doc.sections:
    for p in section.header.paragraphs:
        if '个人总结报告' in p.text:
            replace(p, '《实用生物信息技术》课程论文')

# Keep a plain-text manuscript and compact edit audit alongside the builder.
manuscript = []
def text(s):
    manuscript.append(s)
    p = para(doc, s)
    if s.startswith('反转录转座子可能为新的串联重复提供序列材料'):
        p.paragraph_format.keep_together = True
    return p
def head(s, level=1, newpage=False):
    manuscript.append('\n' + s)
    return pageheading(doc, s, level) if newpage else heading(doc, s, level)

title(doc, '《实用生物信息技术》课程论文', 16)
title(doc, '植物着丝粒重复DNA的来源线索与CENH3演化', 14)
title(doc, '——基于序列搜索、比对与系统发生分析', 12)
para(doc, '姓名：________　学号：________　分组：pku26gX　　2026年12月', 10, False)
text('摘要：植物着丝粒常由卫星重复和反转录转座子共同组成，但这些序列之间是否存在来源关系，需要具体到同源片段和结构位置加以检验。本研究以已发表的小麦族和玉米重复序列为线索，结合拟南芥、水稻和玉米的代表性卫星，开展数据库相似性搜索、局部比对及重复结构分析；另以45条逆转录酶结构域和36个物种的66条组蛋白序列进行系统发生比较。301 nt的pBs301查询与CRW元件获得288 bp显著匹配，一致度80.21%；玉米BAC中的候选阵列呈约1.37 kb串联周期，并与CRM记录部分相似。13个生物学核酸查询均未命中本次阈值内的REXdb保守蛋白域，因而无法由此确定编码区来源。蛋白树可恢复部分LTR谱系及CENH3与非着丝粒H3的分离，却未稳定解决真核类群间的深层关系。结果支持部分着丝粒相关重复与LTR元件存在可检验的序列关联，同时表明重复DNA来源、基因谱系和功能着丝粒形成是需要分别论证的问题。')
para(doc, '关键词：植物着丝粒；卫星DNA；LTR反转录转座子；CENH3；系统发生分析', 10, False)

head('一、研究背景与问题')
text('着丝粒是染色体与纺锤体建立连接的位置，其正常工作关系到遗传物质能否在细胞分裂时准确分配。许多植物的着丝粒包含大规模卫星阵列，也夹杂特定反转录转座子；这些区域看似相近，具体的重复序列却常随物种而改变。拟南芥完整着丝粒的研究进一步显示，即使在同一基因组中，不同染色体也可具有各自富集的卫星变体[1]。这种功能相近而序列多变的现象，使着丝粒成为研究重复DNA演化的合适对象。')
text('我的研究方向是植物着丝粒的起源与演化。这里的“起源”至少包含两个不同问题：重复阵列中的DNA片段从哪里来，以及这些片段何时、如何成为功能着丝粒的一部分。着丝粒组蛋白CENH3在植物中参与特定核小体的形成，其定位为认识功能着丝粒提供了依据[2]。因此，检出一段重复DNA、发现它与转座子相似，以及证明它参与着丝粒功能，所需证据并不相同。')
text('反转录转座子可能为新的串联重复提供序列材料，已有具体实例支持这一想法。Cheng和Murata从小麦近缘种Aegilops speltoides分离了含微卫星的301 bp片段，并结合杂交定位和序列分析研究其与Ty3/gypsy元件的关系[3]；Sharma等则在玉米中描述了来自CRM元件LTR及非翻译区（UTR）的串联重复[4]。这些研究提示，应把转座子看作具有不同结构区段的序列来源，而不能预先把候选来源限定为gag或pol编码区。另一方面，水稻中重复DNA的细胞学定位，以及大麦中不同CENH3变体的定位差异，也说明序列信息需要与染色质层面的证据配合解释[5–6]。')
text('本次课程实践从这些已发表材料出发，检验三个相互衔接的问题：植物代表性重复能否在LTR参考记录中检出可靠匹配，匹配位于元件的什么位置，以及保守蛋白序列能提供哪些谱系信息。重复DNA比较主要用于追踪局部来源线索；逆转录酶（reverse transcriptase，RT）和CENH3比较则用于观察元件与组蛋白的序列关系。不同物种的卫星不一定具有可比对的共同祖先，因此没有把它们强行合并建树。跨真核比较保留在有可识别同源区域的蛋白层面，作为植物材料的参照。')

head('二、材料与方法', newpage=True)
head('2.1　研究设计与物种抽样', 2)
text('分析分为重复DNA、LTR元件RT和组蛋白三个部分。重复DNA选择有公开登录号的代表性卫星，并加入小麦族及玉米的文献案例；前者提供不同材料间的比较，后者用于检验已知序列关系能否在当前数据库中重新识别。RT按REXdb既有谱系抽样，以便比较CRM与其他LTR元件。组蛋白同时纳入CENH3和同种非着丝粒H3，观察保守折叠域是否仍能区分这两类变体。三个部分的序列数分别统计，不将相关克隆或同一片段的不同表示形式视为独立物种。')
text('组蛋白数据集包含36种生物、66条蛋白，其中38条为CENH3，28条为H3对照。植物占25种，包括覆盖10个目的23种被子植物，以及小立碗藓和莱茵衣藻；另含7种动物、2种真菌和2种囊泡类生物。大麦与野生黑麦分别保留α、β两个CENH3副本。H3对照包括H3.1、H3.2、H3.3等变体，用作非着丝粒组蛋白参照；8种植物在限定检索中未获得合格同种对照，其缺失保留在清单中。')
text('RT抽样从REXdb v4.0中选择长度160–330 aa、无模糊残基且可追溯宿主的结构域。固定随机种子20261211，在每个谱系内优先保留不同宿主：CRM、Tekay、Reina和Galadriel各6条，Athila、Retand、Ale和SIRE各4条，共40条植物RT。另以植物RT对真菌及鱼类元件的注释蛋白进行BLASTP检索，保留覆盖查询至少75%的最佳对应片段，得到5条跨宿主参照。最终45条RT来自28个宿主物种。此抽样用于比较序列关系，未按树的结果反向挑选材料。')
table(doc, ['分析对象', '实际输入', '比较目的'], [
    ['植物重复DNA', '5组材料、13个生物学查询；另设1个技术阳性', '核对序列匹配、结构位置和串联周期'],
    ['LTR元件RT', '45条结构域，来自28个宿主', '比较CRM及其他谱系的RT关系'],
    ['跨真核组蛋白', '36种生物；38条CENH3、28条H3', '比较CENH3与非着丝粒H3的保守区域'],
    ['植物CENH3', '25种植物的27条序列', '观察较近缘范围及α、β副本关系'],
], [1.0, 2.25, 2.85], 9)
caption(doc, '表1　研究设计与实际数据规模。组蛋白与RT宿主合并后为58种（异名去重），不表示58种均具备全部分析材料。重复DNA的13个查询含完整克隆、局部片段及共识等相关对象，不能据此计算独立样本的检出率。')

head('2.2　数据来源、序列核验与重复单位提取', 2, True)
text('CENH3和H3来自NCBI Protein/RefSeq、UniProt及文献中的登录号；植物扩展抽样参考Kuo等的补充序列表[7]。下载时保留登录号及版本、物种、序列长度、注释和原始响应。以人CENP-A为例，UniProt P49450与RefSeq NP_001800.1的140 aa序列完全一致，可作为跨库核验。条目采用reviewed还是未审核注释另行保留，数据库名称本身不作为功能验证。附录A列出组蛋白登录号，完整宿主和来源表随代码保存。')
text('核酸材料包括拟南芥AS1/CEN180（X04320.1，178 nt）、玉米CentC（AF078922.1，156 nt）、水稻CentO克隆（AF058902.1，639 nt）、小麦族pBs301及5个相关克隆。小麦AB088402.1的301 nt序列完整对应AB088401.1的783–1083位；后者全长1087 nt，并另注释783–1087位为305 nt的repeat_region。三种对象分别保存。原研究描述的主要串联部分约250 bp[3]，因此301 nt只表示本次查询长度，不能直接视为整个家族的重复周期。')
text('对包含多个单元的克隆，以Tandem Repeats Finder（TRF）识别串联结构[8]，参数为2、7、7、80、10、50、2000。水稻克隆检出155 bp周期，其带插缺的共识长157 nt，两项数值分别记录。玉米选用文献[4]所涉BAC AC213669.6，在周期1.25–1.50 kb且至少3拷贝的阵列中取坐标最靠前者，得到1369 nt候选共识；再提取原记录17,246–22,245位无N的5 kb片段用于自比对。该BAC为未完成草图，分析限定在已测定连续片段内，不跨越缺口拼接。')

head('2.3　数据库搜索、局部比对与结构位置核对', 2)
text('正式BLASTN背景库由REXdb v4.0的18,126条关联核酸记录与28条补充元件记录组成，共18,154条、132,016,141 bp。BLASTX使用完整REXdb v4.0蛋白结构域文件，共83,096条记录；它覆盖多类保守域，不等于完整gag/pol蛋白的逐残基集合。核酸记录、结构域、谱系和宿主通过REXdb ID关联[9]。下载的核酸文件与Git LFS公开SHA256一致，避免把大文件指针误作序列。')
text('BLAST+ 2.12.0的blastn任务设置word size为7、E值阈值为10⁻⁵，分别开启和关闭DUST低复杂度过滤；BLASTX阈值为10⁻³，分别开启和关闭SEG，两类搜索均最多保留5000个目标记录[10]。主表报告DUST开启时的最佳高分片段对（high-scoring segment pair，HSP），并保留查询与目标坐标、一致度及E值。低复杂度开关用于观察命中是否依赖重复组成；目标记录数不是独立基因座数。另从cereba的已注释RT区提取300 nt作为技术阳性，仅检验搜索流程能否识别已知保守域。')
text('对小麦重复与CRW的局部关系，使用EMBOSS Water，替换矩阵为EDNAFULL，缺口开放罚分10、延伸罚分0.5[11]。原始dotmatcher采用窗口10、阈值23；正文点阵图按10-mer精确匹配重绘。为判断核酸匹配的位置，将同一REXdb ID的GAG、RT、RH及INT等蛋白域以TBLASTN回定位到核酸记录。图中只显示实际获得的保守域，不把它们延伸成未经核对的完整CDS或LTR边界。组蛋白BLASTP则限于本次66条蛋白的参照库，用于检查相似性范围。')

head('2.4　多序列比对与系统发生推断', 2)
text('蛋白序列以MAFFT 7.505的L-INS-i策略（--localpair --maxiterate 1000）比对，再用trimAl 1.5.1的automated1修剪[12–13]。CENH3的N端尾部变异较大，跨真核比对先按人H3.1（P68431）45–135位锚定组蛋白折叠域（histone-fold domain，HFD），最终保留90列；RT比对保留274列。植物CENH3从未比对序列单独重新比对和修剪，保留111列，以减少远缘尾部差异对植物内部比较的影响。比对信息量和修剪情况见附录C。')
text('最大似然树由IQ-TREE 2.4.0构建[14]，ModelFinder按贝叶斯信息准则（BIC）选择替换模型[15]，分别运行1000次超快速自助法（UFBoot）与1000次SH-aLRT分支检验，并启用-bnni，随机种子为20261211[16]。图中仅对SH-aLRT≥80且UFBoot≥95的分支作黑点标记；无黑点不等于零支持。主组蛋白分析保留全部物种标签，另将完全相同的HFD合并，检查主要分离关系是否依赖重复序列。')
text('展示RT树时以8条Ty1/copia作参照，组蛋白树在CENH3与H3的分离边定根，植物CENH3树以莱茵衣藻作参照；这些选择用于阅读拓扑，不用于判断祖先状态或年代。核酸建树另限于6个小麦族重复克隆及1个CRW同源区段，采用p距离邻接法、完整删除缺口和1000次位点重采样，作为短重复内部关系的补充检验。数据库实操、命令入口和完整统计见附录B、C。')

head('三、结果', newpage=True)
head('3.1　小麦族重复与CRW存在稳定的核酸匹配', 2)
text('在DUST开启的正式检索中，301 nt的pBs301查询与CRW_ID59（REXdb_ID12015，宿主Triticum monococcum）获得显著匹配：最佳HSP为288 bp，一致度80.21%，E=1.57×10⁻⁷²，覆盖查询14–301位。5个相关小麦族克隆也以同一CRW记录为最佳目标，主要匹配落在目标2.28–2.55 kb附近。这种区段上的一致性支持它们与CRW记录具有真实序列关联，而非仅由一个极短相同词段连接（表2，图1a、b）。')
table(doc, ['查询对象', '最佳目标', 'HSP长度／一致度', 'E值'], [
    ['pBs301，301 nt', 'CRW_ID59 / ID12015', '288 bp / 80.21%', '1.57×10⁻⁷²'],
    ['CEN180，178 nt', 'Ale / ID34', '165 bp / 78.18%', '2.33×10⁻²⁹'],
    ['CRM4TR候选，1369 nt', 'CRM / ID11380', '642 bp / 76.79%', '1.69×10⁻¹²⁴'],
    ['CentO共识，157 nt', '无阈值内命中', '—', '—'],
    ['CentC，156 nt', '无阈值内命中', '—', '—'],
], [1.6, 1.65, 1.65, 1.2], 9)
caption(doc, '表2　代表性查询的最佳BLASTN HSP（DUST开启）。ID为REXdb ID简写。HSP长度包含比对中的缺口列，不表示整条查询或元件的全长一致度。完整克隆、305 nt注释片段、其他小麦族克隆及过滤开关结果见附录C表C1。')
text('小麦的305 nt注释片段得到292 bp、80.48%的HSP。关闭DUST后，该查询的目标记录从1条增加到36条，而主要CRW匹配在开启过滤时仍保留。Water对这一片段与CRW的独立局部比对得到311列、77.8%一致度。两种算法选择的局部范围和缺口处理不同，因此这组数值用于相互检查，不与301 nt查询的结果合并。它们共同支持局部同源片段的存在，但不足以仅凭相似度确定重复扩增的方向。')
picture(doc, F / '图1_核酸同源与重复结构.png', 6.1)
caption(doc, '图1　重复序列的核酸匹配与串联结构。a，实际BLASTN匹配（红色）及TBLASTN回定位的保守蛋白域（灰蓝色）；完整CDS、LTR及侧翼边界尚未标定。b，301 nt pBs301与CRW局部区段的10-mer精确匹配点阵。c，AC213669.6第17,246–22,245位原生5 kb序列的自身点阵，平行条带反映约1.37 kb的串联周期。')
text('另外两类阳性匹配需要分别解释。CEN180命中Arabidopsis lyrata的Ale记录，但相似片段位于记录两端，尚不能排除共同重复或侧翼序列的影响。玉米1369 nt候选的最佳目标为Panicum hallii的CRM记录，642 bp HSP对应查询736–1369位，仅覆盖查询的46.3%；因此它支持部分序列关联，不能替代与原文CRM4B全长共识的比较。候选BAC自点阵清楚显示串联结构（图1c），而CentO克隆及共识、CentC在本次库和阈值下均未获得命中。')
text('所有13个生物学查询在两种SEG设置下均未检出阈值内的BLASTX命中；技术阳性则匹配RT域，氨基酸一致度99%、E=1.44×10⁻⁷⁰。对CRW_ID59的结构域回定位中，GAG保守域位于2683–3057位，小麦重复的主要核酸匹配位于其上游。由于REXdb保存的是保守域而非完整编码区，这一阴性结果只表示未发现保守蛋白域证据，仍不足以判定该区段位于gag/pol之外。')

head('3.2　RT树恢复了CRM等部分既有谱系', 2, True)
text('45条RT比对保留274列，其中219列为简约信息位点，缺口比例为30.97%；最优模型为LG+G4。6条CRM形成支持度为99.9/100（SH-aLRT/UFBoot）的分支。它们来自不同宿主，包括拟南芥、谷子、雷蒙德氏棉和火炬松，表明该RT谱系在本次抽样中跨越了多个植物类群。Tekay、Reina也达到预设联合阈值；Galadriel的支持度为96.8/84，未达到同一标准（图2）。')
picture(doc, F / '图2_RT最大似然树.png', 6.1)
caption(doc, '图2　45条RT结构域的最大似然树。修剪后274个位点，LG+G4模型，8条Ty1/copia作参照。黑点表示SH-aLRT≥80且UFBoot≥95；其他分支的完整数值保存在原始树文件。标签同时列出元件谱系和宿主，真菌及鱼类元件用于跨宿主比较。')

head('3.3　CENH3与非着丝粒H3可区分，深层拓扑仍不稳定', 2, True)
text('跨真核组蛋白比对经HFD锚定和修剪后保留90列，其中68列为简约信息位点。在LG+G4模型下，38条CENH3与28条非着丝粒H3形成分离，支持度为93.3/98（图3）。将完全相同的HFD合并后，数据集由66条减少至53条，主要分离的支持度保持不变，说明该结果不只依赖若干物种间完全相同的H3序列。')
picture(doc, F / '图3_CENH3跨真核系统树.png', 5.9)
caption(doc, '图3　CENH3与非着丝粒H3的跨真核比较。展示树折叠28条H3，完整66末端树见附录C图C1。树基于90个HFD位点；根置于两类变体的分离边，仅用于展示。黑点阈值同图2，分支支持度按原始无根树的二分支重新映射。')
text('CENH3内部的深层关系则不稳定：植物、真菌及囊泡类代表没有各自全部形成单一分支，动物分支的UFBoot为63。90列HFD的模型拟合参数达130，且含多条近零内部枝（表C2），限制了深层拓扑的解释。局部BLASTP中，人CENP-A还可命中H3，说明共有折叠域的相似性不足以确认着丝粒功能。')

head('3.4　植物CENH3副本关系不等同于物种配对', 2, True)
text('植物子集的27条CENH3重新比对后保留111列，ModelFinder选择Q.insect+I+G4。该名称表示所选经验替换矩阵，不涉及样本物种的重新鉴定。大麦α、β没有组成只含两者的姐妹分支；大麦和野生黑麦的β副本相聚，支持度为89.8/83，尚未达到联合高支持阈值（图4）。')
picture(doc, F / '图4_植物CENH3复制与分化.png', 6.1)
caption(doc, '图4　25种植物的27条CENH3最大似然树。采用独立比对和修剪后的111个位点，Q.insect+I+G4模型，莱茵衣藻作参照根。大麦及野生黑麦的α、β标签按原始序列标识保留；黑点阈值同图2。')
text('这种拓扑与不同旁系同源副本在物种分化前后经历复制和保留的解释相容，但现有短序列及支持度不足以确定具体复制节点。Sanei等通过实验表明大麦α、β两类蛋白均可定位于着丝粒[6]；这一功能背景有助于理解为什么要同时保留两个副本。当前树比较的是副本间的序列关系，既不能由分支位置替代蛋白定位实验，也不能把副本树直接当作宿主物种树。')

head('四、讨论与结论', newpage=True)
head('4.1　从序列相似走向来源判断，还缺少什么', 2)
text('本次分析对小麦族重复与CRW的关系提供了明确的核酸层面支持，也在玉米BAC中识别了符合文献尺度的串联阵列。它们与早期研究的主要方向相符：反转录转座子可以为某些串联重复提供序列材料[3–4]。不过，本次选材本来就包含已知案例，这一结果应理解为对公开数据的重新检验，而不是对所有植物卫星来源比例的估计。CentO和CentC未命中也只限定于当前参考库，不能据此断言它们在演化上与转座子无关。')
text('对“来源于编码区”的判断尤其需要谨慎。BLASTX在这里检索的是REXdb保守域，而gag/pol中可能还包含不在域库中的低保守区域；短重复的移码、缺失和序列分化也会影响蛋白层面的匹配。因此，BLASTX阴性不否定核酸同源，也不能自动证明非编码来源。当前最有判别力的下一步，是回到相同CRW记录的原始基因组背景，核对完整LTR、开放阅读框及gag/pol边界，再结合相邻重复单元的连接点比较。这样才能区分编码区片段、LTR/UTR片段，以及仅随元件记录收录的共同侧翼重复。')
text('玉米案例还提醒我们把“形成重复阵列”与“获得着丝粒功能”分开。Sharma等报道的CRM4TR来自LTR/UTR，位于周着丝粒区，距当时界定的功能着丝粒约1.8 Mb[4]。本次BAC中的串联结构因此可以作为序列来源研究材料，却不是现成功能着丝粒的阳性标签。若后续要研究着丝粒形成，应在同一材料、同一组装中配对CENH3富集数据，检验重复阵列与实际染色质占据的关系。')

head('4.2　元件树、组蛋白树和着丝粒演化各说明什么', 2)
text('DNA和蛋白分析提供了不同尺度的信息。短核酸匹配有利于找到可能共享来源的片段；RT的保守位点适合比较较广范围的元件谱系；CENH3的HFD则保留了与非着丝粒H3可区分的信号。RT的分组部分重现了用于抽样的REXdb分类，不构成对元件着丝粒定位的独立验证。这三类信息可以相互参照，但未组成一套共同的宿主系统树，也未直接检验重复DNA与CENH3的协同演化。')
text('较高的分支支持度也不意味着所有演化问题都已解决。支持度反映当前取样、比对和模型下某个分支的可重复程度，不会补足90个HFD位点所缺少的信息。植物和远缘真核代表未稳定聚类，以及模型参数与位点数之间的不平衡，限制了深层解释。类似地，6个小麦族重复与CRW片段的邻接分析仅保留一个56.3%支持的内部支，其余关系未解决（附录C）；短重复可以支持局部关联，却不足以独立判定祖先方向。')
text('如果要进一步讨论起源事件，应针对具体家族增加近缘物种和保守侧翼，先判别直系与旁系同源，再与多个独立核基因得到的宿主物种树比较。只有在这些信息相互约束后，复制、丢失和重复扩增的先后顺序才更有可能得到区分。跨真核比较在本次实践中的作用，是检验哪些同源区域仍可比较，而非追求一张覆盖全部真核着丝粒的统一起源树。')

head('4.3　结论与课程实践认识', 2)
text('本研究在公开序列中重新识别了小麦族重复与CRW的显著核酸关联，并观察到玉米候选的串联结构；RT及组蛋白分析分别恢复了部分元件谱系和CENH3/H3分离。这些结果支持将LTR元件作为部分着丝粒相关重复的候选序列来源，但尚未独立确定具体编码边界、演化方向或功能着丝粒形成过程。')
text('这次实践中，最影响结论的往往是分析对象的界定：克隆长度不等于重复周期，数据库记录不等于完整元件，组蛋白相似也不等于功能相同。序列搜索用于提出并筛查关联，比对用于查看关联由哪些位点和结构支持，系统树再用于检验同源序列之间的关系。把这三步连起来，才能看清一个解释由哪些结果支撑，以及仍需补充哪些数据；这也是后续继续研究植物着丝粒起源时可以直接沿用的工作方式。')

head('参考文献', newpage=True)
refs = [
    'Naish M, Alonge M, Wlodzimierz P, et al. The genetic and epigenetic landscape of the Arabidopsis centromeres[J]. Science, 2021, 374(6569): eabi7489. DOI:10.1126/science.abi7489.',
    'Talbert PB, Masuelli RW, Tyagi AP, et al. Centromeric localization and adaptive evolution of an Arabidopsis histone H3 variant[J]. The Plant Cell, 2002, 14:1053–1066. DOI:10.1105/tpc.010425.',
    'Cheng ZJ, Murata M. A centromeric tandem repeat family originating from a part of Ty3/gypsy-retroelement in wheat and its relatives[J]. Genetics, 2003, 164:665–672. DOI:10.1093/genetics/164.2.665.',
    'Sharma A, Wolfgruber TK, Presting GG. Tandem repeats derived from centromeric retrotransposons[J]. BMC Genomics, 2013, 14:142. DOI:10.1186/1471-2164-14-142.',
    'Cheng Z, Dong F, Langdon T, et al. Functional rice centromeres are marked by a satellite repeat and a centromere-specific retrotransposon[J]. The Plant Cell, 2002, 14:1691–1704. DOI:10.1105/tpc.003079.',
    'Sanei M, Pickering R, Kumke K, et al. Loss of centromeric histone H3 (CENH3) from centromeres precedes uniparental chromosome elimination in interspecific barley hybrids[J]. PNAS, 2011, 108:E498–E505. DOI:10.1073/pnas.1103190108.',
    'Neumann P, Novák P, Hoštáková N, et al. Systematic survey of plant LTR-retrotransposons elucidates phylogenetic relationships of their polyprotein domains and provides a reference for element classification[J]. Mobile DNA, 2019, 10:1. DOI:10.1186/s13100-018-0144-1.',
    'Kuo YT, Ishii T, Fuchs J, et al. The evolutionary dynamics of repetitive DNA and its impact on the genome diversification in the genus Sorghum[J]. Frontiers in Plant Science, 2021, 12:729734. DOI:10.3389/fpls.2021.729734.',
    'Altschul SF, Madden TL, Schäffer AA, et al. Gapped BLAST and PSI-BLAST: a new generation of protein database search programs[J]. Nucleic Acids Research, 1997, 25:3389–3402. DOI:10.1093/nar/25.17.3389.',
    'Benson G. Tandem repeats finder: a program to analyze DNA sequences[J]. Nucleic Acids Research, 1999, 27:573–580. DOI:10.1093/nar/27.2.573.',
    'Rice P, Longden I, Bleasby A. EMBOSS: the European Molecular Biology Open Software Suite[J]. Trends in Genetics, 2000, 16:276–277. DOI:10.1016/S0168-9525(00)02024-2.',
    'Katoh K, Standley DM. MAFFT multiple sequence alignment software version 7: improvements in performance and usability[J]. Molecular Biology and Evolution, 2013, 30:772–780. DOI:10.1093/molbev/mst010.',
    'Capella-Gutiérrez S, Silla-Martínez JM, Gabaldón T. trimAl: a tool for automated alignment trimming in large-scale phylogenetic analyses[J]. Bioinformatics, 2009, 25:1972–1973. DOI:10.1093/bioinformatics/btp348.',
    'Minh BQ, Schmidt HA, Chernomor O, et al. IQ-TREE 2: new models and efficient methods for phylogenetic inference in the genomic era[J]. Molecular Biology and Evolution, 2020, 37:1530–1534. DOI:10.1093/molbev/msaa015.',
    'Kalyaanamoorthy S, Minh BQ, Wong TKF, et al. ModelFinder: fast model selection for accurate phylogenetic estimates[J]. Nature Methods, 2017, 14:587–589. DOI:10.1038/nmeth.4285.',
    'Hoang DT, Chernomor O, von Haeseler A, et al. UFBoot2: improving the ultrafast bootstrap approximation[J]. Molecular Biology and Evolution, 2018, 35:518–522. DOI:10.1093/molbev/msx281.',
]
refs = refs[:6] + [refs[7], refs[9], refs[6], refs[8]] + refs[10:]
for i, ref in enumerate(refs, 1):
    para(doc, f'[{i}] {ref}', 9, False)

# Retained appendix parts keep their original image/hyperlink relationships.
for node in appendix_nodes:
    body.insert(len(body) - 1, node)
# A saved blank end paragraph is harmless unless it inherits a page break.
if not doc.paragraphs[-1].text:
    doc.paragraphs[-1].paragraph_format.page_break_before = False

head('附录C　完整检索结果与补充系统发生分析', newpage=True)
text('表C1列出13个生物学查询和1个单列的技术阳性。目标数按记录ID去重，不按生物学独立来源计数；同一材料的不同查询形式保留各自结果。主结论采用DUST开启的检索，关闭过滤的结果用于查看低复杂度的影响。')
rows = list(csv.DictReader((R / 'results' / '卫星与元件检索详细表.tsv').open(encoding='utf8'), delimiter='\t'))
labels = ['CEN180，178 nt', 'CentO克隆，639 nt', 'CentC，156 nt', 'pBs301克隆，1087 nt', 'pBs301注释区，305 nt', 'CRM4TR候选，1369 nt', 'AB088402，301 nt', 'AB099945，245 nt', 'AB099946，253 nt', 'AB099947，297 nt', 'AB099948，223 nt', 'AB099949，263 nt', 'CentO共识，157 nt', '技术RT阳性，300 nt']
rr = []
for x, label in zip(rows, labels):
    hit = (x['hsp_length']+' / '+f"{float(x['pident']):.2f}%") if x['pident'] else '—'
    ev = f"{float(x['evalue']):.2e}" if x['evalue'] else '—'
    rr.append([label, x['blastn_subjects_dust_on']+'/'+x['blastn_subjects_dust_off'], x['best_subject'].replace('REXdb_', '') or '—', hit, ev])
table(doc, ['查询', '目标数 开／关', '最佳目标', 'HSP列数／一致度', 'E值'], rr, [1.65, .85, 1.1, 1.45, 1.05], 8)
caption(doc, '表C1　正式BLASTN完整摘要。开／关指DUST；技术阳性只检查流程。13个生物学查询的BLASTX在SEG开启及关闭时均无阈值内命中。技术阳性BLASTX达到5000目标保留上限，故不解释其目标总数。')
heading(doc, 'C.1　局部比对与模型诊断', 2)
text('305 nt注释区与CRW的Water比对为311列，242/311位点一致（77.8%），39/311列为缺口（12.5%），得分1051.5；相应BLASTN最佳HSP为292列、80.479%。HSP列数与Water列数采用不同局部范围和罚分，不能互换。')
table(doc, ['分析', '序列／保留列', '模型或距离', '主要诊断'], [
    ['跨真核组蛋白', '66 / 90 aa', 'LG+G4', '68个简约信息位点；参数130；16条近零内部枝'],
    ['HFD精确去重', '53 / 90 aa', 'LG+G4（固定）', '保留38个CENH3代表；CENH3/H3支持93.3/98'],
    ['跨宿主RT', '45 / 274 aa', 'LG+G4', '219个简约信息位点；缺口30.97%'],
    ['植物CENH3', '27 / 111 aa', 'Q.insect+I+G4', '68个简约信息位点；缺口1.94%'],
    ['小麦族重复及CRW', '7 / 195 nt', 'p距离，邻接法', '初始323列；完整删除缺口；仅一个56.3%内部支持支'],
], [1.2, .95, 1.25, 2.7], 8.5)
caption(doc, '表C2　比对及树推断的关键诊断。四组最大似然分析均保存1000条UFBoot重采样树；核酸邻接树采用1000次位点重采样，不与UFBoot支持混用。')

head('C.2　未折叠的组蛋白树', 2, True)
picture(doc, F / '图S1_全部66条组蛋白树.png', 5.8)
caption(doc, '图C1　完整66末端组蛋白最大似然树。与正文图3使用同一推断结果，仅取消H3折叠，便于核对全部标签。CENH3与H3的分离不等于真核物种树，分支长度以每位点替换数计。')

head('C.3　比对列的保留与变异情况', 2, True)
picture(doc, F / '图S2_比对修剪依据.png', 6.1)
caption(doc, '图C2　全长组蛋白比对的缺口比例与氨基酸信息熵。阴影对应人H3.1第45–135位锚定的原始比对第266–369列；该区间再经trimAl筛为90列，图中未逐列标记最终保留集合。曲线说明HFD锚定的依据，不表示自动筛列后即可解决深层系统发生关系。')
text('图1—4及图C1—C2均依据本项目保存的序列、比对和树文件绘制；PDF、SVG与300 dpi PNG位于figures。截图原图另置于该目录的数据库实操子目录。正文使用数值与results中的FINAL检索、analysis_summary.json及树输出逐项对应，旧版文档和分析记录保留。')

output = R / 'reports' / 'pku26gXr3_课程论文_修订版_含附录.docx'
doc.save(output)
(Q / '修订正文.md').write_text('\n\n'.join(manuscript), encoding='utf8')
(Q / '修订说明.md').write_text('''# 修订依据与文字处理

修订对象：已合并课程报告。原始序列、BLAST、比对及树输出保持不变。

## 结果安排

| 内容 | 作用 | 位置 |
|---|---|---|
| pBs301—CRW核酸匹配与过滤开关 | 主要结果及必要稳健性条件 | 3.1，图1，表2 |
| CRM4TR串联结构及部分同源 | 对照案例与解释边界 | 3.1，4.1 |
| CEN180端部匹配、CentO/CentC无命中 | 限定主要结论范围 | 3.1 |
| BLASTX阴性及域库覆盖限制 | 改变编码区来源解释的重要条件 | 方法2.3，结果3.1，讨论4.1 |
| RT谱系 | 元件比较；已知分类的部分重现 | 3.2 |
| CENH3/H3分离与HFD去重 | 主要蛋白比较及敏感性 | 3.3 |
| 短序列、模型参数、低支持拓扑 | 限定深层系统发生解释 | 3.3，4.2，表C2 |
| 全部查询、Water罚分与诊断 | 完整性和复现 | 附录C |
| 软件操作、文件哈希和截图 | 来源与复现 | 附录B |

## 主要改写

- 背景从具体生物学现象进入，分别界定重复DNA来源和功能着丝粒形成。
- 方法增加每一组材料为何选择、比较对象是什么、数据库实际覆盖什么。
- 正文区分pBs301查询长度与文献所述串联部分长度；去掉将301 nt称为严格单体的表述。
- 明确CRM4TR的文献定位为周着丝粒，不把TRF结构当作功能标签。
- BLASTX阴性只解释为未命中保守域；保守域库不能穷尽gag/pol编码区。
- 将RT树写成既有分类在所选RT上的部分重现，避免把标签来源当作独立验证。
- 将树的观察、局部解释与讨论区分，删除反复出现的辩护式句子和工具清单。
- 主文保留决定解释的诊断，完整数值、辅助图和复现记录集中于附录。

## 术语统一

卫星DNA指串联重复类材料；候选阵列与功能着丝粒分开。CENH3统一指跨物种的着丝粒H3变体，人条目注明CENP-A。H3对照指非着丝粒H3，允许H3.1/H3.2/H3.3。RT、HFD首次定义，后文统一。HSP指局部比对片段，不能解释为全长一致度。
''', encoding='utf8')
def main_text(document):
    lines = []
    for p in document.paragraphs:
        if p.text == '参考文献':
            break
        lines.append(p.text)
    return '\n'.join(lines)

def results_lengths(document):
    current, lengths = None, {}
    for p in document.paragraphs:
        if re.match(r'^3\.[1-4][　 ]', p.text):
            current = p.text[:3]
            lengths[current] = 0
        elif p.style.name == 'Heading 1' and current:
            break
        elif current:
            lengths[current] += len(p.text)
    return lengths

old_document = Document(source)
(Q / '字数与结构.json').write_text(json.dumps(dict(count_basis='Paragraph characters, including captions; excluding tables and bibliography, same rule for both versions', old_main_characters=len(main_text(old_document)), new_main_characters=len(main_text(doc)), results_before=results_lengths(old_document), results_after=results_lengths(doc), old_images=14, new_images=len(doc.inline_shapes), bibliography=16, output=str(output)), ensure_ascii=False, indent=2), encoding='utf8')
print(output)
print('Images', len(doc.inline_shapes), 'Tables', len(doc.tables))
