// 生成两份 Word：pku26gXr3.docx（报告正文草稿）+ 操作手册.docx
"use strict";
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  HeadingLevel, AlignmentType, WidthType, ShadingType, BorderStyle,
  LevelFormat, Footer, PageNumber,
} = require("docx");
const fs = require("fs");
const path = require("path");

const SONG = { ascii: "Times New Roman", hAnsi: "Times New Roman", eastAsia: "宋体" };
const HEI  = { ascii: "Arial", hAnsi: "Arial", eastAsia: "黑体" };
const MONO = { ascii: "Consolas", hAnsi: "Consolas", eastAsia: "宋体" };

// 迷你标记：*斜体*  **粗体**  ==黄色高亮（必须替换为实测）==
function runs(text, base = {}) {
  const out = [];
  const re = /(\*\*[^*]+\*\*|==[^=]+==|\*[^*]+\*)/g;
  let last = 0, m;
  const push = (t, o) => t && out.push(new TextRun({ text: t, font: SONG, size: base.size ?? 24, ...base, ...o }));
  while ((m = re.exec(text))) {
    push(text.slice(last, m.index), {});
    const s = m[0];
    if (s.startsWith("**")) push(s.slice(2, -2), { bold: true });
    else if (s.startsWith("==")) push(s.slice(2, -2), { highlight: "yellow" });
    else push(s.slice(1, -1), { italics: true });
    last = m.index + s.length;
  }
  push(text.slice(last), {});
  return out;
}

const P = (t, o = {}) => new Paragraph({
  children: runs(t, o.run),
  alignment: o.align ?? AlignmentType.JUSTIFIED,
  indent: o.noIndent ? undefined : { firstLine: 480 },
  spacing: { before: 0, after: 80, line: 360 },
});
const H1 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun({ text: t, font: HEI, size: 28, bold: true })] });
const H2 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun({ text: t, font: HEI, size: 24, bold: true })] });
const BL = (t) => new Paragraph({ numbering: { reference: "bul", level: 0 }, children: runs(t), spacing: { after: 60, line: 340 } });
const NL = (t, ref = "num") => new Paragraph({ numbering: { reference: ref, level: 0 }, children: runs(t), spacing: { after: 60, line: 340 } });
const CODE = (t) => new Paragraph({
  children: [new TextRun({ text: t, font: MONO, size: 18 })],
  shading: { type: ShadingType.CLEAR, fill: "F2F2F2" },
  indent: { left: 360 }, spacing: { before: 20, after: 20 },
});
const CAP = (t) => new Paragraph({ alignment: AlignmentType.CENTER, children: runs(t, { size: 20 }), spacing: { before: 60, after: 160 } });
const FIG = (t) => new Paragraph({
  alignment: AlignmentType.CENTER,
  border: { top: { style: BorderStyle.DASHED, size: 6, color: "999999", space: 8 }, bottom: { style: BorderStyle.DASHED, size: 6, color: "999999", space: 8 },
            left: { style: BorderStyle.DASHED, size: 6, color: "999999", space: 8 }, right: { style: BorderStyle.DASHED, size: 6, color: "999999", space: 8 } },
  spacing: { before: 200, after: 60 },
  children: [new TextRun({ text: t, font: SONG, size: 20, color: "808080" })],
});

function table(rows, widths, fs = 19) {
  const total = widths.reduce((a, b) => a + b, 0);
  const bd = { style: BorderStyle.SINGLE, size: 4, color: "999999" };
  return new Table({
    width: { size: total, type: WidthType.DXA }, columnWidths: widths,
    rows: rows.map((r, i) => new TableRow({
      tableHeader: i === 0,
      children: r.map((c, j) => new TableCell({
        width: { size: widths[j], type: WidthType.DXA },
        borders: { top: bd, bottom: bd, left: bd, right: bd },
        shading: i === 0 ? { type: ShadingType.CLEAR, fill: "E7E6E6" } : undefined,
        margins: { top: 50, bottom: 50, left: 80, right: 80 },
        children: [new Paragraph({ children: runs(c, { size: fs, bold: i === 0 }), spacing: { after: 0 } })],
      })),
    })),
  });
}

function makeDoc(children, title) {
  return new Document({
    title,
    styles: {
      default: { document: { run: { font: SONG, size: 24 } } },
      paragraphStyles: [
        { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
          run: { font: HEI, size: 28, bold: true }, paragraph: { spacing: { before: 280, after: 120 }, keepNext: true, outlineLevel: 0 } },
        { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
          run: { font: HEI, size: 24, bold: true }, paragraph: { spacing: { before: 200, after: 80 }, keepNext: true, outlineLevel: 1 } },
      ],
    },
    numbering: { config: [
      { reference: "bul", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 480, hanging: 240 } } } }] },
      ...["num", "num2", "num3", "num4", "num5"].map((r) => ({ reference: r, levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 480, hanging: 300 } } } }] })),
    ] },
    sections: [{
      properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1440, bottom: 1440, left: 1588, right: 1588 } } },
      footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ children: [PageNumber.CURRENT], size: 18 })] })] }) },
      children,
    }],
  });
}

// ════════════════════════════════════════════════════════════
// 文档一：报告正文
// ════════════════════════════════════════════════════════════
const W = 8730; // 正文宽度 DXA
const report = [
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 120 },
    children: [new TextRun({ text: "《实用生物信息技术》个人总结报告", font: HEI, size: 32, bold: true })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 80 },
    children: [new TextRun({ text: "植物着丝粒卫星 DNA 的 LTR 反转录转座子来源：", font: HEI, size: 26 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 160 },
    children: [new TextRun({ text: "基于序列比对、相似性搜索与跨真核系统发生的分析", font: HEI, size: 26 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 240 },
    children: runs("姓名：【　　】　学号：【　　】　分组：【pku26gX】　　2026 年 12 月", { size: 21 }) }),

  H1("一、研究背景"),
  P("着丝粒是染色体上组装动粒、牵引姐妹染色单体分离的区域。它的功能在真核生物中高度保守，承载它的 DNA 却变化极快：拟南芥着丝粒由约 178 bp 的 CEN180 卫星阵列构成，水稻和玉米分别以 155 bp 的 CentO 与 156 bp 的 CentC 为主，近缘物种之间的着丝粒卫星往往无法比对。决定着丝粒位置的是表观标记——组蛋白 H3 变体 CENH3（动物中称 CENP-A）取代常规 H3 组装成着丝粒核小体，DNA 序列本身并不直接编码着丝粒身份。"),
  P("植物着丝粒除卫星外还富集 Ty3/gypsy 类 LTR 反转录转座子，其中 CRM（Centromeric Retrotransposon of Maize）谱系在禾本科等类群中特异性地插入着丝粒。CRM 属于 chromovirus 支系，其整合酶 C 端带有染色质结构域（chromodomain），被认为负责把元件引导到特定染色质。chromovirus 广泛分布于植物、真菌和部分脊椎动物，这为把植物着丝粒 TE 放到全真核背景中比较提供了条件。"),
  P("我所在课题组的研究方向是被子植物着丝粒的起源与演化。课题中的一个核心假设是：着丝粒卫星阵列可以从 LTR 反转录转座子内部区段（*gag*/*pol* 编码区）取材，经串联扩增形成新的卫星家族。小麦族中已报道过源自 Ty3/gypsy 元件的着丝粒串联重复（Cheng & Murata 2003），禾本科中也发现了来源于 CRM 的串联重复（Sharma et al. 2013）。本报告利用课程所学的三类方法，围绕着丝粒的三个组成要素各提一个问题："),
  NL("**卫星 DNA（序列比对 + 相似性搜索）**：植物着丝粒卫星单体能否在 LTR 反转录转座子中找到同源区段？若能，落在元件的哪个结构域？", "num"),
  NL("**LTR 反转录转座子（相似性搜索 + 系统发生）**：植物着丝粒特异的 CRM 在真核生物 chromovirus 中处于什么位置，是植物独有的分支吗？", "num"),
  NL("**组蛋白 CENH3（系统发生）**：跨真核生物的 CENH3 是否构成单系？植物内部是否存在谱系特异的 CENH3 复制？", "num"),
  P("卫星 DNA 在界与界之间没有可比的同源性，因此卫星分析限定在植物内部；“联合真核生物”的比较通过 CENH3 和 chromovirus 两条蛋白序列线完成。"),

  H1("二、数据与方法"),
  H2("2.1 物种与序列选择"),
  P("序列分三组收集（表 1）。CENH3 组覆盖真核生物的三个主要类群（泛植物、后鞭毛生物、SAR/囊泡藻类），并收入同物种的常规 H3 作对照，以判断 CENH3 是否在各谱系中独立地从 H3 分化。chromovirus 组以 REXdb 中植物 Ty3/gypsy 各谱系的逆转录酶（RT）结构域为主体，补充 GyDB 收录的真菌和脊椎动物 chromovirus，以非 chromovirus 的 Ty3/gypsy（Athila、Tat）为参照、Ty1/copia 为外群。卫星组选取四个代表性植物着丝粒卫星，其中小麦族重复为文献报道的阳性对照。"),
  table([
    ["序列组", "物种 / 元件", "序列类型", "数据来源"],
    ["CENH3", "拟南芥、水稻、玉米、大麦（αCENH3、βCENH3）、小立碗藓、莱茵衣藻", "CENH3 蛋白 + 同种 H3.3", "UniProt；TAIR；Ensembl Plants；Phytozome"],
    ["CENH3", "人、小鼠、果蝇（CID）、秀丽线虫（HCP-3）、酿酒酵母（Cse4）、裂殖酵母（Cnp1）", "CENH3/CENP-A 蛋白 + 同种 H3", "UniProt；FlyBase；WormBase；SGD；PomBase"],
    ["CENH3", "恶性疟原虫、嗜热四膜虫", "CENH3 蛋白", "UniProt；PlasmoDB"],
    ["Chromovirus", "植物 CRM、Tekay、Reina、Galadriel", "RT 结构域蛋白（及 CHD 结构域）", "REXdb Viridiplantae v3.0（DANTE）"],
    ["Chromovirus", "真菌、脊椎动物 chromovirus（如稻瘟菌 MAGGY）", "RT 结构域蛋白", "GyDB；NCBI Protein"],
    ["参照 / 外群", "Athila、Tat（Ty3/gypsy 非 chromo）；Ty1/copia", "RT 结构域蛋白", "REXdb"],
    ["卫星", "拟南芥 CEN180、水稻 CentO、玉米 CentC、小麦族着丝粒串联重复", "卫星单体核酸序列", "NCBI Nucleotide；Melters et al. 2013 附表；原文献"],
    ["卫星（可选）", "课题数据集中 3–5 个已知含元件匹配的卫星家族", "卫星单体共识序列", "课题组数据"],
  ], [1250, 3000, 1980, 2500]),
  CAP("表 1　分析所用物种、序列类型与数据来源"),

  H2("2.2 序列获取"),
  P("CENH3 在 UniProt 中按基因名（CENPA、CENH3、HTR12、CSE4、cnp1、Cid、hcp-3）结合物种名检索，优先使用 Swiss-Prot 审核条目，如人 CENP-A（P49450）、酿酒酵母 Cse4（P36012，YKL049C）、拟南芥 CENH3（AT1G01370）；没有审核条目的物种以人 CENP-A 为查询在该物种蛋白组中 BLASTP 获取，并用反向 BLAST 确认最佳命中回到 CENH3 而非常规 H3。REXdb 直接提供按谱系归类的蛋白结构域序列，下载后提取 RT 结构域。卫星单体从 NCBI Nucleotide 以 “CentO”“CentC”“CEN180” 等关键词检索下载。全部序列以“物种缩写_序列名”统一命名，保存为 FASTA。"),

  H2("2.3 序列比对"),
  P("双序列比对用于卫星与元件的直接比较。将每个卫星单体与课题中邻近着丝粒的 CRM 全长元件做 Smith-Waterman 局部比对（EMBOSS Water，EDNAFULL 矩阵，gap open 10，extend 0.5），记录匹配长度、一致度与在元件上的坐标；同时画点阵图（EMBOSS dotmatcher，窗口 10、阈值 23），直观判断卫星是否对应元件内部的连续区段。另取一段约 5 kb 的卫星阵列做自身点阵图，展示串联重复的周期结构。多序列比对用于建树：蛋白序列用 MAFFT L-INS-i（--localpair --maxiterate 1000），再以 trimAl（-automated1）去除比对不可靠的列。CENH3 的 N 端尾部长度和序列在谱系间几乎没有可比性，修剪后只保留组蛋白折叠域（HFD）。"),

  H2("2.4 数据库相似性搜索"),
  P("卫星来源问题采用两级搜索。第一级 BLASTN：用卫星单体搜索植物 TE 核酸库（TREP 与课题 TE 注释库合并建库），参数 -task blastn -evalue 1e-5，得到命中元件与坐标。第二级 BLASTX：把单体翻译后搜索 REXdb 蛋白结构域库，参数 -evalue 1e-3，确定匹配落在 GAG、PROT、RT、RH、INT 还是 CHD 结构域；BLASTX 在蛋白水平比对，对已经分化的古老来源更敏感。CENH3 用人 CENP-A 和拟南芥 CENH3 分别对 Swiss-Prot 做 BLASTP，比较命中列表中 CENH3 与常规 H3 的 E 值和一致度分布。chromovirus 用 CRM 的 CHD 结构域对 NCBI nr 做 BLASTP，统计命中在真核类群中的分布。"),
  table([
    ["分析", "程序", "查询", "数据库", "关键参数"],
    ["卫星来源（核酸）", "BLASTN", "卫星单体", "TREP + 课题 TE 库", "-task blastn, E < 1e-5"],
    ["卫星来源（蛋白）", "BLASTX", "卫星单体", "REXdb 结构域", "E < 1e-3"],
    ["CENH3 同源检索", "BLASTP", "HsCENP-A、AtCENH3", "Swiss-Prot；各物种蛋白组", "E < 1e-5；反向 BLAST"],
    ["CHD 分布", "BLASTP", "CRM CHD 结构域", "NCBI nr", "E < 1e-5，max 500"],
  ], [1700, 1050, 1700, 2180, 2100]),
  CAP("表 2　相似性搜索设置"),

  H2("2.5 系统发生分析"),
  P("CENH3 与 chromovirus RT 两个数据集分别用 IQ-TREE 2 构建最大似然树：ModelFinder 按 BIC 自动选择替换模型，超快自展（UFBoot）1000 次与 SH-aLRT 1000 次评估节点支持，以 UFBoot ≥ 95% 且 SH-aLRT ≥ 80% 视为可靠。CENH3 树以常规 H3 作参照，chromovirus 树以 Ty1/copia 定根。建好的树在 iTOL 中按类群着色展示。卫星若在 2.4 中找到元件来源，则把卫星单体与对应元件区段的多个拷贝合并比对、建邻接树，检查卫星单体是否嵌套在元件拷贝之中，借此判断取材方向。"),
  CODE("mafft --localpair --maxiterate 1000 cenh3.faa > cenh3.aln"),
  CODE("trimal -in cenh3.aln -out cenh3.trim -automated1"),
  CODE("iqtree2 -s cenh3.trim -m MFP -B 1000 -alrt 1000 -T AUTO --prefix cenh3"),

  H1("三、结果"),
  P("【使用说明：黄色高亮内容是根据文献给出的预期结果，提交前必须换成你自己跑出的结果；方括号内为待填数值。完成后删除本段。】", { run: { color: "C00000" }, noIndent: true }),

  H2("3.1 卫星单体与 LTR 反转录转座子的同源性"),
  P("四个代表性卫星中，==小麦族着丝粒串联重复在 BLASTN 和 BLASTX 中均命中 Ty3/gypsy 元件，匹配长度【　】bp、一致度【　】%，BLASTX 定位到元件的【　】结构域==；==拟南芥 CEN180、水稻 CentO 和玉米 CentC 未检出 E < 1e-5 的 TE 命中==。点阵图（图 1）中，阳性卫星在元件内部表现为一段连续的斜线，说明卫星单体对应元件的一个完整区段，而非多个短片段拼接而成。课题数据集中挑选的【　】个家族里，==【　】个命中元件，且匹配集中在 gag/pol 编码区==。"),
  FIG("[图 1　插入：(a) 阳性卫星单体 vs CRM 全长元件点阵图；(b) 卫星阵列自身点阵图]"),
  CAP("图 1　卫星单体与 LTR 反转录转座子的点阵比对"),
  P("这一结果把“卫星从元件取材”从个别例子推广到可检验的模式：取材发生在部分谱系，取材区段偏向编码区。CEN180、CentO、CentC 没有检出来源，可能是它们形成时间早、序列已高度分化，也可能来自其他途径，单凭相似性搜索无法区分这两种情况。"),

  H2("3.2 CRM 在真核生物 chromovirus 中的位置"),
  P("RT 结构域比对修剪后保留【　】个位点，ModelFinder 选择【　】模型。最大似然树（图 2）中，==植物、真菌和脊椎动物的 chromovirus 共同构成一个支持度较高的分支（UFBoot【　】%），与 Athila、Tat 等非 chromovirus 的 Ty3/gypsy 分开==；==在植物内部，CRM、Tekay、Reina、Galadriel 各自单系，CRM 形成植物特有的分支==。CHD 结构域的 BLASTP 命中【　】条，==分布于【　】个真核门类==。"),
  FIG("[图 2　插入：chromovirus RT 结构域最大似然树（iTOL，按植物/真菌/动物着色，标出 CRM 分支）]"),
  CAP("图 2　真核生物 chromovirus RT 结构域系统发生树"),
  P("chromodomain 引导整合的能力在真核生物中由来已久，而 CRM 偏好着丝粒是植物谱系内部获得的特性。这意味着植物着丝粒中的 TE 是本地演化出来的“定向插入者”，它们持续向着丝粒输送序列，也就为卫星从元件取材提供了原料。"),

  H2("3.3 CENH3 的跨真核演化"),
  P("HFD 比对显示，CENH3 与常规 H3 的 α1、α2、α3 螺旋可以对齐，==CENH3 的 loop 1 普遍比 H3 长【　】个氨基酸==。BLASTP 中，人 CENP-A 对 Swiss-Prot 的命中里，==各物种 CENH3 与常规 H3 的 E 值相互交错，仅凭 E 值无法区分两者==，因此需要反向 BLAST 和建树来确认直系关系。最大似然树（图 3）中，==常规 H3 聚为一个短枝分支，各谱系 CENH3 枝长明显更长，界之间的 CENH3 关系支持度较低（UFBoot <【　】%）==；==大麦 αCENH3 与 βCENH3 先相互聚在一起，说明二者来自禾本科内部的复制==。"),
  FIG("[图 3　插入：CENH3 + H3 最大似然树（HFD 区段），标出大麦 α/βCENH3]"),
  CAP("图 3　真核生物 CENH3 与常规 H3 系统发生树"),
  P("CENH3 的长枝与着丝粒 DNA 的快速变化相互对应：着丝粒序列一变，结合它的 CENH3 也在承受选择（Talbert et al. 2004）。蛋白层面的保守功能和 DNA 层面的不断更替由此连接起来。"),

  H1("四、总结"),
  P("三组分析共同指向一个分工明确的着丝粒模型。CENH3 是真核生物共有、古老的表观标记，但它自身随着丝粒 DNA 快速演化；chromovirus 的染色质定向能力起源古老，CRM 在植物中获得了着丝粒偏好；卫星 DNA 则是谱系内部的产物，其中一部分直接从这些着丝粒 TE 的编码区取材。对我的课题来说，这个小课题用独立的公共数据和标准流程验证了“卫星来源于 LTR 反转录转座子内部区段”这一假设的可检验性，并给出了一套可以放大到数百个物种的分析方案。"),
  P("这项分析也有明确的局限。物种取样较少，CENH3 树的长枝可能产生长枝吸引；BLAST 对高度分化的古老来源灵敏度有限，检测不到来源不等于没有来源；卫星与元件的同源只能说明二者共享序列，取材方向需要靠系统发生嵌套关系和元件年龄进一步确认。"),
  P("通过本课程，我对三类方法的理解是：双序列比对和点阵图回答“两条序列哪里相似”，数据库搜索回答“这条序列在已知世界里像谁”，系统发生分析回答“这些相似是怎样演化来的”。E 值依赖数据库大小、BLASTX 比 BLASTN 更能捕捉远缘同源、比对修剪会直接影响树的拓扑，这几点是我在实际操作中体会最深的。"),

  H1("参考文献"),
  ...[
    "Cheng ZJ, Murata M. A centromeric tandem repeat family originating from a part of Ty3/gypsy-retroelement in wheat and its relatives. Genetics, 2003, 164: 665–672.",
    "Sharma A, Wolfgruber TK, Presting GG. Tandem repeats derived from centromeric retrotransposons. BMC Genomics, 2013, 14: 142.",
    "Neumann P, Navrátilová A, Koblížková A, et al. Plant centromeric retrotransposons: a structural and cytogenetic perspective. Mobile DNA, 2011, 2: 4.",
    "Neumann P, Novák P, Hoštáková N, Macas J. Systematic survey of plant LTR-retrotransposons elucidates phylogenetic relationships of their polyprotein domains and provides a reference for element classification. Mobile DNA, 2019, 10: 1.",
    "Gorinšek B, Gubenšek F, Kordiš D. Evolutionary genomics of chromoviruses in eukaryotes. Molecular Biology and Evolution, 2004, 21: 781–798.",
    "Malik HS, Henikoff S. Phylogenomics of the nucleosome. Nature Structural Biology, 2003, 10: 882–891.",
    "Talbert PB, Bryson TD, Henikoff S. Adaptive evolution of centromere proteins in plants and animals. Journal of Biology, 2004, 3: 18.",
    "Sanei M, Pickering R, Kumke K, et al. Loss of centromeric histone H3 (CENH3) from centromeres precedes uniparental chromosome elimination in interspecific barley hybrids. PNAS, 2011, 108: E498–E505.",
    "Melters DP, Bradnam KR, Young HA, et al. Comparative analysis of tandem repeats from hundreds of species reveals unique insights into centromere evolution. Genome Biology, 2013, 14: R10.",
    "Minh BQ, Schmidt HA, Chernomor O, et al. IQ-TREE 2: new models and efficient methods for phylogenetic inference in the genomic era. Molecular Biology and Evolution, 2020, 37: 1530–1534.",
  ].map((t) => new Paragraph({ numbering: { reference: "num2", level: 0 }, children: runs(t, { size: 20 }), spacing: { after: 40 } })),
  P("【参考文献卷期页码凭记忆整理，提交前请逐条在 PubMed 核对。】", { run: { color: "C00000", size: 20 }, noIndent: true }),
];

// ════════════════════════════════════════════════════════════
// 文档二：操作手册（不提交）
// ════════════════════════════════════════════════════════════
const manual = [
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 200 },
    children: [new TextRun({ text: "r3 报告操作手册（自用，不提交）", font: HEI, size: 32, bold: true })] }),
  P("截止：**12/13（周日）22:00**，文件名 **pku26gXr3.pdf**（X 换成组号），邮件主题 **GXA**（如 G1A），抄送助教。下面的步骤全部可以用网页工具完成，不依赖集群；有集群账号的话命令行版本更快。", { noIndent: true }),

  H1("一、时间安排"),
  table([
    ["时间", "任务", "产出"],
    ["12/11 晚", "下载全部序列（第二节），整理成 3 个 FASTA", "cenh3.faa、rt.faa、sat.fna"],
    ["12/12 上午", "BLAST 搜索 + 点阵图（第三节 1–3 步）", "BLAST 表格、图 1"],
    ["12/12 下午", "MAFFT → trimAl → IQ-TREE 两棵树（第三节 4–5 步）", "两个 .treefile"],
    ["12/12 晚", "iTOL 出图，填写结果数值，替换黄色高亮", "图 2、图 3、完整正文"],
    ["12/13 白天", "核对参考文献，通读，导出 PDF，发邮件", "pku26gXr3.pdf"],
  ], [1500, 4730, 2500]),

  H1("二、序列清单与下载方式"),
  H2("2.1 CENH3 + 常规 H3（约 25 条）"),
  table([
    ["物种", "CENH3 名称", "查找方式", "同时下载"],
    ["*Homo sapiens*", "CENP-A", "UniProt P49450（已确认）", "H3.3（H3F3A）"],
    ["*Mus musculus*", "Cenpa", "UniProt 搜 gene:Cenpa organism:mouse", "H3.3"],
    ["*Saccharomyces cerevisiae*", "Cse4", "UniProt P36012 / SGD YKL049C（已确认）", "HHT1"],
    ["*Schizosaccharomyces pombe*", "Cnp1", "PomBase 搜 cnp1", "hht1"],
    ["*Drosophila melanogaster*", "CID", "FlyBase 搜 Cid（CG13329，请核对）", "H3.3A"],
    ["*Caenorhabditis elegans*", "HCP-3", "WormBase 搜 hcp-3", "his-72（H3.3）"],
    ["*Arabidopsis thaliana*", "CENH3/HTR12", "TAIR AT1G01370（已确认）", "HTR5（H3.3）"],
    ["*Oryza sativa*", "OsCENH3", "UniProt/RAP-DB 搜 CENH3 rice", "H3.3"],
    ["*Zea mays*", "ZmCENH3", "UniProt/MaizeGDB 搜 CENH3", "H3.3"],
    ["*Hordeum vulgare*", "αCENH3、βCENH3", "NCBI Protein 搜 “barley alphaCENH3 / betaCENH3”", "H3.3"],
    ["*Physcomitrium patens*", "CENH3", "人 CENP-A 在 Phytozome 中 BLASTP", "—"],
    ["*Chlamydomonas reinhardtii*", "CENH3", "人 CENP-A 在 Phytozome 中 BLASTP", "—"],
    ["*Plasmodium falciparum*", "CenH3", "PlasmoDB / UniProt 搜 CENH3 Plasmodium", "—"],
    ["*Tetrahymena thermophila*", "Cna1", "UniProt 搜 Cna1 Tetrahymena", "—"],
  ], [2300, 1500, 3230, 1700], 18),
  P("规则：凡是不是 Swiss-Prot 审核条目、靠 BLAST 找到的，一定做反向 BLAST（把命中序列 BLASTP 回人蛋白组，最佳命中应为 CENP-A 而不是 H3.3），否则可能把常规 H3 当成 CENH3。", { noIndent: true }),

  H2("2.2 Chromovirus RT 结构域（约 40–60 条）"),
  BL("**REXdb**：RepeatExplorer 网站 / DANTE 工具页面提供 Viridiplantae v3.0 蛋白结构域库下载。按谱系名筛选 RT 结构域：CRM、Tekay、Reina、Galadriel 各取 8–10 条；Athila、Tat 各取 5 条；Ty1/copia（如 Ale、SIRE）取 3–5 条作外群。"),
  BL("**GyDB**（gydb.org）：Chromoviridae 页面下载真菌（如 MAGGY、skippy）和脊椎动物 chromovirus 的 RT 结构域，共 8–10 条。网站打不开时，在 NCBI Protein 搜 “chromovirus reverse transcriptase fungi”。"),
  BL("课题已有 TE 注释的话，直接从 DANTE 结果里抽 CRM 的 RT 和 CHD 结构域，最省事。"),

  H2("2.3 卫星单体"),
  BL("NCBI Nucleotide 搜 “CentO rice”“CentC maize”“Arabidopsis 180 bp centromeric repeat”，各取 1–3 条单体。"),
  BL("阳性对照：Cheng & Murata 2003（Genetics）原文给出的序列号；Sharma et al. 2013（BMC Genomics）附表中的 CRM 来源串联重复。"),
  BL("课题数据集：从“含元件匹配”的 23.6% 家族中挑 3–5 个共识序列，再挑 2 个无匹配家族作对照。"),
  BL("CRM 全长元件：从课题 TE 库或 TREP 取 1–2 条玉米/水稻 CRM，用于点阵图。"),

  H1("三、分析步骤"),
  NL("**点阵图**（图 1）：EBI EMBOSS dotmatcher 网页版，序列 1 = CRM 全长元件，序列 2 = 卫星单体；窗口 10，阈值 23。阵列自身点阵图把同一段 5 kb 阵列同时作为两条输入。截图即可。局部比对用 EMBOSS Water，记录匹配长度、一致度、元件坐标。", "num3"),
  NL("**BLASTN**：NCBI 网页 BLAST 不能直接用自建库，可用两种办法：①本地/集群 makeblastdb 建 TE 库；②网页 BLAST 的 “Align two or more sequences”，把卫星单体和若干 CRM 元件一起提交。", "num3"),
  NL("**BLASTX**：单体对 REXdb 蛋白库。本地：makeblastdb -dbtype prot；blastx -query sat.fna -db rexdb -evalue 1e-3 -outfmt 6。命中的 subject 名带结构域标签（GAG/PROT/RT/RH/INT/CHD），统计即可。", "num3"),
  NL("**BLASTP（CENH3）**：NCBI BLASTP，查询 P49450，数据库 UniProtKB/Swiss-Prot，下载命中表；看 CENH3 与 H3 的 E 值是否交错，写进 3.3。", "num3"),
  NL("**多序列比对**：EBI MAFFT 网页版，策略选 L-INS-i；下载比对后用 trimAl（命令行或 Phylemon 网页）-automated1。CENH3 比对在 Jalview 中打开，把 HFD 之前的 N 端尾部手动删掉。", "num3"),
  NL("**建树**：IQ-TREE 网页服务器（iqtree.cibiv.univie.ac.at），Model 选 Auto，勾选 Ultrafast bootstrap 1000 和 SH-aLRT 1000。约 25–60 条蛋白序列几分钟即可跑完。", "num3"),
  NL("**出图**：.treefile 上传 iTOL；CENH3 树按界着色、H3 用灰色；chromovirus 树以 Ty1/copia 定根，按植物/真菌/动物着色，标出 CRM 分支。导出 PNG（300 dpi）插入 Word 的图框位置。", "num3"),

  H1("四、结果判读：跑出来和预期不一样怎么改"),
  table([
    ["位置", "预期（文献）", "如果结果不同"],
    ["3.1 CEN180/CentO/CentC", "无 TE 命中", "若有命中：如实写，并检查是否只是短片段或低复杂度区（加 -dust yes 重跑）"],
    ["3.1 小麦族阳性对照", "命中 Ty3/gypsy", "若无命中：多半是序列取错或 E 值太严，放宽到 1e-3 再试；仍无则检查原文序列号"],
    ["3.2 chromovirus 单系", "植物+真菌+动物合为一支", "若不单系：如实写“支持度不足以确定”，讨论 RT 位点少的影响"],
    ["3.2 CRM 单系", "植物特有单系", "这是 REXdb 的分类基础，基本不会错；若错，先查是否混入了错误标签的序列"],
    ["3.3 CENH3 关系", "界间支持度低、枝长", "若 CENH3 合为一个高支持分支：改写为“支持 CENH3 单一起源”，引用 Malik & Henikoff 2003 讨论"],
    ["3.3 大麦 α/β", "二者先聚", "若不先聚：检查是否下载成了别的禾本科 CENH3"],
  ], [2200, 2400, 4130], 18),
  P("**再次提醒**：正文黄色高亮是按文献写的预期结果，不是你跑出来的数据。提交前每一处都必须换成实测结果，并删除红色说明文字；不替换就提交属于编造数据。参考文献是我凭记忆整理的，卷期页码请逐条在 PubMed 核对。", { noIndent: true, run: { color: "C00000" } }),
];

(async () => {
  const outDir = __dirname;
  fs.writeFileSync(path.join(outDir, "pku26gXr3.docx"), await Packer.toBuffer(makeDoc(report, "实用生物信息技术个人总结报告")));
  fs.writeFileSync(path.join(outDir, "r3操作手册.docx"), await Packer.toBuffer(makeDoc(manual, "r3 操作手册")));
  console.log("done");
})();
