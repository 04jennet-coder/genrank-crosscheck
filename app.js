/* AI 교차검증 영수증 — app.js (no dependencies) */
(() => {
  'use strict';

  const SOURCE_HOME = 'https://www.genrank.com/ko-kr';
  const sourceCategoryUrl = (key) => `https://www.genrank.com/ko-kr/c/${key}`;
  const APP_URL = () => location.origin + location.pathname.replace(/index\.html$/, '');

  const LS = {
    recent: 'gc_recent_v1',
    seen: 'gc_seen_v1',
  };

  const GRADE_COLORS = {
    unanimous: '#1b7a4b',
    strong: '#226a55',
    majority: '#2456c9',
    close_leaders: '#0e7480',
    split: '#b05c06',
    divided: '#a3301e',
    pending: '#6f695e',
  };

  const TYPE_LABELS = {
    portal: '포털', social: '소셜', community: '커뮤니티', directory: '리뷰·중개',
    shopping: '쇼핑', media: '언론', reference: '참고 자료', public: '공공', other: '그 밖',
  };

  // Plain-language aliases for common search words (client-side only).
  const ALIASES = {
    'ott': 'software-entertainment-videostreaming',
    '넷플릭스': 'software-entertainment-videostreaming',
    '스트리밍': 'software-entertainment-videostreaming',
    '가습기': 'products-home-air',
    '공기청정기': 'products-home-air',
    '유모차': 'products-baby-strollers',
    '카시트': 'products-baby-strollers',
    '아기침대': 'products-baby-nursery',
    '노트북': 'products-electronics-computers',
    '로봇청소기': 'products-home-vacuums',
    '청소기': 'products-home-vacuums',
    '매트리스': 'products-home-mattresses',
    '향수': 'products-beauty-fragrance',
    '호텔': 'places-accommodations',
    '치과': 'services-health-dental',
    '식당': 'places-dining',
    '맛집': 'places-dining',
  };

  const state = {
    index: [],
    indexByKey: new Map(),
    meta: null,
    metaWeek: null,
    view: 'home',
    key: null,
    payload: null,
    flags: null,
    searchTerm: '',
    requestSeq: 0,
  };

  /* ------------------------------------------------------------------ */
  /* helpers                                                            */
  /* ------------------------------------------------------------------ */

  const $ = (sel, root = document) => root.querySelector(sel);

  function esc(value) {
    return String(value == null ? '' : value)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

  function fmtInt(n) {
    const v = Number(n);
    if (!Number.isFinite(v)) return '—';
    return v.toLocaleString('ko-KR');
  }

  function pctText(v) {
    if (v == null || !Number.isFinite(Number(v))) return '—';
    return Math.round(Number(v) * 100) + '%';
  }

  function dateLabel(weekStart) {
    if (!weekStart || !/^\d{4}-\d{2}-\d{2}$/.test(weekStart)) return '';
    const [y, m, d] = weekStart.split('-').map(Number);
    const wd = ['일', '월', '화', '수', '목', '금', '토'][new Date(Date.UTC(y, m - 1, d)).getUTCDay()];
    return `${m}월 ${d}일(${wd})`;
  }

  function weekText(payload) {
    const w = payload && payload.week ? payload.week : {};
    const label = w.week_label || '';
    const ws = w.week_start || '';
    return label ? `${label} · ${ws} 측정` : ws;
  }

  function deltaChip(delta, prevRank) {
    if (prevRank == null) return '<span class="delta new">신규·비교불가</span>';
    if (delta == null) return '<span class="delta same">변동 없음</span>';
    if (delta > 0) return `<span class="delta up">▲${delta} <small>지난주 ${prevRank}위</small></span>`;
    if (delta < 0) return `<span class="delta down">▼${-delta} <small>지난주 ${prevRank}위</small></span>`;
    return '<span class="delta same">변동 없음</span>';
  }

  function rankDeltaHtml(delta, prevRank) {
    if (prevRank == null) return '<span class="rank-delta new">NEW</span>';
    if (delta == null || delta === 0) return '<span class="rank-delta same">—</span>';
    if (delta > 0) return `<span class="rank-delta up">▲${delta}</span>`;
    return `<span class="rank-delta down">▼${-delta}</span>`;
  }

  function toast(msg) {
    const el = $('#toast');
    if (!el) return;
    el.textContent = msg;
    el.hidden = false;
    clearTimeout(toast._t);
    toast._t = setTimeout(() => { el.hidden = true; }, 2600);
  }

  function readLS(key, fallback) {
    try {
      const raw = localStorage.getItem(key);
      return raw ? JSON.parse(raw) : fallback;
    } catch (e) { return fallback; }
  }

  function writeLS(key, value) {
    try { localStorage.setItem(key, JSON.stringify(value)); } catch (e) { /* private mode */ }
  }

  async function fetchJSON(url, timeoutMs = 15000) {
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), timeoutMs);
    let res;
    try {
      res = await fetch(url, { signal: ctrl.signal, headers: { Accept: 'application/json' } });
    } catch (e) {
      const err = new Error('network');
      err.status = 0;
      throw err;
    } finally {
      clearTimeout(timer);
    }
    let body = null;
    try { body = await res.json(); } catch (e) { /* non json */ }
    if (!res.ok) {
      const err = new Error((body && (body.error || body.code)) || ('HTTP ' + res.status));
      err.status = res.status;
      err.code = body && body.code;
      err.retryAfter = res.headers.get('Retry-After');
      throw err;
    }
    return body;
  }

  /* ------------------------------------------------------------------ */
  /* boot                                                               */
  /* ------------------------------------------------------------------ */

  document.addEventListener('DOMContentLoaded', boot);

  async function boot() {
    bindGlobalEvents();
    try {
      const [idx, meta] = await Promise.all([fetchJSON('data/index.json'), fetchJSON('data/meta.json')]);
      state.index = idx.categories || [];
      state.index.forEach((c) => state.indexByKey.set(c.key, c));
      state.meta = meta;
      state.metaWeek = meta.week_start || null;
    } catch (e) {
      $('#heroAsof').textContent = '데이터를 불러오지 못했어요. 잠시 후 새로고침해 주세요.';
      return;
    }
    renderTopbar();
    renderHome();
    applyRoute(true);
  }

  function bindGlobalEvents() {
    window.addEventListener('popstate', () => applyRoute(false));
    $('#brandLink').addEventListener('click', (e) => {
      e.preventDefault();
      goHome();
    });
    $('#searchForm').addEventListener('submit', (e) => {
      e.preventDefault();
      const q = $('#searchInput').value.trim();
      runSearch(q);
    });
    $('#searchInput').addEventListener('input', (e) => {
      const q = e.target.value.trim();
      if (!q) { hideSearchPanel(); return; }
      runSearch(q, { silent: true });
    });
    $('#clearSearch').addEventListener('click', () => {
      $('#searchInput').value = '';
      hideSearchPanel();
    });
    document.addEventListener('click', (e) => {
      const chip = e.target.closest('[data-cat]');
      if (chip) {
        e.preventDefault();
        const key = chip.getAttribute('data-cat');
        openCategory(key, { push: true });
        return;
      }
      const term = e.target.closest('[data-term]');
      if (term) {
        e.preventDefault();
        const t = term.getAttribute('data-term');
        $('#searchInput').value = t;
        runSearch(t);
      }
    });
    $('#backBtn').addEventListener('click', () => goHome());
    $('#clearRecent').addEventListener('click', () => {
      writeLS(LS.recent, []);
      renderRecent();
      toast('내가 본 목록을 비웠어요');
    });
  }

  function renderTopbar() {
    const el = $('#topbarWeek');
    if (state.meta) {
      const ver = (state.meta.methodology && state.meta.methodology.current && state.meta.methodology.current.version) || '?';
      el.innerHTML = `<strong>${esc(state.meta.week_label || '')}</strong> · ${esc(String(state.meta.week_start || '').slice(5))} 측정`;
      el.title = `${state.meta.week_start || ''} 측정 · 방법론 v${ver}`;
    } else {
      el.textContent = '';
    }
  }

  function renderHome() {
    const meta = state.meta || {};
    const chips = $('#heroChips');
    const homeKeys = meta.home_chips || [];
    chips.innerHTML = homeKeys.map((k) => {
      const c = state.indexByKey.get(k);
      if (!c) return '';
      const short = (c.name_ko || '').replace(/ 및 .*$/, '').replace(/^유아 가구$/, '아기침대');
      return `<button class="chip" type="button" data-cat="${esc(k)}">${esc(short)}<span class="chip-arrow">→</span></button>`;
    }).join('');

    const asof = $('#heroAsof');
    if (meta.week_label) {
      asof.textContent = `이번 주 측정: ${meta.week_label} (${meta.week_start} 측정) · 방법론 v${(meta.methodology && meta.methodology.current && meta.methodology.current.version) || '—'} · 카테고리 ${fmtInt(meta.category_count)}개`;
    }
    renderRecent();
    renderChanges();
    renderEmptyChips();
  }

  function renderEmptyChips() {
    const el = $('#emptyChips');
    if (!el) return;
    const terms = ['아기침대', '유모차', '노트북', '가습기', '호텔', '치과'];
    el.innerHTML = terms.map((t) => `<button class="chip chip-soft" type="button" data-term="${esc(t)}">${esc(t)}</button>`).join('');
  }

  function renderRecent() {
    const items = readLS(LS.recent, []);
    const panel = $('#recentPanel');
    if (!Array.isArray(items) || !items.length) { panel.hidden = true; return; }
    panel.hidden = false;
    $('#recentList').innerHTML = items.slice(0, 8).map((it) => `
      <button class="mini-row" type="button" data-cat="${esc(it.key)}">
        <span class="mini-main">
          <span class="mini-name">${esc(it.name_ko || it.key)}</span>
          <span class="mini-sub">${esc(it.week_label || it.week || '')} · ${esc(it.label || '')}${it.leader ? ' · 1위 ' + esc(it.leader) : ''}</span>
        </span>
        <span class="mini-tag bg-${esc(it.code || 'pending')}">${esc(it.label || '')}</span>
      </button>`).join('');
  }

  function renderChanges() {
    const meta = state.meta || {};
    const changes = meta.lead_changes || [];
    const panel = $('#changesPanel');
    if (!changes.length) { panel.hidden = true; return; }
    panel.hidden = false;
    $('#changesSub').textContent = `${meta.previous_week || '지난주'} → ${meta.week_start || '이번 주'} 비교 · 대표 카테고리 ${changes.length}곳`;
    $('#changesList').innerHTML = changes.slice(0, 8).map((ch) => `
      <button class="mini-row" type="button" data-cat="${esc(ch.key)}">
        <span class="mini-main">
          <span class="mini-name">${esc(ch.name_ko || ch.key)}</span>
          <span class="mini-sub">${ch.previous_leader ? esc(ch.previous_leader) + ' → ' : ''}${esc(ch.leader || '')}</span>
        </span>
        <span class="mini-tag bg-${esc(gradeCodeFromLabel(ch.label))}">${esc(ch.label || '')}</span>
      </button>`).join('');
  }

  function gradeCodeFromLabel(label) {
    const map = { '만장일치': 'unanimous', '강한 합의': 'strong', '다수파 1위': 'majority', '높은 근접도': 'close_leaders', '표심 분열': 'split', '의견 대립': 'divided', '판정 보류': 'pending' };
    return map[label] || 'pending';
  }

  /* ------------------------------------------------------------------ */
  /* routing                                                            */
  /* ------------------------------------------------------------------ */

  function applyRoute(initial) {
    const params = new URLSearchParams(location.search);
    const key = (params.get('key') || '').toLowerCase();
    const week = params.get('w') || null;
    if (key) {
      openCategory(key, { week, push: false });
    } else if (!initial || state.view !== 'home') {
      showHome(false);
    }
  }

  function updateUrl(key, week) {
    const url = new URL(location.href);
    url.search = '';
    if (key) {
      url.searchParams.set('key', key);
      if (week) url.searchParams.set('w', week);
    }
    history.replaceState({ key, week }, '', url.toString());
  }

  function showHome(push) {
    state.view = 'home';
    state.key = null;
    state.payload = null;
    $('#view-home').hidden = false;
    $('#view-result').hidden = true;
    $('#stickyNote').hidden = true;
    document.body.classList.remove('has-sticky');
    if (push) updateUrl(null, null);
    window.scrollTo({ top: 0, behavior: 'instant' in window ? 'instant' : 'auto' });
  }

  function goHome() {
    if (state.view === 'result') {
      history.pushState({}, '', location.pathname);
      showHome(false);
    } else {
      showHome(true);
    }
    window.scrollTo(0, 0);
  }

  /* ------------------------------------------------------------------ */
  /* search                                                             */
  /* ------------------------------------------------------------------ */

  function normalize(s) {
    return String(s || '').toLowerCase().replace(/\s+/g, '');
  }

  function searchCategories(query) {
    const q = normalize(query);
    if (!q) return [];
    const scored = [];
    const aliasKey = ALIASES[query.trim().toLowerCase()] || ALIASES[q] || null;

    for (const c of state.index) {
      const name = normalize(c.name_ko);
      const en = normalize(c.name_en);
      const key = normalize(c.key);
      let score = 0;
      if (name === q) score = 120;
      else if (name.startsWith(q)) score = 90;
      else if (name.includes(q)) score = 70;
      if (en.startsWith(q)) score = Math.max(score, 60);
      else if (en.includes(q)) score = Math.max(score, 45);
      if (key.includes(q)) score = Math.max(score, 40);
      if (!score && Array.isArray(c.leaders)) {
        for (let i = 0; i < c.leaders.length; i++) {
          const ln = normalize(c.leaders[i]);
          if (ln && (ln === q || ln.includes(q))) { score = Math.max(score, 55 - i * 5); break; }
        }
      }
      if (!score) continue;
      if (c.featured) score += 12;
      if (c.level === 3) score += 3;
      score += Math.min(10, Math.log10((c.brands || 1) + 1) * 3);
      if (aliasKey && c.key === aliasKey) score += 200;
      scored.push({ c, score });
    }
    scored.sort((a, b) => b.score - a.score || (b.c.brands || 0) - (a.c.brands || 0));
    return scored.slice(0, 12).map((x) => x.c);
  }

  function parentName(c) {
    if (!c.parent_key) return '';
    const p = state.indexByKey.get(c.parent_key);
    return p ? p.name_ko : '';
  }

  function runSearch(term, opts = {}) {
    state.searchTerm = term;
    const panel = $('#searchPanel');
    const results = searchCategories(term);
    panel.hidden = false;
    $('#searchTitle').textContent = `‘${term}’ 검색 결과 ${results.length ? '· ' + results.length : ''}`;
    const list = $('#searchResults');
    const empty = $('#searchEmpty');
    if (!results.length) {
      list.innerHTML = '';
      empty.hidden = false;
      return;
    }
    empty.hidden = true;
    list.innerHTML = results.map((c) => {
      const path = [parentName(c), c.featured ? '대표' : ''].filter(Boolean).join(' · ');
      const leaders = (c.leaders || []).slice(0, 3);
      return `
      <button class="cand" type="button" data-cat="${esc(c.key)}">
        <div class="cand-top">
          <span class="cand-name">${esc(c.name_ko || c.key)}</span>
          ${c.featured ? '<span class="cand-flag">대표 카테고리</span>' : ''}
        </div>
        <div class="cand-meta">${esc(path ? path + ' · ' : '')}질문 ${fmtInt(c.questions)} · 브랜드 ${fmtInt(c.brands)}${c.regional_questions ? ' · 지역 질문 ' + fmtInt(c.regional_questions) : ''}</div>
        ${leaders.length ? `<div class="cand-leaders">상위 3: <b>${leaders.map(esc).join(' · ')}</b></div>` : ''}
      </button>`;
    }).join('');
    if (!opts.silent) list.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }

  function hideSearchPanel() {
    $('#searchPanel').hidden = true;
    state.searchTerm = '';
  }

  /* ------------------------------------------------------------------ */
  /* opening a category                                                 */
  /* ------------------------------------------------------------------ */

  async function openCategory(key, { week = null, push = true } = {}) {
    if (!/^[a-z0-9][a-z0-9-]{0,79}$/.test(key)) return;
    const seq = ++state.requestSeq;
    state.key = key;
    state.view = 'result';
    $('#view-home').hidden = true;
    $('#view-result').hidden = false;
    hideSearchPanel();
    window.scrollTo(0, 0);
    renderLoading(key);

    const curWeek = state.metaWeek;
    const urlWeek = week && week !== curWeek ? week : null;
    let payload = null;
    const flags = { archive: false, fallback: false, staleAt: null, apiError: null, archiveWeek: urlWeek };

    // 1) week-pinned archive (reproducible shared receipt)
    if (urlWeek) {
      try {
        payload = await fetchJSON(`data/archive/${encodeURIComponent(urlWeek)}/${encodeURIComponent(key)}.json`);
        flags.archive = true;
      } catch (e) { /* archive not found → continue to live */ }
    }

    // 2) live serverless API (cached on the CDN per category + week)
    if (!payload) {
      try {
        payload = await fetchJSON(`api/category?key=${encodeURIComponent(key)}&w=${encodeURIComponent(curWeek || '')}&sv=1`);
        flags.staleAt = (payload.meta && payload.meta.stale_at) || null;
      } catch (err) {
        flags.apiError = err;
        const status = err.status || 0;
        if (status !== 404 && status !== 410 && status !== 400) {
          // 3) static weekly snapshot fallback
          try {
            payload = await fetchJSON(`data/featured/${encodeURIComponent(key)}.json`);
            flags.fallback = true;
          } catch (e2) { /* handled below */ }
        }
      }
    }

    if (seq !== state.requestSeq) return; // a newer request superseded this one

    if (!payload) {
      renderResultError(key, flags);
      if (push) updateUrl(key, week || curWeek);
      return;
    }

    state.payload = payload;
    state.flags = flags;
    renderResult(payload, flags);
    if (push) updateUrl(key, payload.week.week_start);
    rememberSeen(payload);
  }

  function renderLoading(key) {
    const c = state.indexByKey.get(key);
    const title = c ? c.name_ko : key;
    $('#resultBody').innerHTML = `
      <div class="skel skel-receipt" aria-hidden="true"></div>
      <p class="loading-note">GenRank.com에서 ‘${esc(title)}’의 이번 주 데이터를 불러오는 중…</p>
      <div class="skel skel-line" aria-hidden="true"></div>
      <div class="skel skel-card" aria-hidden="true"></div>
      <div class="skel skel-card" aria-hidden="true"></div>
      <div class="skel skel-card" aria-hidden="true"></div>`;
    $('#stickyNote').hidden = true;
    document.body.classList.remove('has-sticky');
  }

  function renderResultError(key, flags) {
    const c = state.indexByKey.get(key);
    const name = c ? c.name_ko : key;
    const err = flags.apiError || {};
    let title = '데이터를 불러오지 못했어요';
    let text = '잠시 후 다시 시도해 주세요.';
    let retry = true;
    if (err.status === 404) {
      title = '이 카테고리를 찾을 수 없어요';
      text = 'GenRank.com에 아직 이 카테고리의 주간 순위가 없거나, 이름이 바뀌었을 수 있어요.';
      retry = false;
    } else if (err.status === 410) {
      title = '이 카테고리는 제외되었어요';
      text = 'GenRank.com에서 이 카테고리를 더 이상 제공하지 않아요.';
      retry = false;
    } else if (err.status === 429) {
      title = '지금은 호출이 몰렸어요';
      text = err.retryAfter ? `GenRank.com 호출 한도에 도달했어요. 약 ${err.retryAfter}초 뒤에 다시 시도해 주세요.` : 'GenRank.com 호출 한도에 도달했어요. 잠시 후 다시 시도해 주세요.';
    } else if (err.status === 503) {
      title = 'GenRank.com이 지금 응답하지 않아요';
      text = '잠시 후 다시 시도해 주세요. 대표 카테고리는 미리 저장해 둔 스냅샷으로도 열 수 있어요.';
    }
    const canSnapshot = state.indexByKey.get(key) && state.indexByKey.get(key).featured;
    $('#resultBody').innerHTML = `
      <div class="error-card" role="alert">
        <div class="error-emoji" aria-hidden="true">🧾</div>
        <div class="error-title">${esc(title)}</div>
        <div class="error-text">${esc(text)}</div>
        <p class="error-text"><strong>${esc(name)}</strong></p>
        <div class="error-actions">
          ${retry ? '<button class="btn primary" type="button" id="retryBtn">다시 시도</button>' : ''}
          ${canSnapshot ? '<button class="btn" type="button" id="snapshotBtn">저장된 주간 스냅샷 보기</button>' : ''}
          <button class="btn" type="button" id="errHomeBtn">인기 카테고리 보기</button>
        </div>
      </div>`;
    const retryBtn = $('#retryBtn');
    if (retryBtn) retryBtn.addEventListener('click', () => openCategory(key, { push: false }));
    const snapBtn = $('#snapshotBtn');
    if (snapBtn) snapBtn.addEventListener('click', () => loadSnapshot(key));
    $('#errHomeBtn').addEventListener('click', () => goHome());
  }

  async function loadSnapshot(key) {
    try {
      const payload = await fetchJSON(`data/featured/${encodeURIComponent(key)}.json`);
      state.payload = payload;
      state.flags = { archive: false, fallback: true, staleAt: null, apiError: null };
      renderResult(payload, state.flags);
      updateUrl(key, payload.week.week_start);
    } catch (e) {
      toast('저장된 스냅샷이 없어요');
    }
  }

  /* ------------------------------------------------------------------ */
  /* result rendering                                                   */
  /* ------------------------------------------------------------------ */

  function renderResult(p, flags) {
    const v = p.verdict || {};
    const parts = [];
    parts.push(bannersHtml(p, flags));
    parts.push(receiptHtml(p));
    parts.push(votesHtml(p));
    parts.push(trendHtml(p));
    parts.push(citationsHtml(p));
    parts.push(abHtml(p));
    parts.push(pasteHtml(p));
    parts.push(shareHtml(p));
    parts.push(revisitHtml(p));
    $('#resultBody').innerHTML = parts.join('');

    // sticky disclosure (always visible on result screens)
    const sn = $('#stickyNote');
    sn.innerHTML = `<div class="sn-row">측정 주 ${esc(p.week.week_label || p.week.week_start)} (${esc(p.week.week_start)}) · 출처: <a href="${esc(p.source_url || SOURCE_HOME)}" target="_blank" rel="noopener">GenRank.com</a> · AI 추천 빈도 기준 · 품질·판매 순위 아님 · V·C·S·T는 GenRank.com 점수 아닌 자체 조합 지표</div>`;
    sn.hidden = false;
    document.body.classList.add('has-sticky');

    bindResultEvents(p);
  }

  function bannersHtml(p, flags) {
    const out = [];
    if (flags.archive) {
      out.push(`<div class="banner banner-info"><div><strong>공유된 영수증 · ${esc(p.week.week_label)} (${esc(p.week.week_start)}) 시점 기록</strong><br>지금 최신 측정 주는 ${esc(state.metaWeek || '—')}예요. 이 영수증은 공유 시점의 데이터로 고정되어 있습니다.</div><button class="banner-btn" type="button" id="latestBtn">최신 판정 보기</button></div>`);
    } else if (flags.fallback) {
      out.push(`<div class="banner banner-warn"><div><strong>저장된 주간 스냅샷으로 보여드려요</strong><br>실시간 API 호출이 어려워 ${esc(p.week.week_label || '')} (${esc(p.week.week_start || '')}) 스냅샷을 사용했습니다.</div></div>`);
    } else if (flags.staleAt) {
      out.push(`<div class="banner banner-warn"><div><strong>GenRank.com 응답이 잠시 지연되어 이전 계산값을 보여드려요</strong><br>기준 시각: ${esc(flags.staleAt)}</div></div>`);
    }
    if (p.meta && p.meta.partial && p.meta.partial.length) {
      out.push(`<div class="banner banner-warn"><div><strong>일부 데이터를 불러오지 못했어요</strong><br>${esc(p.meta.partial.join(', '))} — 나머지 내용은 정상입니다.</div></div>`);
    }
    return out.join('');
  }

  function receiptHtml(p) {
    const v = p.verdict || {};
    const cat = p.category || {};
    const w = p.week || {};
    const leader = v.leader;
    const code = v.code || 'pending';
    const cIdx = v.C_pct, vIdx = v.V_pct, sIdx = v.S_pct, tIdx = v.T_pct;

    const comp = (key, name, sub, val, pct, desc) => {
      const has = val != null;
      const width = has ? Math.max(0, Math.min(100, Number(pct) || 0)) : 0;
      return `<div class="comp">
        <div class="comp-head">
          <span class="comp-name">${esc(name)} <small>${esc(key)}${sub ? ' · ' + esc(sub) : ''}</small></span>
          <span class="comp-val">${has ? esc(val) + '%' : '—'}</span>
        </div>
        <div class="comp-bar"><span style="width:${width}%"></span></div>
        <div class="comp-desc">${esc(has ? desc : (desc || '데이터 없음'))}</div>
      </div>`;
    };

    const vDesc = v.V != null
      ? `표면 가중치 기준 1위 지목률. 가중 없는 표면 수로는 ${v.top_surface_count}/${v.surface_count}곳 (${v.V_unweighted_pct != null ? v.V_unweighted_pct : '—'}%).`
      : 'AI별 비교 데이터가 없어 계산할 수 없어요.';
    const cDesc = cIdx != null ? '표면별 최다 언급 대비 이 브랜드의 언급 비율을 가중 평균. 100%면 모든 표면에서 최다 언급.' : 'AI별 비교 데이터가 없어 계산할 수 없어요.';
    const sDesc = v.S != null ? `표면 답변의 50% 이상에서 언급된 표면 수: ${Math.round((v.S || 0) * (v.valid_surface_count || v.surface_count || 6))}/${v.valid_surface_count || v.surface_count} (기준 50%는 이 앱이 정한 값)` : '데이터 없음';
    const tDesc = v.T != null ? `비교 가능한 최근 ${v.weeks_used || 0}주 중 1위였던 주 수.` : '순위 이력이 없어 계산할 수 없어요.';

    const notes = [];
    (v.notes || []).forEach((n) => notes.push(n));
    if (v.surface_count) notes.push(`표면별 최다 언급은 최근 4주 언급 상위 ${p.matrix ? p.matrix.row_count : 50}개 브랜드(API limit=50) 기준입니다.`);
    if (p.history && p.history.weeks && p.history.weeks.length) {
      const vs = p.history.weeks.map((x) => x.methodology_version).filter(Boolean);
      const uniq = [...new Set(vs)];
      if (uniq.length > 1) notes.push(`이 흐름에는 방법론 ${uniq.join(' · ')} 구간이 포함되어 있습니다 (7.0은 4.x~6.x와 비교 가능).`);
    }

    return `
    <article class="receipt" aria-labelledby="recTitle">
      <header class="receipt-head">
        <div class="receipt-kicker">AI Cross-Check Receipt</div>
        <h1 class="receipt-cat" id="recTitle">${esc(cat.name_ko || cat.key)}</h1>
        <div class="receipt-meta">${esc(w.week_label || '')} · ${esc(w.week_start || '')} 측정 · 방법론 v${esc(w.methodology_version || '—')}${p.total_ranked ? ` · 전체 ${fmtInt(p.total_ranked)}개 브랜드` : ''}</div>
      </header>

      <div class="verdict">
        <div class="verdict-top">
          <span class="stamp g-${esc(code)}">${esc(v.label || '판정 보류')}</span>
          <span class="stamp-code">${esc(code)}</span>
        </div>
        <p class="verdict-headline">${esc(v.headline || '')}</p>
        <p class="verdict-summary">${esc(v.summary || '')}</p>
        ${leader ? `<div class="leader-line">
          <span class="leader-cap">이번 주 종합 1위</span>
          <span class="leader-name">${esc(leader.name)}</span>
          ${deltaChip(leader.delta, leader.previous_rank)}
        </div>` : ''}
      </div>

      ${v.code !== 'pending' ? `<div class="components">
        ${comp('V', '1위 지목률', '', vIdx, vIdx, vDesc)}
        ${comp('C', '근접 합의도', '', cIdx, cIdx, cDesc)}
        ${comp('S', '언급 확산도', '', sIdx, sIdx, sDesc)}
        ${comp('T', '4주 수성력', '', tIdx, tIdx, tDesc)}
      </div>
      <p class="metric-note">⚠︎ V·C·S·T와 등급은 이 앱이 만든 조합 지표이며 <strong>GenRank.com 점수가 아닙니다</strong>. 순위(1위·score)와 언급 횟수(mentions/trials)는 GenRank.com API 원문 값입니다.</p>` : ''}

      ${notes.length ? `<ul class="verdict-notes">${notes.map((n) => `<li>${esc(n)}</li>`).join('')}</ul>` : ''}

      <div class="receipt-foot">
        <span>출처: <a href="${esc(p.source_url || SOURCE_HOME)}" target="_blank" rel="noopener">GenRank.com</a></span>
        <span>AI 추천 빈도 기준 · 품질·판매 순위 아님</span>
      </div>
    </article>`;
  }

  function votesHtml(p) {
    const m = p.matrix;
    const v = p.verdict || {};
    if (!m || !v.per_surface || !v.per_surface.length) {
      return `<section class="sect" id="sect-votes">
        <div class="sect-head"><h2>6표 패널</h2><p class="sect-sub">AI 서비스별 최다 언급</p></div>
        <p class="sect-lead">이 카테고리는 AI별 비교 데이터(최근 4주 표본)가 아직 없어요. 순위와 4주 흐름만 보여드립니다.</p>
      </section>`;
    }
    const win = m.window || {};
    const cards = v.per_surface.map((s) => {
      const trials = s.trials || 0;
      const w = trials ? Math.min(100, Math.round((s.top_mentions / trials) * 100)) : 0;
      const badgeClass = s.is_leader_only_top ? 'voted' : (s.is_leader_top ? 'shared' : '');
      const badgeText = s.is_leader_only_top ? '종합 1위 지목'
        : (s.is_leader_top ? `공동 1위 지목(${s.top_tie_count}곳)` : '다른 이름을 1순위로');
      const topName = s.top_tie_count > 1 ? `공동: ${s.top_name}` : s.top_name;
      const leaderOnSurface = s.leader_inclusion != null ? Math.round(s.leader_inclusion * 100) : null;
      return `<div class="vote-card ${s.is_leader_top ? 'is-leader' : ''}">
        <div class="vote-top"><span class="vote-ai">${esc(s.name || s.model_id)}</span><span class="vote-w">가중 ${esc(s.weight_pct != null ? s.weight_pct + '%' : '—')}</span></div>
        <div class="vote-pick">${esc(topName || '—')}</div>
        <div class="vote-bar"><span style="width:${w}%"></span></div>
        <div class="vote-line">답변 ${fmtInt(trials)}개 중 <strong>${fmtInt(s.top_mentions)}개</strong> 언급 (${w}%)${s.top_tie_count > 1 ? ` · 공동 1위 ${s.top_tie_count}곳` : ''}</div>
        <div class="vote-line vote-leader-on-surface">종합 1위 ${esc((v.leader || {}).name || '')}: ${fmtInt(s.leader_mentions)}개(${leaderOnSurface != null ? leaderOnSurface + '%' : '—'})</div>
        <span class="vote-badge ${badgeClass}">${esc(badgeText)}</span>
      </div>`;
    }).join('');

    const trialsPer = v.per_surface[0] ? v.per_surface[0].trials : null;
    return `<section class="sect" id="sect-votes">
      <div class="sect-head">
        <h2>6표 패널</h2>
        <p class="sect-sub">최근 4주 (${esc(win.from_week || '—')} ~ ${esc(win.to_week || '—')}) · 표면별 답변 ${fmtInt(trialsPer)}개 기준 · 소표본</p>
      </div>
      <div class="vote-grid">${cards}</div>
      <p class="sect-note">‘종합 1위 지목’은 이 표면의 최다 언급이 이번 주 GenRank.com 종합 1위와 같다는 뜻입니다. 최다 언급이 같으면 공동 1위로 나눠 셉니다. 이 표는 최근 4주 언급 횟수이고, ‘이번 주 종합 1위’는 주간 순위입니다. 카테고리에는 함께 묶인 인접 품목이 포함될 수 있고, 같은 브랜드가 이름 표기에 따라 따로 집계될 수 있습니다.</p>
    </section>`;
  }

  function sparklineSvg(series, weeks) {
    const W = 132, H = 38, padX = 6, padY = 5;
    const pts = (series.points || []).slice(-4);
    const n = pts.length;
    if (!n) return '';
    const step = n > 1 ? (W - padX * 2) / (n - 1) : 0;
    const yFor = (rank) => {
      if (rank == null) return null;
      const clamped = Math.max(1, Math.min(10, rank));
      return padY + ((clamped - 1) / 9) * (H - padY * 2);
    };
    let out = '';
    let path = '';
    pts.forEach((pt, i) => {
      const x = padX + step * i;
      const y = yFor(pt.rank);
      if (y == null) { if (path) { out += `<path d="${path}" fill="none" stroke="#9a9488" stroke-width="2.2" stroke-linecap="round"/>`; path = ''; } return; }
      path += (path ? ' L' : 'M') + x.toFixed(1) + ' ' + y.toFixed(1);
    });
    if (path) out += `<path d="${path}" fill="none" stroke="#1f4d3f" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>`;
    pts.forEach((pt, i) => {
      const y = yFor(pt.rank);
      if (y == null) return;
      const x = padX + step * i;
      const isLast = i === n - 1;
      out += `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${isLast ? 3.4 : 2.4}" fill="${isLast ? '#1f4d3f' : '#fffdf8'}" stroke="#1f4d3f" stroke-width="1.8"/>`;
    });
    return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(series.name)} 4주 순위 흐름">${out}</svg>`;
  }

  function trendHtml(p) {
    const w = p.week || {};
    const rankings = p.rankings || [];
    const hist = p.history;
    if (!rankings.length) return '';
    const top5 = rankings.slice(0, 5);
    const rankRows = top5.map((r) => `
      <div class="rank-row">
        <span class="rank-no">${esc(r.rank)}</span>
        <span class="rank-name">${esc(r.name)}</span>
        ${rankDeltaHtml(r.delta, r.previous_rank)}
      </div>`).join('');

    let trendList = '';
    let legends = '';
    if (hist && hist.series && hist.series.length) {
      trendList = hist.series.slice(0, 5).map((s) => {
        const last = (s.points || [])[s.points.length - 1];
        return `<div class="trend-row">
          <span class="trend-name">${esc(s.name)}</span>
          <span class="trend-spark">${sparklineSvg(s, hist.weeks)}</span>
          <span class="trend-now">${last && last.rank != null ? '#' + esc(last.rank) : '—'}</span>
        </div>`;
      }).join('');
      const wks = (hist.weeks || []).slice(-4).map((x) => (x.week_start || '').slice(5).replace('-', '/'));
      legends = wks.length ? `<div class="trend-weeks"><span>최근 4주 좌→우: ${esc(wks[0])} → ${esc(wks[wks.length - 1])}</span></div>` : '';
    }

    return `<section class="sect" id="sect-trend">
      <div class="sect-head">
        <h2>4주 흐름</h2>
        <p class="sect-sub">이번 주 순위 (${esc(w.week_label || '')}, ${esc(w.week_start || '')}) 와 지난주 대비 변동 · 스파크라인은 최근 4주 주간 순위(1위가 위)</p>
      </div>
      <div class="rank-list">${rankRows}</div>
      ${trendList ? `<div class="trend-list">${trendList}</div>${legends}
      <p class="sect-note">스파크라인은 상위 5개 브랜드의 주간 순위입니다. 점이나 선이 끊긴 곳은 순위권 밖 또는 비교할 수 없는 방법론 구간입니다.</p>` : '<p class="sect-note">4주 순위 이력이 아직 없어요.</p>'}
    </section>`;
  }

  function citationsHtml(p) {
    const c = p.citations;
    if (!c) {
      return `<section class="sect" id="sect-cite">
        <div class="sect-head"><h2>근거 출처</h2><p class="sect-sub">이 순위를 만든 답변이 인용한 출처</p></div>
        <p class="sect-lead">이 주의 출처 인용 통계가 아직 없어요.</p>
      </section>`;
    }
    const tot = c.totals || { asked: 0, answers: 0, cited_answers: 0 };
    const citedPct = tot.answers ? Math.round((tot.cited_answers / tot.answers) * 100) : 0;
    const maxResp = Math.max(1, ...(c.domains || []).map((d) => d.responses || 0));
    const domainRows = (c.domains || []).slice(0, 5).map((d, i) => `
      <div class="cite-row">
        <span class="cite-no">${i + 1}</span>
        <span class="cite-domain">${esc(d.domain)}<span class="cite-type">${esc(d.type_label || TYPE_LABELS[d.type] || d.type)}</span></span>
        <span class="cite-count">${fmtInt(d.responses)}답변 · AI ${fmtInt(d.models)}곳</span>
        <span class="cite-bar"><span style="width:${Math.round((d.responses / maxResp) * 100)}%"></span></span>
      </div>`).join('');

    const typeChips = (c.types || []).filter((t) => t.responses > 0).map((t) =>
      `<span class="type-chip">${esc(t.label || TYPE_LABELS[t.type] || t.type)} ${fmtInt(t.responses)}</span>`).join('');

    const modelName = (mid) => {
      const s = (p.matrix && p.matrix.surfaces || []).find((x) => x.model_id === mid);
      return s ? s.name : mid;
    };
    const perModel = (c.top_by_model || []).map((t) => `
      <div class="cite-model-row">
        <span class="cite-model-name">${esc(modelName(t.model_id))}</span>
        <span class="cite-model-domain">${esc(t.domain)} <span class="cite-type">${esc(TYPE_LABELS[t.type] || t.type)}</span></span>
        <span class="cite-count">${fmtInt(t.responses)}/${fmtInt(t.answers)}</span>
      </div>`).join('');

    // "왜 갈렸나" — one factual sentence from per-model top sources
    let why = '';
    const tbm = c.top_by_model || [];
    if (tbm.length >= 2) {
      const a = tbm[0], b = tbm[1];
      if (a.domain !== b.domain) {
        why = `AI마다 가장 많이 읽은 곳이 달랐어요 — ${modelName(a.model_id)}는 ${a.domain}, ${modelName(b.model_id)}는 ${b.domain}을 가장 많이 인용했습니다.`;
      } else {
        why = `상위 AI들은 가장 많이 인용한 곳이 같았어요 — ${modelName(a.model_id)}·${modelName(b.model_id)} 모두 ${a.domain}을 가장 많이 인용했습니다.`;
      }
    }

    return `<section class="sect" id="sect-cite">
      <div class="sect-head">
        <h2>근거 출처</h2>
        <p class="sect-sub">${esc(c.week_start || '')} 주 · 이 카테고리 답변이 인용한 사이트</p>
      </div>
      <p class="sect-lead">이 순위를 만든 답변 <strong>${fmtInt(tot.answers)}개</strong> 중 <strong>${fmtInt(tot.cited_answers)}개(${citedPct}%)</strong>가 출처를 인용했어요. <span class="sect-sub">(표면에 보낸 질의 ${fmtInt(tot.asked)}개 · 표면별 답변을 모두 합친 수치)</span></p>
      <div class="cite-domains">${domainRows || '<p class="sect-sub">인용 도메인이 없어요.</p>'}</div>
      ${typeChips ? `<div class="cite-types" aria-label="출처 유형별 인용 답변 수">${typeChips}</div>` : ''}
      ${perModel ? `<div class="cite-per-model"><p class="sect-sub" style="margin:0 0 2px">AI별 최다 인용 도메인</p>${perModel}</div>` : ''}
      ${why ? `<p class="cite-why">${esc(why)}</p>` : ''}
      <p class="sect-note">‘인용 답변 수’는 그 AI 서비스의 답변 중 해당 출처를 한 번 이상 인용한 응답 수입니다. 유형은 GenRank.com이 분류한 9종 기준입니다.</p>
    </section>`;
  }

  function abHtml(p) {
    const m = p.matrix;
    if (!m || !m.rows || m.rows.length < 2) return '';
    const opts = m.rows.slice(0, 10).map((r, i) => `<option value="${i}">${i + 1}위 ${esc(r.name)}</option>`).join('');
    return `<section class="sect" id="sect-ab">
      <div class="sect-head">
        <h2>후보 맞대결</h2>
        <p class="sect-sub">두 후보를 고르면 6개 AI가 각각 누구를 더 많이 불렀는지 표면별로 맞대어 드려요. (최근 4주, 답변 ${fmtInt(m.rows[0].trials[0] || 0)}개/표면)</p>
      </div>
      <div class="ab-selects">
        <label class="sr-only" for="abA">후보 A</label>
        <select id="abA">${opts}</select>
        <span class="ab-vs">VS</span>
        <label class="sr-only" for="abB">후보 B</label>
        <select id="abB">${opts}</select>
      </div>
      <div id="abResult"></div>
    </section>`;
  }

  function renderAB() {
    const p = state.payload;
    if (!p || !p.matrix) return;
    const m = p.matrix;
    const aSel = $('#abA'), bSel = $('#abB'), out = $('#abResult');
    if (!aSel || !bSel || !out) return;
    const a = m.rows[Number(aSel.value)] || m.rows[0];
    const b = m.rows[Number(bSel.value)] || m.rows[1];
    const surfaces = m.surfaces || [];
    let aWins = 0, bWins = 0, ties = 0;
    const rowsHtml = surfaces.map((s, i) => {
      const am = (a.mentions || [])[i] || 0;
      const bm = (b.mentions || [])[i] || 0;
      const trials = (a.trials || [])[i] || 1;
      let win = 'tie';
      if (am > bm) { aWins++; win = 'a'; } else if (bm > am) { bWins++; win = 'b'; } else { ties++; }
      const winText = win === 'a' ? `${esc(a.name)} 우세` : win === 'b' ? `${esc(b.name)} 우세` : '동일';
      return `<div class="ab-row">
        <div class="ab-row-head"><span class="ab-ai">${esc(s.name || s.model_id)}</span><span class="ab-win">${winText}</span></div>
        <div class="ab-pair">
          <span class="ab-side ab-a"><span class="ab-name">${esc(a.name)}</span><span class="ab-mini-bar"><span style="width:${Math.min(100, Math.round((am / trials) * 100))}%"></span></span><span class="${win === 'a' ? 'ab-win-a' : ''}">${am}/${trials}</span></span>
          <span class="ab-side ab-b"><span class="ab-name">${esc(b.name)}</span><span class="ab-mini-bar"><span style="width:${Math.min(100, Math.round((bm / trials) * 100))}%"></span></span><span class="${win === 'b' ? 'ab-win-b' : ''}">${bm}/${trials}</span></span>
        </div>
      </div>`;
    }).join('');

    let summary;
    summary = `<span class="ab-win-a">${esc(a.name)}</span> 우세 ${aWins}개 표면 · <span class="ab-win-b">${esc(b.name)}</span> 우세 ${bWins}개 표면 · 동일 ${ties}개 표면`;

    out.innerHTML = `
      <p class="ab-summary">${summary}<small>${esc(a.name)}: 이번 주 ${esc(a.rank != null ? a.rank + '위' : '—')} · 4주 ${fmtInt(a.total && a.total.mentions)}회 언급 / ${esc(b.name)}: 이번 주 ${esc(b.rank != null ? b.rank + '위' : '—')} · 4주 ${fmtInt(b.total && b.total.mentions)}회 언급</small></p>
      <div class="ab-table">${rowsHtml}</div>
      <p class="sect-note">표면별 언급 횟수(최근 4주, 상위 ${m.row_count}개 브랜드 중) 비교입니다. AI 추천 빈도 기준이며 품질 순위가 아닙니다.</p>`;
  }

  function pasteHtml(p) {
    const m = p.matrix;
    if (!m || !m.all_names || m.all_names.length < 2) return '';
    return `<section class="sect" id="sect-paste">
      <div class="sect-head">
        <h2>내가 받은 답 대조</h2>
        <p class="sect-sub">다른 AI가 준 답을 붙여넣으면 이 카테고리의 상위 ${m.row_count}개 브랜드와 6개 AI의 표를 대조해 드려요. (브라우저 안에서만 처리되고 어디에도 저장되지 않아요)</p>
      </div>
      <div class="paste-box">
        <label class="sr-only" for="pasteInput">AI에게 받은 답 붙여넣기</label>
        <textarea id="pasteInput" class="paste-area" rows="4" placeholder="예: 아기침대는 도노도노, 꿈비, 이케아가 많이 추천됩니다…"></textarea>
        <div style="margin-top:8px"><button class="btn primary" type="button" id="pasteBtn">대조하기</button></div>
      </div>
      <div id="pasteResult" class="paste-result" aria-live="polite"></div>
    </section>`;
  }

  function runPasteCheck() {
    const p = state.payload;
    if (!p || !p.matrix) return;
    const input = $('#pasteInput');
    const out = $('#pasteResult');
    const text = (input.value || '').trim();
    if (!text) { out.innerHTML = '<p>답을 붙여넣어 주세요.</p>'; return; }
    const norm = text.toLowerCase();
    const names = p.matrix.all_names || [];
    const found = [];
    for (const name of names) {
      const idx = norm.indexOf(String(name).toLowerCase());
      if (idx >= 0) found.push({ name, idx, count: (norm.split(String(name).toLowerCase()).length - 1) });
    }
    found.sort((a, b) => a.idx - b.idx);
    if (!found.length) {
      out.innerHTML = '<p>이 답에서는 이 카테고리 상위 브랜드를 찾지 못했어요. 브랜드 이름이 답에 그대로 들어 있지 않을 수 있어요.</p>';
      return;
    }
    const first = found[0];
    const v = p.verdict || {};
    const leader = (v.leader || {}).name || '';
    const topSurfaces = (v.per_surface || []).filter((s) => String(s.top_name || '').split(' · ').map((x) => x.trim()).includes(first.name));
    const leadSurfaces = (v.per_surface || []).filter((s) => s.is_leader_top && String(s.top_name || '').split(' · ').map((x) => x.trim()).includes(first.name));
    let verdictLine = '';
    if (v.code === 'pending') {
      verdictLine = '이 카테고리는 AI별 비교 데이터가 아직 없어 판정을 보류합니다.';
    } else if (first.name === leader) {
      verdictLine = `${esc(first.name)}는 이번 주 GenRank.com 종합 1위예요. 6개 AI 중 ${topSurfaces.length}곳이 최다 언급으로 꼽았어요.`;
    } else {
      verdictLine = `${esc(first.name)}는 이번 주 종합 1위(${esc(leader)})가 아니에요. 6개 AI 중 ${topSurfaces.length}곳이 ${esc(first.name)}를 최다 언급으로 꼽았어요. 이번 주 종합 1위 ${esc(leader)}를 1순위로 꼽은 표면은 ${v.top_surface_count || 0}/${v.surface_count || 0}곳입니다.`;
    }
    out.innerHTML = `
      <div class="matched">${found.slice(0, 8).map((f) => `<span class="matched-chip">${esc(f.name)} ×${f.count}</span>`).join('')}</div>
      <div class="paste-verdict"><strong>가장 먼저 나온 이름: ${esc(first.name)}</strong><br>${verdictLine}</div>
      <p class="sect-note">이름이 정확히 들어 있는 상위 ${p.matrix.row_count}개 브랜드만 찾습니다. 답의 맥락·평가는 해석하지 않습니다.</p>`;
  }

  function shareHtml(p) {
    return `<section class="sect" id="sect-share">
      <div class="sect-head">
        <h2>영수증 이미지</h2>
        <p class="sect-sub">측정 주와 출처: GenRank.com이 이미지 안에 함께 들어갑니다. 저장하거나 공유해 보세요.</p>
      </div>
      <div class="receipt-preview"><canvas id="receiptCanvas" width="1080" height="1620" aria-label="공유용 교차검증 영수증 카드"></canvas></div>
      <div class="share-actions">
        <button class="btn primary" type="button" id="saveReceipt">이미지 저장</button>
        <button class="btn" type="button" id="shareReceipt">공유하기</button>
        <button class="btn" type="button" id="copyLink">링크 복사</button>
      </div>
    </section>`;
  }

  function revisitHtml(p) {
    const w = p.week || {};
    const meta = state.meta || {};
    const prev = findSeen(p.category.key);
    let change = '';
    if (prev && prev.week !== w.week_start && (prev.leader !== (p.verdict.leader || {}).name || prev.label !== p.verdict.label)) {
      change = `<div class="revisit-change"><strong>지난 방문(${esc(prev.week_label || prev.week)}) 이후 달라졌어요.</strong><br>
        종합 1위: ${esc(prev.leader || '—')} → ${esc((p.verdict.leader || {}).name || '—')}<br>
        판정: ${esc(prev.label || '—')} → ${esc(p.verdict.label || '—')}</div>`;
    }
    return `<section class="sect" id="sect-revisit">
      <div class="sect-head"><h2>다시 열 이유</h2><p class="sect-sub">GenRank.com 한국어 지수는 매주 새로 측정됩니다.</p></div>
      <div class="revisit-card">
        <div class="revisit-line"><span>이번 주 측정</span><span>${esc(w.week_label || '')} · ${esc(w.week_start || '')}</span></div>
        <div class="revisit-line"><span>방법론</span><span>v${esc(w.methodology_version || '—')}</span></div>
        <div class="revisit-line"><span>다음 갱신</span><span>매주 일요일 새 측정 주 시작 · 월요일 오전 스냅샷 갱신</span></div>
        <div class="revisit-line"><span>데이터</span><span>${p.total_ranked ? '상위 ' + Math.min(10, (p.rankings || []).length) + ' / ' + fmtInt(p.total_ranked) + '개 브랜드' : ''}</span></div>
        ${change}
      </div>
    </section>`;
  }

  function bindResultEvents(p) {
    const latestBtn = $('#latestBtn');
    if (latestBtn) {
      latestBtn.addEventListener('click', () => {
        updateUrl(p.category.key, state.metaWeek);
        openCategory(p.category.key, { push: false });
      });
    }
    const abA = $('#abA'), abB = $('#abB');
    if (abA && abB) {
      abB.value = '1';
      abA.value = '0';
      abA.addEventListener('change', renderAB);
      abB.addEventListener('change', renderAB);
      renderAB();
    }
    const pasteBtn = $('#pasteBtn');
    if (pasteBtn) pasteBtn.addEventListener('click', runPasteCheck);

    const canvas = $('#receiptCanvas');
    if (canvas) drawReceipt(canvas, p);

    const saveBtn = $('#saveReceipt');
    if (saveBtn) saveBtn.addEventListener('click', () => saveReceiptImage(p));
    const shareBtn = $('#shareReceipt');
    if (shareBtn) shareBtn.addEventListener('click', () => shareReceipt(p));
    const copyBtn = $('#copyLink');
    if (copyBtn) copyBtn.addEventListener('click', () => copyShareLink(p));
  }

  /* ------------------------------------------------------------------ */
  /* visit memory                                                       */
  /* ------------------------------------------------------------------ */

  function findSeen(key) {
    const all = readLS(LS.seen, {});
    return all && all[key] ? all[key] : null;
  }

  function rememberSeen(p) {
    const key = p.category.key;
    const all = readLS(LS.seen, {}) || {};
    all[key] = {
      week: p.week.week_start,
      week_label: p.week.week_label,
      label: (p.verdict || {}).label,
      code: (p.verdict || {}).code,
      leader: ((p.verdict || {}).leader || {}).name || null,
      ts: Date.now(),
    };
    writeLS(LS.seen, all);

    const recent = (readLS(LS.recent, []) || []).filter((x) => x.key !== key);
    recent.unshift({
      key,
      name_ko: p.category.name_ko,
      week: p.week.week_start,
      week_label: p.week.week_label,
      label: (p.verdict || {}).label,
      code: (p.verdict || {}).code || 'pending',
      leader: ((p.verdict || {}).leader || {}).name || null,
      ts: Date.now(),
    });
    writeLS(LS.recent, recent.slice(0, 20));
    renderRecent();
  }

  /* ------------------------------------------------------------------ */
  /* receipt canvas                                                     */
  /* ------------------------------------------------------------------ */

  function truncate(ctx, text, maxWidth) {
    let t = String(text == null ? '' : text);
    if (ctx.measureText(t).width <= maxWidth) return t;
    while (t.length > 1 && ctx.measureText(t + '…').width > maxWidth) t = t.slice(0, -1);
    return t + '…';
  }

  function wrapLines(ctx, text, maxWidth) {
    const words = String(text == null ? '' : text).split(/\s+/).filter(Boolean);
    const lines = [];
    let cur = '';
    for (const w of words) {
      const test = cur ? cur + ' ' + w : w;
      if (ctx.measureText(test).width <= maxWidth || !cur) cur = test;
      else { lines.push(cur); cur = w; }
    }
    if (cur) lines.push(cur);
    return lines;
  }

  function drawLines(ctx, lines, x, y, lineHeight) {
    for (const line of lines) { ctx.fillText(line, x, y); y += lineHeight; }
    return y;
  }

  function roundRect(ctx, x, y, w, h, r) {
    ctx.beginPath();
    ctx.moveTo(x + r, y);
    ctx.arcTo(x + w, y, x + w, y + h, r);
    ctx.arcTo(x + w, y + h, x, y + h, r);
    ctx.arcTo(x, y + h, x, y, r);
    ctx.arcTo(x, y, x + w, y, r);
    ctx.closePath();
  }

  function drawReceipt(canvas, p) {
    const W = canvas.width, H = canvas.height;
    const ctx = canvas.getContext('2d');
    const v = p.verdict || {};
    const cat = p.category || {};
    const w = p.week || {};
    const FONT = 'system-ui, -apple-system, "Apple SD Gothic Neo", "Noto Sans KR", "Malgun Gothic", sans-serif';
    const color = GRADE_COLORS[v.code] || GRADE_COLORS.pending;

    ctx.fillStyle = '#fffdf8';
    ctx.fillRect(0, 0, W, H);

    // top perforation
    ctx.fillStyle = '#1b1a17';
    for (let x = 0; x < W; x += 36) ctx.fillRect(x, 0, 20, 10);

    const M = 64;
    let y = 124;

    ctx.textAlign = 'left';
    ctx.fillStyle = '#6f695e';
    ctx.font = `800 32px ${FONT}`;
    ctx.fillText('AI 교차검증 영수증', M, y);
    ctx.textAlign = 'right';
    ctx.font = `700 28px ${FONT}`;
    ctx.fillText(`${w.week_label || ''} · ${w.week_start || ''}`, W - M, y);
    ctx.textAlign = 'left';

    y += 86;
    ctx.fillStyle = '#1b1a17';
    ctx.font = `900 64px ${FONT}`;
    const catLines = wrapLines(ctx, cat.name_ko || cat.key || '', W - M * 2);
    y = drawLines(ctx, catLines.slice(0, 2), M, y, 74);

    y += 6;
    // grade stamp
    ctx.font = `900 54px ${FONT}`;
    const label = v.label || '판정 보류';
    const tw = ctx.measureText(label).width;
    ctx.strokeStyle = color;
    ctx.lineWidth = 6;
    roundRect(ctx, M, y, tw + 60, 98, 16);
    ctx.stroke();
    ctx.fillStyle = color;
    ctx.fillText(label, M + 30, y + 68);
    y += 98 + 46;

    ctx.fillStyle = '#1b1a17';
    ctx.font = `800 46px ${FONT}`;
    const hLines = wrapLines(ctx, v.headline || '', W - M * 2);
    y = drawLines(ctx, hLines.slice(0, 2), M, y, 58);

    y += 4;
    ctx.fillStyle = '#3d3a34';
    ctx.font = `500 30px ${FONT}`;
    const sLines = wrapLines(ctx, v.summary || '', W - M * 2);
    y = drawLines(ctx, sLines.slice(0, 3), M, y, 42);

    y += 14;
    ctx.fillStyle = '#6f695e';
    ctx.font = `700 26px ${FONT}`;
    ctx.fillText('이번 주 종합 1위', M, y);
    y += 88;
    ctx.fillStyle = '#1b1a17';
    ctx.font = `900 84px ${FONT}`;
    ctx.fillText(truncate(ctx, (v.leader || {}).name || '—', W - M * 2), M, y);

    y += 34;
    // dashed divider
    ctx.strokeStyle = '#d3cabb';
    ctx.lineWidth = 3;
    ctx.setLineDash([12, 10]);
    ctx.beginPath(); ctx.moveTo(M, y); ctx.lineTo(W - M, y); ctx.stroke();
    ctx.setLineDash([]);
    y += 58;

    // 6 votes table
    ctx.fillStyle = '#1b1a17';
    ctx.font = `800 34px ${FONT}`;
    ctx.fillText('6표 패널', M, y);
    ctx.fillStyle = '#6f695e';
    ctx.font = `600 24px ${FONT}`;
    const win = (p.matrix && p.matrix.window) || {};
    ctx.fillText(`최근 4주 ${win.from_week || ''} ~ ${win.to_week || ''}`, M + 170, y);
    y += 46;

    // table header
    ctx.font = `700 22px ${FONT}`;
    ctx.fillStyle = '#9a9488';
    ctx.fillText('AI 서비스', M, y);
    ctx.fillText('최다 언급', 400, y);
    ctx.textAlign = 'right';
    ctx.fillText('언급/답변', 860, y);
    ctx.fillText('가중', W - M, y);
    ctx.textAlign = 'left';
    y += 14;

    const ps = v.per_surface || [];
    ps.slice(0, 6).forEach((s) => {
      y += 60;
      const topName = s.top_tie_count > 1 ? '공동 ' + (s.top_name || '').split(' · ')[0] + ` +${s.top_tie_count - 1}` : (s.top_name || '—');
      ctx.font = `700 30px ${FONT}`;
      ctx.fillStyle = '#1b1a17';
      ctx.fillText(truncate(ctx, s.name || s.model_id || '', 300), M, y);
      ctx.fillStyle = s.is_leader_top ? color : '#1b1a17';
      ctx.fillText(truncate(ctx, topName, 400), 400, y);
      ctx.fillStyle = '#3d3a34';
      ctx.font = `600 28px ${FONT}`;
      ctx.textAlign = 'right';
      ctx.fillText(`${s.top_mentions}/${s.trials}`, 860, y);
      ctx.fillStyle = '#6f695e';
      ctx.fillText(`${s.weight_pct != null ? s.weight_pct : '—'}%`, W - M, y);
      ctx.textAlign = 'left';
    });
    if (!ps.length) {
      y += 60;
      ctx.fillStyle = '#6f695e';
      ctx.font = `600 28px ${FONT}`;
      ctx.fillText('AI별 비교 데이터가 아직 없어 판정을 보류합니다.', M, y);
    }

    y += 36;
    ctx.strokeStyle = '#d3cabb';
    ctx.setLineDash([12, 10]);
    ctx.beginPath(); ctx.moveTo(M, y); ctx.lineTo(W - M, y); ctx.stroke();
    ctx.setLineDash([]);
    y += 54;

    // metrics line
    ctx.fillStyle = '#1b1a17';
    ctx.font = `700 28px ${FONT}`;
    const metric = `V ${v.V_pct != null ? v.V_pct + '%' : '—'} · C ${v.C_pct != null ? v.C_pct + '%' : '—'} · S ${v.S_pct != null ? v.S_pct + '%' : '—'} · T ${v.T_pct != null ? v.T_pct + '%' : '—'}`;
    ctx.fillText(metric, M, y);
    y += 44;
    ctx.fillStyle = '#6f695e';
    ctx.font = `600 24px ${FONT}`;
    ctx.fillText('V·C·S·T와 등급은 이 앱의 자체 조합 지표 (GenRank.com 점수 아님) · 가중치: GenRank.com /models', M, y);

    y += 42;
    ctx.font = `800 26px ${FONT}`;
    ctx.fillStyle = '#1b1a17';
    ctx.fillText('출처: GenRank.com · genrank.com/ko-kr/c/' + (cat.key || ''), M, y);
    y += 38;
    ctx.font = `600 24px ${FONT}`;
    ctx.fillStyle = '#6f695e';
    ctx.fillText(`측정 주 ${w.week_label || ''} (week_start ${w.week_start || ''}) · 방법론 v${w.methodology_version || '—'}`, M, y);
    y += 34;
    ctx.fillText('AI 추천 빈도 기준 · 품질·판매 순위 아님', M, y);
    y += 34;

    const shareUrl = `${APP_URL()}?key=${encodeURIComponent(cat.key || '')}&w=${encodeURIComponent(w.week_start || '')}`;
    ctx.fillStyle = '#1f4d3f';
    ctx.font = `700 24px ${FONT}`;
    ctx.fillText(truncate(ctx, shareUrl.replace(/^https?:\/\//, ''), W - M * 2), M, y);

    // bottom perforation
    ctx.fillStyle = '#1b1a17';
    for (let x = 0; x < W; x += 36) ctx.fillRect(x, H - 10, 20, 10);
  }

  function canvasToBlob(canvas) {
    return new Promise((resolve) => {
      if (canvas.toBlob) canvas.toBlob((blob) => resolve(blob), 'image/png');
      else resolve(null);
    });
  }

  async function saveReceiptImage(p) {
    const canvas = $('#receiptCanvas');
    if (!canvas) return;
    const blob = await canvasToBlob(canvas);
    if (!blob) { toast('이미지 저장을 지원하지 않는 브라우저예요'); return; }
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `crosscheck-receipt-${p.category.key}-${p.week.week_start}.png`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 4000);
    toast('영수증 이미지를 저장했어요');
  }

  function shareUrlFor(p) {
    return `${APP_URL()}?key=${encodeURIComponent(p.category.key)}&w=${encodeURIComponent(p.week.week_start)}`;
  }

  async function shareReceipt(p) {
    const canvas = $('#receiptCanvas');
    const url = shareUrlFor(p);
    try {
      if (canvas && navigator.canShare && navigator.share) {
        const blob = await canvasToBlob(canvas);
        if (blob) {
          const file = new File([blob], `crosscheck-receipt-${p.category.key}.png`, { type: 'image/png' });
          if (navigator.canShare({ files: [file] })) {
            await navigator.share({ files: [file], title: `AI 교차검증 영수증 · ${p.category.name_ko}`, text: (p.verdict || {}).headline || '', url });
            return;
          }
        }
      }
      if (navigator.share) {
        await navigator.share({ title: `AI 교차검증 영수증 · ${p.category.name_ko}`, text: (p.verdict || {}).headline || '', url });
        return;
      }
    } catch (e) {
      if (e && e.name === 'AbortError') return;
    }
    await copyShareLink(p);
  }

  async function copyShareLink(p) {
    const url = shareUrlFor(p);
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        await navigator.clipboard.writeText(url);
        toast('공유 링크를 복사했어요');
        return;
      }
    } catch (e) { /* fall through */ }
    const ta = document.createElement('textarea');
    ta.value = url;
    ta.style.position = 'fixed'; ta.style.opacity = '0';
    document.body.appendChild(ta);
    ta.select();
    try { document.execCommand('copy'); toast('공유 링크를 복사했어요'); }
    catch (e) { toast(url); }
    ta.remove();
  }
})();
