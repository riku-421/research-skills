# Research to Journal · 科研选题与期刊投稿

适用于医学、教育、工程和社会科学。仓库只存放通用方法与代码。请勿提交未公开的研究材料、个体记录或密钥。

## v1.2 快速使用

- 上传文章后说「@research-to-journal 精读这篇论文，把最重要的结论定位到原图表，再指出证据边界。」
- 提供结果表与分析材料后说「@research-to-journal 复算主结果，找出第一次出现差异的步骤。」
- 提供脱敏稿后说「@case-report-editor 保留我的思路，比较同类病例，改写讨论，再从审稿人角度复核。」
- 只改语言时注明「仅润色，不扩写」。无需记编号。

[六项研究流程与三项病例编辑选项](workflows.md) · [十个相关开源项目](TOOLS.md)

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

在仓库根目录使用 Python 3.9 或更新版本，无需密钥或依赖包。

```sh
python3 -m unittest discover -s tests
python3 .agents/skills/research-to-journal/scripts/check_counts.py examples/counts.csv
```

示例为虚构数据，故意设置两处矛盾。检查器输出疑点供回查，不推定哪个数字正确。运行验证只涉及本地示例。期刊信息、引用内容和实际分析需另行核实。

个人版与仓库副本独立维护。修改 workflows.md 可供后续联网读取，修改代码不会自动安装或执行。外部项目按各自许可证和运行要求使用。

## v1.1 专项复核

直接提供题录、研究构想、结果表或期刊名称，按需调用 M13 文献去重、M14 选题可行性、M15 结果稳健性、M16 投稿合规。离线使用去重脚本时，准备 UTF-8 CSV，表头为 source,title,doi,pmid,year。运行以下命令，输出文件须为新文件。

```sh
python3 .agents/skills/research-to-journal/scripts/review_refs.py input.csv candidates.csv
```

输出的两个编号对应从 1 开始的原始数据记录，不含表头。按 DOI、PMID 或规范化标题完全匹配，标出其他字段的差异。无法发现所有拼写变体。高频同名题录可能产生大量组合。任何候选都需人工核实，不能直接按候选数删除。

## 病例报道编辑

[case-report-editor](.agents/skills/case-report-editor/SKILL.md) 适合已有原稿的作者。可选择只润色、补讨论、核对诊断时间线或按 [CARE 项目](.agents/skills/case-report-editor/references/care.md) 做投稿前检查。仅在获准处理临床资料的环境中使用脱敏材料，禁止将原稿、患者记录或图片提交到本公开仓库。
