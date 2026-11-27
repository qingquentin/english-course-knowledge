# 接口契约

前后端以这份文件为准。改请求或返回结构，先改这里，再改代码，再通知对方。

所有路径以 `/api` 开头，返回 JSON，编码 UTF-8。出错时返回 `{"detail": "..."}`，HTTP 状态码表意。

## 浏览

### `GET /api/modules`

四个模块及条目数。

```json
[{"id":"A","name":"科技城市理论与方法","en":"...","color":"#2F5597",
  "descr":"...","subs":["城市与区域经济理论","..."],
  "paperCount":35,"caseCount":15}]
```

### `GET /api/papers?m=&sub=&q=`

参数都可选。`m` 为模块 ID，`sub` 为子类全称，`q` 在题录字段上做子串匹配（SQL LIKE，不是问答用的打分检索）。

返回文献数组，字段见 README「数据字段」。

### `GET /api/cases?m=&sub=&q=`

同上。`q` 覆盖案例正文。列表不含正文段落。

### `GET /api/daodu`

学生文献导读卡片，仅供后台备查，网页不展示。每项含 `id`（D-001 起）、
`paperId`（关联文献编目号）、`year`、`student`、`kind`（精读/泛读/导读）、`title`、
`titleEn`、`summary`、`keywords`、`prompts`。

### `GET /api/papers/{cat}`

单篇文献，`cat` 形如 `A-001`。不存在返回 404。
返回题录，不含正文文本；另带 `hasPdf`（服务器上是否有 PDF）与 `pdfSize`（字节）。

### `GET /api/papers/{cat}/pdf`

返回 PDF 原文，可直接嵌进 iframe 由浏览器阅读器渲染。

- 配了 `PDF_BASE_URL`（对象存储公开地址）且清单里有该条目时，返回 307 跳转到对象地址。
- 否则读本地文件，`Content-Type: application/pdf`，`Content-Disposition: inline`。
- 两处都没有时返回 404。

### `GET /api/cases/{id}`

单条案例，含 `paragraphs` 全文段落。不存在返回 404。

### `GET /api/recommend/{id}`

按条目推荐相近条目，`id` 可以是文献编目号或案例编号。

```json
[{"id":"CASE-010","kind":"case","title":"...","sub":"集聚、创新与知识溢出","module":"A","score":305.2}]
```

## 问答

### `POST /api/ask`

请求：

```json
{"question": "宽带中国战略的实施效果如何？", "k": 6}
```

`question` 1—4000 字，`k` 默认 6、范围 1—10。按 IP 限流，默认每小时 30 次，超出返回 429。

如果 `question` 里包含「导读 prompt」的格式标记（`【研究问题】` 和 `【阅读问题】`），接口进入导读模式：只用「标题：」那一行检索，命中该文献正文后按五部分格式生成阅读卡片，来源编号仍对应检索结果。

响应是 SSE（`text/event-stream`），事件顺序固定：

```
event: sources
data: {"sources":[{"id":"CASE-012","kind":"case","title":"...","module":"A","sub":"...","snippet":"..."}]}

event: delta
data: {"text":"库内材料显示，……"}

event: done
data: {}
```

- `sources` 只发一次，含 `excerpt` 之外的公开字段，用于渲染来源卡片。
- `delta` 可多次，拼接即完整答案，正文中的 `[n]` 对应来源序号。
- `done` 若无来源，会带 `{"answer": "库中没有……", "empty": true}`。
- 出错发 `event: error`，`data` 为 `{"message": "..."}`，之后结束。

## 文献导读

### `GET /api/literature`

100 篇文献的书目与导读概览。`fields` 为导读生成的研究领域标签，`sub` 为课程主题，`theoryKeywords` 为该篇的 3 个理论关键词（来自 `data/theory_keywords.json`）。

### `GET /api/literature/{cat}`

单篇详情：书目 + 完整导读。没有导读时 `guide` 为 `null`。

### `GET /api/theory-network`

知识网络数据，同时供「理论概念」和「文献关联」两种视图使用。

- `nodes` / `links`：理论概念共现。`count` 为使用该概念的文献数，`modules` 为模块分布，`module` 为占比最高的模块；连线的 `weight` 为同一篇文献中共同出现的次数。与手册对齐的概念额外带 `en`（英文原名）和 `handbook`（章节名），对照表在 `data/handbook_terms.json`。
- `papers` / `paperLinks`：文献关联。每篇含 `theories` 数组；`paperLinks` 的 `weight` 为两篇文献共享的理论数，`shared` 为具体共享的理论。
- `paperMeta`：编目号到标题、年份、课程主题的映射。

## 其他

### `GET /api/stats`

```json
{"modules":4,"papers":100,"cases":44,"aiConfigured":true,"model":"deepseek-chat"}
```

前端据此判断是否禁用问答入口。

### `GET /healthz`

部署健康检查，返回 `{"ok":true,...}`。
