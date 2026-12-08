# 区域与城市经济学知识库（文献与案例库）

把 2019—2026 届课程文献（170 篇，含 2026 届《前沿文献导学》70 篇）和《区域与城市经济政策案例库》（44 个案例）
合并成一个按四模块组织的知识库，支持离线浏览、全栈全文检索、带出处 AI 问答，以及基于《区域与城市经济学手册》Vol.1–6 构建的理论—文献—案例三元知识网络。

## 目录

```
知识库项目/
├── index.html                生成的页面，双击即可打开（也可直接部署到 Cloudflare Pages）
├── backend/                  全栈服务：检索、AI 问答、前端
│   ├── app.py                FastAPI 路由与静态托管
│   ├── db.py                 SQLite 建库与查询
│   ├── retriever.py          库内检索与相关推荐
│   ├── ai.py                 DeepSeek 问答
│   ├── requirements.txt
│   └── static/               前端页面
├── papers_pdf/               170 篇文献 PDF（379MB，随仓库发布，线上直接可读）
├── .env.example              API Key 配置模板
├── CONTRIBUTING.md           协作指南：本地起服务、分工、提交规范
├── docs/
│   ├── api.md                接口契约
│   ├── decisions.md          设计取舍记录
│   ├── theory-keywords.md    理论关键词全量清单（由脚本重算）
│   ├── handbook-taxonomy-draft.md  Vol.1–6 手册目录梳理与本体草案
│   └── keyword-audit-report.md     原文贴合度体检报告
├── .github/                  CI、PR 模板与 Issue 模板
├── data/
│   ├── modules.json          四模块二十一子类
│   ├── papers.json           170 篇文献元数据
│   ├── cases.json            44 个案例（已映射模块/子类，含正文段落）
│   ├── cases_raw.json        案例拆分中间产物（按原文专题，未映射）
│   ├── daodu.json            67 篇学生文献导读（仅后端保留，网页不展示）
│   ├── guides/               170 篇文献导读（每篇一个 JSON）
│   ├── taxonomy.json         受控学科本体（104 理论词 + 9 实证方法词，锚定手册 Vol.1–6 + EEG）
│   ├── theory_keywords_v2.json   170 篇文献理论词、原文依据（evidence）与方法标签
│   ├── theory_keywords.json  每篇文献的 1–3 个规范理论关键词（兼容视图）
│   ├── paper_methods.json    170 篇文献独立实证/研究方法标签
│   ├── case_theory_keywords.json 44 个政策案例的理论关键词与依据
│   ├── handbook_terms.json   手册 Vol.1–6 术语对照（78 词，中文、英文、卷章与定义）
│   └── papers_fulltext.json  文献全文（从 PDF 提取，随仓库发布）
├── scripts/
│   ├── extract_site_data.py  从线上页面提取 DATA，拆成 modules/papers 与模板
│   ├── extract_papers.py     从课程 PDF 提取文献全文（需 pymupdf）
│   ├── split_cases.py        案例库 docx → 44 条原始案例
│   ├── map_cases.py          案例映射模块子类、清模板字样、抽作者
│   ├── anonymize_authors.py  案例作者匿名化（默认输出新文件）
│   ├── build_taxonomy.py     构建受控本体 taxonomy.json 并校验覆盖率
│   ├── audit_theory_keywords.py  本地原文贴合度与规范性体检脚本（零 API 消耗）
│   ├── gen_theory_keywords.py    受控词表 + 原文依据锚定的理论关键词生成脚本
│   ├── gen_theory_keywords_doc.py 生成 docs/theory-keywords.md 清单
│   ├── download_missing_pdfs.py  补下载开放获取 PDF（带首页标题强校验防错配）
│   ├── ingest.py             一键入库与全量验收（校验 PDF、提全文、检导读/词表、重建与测试）
│   └── build.py              合并数据并渲染 index.html
└── template/
    ├── _source.html          线上页面原件（备份，勿改）
    └── index.template.html   可维护模板，渲染时注入数据
```

全部脚本只用 Python 标准库，无需安装依赖。

## 新增文献 / 案例一键入库与验收

新增 PDF（放入 `papers_pdf/{编目号}.pdf` 并登记 `data/papers.json`）或新增案例后，直接运行一条命令完成全文提取、PDF 防错配校验、导读与词表同步、原文贴合度体检、离线页重建和 17 项回归测试：

```bash
backend\.venv\Scripts\python.exe scripts\ingest.py          # 全流程入库 + 重建 + 验收
backend\.venv\Scripts\python.exe scripts\ingest.py --check  # 仅做体检，不修改任何文件
```

## 重建页面

```bash
python scripts/build.py
```

改了 `data/*.json` 或 `template/index.template.html` 之后跑这一句即可。

## 从原始资料重跑

```bash
python scripts/extract_papers.py   # 读 ../2020-2025年专业文献及政策案例作业/ 下的 PDF
python scripts/split_cases.py     # 读 ../区域与城市经济政策案例库.docx
python scripts/map_cases.py
python scripts/build.py
```

`extract_papers.py` 依赖 `pymupdf`，装在 backend 的 venv 里即可：
`backend\.venv\Scripts\pip install pymupdf`。源目录变了用 `--base` 指定。

`extract_site_data.py` 只在需要重新拉取线上页面时用，它会覆盖 `template/index.template.html`，
平时不要跑。

## 文献导读提示词

网页的「导读 prompt」标签（全栈版左侧「导读提示词」）提供一段可直接复制的提示词。
把文献题录、摘要或正文补在末尾，交给全栈版的「库内问答」，它会按统一结构生成阅读卡片：
研究问题、数据与方法、主要结论、关键词和 3 个阅读问题。

网页不展示学生写好的导读；67 份导读保留在 `data/daodu.json` 和 `/api/daodu`，供后台备查，
不进入静态页。提示词要求模型只依据所给材料作答，材料不足时明确说明，不编造文献、数据或结论。

## 知识网络

全栈版左侧「知识网络」顶部先给一张总体图：四个模块各一个节点，连线粗细表示两个模块共享多少个理论，点模块可以只看该模块。下面再给两种细粒度视图：

- **理论概念**：节点是受控理论关键词，大小对应使用它的文献数；连线附带共现次数、Jaccard 与 PMI 归一化强度。点开概念可查看标准英文名、手册 Vol.1–6 出处、一句话定义、上下位理论层级跳转、跨模块桥梁标记，以及关联的**英文文献与对应中国政策案例**（44 个案例已全部接入）。
- **文献关联**：节点是文献，连线按 **IDF 加权精准相似度**（`idfScore`）排序，默认只画共享 2 个以上的强关联，可切换显示弱关联。点开文献可查看独立的**研究与实证方法**（9 类，锚定手册 Vol.5 三大方法章）以及每条理论词的**原文依据（evidence）**。

颜色对应四个模块。词表本体定义在 `data/taxonomy.json`（104 个规范理论词 + 9 类方法词，锚定 *Handbook of Regional and Urban Economics* Vol.1–6 主干与演化经济地理 EEG 扩展支线）；当前 170 篇文献共使用 99 个理论概念，其中 **75 个（75.8%）直接对齐手册 Vol.1–6**，有全文条目的原文显性贴合率达 **94.2%**（体检脚本见 `scripts/audit_theory_keywords.py`）。接口为 `/api/theory-network`。

## 数据字段

文献（papers.json）

| 字段 | 说明 |
|---|---|
| n | 原始编号 |
| m | 模块 A/B/C/D |
| sub | 子类 |
| title / cn | 英文标题 / 中文标题 |
| authors / year / venue / type | 作者、年份、期刊、类型 |
| keywords | 理论关键词数组（与导读一致，用于展示） |
| rawKeywords | 原始题录关键词（保留用于检索） |
| archive | 所属届别年份 |
| path | 原始文件相对路径 |
| cat | 编目号 A-001 |
| url / linkKind | 原文链接；doi 或 search |
| body | 提取的全文文本，只用于检索与问答，接口不返回 |
| hasBody | 是否提取到文字层（不代表 PDF 是否存在） |

文献 PDF 由 `/api/papers/{cat}/pdf` 提供，详情页用浏览器原生阅读器内嵌，可选中文字、页内搜索与缩放。浏览器若设为「总是下载 PDF」，内嵌会空白，用「新窗口打开」兜底。

案例（cases.json）

| 字段 | 说明 |
|---|---|
| id | CASE-001 起 |
| m / sub | 模块 / 子类（按四模块重新归类） |
| source_topic | 原案例库的十大专题，保留以便回溯 |
| title | 标题 |
| author / student_id | 作者与学号（原文有则填） |
| page | 原文页码 |
| tags | 跨主题副标签 |
| paragraphs | 正文段落数组 |
| char_count | 正文字数 |

导读（daodu.json）

| 字段 | 说明 |
|---|---|
| id | D-001 起 |
| paperId | 关联的文献编目号；空字符串表示该文未收入文献库 |
| year | 学生所在届别 |
| student | 学生姓名（不含学号） |
| kind | 精读 / 泛读 / 导读 |
| title / titleEn | 文章标题（中英） |
| summary | 120–220 字摘要：问题、方法、结论 |
| keywords | 关键词数组 |
| prompts | 2–3 个阅读问题 |

## 归类原则

四模块是主分类，每个案例挂一个子类；`source_topic` 保留原专题，两个坐标并存。
案例库的十大专题与新框架不一一对应，映射结果见 `scripts/map_cases.py` 的 `MAPPING` 表，
改一行即改一个案例的归属。

各模块案例数：A 15、B 7、C 18、D 4。
C 与 A 偏多，是因为原案例库的财政与城市政策主题本就集中于此；B 只有 7 个，
原案例库对数字经济、遥测类主题覆盖很少，这一块目前全靠文献。

## 全栈应用：检索与带出处问答

`index.html` 只管离线浏览。需要按自然语言查资料、并让每条结论标出处时，用后端。

### 启动

```bash
cd backend
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt      # Windows；macOS/Linux 用 .venv/bin/pip
copy ..\.env.example ..\.env                       # 填入 DEEPSEEK_API_KEY
.venv\Scripts\python -m uvicorn app:app --reload
```

打开 <http://127.0.0.1:8000>。首次启动自动从 `data/*.json` 建 `backend/knowledge.db` 并载入检索索引，约一秒。

问答框最多 4000 字。把「导读提示词」页拼好的提示词连同文献题录一起粘进去，接口会自动进入导读模式：只用「标题：」那一行检索该文献，结合库内正文按五部分生成阅读卡片，并照常标注出处。

服务起来后可以跑验收脚本，用四个真实问题检查检索、引用和拒答：

```bash
.venv\Scripts\python smoke_test.py
```

改了 `data/*.json` 后跑 `python db.py --rebuild`，再重启服务。

### 接口

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/modules` | 四模块与各模块条目数 |
| GET | `/api/papers?m=&sub=&q=` | 文献筛选，`q` 匹配题录 |
| GET | `/api/cases?m=&sub=&q=` | 案例筛选，`q` 覆盖正文 |
| GET | `/api/daodu` | 文献导读卡片（摘要、关键词、阅读问题） |
| GET | `/api/literature` | 文献导读列表，含课程主题与理论关键词 |
| GET | `/api/literature/{cat}` | 单篇文献与完整导读 |
| GET | `/api/theory-network` | 理论关键词共现网络 |
| GET | `/api/papers/{cat}` | 单篇文献 |
| GET | `/api/cases/{id}` | 单条案例，含正文段落 |
| GET | `/api/recommend/{id}` | 相近条目 |
| POST | `/api/ask` | `{question}`，SSE 流式返回答案与来源 |

`/api/ask` 先推一条 `sources` 事件（结构化来源），再逐段推 `delta`，最后 `done`。前端据此渲染可点的来源编号。

### 检索怎么做

不引 SQLite FTS，也不引向量库。语料只有 44 篇案例正文加 170 条题录，启动时内存里建一张倒排索引就够，查询在毫秒级。

- 切词用拉丁词加汉字二元组，不依赖分词库。
- 打分按字段加权：标题 8、关键词 5、子类 3、题录信息 2.5、正文 1，再乘 IDF。
- 两道门槛挡掉凑数的来源：命中词加权覆盖率低于 0.25 的丢掉；得分低于最高分 25% 的丢掉。多词长句若最高分仍低于 40，直接判为库里没有。
- 送进模型的正文，第一条最多 3600 字，其余 1200 字。案例正文普遍三五千字，第一条给足，模型才能读到评估结论，不只看见开头。

推荐复用同一套打分：把目标条目的标题、关键词、子类，加上正文里跨文档出现的高频词拼成查询，再算相似度。

### 问答怎么防编造

模型只看见检索结果，看不见整个库。系统提示词要求逐条标注 `[n]` 来源编号、资料不足就直说、不得推测题录类文献的内容。来源列表由后端单独返回，模型写不出链接，也改不了出处。

### 部署

Cloudflare Pages 只能托管 `index.html` 这类静态页，跑不了 FastAPI。后端要一台常驻 Python 的机器。

**Render（仓库里已带 `render.yaml`）**

1. 代码推到 GitHub，仓库已有 `qingquentin/english-course-knowledge`。
2. Render 控制台 → New → Blueprint，选这个仓库；或 New → Web Service，**Root Directory 留空**（避免只监听 `backend/` 导致更新 `data/`、`papers_pdf/` 时跳过自动部署），Build Command 填 `pip install -r backend/requirements.txt`，Start Command 填 `uvicorn app:app --app-dir backend --host 0.0.0.0 --port $PORT`，Build Filters 的 Included Paths 填 `backend/**`、`data/**`、`papers_pdf/**`。
3. 环境变量加 `DEEPSEEK_API_KEY`，值填自己的 key。仓库里不放 key。
4. 健康检查路径 `/healthz`。

免费实例 15 分钟无请求会休眠，下次访问冷启动约 30 秒，主要耗在拉起进程。数据库不需要持久盘，每次启动从 `data/*.json` 重建，不到一秒。

**PDF 随仓库发布。** 170 篇被引用的 PDF 收在 `papers_pdf/{编目号}.pdf`，共 379MB，随部署一起上线，不需要对象存储。后端优先读这个目录，回退到课程资料目录（`PDF_BASE` 可指到别处）。前端用浏览器原生阅读器内嵌，不依赖 PDF.js。

课程原始资料目录（650MB，含学生作业与其他材料）仍未入库。需要重新提取全文时，`scripts/extract_papers.py` 会自动回退到 `papers_pdf/`。

若以后仓库太大不想再带 PDF，可改用对象存储：配 `PDF_BASE_URL` 与 `data/pdf_manifest.json`，`scripts/upload_pdfs_r2.py` 已备好，后端会把请求 307 跳转过去。

**版权提示**：这 170 篇包含部分付费期刊论文，仓库公开即公开分发。

**Docker（Hugging Face Spaces、Fly.io 等）**

```bash
docker build -t english-kb .
docker run -p 8000:8000 -e DEEPSEEK_API_KEY=sk-... english-kb
```

**公网防护**

`/api/ask` 按 IP 限流，默认每小时 30 次，用 `ASK_LIMIT_PER_HOUR` 调。前后端同源时不需要 CORS；把前端单独部署出去时，设置 `ALLOWED_ORIGINS=https://前端域名`。

### 能力边界

- **案例**有全文（约 15 万字），问答能读正文答内容。
- **文献**在页面上直接读 PDF 原文；后端另从 PDF 提取文字用于检索与问答，170 篇有本地 PDF，其中 169 篇有可用文字层（A-001 为 OCR 提取，可能有识别误差；A-044 为扫描件，仅封面页可检索）。
- 词面检索挡不住语义离题。问库外话题时，偶有词面重合的材料被送入模型，由提示词规则拒答。
- 限流计数存在进程内存里，重启清零，多实例也不共享。单实例的小站够用，要更严得上 Redis。

## 协作

多人协作的规则见 [CONTRIBUTING.md](CONTRIBUTING.md)，接口契约见 [docs/api.md](docs/api.md)，做过的取舍见 [docs/decisions.md](docs/decisions.md)。

三条硬规则：

- **前端只维护 `backend/static/`。** 根目录 `index.html` 是离线入口，由 `scripts/build.py` 生成，冻结，不手改。
- **`data/*.json` 只由一个人写。** 其余人只读。改完跑 `scripts/build.py`，后端重启自动重建数据库。
- **`main` 禁止直推。** 走 feature 分支加 PR，CI 绿、有人看过再合。分支保护在 GitHub 仓库 Settings → Branches 里开，所需检查选 `CI / test`。

提交前本地跑 `backend/test_offline.py`，不调模型、不花钱。CI 跑同一套，外加 Python 与 JS 语法检查。

案例作者的公开范围未定。脱敏脚本在 `scripts/anonymize_authors.py`，默认输出到 `data/cases.anon.json`，不覆盖原文件。用不用先问任课老师。

## 已知限制

- 案例正文来自 docx 提取，Word 浮动文本框、图片内文字、公式未提取。原文共 5.6MB，
  含 36 张图片和 10 处墨迹批注，页面里不呈现。
- 44 个案例中有 23 个能识别出作者，其余原文未署名。
- 数据已脱敏，学号不写入 `cases.json`，也不出现在页面与 git 历史中。
- 页面自包含，含全部案例正文约 569KB；新增资料后体积会继续增长。
- 170 篇 PDF（379MB）已随仓库发布，仓库因此变大，且含部分付费论文。课程原始资料 650MB 与本地手册 PDF 仍不入库。
- 从 PDF 提取的文字只用于检索与问答，公式、图表、页眉页码会混入，不在页面展示。
- 2026 届《前沿文献导学》70 篇已纳入（原 72 篇去重 2 篇）：70 篇均已有本地 PDF、全文与导读。`A-044` 为扫描件，仅封面页有文字层，导读按题录与公开摘要整理并标注 partial。
