# 复现范围与操作

本项目保存三层信息：输入快照、原分析结果、独立重跑结果。`results/reference`和`results/expansion_v2`为发布证据；重跑输出到`work`，不能覆盖基准。完整来源导入记录见`metadata/snapshot_import.json`。

## 已实际执行

2026-12-12在Windows的WSL Ubuntu运行。Python3.11.15、Biopython1.88、NumPy1.26.4、Matplotlib3.11.1；BLAST+2.12.0、MAFFT7.505、EMBOSS6.6.0、TRF4.10.0rc2、IQ-TREE2.4.0、trimAl1.5.1。Word构建另在Windows Python3.12.14/python-docx1.2.0执行，PDF由Microsoft Word原生导出。

`environment.yml`列出可安装版本；**尚未实测全新Conda环境的求解**。WSL实际复跑使用已有生信环境＋隔离的python-docx1.2.0/lxml6.2.1。无需GPU，2个CPU线程即可完成，小数据树通常每棵几分钟；不同机器不能直接套用本机耗时。预留2 GB磁盘空间、约4 GB内存，原始数据库解压约134 MB。

## 原分析步骤

在ABC目录执行`python scripts/workflow.py run --workspace work/reproduce --use-frozen-alignments`。顺序为search、trees、domains、sensitivity、summary、context、figures、report；可用`--steps search,trees`选择阶段。保存矩阵路径复制到新工作区，然后重新执行ModelFinder、1000 UFBoot和1000 SH-aLRT。**不是直接复制原treefile作为新结果。**

不加`--use-frozen-alignments`时，MAFFT从FASTA重做。两种模式都记录命令日志、退出码、耗时和状态。重启部分步骤会把旧状态另存，避免丢失历史。

原流程MAFFT为`--thread 2 --localpair --maxiterate 1000`；固定随机种子并不能固定MAFFT的迭代线程。实际新比对中植物CENH3由111列变为114列，β副本支持89.8/83变为94.9/91；动物CENH3由90.3/63变为89.8/49。RT矩阵与4个主要BLAST表未变。这些差异不能作为生物学变化来解释。

使用保存矩阵的独立重跑恢复90、274、111列，CENH3/H3为93.3/97（原93.3/98），动物CENH3为90.3/55（原90.3/63），其余主要汇总项一致。`compare`输出所有差异；它的“CORE_REPRODUCED_WITH_RECORDED_VARIATION”仅表示：4个BLAST表逐字节一致、3份原矩阵一致、CENH3/H3和CRM分支存在且两种支持度与原值相差≤2个百分点。**这一检查容差不是生物学显著性标准，也不表示弱深层枝得到复现。**`strict_summary_match`明确为false。

新扩展统一加`--threadit 0`以减少MAFFT迭代不确定性，种子20261212；IQ-TREE多线程bootstrap仍不保证逐字节一致。模型、矩阵、treefile、ufboot和原始命令全部保留。模型名Q.insect是被BIC选中的经验替换矩阵，不表示红藻或植物被注释成昆虫。

## 报告和图

`expand_figures.py`读取真实treefile；36条H3只在显示时折叠，推断仍用79条。支持度先按未定根二分割保存，再改变显示根，避免错配标签。PDF/SVG保持文本，PNG300dpi。源数据坐标及标签见`figures/expansion_v2/source_data.json`。

当前整篇课程论文由`build_course_paper.py`生成，统一使用79条组蛋白和56条RT作为正文分析对象，并将MEGA列为方法对照。正文没有版本叙事，参考文献使用黑色上标REF交叉引用和DOI链接。Windows可运行`render_course_paper.ps1 -InputDocx <路径>`导出，再用`verify_course_paper_fields.ps1`验证实际引用域。两个脚本只处理指定文档，不关闭用户其他文档。纯Linux生成DOCX不依赖Word，版式可能受字体影响。`expand_report.py`及此前各生成器作为历史代码保留，不是当前提交稿入口。

数据库网页截图属于历史真实浏览过程，红框是后加标注。联网重跑页面可能变化；扩展模块保留API原始响应，没有伪造新网页操作。

## 数据下载与许可

原始库gzip已随仓库保存。SHA-256见`metadata/compressed_inputs.json`（压缩与解压分别校验）；所有发布资产见`metadata/files.sha256.tsv`。`metadata/accessions.tsv`提供NCBI/UniProt/REXdb入口；`metadata/projects.tsv`只保留来源实际记录的项目号，没有项目号不等于数据不可靠。

上游数据库会更正条目，所以“从当前网站重下载”与“复现冻结输入”是不同操作。更新取样时请另建版本，不覆盖本次输入。论文全文未整体重分发，保留题录、DOI和数据库响应；许可见THIRD_PARTY_NOTICES.md。
