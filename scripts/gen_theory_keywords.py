# -*- coding: utf-8 -*-
"""为 100 篇文献导读生成 3 个经济学理论关键词。

数据来源：data/guides/{cat}.json 里的理论基础与核心机制。
输出：data/theory_keywords.json，形如 {"C-017": ["...", "...", "..."]}。
"""
import json
import os
import sys
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
GUIDES = ROOT / "data" / "guides"
OUT = ROOT / "data" / "theory_keywords.json"

BATCH = 20
MODEL = os.environ.get("DEEPSEEK_MODEL", "deepseek-chat")
BASE_URL = os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com").rstrip("/")

SYSTEM = """你是区域与城市经济学理论助手。为每篇文献提炼恰好 3 个中文经济学理论概念。

要求：
1. 必须是公认的经济学理论概念，例如：空间均衡、税收归宿、外部性、规模报酬递增、垄断竞争、搜寻匹配、公共品、产权、财政联邦主义、蒂布特模型、竞租理论、知识溢出、内生增长、创造性破坏、比较优势、要素价格均等化、集聚经济、路径依赖、制度变迁、公共选择、委托代理、信息不对称、环境外部性、庇古税、科斯定理、区域收敛、增长极、中心—外围、冰山成本、贸易成本、城市体系、齐普夫定律、劳动供给弹性、工资刚性。
2. 不要写研究方法（双重差分、断点回归、事件研究）、数据（卫星、夜间灯光）、政策名称（开发区、特区）或一般主题词（区域经济、城市发展）。
3. 三个词尽量互补：理论框架 / 核心机制 / 福利或政策含义。
4. 只输出一个 JSON 对象，键是文献编目号，值是长度恰为 3 的字符串数组，不要解释。"""


def brief(g, p):
    mech = (g.get("guide") or {}).get("mechanism") or {}
    theory = str(mech.get("theoretical_foundations") or "").strip()[:600]
    ms = mech.get("mechanisms") or []
    mech_txt = "；".join(str(x)[:160] for x in ms[:5])
    ov = ((g.get("guide") or {}).get("overview") or {})
    q = str(ov.get("research_question") or "").strip()[:300]
    kws = "、".join((g.get("classification") or {}).get("keywords") or [])
    return (
        f"{p['cat']} | {p['title']}" + (f"（{p['cn']}）" if p.get("cn") else "") + "\n"
        f"现有关键词：{kws}\n"
        f"核心问题：{q}\n"
        f"理论基础：{theory or '原文未说明'}\n"
        f"核心机制：{mech_txt or '原文未说明'}"
    )


def call(key, items):
    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": "\n\n".join(items)},
        ],
        "temperature": 0.2,
        "max_tokens": 2000,
        "response_format": {"type": "json_object"},
    }
    r = httpx.post(
        f"{BASE_URL}/chat/completions",
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        json=payload,
        timeout=120,
    )
    r.raise_for_status()
    content = r.json()["choices"][0]["message"]["content"]
    return json.loads(content)


def clean(terms):
    out = []
    for t in terms:
        t = str(t).strip().strip("，。；、 ")
        if t and t not in out:
            out.append(t)
    return out[:3]


def main():
    key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    if not key:
        raise SystemExit("没有 DEEPSEEK_API_KEY")
    papers = json.loads((ROOT / "data" / "papers.json").read_text(encoding="utf-8"))
    guides = {}
    for p in papers:
        f = GUIDES / f"{p['cat']}.json"
        if f.is_file():
            try:
                guides[p["cat"]] = json.loads(f.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                pass

    result = {}
    todo = [p for p in papers if p["cat"] in guides]
    for start in range(0, len(todo), BATCH):
        chunk = todo[start:start + BATCH]
        items = [brief(guides[p["cat"]], p) for p in chunk]
        data = call(key, items)
        missing = []
        for p in chunk:
            cat = p["cat"]
            terms = clean(data.get(cat) or [])
            if len(terms) == 3:
                result[cat] = terms
            else:
                missing.append(p)
        print(f"{start + len(chunk)}/{len(todo)} ok={len(result)} retry={len(missing)}", flush=True)
        if missing:
            time.sleep(1)
            data = call(key, [brief(guides[p["cat"]], p) for p in missing])
            for p in missing:
                terms = clean(data.get(p["cat"]) or [])
                if len(terms) == 3:
                    result[p["cat"]] = terms
                else:
                    print("FAIL", p["cat"], terms, file=sys.stderr)
        time.sleep(1)

    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"written {OUT} ({len(result)} papers)")


if __name__ == "__main__":
    main()
