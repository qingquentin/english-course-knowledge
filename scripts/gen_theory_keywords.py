# -*- coding: utf-8 -*-
"""受控词表 + 原文依据锚定的理论关键词与方法标注脚本（v2）。

核心升级：
1. 锚定 data/taxonomy.json（Vol.1-6 手册主干 + EEG 扩展支线 + 独立实证方法词表）。
2. 双输入：原文摘要/引言（data/papers_fulltext.json）+ AI 导读（data/guides/*.json）。
3. 忠实度硬约束：1-3 个核心理论词不硬凑、不父子同标、每条必须附原文依据（evidence）与
   explicit/implicit 标记；同时独立输出 1-2 个实证/研究方法标签。
4. 支持 --sample 抽样对比、--all 全量断点续跑、--cases 标注 44 个政策案例、--apply 导出兼容产物。
"""
import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
TAX_PATH = ROOT / "data" / "taxonomy.json"
PAPERS_PATH = ROOT / "data" / "papers.json"
CASES_PATH = ROOT / "data" / "cases.json"
FT_PATH = ROOT / "data" / "papers_fulltext.json"
GUIDES_DIR = ROOT / "data" / "guides"

SAMPLE_OUT = ROOT / "data" / "theory_keywords_v2.sample.json"
FULL_OUT = ROOT / "data" / "theory_keywords_v2.json"
CASES_OUT = ROOT / "data" / "case_theory_keywords.json"
LEGACY_TK_OUT = ROOT / "data" / "theory_keywords.json"
METHODS_OUT = ROOT / "data" / "paper_methods.json"

BATCH = 5
MODEL = os.environ.get("DEEPSEEK_MODEL", "deepseek-chat")
BASE_URL = os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com").rstrip("/")


def load_api_key():
    key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    if key:
        return key
    env_file = ROOT / ".env"
    if env_file.is_file():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            s = line.strip()
            if s.startswith("DEEPSEEK_API_KEY="):
                val = s.split("=", 1)[1].strip().strip('"').strip("'")
                if val:
                    return val
    raise SystemExit("未找到 DEEPSEEK_API_KEY（请配置环境变量或根目录 .env）")


def build_system_prompt(tax, for_cases=False):
    domains = {d["id"]: d["zh"] for d in tax["domains"]}
    by_dom = {}
    for t in tax["terms"]:
        by_dom.setdefault(t["domain"], []).append(t)

    vocab_lines = []
    for dom_id, dom_zh in domains.items():
        items = []
        for t in by_dom.get(dom_id, []):
            par = f"（属「{t['parent']}」）" if t.get("parent") else ""
            items.append(f"{t['zh']}[{t['en']}]{par}")
        vocab_lines.append(f"- {dom_zh}：" + "、".join(items))

    method_lines = [f"- {m['id']}: {m['zh']}（{m['en']}）" for m in tax["methods"]]

    if not for_cases:
        return (
            "你是区域与城市经济学专业文献标引专家。请结合【原文摘录】与【导读信息】，为每篇文献提取：\n"
            "1. theories：1 至 3 个核心经济学理论概念（宁缺毋滥，原文只扎实支撑 1-2 个就只标 1-2 个，绝不硬凑）。\n"
            "2. methods：1 至 2 个研究/实证方法 ID（从下方方法词表选择）。\n\n"
            "【忠实度硬规则】\n"
            "- 必须严格从下方「受控理论词表」中选择中文规范名（不要自造近义词）。\n"
            "- 必须忠于原文：只在引言顺嘴提了一句的背景理论不算，必须是论文模型、核心假说或机制检验直接依赖的理论。\n"
            "- 颗粒度原则：若原文明确讲细分机制（如「劳动池共享」），直接标细词，不要在同一篇里同时标父词（如「集聚经济」）和子词。\n"
            "- 每条理论词必须附带：\n"
            "  * basis：\"explicit\"（原文明确点名该理论/模型/术语）或 \"implicit\"（原文未直呼其名，但核心机制实质对应此理论）。\n"
            "  * evidence：不超过 45 字的简短依据（优先引用原文摘要/引言里的关键英文短语或机制要点）；找不出依据就不许贴这个词。\n\n"
            "【受控理论词表】\n" + "\n".join(vocab_lines) + "\n\n"
            "【实证与研究方法词表】\n" + "\n".join(method_lines) + "\n\n"
            "【输出格式】只输出一个 JSON 对象，键为文献编目号，值形如：\n"
            '{"theories": [{"term": "劳动池共享", "basis": "explicit", "evidence": "原文讨论 thick labor markets 与企业工人匹配"}], "methods": ["did"]}'
        )
    else:
        return (
            "你是区域与城市经济学政策案例标引专家。请阅读每个中国区域/城市经济政策案例的摘要与正文，提取：\n"
            "1. theories：1 至 3 个最贴合该案例核心经济机制与政策逻辑的理论概念（宁缺毋滥，绝不硬凑）。\n"
            "2. 必须严格从下方「受控理论词表」中选择中文规范名，不在同篇同时标父词与子词。\n"
            "3. 每条理论词必须附带 basis（\"explicit\" 案例明确提及 / \"implicit\" 案例政策机制对应）与 evidence（≤45 字案例依据）。\n\n"
            "【受控理论词表】\n" + "\n".join(vocab_lines) + "\n\n"
            "【输出格式】只输出一个 JSON 对象，键为案例 ID（如 CASE-001），值形如：\n"
            '{"theories": [{"term": "财政外部性", "basis": "implicit", "evidence": "地方政府以税收减免争夺跨区投资并引发周边税基流失"}]}'
        )


def clean_excerpt(text, limit=2200):
    if not text:
        return ""
    s = re.sub(r"\s+", " ", str(text)).strip()
    return s[:limit]


def paper_brief(p, guide, fulltext):
    raw_kws = "、".join(p.get("rawKeywords") or [])
    excerpt = clean_excerpt(fulltext, 2200)
    parts = [
        f"=== {p['cat']} ({p.get('year') or ''}, {p.get('venue') or ''}) ===",
        f"标题：{p.get('title', '')}" + (f"（{p['cn']}）" if p.get("cn") else ""),
    ]
    if raw_kws:
        parts.append(f"原文关键词：{raw_kws}")
    if excerpt:
        parts.append(f"原文前段摘录：{excerpt}")
    if guide:
        g = guide.get("guide") or {}
        ov = g.get("overview") or {}
        mech = g.get("mechanism") or {}
        meth = g.get("methods") or {}
        q = str(ov.get("research_question") or "").strip()[:240]
        tf = str(mech.get("theoretical_foundations") or "").strip()[:450]
        ms = "；".join(str(x)[:130] for x in (mech.get("mechanisms") or [])[:4])
        id_s = str(meth.get("identification_strategy") or "").strip()[:240]
        em = str(meth.get("econometric_models") or "").strip()[:200]
        pt = str(meth.get("paper_type") or "").strip()[:80]
        if q:
            parts.append(f"导读·研究问题：{q}")
        if tf:
            parts.append(f"导读·理论基础：{tf}")
        if ms:
            parts.append(f"导读·核心机制：{ms}")
        if pt or id_s or em:
            parts.append(f"导读·方法：[{pt}] {id_s} {em}".strip())
    return "\n".join(parts)


def case_brief(c):
    paras = c.get("paragraphs") or []
    body = clean_excerpt(" ".join(paras), 2400)
    return (
        f"=== {c['id']}（模块 {c.get('m')}/{c.get('sub')}，原专题：{c.get('source_topic', '')}）===\n"
        f"标题：{c.get('title', '')}\n"
        f"案例正文摘录：{body}"
    )


def call_llm(key, system_prompt, items):
    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": "\n\n".join(items)},
        ],
        "temperature": 0.15,
        "max_tokens": 2800,
        "response_format": {"type": "json_object"},
    }
    r = httpx.post(
        f"{BASE_URL}/chat/completions",
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        json=payload,
        timeout=150,
    )
    r.raise_for_status()
    return json.loads(r.json()["choices"][0]["message"]["content"])


def sanitize_entry(raw, tax, for_cases=False):
    valid_terms = {t["zh"]: t for t in tax["terms"]}
    merge_map = tax["merge_map"]
    valid_methods = {m["id"] for m in tax["methods"]}

    if not isinstance(raw, dict):
        return None

    theories_in = raw.get("theories") or []
    cleaned = []
    seen = set()
    proposed = []
    for item in theories_in:
        if isinstance(item, str):
            term, basis, evidence = item.strip(), "implicit", ""
        elif isinstance(item, dict):
            term = str(item.get("term") or "").strip().strip("，。；、 ")
            basis = str(item.get("basis") or "implicit").strip().lower()
            if basis not in ("explicit", "implicit"):
                basis = "implicit"
            evidence = str(item.get("evidence") or "").strip()[:120]
        else:
            continue
        if not term:
            continue
        if term in merge_map:
            term = merge_map[term]
        if term not in valid_terms:
            proposed.append({"term": term, "basis": basis, "evidence": evidence})
            continue
        if term in seen:
            continue
        seen.add(term)
        cleaned.append({"term": term, "basis": basis, "evidence": evidence})

    # 自动去父子重叠：若同一篇既有父词又有子词，保留更精准的子词
    chosen_terms = {x["term"] for x in cleaned}
    parents_to_drop = set()
    for x in cleaned:
        par = valid_terms[x["term"]].get("parent")
        if par and par in chosen_terms:
            parents_to_drop.add(par)
    cleaned = [x for x in cleaned if x["term"] not in parents_to_drop][:3]

    out = {"theories": cleaned}
    if proposed:
        out["proposed"] = proposed
    if not for_cases:
        ms = []
        for m in (raw.get("methods") or []):
            m = str(m).strip()
            if m in valid_methods and m not in ms:
                ms.append(m)
        out["methods"] = ms[:2]
    return out if cleaned else None


def pick_sample_cats(n=10):
    """优先挑选涵盖 4 个模块且在体检中出现高风险/父子重叠/方法混入的代表性文献。"""
    preferred = [
        "A-002",  # 原含非理论词：区域科学、学科互补
        "A-006",  # 原含父子重叠：集聚经济 + 知识溢出 + 劳动池共享
        "A-018",  # 原含同义碎片：拥挤成本 + 集聚经济 + 知识溢出
        "A-021",  # 创新与失业空间错配
        "A-054",  # 2026 届前沿
        "B-005",  # 模块 B 代表
        "B-014",  # 机器学习/空间大数据
        "C-003",  # 模块 C 财政/区位政策
        "C-017",  # 模块 C 代表
        "D-001",  # 模块 D 住房/交通
    ]
    papers = {p["cat"] for p in json.loads(PAPERS_PATH.read_text(encoding="utf-8"))}
    out = [c for c in preferred if c in papers]
    return out[:n]


def run_batch_annotate(key, tax, todo_ids, brief_fn, out_path, for_cases=False, resume=False):
    sys_prompt = build_system_prompt(tax, for_cases=for_cases)
    result = {}
    if resume and out_path.is_file():
        result = json.loads(out_path.read_text(encoding="utf-8"))
        todo_ids = [cid for cid in todo_ids if cid not in result]
        print(f"Resuming: {len(result)} done, {len(todo_ids)} remaining", flush=True)

    for start in range(0, len(todo_ids), BATCH):
        chunk = todo_ids[start:start + BATCH]
        items = [brief_fn(cid) for cid in chunk]
        data = call_llm(key, sys_prompt, items)
        missing = []
        for cid in chunk:
            entry = sanitize_entry(data.get(cid), tax, for_cases=for_cases)
            if entry:
                result[cid] = entry
            else:
                missing.append(cid)
        print(f"Batch {start + len(chunk)}/{len(todo_ids)} ok={len(result)} retry={len(missing)}", flush=True)
        if missing:
            time.sleep(1)
            data2 = call_llm(key, sys_prompt, [brief_fn(cid) for cid in missing])
            for cid in missing:
                entry = sanitize_entry(data2.get(cid), tax, for_cases=for_cases)
                if entry:
                    result[cid] = entry
                else:
                    print(f"FAIL {cid}: {data2.get(cid)}", file=sys.stderr)
        out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        time.sleep(0.8)
    print(f"Saved {len(result)} items to {out_path}")
    return result


def apply_v2_to_legacy():
    v2 = json.loads(FULL_OUT.read_text(encoding="utf-8"))
    tk = {cat: [x["term"] for x in v2[cat]["theories"]] for cat in sorted(v2)}
    ms = {cat: v2[cat].get("methods") or [] for cat in sorted(v2)}
    LEGACY_TK_OUT.write_text(json.dumps(tk, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    METHODS_OUT.write_text(json.dumps(ms, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Applied v2 -> {LEGACY_TK_OUT} ({len(tk)} papers) and {METHODS_OUT}")


def main():
    parser = argparse.ArgumentParser(description="受控词表 + 原文依据锚定的理论关键词标注")
    parser.add_argument("--sample", type=int, default=0, help="抽样 N 篇试跑，输出到 theory_keywords_v2.sample.json")
    parser.add_argument("--cats", help="指定编目号列表，逗号分隔，输出到 theory_keywords_v2.sample.json")
    parser.add_argument("--all", action="store_true", help="全量重标 170 篇文献到 theory_keywords_v2.json")
    parser.add_argument("--cases", action="store_true", help="标注 44 个政策案例到 case_theory_keywords.json")
    parser.add_argument("--resume", action="store_true", help="断点续跑")
    parser.add_argument("--apply", action="store_true", help="将 theory_keywords_v2.json 导出为 theory_keywords.json 与 paper_methods.json")
    args = parser.parse_args()

    if args.apply:
        apply_v2_to_legacy()
        return

    tax = json.loads(TAX_PATH.read_text(encoding="utf-8"))
    key = load_api_key()

    if args.cases:
        cases = {c["id"]: c for c in json.loads(CASES_PATH.read_text(encoding="utf-8"))}
        run_batch_annotate(key, tax, sorted(cases), lambda cid: case_brief(cases[cid]), CASES_OUT, for_cases=True, resume=args.resume)
        return

    papers = {p["cat"]: p for p in json.loads(PAPERS_PATH.read_text(encoding="utf-8"))}
    ft_raw = json.loads(FT_PATH.read_text(encoding="utf-8"))
    fulltext = ft_raw if isinstance(ft_raw, dict) else {x["cat"]: x.get("body", "") for x in ft_raw}
    guides = {}
    for cat in papers:
        gf = GUIDES_DIR / f"{cat}.json"
        if gf.is_file():
            try:
                guides[cat] = json.loads(gf.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                pass

    def get_ft(cat):
        v = fulltext.get(cat, "")
        if isinstance(v, dict):
            return v.get("body") or v.get("text") or ""
        return str(v)

    if args.cats:
        todo = [c.strip() for c in args.cats.split(",") if c.strip() in papers]
        out = SAMPLE_OUT
    elif args.sample > 0:
        todo = pick_sample_cats(args.sample)
        out = SAMPLE_OUT
    elif args.all:
        todo = sorted(papers)
        out = FULL_OUT
    else:
        parser.print_help()
        return

    run_batch_annotate(
        key, tax, todo,
        lambda cid: paper_brief(papers[cid], guides.get(cid), get_ft(cid)),
        out, for_cases=False, resume=args.resume,
    )


if __name__ == "__main__":
    main()
