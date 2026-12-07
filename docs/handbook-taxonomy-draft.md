# 《区域与城市经济学手册》（Vol.1–6）目录梳理与词表体系草案

> **用途**：第一步底稿，供审阅与定稿后用于生成 `data/taxonomy.json` 并升级关键词标注与知识网络。
> **数据基础**：
> - 工作区中文扫描版：第 1 卷（Ch.1–16）、第 2 卷（Ch.17–33）、第 3 卷（Ch.34–47）目录页逐页提取
> - 电子版英文 PDF：第 4 卷（13 篇，工作区内）、第 5 卷（23 篇，上一级目录 `..\Handbook of Regional and Urban Economics, Vol.5`）、第 6 卷（12 篇，工作区内）
> - 现有词库：`data/theory_keywords.json`（170 篇、121 词、503 次出现）、`data/handbook_terms.json`（45 词，仅覆盖 Vol.6）

---

## 一、六卷本手册完整知识脉络（95 章概览）

六卷手册本身构成了一部完整的区域与城市经济学演进史，可直接作为本知识库的学科坐标系：

| 卷次 | 年份 | 核心定位 | 篇目 / 核心章节（节选，中英对照） |
|---|---|---|---|
| **Vol.1** | 1986 | 区域经济学基础（中文版 Ch.1–16） | **第1篇 区位分析**：生产活动区位（空间定价、空间寡头）、居住流动性与家庭区位、公共设施区位、空间均衡分析、区域经济动力学（要素流动、技术创新与扩散）<br>**第2篇 区域经济模型和方法**：投入—产出分析、空间相互作用与重力模型、区域计量与动态模型、定性统计模型<br>**第3篇 区域经济发展和政策**：多目标决策、区域劳动力市场、区域能源与环境、区域结构的创新与变革、发展中国家区域政策（累积因果、核心—外围） |
| **Vol.2** | 1987 | 城市经济学基础（中文版 Ch.17–33） | **第1篇 区位分析**：城市住宅区位理论（单中心模型、竞租、拥挤）、城市企业区位理论、城市均衡结构（穆特—米尔斯模型）、动态城市模型、城市体系的一般均衡<br>**第2篇 特定城市市场**：经济理论与住房、住房服务供需、城市交通、城市公共设施选址、农村向城市移民<br>**第3篇 城市政府行为和问题**：地方公共经济学理论（蒂布特模型、资本化）、城市公共服务融资、城市舒适与公共政策（享乐价格）、发展中国家城市化、城市规模与外部性 |
| **Vol.3** | 1999 | 应用城市经济学（中文版 Ch.34–47） | **第1篇 与空间相关的研究**：城市区域规模与结构（城市规模分布）、分散化就业与郊区化、生活质量与环境享乐价格、集聚经济与城市公共基础设施<br>**第2篇 城市市场**：城市劳动力市场（搜寻匹配、空间不协调/空间错配）、城市住房市场与管制、住房享乐分析、土地市场与政府干预<br>**第3篇 城市发展和发展中国家**：转轨经济城市化、住房产权与融资、贫困问题<br>**第4篇 城市部门**：城市交通（交通拥挤与定价）、分类与投票（城市公共财政与资本化） |
| **Vol.4** | 2004 | 集聚微观基础与新经济地理（13 篇英文 PDF） | `Micro-foundations of urban agglomeration economies`（Duranton & Puga，共享/匹配/学习）、`Evidence on the nature and sources of agglomeration economies`（Rosenthal & Strange）、`Agglomeration and economic geography`（Ottaviano & Thisse）、`The empirics of agglomeration and trade`（Head & Mayer）、`Human capital externalities in cities`（Moretti）、`Regional (di)convergence`（Magrini）、`Theories of systems of cities`（Abdel-Rahman & Anas）、`The evolution of city size distributions`（Gabaix & Ioannides）、`Fiscal decentralization`、`Urban political economics`（Helsley）、`Sprawl and urban growth`（Glaeser & Kahn）、北美与欧盟经济活动空间分布 |
| **Vol.5** | 2015 | 微观异质性、因果识别与政策评估（23 篇英文 PDF） | **集聚与创新**：`Agglomeration_and_innovation`（Carlino & Kerr）、`Agglomeration_theory_with_heterogeneous_agents`（Behrens & Robert-Nicoud）、`The_empirics_of_agglomeration_economics`（Combes & Gobillon）、`The_geography_of_development_within_countries`（Desmet & Henderson）<br>**政策与财政**：`Place_based_policies`（Neumark & Simpson）、`Taxes_in_cities`（Brülhart et al.）、`Neighbourhood_versus_network_effects`（Topa & Zenou）、`Cities_in_developing_countries`（Brueckner & Lall）、`The_role_of_the_amenities / Cities and the Environment`（Kahn）<br>**住房与金融**：`Regulation_and_housing_supply`（Gyourko & Molloy）、`Urban_land_use`（Duranton & Puga）、`Housing_bubbles`、`Housing_finance_and_the_macroeconomy`、`How_mortgage_finance_affects_the_urban_landscape`、`Microstructure_of_housing_markets`、`United_States_housing_policies`、`Cycles_and_persistence`、`Immigration`、`Urban_crime`、`Transportation_costs_and_the_spatial_organization`<br>**三大方法论章**：`Causal_inference_in_urban_economics`（Baum-Snow & Ferreira）、`Spatial_methods`（Gibbons, Overman & Patacchini）、`Structural_estimation_in_urban_economics`（Holmes & Sieg） |
| **Vol.6** | 2025 | 量化空间经济学与当代前沿（12 篇英文 PDF） | `Quantitative Regional Economics`（Allen & Arkolakis）、`Quantitative Urban Economics`（Redding）、`Spatial Sorting and Inequality`（Diamond & Suárez Serrato）、`Optimal Spatial Policies`（Fajgelbaum & Gaubert）、`Transport Infrastructure and Policy Evaluation`（Donaldson）、`Spatial Dynamics`（Desmet & Parro）、`Spatial Economics for Low- and Middle-Income Countries`（Bryan, Frye & Morten）、`Spatial Environmental Economics`（Balboni & Shapiro）、`Housing Supply and Housing Affordability`（Baum-Snow & Duranton）、`Local Labor Markets`（Moretti）、`Where Have All the Good Jobs Gone?`（Hanson）、`New Data and Insights in Regional and Urban Economics`（Abramitzky, Boustan & Storeygard） |

---

## 二、现有 121 个理论词的「手册对齐诊断」

目前 `data/handbook_terms.json` 仅把 45/121 词（37%）对齐到了 Vol.6，其余 76 词全部标为「无手册对照」。对照完整 6 卷目录后，这 121 词应拆分为 **5 类** 处理：

### A. 已有 Vol.6 对齐（45 词，基本保留，微调层级）
包括 `集聚经济`(47)、`知识溢出`(40)、`空间溢出`(17)、`空间均衡`(16)、`技能偏向型技术变迁`(11)、`空间错配`(9)、`税收归宿`(8)、`规模报酬递增`(8)、`收入分布`(7)、`人力资本`(6)、`城市体系`(6)、`企业区位选择`(5)、`比较优势`(5)、`财政外部性`(5)、`贸易成本`(5)、`资本化`(5)、`享乐价格理论`(4)、`市场可达性`(4)、`竞租理论`(4)、`迁移决策`(4)、`通勤成本`(4) 等。
> 注意：`反事实`(1) 虽然在 Vol.6 出现，本质属于实证/量化方法，建议移入方法词表。

### B. 新增可直接补对齐 Vol.1–5 的核心理论词（27 词）
这些词目前在库里标为「无手册对照」，实际在 Vol.1–5 有专门章节或核心理论定位：

| 现有概念 | 频次 | 建议标准英文 | 对应手册卷与章节 |
|---|---:|---|---|
| 区域收敛 | 13 | regional convergence / divergence | Vol.4 *Regional (Di)Convergence* |
| 外部性 | 12 | externalities | Vol.2 Ch.33 / Vol.4 *Micro-foundations* |
| 社会网络 | 9 | social networks | Vol.5 *Neighborhood and Network Effects* |
| 内生增长 | 6 | endogenous growth | Vol.1 Ch.6 / Vol.4 *Theories of Systems of Cities* |
| 就业乘数 | 6 | local employment multiplier | Vol.6 *Local Labor Markets* / Vol.5 *Place-Based Policies* |
| 空间集中 | 6 | geographic concentration | Vol.4 *Spatial Distribution of Economic Activities* |
| 企业异质性 | 4 | firm heterogeneity | Vol.5 *Agglomeration Theory with Heterogeneous Agents* |
| 挤出效应 | 4 | crowding out / displacement | Vol.5 *Place-Based Policies* |
| 累积因果 | 4 | cumulative causation | Vol.1 Ch.16 *发展中国家的区域政策* |
| 财政联邦主义 | 4 | fiscal federalism / decentralization | Vol.4 *Fiscal Decentralization* / Vol.5 *Taxes in Cities* |
| 社会资本 | 4 | social capital | Vol.5 *Neighborhood and Network Effects* |
| 产权 | 3 | property rights / tenure security | Vol.3 Ch.44 / Vol.5 *Cities in Developing Countries* |
| 公共选择 | 3 | public choice / local political economy | Vol.2 Ch.29 / Vol.3 Ch.47 / Vol.4 *Urban Political Economics* |
| 委托代理 | 3 | principal-agent / intergovernmental incentives | Vol.4 *Fiscal Decentralization* / *Urban Political Economics* |
| 资源错配 | 3 | spatial misallocation | Vol.6 *Spatial Economics for LMICs* / *Optimal Spatial Policies* |
| 信贷约束 | 2 | credit constraints / mortgage finance | Vol.5 *How Mortgage Finance Affects the Urban Landscape* |
| 多重均衡 | 2 | multiple equilibria | Vol.4 *Agglomeration and Economic Geography* |
| 选择效应 | 2 | selection effect | Vol.5 *Agglomeration Theory with Heterogeneous Agents* |
| 工资刚性 | 2 | wage rigidity | Vol.3 Ch.39 *城市劳动力市场* |
| 农业区位论 | 1 | agricultural location theory (von Thünen) | Vol.2 Ch.17–18 / Vol.5 *Urban Land Use* |
| 空间竞争 | 1 | spatial competition | Vol.1 Ch.2 *生产活动区位* |
| 边界效应 | 1 | border effects | Vol.4 *The Empirics of Agglomeration and Trade* |
| 邻里外部性 | 1 | neighborhood effects | Vol.5 *Neighborhood and Network Effects* |
| 价格上限 | 1 | price ceiling / rent control | Vol.3 Ch.40 / Vol.5 *Regulation and Housing Supply* |
| 支付意愿 | 1 | willingness to pay (WTP) | Vol.3 Ch.41 *住房市场的享乐分析* |
| 增长极 | 1 | growth poles | Vol.1 Ch.16 *发展中国家的区域政策* |
| 金融摩擦 / 金融深化 | 1+1 | financial frictions / financial deepening | Vol.5 *Housing, Finance and the Macroeconomy* |

> **补齐效果**：仅这一步，手册对齐率就能从 **37%（45/121）提升到 ~60%+**，且高频词几乎全部有权威中英文与章节坐标。

### C. 演化经济地理 / 创新地理扩展支线（约 15 词，单列不硬塞）
这部分主要来自 2026 届《前沿文献导学》（技术扩散与区域发展差距），属于 **Evolutionary Economic Geography (EEG) & Innovation Geography** 学术传统，应作为独立扩展支线保留并补齐英文术语：

| 概念 | 频次 | 标准英文 | 说明 |
|---|---:|---|---|
| 路径依赖 | 18 | path dependence | EEG 核心概念（与 Vol.5 *Cycles and Persistence* 形成对话） |
| 关联性 | 13 | relatedness / technological relatedness | EEG 核心概念（Boschma / Hidalgo / Balland 体系） |
| 制度变迁 | 13 | institutional change | 制度经济学 / 演化地理交叉 |
| 技术扩散 | 9 | technology diffusion | 与 Vol.1 Ch.6、Vol.5 *Agglomeration and Innovation* 衔接 |
| 价值链治理 | 6 | global value chain (GVC) governance | 全球价值链文献 |
| 功能升级 | 5 | functional upgrading | GVC 升级机制 |
| 创业发现 | 4 | entrepreneurial discovery | 欧盟智能专业化（Smart Specialization）核心机制 |
| 区域创新系统 | 4 | regional innovation system (RIS) | 创新地理核心框架 |
| 吸收能力 | 3 | absorptive capacity | 组织/区域学习机制 |
| 复杂度 | 3 | economic / technological complexity | Hidalgo & Hausmann 复杂度框架 |
| 发展陷阱 | 2 | regional development trap | Balland & Boschma (2025) 等前沿议题 |
| 创造性破坏 | 2 | creative destruction | 熊彼特内生增长 / 创新地理 |
| 系统失灵 / 网络失灵 | 1+1 | system failure / network failure | 创新政策理论依据 |
| 知识网络 | 1 | knowledge networks | 与 Vol.5 社会网络衔接 |

### D. 建议从「理论词表」剥离，独立建「实证方法与体裁词表」（8 词）
直接锚定 **Vol.5 三大方法论章**（`Causal Inference`、`Spatial Methods`、`Structural Estimation`）+ **Vol.6 新数据章**（`New Data and Insights`）：

- 现有混入的非理论词：`潜在结果`(3)、`处理效应`(2)、`反事实`(1)、`空间依赖`(3)、`空间异质性`(2)、`文献计量`(1)、`系统综述`(1)、`报告规范`(1)（另有 `区域科学`(1)、`学科互补`(1) 属于学科史/元研究体裁）。
- 独立方法词表建议设 8–10 个规范词：`双重差分 (DID)`、`工具变量 (IV)`、`断点回归 (RDD)`、`事件研究 (Event Study)`、`空间计量 (Spatial Econometrics)`、`量化空间结构模型 (Quantitative Spatial Model)`、`自然实验 / 准实验`、`新型空间大数据 (卫星/手机/文本)`、`理论建模`、`综述 / 文献计量`。

### E. 建议归并的同义 / 近义碎片词（先期清单，共 10 组）

| 归并前（碎片词） | 建议规范词 | 理由 |
|---|---|---|
| 拥挤成本 (1) | **拥堵外部性** | 同指 congestion externality（Vol.3 Ch.46 / Vol.6） |
| 网络效应 (1) | **网络外部性** (6) | 完全同义（network externalities） |
| 产业区位 (1) | **企业区位选择** (5) | 同指 location choice（Vol.4 / Vol.6） |
| 生产外部性 (1) | **马歇尔外部性** (3) 或 **集聚经济** | 看原文是否特指产业内溢出 |
| 外部性内部化 (1) | **庇古税** / **科斯定理** / **外部性** | 属治理机制而非独立概念 |
| 空间集中 (6) | 视原文归入 **集聚经济** 或保留为 **空间集聚/集中**（作父类或测度） | 需抽检这 6 篇原文区分「描述性集中」与「集聚机制」 |
| 城市规模分布 (3) / 齐普夫定律 (3) | 保留细词，挂在父类 **城市体系** (6) 下 | 用父子层级替代平级竞争 |
| 劳动池共享 (2) / 马歇尔外部性 (3) / 知识溢出 (40) | 保留细词，挂在父类 **集聚经济** (47) 下 | 直接对应 Vol.4 Duranton & Puga 共享—匹配—学习框架 |
| 冰山成本 (1) / 运输成本 (1) | 挂在父类 **贸易成本** (5) 下 | 对应 Vol.4 / Vol.5 / Vol.6 空间成本体系 |
| 无谓损失 (2) / 次优理论 (4) / 最优税收 (1) | 归入「最优空间政策与财政」主题域，保留细词 | 避免与一般微观术语混淆 |

---

## 三、建议的三级学科本体骨架（`data/taxonomy.json` 蓝图）

把现有 121 个平面词清洗并收拢为 **~75 个规范理论词（分 7 个学科域）+ ~10 个实证方法词**：

1. **集聚经济与空间结构（Vol.2 / Vol.4 / Vol.5 / Vol.6）**
   - `集聚经济` → 子词：`知识溢出`、`劳动池共享`、`马歇尔外部性`、`规模报酬递增`、`企业异质性`、`选择效应`
   - `城市体系` → 子词：`城市规模分布`、`齐普夫定律`
   - `城市空间结构` → 子词：`单中心模型`、`竞租理论`、`地价梯度`、`农业区位论`
2. **空间均衡、贸易与交通（Vol.1 / Vol.4 / Vol.5 / Vol.6）**
   - `空间均衡`、`多重均衡`、`空间溢出`、`新经济地理学`、`中心—外围`
   - `贸易成本` → 子词：`冰山成本`、`运输成本`、`通勤成本`、`市场可达性`、`边界效应`、`比较优势`、`垄断竞争`、`企业区位选择`
3. **地方劳动力市场、迁移与空间不平等（Vol.3 / Vol.5 / Vol.6）**
   - `人力资本`、`技能偏向型技术变迁`、`空间错配`、`就业乘数`、`劳动供给弹性`、`工资刚性`、`收入分布`
   - `迁移决策` → 子词：`迁移成本`、`城市舒适性`、`社会网络`、`邻里外部性`、`社会资本`
4. **地方公共财政、区位政策与政治经济（Vol.2 / Vol.3 / Vol.4 / Vol.5 / Vol.6）**
   - `税收归宿`、`最优税收`、`财政外部性`、`财政联邦主义`、`公共品`、`公共资本`、`公共选择`、`委托代理`
   - `区位导向政策`（可从现有 `挤出效应`、`次优理论`、`资本化`、`资源错配` 梳理衔接 Vol.5 *Place-Based Policies*）
5. **住房、土地、环境与金融（Vol.2 / Vol.3 / Vol.5 / Vol.6）**
   - `住房供给弹性`、`土地供给弹性`、`享乐价格理论`、`资本化`、`产权`、`价格上限`
   - `外部性` → 子词：`拥堵外部性`、`庇古税`、`科斯定理`、`网络外部性`
   - `信贷约束`、`信息不对称`、`金融摩擦`
6. **区域增长与长期空间动态（Vol.1 / Vol.4 / Vol.5 / Vol.6）**
   - `区域收敛`、`内生增长`、`结构转型`、`累积因果`、`增长极`
7. **演化经济地理与创新地理（EEG 扩展支线，服务 2026 前沿导学）**
   - `路径依赖`、`关联性`、`技术扩散`、`区域创新系统`、`吸收能力`、`创业发现`、`复杂度`、`发展陷阱`、`创造性破坏`、`制度变迁`、`价值链治理`、`功能升级`

---

## 四、进入第 2 步前需要你确认的 3 个决策点

1. **Vol.5 目录位置**：目前 Vol.5 的 23 篇 PDF 在上一级目录（`D:\桌面\1\专业英语\Handbook of Regional and Urban Economics, Vol.5`），不在本仓库内。构建 `data/taxonomy.json` 时只需要提取它的章节元数据与术语映射（不需要把 PDF 拷进仓库），是否同意把 Vol.1–6 全部纳入词表出处？
2. **「集聚经济 / 知识溢出」的颗粒度原则**：在重标 170 篇文献时，如果原文明确讲的是细分机制（如 `劳动池共享`、`马歇尔外部性`），是否同意**只标细词、前端自动关联父类**（避免父子词重复占用每篇的 1–3 个名额）？
3. **方法标签是否独立展示**：将 `潜在结果 / 处理效应 / 空间依赖 / 文献计量` 等剥离成独立的 `methods` 字段，是否同时在前端「知识网络」或「文献筛选」里开放按实证方法筛选？
