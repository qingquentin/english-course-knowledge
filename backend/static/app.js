/* 专业英语课程知识库 · 前端 */
const API = '/api';

const S = {
  modules: [],
  stats: null,
  taxonomy: { domains: [], methods: [] },
  methodsMap: {},
  tab: 'papers',
  mod: '',
  q: '',
  domain: '',
  method: '',
  era: '',
  subs: {},          // module -> 选中的子类
  askBusy: false,
  lastQuestion: '',
};

const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => (
  { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]
));

async function api(path, opts) {
  const res = await fetch(API + path, opts);
  if (!res.ok) {
    const txt = await res.text().catch(() => '');
    throw new Error(`${res.status} ${txt.slice(0, 160)}`);
  }
  return res.json();
}

const modOf = id => S.modules.find(m => m.id === id) || { name: id, color: '#8A8171' };
const kindLabel = k => (k === 'paper' ? '文献' : '案例');

const L = { items: [], q: '', field: '', method: '', year: '', sort: 'cat' };
const LS = {
  status: cat => localStorage.getItem('lit:status:' + cat) || 'unread',
  setStatus: (cat, s) => localStorage.setItem('lit:status:' + cat, s),
  bookmarks: () => { try { return JSON.parse(localStorage.getItem('lit:bookmarks') || '[]'); } catch { return []; } },
  toggleBookmark: cat => {
    const b = LS.bookmarks();
    const on = !b.includes(cat);
    localStorage.setItem('lit:bookmarks', JSON.stringify(on ? [...b, cat] : b.filter(x => x !== cat)));
    return on;
  },
  note: cat => localStorage.getItem('lit:note:' + cat) || '',
  setNote: (cat, t) => localStorage.setItem('lit:note:' + cat, t),
};

const fmtSize = n => !n ? ''
  : n >= 1048576 ? (n / 1048576).toFixed(1) + ' MB'
  : Math.max(1, Math.round(n / 1024)) + ' KB';

// 外部链接只显示短标签，完整地址放 title，避免长 URL 撑破元信息栏
const extLink = it => !it.url ? '无链接'
  : `<a href="${esc(it.url)}" target="_blank" rel="noopener" title="${esc(it.url)}">${it.linkKind === 'doi' ? 'DOI ↗' : '检索 ↗'}</a>`;

/* ---------------- 初始化 ---------------- */

async function init() {
  try {
    const [mods, stats, taxMeta] = await Promise.all([
      api('/modules'),
      api('/stats'),
      api('/taxonomy-meta').catch(() => ({ domains: [], methods: [] })),
    ]);
    S.modules = mods;
    S.stats = stats;
    S.taxonomy = taxMeta || { domains: [], methods: [] };
    S.methodsMap = Object.fromEntries((S.taxonomy.methods || []).map(m => [m.id, m.zh]));
    renderRail();
    renderFacts();
    renderFacets();
  } catch (e) {
    $('#list').innerHTML = `<div class="answer-err">后端未启动或数据未导入：${esc(e.message)}</div>`;
    return;
  }
  bindTop();
  bindGlobal();
  route();
}

function renderFacets() {
  const domSel = $('#f-domain');
  const metSel = $('#f-method');
  if (domSel && S.taxonomy.domains) {
    domSel.innerHTML = '<option value="">全部理论主题</option>' +
      S.taxonomy.domains.map(d => `<option value="${esc(d.id)}">${esc(d.zh)}</option>`).join('');
  }
  if (metSel && S.taxonomy.methods) {
    metSel.innerHTML = '<option value="">全部研究与实证方法</option>' +
      S.taxonomy.methods.map(m => `<option value="${esc(m.id)}">${esc(m.zh)}</option>`).join('');
  }
  const eraSel = $('#f-era');
  const resetBtn = $('#f-reset');
  const syncFacetUI = () => {
    domSel && domSel.classList.toggle('is-on', !!S.domain);
    metSel && metSel.classList.toggle('is-on', !!S.method);
    eraSel && eraSel.classList.toggle('is-on', !!S.era);
    if (resetBtn) resetBtn.hidden = !(S.domain || S.method || S.era);
  };
  domSel && domSel.addEventListener('change', () => { S.domain = domSel.value; syncFacetUI(); renderHome(); });
  metSel && metSel.addEventListener('change', () => { S.method = metSel.value; syncFacetUI(); renderHome(); });
  eraSel && eraSel.addEventListener('change', () => { S.era = eraSel.value; syncFacetUI(); renderHome(); });
  resetBtn && resetBtn.addEventListener('click', () => {
    S.domain = ''; S.method = ''; S.era = '';
    if (domSel) domSel.value = '';
    if (metSel) metSel.value = '';
    if (eraSel) eraSel.value = '';
    syncFacetUI();
    renderHome();
  });
}

function renderRail() {
  const isCases = S.tab === 'cases';
  const nav = $('#nav-modules');
  const total = S.modules.reduce((a, m) => a + (isCases ? m.caseCount : m.paperCount), 0);
  nav.innerHTML =
    `<a href="#/" data-mod="" class="${!S.mod ? 'is-active' : ''}" style="--c:#B9AF9C">
       <i></i><span>全部材料</span><em>${total}</em></a>` +
    S.modules.map(m => `
      <a href="#/m/${m.id}" data-mod="${m.id}" class="${S.mod === m.id ? 'is-active' : ''}" style="--c:${m.color}">
        <i></i><span>${esc(m.name)}</span><em>${isCases ? m.caseCount : m.paperCount}</em>
      </a>`).join('');

  $('#n-papers').textContent = S.stats ? S.stats.papers : '';
  $('#n-cases').textContent = S.stats ? S.stats.cases : '';
  $('#foot-model').textContent = S.stats ? `Q&A · ${S.stats.model}` : '';
}

function renderFacts() {
  if (!S.stats || !$('#facts')) return;
  $('#facts').innerHTML = `
    <div><dt>PAPERS</dt><dd>${S.stats.papers}</dd></div>
    <div><dt>CASES</dt><dd>${S.stats.cases}</dd></div>
    <div><dt>MODULES</dt><dd>0${S.stats.modules}</dd></div>
    <div><dt>AI</dt><dd>${S.stats.aiConfigured ? 'READY' : 'NO KEY'}</dd></div>`;
}

function bindTop() {
  $$('.tabs button').forEach(btn => {
    btn.addEventListener('click', () => setTab(btn.dataset.tab));
  });
  const input = $('#q');
  let timer;
  input.addEventListener('input', () => {
    clearTimeout(timer);
    timer = setTimeout(() => {
      S.q = input.value.trim();
      $('#clear').hidden = !input.value;
      if (location.hash.startsWith('#/ask')) location.hash = '#/';
      else if (!$('#view-home').hidden) renderHome();
      else location.hash = '#/';
    }, 220);
  });
  $('#clear').addEventListener('click', () => {
    input.value = '';
    S.q = '';
    $('#clear').hidden = true;
    renderHome();
    input.focus();
  });
  $('#search-form').addEventListener('submit', e => e.preventDefault());
}

function bindGlobal() {
  document.addEventListener('keydown', e => {
    if (e.key === '/' && !/input|textarea/i.test(document.activeElement.tagName)) {
      e.preventDefault();
      $('#q').focus();
    }
  });
  window.addEventListener('hashchange', route);
}

function setTab(tab) {
  S.tab = tab;
  S.mod = '';
  $$('.tabs button').forEach(b => b.setAttribute('aria-selected', String(b.dataset.tab === tab)));
  renderRail();
  if (location.hash && !location.hash.startsWith('#/m/') && location.hash !== '#/') {
    location.hash = '#/';
  } else {
    renderHome();
  }
}

/* ---------------- 路由 ---------------- */

function route() {
  const parts = location.hash.replace(/^#/, '').split('/').filter(Boolean);
  const showHome = () => {
    $('#view-home').hidden = false;
    $('#view-detail').hidden = true;
    $('#view-ask').hidden = true;
    $('#view-literature').hidden = true;
    $('#view-lit-detail').hidden = true;
    $('#view-network').hidden = true;
    $('#home-link').classList.add('is-active');
    $('#ask-link').classList.remove('is-active');
    $('#lit-link').classList.remove('is-active');
    $('#net-link').classList.remove('is-active');
    document.body.classList.remove('is-wide');
  };

  if (parts[0] === 'ask') {
    showAsk();
    return;
  }
  if (parts[0] === 'paper' && parts[1]) {
    showDetail('paper', decodeURIComponent(parts[1]));
    return;
  }
  if (parts[0] === 'case' && parts[1]) {
    showDetail('case', decodeURIComponent(parts[1]));
    return;
  }
  if (parts[0] === 'literature') {
    showLiterature();
    return;
  }
  if (parts[0] === 'network') {
    showNetwork();
    return;
  }
  if (parts[0] === 'lit' && parts[1]) {
    showLitDetail(decodeURIComponent(parts[1]));
    return;
  }
  if (parts[0] === 'm' && parts[1]) S.mod = parts[1].toUpperCase();
  else S.mod = '';

  showHome();
  renderRail();
  setCrumb();
  renderHome();
}

function setCrumb() {
  const c = $('#crumb');
  if (!S.mod) {
    c.innerHTML = `<b>全部材料</b>`;
  } else {
    const m = modOf(S.mod);
    c.innerHTML = `<a href="#/">全部材料</a><span class="slash">/</span><b>${esc(m.name)}</b>`;
  }
}

/* ---------------- 首页列表 ---------------- */

async function renderHome() {
  const root = $('#list');
  const empty = $('#empty');
  root.innerHTML = '<div class="loading">LOADING</div>';
  empty.classList.remove('show');

  const isCases = S.tab === 'cases';
  const params = new URLSearchParams();
  if (S.mod) params.set('m', S.mod);
  if (S.q) params.set('q', S.q);
  const path = (isCases ? '/cases' : '/papers') + (params.toString() ? '?' + params : '');

  let items;
  try {
    items = await api(path);
  } catch (e) {
    root.innerHTML = `<div class="answer-err">载入失败：${esc(e.message)}</div>`;
    return;
  }
  const facetBar = $('#facet-bar');
  if (facetBar) facetBar.hidden = isCases;

  if (S.mod && S.subs[S.mod]) {
    items = items.filter(x => x.sub === S.subs[S.mod]);
  }
  if (!isCases) {
    if (S.domain) items = items.filter(x => (x.domains || []).includes(S.domain));
    if (S.method) items = items.filter(x => (x.methods || []).includes(S.method));
    if (S.era) {
      items = items.filter(x => {
        const y = parseInt(x.year, 10) || 0;
        if (S.era === '2024-') return y >= 2024;
        if (S.era === '2020-2023') return y >= 2020 && y <= 2023;
        if (S.era === '2010-2019') return y >= 2010 && y <= 2019;
        if (S.era === '-2009') return y > 0 && y <= 2009;
        return true;
      });
    }
  }

  const hasFacet = !isCases && !!(S.domain || S.method || S.era);
  document.body.classList.toggle('is-filtered', !!(S.q || S.mod || hasFacet));
  const unit = isCases ? '个案例' : '篇文献';
  $('#result-count').textContent = S.q
    ? `「${S.q}」命中 ${items.length} ${unit}`
    : `${items.length} ${unit}`;

  if (!items.length) {
    root.innerHTML = '';
    empty.classList.add('show');
    return;
  }

  const mods = S.mod ? S.modules.filter(m => m.id === S.mod) : S.modules;
  root.innerHTML = mods.map(m => {
    const mine = items.filter(x => x.m === m.id);
    if (!mine.length) return '';
    return moduleHTML(m, mine, isCases);
  }).join('');

  bindModuleEvents(root);
}

function moduleHTML(m, items, isCases) {
  const subs = m.subs.map(sub => ({ sub, items: items.filter(x => x.sub === sub) }))
    .filter(g => g.items.length);

  const chips = subs.map(g => `
    <button class="chip ${S.subs[m.id] === g.sub ? 'is-active' : ''}" data-mod="${m.id}" data-sub="${esc(g.sub)}">
      ${esc(g.sub)}<span>${g.items.length}</span>
    </button>`).join('');

  const groups = subs.map(g => `
    <div class="subhead" id="sub-${CSS.escape(m.id + '-' + g.sub)}">
      <span>${esc(g.sub)}</span><em>${g.items.length}</em>
    </div>
    ${g.items.map(x => isCases ? caseHTML(x, m) : paperHTML(x, m)).join('')}`).join('');

  return `
    <section class="module" id="m-${m.id}" style="--mc:${m.color}">
      <div class="module-head">
        <div class="module-no">0${S.modules.findIndex(x => x.id === m.id) + 1}</div>
        <div>
          <p class="module-en">${esc(m.en)}</p>
          <h2>${esc(m.name)}</h2>
          <p class="module-desc">${esc(m.descr)}</p>
        </div>
        <div class="module-side">
          <div class="module-count"><strong>${items.length}</strong>${isCases ? '案例' : '文献'}</div>
        </div>
      </div>
      <div class="subs">${chips}</div>
      ${groups}
    </section>`;
}

function paperHTML(p, m) {
  const meta = [p.authors, p.venue, p.year, p.sub].filter(Boolean);
  const kw = (p.keywords || []).join(' · ');
  const mLabels = (p.methods || []).map(id => S.methodsMap[id] || id);
  return `
    <article class="paper" data-kind="paper" data-id="${esc(p.id)}" style="--mc:${m.color}">
      <div class="paper-no">${esc(p.id)}</div>
      <div>
        <h3 class="paper-title">${esc(p.title)}</h3>
        ${p.cn ? `<p class="paper-cn">${esc(p.cn)}</p>` : ''}
        <p class="paper-meta">${meta.map(esc).join('<span class="dot">·</span>')}</p>
        ${kw ? `<p class="paper-kw">${esc(kw)}</p>` : ''}
        ${mLabels.length ? `<div class="paper-methods">${mLabels.map(x => `<span>${esc(x)}</span>`).join('')}</div>` : ''}
      </div>
      <div class="paper-tail">
        <span class="paper-type">${esc(p.type || '')}</span>
        <a class="paper-link is-guide" href="#/lit/${encodeURIComponent(p.id)}">导读 ↗</a>
        ${p.hasPdf ? `<a class="paper-link" href="/api/papers/${encodeURIComponent(p.id)}/pdf" target="_blank" rel="noopener">PDF ↗</a>` : ''}
      </div>
    </article>`;
}

function caseHTML(c, m) {
  const meta = [c.author, c.source_topic, c.page ? `p.${c.page}` : ''].filter(Boolean);
  const tags = [c.sub, ...(c.tags || [])].filter(Boolean).join(' · ');
  return `
    <article class="paper is-case" data-kind="case" data-id="${esc(c.id)}" style="--mc:${m.color}">
      <div class="paper-no">${esc(c.id)}</div>
      <div>
        <h3 class="paper-title">${esc(c.title)}</h3>
        <p class="paper-meta">${meta.map(esc).join('<span class="dot">·</span>')}</p>
        <p class="paper-kw">${esc(tags)}</p>
      </div>
      <div class="paper-tail">
        <span class="paper-type">${c.char_count ? c.char_count + ' 字' : '案例'}</span>
        <span class="paper-link">阅读 →</span>
      </div>
    </article>`;
}

function bindModuleEvents(root) {
  $$('.paper', root).forEach(el => {
    el.addEventListener('click', e => {
      if (e.target.closest('a')) return;
      location.hash = `#/${el.dataset.kind}/${encodeURIComponent(el.dataset.id)}`;
    });
  });
  $$('.chip', root).forEach(el => {
    el.addEventListener('click', () => {
      const mod = el.dataset.mod;
      S.subs[mod] = S.subs[mod] === el.dataset.sub ? '' : el.dataset.sub;
      renderHome();
    });
  });
}

/* ---------------- 详情 ---------------- */

async function showDetail(kind, id) {
  $('#view-home').hidden = true;
  $('#view-ask').hidden = true;
  $('#view-literature').hidden = true;
  $('#view-lit-detail').hidden = true;
  $('#view-network').hidden = true;
  $('#home-link').classList.add('is-active');
  $('#ask-link').classList.remove('is-active');
  $('#lit-link').classList.remove('is-active');
  $('#net-link').classList.remove('is-active');
  document.body.classList.remove('is-wide');
  const view = $('#view-detail');
  view.hidden = false;
  view.innerHTML = '<div class="loading">LOADING</div>';
  window.scrollTo({ top: 0 });

  let item, recs;
  try {
    [item, recs] = await Promise.all([
      api(`/${kind === 'paper' ? 'papers' : 'cases'}/${encodeURIComponent(id)}`),
      api(`/recommend/${encodeURIComponent(id)}`).catch(() => []),
    ]);
  } catch (e) {
    view.innerHTML = `<div class="detail"><a class="back" href="#/">← 返回</a>
      <div class="answer-err">读取失败：${esc(e.message)}</div></div>`;
    return;
  }

  const m = modOf(item.m);
  const isPaper = kind === 'paper';
  $('#crumb').innerHTML = `<a href="#/">全部材料</a><span class="slash">/</span>
    <a href="#/m/${m.id}">${esc(m.name)}</a><span class="slash">/</span><b>${esc(id)}</b>`;

  const heads = isPaper
    ? `<span class="tag solid">${m.id} · ${esc(m.name)}</span><span class="tag">${esc(item.sub || '')}</span><span class="tag">${esc(item.type || '')}</span>`
    : `<span class="tag solid">${m.id} · ${esc(m.name)}</span><span class="tag">${esc(item.sub || '')}</span>${item.source_topic ? `<span class="tag">原专题 · ${esc(item.source_topic)}</span>` : ''}`;

  let main;
  if (isPaper) {
    main = `
      <h1>${esc(item.title)}</h1>
      ${item.cn ? `<p class="cn-title">${esc(item.cn)}</p>` : ''}
      <dl class="detail-meta">
        <div><dt>编目号</dt><dd>${esc(item.id)}</dd></div>
        <div><dt>作者</dt><dd>${esc(item.authors || '未记录')}</dd></div>
        <div><dt>出处</dt><dd>${esc(item.venue || '未记录')}</dd></div>
        <div><dt>年份</dt><dd>${esc(item.year || '')}</dd></div>
        <div><dt>届别</dt><dd>${esc(item.archive || '')} 届</dd></div>
        <div><dt>类型</dt><dd>${esc(item.type || '')}</dd></div>
        <div><dt>原文</dt><dd>${item.url && item.linkKind !== 'search' ? extLink(item) : '无链接'}</dd></div>
        <div><dt>文件</dt><dd class="ellipsis" title="${esc(item.path || '')}">${esc(item.path || '')}</dd></div>
        ${item.hasPdf ? `<div><dt>PDF</dt><dd>${fmtSize(item.pdfSize)}</dd></div>` : ''}
      </dl>
      ${(item.keywords || []).length ? `<div class="kw-row">${item.keywords.map(k => `<span class="kw">${esc(k)}</span>`).join('')}</div>` : ''}
      ${item.hasPdf
        ? `<div class="pdf-view">
             <div class="pdf-bar">
               <span>PDF 原文 · ${fmtSize(item.pdfSize)}</span>
               <a href="/api/papers/${encodeURIComponent(item.id)}/pdf" target="_blank" rel="noopener">新窗口打开 ↗</a>
             </div>
             <div class="pdf-stage">
               <iframe class="pdf-native" src="/api/papers/${encodeURIComponent(item.id)}/pdf" title="PDF 原文"></iframe>
             </div>
           </div>`
        : `<div class="note-box">这篇没有可读的 PDF：原文件缺失、是扫描件，或未随服务部署。${item.url && item.linkKind !== 'search' ? '可以先点上方原文链接前往来源。' : ''}</div>`}`;
  } else {
    main = `
      <h1 class="case-h1">${esc(item.title)}</h1>
      <dl class="detail-meta">
        <div><dt>编号</dt><dd>${esc(item.id)}</dd></div>
        <div><dt>作者</dt><dd>${esc(item.author || '原文未署名')}</dd></div>
        <div><dt>原文页码</dt><dd>${item.page ? '第 ' + item.page + ' 页' : ''}</dd></div>
        <div><dt>字数</dt><dd>${item.char_count || 0}</dd></div>
      </dl>
      <div class="kw-row">${[item.sub, ...(item.tags || [])].filter(Boolean).map(k => `<span class="kw">${esc(k)}</span>`).join('')}</div>
      <div class="body-text">${(item.paragraphs || []).map(p => `<p>${esc(p)}</p>`).join('')}</div>`;
  }

  view.innerHTML = `
    <div class="detail" style="--mc:${m.color}">
      <a class="back" href="#/">← 返回列表</a>
      <div class="detail-grid">
        <div>
          <div class="detail-kicker">${heads}</div>
          ${main}
        </div>
        <aside>
          <p class="side-title">相关材料</p>
          <div class="rec-list">
            ${recs.length ? recs.map(r => `
              <a class="rec" href="#/${r.kind}/${encodeURIComponent(r.id)}">
                <span class="rec-id">${esc(r.id)} · ${kindLabel(r.kind)}</span>
                <p class="rec-title">${esc(r.title)}</p>
                <p class="rec-sub">${esc(r.sub || '')}</p>
              </a>`).join('') : '<p class="rec-sub">暂无相近条目</p>'}
          </div>
        </aside>
      ${g ? litProvNote(g) : ''}
      </div>
    </div>`;
}

/* ---------------- 文献导读 ---------------- */

const STATUS_LABEL = { unread: '未读', reading: '在读', completed: '已读' };

const litBlock = (label, inner) => inner
  ? `<div class="lit-block"><h4>${label}</h4>${inner}</div>` : '';
const litP = (label, text) => litBlock(label, text ? `<p class="lit-text">${esc(text)}</p>` : '');
const litUL = (label, arr) => litBlock(label, arr && arr.length
  ? `<ul class="lit-list">${arr.map(x => `<li>${esc(x)}</li>`).join('')}</ul>` : '');
const litTags = (label, arr) => litBlock(label, arr && arr.length
  ? `<div class="kw-row">${arr.map(k => `<span class="kw">${esc(k)}</span>`).join('')}</div>` : '');

function litFlow(flow) {
  if (!flow || !flow.length) return '';
  return `<div class="lit-flow">${flow
    .map((s, i) => `<div class="lit-flow-step">${esc(s)}</div>${i < flow.length - 1 ? '<div class="lit-flow-arrow">↓</div>' : ''}`)
    .join('')}</div>`;
}

function litOverviewHTML(gu) {
  const ov = gu.overview || {};
  return [
    litP('研究动机', ov.research_motivation),
    litP('核心研究问题', ov.research_question),
    litUL('研究假设', ov.hypotheses),
    litUL('主要发现', ov.main_findings),
    litUL('学术贡献', ov.contributions),
    litTags('核心概念', gu.key_concepts),
    litUL('延伸阅读', gu.reading_recommendations),
  ].join('');
}

function litMechanismHTML(gu) {
  const me = gu.mechanism || {};
  return [
    litP('理论基础', me.theoretical_foundations),
    litUL('关键经济假设', me.key_assumptions),
    litUL('核心机制', me.mechanisms),
    litP('变量间关系', me.variable_relationships),
    litBlock('机制图示', litFlow(me.flow)),
  ].join('');
}

function litMethodsHTML(gu) {
  const mt = gu.methods || {};
  const kind = mt.paper_type === 'theoretical' ? '理论论文' : '实证论文';
  return [
    litBlock('论文类型', `<p class="lit-text"><span class="tag">${kind}</span></p>`),
    litP('数据来源', mt.data_sources),
    litP('样本区间', mt.sample_period),
    litUL('变量定义', mt.variables),
    litP('计量模型', mt.econometric_models),
    litP('识别策略', mt.identification_strategy),
    litP('内生性处理', mt.endogeneity_treatments),
    litP('稳健性检验', mt.robustness_checks),
    litUL('重要图表', mt.key_tables_figures),
  ].join('');
}

function litCritiqueHTML(gu) {
  const cr = gu.critique || {};
  return [
    litP('理论贡献', cr.theoretical_contributions),
    litP('方法优点', cr.methodological_strengths),
    litUL('研究局限', cr.limitations),
    litP('识别问题', cr.identification_problems),
    litP('替代解释', cr.alternative_explanations),
    litUL('未解问题', cr.unresolved_questions),
    litUL('后续方向', cr.follow_up_topics),
  ].join('');
}

function litTabsHTML(g) {
  const gu = g.guide || {};
  return `
    <div class="lit-tabs" id="lit-tabs">
      <div class="lit-tab-nav" role="tablist">
        <button role="tab" data-tab="overview" class="is-active">概览 <span>Overview</span></button>
        <button role="tab" data-tab="mechanism">机制 <span>Mechanism</span></button>
        <button role="tab" data-tab="methods">方法 <span>Methods</span></button>
        <button role="tab" data-tab="critique">评述 <span>Critique</span></button>
      </div>
      <div class="lit-tab-panel" data-panel="overview">${litOverviewHTML(gu)}</div>
      <div class="lit-tab-panel" data-panel="mechanism" hidden>${litMechanismHTML(gu)}</div>
      <div class="lit-tab-panel" data-panel="methods" hidden>${litMethodsHTML(gu)}</div>
      <div class="lit-tab-panel" data-panel="critique" hidden>${litCritiqueHTML(gu)}</div>
    </div>`;
}

async function showLiterature() {
  $('#view-home').hidden = true;
  $('#view-detail').hidden = true;
  $('#view-ask').hidden = true;
  $('#view-lit-detail').hidden = true;
  $('#view-network').hidden = true;
  $('#home-link').classList.remove('is-active');
  $('#ask-link').classList.remove('is-active');
  $('#lit-link').classList.add('is-active');
  $('#net-link').classList.remove('is-active');
  document.body.classList.remove('is-wide');
  const view = $('#view-literature');
  view.hidden = false;
  $('#crumb').innerHTML = `<a href="#/">全部材料</a><span class="slash">/</span><b>文献导读</b>`;
  window.scrollTo({ top: 0 });

  if (!view.dataset.ready) {
    view.innerHTML = litHTML();
    bindLit();
    view.dataset.ready = '1';
  }
  if (!L.items.length) await loadLit();
  renderLitCards();
}

function litHTML() {
  return `
    <div class="lit-wrap">
      <div class="lit-head">
        <div>
          <p class="eyebrow">LITERATURE GUIDE · 172 PAPERS</p>
          <h1>文献导读</h1>
          <p class="lede">按主题发现文献，逐篇精读研究问题、机制、方法与评述。有导读的文献可进入四栏精读，其余可直接读原文。</p>
        </div>
        <div class="lit-count" id="lit-count"></div>
      </div>

      <div class="lit-filter">
        <div class="lit-search">
          <svg viewBox="0 0 24 24" fill="none" stroke-width="1.8" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5 21 21"/></svg>
          <input id="lit-q" type="search" placeholder="搜索标题、作者、关键词、主题…" aria-label="搜索文献">
        </div>
        <select id="lit-field" aria-label="课程主题"></select>
        <select id="lit-method" aria-label="研究与实证方法"></select>
        <select id="lit-year" aria-label="年份"></select>
        <select id="lit-sort" aria-label="排序">
          <option value="cat">默认排序</option>
          <option value="year_desc">年份 新→旧</option>
          <option value="year_asc">年份 旧→新</option>
        </select>
      </div>

      <div class="lit-grid" id="lit-grid"></div>
      <div class="empty" id="lit-empty">
        <strong>没有匹配的文献</strong>
        <span>换个关键词或筛选条件。</span>
      </div>
    </div>`;
}

function bindLit() {
  const q = $('#lit-q');
  let t;
  q.addEventListener('input', () => { clearTimeout(t); t = setTimeout(() => { L.q = q.value.trim(); renderLitCards(); }, 180); });
  $('#lit-field').addEventListener('change', e => { L.field = e.target.value; renderLitCards(); });
  $('#lit-method').addEventListener('change', e => { L.method = e.target.value; renderLitCards(); });
  $('#lit-year').addEventListener('change', e => { L.year = e.target.value; renderLitCards(); });
  $('#lit-sort').addEventListener('change', e => { L.sort = e.target.value; renderLitCards(); });
}

async function loadLit() {
  try {
    L.items = await api('/literature');
  } catch (e) {
    $('#lit-grid').innerHTML = `<div class="answer-err">载入失败：${esc(e.message)}</div>`;
    return;
  }
  populateLitFilters();
}

function populateLitFilters() {
  const subs = new Set();
  (S.modules || []).forEach(m => (m.subs || []).forEach(s => subs.add(s)));
  $('#lit-field').innerHTML = `<option value="">全部课程主题</option>` +
    [...subs].sort().map(s => `<option value="${esc(s)}">${esc(s)}</option>`).join('');
  $('#lit-method').innerHTML = `<option value="">全部研究与实证方法</option>` +
    (S.taxonomy.methods || []).map(m => `<option value="${esc(m.id)}">${esc(m.zh)}</option>`).join('');
  const years = [...new Set(L.items.map(i => i.year).filter(Boolean))].sort((a, b) => b - a);
  $('#lit-year').innerHTML = `<option value="">全部年份</option>` +
    years.map(y => `<option value="${y}">${y}</option>`).join('');
  $('#lit-field').value = L.field;
  $('#lit-method').value = L.method;
  $('#lit-year').value = L.year;
  $('#lit-sort').value = L.sort;
}

function renderLitCards() {
  const grid = $('#lit-grid');
  const empty = $('#lit-empty');
  let items = L.items.filter(it => {
    if (L.field && it.sub !== L.field) return false;
    if (L.method && !(it.methods || []).includes(L.method)) return false;
    if (L.year && String(it.year) !== L.year) return false;
    if (L.q) {
      const q = L.q.toLowerCase();
      const hay = [it.title, it.cn, it.authors, it.venue,
        (it.keywords || []).join(' '), (it.rawKeywords || []).join(' '),
        (it.theoryKeywords || []).join(' '),
        it.sub, it.id].filter(Boolean).join(' ').toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });
  if (L.sort === 'year_desc') items.sort((a, b) => (b.year || 0) - (a.year || 0) || (a.id < b.id ? -1 : 1));
  else if (L.sort === 'year_asc') items.sort((a, b) => (a.year || 0) - (b.year || 0) || (a.id < b.id ? -1 : 1));
  else items.sort((a, b) => (a.id < b.id ? -1 : 1));

  $('#lit-count').textContent = `${items.length} 篇 · 有导读 ${items.filter(i => i.hasGuide).length} 篇`;
  if (!items.length) {
    grid.innerHTML = '';
    empty.classList.add('show');
    return;
  }
  empty.classList.remove('show');
  grid.innerHTML = items.map(litCard).join('');
  bindLitCards(grid);
}

function litProvNote(g) {
  return `<p class="lit-prov-note">${g.generation ? '本导读由 AI 生成。' : '本导读为人工整理。'}</p>`;
}

function litCard(it) {
  const status = LS.status(it.id);
  const bookmarked = LS.bookmarks().includes(it.id);
  const kw = ((it.theoryKeywords || []).length ? it.theoryKeywords : (it.keywords || []))
    .slice(0, 3).join(' · ');
  return `
    <article class="lit-card" data-id="${esc(it.id)}">
      <div class="lit-card-top">
        <span class="lit-id">${esc(it.id)}</span>
        <span class="lit-status" data-status="${status}">${STATUS_LABEL[status] || '未读'}</span>
      </div>
      <h3 class="lit-title">${esc(it.title)}</h3>
      ${it.cn ? `<p class="lit-cn">${esc(it.cn)}</p>` : ''}
      <p class="lit-meta">${[it.authors, it.year, it.venue].filter(Boolean).map(esc).join(' · ')}</p>
      <p class="lit-field">${esc(it.sub || '')}</p>
      ${kw ? `<p class="lit-kw" title="理论关键词">${esc(kw)}</p>` : ''}
      <p class="lit-overview">${it.hasGuide ? esc(it.overview) : '导读尚未生成，可先阅读原文。'}</p>
      <div class="lit-card-foot">
        <button class="lit-bookmark ${bookmarked ? 'is-on' : ''}" data-act="bookmark">${bookmarked ? '★ 已收藏' : '☆ 收藏'}</button>
        ${it.hasGuide
          ? `<span class="lit-open">打开导读 →</span>`
          : (it.hasPdf ? `<a class="lit-open" href="/api/papers/${encodeURIComponent(it.id)}/pdf" target="_blank" rel="noopener">读原文 ↗</a>` : '')}
      </div>
    </article>`;
}

function bindLitCards(root) {
  $$('.lit-card', root).forEach(card => {
    card.addEventListener('click', e => {
      if (e.target.closest('[data-act]') || e.target.closest('a')) return;
      location.hash = `#/lit/${encodeURIComponent(card.dataset.id)}`;
    });
    const bm = $('[data-act="bookmark"]', card);
    if (bm) bm.addEventListener('click', e => {
      e.stopPropagation();
      const on = LS.toggleBookmark(card.dataset.id);
      bm.classList.toggle('is-on', on);
      bm.textContent = on ? '★ 已收藏' : '☆ 收藏';
    });
  });
}

async function showLitDetail(cat) {
  $('#view-home').hidden = true;
  $('#view-detail').hidden = true;
  $('#view-ask').hidden = true;
  $('#view-literature').hidden = true;
  $('#view-network').hidden = true;
  $('#home-link').classList.remove('is-active');
  $('#ask-link').classList.remove('is-active');
  $('#lit-link').classList.add('is-active');
  $('#net-link').classList.remove('is-active');
  document.body.classList.remove('is-wide');
  const view = $('#view-lit-detail');
  view.hidden = false;
  view.innerHTML = '<div class="loading">LOADING</div>';
  window.scrollTo({ top: 0 });

  let item, recs;
  try {
    [item, recs] = await Promise.all([
      api(`/literature/${encodeURIComponent(cat)}`),
      api(`/recommend/${encodeURIComponent(cat)}`).catch(() => []),
    ]);
  } catch (e) {
    view.innerHTML = `<div class="detail"><a class="back" href="#/literature">← 返回导读</a>
      <div class="answer-err">读取失败：${esc(e.message)}</div></div>`;
    return;
  }

  const m = modOf(item.m);
  const g = item.guide;
  const bookmarked = LS.bookmarks().includes(cat);
  const status = LS.status(cat);
  $('#crumb').innerHTML = `<a href="#/literature">文献导读</a><span class="slash">/</span><b>${esc(cat)}</b>`;

  view.innerHTML = `
    <div class="lit-detail" id="lit-detail-root" style="--mc:${m.color}">
      <div class="lit-detail-main">
      <a class="back" href="#/literature">← 返回导读</a>

      <div class="detail-kicker">
        <span class="tag solid">${m.id} · ${esc(m.name)}</span>
        <span class="tag">${esc(item.sub || '')}</span>
        <span class="tag">${esc(item.type || '')}</span>
      </div>
      <h1>${esc(item.title)}</h1>
      ${item.cn ? `<p class="cn-title">${esc(item.cn)}</p>` : ''}
      <dl class="detail-meta">
        <div><dt>编目号</dt><dd>${esc(item.id)}</dd></div>
        <div><dt>作者</dt><dd>${esc(item.authors || '未记录')}</dd></div>
        <div><dt>出处</dt><dd>${esc(item.venue || '未记录')}</dd></div>
        <div><dt>年份</dt><dd>${esc(item.year || '')}</dd></div>
        <div><dt>届别</dt><dd>${esc(item.archive || '')} 届</dd></div>
        <div><dt>类型</dt><dd>${esc(item.type || '')}</dd></div>
        ${item.url ? `<div><dt>原文</dt><dd>${extLink(item)}</dd></div>` : ''}
        ${item.hasPdf ? `<div><dt>PDF</dt><dd><a href="/api/papers/${encodeURIComponent(item.id)}/pdf" target="_blank" rel="noopener">新窗口打开 ↗</a></dd></div>` : ''}
      </dl>
      ${(item.keywords || []).length ? `<div class="kw-row">${item.keywords.map(k => `<span class="kw">${esc(k)}</span>`).join('')}</div>` : ''}

      <div class="lit-tools">
        <div class="lit-tool">
          <span class="lit-tool-label">阅读状态</span>
          <div class="lit-status-switch">
            ${['unread', 'reading', 'completed'].map(s =>
              `<button data-status="${s}" class="${status === s ? 'is-on' : ''}">${STATUS_LABEL[s]}</button>`).join('')}
          </div>
        </div>
        <button class="lit-bookmark ${bookmarked ? 'is-on' : ''}" id="lit-detail-bookmark">${bookmarked ? '★ 已收藏' : '☆ 收藏'}</button>
        ${item.hasPdf ? `<button class="lit-split-btn" id="lit-split-toggle" data-pdf="/api/papers/${encodeURIComponent(item.id)}/pdf">分栏对照阅读 PDF</button>` : ''}
      </div>

      ${g ? litTabsHTML(g) : `<div class="note-box">这篇文献的导读尚未生成。可读上方 PDF 原文，也可先收藏、标记阅读状态、写笔记。</div>`}

      <div class="lit-notes">
        <p class="lit-tool-label">阅读笔记（保存在本机浏览器）</p>
        <textarea id="lit-note" placeholder="记录想法、疑问、待查文献…">${esc(LS.note(cat))}</textarea>
      </div>

      <aside class="lit-rec">
        <p class="side-title">相关材料</p>
        <div class="rec-list">
          ${recs.length ? recs.map(r => `
            <a class="rec" href="#/${r.kind}/${encodeURIComponent(r.id)}">
              <span class="rec-id">${esc(r.id)} · ${kindLabel(r.kind)}</span>
              <p class="rec-title">${esc(r.title)}</p>
              <p class="rec-sub">${esc(r.sub || '')}</p>
            </a>`).join('') : '<p class="rec-sub">暂无相近条目</p>'}
        </div>
      </aside>
      ${g ? litProvNote(g) : ''}
      </div>
      <div class="lit-pdf-pane" id="lit-pdf-pane" hidden></div>
    </div>`;

  bindLitDetail(cat);
}

function bindLitDetail(cat) {
  const tabs = $('#lit-tabs');
  if (tabs) tabs.addEventListener('click', e => {
    const btn = e.target.closest('[data-tab]');
    if (!btn) return;
    $$('[data-tab]', tabs).forEach(b => b.classList.toggle('is-active', b === btn));
    $$('[data-panel]', tabs).forEach(p => { p.hidden = (p.dataset.panel !== btn.dataset.tab); });
  });

  $$('.lit-status-switch button').forEach(b => {
    b.addEventListener('click', () => {
      LS.setStatus(cat, b.dataset.status);
      $$('.lit-status-switch button').forEach(x => x.classList.toggle('is-on', x === b));
    });
  });

  const bm = $('#lit-detail-bookmark');
  if (bm) bm.addEventListener('click', () => {
    const on = LS.toggleBookmark(cat);
    bm.classList.toggle('is-on', on);
    bm.textContent = on ? '★ 已收藏' : '☆ 收藏';
  });

  const sp = $('#lit-split-toggle');
  if (sp) {
    const setSplit = on => {
      const root = $('#lit-detail-root');
      const pane = $('#lit-pdf-pane');
      root.classList.toggle('is-split', on);
      document.body.classList.toggle('is-wide', on);
      sp.classList.toggle('is-on', on);
      sp.textContent = on ? '收起 PDF 分栏' : '分栏对照阅读 PDF';
      if (on) {
        if (!pane.innerHTML) {
          const url = sp.dataset.pdf;
          pane.innerHTML = `<div class="lit-pdf-pane-bar"><span>PDF 原文对照</span><a href="${esc(url)}" target="_blank" rel="noopener">新窗口打开 ↗</a></div><iframe src="${esc(url)}" title="PDF 原文"></iframe>`;
        }
        pane.hidden = false;
      } else {
        pane.hidden = true;
      }
    };
    sp.addEventListener('click', () => setSplit(!$('#lit-detail-root').classList.contains('is-split')));
    // 宽屏（>=1280px）默认展开左导读 + 右 PDF 沉浸对照
    if (window.innerWidth >= 1280) setSplit(true);
  }

  const note = $('#lit-note');
  if (note) {
    let t;
    note.addEventListener('input', () => { clearTimeout(t); t = setTimeout(() => LS.setNote(cat, note.value), 300); });
  }
}

/* ---------------- 理论网络 ---------------- */

const NET = {
  data: null, mode: 'theory', coreOnly: true, weak: false,
  module: '', selected: null, layoutKeys: new Set(),
};

async function showNetwork() {
  $('#view-home').hidden = true;
  $('#view-detail').hidden = true;
  $('#view-ask').hidden = true;
  $('#view-literature').hidden = true;
  $('#view-lit-detail').hidden = true;
  $('#home-link').classList.remove('is-active');
  $('#ask-link').classList.remove('is-active');
  $('#lit-link').classList.remove('is-active');
  $('#net-link').classList.add('is-active');
  document.body.classList.add('is-wide');
  const view = $('#view-network');
  view.hidden = false;
  $('#crumb').innerHTML = `<a href="#/">全部材料</a><span class="slash">/</span><b>知识网络</b>`;
  window.scrollTo({ top: 0 });

  if (!view.dataset.ready) {
    view.innerHTML = netHTML();
    bindNetControls();
    view.dataset.ready = '1';
  }
  if (!NET.data) await loadNet();
  renderNet();
}

function netHTML() {
  return `
    <div class="net-wrap">
      <div class="net-head">
        <div>
          <p class="eyebrow" id="net-eyebrow">KNOWLEDGE NETWORK · 172 PAPERS</p>
          <h1>知识网络</h1>
          <p class="lede">两种看法：<b>理论概念</b>视图里，节点是理论，连线表示同一篇文献同时使用两个理论；<b>文献关联</b>视图里，节点是文献，连线表示两篇文献共享理论。颜色对应四个模块。</p>
        </div>
        <div class="net-stats" id="net-stats"></div>
      </div>

      <div class="net-overview">
        <div class="net-overview-head">
          <span class="net-overview-label">OVERVIEW / 总体结构</span>
          <span class="net-overview-hint" id="net-overview-hint">四个模块由共享理论连接；点模块可以只看该模块。</span>
        </div>
        <svg id="net-overview-svg" role="img" aria-label="四个模块的总体知识网络"></svg>
      </div>

      <div class="net-toolbar">
        <div class="net-mode" id="net-mode">
          <button data-mode="theory" class="is-on">理论概念</button>
          <button data-mode="paper">文献关联</button>
        </div>
        <div class="net-search">
          <svg viewBox="0 0 24 24" fill="none" stroke-width="1.8" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5 21 21"/></svg>
          <input id="net-q" type="search" placeholder="查找理论概念，如：空间均衡" aria-label="查找理论概念">
        </div>
        <label class="net-check" id="net-all-wrap"><input type="checkbox" id="net-all"> 显示全部理论词</label>
        <label class="net-check" id="net-weak-wrap" hidden><input type="checkbox" id="net-weak"> 显示弱关联（共享 1 个理论）</label>
        <button type="button" class="net-drawer-btn" id="net-drawer-toggle">收起详情栏</button>
        <div class="net-legend" id="net-legend"></div>
      </div>

      <div class="net-body">
        <div class="net-graph"><svg id="net-svg" role="img" aria-label="理论关键词共现网络"></svg></div>
        <aside class="net-panel" id="net-panel"></aside>
      </div>

      <div class="net-modules" id="net-modules"></div>
    </div>`;
}

function setNetMode(mode) {
  NET.mode = mode;
  NET.selected = null;
  $$('#net-mode button').forEach(b => b.classList.toggle('is-on', b.dataset.mode === mode));
  $('#net-all-wrap').hidden = mode !== 'theory';
  $('#net-weak-wrap').hidden = mode !== 'paper';
  $('#net-q').placeholder = mode === 'theory'
    ? '查找理论概念，如：空间均衡' : '查找文献标题、作者或编目号';
}

function bindNetControls() {
  const drawerBtn = $('#net-drawer-toggle');
  if (drawerBtn) {
    drawerBtn.addEventListener('click', () => {
      const body = $('.net-body');
      const full = body.classList.toggle('is-canvas-full');
      drawerBtn.classList.toggle('is-on', full);
      drawerBtn.textContent = full ? '展开详情栏' : '收起详情栏';
    });
  }
  $$('#net-mode button').forEach(btn => btn.addEventListener('click', () => {
    if (NET.mode === btn.dataset.mode) return;
    setNetMode(btn.dataset.mode);
    renderNet();
  }));
  $('#net-all').addEventListener('change', e => {
    NET.coreOnly = !e.target.checked;
    NET.selected = null;
    renderNet();
  });
  $('#net-weak').addEventListener('change', e => {
    NET.weak = e.target.checked;
    NET.selected = null;
    renderNet();
  });
  let t;
  $('#net-q').addEventListener('input', e => {
    clearTimeout(t);
    const q = e.target.value.trim();
    t = setTimeout(() => netSearch(q), 200);
  });
}

async function loadNet() {
  try {
    NET.data = await api('/theory-network');
  } catch (e) {
    $('#net-panel').innerHTML = `<p class="answer-err">载入失败：${esc(e.message)}</p>`;
  }
}

function netGraph() {
  if (!NET.data) return { nodes: [], links: [] };
  let nodes = NET.data.nodes;
  if (NET.coreOnly) nodes = nodes.filter(n => n.count >= 2);
  // 按模块筛选时保留所有在该模块出现过的概念，而不只看主导模块
  if (NET.module) nodes = nodes.filter(n => (n.modules[NET.module] || 0) > 0);
  const ids = new Set(nodes.map(n => n.id));
  const links = NET.data.links.filter(l => ids.has(l.source) && ids.has(l.target));
  return { nodes, links };
}

function netLayout(nodes, links, W, H) {
  const key = NET.mode + '|' + W + 'x' + H + '|' + nodes.map(n => n.id).sort().join('|');
  if (NET.layoutKeys.has(key)) return;
  NET.layoutKeys.add(key);

  const centers = {
    A: [W * 0.30, H * 0.30], B: [W * 0.72, H * 0.28],
    C: [W * 0.30, H * 0.72], D: [W * 0.72, H * 0.72],
  };
  const idx = new Map();
  nodes.forEach((n, i) => {
    idx.set(n.id, i);
    if (typeof n.x !== 'number') {
      const c = centers[n.module] || [W / 2, H / 2];
      n.x = c[0] + (Math.random() - 0.5) * W * 0.18;
      n.y = c[1] + (Math.random() - 0.5) * H * 0.18;
    }
  });

  const k = Math.sqrt((W * H) / Math.max(nodes.length, 1)) * 0.8;
  for (let it = 0; it < 220; it++) {
    const disp = nodes.map(() => ({ x: 0, y: 0 }));
    for (let i = 0; i < nodes.length; i++) {
      for (let j = i + 1; j < nodes.length; j++) {
        let dx = nodes[i].x - nodes[j].x;
        let dy = nodes[i].y - nodes[j].y;
        let d2 = dx * dx + dy * dy || 0.01;
        const d = Math.sqrt(d2);
        const f = (k * k) / d2;
        const ux = dx / d, uy = dy / d;
        disp[i].x += ux * f; disp[i].y += uy * f;
        disp[j].x -= ux * f; disp[j].y -= uy * f;
      }
    }
    links.forEach(l => {
      const ai = idx.get(l.source), bi = idx.get(l.target);
      if (ai == null || bi == null) return;
      const a = nodes[ai], b = nodes[bi];
      const dx = b.x - a.x, dy = b.y - a.y;
      const d = Math.sqrt(dx * dx + dy * dy) || 0.01;
      const f = (d - k * 0.85) * 0.025 * (1 + Math.min(l.weight, 4) * 0.4);
      const ux = dx / d, uy = dy / d;
      disp[ai].x += ux * f; disp[ai].y += uy * f;
      disp[bi].x -= ux * f; disp[bi].y -= uy * f;
    });
    nodes.forEach((n, i) => {
      const c = centers[n.module] || [W / 2, H / 2];
      disp[i].x += (c[0] - n.x) * 0.010 + (W / 2 - n.x) * 0.004;
      disp[i].y += (c[1] - n.y) * 0.010 + (H / 2 - n.y) * 0.004;
      const cool = 1 - it / 260;
      n.x += Math.max(-28, Math.min(28, disp[i].x)) * cool * 0.5;
      n.y += Math.max(-28, Math.min(28, disp[i].y)) * cool * 0.5;
    });
  }

  // 把结果铺满画布，避免挤在一角
  const xs = nodes.map(n => n.x), ys = nodes.map(n => n.y);
  const minX = Math.min(...xs), maxX = Math.max(...xs);
  const minY = Math.min(...ys), maxY = Math.max(...ys);
  const padX = 70, padY = 46;
  const sx = (maxX - minX) > 1 ? (W - padX * 2) / (maxX - minX) : 1;
  const sy = (maxY - minY) > 1 ? (H - padY * 2) / (maxY - minY) : 1;
  nodes.forEach(n => {
    n.x = padX + (n.x - minX) * sx;
    n.y = padY + (n.y - minY) * sy;
  });
}

function renderNet() {
  if (!NET.data) return;
  $('#net-eyebrow').textContent = `KNOWLEDGE NETWORK · ${NET.data.stats.papers} PAPERS`;
  renderModuleOverview();
  renderNetLegend();
  renderNetModules();
  if (NET.mode === 'paper') renderPaperNet();
  else renderTheoryNet();
}

function renderTheoryNet() {
  const d = NET.data;
  $('#net-stats').innerHTML = `
    <b>${d.stats.papers}</b> 篇文献<br>
    <b>${d.stats.cases || 0}</b> 个政策案例<br>
    <b>${d.stats.terms}</b> 个理论概念<br>
    <b>${d.stats.links}</b> 条共现关系`;

  const { nodes, links } = netGraph();
  const W = 1000, H = 620;
  netLayout(nodes, links, W, H);

  const svg = $('#net-svg');
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
  if (!nodes.length) {
    svg.innerHTML = `<text x="${W / 2}" y="${H / 2}" text-anchor="middle" class="net-empty">没有符合条件的理论概念</text>`;
    $('#net-panel').innerHTML = '<p class="net-hint">换一个模块或勾选「显示全部理论词」。</p>';
    return;
  }

  const pos = {};
  nodes.forEach(n => { pos[n.id] = n; });
  const linkHtml = links.map(l => {
    const a = pos[l.source], b = pos[l.target];
    if (!a || !b) return '';
    return `<line class="net-link" data-s="${esc(l.source)}" data-t="${esc(l.target)}"
      x1="${a.x.toFixed(1)}" y1="${a.y.toFixed(1)}" x2="${b.x.toFixed(1)}" y2="${b.y.toFixed(1)}"
      stroke-width="${(0.7 + Math.min(l.weight, 4) * 0.5).toFixed(1)}"></line>`;
  }).join('');

  // 标签避让：按文献数从多到少放，放不下的先隐藏，悬停时再显示
  const placed = [];
  const labelFits = (n, r) => {
    if (n.count < 2) return false;
    const w = n.term.length * 10 + 6;
    const rect = { x: n.x - w / 2, y: n.y + r + 4, w, h: 12 };
    if (rect.x < 4 || rect.x + w > W - 4 || rect.y + 12 > H - 4) return false;
    const hit = placed.some(p =>
      !(rect.x > p.x + p.w || rect.x + rect.w < p.x ||
        rect.y > p.y + p.h || rect.y + rect.h < p.y));
    if (hit) return false;
    placed.push(rect);
    return true;
  };
  const showLabel = new Map();
  [...nodes].sort((a, b) => b.count - a.count).forEach(n => {
    showLabel.set(n.id, labelFits(n, 6 + Math.sqrt(n.count) * 3));
  });

  const nodeHtml = nodes.map(n => {
    const r = 6 + Math.sqrt(n.count) * 3;
    const color = modOf(n.module).color;
    const cls = showLabel.get(n.id) ? '' : ' net-label-sm';
    return `<g class="net-node" data-id="${esc(n.id)}" transform="translate(${n.x.toFixed(1)},${n.y.toFixed(1)})">
      <circle r="${r.toFixed(1)}" fill="${color}" fill-opacity=".82"></circle>
      <text class="net-label${cls}" y="${(r + 12).toFixed(1)}">${esc(n.term)}</text></g>`;
  }).join('');

  svg.innerHTML = `<g class="net-links">${linkHtml}</g><g class="net-nodes">${nodeHtml}</g>`;
  bindNetNodes(nodes, links);

  if (!NET.selected) netPanelHome();
  else netShowNode(NET.selected);
}

function renderPaperNet() {
  const d = NET.data;
  let nodes = d.papers.filter(p => !NET.module || p.m === NET.module);
  const ids = new Set(nodes.map(p => p.id));
  const minWeight = NET.weak ? 1 : 2;
  let links = d.paperLinks.filter(l =>
    ids.has(l.source) && ids.has(l.target) && l.weight >= minWeight);

  const degree = {};
  links.forEach(l => {
    degree[l.source] = (degree[l.source] || 0) + 1;
    degree[l.target] = (degree[l.target] || 0) + 1;
  });
  // 直接复用缓存里的文献对象，让布局坐标能跨渲染保留
  nodes.forEach(p => { p.module = p.m; p.degree = degree[p.id] || 0; });

  const connected = nodes.filter(p => p.degree > 0).length;
  $('#net-stats').innerHTML = `
    <b>${nodes.length}</b> 篇文献<br>
    <b>${connected}</b> 篇有${NET.weak ? '' : '强'}关联<br>
    <b>${links.length}</b> 条关联`;

  const W = 1000, H = 620;
  netLayout(nodes, links, W, H);
  const svg = $('#net-svg');
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
  if (!nodes.length) {
    svg.innerHTML = `<text x="${W / 2}" y="${H / 2}" text-anchor="middle" class="net-empty">没有符合条件的文献</text>`;
    $('#net-panel').innerHTML = '<p class="net-hint">换一个模块，或清空搜索。</p>';
    return;
  }

  const pos = {};
  nodes.forEach(n => { pos[n.id] = n; });
  const linkHtml = links.map(l => {
    const a = pos[l.source], b = pos[l.target];
    if (!a || !b) return '';
    return `<line class="net-link" data-s="${esc(l.source)}" data-t="${esc(l.target)}"
      x1="${a.x.toFixed(1)}" y1="${a.y.toFixed(1)}" x2="${b.x.toFixed(1)}" y2="${b.y.toFixed(1)}"
      stroke-width="${(0.7 + l.weight * 0.5).toFixed(1)}"></line>`;
  }).join('');

  const placed = [];
  const labelFits = (n, r) => {
    const w = n.id.length * 6 + 6;
    const rect = { x: n.x - w / 2, y: n.y + r + 3, w, h: 11 };
    if (rect.x < 4 || rect.x + w > W - 4 || rect.y + 11 > H - 4) return false;
    const hit = placed.some(p =>
      !(rect.x > p.x + p.w || rect.x + rect.w < p.x ||
        rect.y > p.y + p.h || rect.y + rect.h < p.y));
    if (hit) return false;
    placed.push(rect);
    return true;
  };
  const showLabel = new Map();
  [...nodes].sort((a, b) => b.degree - a.degree).forEach(n => {
    showLabel.set(n.id, labelFits(n, 7 + Math.sqrt(n.degree + 1) * 2.4));
  });

  const nodeHtml = nodes.map(n => {
    const r = 7 + Math.sqrt(n.degree + 1) * 2.4;
    const color = modOf(n.module).color;
    const cls = showLabel.get(n.id) ? '' : ' net-label-sm';
    return `<g class="net-node" data-id="${esc(n.id)}" transform="translate(${n.x.toFixed(1)},${n.y.toFixed(1)})">
      <circle r="${r.toFixed(1)}" fill="${color}" fill-opacity=".82"></circle>
      <text class="net-label${cls}" y="${(r + 12).toFixed(1)}">${esc(n.id)}</text></g>`;
  }).join('');

  svg.innerHTML = `<g class="net-links">${linkHtml}</g><g class="net-nodes">${nodeHtml}</g>`;
  bindNetNodes(nodes, links, netShowPaper);

  if (!NET.selected) netPanelPaperHome();
  else netShowPaper(NET.selected);
}

function renderModuleOverview() {
  const svg = document.getElementById('net-overview-svg');
  if (!svg) return;
  const W = 1000, H = 380;
  const pos = { A: [280, 108], B: [720, 108], C: [280, 272], D: [720, 272] };
  const counts = {};
  NET.data.papers.forEach(p => { counts[p.m] = (counts[p.m] || 0) + 1; });
  const termCount = new Map(NET.data.nodes.map(n => [n.id, n.count]));

  const top = [...NET.data.nodes].sort((a, b) => b.count - a.count).slice(0, 3);
  const hint = document.getElementById('net-overview-hint');
  if (hint) {
    hint.textContent = `四个模块由共享理论连接。全库核心：${
      top.map(n => `${n.term} ${n.count} 篇`).join('、')}。点模块可只看该模块。`;
  }

  const pairs = {};
  NET.data.nodes.forEach(n => {
    const ms = Object.keys(n.modules).filter(m => n.modules[m] > 0);
    for (let i = 0; i < ms.length; i++) {
      for (let j = i + 1; j < ms.length; j++) {
        const key = [ms[i], ms[j]].sort().join('-');
        const [a, b] = key.split('-');
        const e = pairs[key] || (pairs[key] = { a, b, w: 0, terms: [] });
        e.w += 1;
        e.terms.push(n.term);
      }
    }
  });
  const edges = Object.values(pairs).map(e => {
    e.terms.sort((x, y) => (termCount.get(y) || 0) - (termCount.get(x) || 0));
    return e;
  });

  const edgeHtml = edges.map(e => {
    const [x1, y1] = pos[e.a], [x2, y2] = pos[e.b];
    const dx = x2 - x1, dy = y2 - y1;
    const len = Math.hypot(dx, dy) || 1;
    // 两条交叉的对角线把标签放在 1/3 和 2/3 处，避免在中心重叠
    const t = e.a + '-' + e.b === 'B-C' ? 0.33 : e.a + '-' + e.b === 'A-D' ? 0.67 : 0.5;
    const mx = x1 + dx * t, my = y1 + dy * t;
    const ox = (-dy / len) * 9, oy = (dx / len) * 9;
    return `<g class="net-ov-edge" data-a="${e.a}" data-b="${e.b}">
      <line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}"
        stroke-width="${Math.min(10, 1 + e.w * 0.35).toFixed(1)}"></line>
      <text x="${(mx + ox).toFixed(1)}" y="${(my + oy).toFixed(1)}" text-anchor="middle">${e.w}</text>
      <title>共享 ${e.w} 个理论：${esc(e.terms.slice(0, 8).join('、'))}</title></g>`;
  }).join('');

  const nodeHtml = (S.modules || []).map(m => {
    const [x, y] = pos[m.id] || [500, 150];
    const c = counts[m.id] || 0;
    const r = 24 + Math.sqrt(c) * 4.2;
    const top = m.id === 'A' || m.id === 'B';
    return `<g class="net-ov-node ${NET.module === m.id ? 'is-on' : ''}" data-mod="${m.id}"
        transform="translate(${x},${y})">
      <circle r="${r.toFixed(1)}" fill="${m.color}" fill-opacity=".9"></circle>
      <text class="net-ov-letter" y="-1">${m.id}</text>
      <text class="net-ov-count" y="15">${c} 篇</text>
      <text class="net-ov-name" y="${top ? -r - 12 : r + 22}">${esc(m.name)}</text></g>`;
  }).join('');

  svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
  svg.innerHTML = `<g class="net-ov-edges">${edgeHtml}</g><g class="net-ov-nodes">${nodeHtml}</g>`;

  $$('.net-ov-node', svg).forEach(g => g.addEventListener('click', () => {
    NET.module = NET.module === g.dataset.mod ? '' : g.dataset.mod;
    NET.selected = null;
    renderNet();
  }));
}

function renderNetLegend() {
  const el = $('#net-legend');
  el.innerHTML = (S.modules || []).map(m =>
    `<button data-mod="${m.id}" class="${NET.module === m.id ? 'is-on' : ''}">
      <i style="background:${m.color}"></i>${esc(m.name)}</button>`).join('');
  $$('button', el).forEach(b => b.addEventListener('click', () => {
    NET.module = NET.module === b.dataset.mod ? '' : b.dataset.mod;
    NET.selected = null;
    renderNet();
  }));
}

function renderNetModules() {
  const el = $('#net-modules');
  el.innerHTML = (S.modules || []).map(m => {
    const top = NET.data.nodes
      .filter(n => (n.modules[m.id] || 0) > 0)
      .sort((a, b) => (b.modules[m.id] || 0) - (a.modules[m.id] || 0))
      .slice(0, 6);
    return `<article class="net-mod" data-mod="${m.id}" style="border-top-color:${m.color}">
      <span class="net-mod-id" style="color:${m.color}">${m.id}</span>
      <h3>${esc(m.name)}</h3>
      <p>${top.map(n => `${esc(n.term)}<em>${n.modules[m.id]}</em>`).join('')}</p>
    </article>`;
  }).join('');
  $$('.net-mod', el).forEach(card => card.addEventListener('click', () => {
    NET.module = card.dataset.mod;
    NET.selected = null;
    renderNet();
  }));
}

function bindNetNodes(nodes, links, onSelect = netShowNode) {
  const svg = $('#net-svg');
  $$('.net-node', svg).forEach(g => {
    const id = g.dataset.id;
    g.addEventListener('mouseenter', () => netFocus(id));
    g.addEventListener('mouseleave', () => {
      const visible = NET.selected && [...$$('.net-node', svg)].some(x => x.dataset.id === NET.selected);
      if (!visible) netReset(); else netFocus(NET.selected);
    });
    g.addEventListener('click', e => {
      e.stopPropagation();
      NET.selected = id;
      netFocus(id);
      onSelect(id);
    });
  });
  svg.onclick = () => {
    NET.selected = null;
    netReset();
    if (NET.mode === 'paper') netPanelPaperHome(); else netPanelHome();
  };

  function netFocus(id) {
    const all = $$('.net-node', svg);
    if (!all.some(g => g.dataset.id === id)) { netReset(); return; }
    const near = new Set([id]);
    links.forEach(l => {
      if (l.source === id) near.add(l.target);
      if (l.target === id) near.add(l.source);
    });
    $$('.net-node', svg).forEach(g => {
      g.classList.toggle('is-dim', !near.has(g.dataset.id));
      g.classList.toggle('is-hot', g.dataset.id === id);
    });
    $$('.net-link', svg).forEach(line => {
      line.classList.toggle('is-hot', line.dataset.s === id || line.dataset.t === id);
    });
  }
  function netReset() {
    $$('.net-node', svg).forEach(g => g.classList.remove('is-dim', 'is-hot'));
    $$('.net-link', svg).forEach(line => line.classList.remove('is-hot'));
  }
}

function netPanelHome() {
  const top = [...NET.data.nodes].sort((a, b) => b.count - a.count).slice(0, 6);
  $('#net-panel').innerHTML = `
    <h2>这张图怎么读</h2>
    <p class="net-hint">点越大，说明用这个理论的文献越多；两个点之间的线，表示有一篇或几篇文献同时用到了它们。颜色和左侧模块一一对应。</p>
    <h3>全库最常出现的理论</h3>
    <ol class="net-top">${top.map(n => `<li><b>${esc(n.term)}</b><span>${n.count} 篇</span></li>`).join('')}</ol>
    <p class="net-hint">点击任意节点，可以看到使用该理论的具体文献。</p>`;
}

function netEnsureDrawerOpen() {
  const body = $('.net-body');
  const btn = $('#net-drawer-toggle');
  if (body && body.classList.contains('is-canvas-full')) {
    body.classList.remove('is-canvas-full');
    if (btn) { btn.classList.remove('is-on'); btn.textContent = '收起详情栏'; }
  }
}

function netShowNode(id) {
  netEnsureDrawerOpen();
  const n = NET.data.nodes.find(x => x.id === id);
  if (!n) return;
  const meta = NET.data.paperMeta || {};
  const caseMeta = NET.data.caseMeta || {};
  const related = NET.data.links
    .filter(l => l.source === id || l.target === id)
    .map(l => ({ term: l.source === id ? l.target : l.source, weight: l.weight, jaccard: l.jaccard || 0 }))
    .sort((a, b) => (b.weight - a.weight) || (b.jaccard - a.jaccard))
    .slice(0, 12);
  const mods = Object.entries(n.modules).sort((a, b) => b[1] - a[1]);
  const papers = n.papers
    .map(cat => ({ cat, ...(meta[cat] || {}) }))
    .sort((a, b) => String(a.cat).localeCompare(String(b.cat)));
  const cases = (n.cases || [])
    .map(cid => caseMeta[cid])
    .filter(Boolean)
    .sort((a, b) => String(a.id).localeCompare(String(b.id)));
  const hasParent = n.parent && NET.data.nodes.some(x => x.id === n.parent);
  const children = (n.children || []).filter(c => NET.data.nodes.some(x => x.id === c));
  const isBridge = mods.length >= 3 || (n.entropy || 0) >= 0.65;

  $('#net-panel').innerHTML = `
    <h2>${esc(n.term)}</h2>
    ${n.en ? `<p class="net-en">${esc(n.en)}</p>` : ''}
    ${n.handbook ? `<p class="net-src">${esc(n.source || 'HANDBOOK')} · ${esc(n.handbook)}</p>` : ''}
    ${n.definition ? `<p class="net-def">${esc(n.definition)}</p>` : ''}
    <p class="net-hint">${n.count} 篇文献${cases.length ? ` · ${cases.length} 个政策案例` : ''} · 主要来自 ${esc(modOf(n.module).name)}${isBridge ? '<span class="net-bridge">跨模块桥梁</span>' : ''}</p>
    <div class="net-dist">${mods.map(([m, c]) =>
      `<span><i style="background:${modOf(m).color}"></i>${esc(modOf(m).name)} ${c}</span>`).join('')}</div>
    ${(hasParent || children.length) ? `<h3>理论层级</h3><p class="net-chips">
      ${hasParent ? `<button data-term="${esc(n.parent)}">↑ 上位：${esc(n.parent)}</button>` : ''}
      ${children.map(c => `<button data-term="${esc(c)}">↓ ${esc(c)}</button>`).join('')}
    </p>` : ''}
    ${related.length ? `<h3>相关理论</h3><p class="net-chips">${related.map(r =>
      `<button data-term="${esc(r.term)}">${esc(r.term)}<em>${r.weight}</em></button>`).join('')}</p>` : ''}
    <h3>使用该理论的文献（${papers.length}）</h3>
    <ul class="net-papers">${papers.map(p =>
      `<li><a href="#/lit/${encodeURIComponent(p.cat)}">${esc(p.title || p.cat)}</a>
        <span>${esc([p.year, p.sub].filter(Boolean).join(' · '))}</span></li>`).join('')}</ul>
    ${cases.length ? `<h3>对应的中国政策案例（${cases.length}）</h3>
    <ul class="net-cases">${cases.map(c =>
      `<li><a href="#/case/${encodeURIComponent(c.id)}">${esc(c.id)} ${esc(c.title)}</a>
        <span>${esc([modOf(c.m).name, c.sub].filter(Boolean).join(' · '))}</span></li>`).join('')}</ul>` : ''}`;

  $$('#net-panel [data-term]').forEach(b => b.addEventListener('click', () => {
    NET.selected = b.dataset.term;
    netShowNode(b.dataset.term);
    const g = [...document.querySelectorAll('.net-node')].find(x => x.dataset.id === b.dataset.term);
    if (g) g.dispatchEvent(new MouseEvent('mouseenter'));
  }));
}

function netPanelPaperHome() {
  const minW = NET.weak ? 1 : 2;
  const deg = {};
  NET.data.paperLinks.forEach(l => {
    if (l.weight < minW) return;
    deg[l.source] = (deg[l.source] || 0) + 1;
    deg[l.target] = (deg[l.target] || 0) + 1;
  });
  const top = [...NET.data.papers]
    .sort((a, b) => (deg[b.id] || 0) - (deg[a.id] || 0))
    .slice(0, 6);
  $('#net-panel').innerHTML = `
    <h2>文献之间怎么连</h2>
    <p class="net-hint">每个点是一篇文献，两点相连表示它们共享至少 ${minW} 个理论关键词，线越粗共享越多。颜色对应模块。</p>
    <h3>关联最多的文献</h3>
    <ol class="net-top">${top.map(p =>
      `<li><b>${esc(p.id)}</b><span>${deg[p.id] || 0} 条</span></li>`).join('')}</ol>
    <p class="net-hint">点开节点可看它和哪些文献共享什么理论；勾选「显示弱关联」可以看到只共享 1 个理论的关系。</p>`;
}

function netShowPaper(id) {
  netEnsureDrawerOpen();
  const p = NET.data.papers.find(x => x.id === id);
  if (!p) return;
  const byId = new Map(NET.data.papers.map(x => [x.id, x]));
  const methodsMap = NET.data.methodsMap || {};
  const minW = NET.weak ? 1 : 2;
  const rel = NET.data.paperLinks
    .filter(l => (l.source === id || l.target === id) && l.weight >= minW)
    .map(l => ({
      id: l.source === id ? l.target : l.source,
      weight: l.weight,
      idfScore: l.idfScore || l.weight,
      shared: l.shared || [],
    }))
    .sort((a, b) => (b.idfScore - a.idfScore) || (b.weight - a.weight));
  const evMap = p.evidence || {};
  const methodLabels = (p.methods || []).map(m => methodsMap[m] || m);

  $('#net-panel').innerHTML = `
    <h2>${esc(p.id)}</h2>
    <p class="net-paper-title">${esc(p.title)}</p>
    ${p.cn ? `<p class="net-paper-cn">${esc(p.cn)}</p>` : ''}
    <p class="net-hint">${esc([p.year, p.sub, modOf(p.m).name].filter(Boolean).join(' · '))}</p>
    ${methodLabels.length ? `<h3>研究与实证方法</h3><div class="net-methods">${methodLabels.map(m => `<span>${esc(m)}</span>`).join('')}</div>` : ''}
    <h3>理论关键词与原文依据</h3>
    <p class="net-chips">${(p.theories || []).map(t =>
      `<button data-term="${esc(t)}">${esc(t)}</button>`).join('')}</p>
    ${(p.theories || []).length ? `<ul class="net-papers">${p.theories.map(t => {
      const ev = evMap[t];
      return ev && ev.evidence ? `<li><b>${esc(t)}</b> <span><i class="net-ev-tag ${ev.basis === 'explicit' ? 'is-explicit' : 'is-implicit'}">${ev.basis === 'explicit' ? '原文直提' : '机制对应'}</i>${esc(ev.evidence)}</span></li>` : '';
    }).join('')}</ul>` : ''}
    <h3>相关文献（${rel.length}，按 IDF 精准度排序）</h3>
    <ul class="net-papers">${rel.slice(0, 20).map(r => {
      const o = byId.get(r.id) || {};
      return `<li><button class="net-paper-link" data-paper="${esc(r.id)}">${esc(r.id)} ${esc(o.title || '')}</button>
        <span>共享 ${r.weight} 个理论（IDF ${r.idfScore}）：${esc(r.shared.join('、'))}</span></li>`;
    }).join('') || '<li class="net-hint">没有符合条件的关联文献。</li>'}</ul>
    <p class="net-open"><a href="#/lit/${encodeURIComponent(p.id)}">打开这篇的导读 →</a></p>`;

  $$('#net-panel [data-term]').forEach(b => b.addEventListener('click', () => {
    setNetMode('theory');
    NET.selected = b.dataset.term;
    renderNet();
  }));
  $$('#net-panel [data-paper]').forEach(b => b.addEventListener('click', () => {
    NET.selected = b.dataset.paper;
    netShowPaper(b.dataset.paper);
    const g = [...document.querySelectorAll('.net-node')].find(x => x.dataset.id === b.dataset.paper);
    if (g) g.dispatchEvent(new MouseEvent('mouseenter'));
  }));
}

function netSearchReset() {
  const svg = $('#net-svg');
  NET.selected = null;
  $$('.net-node', svg).forEach(g => g.classList.remove('is-dim', 'is-hot'));
  $$('.net-link', svg).forEach(l => l.classList.remove('is-hot'));
  if (NET.mode === 'paper') netPanelPaperHome(); else netPanelHome();
}

function netSearch(q) {
  const svg = $('#net-svg');
  if (!NET.data) {
    $('#net-panel').innerHTML = '<p class="net-hint">网络数据还没载入，稍后再试。</p>';
    return;
  }
  if (!q) { netSearchReset(); return; }

  if (NET.mode === 'paper') {
    const ql = q.toLowerCase();
    const visible = new Set($$('.net-node', svg).map(g => g.dataset.id));
    const hit = NET.data.papers.find(p => visible.has(p.id) && (
      p.id.toLowerCase().includes(ql) ||
      (p.title || '').toLowerCase().includes(ql) ||
      (p.cn || '').includes(q)));
    if (!hit) {
      netSearchReset();
      const extra = NET.module ? '当前模块下没有找到，先取消模块筛选再试。' : '可以换一个标题词或编目号。';
      $('#net-panel').innerHTML = `<p class="net-hint">没有找到「${esc(q)}」。${extra}</p>`;
      return;
    }
    NET.selected = hit.id;
    netShowPaper(hit.id);
    $$('.net-node', svg).forEach(g => {
      g.classList.toggle('is-dim', g.dataset.id !== hit.id);
      g.classList.toggle('is-hot', g.dataset.id === hit.id);
    });
    return;
  }

  const { nodes } = netGraph();
  const hit = nodes.find(n => n.term.includes(q)) || nodes.find(n => q.includes(n.term));
  if (!hit) {
    netSearchReset();
    $('#net-panel').innerHTML = `<p class="net-hint">没有找到「${esc(q)}」。可以勾选「显示全部理论词」，或换一个说法。</p>`;
    return;
  }
  NET.selected = hit.id;
  netShowNode(hit.id);
  $$('.net-node', svg).forEach(g => {
    g.classList.toggle('is-dim', g.dataset.id !== hit.id);
    g.classList.toggle('is-hot', g.dataset.id === hit.id);
  });
}

/* ---------------- 问答 ---------------- */

function showAsk() {
  $('#view-home').hidden = true;
  $('#view-detail').hidden = true;
  $('#view-literature').hidden = true;
  $('#view-lit-detail').hidden = true;
  $('#view-network').hidden = true;
  $('#home-link').classList.remove('is-active');
  $('#ask-link').classList.add('is-active');
  $('#lit-link').classList.remove('is-active');
  $('#net-link').classList.remove('is-active');
  document.body.classList.remove('is-wide');
  const view = $('#view-ask');
  view.hidden = false;
  $('#ask-link').classList.add('is-active');
  $('#lit-link').classList.remove('is-active');
  $('#crumb').innerHTML = `<a href="#/">全部材料</a><span class="slash">/</span><b>库内问答</b>`;
  window.scrollTo({ top: 0 });

  if (!view.dataset.ready) {
    view.innerHTML = askHTML();
    bindAsk();
    view.dataset.ready = '1';
  }
  setTimeout(() => $('#ask-input').focus(), 60);
}

function askHTML() {
  const s = S.stats || {};
  const ready = !!s.aiConfigured;
  return `
    <div class="ask-wrap">
      <div class="ask-head">
        <div>
          <p class="eyebrow">RETRIEVAL-AUGMENTED · 带出处</p>
          <h1>库内问答</h1>
          <p>先在本库检索，再把命中的材料交给模型作答。每条结论后标出来源编号，点编号跳到对应条目。答不出就说没有，不编。</p>
        </div>
        <div class="ask-badge">
          <b>${s.cases ?? 44}</b> 篇案例全文可读<br>
          ${s.papers ?? 100} 篇文献仅题录<br>
          ${esc(s.model || 'deepseek-chat')}
        </div>
      </div>

      ${ready ? '' : '<p class="ask-warn">服务端还没配置模型 key，问答暂不可用。浏览、检索与相关推荐不受影响。</p>'}

      <form class="ask-form" id="ask-form">
        <textarea class="ask-input" id="ask-input" maxlength="4000" ${ready ? '' : 'disabled'}
          placeholder="例如：宽带中国战略的实施效果如何？库中哪些案例讨论了税收激励与财政竞争？"></textarea>
        <div class="ask-actions">
          <span class="ask-hint">Enter 提交 · Shift + Enter 换行 · 最多 4000 字</span>
          <button class="ask-submit" type="submit" id="ask-submit" ${ready ? '' : 'disabled'}>提问</button>
        </div>
      </form>

      <div class="examples" id="examples" ${ready ? '' : 'data-off'}>
        <button>宽带中国战略的实施效果如何？</button>
        <button>哪些案例讨论了税收激励与财政竞争？</button>
        <button>关于区域经济趋同，库中有哪些材料？</button>
        <button>比较深圳经济特区与波兰经济特区的做法</button>
        <button>田纳西流域开发的经验是什么？</button>
      </div>

      <section class="answer" id="answer">
        <div class="answer-head"><span>ANSWER</span><span id="answer-state"></span></div>
        <div class="answer-text" id="answer-text"></div>
        <div id="answer-err"></div>
        <div class="sources" id="sources" hidden>
          <h3 id="sources-title">检索到的材料</h3>
          <div class="source-list" id="source-list"></div>
        </div>
      </section>

      <p class="ask-note">AI 可能出错。引用前请点开来源核对原文；文献条目只有题录，不包含论文观点与数据。</p>
    </div>`;
}

function bindAsk() {
  const form = $('#ask-form');
  const input = $('#ask-input');
  form.addEventListener('submit', e => {
    e.preventDefault();
    submitAsk(input.value.trim());
  });
  input.addEventListener('keydown', e => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      submitAsk(input.value.trim());
    }
  });
  $('#examples').addEventListener('click', e => {
    const b = e.target.closest('button');
    if (!b || !S.stats?.aiConfigured) return;
    input.value = b.textContent;
    submitAsk(b.textContent);
  });
  $('#answer-text').addEventListener('click', e => {
    const c = e.target.closest('.cite');
    if (!c) return;
    const card = $(`.source-card[data-n="${c.dataset.n}"]`);
    if (!card) return;
    card.scrollIntoView({ behavior: 'smooth', block: 'center' });
    card.classList.add('is-flash');
    setTimeout(() => card.classList.remove('is-flash'), 1400);
  });
  $('#source-list').addEventListener('click', e => {
    const card = e.target.closest('.source-card');
    if (!card) return;
    location.hash = `#/${card.dataset.kind}/${encodeURIComponent(card.dataset.id)}`;
  });
}

async function submitAsk(question) {
  if (!question || S.askBusy) return;
  S.askBusy = true;
  S.lastQuestion = question;
  $('#ask-submit').disabled = true;
  $('#ask-submit').textContent = '检索中…';

  const answer = $('#answer');
  const text = $('#answer-text');
  const err = $('#answer-err');
  const sources = $('#sources');
  answer.classList.add('show');
  text.innerHTML = '';
  err.innerHTML = '';
  sources.hidden = true;
  $('#answer-state').textContent = '正在检索库内材料';
  let scrolled = false;

  let acc = '';
  let streamDone = false;
  let empty = false;
  let failed = false;

  try {
    const res = await fetch(`${API}/ask`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question }),
    });
    if (!res.ok || !res.body) {
      let msg = `服务端返回 ${res.status}`;
      try {
        const j = await res.json();
        if (j.detail) msg = j.detail;
      } catch { /* 非 JSON 错误体，保留状态码 */ }
      throw new Error(msg);
    }
    $('#ask-submit').textContent = '生成中…';
    $('#answer-state').textContent = '生成中';

    const reader = res.body.getReader();
    const dec = new TextDecoder();
    let buf = '';
    while (!streamDone) {
      const { value, done } = await reader.read();
      if (done) break;
      buf += dec.decode(value, { stream: true });
      let idx;
      while ((idx = buf.indexOf('\n\n')) >= 0) {
        const chunk = buf.slice(0, idx);
        buf = buf.slice(idx + 2);
        const ev = parseSSE(chunk);
        if (!ev) continue;
        if (ev.event === 'sources') {
          renderSources(ev.data.sources || []);
        } else if (ev.event === 'delta') {
          if (!scrolled) {
            scrolled = true;
            const top = answer.getBoundingClientRect().top + window.scrollY - 88;
            window.scrollTo({ top, behavior: 'smooth' });
          }
          acc += ev.data.text || '';
          paintAnswer(text, acc, true);
        } else if (ev.event === 'error') {
          failed = true;
          err.innerHTML = `<div class="answer-err">${esc(ev.data.message || '调用失败')}</div>`;
          streamDone = true;
        } else if (ev.event === 'done') {
          if (ev.data && ev.data.empty) {
            empty = true;
            acc = ev.data.answer || '库中没有找到相关材料。';
          }
          streamDone = true;
        }
      }
    }
    paintAnswer(text, acc, false);
    $('#answer-state').textContent = failed ? '调用失败'
      : empty ? '库中无相关材料'
      : (acc ? '依据库内材料生成' : '无回答');
  } catch (e) {
    err.innerHTML = `<div class="answer-err">请求失败：${esc(e.message)}</div>`;
    $('#answer-state').textContent = '失败';
  } finally {
    S.askBusy = false;
    $('#ask-submit').disabled = false;
    $('#ask-submit').textContent = '提问';
  }
}

function parseSSE(chunk) {
  let event = 'message';
  const dataLines = [];
  for (const line of chunk.split('\n')) {
    if (line.startsWith('event:')) event = line.slice(6).trim();
    else if (line.startsWith('data:')) dataLines.push(line.slice(5).trim());
  }
  if (!dataLines.length) return null;
  try {
    return { event, data: JSON.parse(dataLines.join('\n')) };
  } catch {
    return null;
  }
}

function paintAnswer(el, content, streaming) {
  const html = esc(content).replace(/\[(\d{1,2})\]/g,
    (_, n) => `<button class="cite" data-n="${n}" title="跳到来源 ${n}">${n}</button>`);
  el.innerHTML = html + (streaming ? '<span class="cursor"></span>' : '');
}

function renderSources(list) {
  if (!list.length) return;
  $('#sources-title').textContent = `检索到的材料 · ${list.length} 条`;
  $('#source-list').innerHTML = list.map((s, i) => `
    <article class="source-card" data-n="${i + 1}" data-id="${esc(s.id)}" data-kind="${esc(s.kind)}">
      <div class="source-n">${i + 1}</div>
      <div>
        <div class="source-id">${esc(s.id)} · ${kindLabel(s.kind)} · 模块 ${esc(s.module)}${s.sub ? ' · ' + esc(s.sub) : ''}</div>
        <p class="source-title">${esc(s.title)}</p>
        <p class="source-snip">${esc(s.snippet || '')}</p>
      </div>
    </article>`).join('');
  $('#sources').hidden = false;
}

init();
