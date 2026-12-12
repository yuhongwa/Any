# ABC：植物着丝粒重复来源与CENH3演化

《实用生物信息技术》课程项目。用公开序列完成数据库相似性搜索、序列比对和系统发生分析，考察植物着丝粒重复与LTR元件的关系，并以酵母、藻类和逆转录病毒扩展比较。**这里提供的是已运行的分析与证据，不是预测效果图。**

首先阅读[课程论文提交版（Word）](reports/ABC_课程论文_提交版.docx)或[PDF](reports/ABC_课程论文_提交版.pdf)。全文按研究问题统一组织，附录A–C提供序列清单、真实数据库截图、参数及MEGA操作。正文不含版本叙事，依作者要求不填写个人信息，也不留占位文字；原指定文件`ABC_课程论文_扩展版.docx`已同步为相同内容。改写前的文档保存在`reports/archive`。

希望使用记事本或MEGA：打开[MEGA实操目录](mega/README.md)，其中有原始FASTA文本、MEGA比对、可导入的树，以及本机**MEGA-CC12实际计算的3组NJ＋1000次常规bootstrap结果**。与主ML分析分开解释。

## 已完成的分析

| 模块 | 实际输入 | 结果与边界 |
|---|---|---|
| 重复序列检索 | 13条生物查询＋1条技术对照；18,154条核酸参照、83,096个蛋白域 | BLASTN、BLASTX及DUST/SEG敏感性；pBs301、CRM4TR候选、CEN180分别做元件位置解释。相关克隆不是独立样本 |
| 原始组蛋白 | 36种、66条：38 CENH3＋28 H3 | HFD90列，CENH3/H3分支93.3/98；H3包含常见变体，不全是H3.1 |
| 原始RT | 45条，28个宿主物种 | 274列；CRM99.9/100；不能据此确定跨界演化方向 |
| 扩展组蛋白 | **44种、79条：43 CENH3＋36 H3**；其中41种有纳入的CENH3 | 89列，Q.insect+G4；CENH3/H3 **97.5/97**；6种酵母CENH3不成单一分支 |
| 扩展RT | **56条**：原45＋酵母Ty1/Ty3＋5病毒＋4藻类域 | 151列，LG+R5；CRM **98.1/99**；5个病毒参照99.3/100 |
| 去病毒对照 | 51条RT，重新比对、修剪和建树 | 221列，LG+G4；CRM **94.8/100** |

支持度顺序为SH-aLRT/UFBoot，每种1000次。**这些是蛋白基因树，不是物种树，也没有证明着丝粒起源于病毒。** 加入远缘序列后，共享位点和最优模型都会变化。

新增组蛋白宿主：白色念珠菌、光滑念珠菌（条目旧名Candida glabrata）、乳酸克鲁维酵母、解脂耶氏酵母、红藻Cyanidioschyzon merolae、团藻Volvox carteri、小球藻Chlorella variabilis、三角褐指藻Phaeodactylum tricornutum。后三种本次只有H3对照；不能计入CENH3覆盖。新增藻类RT来自衣藻和团藻两个宿主。病毒参照是HIV-1、MLV、RSV、HTLV-1、PFV的注释RT域，仅用于蛋白域比较。

## 数据与出处

- [原始序列与数据库响应](data/inputs/)；[扩展数据及筛选日志](data/expansion_v2/)；[完整参照库gzip快照](data/external/)。解压内容有独立SHA-256校验。
- [原始登录号、坐标、来源链接](metadata/accessions.tsv)，[原记录实际提供的BioProject/BioSample](metadata/projects.tsv)，[扩展24条序列的登录号、截取坐标与哈希](data/expansion_v2/added_sequences.tsv)。没有项目号的条目明确留空，未补造。
- [数据库版本与下载地址](metadata/external_sources.tsv)。REXdb v4快照固定到上游提交`ffa319b8471070c633bec500700e4ead7be0232f`。
- [扩展文献题录与DOI](metadata/expansion_literature.json)；原始查询响应一并缓存。文献事实与本项目重算结果在报告中区分。
- [数据与代码许可](THIRD_PARTY_NOTICES.md)：MIT仅覆盖本项目代码和说明，上游序列、截图和数据库保留各自权利。

## 快速核验（离线，无需生信工具）

在本目录运行，Python ≥3.11，以下两项只用标准库：

```bash
python scripts/workflow.py verify
python -m unittest discover -s tests -v
```

这检查文件哈希、FASTA与manifest的一致性、输入矩阵规模、1000次bootstrap以及项目号缺失语义；**不等于重新运行BLAST/建树**。GitHub Actions只运行这一层轻量核验。

## 重跑原始分析（Linux或WSL）

```bash
mamba env create -f environment.yml
conda activate abc-centromere
python scripts/workflow.py run --workspace work/reproduce --use-frozen-alignments
python scripts/workflow.py compare --workspace work/reproduce
```

使用PATH中的BLAST、MAFFT、EMBOSS、TRF、IQ-TREE和trimAl；也可设置`ABC_IQTREE`、`ABC_TRIMAL`、`ABC_TRF`的实际可执行路径。该命令使用原始保存矩阵重新建树；如需从FASTA重新比对，去掉`--use-frozen-alignments`。环境版本、步骤、资源与精确差异见[复现说明](docs/REPRODUCING.md)。Conda全新求解尚未在本机验证；本次重跑使用已有WSL环境并记录真实版本。

**复现的真实边界：** 4个主要BLAST表逐字节一致，保存矩阵一致；IQ-TREE多线程bootstrap仍有差异（CENH3/H3：93.3/98→93.3/97；动物CENH3：90.3/63→90.3/55）。[差异JSON](validation/reproduction/frozen_alignment_comparison.json)完整保留，未把近似结果写成完全一致。原MAFFT多线程重新比对还会改变少量列，见[复现说明](docs/REPRODUCING.md)。

## 重跑酵母、藻类与病毒扩展

```bash
python scripts/expand_analysis.py --out work/expansion_v2
python scripts/expansion_search.py --out work/expansion_v2/blast
python scripts/expand_figures.py --analysis work/expansion_v2 --out work/expansion_v2/figures
```

序列来自缓存，建树阶段不需要联网。`expand_collect.py`、`fetch_expansion_literature.py`只用于重新检索来源；数据库更新后的实时结果可能与缓存不同。[扩展统计与分析结论](docs/EXPANSION.md)列出材料、缺失和解释。

论文生成与分析重跑分开。使用已发布的冻结结果生成整篇论文：`python scripts/build_course_paper.py --out work/course_paper.docx`。Windows下运行`powershell -File scripts/render_course_paper.ps1 -InputDocx <docx路径>`导出PDF，再用`audit_submission_paper.py`核验。正文可读稿保存在[course_paper_final.md](docs/course_paper_final.md)；`expand_report.py`作为历史生成器保留。

## 目录

| 路径 | 内容 |
|---|---|
| `data/` | 冻结输入、完整压缩参照库、扩展原始条目 |
| `scripts/` | 可移植流程、历史报告生成器、扩展分析代码 |
| `results/reference/` | 原分析的比对、BLAST表、树和日志 |
| `results/expansion_v2/` | 扩展的3组真实分析、模型、1000棵树及命令日志 |
| `figures/` | PDF/SVG/PNG科研图；真实网页截图及红框 |
| `reports/` | 各版原稿及新增整合版；旧版不是扩展结果 |
| `metadata/` | 来源、项目号、导入记录、文件哈希 |
| `validation/` | 原核验、复现比较、扩展图与报告核验 |
| `archive/` | 改写路径前的原始脚本归档、浏览器操作脚本；无浏览器用户配置 |
| `work/` | 本机重跑工作区，Git忽略 |

本目录是[yuhongwa/Any](https://github.com/yuhongwa/Any)中的`ABC`子项目。引用时请说明版本/提交号，并引用实际使用的序列提交者、数据库和原始论文。没有虚构软件DOI或新增测序项目号。
