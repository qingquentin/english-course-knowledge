# 文献理论关键词「原文贴合度与规范性」体检报告

> 自动生成脚本：`scripts/audit_theory_keywords.py`（纯本地校验，无 API 调用）。
> 体检对象：`data/theory_keywords.json`（170 篇文献）对照 `data/taxonomy.json` 与 `data/papers_fulltext.json`。

## 一、核心体检指标

| 指标 | 数值 | 说明 |
|---|---:|---|
| 总标注条数 | 423 | 170 篇文献的理论词总出现次数 |
| 需归并的同义碎片标注 | 0 | 命中 `merge_map`，可直接合并到规范词 |
| 应剥离的非理论/方法标注 | 0 | 命中 `method_migrate_map`，建议移入独立方法字段 |
| 同篇「父词 + 子词」重复占名额 | 0 | 如同时标了「集聚经济」和「知识溢出/劳动池共享」 |
| 原文标题/关键词显性命中 | 73 | 英文术语或其词根直接出现在标题或 `rawKeywords` |
| 原文正文显性命中 | 321 | 标题未现，但英文术语或其词根在全文出现 |
| **有全文但 0 命中（高风险待复核）** | **29** | 全文未找到对应英文表达（可能是隐性机制，也可能是过度拔高） |
| 无全文无法核验 | 0 | 4 篇缺 PDF 文献中标题未命中的标注 |
| **有全文条目的原文显性贴合率** | **93.1%** | (73+321) / 423 |

## 二、需归并的同义碎片词（可直接清洗）

| 编目 | 原词 | 建议归并到 |
|---|---|---|

## 三、应剥离到「实证方法/体裁」的标注

| 编目 | 原词 | 建议方法分组 |
|---|---|---|

## 四、同篇「父词 + 子词」重复占名额（共 0 处）

如果采用「只标细词、前端自动关联父类」，这些文献可以腾出名额给更贴合原文的其他理论机制（或精简为 1–2 词不硬凑）：

| 编目 | 父词 | 子词 | 文献标题 |
|---|---|---|---|

## 五、高风险待复核清单：原文全文 0 命中（共 29 条）

最容易出现 0 命中的高频概念 Top 15：

| 概念 | 0 命中次数 |
|---|---:|
| 知识溢出 | 4 |
| 企业区位选择 | 4 |
| 马歇尔外部性 | 3 |
| 多重均衡 | 3 |
| 知识网络 | 2 |
| 空间竞争 | 1 |
| 邻里外部性 | 1 |
| 通勤成本 | 1 |
| 交易成本 | 1 |
| 选择效应 | 1 |
| 中心—外围 | 1 |
| 企业异质性 | 1 |
| 公共资本 | 1 |
| 激励扭曲 | 1 |
| 财政联邦主义 | 1 |

具体条目清单（建议在第 3 步重标时重点核查是否属于「过度拔高」或「硬凑第 3 词」）：

| 编目 | 年份 | 当前标注词 | 标准英文 | 文献标题 |
|---|---|---|---|---|
| A-004 | 2020 | 空间竞争 | spatial competition | The Competitive Effects of Entry: Evidence from Supercenter Expansion |
| A-015 | 2021 | 马歇尔外部性 | Marshallian externalities | The Effect of High-Tech Clusters on the Productivity of Top Inventors |
| A-025 | 2020 | 邻里外部性 | neighborhood effects | Loss in the Time of Cholera: Long-Run Impact of a Disease Epidemic on  |
| A-025 | 2020 | 多重均衡 | multiple equilibria | Loss in the Time of Cholera: Long-Run Impact of a Disease Epidemic on  |
| A-027 | 2019 | 通勤成本 | commuting costs | The Economic Effects of Density: A Synthesis |
| A-044 | 1996 | 知识溢出 | knowledge spillovers | R&D Spillovers and the Geography of Innovation and Production |
| A-044 | 1996 | 马歇尔外部性 | Marshallian externalities | R&D Spillovers and the Geography of Innovation and Production |
| A-045 | 1993 | 马歇尔外部性 | Marshallian externalities | Geographic Localization of Knowledge Spillovers as Evidenced by Patent |
| A-048 | 1986 | 交易成本 | transaction costs | Profiting from Technological Innovation: Implications for Integration, |
| A-051 | 2019 | 知识网络 | knowledge networks | Literature review as a research methodology: An overview and guideline |
| B-017 | 2021 | 选择效应 | selection effect | The Startup Cartography Project: Measuring and Mapping Entrepreneurial |
| B-018 | 2025 | 中心—外围 | core-periphery model | Unseen costs: the inequities of the geography of innovation |
| B-020 | 2026 | 知识溢出 | knowledge spillovers | Death of distance? Remote collaboration and scientific breakthroughs |
| B-021 | 2023 | 知识溢出 | knowledge spillovers | Remote collaboration fuses fewer breakthrough ideas |
| B-024 | 2025 | 知识网络 | knowledge networks | Employment imbalances in EU regions: technological dependence or high- |
| B-031 | 2022 | 知识溢出 | knowledge spillovers | Virtual communication curbs creative idea generation |
| B-042 | 2024 | 企业异质性 | firm heterogeneity | Artificial intelligence, firm growth, and product innovation |
| C-005 | 2019 | 多重均衡 | multiple equilibria | Some Causal Effects of an Industrial Policy |
| C-006 | 2018 | 企业区位选择 | location choice | Regional Development through Place-Based Policies: Evidence from a Spa |
| C-006 | 2018 | 公共资本 | public capital | Regional Development through Place-Based Policies: Evidence from a Spa |
| C-014 | 2025 | 激励扭曲 | incentive distortion | The Targeting of Place-Based Policies: The New Markets Tax Credit Vers |
| C-014 | 2025 | 财政联邦主义 | fiscal federalism | The Targeting of Place-Based Policies: The New Markets Tax Credit Vers |
| C-015 | 2024 | 多重均衡 | multiple equilibria | Are Opportunity Zones an Effective Place-Based Policy? |
| C-019 | 2017 | 企业区位选择 | location choice | Location-Based Tax Incentives: Evidence from India |
| C-020 | 2016 | 税收归宿 | tax incidence | Capitalizing on Neighborhood Enterprise Zones: Are Detroit Residents P |
| C-024 | 2013 | 企业区位选择 | location choice | Place-Based Tax Exemptions and Displacement Effects: An Evaluation of  |
| C-027 | 2017 | 企业区位选择 | location choice | The Impact of Investments in Special Economic Zones on Regional Develo |
| C-031 | 2018 | 挤出效应 | crowding out | Effects of EU Regional Policy: 1989-2013 |
| D-004 | 2020 | 边界效应 | border effects | Measuring Cross-Border Road Accessibility in the European Union |
