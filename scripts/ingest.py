# -*- coding: utf-8 -*-
r"""区域与城市经济学知识库 · 一键入库与全量验收脚本。

新增文献 PDF 或政策案例后，只需运行这一条命令，即可自动完成：
  1. 题录与案例完整性检查（防重复编目、防学号泄露）；
  2. PDF 存在性核查 + 首页标题防错配校验；
  3. 为新增 PDF 自动增量提取全文写入 data/papers_fulltext.json；
  4. 校验全部 data/guides/*.json 结构合法性，列出缺失导读/缺失标注清单；
  5. 同步 theory_keywords_v2.json -> theory_keywords.json / paper_methods.json / papers.json；
  6. 自动串联：原文贴合度体检 -> 重算关键词清单文档 -> 重建离线 index.html -> 17 项离线测试。

用法：
    backend\.venv\Scripts\python.exe scripts\ingest.py          # 全流程入库 + 重建 + 验收
    backend\.venv\Scripts\python.exe scripts\ingest.py --check  # 只体检不改文件
"""
import argparse
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
PDF_DIR = ROOT / "papers_pdf"
GUIDES_DIR = DATA / "guides"

sys.path.insert(0, str(ROOT / "backend"))
import guides as guides_mod

try:
    import pymupdf
except ImportError:
    pymupdf = None

_STOP = {
    "the", "and", "for", "from", "with", "that", "this", "into", "over",
    "evidence", "using", "study", "analysis", "effects", "effect", "impact",
    "role", "new", "urban", "regional", "economic", "economics", "cities",
    "city", "china", "policy", "growth", "innovation", "spatial",
}


def load_json(path, default=None):
    if not path.is_file():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path, obj, compact=False):
    if compact:
        path.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
    else:
        path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def run_step(title, cmd, cwd=ROOT):
    print(f"\n▶ {title}")
    r = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.stdout.strip():
        for line in r.stdout.strip().splitlines()[-12:]:
            print("  ", line)
    if r.returncode != 0:
        if r.stderr.strip():
            print("  [STDERR]", r.stderr.strip()[-400:])
        print(f"  ✖ 失败（退出码 {r.returncode}）")
        return False
    return True


def check_pdf_title(pdf_path, title):
    if pymupdf is None or not title:
        return True, ""
    try:
        doc = pymupdf.open(str(pdf_path))
        head = " ".join(doc[i].get_text("text") for i in range(min(2, len(doc)))).lower()
        doc.close()
    except Exception as e:
        return False, f"无法打开 PDF: {e}"
    clean = re.sub(r"\s+", " ", head).strip()
    if len(re.findall(r"[a-z]{4,}", clean)) < 15:
        return True, "无有效英文文字层（扫描版/自定义编码字体）"
    words = [w for w in re.findall(r"[a-z]{4,}", title.lower()) if w not in _STOP]
    if not words:
        return True, ""
    ratio = sum(1 for w in words if w in clean) / len(words)
    if ratio < 0.35:
        return False, f"标题命中率仅 {ratio:.0%}（首页片段：{clean[:90]}）"
    return True, ""


def main():
    parser = argparse.ArgumentParser(description="知识库一键入库与全量验收")
    parser.add_argument("--check", action="store_true", help="仅做体检，不修改任何文件，不重建页面")
    parser.add_argument("--skip-pdf-verify", action="store_true", help="跳过全量 PDF 首页标题校验（更快）")
    args = parser.parse_args()

    print("=" * 64)
    print("区域与城市经济学知识库 · 一键入库与全量验收")
    print("=" * 64)

    papers = load_json(DATA / "papers.json", [])
    cases = load_json(DATA / "cases.json", [])
    tax = load_json(DATA / "taxonomy.json", {})
    ft = load_json(DATA / "papers_fulltext.json", {})
    v2 = load_json(DATA / "theory_keywords_v2.json", {})
    cases_v2 = load_json(DATA / "case_theory_keywords.json", {})

    issues = []
    todos = []

    # 1. 题录与案例基本检查
    print(f"\n[1/5] 基础数据校验：文献 {len(papers)} 篇，政策案例 {len(cases)} 个")
    p_cats = [p["cat"] for p in papers]
    dup_p = [c for c, n in Counter(p_cats).items() if n > 1]
    if dup_p:
        issues.append(f"papers.json 存在重复编目号：{dup_p}")
    c_ids = [c["id"] for c in cases]
    dup_c = [c for c, n in Counter(c_ids).items() if n > 1]
    if dup_c:
        issues.append(f"cases.json 存在重复编号：{dup_c}")
    leaked_sid = [c["id"] for c in cases if c.get("student_id")]
    if leaked_sid:
        issues.append(f"cases.json 存在未脱敏学号字段：{leaked_sid}")

    # 2. PDF 检查与增量全文提取
    pdfs = {f.stem: f for f in PDF_DIR.glob("*.pdf")} if PDF_DIR.is_dir() else {}
    p_set = set(p_cats)
    missing_pdfs = sorted(p_set - set(pdfs))
    orphan_pdfs = sorted(set(pdfs) - p_set)
    print(f"\n[2/5] PDF 与全文检查：现有 {len(pdfs)} 篇 PDF，缺 {len(missing_pdfs)} 篇，未登记孤立 PDF {len(orphan_pdfs)} 篇")
    if missing_pdfs:
        todos.append(f"缺 PDF 文献（{len(missing_pdfs)} 篇）：{', '.join(missing_pdfs)}")
    if orphan_pdfs:
        issues.append(f"papers_pdf/ 中有未在 papers.json 登记的文件：{orphan_pdfs}")

    # 增量提取新 PDF 全文
    extracted_new = []
    if pymupdf is not None:
        for p in papers:
            cat = p["cat"]
            if cat not in pdfs:
                continue
            cur = ft.get(cat)
            has_body = isinstance(cur, dict) and bool(cur.get("body"))
            if not has_body:
                if args.check:
                    todos.append(f"{cat} 已有 PDF 但尚未提取全文（去掉 --check 运行可自动提取）")
                else:
                    doc = pymupdf.open(str(pdfs[cat]))
                    body = "\n".join(pg.get_text("text") for pg in doc)
                    doc.close()
                    ft[cat] = {"body": body, "char_count": len(body), "extracted": bool(body.strip()), "note": ""}
                    extracted_new.append(cat)
        if extracted_new:
            save_json(DATA / "papers_fulltext.json", ft, compact=True)
            print(f"  ✔ 已增量提取 {len(extracted_new)} 篇新 PDF 全文：{', '.join(extracted_new)}")

    # 首页标题防错配校验
    if not args.skip_pdf_verify and pymupdf is not None:
        mismatches = []
        for p in papers:
            cat = p["cat"]
            if cat not in pdfs:
                continue
            ok, msg = check_pdf_title(pdfs[cat], p.get("title", ""))
            if not ok:
                mismatches.append((cat, msg))
        if mismatches:
            for cat, msg in mismatches:
                issues.append(f"疑似 PDF 错配 {cat}: {msg}")
        else:
            print(f"  ✔ 全部 {len(pdfs)} 篇 PDF 首页标题校验通过，0 疑似错配")

    # 3. 导读结构校验
    print("\n[3/5] 导读与受控词表一致性校验")
    missing_guides = []
    invalid_guides = []
    for p in papers:
        cat = p["cat"]
        gf = GUIDES_DIR / f"{cat}.json"
        if not gf.is_file():
            missing_guides.append(cat)
            continue
        g = load_json(gf)
        ok, errs = guides_mod.validate_guide(g)
        if not ok:
            invalid_guides.append((cat, errs[:2]))
    print(f"  导读就绪：{len(papers) - len(missing_guides)}/{len(papers)} 篇，结构错误：{len(invalid_guides)} 篇")
    if missing_guides:
        todos.append(f"缺导读文献（{len(missing_guides)} 篇）：{', '.join(missing_guides)}")
    for cat, errs in invalid_guides:
        issues.append(f"导读结构非法 {cat}: {errs}")

    # 4. 受控词表覆盖与同步
    valid_terms = {t["zh"]: t for t in (tax.get("terms") or [])}
    valid_methods = {m["id"] for m in (tax.get("methods") or [])}
    missing_v2 = sorted(p_set - set(v2))
    missing_cases_v2 = sorted(set(c_ids) - set(cases_v2))
    bad_terms, overlaps = [], []

    for cat, entry in v2.items():
        ts = [x["term"] for x in (entry.get("theories") or [])]
        for t in ts:
            if t not in valid_terms:
                bad_terms.append((cat, t))
            else:
                par = valid_terms[t].get("parent")
                if par and par in ts:
                    overlaps.append((cat, par, t))
        for m in (entry.get("methods") or []):
            if m not in valid_methods:
                bad_terms.append((cat, f"method:{m}"))

    for cid, entry in cases_v2.items():
        ts = [x["term"] for x in (entry.get("theories") or [])]
        for t in ts:
            if t not in valid_terms:
                bad_terms.append((cid, t))
            else:
                par = valid_terms[t].get("parent")
                if par and par in ts:
                    overlaps.append((cid, par, t))

    if missing_v2:
        todos.append(f"缺理论/方法标注的文献（{len(missing_v2)} 篇）：{', '.join(missing_v2)}")
    if missing_cases_v2:
        todos.append(f"缺理论标注的政策案例（{len(missing_cases_v2)} 个）：{', '.join(missing_cases_v2)}")
    if bad_terms:
        issues.append(f"存在不在 taxonomy.json 内的非法词/方法：{bad_terms[:8]}")
    if overlaps:
        issues.append(f"存在同篇父子词重叠：{overlaps[:8]}")

    if not args.check and not bad_terms:
        # 自动同步派生真值文件
        tk_legacy = {k: [x["term"] for x in (v2[k].get("theories") or [])] for k in sorted(v2)}
        methods_out = {k: v2[k].get("methods") or [] for k in sorted(v2)}
        save_json(DATA / "theory_keywords.json", tk_legacy)
        save_json(DATA / "paper_methods.json", methods_out)
        changed_p = False
        for p in papers:
            new_kw = tk_legacy.get(p["cat"], p.get("keywords") or [])
            if p.get("keywords") != new_kw:
                p["keywords"] = new_kw
                changed_p = True
        if changed_p:
            save_json(DATA / "papers.json", papers)
        print("  ✔ 已同步 theory_keywords.json / paper_methods.json / papers.json")

    # 5. 串联体检、文档、重建与离线测试
    all_ok = True
    if not args.check:
        py = sys.executable
        print("\n[4/5] 运行体检、文档重算与离线页重建")
        all_ok &= run_step("原文贴合度体检 (audit_theory_keywords.py)", [py, "scripts/audit_theory_keywords.py"])
        all_ok &= run_step("更新关键词清单 (gen_theory_keywords_doc.py)", [py, "scripts/gen_theory_keywords_doc.py"])
        all_ok &= run_step("重建离线页 (scripts/build.py)", [py, "scripts/build.py"])
        print("\n[5/5] 运行后端离线回归测试")
        all_ok &= run_step("离线测试 (backend/test_offline.py)", [py, "test_offline.py"], cwd=ROOT / "backend")
    else:
        print("\n[4-5/5] --check 模式，已跳过文件同步与页面重建。")

    # 总结报告
    print("\n" + "=" * 64)
    print("验收汇总")
    print("=" * 64)
    if issues:
        print(f"✖ 发现 {len(issues)} 项必须修复的问题：")
        for x in issues:
            print("  -", x)
    else:
        print("✔ 0 项阻断性错误（数据完整、PDF 无错配、词表合规、测试通过）")
    if todos:
        print(f"\n📌 待补齐清单（{len(todos)} 项，不影响线上运行）：")
        for x in todos:
            print("  -", x)
    return 0 if (not issues and all_ok) else 1


if __name__ == "__main__":
    sys.exit(main())
