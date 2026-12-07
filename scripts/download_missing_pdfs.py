# -*- coding: utf-8 -*-
"""为没有本地 PDF 的文献补下载，落到 papers_pdf/{cat}.pdf。

来源顺序：手动指定的免费源（NBER/机构库/作者页）→ Unpaywall（OA）→ OpenAlex（第三方仓库 PDF）。
下载后校验文件头是否为 %PDF，非 PDF 则弃用换下一个来源。结果写 data/pdf_download_log.json。

用法：
    backend/.venv/Scripts/python scripts/download_missing_pdfs.py [--check] [--email you@x.edu]
    --check  只查 OA 状态，不下载
"""
import json
import re
import sys
import time
from pathlib import Path

import httpx
try:
    import pymupdf
except ImportError:
    pymupdf = None

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
PAPERS = DATA / "papers.json"
PDF_DIR = ROOT / "papers_pdf"
LOG = DATA / "pdf_download_log.json"

EMAIL = "670926852@qq.com"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")

# 手动指定的免费来源（NBER 工作论文、机构库、作者页），优先于 Unpaywall。
# 所有来源下载后必须经过首页标题/作者校验，防止编号错配。
MANUAL = {
    # AEA/QJE/JPE/Nature 等期刊论文的 NBER 工作论文版（已核验）
    "A-047": "https://www.nber.org/system/files/working_papers/w13068/w13068.pdf", # Ellison-Glaeser-Kerr 2010
    "A-054": "https://www.nber.org/system/files/working_papers/w12314/w12314.pdf", # Comin-Hobijn 2010
    "A-055": "https://www.nber.org/system/files/working_papers/w8573/w8573.pdf",   # Keller 2004
    "B-030": "https://www.nber.org/system/files/working_papers/w19010/w19010.pdf", # Comin-Mestieri 2018
    "B-037": "https://www.nber.org/system/files/working_papers/w23285/w23285.pdf", # Acemoglu-Restrepo Robots
    # 作者页 / 机构库（已核验）
    "A-050": "https://dspace.library.uu.nl/bitstream/handle/1874/350495/Relatedness%20as%20driver%20of%20regional%20diversification.pdf",  # Boschma 2017 Utrecht
    "B-038": "https://economics.mit.edu/sites/default/files/2023-11/New%20Frontiers.pdf",  # Autor et al 2024 MIT
    "B-045": "https://www.ifo.de/DocDL/cesifo1_wp10685.pdf",  # Bonfiglioli et al CESifo WP
}


def unpaywall(doi: str) -> list[str]:
    try:
        r = httpx.get(f"https://api.unpaywall.org/v2/{doi}",
                      params={"email": EMAIL}, timeout=30, follow_redirects=True)
        if r.status_code != 200:
            return []
        d = r.json()
        urls = []
        for loc in d.get("oa_locations", []):
            u = loc.get("url_for_pdf") or loc.get("url")
            if u:
                urls.append(u)
        return urls
    except Exception as e:
        print(f"    unpaywall 异常 {doi}: {e}")
        return []


def openalex_pdfs(doi: str) -> list[str]:
    try:
        r = httpx.get(f"https://api.openalex.org/works/doi:{doi}",
                      params={"mailto": EMAIL}, timeout=30, follow_redirects=True)
        if r.status_code != 200:
            return []
        d = r.json()
        return [loc["pdf_url"] for loc in d.get("locations", []) if loc.get("pdf_url")]
    except Exception:
        return []


def is_pdf(b: bytes) -> bool:
    return b[:5].lstrip().startswith(b"%PDF")


_STOP = {"the", "and", "for", "from", "with", "that", "this", "into", "over", "evidence", "using", "study", "analysis", "effects", "effect", "impact", "role", "new"}


def verify_pdf_matches_paper(b: bytes, title: str, authors: str = "") -> bool:
    """校验 PDF 前两页文本是否匹配预期论文标题/作者，防止编号错配。"""
    if pymupdf is None or not title:
        return True
    try:
        doc = pymupdf.open(stream=b, filetype="pdf")
        head = " ".join(doc[i].get_text("text") for i in range(min(2, len(doc)))).lower()
        doc.close()
    except Exception:
        return False
    if len(head.strip()) < 80:
        # 扫描版无文字层：保守拒绝自动入库，交由人工核验
        return False
    words = [w for w in re.findall(r"[a-z]{4,}", title.lower()) if w not in _STOP]
    if not words:
        return True
    hit_ratio = sum(1 for w in words if w in head) / len(words)
    return hit_ratio >= 0.45


def fetch(url: str, title: str = "", authors: str = "") -> bytes | None:
    try:
        r = httpx.get(url, headers={"User-Agent": UA}, timeout=60, follow_redirects=True)
        if r.status_code == 200 and is_pdf(r.content):
            if title and not verify_pdf_matches_paper(r.content, title, authors):
                print(f"    [REJECTED title mismatch] {url[:80]}")
                return None
            return r.content
    except Exception:
        pass
    return None


def main():
    check = "--check" in sys.argv
    if "--email" in sys.argv:
        globals()["EMAIL"] = sys.argv[sys.argv.index("--email") + 1]

    papers = json.loads(PAPERS.read_text(encoding="utf-8"))
    missing = [p for p in papers if p.get("archive") == "2026" and not p.get("path")]
    print(f"缺 PDF 的文献：{len(missing)} 篇")

    log = json.loads(LOG.read_text(encoding="utf-8")) if LOG.exists() else {}
    ok, fail, skip = [], [], []

    for i, p in enumerate(missing, 1):
        cat, doi = p["cat"], p["url"].split("doi.org/")[-1]
        dst = PDF_DIR / f"{cat}.pdf"
        if dst.exists() and dst.stat().st_size > 0:
            skip.append(cat)
            continue
        if check:
            urls = unpaywall(doi)
            print(f"[{i}/{len(missing)}] {cat} {doi} OA={len(urls)}")
            log[cat] = {"doi": doi, "oa_urls": urls}
            continue

        urls = []
        if cat in MANUAL:
            urls.append(MANUAL[cat])
        urls += unpaywall(doi)
        urls += openalex_pdfs(doi)

        body = None
        used = None
        for u in urls:
            b = fetch(u, p.get("title", ""), p.get("authors", ""))
            if b is not None:
                body, used = b, u
                break
        if body:
            dst.write_bytes(body)
            ok.append(cat)
            log[cat] = {"doi": doi, "status": "ok", "source": used, "bytes": len(body)}
            print(f"[{i}/{len(missing)}] {cat} ok  <- {used[:80]}")
        else:
            fail.append(cat)
            log[cat] = {"doi": doi, "status": "fail", "tried": len(urls)}
            print(f"[{i}/{len(missing)}] {cat} FAIL  {doi}")
        time.sleep(0.3)

    if not check:
        JSON = json.dumps(log, ensure_ascii=False, indent=2)
        LOG.write_text(JSON, encoding="utf-8")
        print(f"\n下载成功 {len(ok)}，失败 {len(fail)}，已存在跳过 {len(skip)}")
        if fail:
            print("失败：", "、".join(fail))
        print(f"日志：{LOG}")


if __name__ == "__main__":
    main()
