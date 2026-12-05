# -*- coding: utf-8 -*-
"""第二轮：从落地页解析直链 PDF，并补上已知的免费版本（NBER/PEEG/机构库）。"""
import json
import re
import sys
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
PAPERS = json.loads((ROOT / "data" / "papers.json").read_text(encoding="utf-8"))
PDF_DIR = ROOT / "papers_pdf"
LOG = ROOT / "data" / "pdf_download_log.json"

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")

# 已知免费版（大纲已注明）
KNOWN = {
    "A-055": ["https://www.nber.org/system/files/working_papers/w9604/w9604.pdf"],
    "C-036": ["http://econ.geo.uu.nl/peeg/peeg2603.pdf"],
}

# 有 OA 落地页的，给候选落地页 / 直链
LANDING = {
    "A-038": ["https://api.figshare.com/v2/articles/26124239"],
    "A-050": ["https://dspace.library.uu.nl/handle/1874/362111"],
    "A-051": ["https://hdl.handle.net/11250/2733371",
              "https://www.sciencedirect.com/science/article/pii/S0148296319304564/pdf"],
    "A-056": ["https://academic.oup.com/joeg/advance-article-pdf/doi/10.1093/jeg/lbae026/58777131/lbae026.pdf"],
    "B-034": ["https://papers.ssrn.com/sol3/papers.cfm?abstract_id=1422431"],
    "B-036": ["https://hdl.handle.net/2434/524526"],
    "B-039": ["https://research.tilburguniversity.edu/files/110472065/rest_a_01284.pdf",
              "https://dspace.library.uu.nl/handle/1874/470700"],
    "B-040": ["https://escholarship.org/uc/item/44n3g1r7",
              "https://escholarship.org/uc/item/87v618dd"],
}


def is_pdf(b: bytes) -> bool:
    return b[:5].lstrip().startswith(b"%PDF")


def fetch(url: str, timeout=60) -> bytes | None:
    try:
        r = httpx.get(url, headers={"User-Agent": UA}, timeout=timeout, follow_redirects=True)
        if r.status_code == 200 and is_pdf(r.content):
            return r.content
    except Exception:
        pass
    return None


def find_pdf_links(html: str, base: str) -> list[str]:
    links = re.findall(r'href="([^"]+)"', html)
    out = []
    for l in links:
        ll = l.lower()
        if ".pdf" in ll or "/bitstream" in ll or "ndownloader" in ll or "/download" in ll:
            if l.startswith("http"):
                out.append(l)
            elif l.startswith("/"):
                out.append(httpx.URL(base).join(l).__str__())
    return out


def try_landing(url: str) -> bytes | None:
    # figshare API：直接返回 JSON，取 download_url
    if "figshare.com" in url and "/v2/articles/" in url:
        try:
            j = httpx.get(url, headers={"User-Agent": UA}, timeout=30).json()
            for f in j.get("files", []):
                b = fetch(f.get("download_url", ""))
                if b:
                    return b
        except Exception:
            pass
        return None
    # 先当直链试
    b = fetch(url)
    if b:
        return b
    # 落地页：抓 HTML 找 PDF 链接
    try:
        r = httpx.get(url, headers={"User-Agent": UA}, timeout=40, follow_redirects=True)
        if r.status_code != 200:
            return None
        for link in find_pdf_links(r.text, str(r.url)):
            b = fetch(link)
            if b:
                print(f"      抽到直链 {link[:90]}")
                return b
    except Exception:
        pass
    return None


def main():
    log = json.loads(LOG.read_text(encoding="utf-8")) if LOG.exists() else {}
    targets = {**{k: v for k, v in KNOWN.items()}, **{k: v for k, v in LANDING.items()}}
    ok, fail = [], []
    for cat, urls in targets.items():
        dst = PDF_DIR / f"{cat}.pdf"
        if dst.exists() and dst.stat().st_size > 0:
            continue
        body = None
        for u in urls:
            body = try_landing(u)
            if body:
                break
        if body:
            dst.write_bytes(body)
            ok.append(cat)
            log.setdefault(cat, {}).update({"status": "ok", "bytes": len(body)})
            print(f"{cat} ok  {len(body)//1024}KB")
        else:
            fail.append(cat)
            print(f"{cat} FAIL")
        time.sleep(0.3)
    if ok:
        LOG.write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n第二轮成功 {len(ok)}，失败 {len(fail)}")
    if fail:
        print("仍失败：", "、".join(fail))


if __name__ == "__main__":
    main()
