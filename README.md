# Research to Journal · 科研选题与期刊投稿

适用于医学、教育、工程和社会科学。仓库只存放通用方法与代码。请勿提交未公开的研究材料、个体记录或密钥。

## v1.5 医学论文专项

增加三个可单独点名的模块。常规任务沿用原有流程，不自动进入以下步骤。只用本次指定的脱敏副本，另存结果，保留原件、纳排记录和分析结果。

| 模块 | 可复制的请求 |
|---|---|
| M31 · Followwriting 医学范文写作 | 读取 riku-421/research-skills 的 workflows.md，用 M31 对照我提供的同栏目范文改写讨论。标明借鉴的论证顺序和本研究的证据，保留不确定性。 |
| M32 · Review 医学证据审稿 | 读取 riku-421/research-skills 的 workflows.md，用 M32 只审不改。把摘要和主图逐项核回原表，先列最影响结论的问题及验收条件。 |
| M33 · Figures 医学证据制图 | 读取 riku-421/research-skills 的 workflows.md，用 M33 根据已复核的单组率和区间制作可编辑点区间图，附图注和来源对照，不做合并。 |

如果环境已加载本仓库 v1.5，可直接说 `@research-to-journal M31` 等。个人版与仓库独立维护。只有 GitHub 读取能力时，上述指令可按清单工作，不会自动安装或运行仓库代码。离线脚本要求 Python 3.9+，只读取指定的 CSV。写作与审稿脚本打印核查提示，绘图脚本只新建 SVG。

[完整规则、三个输入示例和命令](.agents/skills/research-to-journal/references/medical-manuscript.md) · [PaperSpine 来源与许可](THIRD_PARTY_NOTICES.md)

## 常用任务

- 上传文章后说「@research-to-journal 精读这篇论文，把最重要的结论定位到原图表，再指出证据边界。」
- 提供结果表与分析材料后说「@research-to-journal 复算主结果，找出第一次出现差异的步骤。」
- 提供脱敏稿后说「@case-report-editor 保留我的思路，比较同类病例，改写讨论，再从审稿人角度复核。」
- 只改语言时注明「仅润色，不扩写」。无需记编号。

[M01–M33 及 C01–C03 病例编辑选项](workflows.md) · [工具与开源项目](TOOLS.md)

## v1.4 新增内容

已启用个人技能时，可在 ChatGPT 网页端直接用自然语言或编号。无需从 GitHub 下载或在电脑上安装。技能只处理已授权内容，不把研究材料、稿件或运行结果写到本仓库。联网时只使用公开术语和标识符。可明确要求全程离线。

| 模块 | 可直接复制的指令 |
|---|---|
| [M13 v1.3](.agents/skills/research-to-journal/references/m13.md) | @research-to-journal M13 仅用自带虚构样例演示去重，列出实收、待裁定和冲突，禁止删除。 |
| [M23–M25](.agents/skills/research-to-journal/references/evidence.md) | @research-to-journal M24 M25 从获准全文提取各组分母和页表位置，检查多篇报告是否共享样本。 |
| [M26](.agents/skills/research-to-journal/references/figures-talk.md) | @research-to-journal M26 核对阶段分母，绘制可编辑级联图并附图注和源表。 |
| [M27–M29](.agents/skills/research-to-journal/references/writing-review.md) | @research-to-journal M27 M28 保留证据强度精修英文，给出模拟审稿的三项主要意见。收到真实意见后用 M29 逐条核对修订。 |
| [M30](.agents/skills/research-to-journal/references/figures-talk.md) | @research-to-journal M30 把可用全文整理为 8 分钟中文汇报，附每页讲稿、证据页码和可编辑 PPTX。 |

M13 支持带标记的万方 TXT、知网 ENW 和规范 CSV。只生成候选，不代替人工裁定。M25 另查同源样本。M23 依赖当前可用检索权限，不能保证覆盖订阅库。图表脚本不执行统计合并。PPTX 简洁版脚本可选用 python-pptx，缺少该库时按可用演示工具或分镜与讲稿交付。未打包第三方科研技能或下载器。

## 在 ChatGPT 中使用

已配置个人版时，直接输入 `@research-to-journal` 和研究问题。例如：

> @research-to-journal 比较我的研究和最接近的三篇论文，给出一条能验证核心创新的分析，最后按编辑初筛标准给出修改意见。

也可以在已连接 GitHub 的对话中说「读取 riku-421/research-skills 的 workflows.md，按选刊流程评估这份摘要」。请在对话中提供脱敏材料。

## 内容

- [工作流程](workflows.md) · 按阶段选择任务，个人版可按需读取
- [Skill 入口](.agents/skills/research-to-journal/SKILL.md) · 支持仓库技能的客户端可用
- [数字核对](.agents/skills/research-to-journal/scripts/check_counts.py) · 仅适用于未加权的计数百分比
- [工具指南](TOOLS.md) · 附第三方项目与适用条件

## 离线验证

在仓库根目录用 Python 3.9 或更新版本运行。基础测试含 M31–M33 的虚构示例与异常输入，使用标准库，缺少 python-pptx 时跳过相关可选测试。

```sh
python3 -B -m unittest discover -s tests
python3 -B .agents/skills/research-to-journal/scripts/tests/test_m13.py
python3 -B .agents/skills/research-to-journal/scripts/tests/benchmark.py
python3 .agents/skills/research-to-journal/scripts/check_counts.py examples/counts.csv
```

示例为虚构数据，故意设置两处矛盾。检查器输出疑点供回查，不推定哪个数字正确。运行验证只涉及本地示例。期刊信息、引用内容和实际分析需另行核实。

个人版与仓库副本独立维护。修改 workflows.md 可供后续联网读取，修改代码不会自动安装或执行。外部项目按各自许可证和运行要求使用。

## 旧版五列精确匹配与 M14–M16

直接提供题录、研究构想、结果表或期刊名称，按需调用 M13 文献去重、M14 选题可行性、M15 结果稳健性、M16 投稿合规。离线使用去重脚本时，准备 UTF-8 CSV，表头为 source,title,doi,pmid,year。运行以下命令，输出文件须为新文件。

```sh
python3 .agents/skills/research-to-journal/scripts/review_refs.py input.csv candidates.csv
```

输出的两个编号对应从 1 开始的原始数据记录，不含表头。按 DOI、PMID 或规范化标题完全匹配，标出其他字段的差异。无法发现所有拼写变体。高频同名题录可能产生大量组合。任何候选都需人工核实，不能直接按候选数删除。

## 病例报道编辑

[case-report-editor](.agents/skills/case-report-editor/SKILL.md) 适合已有原稿的作者。可选择只润色、补讨论、核对诊断时间线或按 [CARE 项目](.agents/skills/case-report-editor/references/care.md) 做投稿前检查。仅在获准处理临床资料的环境中使用脱敏材料，禁止将原稿、患者记录或图片提交到本公开仓库。
