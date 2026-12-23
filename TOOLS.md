# 工具选择

| 任务 | 推荐入口 | 使用边界 |
|---|---|---|
| 检索与期刊发现 | SciSpace 的 search_papers、find_citations_for_claim、find_journals | 仅在对话有对应工具时调用。用原文和期刊官网复核。 |
| 医学检索 | [PubMed](https://pubmed.ncbi.nlm.nih.gov/) | 保留检索式、日期和PMID。 |
| 科研技能参考 | [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills) | 按任务选模块，核对许可、依赖与数据流。 |
| 多文档问答 | [PaperQA2](https://github.com/Future-House/paper-qa) | 需要配置运行环境和模型。注意全文授权及数据外传。 |
| 引文管理 | [Zotero](https://github.com/zotero/zotero) | Word 插件需桌面应用。检查题录与引用格式。 |
| 文献初筛 | [ASReview](https://github.com/asreview/asreview) | 保留人工复核、停止规则和排除理由。 |
| 可复现出版 | [Quarto](https://github.com/quarto-dev/quarto-cli) | 需另装运行环境，保留源文件及软件版本。 |

本仓库未打包上述第三方项目。引用前核对当前版本。

## v1.2 科研项目索引

截图只列简称，以下按名称和用途匹配，重名项目以链接为准。编号表示本仓库可调用的相关工作流程。未引入外部代码、模型服务或下载脚本。仓库 Stars 不代表单个技能的下载次数或论文质量。

| 项目 | 在本仓库中的用法 |
|---|---|
| [DeerFlow · Academic Paper Review](https://github.com/bytedance/deer-flow/blob/main/skills/public/academic-paper-review/SKILL.md) | M17 结构化精读、M21 模拟审稿 |
| [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills) | M09 引用核查、C01 病例文献对照 |
| [Nature Skills](https://github.com/Yuan1z0825/nature-skills) | M20 图表核对、M22 改稿。名称不代表期刊背书 |
| [ARIS](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep) | M21 复核修订，C03 病例复审 |
| [ARS-Codex](https://github.com/Imbad0202/academic-research-skills-codex) | M21 保留需作者核准的问题 |
| [Orchestra AI Research Skills](https://github.com/Orchestra-Research/AI-Research-SKILLs) | M19 基线、泄漏和消融核查 |
| [Auto Empirical Research Skills](https://github.com/brycewang-stanford/Auto-Empirical-Research-Skills) | M15 稳健性、M19 实证复算 |
| [Google DeepMind Science Skills](https://github.com/google-deepmind/science-skills) | M03 记录检索、M18 回查证据 |
| [DeepPaperNote](https://github.com/917Dhj/DeepPaperNote) | M17 带页码及图表定位的精读笔记 |
| [Academic Writing Skills](https://github.com/bahayonghang/academic-writing-skills) | M22 中英文及 LaTeX 精修、C02 临床事实复核 |
