# -*- coding: utf-8 -*-
"""从 data/*.json 重新生成 docs/theory-keywords.md（理论关键词清单）。

数据源：theory_keywords.json（每篇文献的理论词）、handbook_terms.json（45 个 Handbook 对齐词）、
papers.json（标题、年份、模块）。生成结果按当前数据全量重算，可复跑。

用法：python scripts/gen_theory_keywords_doc.py
"""
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = ROOT / "docs" / "theory-keywords.md"

MOD_ORDER = ["A", "B", "C", "D"]


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def fmt_mods(counter):
    """Counter({m: n}) -> 'A17 B5 C14 D2'，零值省略，按 A/B/C/D 顺序。"""
    parts = []
    for m in MOD_ORDER:
        n = counter.get(m, 0)
        if n:
            parts.append(f"{m}{n}")
    return " ".join(parts)


def main():
    papers = load("papers.json")
    tk = load("theory_keywords.json")
    hb_rows = load("handbook_terms.json")

    hb = {x["zh"]: x for x in hb_rows if isinstance(x, dict) and x.get("zh")}
    by_cat = {p["cat"]: p for p in papers}

    # 只统计仍存在于 papers.json 的关键词条目
    term_count = Counter()
    term_mods = {}
    for cat, terms in tk.items():
        p = by_cat.get(cat)
        if not p or not isinstance(terms, list):
            continue
        for t in terms:
            term_count[t] += 1
            term_mods.setdefault(t, Counter())[p["m"]] += 1

    n_papers = len(by_cat)
    n_terms = len(term_count)
    n_occ = sum(term_count.values())
    n_hb = sum(1 for t in term_count if t in hb)
    n_ext = n_terms - n_hb

    # 概念清单：频次降序，同频次按词名
    rows = []
    for t, freq in sorted(term_count.items(), key=lambda kv: (-kv[1], kv[0])):
        h = hb.get(t)
        en = h["en"] if h else "—"
        chapter = h["chapter"] if h else "—"
        rows.append((t, freq, fmt_mods(term_mods[t]), en, chapter))

    # 文献清单：按编目号
    lit_rows = []
    for p in papers:
        terms = tk.get(p["cat"], [])
        lit_rows.append((p["cat"], p.get("year"), p.get("cn") or p.get("title"),
                         "、".join(terms)))

    lines = []
    lines.append("# 理论关键词清单")
    lines.append("")
    lines.append(f"> 数据源：`data/theory_keywords.json`（{n_papers} 篇文献各 1–3 个词）、`data/handbook_terms.json`（{len(hb)} 词）。")
    lines.append("> 生成方式：`scripts/gen_theory_keywords.py` 从 AI 导读的理论基础与核心机制提炼，经人工审定；本清单由 `scripts/gen_theory_keywords_doc.py` 重算。")
    lines.append(f"> 统计：{n_papers} 篇文献、{n_terms} 个不同概念、{n_occ} 次出现；其中 {n_hb} 个对齐 Handbook of Regional and Urban Economics vol.6，{n_ext} 个为论文自身扩展概念。")
    lines.append("")
    lines.append("## 一、概念清单（按使用文献数降序）")
    lines.append("")
    lines.append("「—」表示该概念不在 Handbook 词表内，无官方英文与章节对照。")
    lines.append("")
    lines.append("| # | 概念 | 频次 | 模块分布 | Handbook 英文 | 章节 |")
    lines.append("|---|---|---|---|---|---|")
    for i, (t, freq, mods, en, chapter) in enumerate(rows, 1):
        lines.append(f"| {i} | {t} | {freq} | {mods} | {en} | {chapter} |")
    lines.append("")
    lines.append("## 二、文献清单（按编目号）")
    lines.append("")
    lines.append("| 编目 | 年份 | 标题 | 理论关键词 |")
    lines.append("|---|---|---|---|")
    for cat, year, title, terms in lit_rows:
        lines.append(f"| {cat} | {year} | {title} | {terms} |")
    lines.append("")
    lines.append("## 三、说明")
    lines.append("")
    lines.append("- 每篇文献默认 3 个词，覆盖理论框架、核心机制、福利或政策含义三个层次。")
    lines.append("- A-002「区域科学、学科互补」只有 2 个词，`b70612e` 人工改写后未补齐第 3 个。")
    lines.append("- A-051 / A-052 / A-053 是文献综述与方法论文献（Snyder、PRISMA、Donthu），没有经济学理论可提炼，暂标单一「研究方法」，作为方法条目区别于理论条目。")
    lines.append("- 关键词取自导读而非原文，导读若把理论基础写偏，关键词会跟着偏。")
    lines.append("- 共现边只表示同一篇文献同时使用两个词，不代表原文论证了两者的联系。")
    lines.append("")

    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"生成 {OUT}")
    print(f"  文献 {n_papers} 篇、概念 {n_terms} 个、出现 {n_occ} 次、Handbook 对齐 {n_hb}、扩展 {n_ext}")


if __name__ == "__main__":
    main()
