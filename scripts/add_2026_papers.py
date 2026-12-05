# -*- coding: utf-8 -*-
"""把 2026 年《前沿文献导学》课程 72 篇文献并入 data/papers.json 与 theory_keywords.json。

数据来源：《前沿文献导学课程大纲_技术扩散与区域发展差距.docx》（附录一 24 篇核心 + 附录二 48 篇选读）。
- 全部 72 篇按主题并入现有 A/B/C/D 四个模块（无新增模块）。
- 19 篇有本地 PDF（2026年文献/第13-16次），其余 53 篇仅题录+DOI。
- rawKeywords 为中文主题词（课程大纲未提供作者原关键词），用于检索。

用法：
    python scripts/add_2026_papers.py            # 并入（幂等，按 DOI 去重）
    python scripts/add_2026_papers.py --no-pdf   # 只并题录，不复制 PDF
"""
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
PAPERS = DATA / "papers.json"
THEORY = DATA / "theory_keywords.json"
PDF_DIR = ROOT / "papers_pdf"
SRC_BASE = ROOT / "2020-2025年专业文献及政策案例作业"
SCAN_DIRS = [
    SRC_BASE / "2026年文献" / "第13-14次文献",
    SRC_BASE / "2026年文献" / "第15-16次文献",
]

# 子类名（与 modules.json 一致）
A1, A2, A3, A4 = "城市与区域经济理论", "集聚、创新与知识溢出", "空间计量与因果推断", "城市治理与城市政策"
B1, B2, B3, B4 = "区域增长与区域差距", "数字经济与数字地理", "空间数据与城市测度", "创业、知识网络与区域创新"
C1, C2, C3, C4 = "区域政策与地方导向政策", "地方公共财政与税收竞争", "开发区、经济特区与产业园区", "区域一体化与边界效应"

# 每个条目：key(方括号编号，用于匹配 PDF), m, sub, title, cn, authors, year, venue,
#          [理论关键词×3], [主题词 rawKeywords], doi, note(课次角色+版本)
P = [
    # ---- 附录一 核心 [1]–[24] ----
    ("1", "B", B1, "Unseen costs: the inequities of the geography of innovation", "创新地理分布不均的隐性代价",
     "R. Boschma, R. D. Fitjar, E. Giuliani, S. Iammarino", 2025, "Regional Studies",
     ["知识溢出", "区域收敛", "空间溢出"], ["创新地理", "区域不平等", "创新成本"],
     "10.1080/00343404.2024.2445594", "第4次共同导读（议程性文章）"),
    ("2", "A", A2, "The Diffusion of New Technologies", "新技术的扩散",
     "A. Kalyani, N. Bloom, M. Carvalho, T. Hassan, J. Lerner, A. Tahoun", 2025, "The Quarterly Journal of Economics",
     ["技术扩散", "知识溢出", "空间溢出"], ["技术扩散", "技术岗位", "空间分布"],
     "10.1093/qje/qjaf002", "第5次主读，第14次复用（本地为 INET 工作论文版）"),
    ("3", "B", B4, "International knowledge connectivity and the increasing concentration of innovation in major global cities", "国际知识连接与全球城市创新集中度的上升",
     "J. Cantwell, S. Zaman", 2024, "Journal of Economic Geography",
     ["知识溢出", "集聚经济", "城市体系"], ["知识连接", "全球城市", "创新集中"],
     "10.1093/jeg/lbae013", "第5次对读"),
    ("4", "B", B2, "Death of distance? Remote collaboration and scientific breakthroughs", "距离之死？远程协作与科学突破",
     "C. B. Frey, G. Presidente", 2026, "Industrial and Corporate Change",
     ["知识溢出", "空间溢出", "网络外部性"], ["远程协作", "科学突破", "地理距离"],
     "10.1093/icc/dtag012", "第6次主读"),
    ("5", "B", B2, "Remote collaboration fuses fewer breakthrough ideas", "远程协作产生的突破性想法更少",
     "Y. Lin, C. B. Frey, L. Wu", 2023, "Nature",
     ["知识溢出", "网络外部性", "社会网络"], ["远程协作", "突破性创新", "团队分工"],
     "10.1038/s41586-023-06767-1", "第6次对读（较早比较基准）"),
    ("6", "B", B4, "When does international knowledge connectivity of global cities attract R&D investments? The role of concentrated ownership through organizational pipelines", "全球城市的国际知识连接何时吸引研发投资？组织管道中集中所有权的作用",
     "R. Belderbos, G. H. Lee, R. Mudambi, H. S. Du, D. Somers", 2024, "Research Policy",
     ["知识溢出", "企业区位选择", "空间集中"], ["知识管道", "研发投资", "全球城市"],
     "10.1016/j.respol.2024.105083", "第7次主读"),
    ("7", "A", A1, "Clusters and knowledge: local buzz, global pipelines and the process of knowledge creation", "集群与知识：本地蜂鸣、全球管道与知识创造过程",
     "H. Bathelt, A. Malmberg, P. Maskell", 2004, "Progress in Human Geography",
     ["知识溢出", "社会网络", "集聚经济"], ["本地蜂鸣", "全球管道", "知识创造"],
     "10.1191/0309132504ph469oa", "第7次理论对读"),
    ("8", "A", A2, "Divergent paths for green transition: regional disparities in technology diversification", "绿色转型的分化路径：技术多样化的区域差距",
     "N. Grashof, S. Basilico", 2025, "Regional Studies",
     ["技术扩散", "关联性", "路径依赖"], ["绿色技术", "技术多样化", "区域差距"],
     "10.1080/00343404.2024.2363327", "第8次主读"),
    ("9", "A", A1, "Absorptive Capacity: A New Perspective on Learning and Innovation", "吸收能力：学习与创新的新视角",
     "W. M. Cohen, D. A. Levinthal", 1990, "Administrative Science Quarterly",
     ["吸收能力", "知识溢出", "人力资本"], ["吸收能力", "学习", "创新"],
     "10.2307/2393553", "第8次理论对读"),
    ("10", "A", A2, "Functional upgrading and downgrading in global value chains: Evidence from EU regions using a relatedness/complexity framework", "全球价值链中的功能升级与降级：基于关联性/复杂度框架的欧盟地区证据",
     "E. Hernández-Rodríguez, R. Boschma, A. Morrison, X. Ye", 2025, "Papers in Regional Science",
     ["功能升级", "关联性", "复杂度"], ["全球价值链", "功能升级", "欧盟地区"],
     "10.1016/j.pirs.2024.100072", "第9次主读"),
    ("11", "C", C1, "Smart specialization policy in the European Union: relatedness, knowledge complexity and regional diversification", "欧盟智能专业化政策：关联性、知识复杂度与区域多样化",
     "P.-A. Balland, R. Boschma, J. Crespo, D. L. Rigby", 2019, "Regional Studies",
     ["关联性", "复杂度", "区域收敛"], ["智能专业化", "区域多样化", "欧盟"],
     "10.1080/00343404.2018.1437900", "第9次理论与方法对读"),
    ("12", "C", C1, "Interregional collaboration and the internationalisation of place-based innovation policy", "区域间协作与地方导向创新政策的国际化",
     "R. Boschma, S. Iammarino, A. Olechnicka", 2026, "Journal of International Business Policy",
     ["区域创新系统", "制度变迁", "空间溢出"], ["区域间协作", "地方导向政策", "创新政策"],
     "10.1057/s42214-026-00242-0", "第10次主读"),
    ("13", "A", A2, "The role of complementary interregional linkages for functional upgrading and downgrading of global value chains in EU regions", "互补性区域间联系对欧盟地区全球价值链功能升级与降级的作用",
     "E. Hernández-Rodríguez, R. Boschma, A. Morrison, X. Ye", 2025, "Industry and Innovation",
     ["关联性", "功能升级", "知识溢出"], ["互补性联系", "全球价值链", "功能升级"],
     "10.1080/13662716.2025.2480624", "第10次对读"),
    ("14", "B", B1, "Technological invention and local labour markets: Evidence from France, Germany and the UK", "技术发明与地方劳动力市场：来自法德英的证据",
     "C. Ioramashvili", 2024, "Research Policy",
     ["知识溢出", "就业乘数", "人力资本"], ["技术发明", "地方劳动力市场", "就业"],
     "10.1016/j.respol.2024.105021", "第11次主读"),
    ("15", "B", B1, "Employment imbalances in EU regions: technological dependence or high-tech trade centrality?", "欧盟地区的就业失衡：技术依赖还是高科技贸易中心性？",
     "A. L. Wirkierman, T. Ciarli, M. Savona", 2025, "Regional Studies",
     ["技能偏向型技术变迁", "空间错配", "比较优势"], ["就业失衡", "技术依赖", "高科技贸易"],
     "10.1080/00343404.2024.2392794", "第11次对读"),
    ("16", "B", B1, "Smile-and-go. Regional performance through global value chains in Europe", "微笑与离开：欧洲通过全球价值链实现的地区表现",
     "R. Capello, R. Dellisanti", 2024, "Papers in Regional Science",
     ["价值链治理", "功能升级", "空间集中"], ["全球价值链", "地区表现", "微笑曲线"],
     "10.1016/j.pirs.2024.100018", "第12次主读"),
    ("17", "B", B2, "Gathering round Big Tech: How the market for acquisitions concentrates the digital sector", "聚集于大型科技公司：并购市场如何集中数字部门",
     "C. Ioramashvili, M. Feldman, F. Guy, S. Iammarino", 2024, "Cambridge Journal of Regions, Economy and Society",
     ["企业异质性", "空间集中", "选择效应"], ["大型科技公司", "并购", "数字部门"],
     "10.1093/cjres/rsae003", "第12次机制对读"),
    ("18", "B", B1, "The unequal effects of trade and automation across local labor markets", "贸易与自动化对地方劳动力市场的不均等影响",
     "S. Galle, L. Lorentzen", 2024, "Journal of International Economics",
     ["技能偏向型技术变迁", "空间错配", "迁移决策"], ["贸易", "自动化", "地方劳动力市场"],
     "10.1016/j.jinteco.2024.103912", "第13次主读（本地为出版版）"),
    ("19", "B", B1, "Real Wage Inequality", "实际工资不平等",
     "E. Moretti", 2013, "American Economic Journal: Applied Economics",
     ["空间均衡", "收入分布", "享乐价格理论"], ["实际工资", "住房成本", "城市间差距"],
     "10.1257/app.5.1.65", "第13次测度对读（本地为 IZA 工作论文版）"),
    ("20", "B", B1, "An evolutionary approach to regional development traps in Europe", "欧洲区域发展陷阱的演化视角",
     "P.-A. Balland, R. Boschma", 2025, "Regional Studies",
     ["发展陷阱", "路径依赖", "区域收敛"], ["发展陷阱", "区域追赶", "演化经济地理"],
     "10.1080/00343404.2025.2586708", "第14次主读（本地为出版版）"),
    ("21", "C", C1, "Does public R&D funding reinforce regional disparities? Exploring the changing geography of public and business R&D expenditure in Europe", "公共研发资助是否加剧区域差距？欧洲公共与企业研发支出地理格局的变迁",
     "R. D. Fitjar", 2025, "Research Policy",
     ["区域收敛", "空间溢出", "财政外部性"], ["公共研发资助", "区域差距", "研发支出"],
     "10.1016/j.respol.2025.105312", "第15次主读（本地为正式版）"),
    ("22", "C", C1, "One size fits all? Towards a differentiated regional innovation policy approach", "一刀切？走向差异化的区域创新政策路径",
     "F. Tödtling, M. Trippl", 2005, "Research Policy",
     ["区域创新系统", "制度变迁", "次优理论"], ["区域创新政策", "差异化", "政策设计"],
     "10.1016/j.respol.2005.01.018", "第15次理论对读（本地为会议草稿）"),
    ("23", "C", C1, "The impact of innovation policy on the regional economies of Europe", "创新政策对欧洲区域经济的影响",
     "P. Casas, T. Christou, A. García-Rodríguez, N. J. Lazarou, P. Lecca, P. Monfort, S. Salotti", 2025, "Cambridge Journal of Regions, Economy and Society",
     ["区域收敛", "空间均衡", "空间溢出"], ["创新政策", "空间一般均衡", "区域经济"],
     "10.1093/cjres/rsaf012", "第16次主读（本地为正式版）"),
    ("24", "C", C1, "A Toolkit of Policies to Promote Innovation", "促进创新的政策工具箱",
     "N. Bloom, J. Van Reenen, H. Williams", 2019, "Journal of Economic Perspectives",
     ["次优理论", "财政外部性", "外部性"], ["创新政策", "政策工具", "政策评价"],
     "10.1257/jep.33.3.163", "第16次政策证据对读（本地为接受稿）"),

    # ---- 附录二 选读 [E01]–[E48] ----
    ("E01", "A", A1, "Endogenous Technological Change", "内生技术变迁",
     "P. M. Romer", 1990, "Journal of Political Economy",
     ["内生增长", "规模报酬递增", "知识溢出"], ["内生增长", "研发激励", "知识非竞争性"],
     "10.1086/261725", "第1次选读（增长理论基础）"),
    ("E02", "A", A1, "A Model of Growth Through Creative Destruction", "创造性破坏的增长模型",
     "P. Aghion, P. Howitt", 1992, "Econometrica",
     ["创造性破坏", "内生增长", "知识溢出"], ["创造性破坏", "增长模型", "创新与替代"],
     "10.2307/2951599", "第1次选读（创新与替代机制）"),
    ("E03", "A", A2, "R&D Spillovers and the Geography of Innovation and Production", "研发溢出与创新和生产的地理",
     "D. B. Audretsch, M. P. Feldman", 1996, "American Economic Review",
     ["知识溢出", "集聚经济", "外部性"], ["研发溢出", "创新地理", "空间分布"],
     "10.2307/2118216", "第1次选读（创新地理实证起点）"),
    ("E04", "A", A2, "Geographic Localization of Knowledge Spillovers as Evidenced by Patent Citations", "专利引用所证实的知识溢出地理本地化",
     "A. B. Jaffe, M. Trajtenberg, R. Henderson", 1993, "The Quarterly Journal of Economics",
     ["知识溢出", "集聚经济", "外部性"], ["专利引用", "知识溢出", "地理本地化"],
     "10.2307/2118401", "第2次选读（知识溢出识别）"),
    ("E05", "A", A1, "Proximity and Innovation: A Critical Assessment", "邻近性与创新：一项批判性评估",
     "R. Boschma", 2005, "Regional Studies",
     ["知识溢出", "集聚经济", "社会网络"], ["邻近性", "创新", "概念框架"],
     "10.1080/0034340052000320887", "第2次选读（多维邻近性）"),
    ("E06", "A", A2, "What Causes Industry Agglomeration? Evidence from Coagglomeration Patterns", "产业集聚的成因：来自共同集聚模式的证据",
     "G. Ellison, E. L. Glaeser, W. R. Kerr", 2010, "American Economic Review",
     ["集聚经济", "马歇尔外部性", "空间集中"], ["产业集聚", "共同集聚", "竞争性机制"],
     "10.1257/aer.100.3.1195", "第2次选读（竞争性机制比较）"),
    ("E07", "A", A1, "Profiting from Technological Innovation: Implications for Integration, Collaboration, Licensing and Public Policy", "从技术创新中获益：一体化、协作、许可与公共政策的影响",
     "D. J. Teece", 1986, "Research Policy",
     ["价值链治理", "制度变迁", "知识溢出"], ["创新收益", "可占有性", "互补性资产"],
     "10.1016/0048-7333(86)90027-2", "第3次选读（创新收益获取）"),
    ("E08", "A", A2, "How Do Regions Diversify over Time? Industry Relatedness and the Development of New Growth Paths in Regions", "地区如何随时间多样化？产业关联性与地区新增长路径的发展",
     "F. Neffke, M. Henning, R. Boschma", 2011, "Economic Geography",
     ["关联性", "路径依赖", "集聚经济"], ["产业关联性", "区域多样化", "增长路径"],
     "10.1111/j.1944-8287.2011.01121.x", "第3次选读（区域能力与产业进入）"),
    ("E09", "A", A2, "Relatedness as Driver of Regional Diversification: A Research Agenda", "关联性作为区域多样化驱动：一项研究议程",
     "R. Boschma", 2017, "Regional Studies",
     ["关联性", "路径依赖", "区域收敛"], ["关联性", "区域多样化", "研究议程"],
     "10.1080/00343404.2016.1254767", "第3次选读（区域多样化研究议程）"),
    ("E10", "A", A3, "Literature review as a research methodology: An overview and guidelines", "文献综述作为一种研究方法：概览与指南",
     "H. Snyder", 2019, "Journal of Business Research",
     ["反事实", "潜在结果", "处理效应"], ["文献综述", "研究方法", "综述设计"],
     "10.1016/j.jbusres.2019.07.039", "第4次选读（综述研究设计）"),
    ("E11", "A", A3, "The PRISMA 2020 statement: an updated guideline for reporting systematic reviews", "PRISMA 2020 声明：系统综述报告更新指南",
     "M. J. Page, et al.", 2021, "BMJ",
     ["反事实", "潜在结果", "处理效应"], ["系统综述", "报告规范", "检索透明"],
     "10.1136/bmj.n71", "第4次选读（检索与筛选透明度）"),
    ("E12", "A", A3, "How to conduct a bibliometric analysis: An overview and guidelines", "如何开展文献计量分析：概览与指南",
     "N. Donthu, S. Kumar, D. Mukherjee, N. Pandey, W. M. Lim", 2021, "Journal of Business Research",
     ["反事实", "潜在结果", "处理效应"], ["文献计量", "引文分析", "研究方法"],
     "10.1016/j.jbusres.2021.04.070", "第4次选读（文献计量方法）"),
    ("E13", "A", A2, "An Exploration of Technology Diffusion", "技术扩散的探索",
     "D. Comin, B. Hobijn", 2010, "American Economic Review",
     ["技术扩散", "规模报酬递增", "结构转型"], ["技术到达", "技术采用", "扩散速度"],
     "10.1257/aer.100.5.2031", "第5次选读（技术到达与采用）"),
    ("E14", "B", B1, "If Technology Has Arrived Everywhere, Why Has Income Diverged?", "如果技术已无处不在，为何收入仍分化？",
     "D. Comin, M. Mestieri", 2018, "American Economic Journal: Macroeconomics",
     ["技术扩散", "区域收敛", "累积因果"], ["技术采用", "采用强度", "收入分化"],
     "10.1257/mac.20150175", "第5次选读（采用广度与使用强度）"),
    ("E15", "A", A2, "International Technology Diffusion", "国际技术扩散",
     "W. Keller", 2004, "Journal of Economic Literature",
     ["技术扩散", "知识溢出", "贸易成本"], ["国际技术扩散", "扩散渠道", "知识溢出"],
     "10.1257/0022051042177685", "第5次选读（扩散渠道分类）"),
    ("E16", "B", B2, "Virtual communication curbs creative idea generation", "虚拟沟通抑制创意的产生",
     "M. S. Brucks, J. Levav", 2022, "Nature",
     ["知识溢出", "网络外部性", "社会网络"], ["虚拟沟通", "创意生成", "远程协作"],
     "10.1038/s41586-022-04643-y", "第6次选读（协作任务与认知机制）"),
    ("E17", "B", B2, "The effects of remote work on collaboration among information workers", "远程工作对信息工作者协作的影响",
     "L. Yang, D. Holtz, S. Jaffe, et al.", 2022, "Nature Human Behaviour",
     ["社会网络", "网络外部性", "空间溢出"], ["远程工作", "协作网络", "信息工作者"],
     "10.1038/s41562-021-01196-4", "第6次选读（协作网络结构）"),
    ("E18", "B", B2, "Hybrid working from home improves retention without damaging performance", "混合居家办公在不损害绩效的同时提高留任",
     "N. Bloom, R. Han, J. Liang", 2024, "Nature",
     ["网络外部性", "知识溢出", "城市舒适性"], ["混合办公", "留任", "工作绩效"],
     "10.1038/s41586-024-07500-2", "第6次选读（混合办公比较证据）"),
    ("E19", "B", B4, "Mobility of skilled workers and co-invention networks: an anatomy of localized knowledge flows", "技能工人的流动与共同发明网络：本地化知识流动的剖析",
     "S. Breschi, F. Lissoni", 2009, "Journal of Economic Geography",
     ["知识溢出", "社会网络", "人力资本"], ["人员流动", "共同发明网络", "知识流动"],
     "10.1093/jeg/lbp008", "第7次选读（人员流动与网络渠道）"),
    ("E20", "B", B4, "Regional innovation networks & high-growth entrepreneurship", "区域创新网络与高增长创业",
     "M. E. Araki, D. L. Bennett, G. A. Wagner", 2024, "Research Policy",
     ["知识网络", "创业发现", "企业异质性"], ["区域创新网络", "高增长创业", "创业转化"],
     "10.1016/j.respol.2023.104900", "第7次选读（网络与创业转化）"),
    ("E21", "A", A2, "Beyond “buzz”: knowledge interactions, innovation, and neighborhood characteristics", "超越“蜂鸣”：知识互动、创新与街区特征",
     "N. Matsiuk, D. Doloreux, R. Shearmur", 2024, "Journal of Economic Geography",
     ["知识溢出", "集聚经济", "社会资本"], ["知识互动", "街区特征", "微观空间"],
     "10.1093/jeg/lbae026", "第7次选读（微观空间与实际互动）"),
    ("E22", "A", A2, "Technological Relatedness and Knowledge Space: Entry and Exit of US Cities from Patent Classes", "技术关联性与知识空间：美国城市进入与退出专利类别",
     "D. L. Rigby", 2015, "Regional Studies",
     ["关联性", "路径依赖", "技术扩散"], ["技术关联性", "知识空间", "专利类别"],
     "10.1080/00343404.2013.854878", "第8次选读（技术进入与退出测度）"),
    ("E23", "A", A2, "Regional Branching and Key Enabling Technologies: Evidence from European Patent Data", "区域分支与关键使能技术：来自欧洲专利数据的证据",
     "S. Montresor, F. Quatraro", 2017, "Economic Geography",
     ["关联性", "技术扩散", "路径依赖"], ["区域分支", "关键使能技术", "专利"],
     "10.1080/00130095.2017.1326810", "第8次选读（关键使能技术与能力重组）"),
    ("E24", "A", A2, "How to reach new technological specialisation: The role of related technological capabilities and complementary technological linkages", "如何实现新的技术专业化：相关技术能力与互补性技术联系的作用",
     "M. Xu, C. Tao", 2024, "Technological Forecasting and Social Change",
     ["关联性", "技术扩散", "空间溢出"], ["技术专业化", "技术能力", "互补性联系"],
     "10.1016/j.techfore.2023.123123", "第8次选读（中国情境比较研究）"),
    ("E25", "A", A1, "The governance of global value chains", "全球价值链的治理",
     "G. Gereffi, J. Humphrey, T. Sturgeon", 2005, "Review of International Political Economy",
     ["价值链治理", "制度变迁", "比较优势"], ["全球价值链", "治理类型", "功能升级"],
     "10.1080/09692290500049805", "第9次选读（价值链治理基础）"),
    ("E26", "A", A1, "An evolutionary approach to regional studies on global value chains", "全球价值链区域研究的演化视角",
     "R. Boschma", 2024, "Regional Studies",
     ["价值链治理", "功能升级", "路径依赖"], ["全球价值链", "演化经济地理", "地方能力"],
     "10.1080/00343404.2024.2323035", "第9次选读（演化经济地理与价值链）"),
    ("E27", "A", A1, "How does insertion in global value chains affect upgrading in industrial clusters?", "嵌入全球价值链如何影响产业集群升级？",
     "J. Humphrey, H. Schmitz", 2002, "Regional Studies",
     ["价值链治理", "功能升级", "制度变迁"], ["产业集群", "全球价值链", "升级类型"],
     "10.1080/0034340022000022198", "第9次选读（升级类型辨析）"),
    ("E28", "A", A2, "Complementary interregional linkages and Smart Specialisation: an empirical study on European regions", "互补性区域间联系与智能专业化：欧洲地区实证研究",
     "P.-A. Balland, R. Boschma", 2021, "Regional Studies",
     ["关联性", "空间溢出", "集聚经济"], ["互补性联系", "智能专业化", "欧洲地区"],
     "10.1080/00343404.2020.1861240", "第10次选读（互补性联系的测度）"),
    ("E29", "A", A2, "The impact of relatedness and unrelatedness on breakthrough innovation in China: Examining the role of complementary interregional linkages", "关联性与非关联性对中国突破性创新的影响：互补性区域间联系的作用",
     "H. Chen, P. Chen, S. Hu, X. Cao, G. Zeng", 2025, "Applied Geography",
     ["关联性", "知识溢出", "空间溢出"], ["突破性创新", "互补性联系", "中国城市"],
     "10.1016/j.apgeog.2025.103667", "第10次选读（中国城市与突破性创新）"),
    ("E30", "B", B4, "The role of collaborative networks in supporting the innovation performances of lagging-behind European regions", "协作网络在支撑欧洲落后地区创新绩效中的作用",
     "I. De Noni, L. Orsi, F. Belussi", 2018, "Research Policy",
     ["社会网络", "知识溢出", "吸收能力"], ["协作网络", "落后地区", "创新绩效"],
     "10.1016/j.respol.2017.09.006", "第10次选读（后发地区网络条件）"),
    ("E31", "B", B2, "Robots and Jobs: Evidence from US Labor Markets", "机器人与就业：来自美国劳动力市场的证据",
     "D. Acemoglu, P. Restrepo", 2020, "Journal of Political Economy",
     ["技能偏向型技术变迁", "空间错配", "就业乘数"], ["工业机器人", "就业", "劳动力市场"],
     "10.1086/705716", "第11次选读（地方自动化冲击）"),
    ("E32", "B", B2, "New Frontiers: The Origins and Content of New Work, 1940–2018", "新前沿：新工作的起源与内容（1940—2018）",
     "D. Autor, C. Chin, A. Salomons, B. Seegmiller", 2024, "The Quarterly Journal of Economics",
     ["技能偏向型技术变迁", "结构转型", "就业乘数"], ["新工作", "任务创造", "岗位替代"],
     "10.1093/qje/qjae008", "第11次选读（新任务与岗位创造）"),
    ("E33", "B", B2, "What Happens to Workers at Firms that Automate?", "自动化企业中的工人会怎样？",
     "J. Bessen, M. Goos, A. Salomons, W. van den Berge", 2025, "The Review of Economics and Statistics",
     ["技能偏向型技术变迁", "空间错配", "人力资本"], ["自动化", "劳动者调整", "收入"],
     "10.1162/rest_a_01284", "第11次选读（劳动者调整路径）"),
    ("E34", "B", B1, "Who profits from innovation in global value chains?: a study of the iPod and notebook PCs", "谁从全球价值链的创新中获益？对 iPod 与笔记本电脑的研究",
     "J. Dedrick, K. L. Kraemer, G. Linden", 2010, "Industrial and Corporate Change",
     ["价值链治理", "空间集中", "收入分布"], ["全球价值链", "利润分配", "产品价值"],
     "10.1093/icc/dtp032", "第12次选读（产品价值与收益拆分）"),
    ("E35", "B", B1, "Innovation and Top Income Inequality", "创新与顶端收入不平等",
     "P. Aghion, U. Akcigit, A. Bergeaud, R. Blundell, D. Hémous", 2019, "The Review of Economic Studies",
     ["收入分布", "内生增长", "创造性破坏"], ["创新", "顶端收入", "收入不平等"],
     "10.1093/restud/rdy027", "第12次选读（收益分配的群体差异）"),
    ("E36", "B", B2, "Artificial intelligence, firm growth, and product innovation", "人工智能、企业成长与产品创新",
     "T. Babina, A. Fedyk, A. He, J. Hodson", 2024, "Journal of Financial Economics",
     ["技能偏向型技术变迁", "企业异质性", "知识溢出"], ["人工智能", "企业成长", "产品创新"],
     "10.1016/j.jfineco.2023.103745", "第12次选读（人工智能与企业收益）"),
    ("E37", "B", B2, "Tasks, Automation, and the Rise in U.S. Wage Inequality", "任务、自动化与美国工资不平等的上升",
     "D. Acemoglu, P. Restrepo", 2022, "Econometrica",
     ["技能偏向型技术变迁", "收入分布", "空间错配"], ["任务", "自动化", "工资不平等"],
     "10.3982/ECTA19815", "第13次选读（任务结构与工资分化）"),
    ("E38", "B", B2, "Generative AI at Work", "工作中的生成式人工智能",
     "E. Brynjolfsson, D. Li, L. R. Raymond", 2025, "The Quarterly Journal of Economics",
     ["技能偏向型技术变迁", "人力资本", "知识溢出"], ["生成式人工智能", "生产率", "技能异质性"],
     "10.1093/qje/qjae044", "第13次选读（技术使用收益异质性，本地为 NBER 工作论文版）"),
    ("E39", "B", B2, "Artificial intelligence and jobs: evidence from US commuting zones", "人工智能与就业：来自美国通勤区的证据",
     "A. Bonfiglioli, R. Crinò, G. Gancia, I. Papadakis", 2025, "Economic Policy",
     ["技能偏向型技术变迁", "空间错配", "就业乘数"], ["人工智能", "就业", "通勤区"],
     "10.1093/epolic/eiae059", "第13次选读（AI 的地方劳动力市场证据，无本地全文）"),
    ("E40", "B", B1, "Regional inequality in Europe: evidence, theory and policy implications", "欧洲的区域不平等：证据、理论与政策含义",
     "S. Iammarino, A. Rodríguez-Pose, M. Storper", 2019, "Journal of Economic Geography",
     ["区域收敛", "累积因果", "空间均衡"], ["区域不平等", "欧洲", "发展路径"],
     "10.1093/jeg/lby021", "第14次选读（区域差距的解释背景）"),
    ("E41", "B", B1, "The Regional Development Trap in Europe", "欧洲的区域发展陷阱",
     "A. Diemer, S. Iammarino, A. Rodríguez-Pose, M. Storper", 2022, "Economic Geography",
     ["发展陷阱", "区域收敛", "路径依赖"], ["发展陷阱", "地区轨迹", "欧洲"],
     "10.1080/00130095.2022.2080655", "第14次选读（发展陷阱概念与识别）"),
    ("E42", "B", B1, "Technological complexity and economic growth of regions", "地区的技术复杂度与经济增长",
     "L. Mewes, T. Broekel", 2022, "Research Policy",
     ["复杂度", "区域收敛", "关联性"], ["技术复杂度", "区域增长", "专利"],
     "10.1016/j.respol.2020.104156", "第14次选读（复杂度与地区经济结果，本地为 PEEG 工作论文版）"),
    ("E43", "C", C1, "Financing Innovation: Evidence from R&D Grants", "创新融资：来自研发资助的证据",
     "S. T. Howell", 2017, "American Economic Review",
     ["挤出效应", "反事实", "处理效应"], ["研发资助", "创新融资", "政策评价"],
     "10.1257/aer.20150808", "第15次选读（研发资助的效果识别，本地为正式版）"),
    ("E44", "B", B4, "Accelerating Innovation Ecosystems: The Promise and Challenges of Regional Innovation Engines", "加速创新生态系统：区域创新引擎的机遇与挑战",
     "J. Guzman, F. Murray, S. Stern, H. Williams", 2024, "Entrepreneurship and Innovation Policy and the Economy",
     ["区域创新系统", "创业发现", "空间溢出"], ["创新生态系统", "区域创新引擎", "创业"],
     "10.1086/727744", "第15次选读（区域创新生态系统，本地为 NBER 工作论文版）"),
    ("E45", "C", C1, "European regions transitioning to green markets: the role of related capabilities and public procurement policies", "欧洲地区向绿色市场的转型：相关能力与公共采购政策的作用",
     "C. Castaldi, M. Abbasiharofteh, S. Petralia", 2026, "Research Policy",
     ["关联性", "技术扩散", "财政外部性"], ["绿色市场", "公共采购", "相关能力"],
     "10.1016/j.respol.2025.105374", "第15次选读（需求侧政策与地方能力，本地为 PEEG 工作论文版）"),
    ("E46", "C", C1, "Local Economic Development, Agglomeration Economies, and the Big Push: 100 Years of Evidence from the Tennessee Valley Authority", "地方经济发展、集聚经济与大推动：田纳西河流域管理局的百年证据",
     "P. Kline, E. Moretti", 2014, "The Quarterly Journal of Economics",
     ["集聚经济", "空间溢出", "反事实"], ["地方经济发展", "大推动", "集聚经济"],
     "10.1093/qje/qjt034", "第16次选读（长期地方政策评价，本地为 NBER 工作论文版）"),
    ("E47", "C", C1, "Optimal Spatial Policies, Geography, and Sorting", "最优空间政策、地理与分类",
     "P. D. Fajgelbaum, C. Gaubert", 2020, "The Quarterly Journal of Economics",
     ["空间均衡", "最优税收", "迁移决策"], ["空间政策", "人员分类", "空间均衡"],
     "10.1093/qje/qjaa001", "第16次选读（空间均衡与人员选择，本地为 NBER 工作论文版）"),
    ("E48", "C", C1, "The Intellectual Spoils of War? Defense R&D, Productivity, and International Spillovers", "战争的知识红利？国防研发、生产率与国际溢出",
     "E. Moretti, C. Steinwender, J. Van Reenen", 2025, "The Review of Economics and Statistics",
     ["知识溢出", "空间溢出", "财政外部性"], ["国防研发", "生产率", "国际溢出"],
     "10.1162/rest_a_01293", "第16次选读（公共研发与跨境溢出，本地为 NBER 工作论文版）"),
]


def scan_pdfs():
    """扫描 2026年文献 目录，返回 key -> (相对 SRC_BASE 的路径)。"""
    mapping = {}
    for d in SCAN_DIRS:
        if not d.exists():
            continue
        for f in sorted(d.glob("*.pdf")):
            name = f.name
            # 文件名形如 【第13次·主读】[18] ... 或 [E37] / [2]
            import re
            m = re.search(r"\[(E?\d+)\]", name)
            if m:
                mapping[m.group(1)] = str(f.relative_to(SRC_BASE))
    return mapping


def main():
    no_pdf = "--no-pdf" in sys.argv
    papers = json.loads(PAPERS.read_text(encoding="utf-8"))
    existing_dois = {p.get("url", "").split("doi.org/")[-1] for p in papers}
    next_n = max(p["n"] for p in papers) + 1
    counters = {"A": 36, "B": 18, "C": 35, "D": 15}

    theory = json.loads(THEORY.read_text(encoding="utf-8")) if THEORY.exists() else {}
    pdf_map = scan_pdfs() if not no_pdf else {}

    added, skipped, with_pdf = [], [], []
    for (key, m, sub, title, cn, authors, year, venue, kw, rk, doi, note) in P:
        if doi in existing_dois:
            skipped.append((key, title))
            continue
        cat = f"{m}-{counters[m]:03d}"
        counters[m] += 1
        entry = {
            "n": next_n, "m": m, "sub": sub, "title": title, "cn": cn,
            "authors": authors, "year": year, "venue": venue, "type": "期刊论文",
            "keywords": kw, "archive": "2026", "path": "", "note": note,
            "copies": 1, "cat": cat,
            "url": f"https://doi.org/{doi}", "linkKind": "doi", "rawKeywords": rk,
        }
        if key in pdf_map:
            rel = pdf_map[key]
            entry["path"] = rel
            src = SRC_BASE / rel
            dst = PDF_DIR / f"{cat}.pdf"
            PDF_DIR.mkdir(exist_ok=True)
            if src.exists() and not dst.exists():
                shutil.copy2(src, dst)
            with_pdf.append((cat, rel))
        papers.append(entry)
        theory[cat] = kw
        existing_dois.add(doi)
        added.append((cat, title))
        next_n += 1

    papers.sort(key=lambda p: p["cat"])
    PAPERS.write_text(json.dumps(papers, ensure_ascii=False, indent=1), encoding="utf-8")
    THEORY.write_text(json.dumps(theory, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"新增 {len(added)} 篇，跳过重复 {len(skipped)} 篇，带本地 PDF {len(with_pdf)} 篇")
    print(f"文献总数：{len(papers)}")
    from collections import Counter
    print("各模块新增：", dict(Counter(a[0].split('-')[0] for a in added)))
    if skipped:
        print("跳过：", skipped)


if __name__ == "__main__":
    main()
