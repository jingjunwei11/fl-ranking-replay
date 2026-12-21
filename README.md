# 故障定位排名复现

复跑 LLMAO、AutoFL、FaultScape 论文中已有的评分实验。输入来自已发布的行概率、覆盖可疑度、故障标签与排名，输出为逐折或逐缺陷计数。仓库不包含论文、模型权重或上游源程序。这里的系统是独立的评估程序，不训练模型、不访问模型 API、不执行有缺陷的程序，也不重新收集覆盖。

## 从空目录运行

需要 Git 2.35+ 和 Python 3.9+，macOS 或 Linux。在 Windows 可使用 Git Bash 或 WSL。初次运行需要访问 GitHub。建议预留 2 GB 以上空间，Git 压缩下载量约 370 MiB，稀疏检出后本地约 1.6 GiB。

```bash
git clone https://github.com/jingjunwei11/fl-ranking-replay.git
cd fl-ranking-replay
./run.sh
```

也可在仓库根目录依次执行 `python3 fetch.py`、`python3 evaluate.py` 和 `python3 audit.py`。数据已经缓存时，离线重跑同一命令即可。测试环境为 macOS arm64、Python 3.9.6，仅用 CPU。默认不安装依赖。首次获取时长取决于网络，缓存后计算约数秒。

- `fetch.py` 将三个实验包的固定提交检出到本地 data 目录，只展开所需路径。测试集为各论文评分阶段的输入，含真实缺陷对应的标注、测试相关记录和预测。上游材料遵循原作者许可，本仓库不重新分发这些原始文件。完整原系统可从下表的版本链接查阅。
- `evaluate.py` 覆写 results 下的 CSV。脚本不读取预置 CSV 来生成分数。检查 `git diff --exit-code -- results` 应无差异。若获取中断，可重试脚本。版本不一致时应另建干净目录，以免混用数据。
- `audit.py` 检查单折日志是否与第 0 折相同，按缺陷对照重排名单和归档名次，并统计各截断的进出。命中集合的变化只描述已有结果。
- 可选核验需要 NumPy。在虚拟环境安装 `python3 -m pip install numpy`，检查上游 top_scores.py 后执行 `python3 verify_llmao.py`。此命令会导入上游评分函数逐折比对，期望 39 折均一致。默认流程不执行外部仓库代码。
- MATLAB R2025b 中在仓库根目录运行 `plots`，或执行 `matlab -batch plots`。四张矢量 PDF 和一份 LaTeX 表格行输出到 figures 目录。无需 MATLAB 也能完成所有评分。Actions 中 MATLAB figures 可重绘，使用的是仓库内的聚合 CSV。

## 复跑对照

|论文及实验|上游代码和测试数据|预期输出|
|---|---|---|
|[LLMAO，ICSE 2024](https://doi.org/10.1145/3597503.3623342) 表 2、3|[squaresLab/LLMAO](https://github.com/squaresLab/LLMAO/tree/60f9e5c7dfaab920aed22a33b596299c5ce3c429) 的 model_logs_tenfold|BugsInPy 16B 为 51/59/75，Defects4J 16B 累计窗口为 308/430/560。原表 Java 是 88/149/183 个缺陷，二者单位不同。350M 只发布了折号 0 至 8 的对应日志。|
|[AutoFL，FSE 2024](https://doi.org/10.1145/3660771) 图 3、4|[coinse/autofl](https://github.com/coinse/autofl/tree/477190e2513b10be2b6079f6fc1ca132ab839e60) 的 combined_fl_results、有效性表、BugsInPy 片段|在 445 个缺陷上，AutoFL GPT-3.5 五次、Test-GPT3.5 五次、Ochiai、DStar 的首位命中依次为 168、132、63、43。|
|[FaultScape，ISSTA 2026](https://doi.org/10.1145/3832301) Defects4J 主结果|[Repository2026/FaultScape](https://github.com/Repository2026/FaultScape/tree/0da9fc7e426fe2d4ad3b10a7ceec5722283e6962) 的 ranking_task 及 pairwise_rerank|395 个标识，385 个有可匹配组，归档及重算均为 114/179/205，发表摘要为 112/171/196。|

## 结果字段

- llmao.csv 与 folds.csv 中 points 为概率向量长度，positive 为含标签 1 的窗口数。hit1/3/5 采用作者对应列的严格阈值，不能当成逐缺陷 Top-k。复跑绕开上游入口中路径被覆盖和文件变量未定义的问题，保留评分函数的分段与阈值。
- autofl.csv 的 n 为有效缺陷数，empty 为没有可计名次的缺陷数。R 表示作者聚合运行次数。multi.csv 记录有多个故障标签时原笔记本取的第一个名次及其与最小名次的差别。
- faultscape.csv 中 base、merged、archive 分别为初排、重新合并、包内十折记录。mfr 只对存在匹配的缺陷求平均。cases.csv 中 groups 和 matched 为原位置组数和有匹配的组数，空名次表示没有匹配。listDiff、rankDiff 比较重建清单和位置组名次与归档是否不同，tailDiff、setDiff 检查初始清单尾部以及前缀位置集合是否改变。avg 是组名次均值。
- 排名合并以归档目标文件作为底表，按原脚本覆盖前十项（不足十项时覆盖可用项），不对上游文件做原地修改。原始标签只接受固定提交中简单容器与字符串的 pickle 指令。请勿替换为未知来源的数据。

如需引用，请一并引用上表对应论文及原始实验包。仓库的公开访问不设置自动到期日。
