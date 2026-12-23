# Research to Journal · 科研选题与期刊投稿

适用于医学、教育、工程和社会科学。仓库只存放通用方法与代码。请勿提交未公开的研究材料、个体记录或密钥。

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
