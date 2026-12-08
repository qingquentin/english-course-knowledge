# -*- coding: utf-8 -*-
"""生成静态「文献导读」页面，供 Cloudflare Pages 直接托管。

输出：
  lit/index.html        导读列表（按模块分组、可搜索）
  lit/{cat}.html        单篇导读详情（含 PDF 内嵌）

数据来源：
  data/papers.json
  data/guides/{cat}.json
  data/theory_keywords.json
  data/paper_methods.json
  data/handbook_terms.json
  data/taxonomy.json
  data/modules.json
"""
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = ROOT / "lit"

PALETTE = {
    "paper": "#F7F4EC",
    "paper2": "#FDFBF6",
    "ink": "#1A222D",
    "muted": "#655E53",
    "line": "#DCD4C4",
    "line2": "#EAE3D5",
    "red": "#17406A",
}

CSS = """
:root{
  --paper:%(paper)s;--paper-2:%(paper2)s;--ink:%(ink)s;--muted:%(muted)s;
  --line:%(line)s;--line-2:%(line2)s;--red:%(red)s;
  --serif:"Songti SC","STSong","SimSun","Noto Serif CJK SC","Source Han Serif SC",Georgia,serif;
  --serif-en:"Palatino Linotype","Book Antiqua",Georgia,"Times New Roman",serif;
  --sans:"Microsoft YaHei","PingFang SC","Hiragino Sans GB","Noto Sans CJK SC",sans-serif;
  --mono:"Consolas","SFMono-Regular","Courier New",monospace;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--paper);color:var(--ink);font-family:var(--sans);font-size:14px;line-height:1.85;-webkit-font-smoothing:antialiased}
a{color:inherit;text-decoration:none}
::selection{background:var(--red);color:#fff}
.wrap{max-width:1180px;margin:0 auto;padding:0 28px}
.top{position:sticky;top:0;z-index:20;background:linear-gradient(100deg,#1F4C7A 0%,#17406A 56%,#0F2C4C 100%);border-bottom:1px solid rgba(255,255,255,.12);box-shadow:0 3px 16px rgba(15,44,76,.14)}
.top::after{content:"";display:block;height:2.5px;background:linear-gradient(90deg,#BF9B30 0%,#E5C562 42%,rgba(191,155,48,.18) 100%)}
.top .wrap{display:flex;align-items:center;justify-content:space-between;gap:18px;height:64px}
.top a{font-family:var(--mono);font-size:10px;letter-spacing:.12em;color:rgba(243,239,228,.78)}
.top a:hover{color:#fff}
.top .brand{display:flex;align-items:center;gap:10px;font-family:var(--serif);font-size:16px;color:#fff;letter-spacing:.04em}
.seal{width:28px;height:28px;display:grid;place-items:center;background:#BF9B30;color:#fff;font-family:var(--serif);font-size:14px}
.hero{padding:54px 0 30px;border-bottom:1px solid var(--line)}
.eyebrow{margin:0 0 14px;font-family:var(--mono);font-size:10px;letter-spacing:.22em;color:var(--red)}
.hero h1{margin:0;font-family:var(--serif);font-weight:500;font-size:clamp(34px,5vw,54px);line-height:1.12;letter-spacing:-.02em}
.hero p{margin:16px 0 0;max-width:760px;color:var(--muted);font-size:14px;line-height:2}
.tools{display:flex;align-items:center;gap:14px;flex-wrap:wrap;margin:26px 0 0}
.search{display:flex;align-items:center;gap:9px;flex:1;min-width:240px;max-width:520px;border-bottom:1px solid #BFB4A1;padding:6px 0}
.search input{width:100%;border:0;background:transparent;outline:0;font:inherit;font-size:13px;color:var(--ink)}
.search input::placeholder{color:#9B9181}
.count{font-family:var(--mono);font-size:10px;color:var(--muted);white-space:nowrap}
.chips{display:flex;gap:8px;flex-wrap:wrap;margin:18px 0 0}
.chip{border:1px solid var(--line);background:transparent;color:var(--muted);padding:5px 10px;border-radius:2px;font-family:var(--mono);font-size:9.5px;letter-spacing:.08em;cursor:pointer}
.chip.is-active{background:var(--red);border-color:var(--red);color:#fff}
.section{padding:34px 0 10px}
.mod-head{display:flex;align-items:baseline;justify-content:space-between;gap:16px;border-top:2px solid var(--mc,#9B3A2A);padding-top:18px;margin-top:26px}
.mod-head h2{margin:0;font-family:var(--serif);font-size:22px;font-weight:500}
.mod-head span{font-family:var(--mono);font-size:9px;color:var(--muted);letter-spacing:.1em}
.list{display:grid;grid-template-columns:1fr;gap:0}
.item{display:grid;grid-template-columns:72px minmax(0,1fr) 92px;gap:18px;padding:18px 8px 18px 0;border-bottom:1px solid var(--line-2);transition:background .2s,box-shadow .2s}
.item:hover{background:linear-gradient(90deg,color-mix(in srgb,var(--mc,#9B3A2A) 6%,transparent),transparent 70%);box-shadow:inset 2px 0 0 var(--mc,#9B3A2A)}
.item-no{font-family:var(--mono);font-size:10px;color:var(--mc,#9B3A2A);padding-top:3px}
.item h3{margin:0;font-family:var(--serif-en);font-size:16px;line-height:1.45;font-weight:500}
.item .cn{margin:5px 0 0;color:var(--muted);font-size:12.5px;line-height:1.7}
.item .meta{margin:7px 0 0;font-family:var(--mono);font-size:9.5px;color:#8A8171;line-height:1.7}
.item .kw{margin:6px 0 0;font-size:10.5px;color:#928876;line-height:1.7}
.item-tail{display:flex;flex-direction:column;align-items:flex-end;gap:6px;padding-top:2px}
.item-tail .go{font-family:var(--mono);font-size:9.5px;letter-spacing:.08em;color:var(--mc,#9B3A2A);border-bottom:1px solid color-mix(in srgb,var(--mc,#9B3A2A) 35%,transparent);padding-bottom:2px}
.item-tail .pdf{font-family:var(--mono);font-size:9px;color:var(--muted)}
.empty{padding:60px 10px;text-align:center;color:var(--muted);font-family:var(--mono);font-size:11px}
.note{background:var(--paper-2);border-left:2px solid var(--red);padding:12px 16px;margin:18px 0;color:var(--muted);font-size:12px;line-height:1.8}
/* detail */
.article{max-width:900px;margin:0 auto;padding:44px 28px 80px}
.cat{font-family:var(--mono);font-size:10px;letter-spacing:.12em;color:var(--red)}
.article h1{margin:10px 0 0;font-family:var(--serif-en);font-size:clamp(26px,3.6vw,40px);line-height:1.25;font-weight:500}
.article .cn-title{margin:10px 0 0;font-family:var(--serif);font-size:18px;color:var(--muted);line-height:1.6}
.meta{margin:18px 0 0;font-family:var(--mono);font-size:10px;color:#8A8171;line-height:1.9}
.meta b{color:var(--ink);font-weight:500}
.kwbar{display:flex;flex-wrap:wrap;gap:8px;margin:18px 0 0}
.kwchip{border:1px solid var(--line);padding:5px 9px;border-radius:2px;font-size:11px;color:var(--ink);background:var(--paper-2)}
.kwchip small{display:block;font-family:var(--mono);font-size:8.5px;color:var(--muted);letter-spacing:.03em;margin-top:1px}
.pdfbox{margin:30px 0 0;border:1px solid var(--line);background:var(--paper-2)}
.pdfbox .bar{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:10px 14px;border-bottom:1px solid var(--line-2);font-family:var(--mono);font-size:9.5px;color:var(--muted)}
.pdfbox iframe{display:block;width:100%;height:78vh;border:0;background:#fff}
.guide{margin:34px 0 0}
.part{display:grid;grid-template-columns:56px minmax(0,1fr);gap:22px;padding:28px 0;border-top:1px solid var(--line)}
.part-no{font-family:var(--serif-en);font-size:34px;line-height:1;color:var(--red);opacity:.35}
.part h2{margin:0 0 4px;font-family:var(--serif);font-size:23px;font-weight:500}
.field{margin:18px 0 0}
.field h3{margin:0 0 6px;font-family:var(--mono);font-size:9.5px;letter-spacing:.12em;color:var(--red);font-weight:500}
.field p{margin:0;font-size:13.5px;line-height:1.95;color:#2B3038}
.field ul{margin:0;padding-left:1.1em;font-size:13.5px;line-height:1.95;color:#2B3038}
.field li{margin:4px 0}
.tags{display:flex;flex-wrap:wrap;gap:7px;margin-top:8px}
.tag{border:1px solid var(--line);padding:3px 8px;border-radius:2px;font-size:10.5px;color:var(--muted)}
.foot{padding:34px 0 50px;border-top:1px solid var(--line);font-family:var(--mono);font-size:9px;color:var(--muted);letter-spacing:.08em}
@media(max-width:760px){
  .wrap{padding:0 18px}
  .item{grid-template-columns:54px minmax(0,1fr);gap:12px}
  .item-tail{grid-column:2;flex-direction:row;align-items:center}
  .article{padding:30px 18px 60px}
  .part{grid-template-columns:1fr;gap:6px}
  .part-no{font-size:24px}
  .pdfbox iframe{height:62vh}
}
"""


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def esc(value):
    return html.escape("" if value is None else str(value), quote=True)


def as_list(value):
    if isinstance(value, list):
        return [str(x).strip() for x in value if str(x).strip()]
    if value is None:
        return []
    text = str(value).strip()
    return [text] if text else []


def render_text(value):
    text = str(value or "").strip()
    if not text:
        return "<p class=\"muted\">原文未说明</p>"
    return "<p>" + esc(text) + "</p>"


def render_list(value):
    items = as_list(value)
    if not items:
        return "<p class=\"muted\">原文未说明</p>"
    return "<ul>" + "".join(f"<li>{esc(x)}</li>" for x in items) + "</ul>"


def field(label, value, kind="text"):
    body = render_list(value) if kind == "list" else render_text(value)
    return f'<div class="field"><h3>{esc(label)}</h3>{body}</div>'


def part(num, title, fields):
    body = "".join(fields)
    return f'''<section class="part"><div class="part-no">{num}</div><div><h2>{esc(title)}</h2>{body}</div></section>'''


def page(title, body, root=""):
    style = CSS
    for key, value in PALETTE.items():
        style = style.replace(f"%({key})s", value)
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{esc(title)}</title>
<style>{style}</style>
</head>
<body>
<header class="top"><div class="wrap">
  <a class="brand" href="{root}index.html"><span class="seal">英</span><span>区域与城市经济学知识库</span></a>
  <a href="{root}index.html">← 返回知识库</a>
</div></header>
{body}
</body>
</html>"""


def guide_fields(g):
    ov = g.get("overview") or {}
    me = g.get("mechanism") or {}
    mt = g.get("methods") or {}
    cr = g.get("critique") or {}
    return ov, me, mt, cr


def theory_chips(cat, theory, handbook, tax_by_zh):
    chips = []
    for term in theory.get(cat, []) or []:
        spec = handbook.get(term) or tax_by_zh.get(term) or {}
        en = spec.get("en") or ""
        src = spec.get("chapter") or spec.get("handbook_chapter") or spec.get("source") or ""
        small = " · ".join(x for x in [en, src] if x)
        chips.append(f'<span class="kwchip">{esc(term)}<small>{esc(small)}</small></span>')
    return "".join(chips)


def method_chips(cat, methods, tax):
    by_id = {m["id"]: m for m in tax.get("methods", [])}
    chips = []
    for mid in methods.get(cat, []) or []:
        spec = by_id.get(mid, {})
        label = spec.get("zh") or mid
        en = spec.get("en") or ""
        chips.append(f'<span class="tag">{esc(label)} · {esc(en)}</span>')
    return "".join(chips)


def build_index(mods, papers, guides, theory):
    modules = {m["id"]: m for m in mods}
    lead_count = sum(1 for p in papers if p["cat"] in guides)
    blocks = []
    for m in mods:
        items = []
        for p in papers:
            if p["m"] != m["id"] or p["cat"] not in guides:
                continue
            g = guides[p["cat"]]
            ov = (g.get("guide") or {}).get("overview") or {}
            summary = (ov.get("research_question") or ov.get("research_motivation") or "").strip()
            if len(summary) > 110:
                summary = summary[:110] + "…"
            kw = "、".join(theory.get(p["cat"], []) or [])
            search = " ".join([
                p["cat"], p.get("title") or "", p.get("cn") or "",
                p.get("authors") or "", kw, summary,
            ]).lower()
            items.append(f'''<a class="item" href="{esc(p['cat'])}.html" data-mod="{esc(m['id'])}" data-search="{esc(search)}" style="--mc:{esc(m['color'])}">
  <div class="item-no">{esc(p['cat'])}</div>
  <div>
    <h3>{esc(p.get('title'))}</h3>
    <p class="cn">{esc(p.get('cn'))}</p>
    <p class="meta">{esc(p.get('authors'))} · {esc(p.get('year'))} · {esc(p.get('venue'))}</p>
    <p class="kw">{esc(kw)}</p>
  </div>
  <div class="item-tail"><span class="go">导读 →</span><span class="pdf">{'PDF' if p.get('hasPdf') else '仅题录'}</span></div>
</a>''')
        if items:
            blocks.append(f'''<section class="section" id="m-{esc(m['id'])}">
  <div class="mod-head" style="--mc:{esc(m['color'])}"><h2>{esc(m['name'])}</h2><span>{len(items)} 篇 · {esc(m['en'])}</span></div>
  <div class="list">{''.join(items)}</div>
</section>''')

    body = f'''<main class="wrap">
  <section class="hero">
    <p class="eyebrow">READING GUIDES / 文献导读</p>
    <h1>文献导读</h1>
    <p>按模块浏览 {lead_count} 篇文献的研究问题、理论机制、数据方法与评述。每篇附原文 PDF，可直接在页面内阅读。</p>
    <div class="tools">
      <div class="search"><input id="q" type="search" placeholder="搜索标题、作者、理论关键词…" aria-label="搜索导读"></div>
      <span class="count" id="count">{lead_count} 篇导读</span>
    </div>
    <div class="chips" id="chips">
      <button class="chip is-active" data-mod="" type="button">全部</button>
      {''.join(f'<button class="chip" data-mod="{esc(m["id"])}" type="button">{esc(m["name"])}</button>' for m in mods)}
    </div>
  </section>
  {''.join(blocks)}
  <div class="empty" id="empty" hidden>没有匹配的导读</div>
  <footer class="foot">区域与城市经济学知识库 · 文献导读 · {lead_count} 篇</footer>
</main>
<script>
const q = document.getElementById('q');
const count = document.getElementById('count');
const empty = document.getElementById('empty');
const items = [...document.querySelectorAll('.item')];
let mod = '';
function apply() {{
  const s = q.value.trim().toLowerCase();
  let n = 0;
  items.forEach(el => {{
    const okMod = !mod || el.dataset.mod === mod;
    const okText = !s || (el.dataset.search || '').includes(s);
    const show = okMod && okText;
    el.style.display = show ? '' : 'none';
    if (show) n++;
  }});
  count.textContent = n + ' 篇导读';
  empty.hidden = n !== 0;
  document.querySelectorAll('.section').forEach(sec => {{
    const any = [...sec.querySelectorAll('.item')].some(el => el.style.display !== 'none');
    sec.style.display = any ? '' : 'none';
  }});
}}
q.addEventListener('input', apply);
document.querySelectorAll('#chips .chip').forEach(btn => {{
  btn.addEventListener('click', () => {{
    document.querySelectorAll('#chips .chip').forEach(b => b.classList.remove('is-active'));
    btn.classList.add('is-active');
    mod = btn.dataset.mod || '';
    apply();
  }});
}});
apply();
</script>'''
    return page("文献导读 · 区域与城市经济学知识库", body, root="../")


def build_detail(p, g, theory, methods, handbook, tax_by_zh, tax):
    cat = p["cat"]
    guide = g.get("guide") or {}
    ov, me, mt, cr = guide_fields(guide)
    gen = g.get("generation") or {}
    completeness = gen.get("completeness") or ""
    note = ""
    if completeness and completeness != "full":
        note = f'<div class="note">导读完整度：{esc(completeness)}。{esc(gen.get("note") or "部分章节原文缺失，未覆盖的内容以「原文未说明」标注。")}</div>'

    sec_overview = part("01", "研究概览", [
        field("研究动机", ov.get("research_motivation")),
        field("研究问题", ov.get("research_question")),
        field("研究假说", ov.get("hypotheses"), "list"),
        field("主要发现", ov.get("main_findings"), "list"),
        field("主要贡献", ov.get("contributions"), "list"),
    ])
    sec_mechanism = part("02", "理论机制", [
        field("理论基础", me.get("theoretical_foundations")),
        field("关键假设", me.get("key_assumptions"), "list"),
        field("作用机制", me.get("mechanisms"), "list"),
        field("变量关系", me.get("variable_relationships")),
        field("机制链条", me.get("flow"), "list"),
    ])
    sec_methods = part("03", "数据与方法", [
        field("论文类型", mt.get("paper_type")),
        field("数据来源", mt.get("data_sources")),
        field("样本期", mt.get("sample_period")),
        field("变量", mt.get("variables"), "list"),
        field("计量模型", mt.get("econometric_models")),
        field("识别策略", mt.get("identification_strategy")),
        field("内生性处理", mt.get("endogeneity_treatments")),
        field("稳健性检验", mt.get("robustness_checks")),
        field("关键图表", mt.get("key_tables_figures"), "list"),
    ])
    sec_critique = part("04", "评述与延伸", [
        field("理论贡献", cr.get("theoretical_contributions")),
        field("方法优点", cr.get("methodological_strengths")),
        field("局限", cr.get("limitations"), "list"),
        field("识别问题", cr.get("identification_problems")),
        field("替代解释", cr.get("alternative_explanations")),
        field("未决问题", cr.get("unresolved_questions"), "list"),
        field("后续选题", cr.get("follow_up_topics"), "list"),
    ])

    concepts = as_list(guide.get("key_concepts"))
    readings = as_list(guide.get("reading_recommendations"))
    concept_html = "".join(f'<span class="tag">{esc(x)}</span>' for x in concepts) or '<span class="tag">原文未说明</span>'
    reading_html = "<ul>" + "".join(f"<li>{esc(x)}</li>" for x in readings) + "</ul>" if readings else '<p class="muted">原文未说明</p>'

    pdf_src = f"../papers_pdf/{cat}.pdf"
    pdf_note = "PDF 原文" if p.get("hasPdf") else "PDF 暂缺"
    pdf_block = ""
    if p.get("hasPdf"):
        pdf_block = f'''<div class="pdfbox">
  <div class="bar"><span>PDF / 原文 · {esc(cat)}</span><a href="{pdf_src}" target="_blank" rel="noopener">新窗口打开 ↗</a></div>
  <iframe src="{pdf_src}#view=FitH" title="{esc(p.get('title'))} PDF" loading="lazy"></iframe>
</div>'''
    else:
        pdf_block = '<div class="note">这篇暂无可用 PDF，仅提供题录与导读。</div>'

    fields = "、".join(as_list((g.get("classification") or {}).get("fields")))
    body = f'''<main class="article">
  <p class="cat">{esc(cat)} · {esc(p.get('m'))} 模块 · {esc(p.get('sub'))}</p>
  <h1>{esc(p.get('title'))}</h1>
  <p class="cn-title">{esc(p.get('cn'))}</p>
  <p class="meta"><b>{esc(p.get('authors'))}</b> · {esc(p.get('year'))} · {esc(p.get('venue'))} · {esc(p.get('type'))}</p>
  {f'<p class="meta">研究领域：{esc(fields)}</p>' if fields else ''}
  <div class="kwbar">{theory_chips(cat, theory, handbook, tax_by_zh)}</div>
  {f'<div class="tags" style="margin-top:8px">{method_chips(cat, methods, tax)}</div>' if methods.get(cat) else ''}
  {note}
  {pdf_block}
  <div class="guide">
    {sec_overview}
    {sec_mechanism}
    {sec_methods}
    {sec_critique}
    <section class="part"><div class="part-no">05</div><div><h2>关键概念</h2><div class="tags">{concept_html}</div></div></section>
    <section class="part"><div class="part-no">06</div><div><h2>延伸阅读</h2>{reading_html}</div></section>
  </div>
  <footer class="foot"><a href="index.html">← 返回文献导读列表</a> · <a href="../index.html">返回知识库</a> · 生成时间 {esc((gen.get('generated_at') or '')[:10])}</footer>
</main>'''
    return page(f"{p.get('title')} · 文献导读", body, root="../")


def main():
    mods = load("modules.json")
    papers = load("papers.json")
    theory = load("theory_keywords.json")
    methods = load("paper_methods.json")
    handbook_rows = load("handbook_terms.json")
    handbook = {x["zh"]: x for x in handbook_rows if isinstance(x, dict) and x.get("zh")}
    tax = load("taxonomy.json")
    tax_by_zh = {x["zh"]: x for x in tax.get("terms", [])}

    pdf_dir = ROOT / "papers_pdf"
    for p in papers:
        p["hasPdf"] = (pdf_dir / f"{p['cat']}.pdf").is_file()

    guides = {}
    gdir = DATA / "guides"
    for f in sorted(gdir.glob("*.json")):
        try:
            g = json.loads(f.read_text(encoding="utf-8"))
        except Exception as e:
            print(f"跳过 {f.name}: {e}")
            continue
        cat = g.get("cat") or f.stem
        guides[cat] = g

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "index.html").write_text(build_index(mods, papers, guides, theory), encoding="utf-8")

    n = 0
    for p in papers:
        cat = p["cat"]
        if cat not in guides:
            continue
        (OUT / f"{cat}.html").write_text(
            build_detail(p, guides[cat], theory, methods, handbook, tax_by_zh, tax),
            encoding="utf-8",
        )
        n += 1

    # 指向主站的入口页也保留一份清单，便于从 lit/ 根路径进入
    print(f"已生成 lit/index.html 与 {n} 篇导读详情页")


if __name__ == "__main__":
    main()
