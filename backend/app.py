# -*- coding: utf-8 -*-
"""FastAPI 入口。

启动：uvicorn app:app --reload（在 backend 目录下）
首启自动从 data/*.json 建库并导入，同时建好内存检索索引。
"""
import json
import math
import os
import re
import time
from collections import defaultdict, deque
from functools import lru_cache
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import ai
import db
import guides
import retriever

ROOT = Path(__file__).resolve().parent.parent
STATIC = Path(__file__).resolve().parent / "static"


def _load_json_safe(rel_path, default):
    try:
        return json.loads((ROOT / rel_path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


THEORY_KEYWORDS = _load_json_safe("data/theory_keywords.json", {})
THEORY_KEYWORDS_V2 = _load_json_safe("data/theory_keywords_v2.json", {})
PAPER_METHODS = _load_json_safe("data/paper_methods.json", {})
CASE_THEORY_KEYWORDS = _load_json_safe("data/case_theory_keywords.json", {})
TAXONOMY = _load_json_safe("data/taxonomy.json", {})
TAXONOMY_TERMS = {
    t["zh"]: t for t in (TAXONOMY.get("terms") or [])
    if isinstance(t, dict) and isinstance(t.get("zh"), str)
}
METHODS_MAP = {
    m["id"]: m for m in (TAXONOMY.get("methods") or [])
    if isinstance(m, dict) and isinstance(m.get("id"), str)
}
HANDBOOK_TERMS = {
    x["zh"]: x for x in _load_json_safe("data/handbook_terms.json", [])
    if isinstance(x, dict) and isinstance(x.get("zh"), str)
}

# 原始 PDF 不在仓库里，优先读项目内的课程资料目录，其次读上一级同名目录。
# 部署到没有这些文件的机器时，详情页显示「没有可读的 PDF」，不影响题录浏览。
_REPO_PDFS = ROOT / "papers_pdf"          # 随仓库提交的 97 篇 PDF，线上用这个
_LOCAL_PDFS = ROOT / "2020-2025年专业文献及政策案例作业"
_LEGACY_PDFS = ROOT.parent / "2020-2025年专业文献及政策案例作业"
PDF_BASE = Path(os.environ.get("PDF_BASE") or
                (_LOCAL_PDFS if _LOCAL_PDFS.exists() else _LEGACY_PDFS))
_pdf_index: dict[str, int] = {}

# 配了 R2（或任意对象存储）的公开地址后，PDF 请求直接 307 到那里；
# 没配就读本地文件。清单由 scripts/upload_pdfs_r2.py 生成并入库。
PDF_BASE_URL = os.environ.get("PDF_BASE_URL", "").rstrip("/")
PDF_MANIFEST = ROOT / "data" / "pdf_manifest.json"
_remote_pdf: dict[str, dict] = {}

# 公网的 AI 接口按 IP 限流，防止 key 被刷。本地验收不受影响。
ASK_LIMIT = int(os.environ.get("ASK_LIMIT_PER_HOUR", "30"))
ASK_WINDOW = 3600
_hits = defaultdict(deque)


def _client_ip(request: Request) -> str:
    fwd = request.headers.get("x-forwarded-for", "")
    if fwd:
        return fwd.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _allow(ip: str) -> bool:
    now = time.time()
    q = _hits[ip]
    while q and now - q[0] > ASK_WINDOW:
        q.popleft()
    if len(q) >= ASK_LIMIT:
        return False
    q.append(now)
    if len(_hits) > 5000:  # 顺手清掉过期的 IP 记录
        for k in [k for k, v in _hits.items() if not v]:
            _hits.pop(k, None)
    return True


def _pdf_file(cat: str, rel: str) -> Path | None:
    """优先仓库内的 papers_pdf/{cat}.pdf，其次课程资料目录。"""
    repo = _REPO_PDFS / f"{cat}.pdf"
    if repo.is_file():
        return repo
    if rel:
        f = PDF_BASE / rel
        if f.is_file():
            return f
    return None


def _build_pdf_index():
    """启动时扫本地目录，并合并对象存储清单，得到哪些文献可读及其大小。"""
    _pdf_index.clear()
    _remote_pdf.clear()
    if PDF_MANIFEST.exists():
        try:
            _remote_pdf.update(json.loads(PDF_MANIFEST.read_text(encoding="utf-8")))
        except json.JSONDecodeError:
            print(f"清单解析失败：{PDF_MANIFEST}")

    for p in db.list_papers():
        f = _pdf_file(p["id"], p.get("path") or "")
        if f and f.is_file():
            _pdf_index[p["id"]] = f.stat().st_size
    for cat, info in _remote_pdf.items():
        _pdf_index.setdefault(cat, int(info.get("bytes") or 0))
    src = f"R2 {PDF_BASE_URL}" if PDF_BASE_URL else f"本地（{_REPO_PDFS.name} 优先）"
    print(f"可读 PDF {len(_pdf_index)} 篇（{src}）")


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.seed()
    _build_pdf_index()
    retriever.engine()
    yield


app = FastAPI(title="专业英语课程知识库", lifespan=lifespan)

# 前后端同源时不需要 CORS；只有把前端单独部署出去时，用 ALLOWED_ORIGINS 指定来源
_origins = [o.strip() for o in os.environ.get("ALLOWED_ORIGINS", "").split(",") if o.strip()]
if _origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=_origins,
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )


@app.middleware("http")
async def revalidate_static(request: Request, call_next):
    """前端脚本每次都要回源校验，避免浏览器拿旧版 app.js 继续跑旧逻辑。"""
    resp = await call_next(request)
    path = request.url.path
    if path == "/" or path.endswith((".html", ".js", ".css")):
        resp.headers["Cache-Control"] = "no-cache"
    return resp


@app.get("/healthz")
def health():
    return {"ok": True, "model": ai.MODEL, "aiConfigured": bool(os.environ.get("DEEPSEEK_API_KEY", "").strip())}


# ---------- 浏览 ----------

@app.get("/api/modules")
def modules():
    return db.list_modules()


@app.get("/api/taxonomy-meta")
def taxonomy_meta():
    """受控本体元数据：7 个手册学科域与 9 类实证/研究方法，供前端多维筛选。"""
    return {
        "domains": TAXONOMY.get("domains") or [],
        "methods": [{"id": m["id"], "zh": m["zh"], "en": m.get("en", "")}
                    for m in (TAXONOMY.get("methods") or [])],
    }


@app.get("/api/papers")
def papers(m: str | None = None, sub: str | None = None,
           q: str | None = Query(None, max_length=100)):
    items = db.list_papers(m=m, sub=sub, q=q)
    for it in items:
        cat = it["id"]
        it["hasPdf"] = cat in _pdf_index
        it["methods"] = PAPER_METHODS.get(cat, [])
        it["domains"] = sorted({
            (TAXONOMY_TERMS.get(t) or {}).get("domain")
            for t in (THEORY_KEYWORDS.get(cat) or [])
            if (TAXONOMY_TERMS.get(t) or {}).get("domain")
        })
    return items


@app.get("/api/cases")
def cases(m: str | None = None, sub: str | None = None,
          q: str | None = Query(None, max_length=100)):
    return db.list_cases(m=m, sub=sub, q=q)


@app.get("/api/daodu")
def daodu():
    """学生文献导读卡片：摘要、关键词、阅读问题。数据由 scripts/build.py 同源维护。"""
    path = ROOT / "data" / "daodu.json"
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


@app.get("/api/papers/{cat}")
def paper(cat: str):
    d = db.get_paper(cat)
    if not d:
        raise HTTPException(404, "文献不存在")
    d.pop("body", None)
    d["hasPdf"] = cat in _pdf_index
    d["pdfSize"] = _pdf_index.get(cat, 0)
    return d


@app.get("/api/papers/{cat}/pdf")
def paper_pdf(cat: str):
    rel = db.get_paper_path(cat)
    if rel is None:
        raise HTTPException(404, "文献不存在")
    info = _remote_pdf.get(cat)
    if PDF_BASE_URL and info and info.get("key"):
        return RedirectResponse(f"{PDF_BASE_URL}/{info['key']}", status_code=307)
    f = _pdf_file(cat, rel)
    if f is None:
        raise HTTPException(404, "PDF 不可用：原文件缺失")
    return FileResponse(f, media_type="application/pdf", headers={
        "Content-Disposition": f'inline; filename="{cat}.pdf"',
        "Cache-Control": "private, max-age=3600",
    })


@app.get("/api/cases/{cid}")
def case(cid: str):
    d = db.get_case(cid)
    if not d:
        raise HTTPException(404, "案例不存在")
    return d


@app.get("/api/recommend/{item_id}")
def recommend(item_id: str, k: int = Query(5, ge=1, le=10)):
    if not (db.get_paper(item_id) or db.get_case(item_id)):
        raise HTTPException(404, "条目不存在")
    return retriever.recommend(item_id, k=k)


@app.get("/api/stats")
def stats():
    mods = db.list_modules()
    daodu_path = ROOT / "data" / "daodu.json"
    daodu_n = len(json.loads(daodu_path.read_text(encoding="utf-8"))) if daodu_path.exists() else 0
    return {
        "modules": len(mods),
        "papers": sum(m["paperCount"] for m in mods),
        "cases": sum(m["caseCount"] for m in mods),
        "daodu": daodu_n,
        "aiConfigured": bool(os.environ.get("DEEPSEEK_API_KEY", "").strip()),
        "model": ai.MODEL,
    }


# ---------- 文献导读 ----------

@app.get("/api/literature")
def literature():
    """发现页列表：合并 papers.json 书目与导读概览，筛选排序由前端做。"""
    gs = guides.list_guides()
    out = []
    for p in db.list_papers():
        g = gs.get(p["id"])
        out.append({
            "id": p["id"], "title": p["title"], "cn": p.get("cn"),
            "authors": p.get("authors"), "year": p.get("year"),
            "venue": p.get("venue"), "type": p.get("type"),
            "keywords": p.get("keywords") or [], "rawKeywords": p.get("rawKeywords") or [],
            "sub": p.get("sub"),
            "m": p.get("m"), "hasPdf": p["id"] in _pdf_index,
            "hasGuide": bool(g), "overview": guides.guide_overview(g),
            "fields": guides.guide_fields(g),
            "theoryKeywords": THEORY_KEYWORDS.get(p["id"], []),
            "methods": PAPER_METHODS.get(p["id"], []),
            "reviewStatus": ((g.get("review") or {}).get("status") if g else None),
            "completeness": ((g.get("generation") or {}).get("completeness") if g else None),
        })
    return out


@app.get("/api/literature/{cat}")
def literature_detail(cat: str):
    """单篇详情：书目 + 导读（没有导读时 guide 为 null）。"""
    d = db.get_paper(cat)
    if not d:
        raise HTTPException(404, "文献不存在")
    d.pop("body", None)
    d["hasPdf"] = cat in _pdf_index
    d["pdfSize"] = _pdf_index.get(cat, 0)
    d["guide"] = guides.get_guide(cat)
    return d


@app.get("/api/literature/{cat}/guide")
def literature_guide(cat: str):
    if not db.get_paper(cat):
        raise HTTPException(404, "文献不存在")
    g = guides.get_guide(cat)
    if not g:
        raise HTTPException(404, "该文献暂无导读")
    return g


@app.get("/api/theory-network")
@lru_cache(maxsize=1)
def theory_network():
    """理论关键词共现网络：融合 Handbook Vol.1-6 本体、44 个政策案例、IDF/Jaccard 权重与实证方法。"""
    papers = {p["id"]: p for p in db.list_papers()}
    cases = {c["id"]: c for c in db.list_cases()}
    nodes = {}
    links = {}
    n_papers = max(len(THEORY_KEYWORDS), 1)

    for cat, terms in THEORY_KEYWORDS.items():
        p = papers.get(cat)
        if not p or not isinstance(terms, list):
            continue
        m = p["m"]
        for t in terms:
            n = nodes.setdefault(t, {
                "id": t, "term": t, "count": 0, "modules": {}, "papers": [], "cases": [],
            })
            n["count"] += 1
            n["modules"][m] = n["modules"].get(m, 0) + 1
            n["papers"].append(cat)
        for i in range(len(terms)):
            for j in range(i + 1, len(terms)):
                a, b = sorted((terms[i], terms[j]))
                e = links.setdefault((a, b), {
                    "source": a, "target": b, "weight": 0, "papers": [],
                })
                e["weight"] += 1
                e["papers"].append(cat)

    # 接入 44 个政策案例的理论关键词
    case_meta = {}
    for cid, entry in sorted(CASE_THEORY_KEYWORDS.items()):
        c = cases.get(cid)
        if not c or not isinstance(entry, dict):
            continue
        theories = [x["term"] for x in (entry.get("theories") or []) if isinstance(x, dict) and x.get("term")]
        if not theories:
            continue
        case_meta[cid] = {
            "id": cid, "title": c["title"], "m": c["m"], "sub": c.get("sub"),
            "source_topic": c.get("source_topic"), "theories": theories,
        }
        for t in theories:
            if t in nodes:
                nodes[t]["cases"].append(cid)

    # 统计下位子词映射
    children_map = defaultdict(list)
    for t in nodes:
        par = (TAXONOMY_TERMS.get(t) or {}).get("parent")
        if par:
            children_map[par].append(t)

    # 节点元数据补全（英文名、手册卷章、一句话定义、父子层级、跨模块熵）
    idf = {}
    node_list = []
    for n in nodes.values():
        t = n["term"]
        idf[t] = math.log((n_papers + 1) / (n["count"] + 1)) + 1.0
        n["module"] = max(n["modules"], key=n["modules"].get)
        # 跨模块归一化分布熵（0..1，越高说明越是跨模块桥梁概念）
        tot = sum(n["modules"].values()) or 1
        ent = -sum((v / tot) * math.log(v / tot) for v in n["modules"].values() if v > 0)
        n["entropy"] = round(ent / math.log(4), 3) if len(n["modules"]) > 1 else 0.0

        spec = TAXONOMY_TERMS.get(t) or {}
        h = HANDBOOK_TERMS.get(t) or {}
        n["en"] = spec.get("en") or h.get("en") or ""
        n["handbook"] = spec.get("handbook_chapter") or h.get("chapter") or ""
        n["source"] = spec.get("source") or h.get("source") or ""
        n["definition"] = spec.get("definition") or h.get("definition") or ""
        n["parent"] = spec.get("parent")
        n["children"] = sorted(children_map.get(t, []))
        node_list.append(n)

    # 概念共现边加 Jaccard 与 PMI 归一化强度
    link_list = []
    for e in links.values():
        ca = nodes[e["source"]]["count"]
        cb = nodes[e["target"]]["count"]
        w = e["weight"]
        e["jaccard"] = round(w / max(ca + cb - w, 1), 3)
        e["pmi"] = round(math.log2((w * n_papers) / max(ca * cb, 1)), 2)
        link_list.append(e)

    paper_meta = {
        cat: {"title": p["title"], "cn": p.get("cn"), "year": p.get("year"), "sub": p.get("sub")}
        for cat, p in papers.items() if cat in THEORY_KEYWORDS
    }

    # 文献—文献：共享理论关键词个数 + IDF 加权相似度
    paper_list = []
    for cat in sorted(THEORY_KEYWORDS):
        p = papers.get(cat)
        terms = THEORY_KEYWORDS.get(cat)
        if not p or not isinstance(terms, list):
            continue
        v2_entry = THEORY_KEYWORDS_V2.get(cat) or {}
        ev_map = {
            x["term"]: {"basis": x.get("basis", ""), "evidence": x.get("evidence", "")}
            for x in (v2_entry.get("theories") or []) if isinstance(x, dict) and x.get("term")
        }
        paper_list.append({
            "id": cat, "title": p["title"], "cn": p.get("cn"),
            "year": p.get("year"), "sub": p.get("sub"), "m": p["m"],
            "theories": terms,
            "methods": PAPER_METHODS.get(cat) or [],
            "evidence": ev_map,
        })
    paper_links = []
    for i in range(len(paper_list)):
        a = paper_list[i]
        for j in range(i + 1, len(paper_list)):
            b = paper_list[j]
            shared = sorted(set(a["theories"]) & set(b["theories"]))
            if shared:
                idf_score = round(sum(idf.get(t, 1.0) for t in shared), 2)
                paper_links.append({
                    "source": a["id"], "target": b["id"],
                    "weight": len(shared), "idfScore": idf_score, "shared": shared,
                })

    return {
        "nodes": node_list,
        "links": link_list,
        "papers": paper_list,
        "paperLinks": paper_links,
        "paperMeta": paper_meta,
        "caseMeta": case_meta,
        "methodsMap": {k: v.get("zh", k) for k, v in METHODS_MAP.items()},
        "stats": {
            "papers": len(paper_list), "terms": len(node_list),
            "links": len(link_list), "paperLinks": len(paper_links),
            "cases": len(case_meta),
        },
    }


# ---------- 问答 ----------

class Ask(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    k: int = Field(6, ge=1, le=10)


TITLE_LINE = re.compile(r"^\s*标题\s*[:：]\s*(.+)$", re.M)


def _is_card_request(question: str) -> bool:
    """判断用户是否把「导读 prompt」整段粘了进来。"""
    return "【研究问题】" in question and "【阅读问题】" in question


@app.post("/api/ask")
async def ask(body: Ask, request: Request):
    if not _allow(_client_ip(request)):
        raise HTTPException(429, f"提问过于频繁，每小时最多 {ASK_LIMIT} 次，请稍后再试。")
    question = body.question.strip()
    card = _is_card_request(question)
    # 导读模式下问题里混着整段提示词，只用「标题：」那一行去检索，避免套话稀释查询
    match = TITLE_LINE.search(question) if card else None
    query = match.group(1).strip() if match and match.group(1).strip() else question
    sources = retriever.search(query, k=min(body.k, 3) if card else body.k,
                               limit=9000 if card else None)
    if card and sources:
        rich = retriever.card_excerpt(sources[0]["id"])
        if rich:
            sources[0]["excerpt"] = rich

    def sse(event, data):
        return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"

    public = [{k: v for k, v in s.items() if k != "excerpt"} for s in sources]

    async def gen():
        yield sse("sources", {"sources": public})
        if not sources:
            yield sse("done", {"answer": "库中没有找到与这个问题相关的材料。可以换一个说法，或先浏览模块找找相近主题。", "empty": True})
            return
        async for event, data in ai.stream_answer(question, sources, mode="card" if card else "qa"):
            yield sse(event, data)

    return StreamingResponse(gen(), media_type="text/event-stream", headers={
        "Cache-Control": "no-cache",
        "X-Accel-Buffering": "no",
    })


# ---------- 前端 ----------

@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


app.mount("/", StaticFiles(directory=STATIC, html=True), name="static")
