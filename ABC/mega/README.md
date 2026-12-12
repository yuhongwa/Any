# 用记事本和MEGA查看、重做本项目

**看原始序列：打开`01_raw_sequences`中的`.fasta.txt`，可以直接用记事本阅读。** 同名`.fasta`内容完全一致，供MEGA导入。文件头以`>`开头，后面是序列代号；物种和登录号对应关系见[sequence_labels.tsv](sequence_labels.tsv)。

这里的“原始”指**未经本次多序列比对的输入**，部分查询本来就是按数据库坐标截取的片段；完整下载响应仍在`data/inputs/raw`。没有把比对后的缺口序列冒充原始下载序列。

## 先打开哪个文件

| 想做什么 | 文件 | 类型与数量 |
|---|---|---|
| 看全部扩展组蛋白原始序列 | [histones_expanded_79.fasta.txt](01_raw_sequences/histones_expanded_79.fasta.txt) | 79条氨基酸，含CENH3与H3 |
| 看LTR/病毒的RT原始输入 | [RT_expanded_56.fasta.txt](01_raw_sequences/RT_expanded_56.fasta.txt) | 56条氨基酸，已经按注释截取RT域 |
| 看去掉病毒后的RT输入 | [RT_cellular_51.fasta.txt](01_raw_sequences/RT_cellular_51.fasta.txt) | 51条氨基酸 |
| 看卫星、LTR相关核酸查询 | [satellite_queries_14_with_technical_control.fasta.txt](01_raw_sequences/satellite_queries_14_with_technical_control.fasta.txt) | 13条生物查询＋1条技术对照，DNA |
| 从最简单的DNA案例开始 | [wheat_homologous_family_7.fasta.txt](01_raw_sequences/wheat_homologous_family_7.fasta.txt) | 7条已选取的同源片段，DNA |
| 直接在MEGA重建组蛋白树 | [histones_expanded.meg](02_alignments/histones_expanded.meg) | 79条，89列，已比对 |
| 直接在MEGA重建RT树 | [RT_expanded.meg](02_alignments/RT_expanded.meg) | 56条，151列，已比对 |
| 直接重建小麦同源片段树 | [wheat_family_7.meg](02_alignments/wheat_family_7.meg) | 7条，195列，已比对 |

**组蛋白、RT文件是蛋白序列，选择Protein；卫星与LTR核酸查询选择DNA。** 14条核酸查询来自不同重复家族，且含技术对照，不适合全部混在一起建树；DNA练习先用7条小麦同源片段。

## 在MEGA图形界面操作

1. 从原始序列开始：`Align → Edit/Build Alignment → Create New Alignment`，按上表选Protein或DNA，再从文件插入同名`.fasta`。选择MUSCLE或ClustalW进行比对，检查后保存。MEGA重新比对与本项目MAFFT比对可能不同，不要求得到完全相同的树。
2. 直接使用已有比对：打开`02_alignments/*.meg`；这些文件保留实际使用的比对列，无需先重新比对。
3. 做NJ对照：`Phylogeny → Construct/Test Neighbor-Joining Tree`。蛋白选Poisson，DNA选p-distance；缺口处理选Complete deletion，Bootstrap选Standard，重复1000次。这是本目录MEGA-CC结果使用的设置。
4. 查看已有树：在Tree Explorer选择`File → Display Newick Tree from File`，打开`04_MEGACC_results/*_NJ_bootstrap_percent.nwk`。如要看本项目主分析的最大似然树，打开`03_IQTREE_trees/*_UFBoot.nwk`。

菜单名称可能随版本略有变化。上述导入/树文件操作依据[MEGA官方比对教程](https://megasoftware.net/web_help_12/Part_I_Getting_Started/A_Walk_Through_MEGA/Aligning_Sequences.htm)、[格式导入说明](https://megasoftware.net/web_help_12/Importing_Data.htm)和[Newick显示说明](https://megasoftware.net/web_help_12/Display_Newick_Tree_From_File.htm)。

## 本机已经实际运行的MEGA结果

MEGA-CC **12.0.15，Build12251022** 已成功计算3组NJ树，每组设置1000次常规bootstrap；实际命令、退出码、输入哈希、参数哈希和日志均保留在`04_MEGACC_results`。这些结果由MEGA内核生成，不是把IQ-TREE树改一个文件名。

| 数据 | 输入 | 完全删除缺口后的列数¹ | 主要分支的常规bootstrap |
|---|---|---|---|
| 组蛋白 | 79条，89列 | 79 | CENH3/H3：93.5% |
| RT | 56条，151列 | 90 | CRM：98.5%；5个病毒参照：78.18% |
| 小麦同源DNA片段 | 7条，195列 | 195 | 属于同源家族的探索分析，不能确定起源方向 |

¹列数由保存矩阵独立计算。MEGA的Complete deletion进一步删除任何一条序列含缺口/未知符号的整列，因此不等同于主ML分析使用的89或151列。

**MEGA常规bootstrap与IQ-TREE UFBoot/SH-aLRT不是同一指标；NJ和最大似然也不是同一种方法。** 本次主ML分析仍见报告与`results/expansion_v2`，不能把两组支持度直接当作同一条件下的优劣评分。NJ偶尔产生负枝长，原始结果保留，没有手动删枝；不把这些枝解释成负的进化时间。

MEGA原始`.nwk`的支持度是0–1比例；另存的`*_bootstrap_percent.nwk`乘100，仅转换展示单位，拓扑和枝长不变。原始树用于查看枝长，`*_consensus.nwk`用于看bootstrap共识拓扑，不将共识树的枝长作为进化距离。

## 命令行复现

```powershell
python scripts/export_mega.py
python scripts/run_megacc.py --exe "C:\Program Files\MEGACC\megacc.exe" --out work/megacc
```

参数见`settings/*.mao`。MEGA12已把旧版本的`No. of Bootstrap Replications`改为`Bootstrap Replicates`；本项目实际验证了新设置。早期参数不兼容导致的失败记录和最初成功的探查结果单独保留在`validation/initial_runs`，不混入最终结果。MEGA默认随机数状态可能使再次运行的bootstrap末位数不同，本次没有声称跨平台逐字节相同。

新参数名称与标准bootstrap选项另外核对了[MEGA官方源代码常量](https://github.com/KumarMEGALab/MEGA-source-code/blob/4b5870ae095b5a051a3be186e2ee1cc7ea823198/MEGA12-source/Common/megaanalysisprefstrings.pas)，最终以本机成功运行的summary文件为准。没有把自行编写的配置文件描述成GUI导出的文件。

MEGA-CC二进制不随仓库分发，安装和许可请见[官方入口](https://www.megasoftware.net/)。
