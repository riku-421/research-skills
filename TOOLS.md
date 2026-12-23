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