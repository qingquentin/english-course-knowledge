# -*- coding: utf-8 -*-
"""本地原文贴合度体检脚本（不调模型、不花额度）。

对照 data/taxonomy.json、data/theory_keywords.json 与 data/papers_fulltext.json，
输出诊断报告 docs/keyword-audit-report.md，识别：
1. 需归并的同义碎片词与应剥离的非理论/方法词；
2. 同一篇文献中「父词 + 子词」重复占名额的情况；
3. 原文（标题 + 原文关键词 + 全文）中完全未出现对应英文表达的高风险标注（疑似过度泛化或隐性映射）。
"""
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TAX = json.loads((ROOT / "data" / "taxonomy.json").read_text(encoding="utf-8"))
TK = json.loads((ROOT / "data" / "theory_keywords.json").read_text(encoding="utf-8"))
PAPERS = {p["cat"]: p for p in json.loads((ROOT / "data" / "papers.json").read_text(encoding="utf-8"))}
FT_RAW = json.loads((ROOT / "data" / "papers_fulltext.json").read_text(encoding="utf-8"))
FULLTEXT = FT_RAW if isinstance(FT_RAW, dict) else {x["cat"]: x.get("body", "") for x in FT_RAW}
OUT = ROOT / "docs" / "keyword-audit-report.md"


def _match_count(text_lower, patterns):
    total = 0
    matched = []
    for pat in patterns:
        p = pat.lower().strip()
        if not p:
            continue
        # 短缩写加词边界避免误匹配
        if len(p) <= 4 and p.isalpha():
            c = len(re.findall(r"\b" + re.escape(p) + r"\b", text_lower))
        else:
            c = text_lower.count(p)
        if c > 0:
            total += c
            matched.append((p, c))
    return total, matched


def main():
    term_by_zh = {t["zh"]: t for t in TAX["terms"]}
    merge_map = TAX["merge_map"]
    method_map = TAX["method_migrate_map"]

    total_annotations = 0
    explicit_title_kw = 0
    explicit_body = 0
    unverified_with_ft = []
    no_ft_annotations = 0
    merge_hits = []
    method_hits = []
    parent_child_overlaps = []
    unverified_by_term = Counter()

    for cat in sorted(TK):
        terms = TK[cat]
        p = PAPERS.get(cat, {})
        title_kw = " ".join([
            str(p.get("title") or ""),
            " ".join(p.get("rawKeywords") or []),
        ]).lower()
        body_raw = FULLTEXT.get(cat, "")
        if isinstance(body_raw, dict):
            body_raw = body_raw.get("body") or body_raw.get("text") or ""
        body_lower = str(body_raw).lower()
        has_ft = len(body_lower) > 500

        # 映射后检查父子重叠
        canonical_in_paper = []
        for t in terms:
            total_annotations += 1
            if t in merge_map:
                merge_hits.append((cat, t, merge_map[t]))
                canon = merge_map[t]
            elif t in method_map:
                method_hits.append((cat, t, method_map[t]))
                continue
            else:
                canon = t
            canonical_in_paper.append(canon)

            spec = term_by_zh.get(canon)
            if not spec:
                continue
            pats = list(dict.fromkeys([spec["en"]] + spec.get("aliases_en", [])))
            c_tk, m_tk = _match_count(title_kw, pats)
            if c_tk > 0:
                explicit_title_kw += 1
            elif has_ft:
                c_bd, m_bd = _match_count(body_lower, pats)
                if c_bd > 0:
                    explicit_body += 1
                else:
                    unverified_with_ft.append((cat, p.get("year"), t, spec["en"], p.get("title", "")))
                    unverified_by_term[t] += 1
            else:
                no_ft_annotations += 1

        # 检查同一篇内父子词重叠
        cset = set(canonical_in_paper)
        for c in canonical_in_paper:
            par = (term_by_zh.get(c) or {}).get("parent")
            if par and par in cset:
                parent_child_overlaps.append((cat, par, c, p.get("title", "")))

    checked_with_ft = explicit_title_kw + explicit_body + len(unverified_with_ft)
    explicit_rate = (explicit_title_kw + explicit_body) / checked_with_ft if checked_with_ft else 0.0

    lines = [
        "# 文献理论关键词「原文贴合度与规范性」体检报告",
        "",
        "> 自动生成脚本：`scripts/audit_theory_keywords.py`（纯本地校验，无 API 调用）。",
        "> 体检对象：`data/theory_keywords.json`（170 篇文献）对照 `data/taxonomy.json` 与 `data/papers_fulltext.json`。",
        "",
        "## 一、核心体检指标",
        "",
        "| 指标 | 数值 | 说明 |",
        "|---|---:|---|",
        f"| 总标注条数 | {total_annotations} | 170 篇文献的理论词总出现次数 |",
        f"| 需归并的同义碎片标注 | {len(merge_hits)} | 命中 `merge_map`，可直接合并到规范词 |",
        f"| 应剥离的非理论/方法标注 | {len(method_hits)} | 命中 `method_migrate_map`，建议移入独立方法字段 |",
        f"| 同篇「父词 + 子词」重复占名额 | {len(parent_child_overlaps)} | 如同时标了「集聚经济」和「知识溢出/劳动池共享」 |",
        f"| 原文标题/关键词显性命中 | {explicit_title_kw} | 英文术语或其词根直接出现在标题或 `rawKeywords` |",
        f"| 原文正文显性命中 | {explicit_body} | 标题未现，但英文术语或其词根在全文出现 |",
        f"| **有全文但 0 命中（高风险待复核）** | **{len(unverified_with_ft)}** | 全文未找到对应英文表达（可能是隐性机制，也可能是过度拔高） |",
        f"| 无全文无法核验 | {no_ft_annotations} | 4 篇缺 PDF 文献中标题未命中的标注 |",
        f"| **有全文条目的原文显性贴合率** | **{explicit_rate:.1%}** | ({explicit_title_kw}+{explicit_body}) / {checked_with_ft} |",
        "",
        "## 二、需归并的同义碎片词（可直接清洗）",
        "",
        "| 编目 | 原词 | 建议归并到 |",
        "|---|---|---|",
    ]
    for cat, old, new in merge_hits:
        lines.append(f"| {cat} | {old} | {new} |")

    lines += [
        "",
        "## 三、应剥离到「实证方法/体裁」的标注",
        "",
        "| 编目 | 原词 | 建议方法分组 |",
        "|---|---|---|",
    ]
    for cat, old, mid in method_hits:
        lines.append(f"| {cat} | {old} | `{mid}` |")

    lines += [
        "",
        f"## 四、同篇「父词 + 子词」重复占名额（共 {len(parent_child_overlaps)} 处）",
        "",
        "如果采用「只标细词、前端自动关联父类」，这些文献可以腾出名额给更贴合原文的其他理论机制（或精简为 1–2 词不硬凑）：",
        "",
        "| 编目 | 父词 | 子词 | 文献标题 |",
        "|---|---|---|---|",
    ]
    for cat, par, ch, title in parent_child_overlaps[:40]:
        lines.append(f"| {cat} | {par} | {ch} | {title[:65]} |")
    if len(parent_child_overlaps) > 40:
        lines.append(f"| ... | 其余 {len(parent_child_overlaps) - 40} 处略 | | |")

    lines += [
        "",
        f"## 五、高风险待复核清单：原文全文 0 命中（共 {len(unverified_with_ft)} 条）",
        "",
        "最容易出现 0 命中的高频概念 Top 15：",
        "",
        "| 概念 | 0 命中次数 |",
        "|---|---:|",
    ]
    for term, cnt in unverified_by_term.most_common(15):
        lines.append(f"| {term} | {cnt} |")

    lines += [
        "",
        "具体条目清单（建议在第 3 步重标时重点核查是否属于「过度拔高」或「硬凑第 3 词」）：",
        "",
        "| 编目 | 年份 | 当前标注词 | 标准英文 | 文献标题 |",
        "|---|---|---|---|---|",
    ]
    for cat, yr, term, en, title in unverified_with_ft:
        lines.append(f"| {cat} | {yr} | {term} | {en} | {title[:70]} |")

    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Written {OUT}")
    print(f"  explicit_title_kw={explicit_title_kw}, explicit_body={explicit_body}, unverified_with_ft={len(unverified_with_ft)}, explicit_rate={explicit_rate:.1%}")
    print(f"  merge_hits={len(merge_hits)}, method_hits={len(method_hits)}, parent_child_overlaps={len(parent_child_overlaps)}")
    print(f"  top unverified terms: {unverified_by_term.most_common(8)}")


if __name__ == "__main__":
    main()
