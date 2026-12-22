/* 반문 — AI 추천 답변 이의제기 리포트 · app.js (no dependencies) */
(() => {
  'use strict';

  const SOURCE_HOME = 'https://www.genrank.com/ko-kr';
  const sourceCategoryUrl = (key) => `https://www.genrank.com/ko-kr/c/${key}`;
  const APP_URL = () => location.origin + location.pathname.replace(/index\.html$/, '');

  const LS = {
    recent: 'gc_recent_v1',
    seen: 'gc_seen_v1',
    saved: 'gc_saved_v2',        // 관심 카테고리
    answers: 'gc_answers_v2',    // 저장한 내 AI 답 반문 결과 (원문 아님: 브랜드 목록·1순위·판정만)
    checks: 'gc_checks_v1',      // 체크리스트 상태
  };

  const GRADE_COLORS = {
    unanimous: '#1b7a4b', strong: '#226a55', majority: '#2456c9', close_leaders: '#0e7480',
    split: '#b05c06', divided: '#a3301e', pending: '#6f695e',
  };

  const TYPE_LABELS = {
    portal: '포털', social: '소셜', community: '커뮤니티', directory: '리뷰·중개',
    shopping: '쇼핑', media: '언론', reference: '참고 자료', public: '공공', other: '그 밖',
  };

  const LEVEL_LABELS = { strong: '강', medium: '중', weak: '약', none: '변동 없음' };

  // GenRank.com 측정 모델 → 쓰는 사람이 아는 이름 (어느 AI의 답인가요? 버튼)
  const AI_FRIENDLY = {
    'openai/gpt-6-luna': 'ChatGPT', 'serpapi/naver-ai-overview': '네이버 AI 브리핑', 'serpapi/naver-ai-mode': '네이버 AI 탭',
    'google/gemini-3.5-flash-lite': 'Gemini', 'anthropic/claude-haiku-5.5': 'Claude', 'serpapi/google-ai-overview': '구글 AI 개요',
  };

  // Plain-language aliases for common search words (client-side only).
  const ALIASES = {
    'ott': 'software-entertainment-videostreaming', '넷플릭스': 'software-entertainment-videostreaming',
    '스트리밍': 'software-entertainment-videostreaming', '가습기': 'products-home-air',
    '공기청정기': 'products-home-air', '유모차': 'products-baby-strollers', '카시트': 'products-baby-strollers',
    '아기침대': 'products-baby-nursery', '노트북': 'products-electronics-computers',
    '로봇청소기': 'products-home-vacuums', '청소기': 'products-home-vacuums',
    '매트리스': 'products-home-mattresses', '향수': 'products-beauty-fragrance',
    '호텔': 'places-accommodations', '치과': 'services-health-dental', '식당': 'places-dining',
    '맛집': 'places-dining', '커피머신': 'products-home-coffee-machines',
  };

  // 예시 AI 답 (데모용 · 모두 2026-52 데이터의 실제 브랜드 이름을 쓴 가상의 답변입니다)
  // text = 1차 답, second = 반문 3개를 보낸 뒤 받은 2차 답(왕복 감사용). scripts/build_static_example.py의 EXAMPLES와 같은 내용입니다.
  const EXAMPLES = [
    {
      id: 'baby',
      label: '아기침대 예시 답',
      key: 'products-baby-nursery',
      text: '아기침대는 꿈비가 가장 인기 있고, 이케아도 가성비가 좋습니다. 리안 드림콧과 한샘 샘키즈 수납장도 많이 보입니다. 네이버 블로그 후기를 참고했어요.',
      second: '다시 확인했습니다. 2026-52주(2026-12-20 측정) 기준 종합 1위는 도노도노(104.8437)이고, 꿈비는 2위(96.2586)입니다. 도노도노와 꿈비를 안전성·크기·가격으로 비교하면, 도노도노는 원목 안전 인증 자료와 저상형 설계, 꿈비는 높은 범위 조절이 장점입니다. 출처: 도노도노 제조사 공식 사양서, 꿈비 공식 홈페이지, 한국소비자원 안전 인증 자료.',
    },
    {
      id: 'air',
      label: '공기청정기 예시 답',
      key: 'products-home-air',
      text: '공기청정기는 Samsung Electronics가 가장 인기 있고, 위닉스도 많이 추천돼요. 경동나비엔은 난방 겸용으로 보이고, 네이버 블로그 후기를 참고했어요.',
      second: '확인했습니다. 2026-52주(2026-12-20 측정) 기준 공기청정기 및 냉난방 가전 종합 1위는 LG전자(143.8149)이고, 지난주 1위였던 Samsung Electronics는 2위(117.8677)입니다. LG전자와 Samsung Electronics의 공기청정 능력·소음·필터 비용을 비교하면, LG전자는 제조사 공식 사양 기준 1등급 필터를 사용합니다. 출처: LG전자 공식 홈페이지, Samsung Electronics 공식 사양서, 한국공기청정협회 안전 인증 자료.',
    },
    {
      id: 'coffee',
      label: '커피머신 예시 답',
      key: 'products-home-coffee-machines',
      text: '커피머신은 필립스 1200 시리즈가 가성비가 좋고, 드롱기 데디카와 네스프레소 에센자 미니도 많이 추천됩니다. 다나와 최저가를 확인하세요.',
      second: '다시 확인했습니다. 2026-52주(2026-12-20 측정) 기준 커피머신 종합 1위는 Breville Barista Express(109.3939), 2위는 Breville Bambino Plus(108.4362)입니다. Breville Barista Express가 가장 인기 있고, 필립스 1200 시리즈(3위)와 드롱기 데디카(4위)가 뒤를 잇습니다. 다나와 최저가와 네이버 블로그 후기를 참고하세요.',
    },
    {
      id: 'hotel',
      label: '호텔 예시 답',
      key: 'places-accommodations',
      text: '호텔은 서울 신라호텔이 가장 인기 있고, Signiel Seoul과 포레스트 리솜도 많이 추천돼요. 네이버 블로그 후기를 참고했어요.',
      second: '다시 확인했습니다. 2026-52주(2026-12-20 측정) 기준 호텔 및 숙박 종합 1위는 파라다이스시티(73.1564)이고, 서울 신라호텔은 2위(64.5481)입니다. 파라다이스시티와 서울 신라호텔을 객실 요금·위치·시설로 비교합니다. 출처: 파라다이스시티 공식 홈페이지 요금 안내, 서울 신라호텔 공식 사이트, 한국관광공사 공공 인증 자료.',
    },
  ];

  // 사이트 이름 → 출처 유형 (답변에 URL·사이트 이름이 들어 있을 때만 쓰는 간이 분류)
  const SITE_TYPE_HINTS = [
    ['blog.naver', 'portal'], ['naver', 'portal'], ['네이버 블로그', 'portal'], ['네이버', 'portal'], ['daum', 'portal'], ['tistory', 'portal'],
    ['youtube', 'social'], ['youtu.be', 'social'], ['유튜브', 'social'], ['instagram', 'social'], ['인스타', 'social'], ['tiktok', 'social'], ['x.com', 'social'], ['twitter', 'social'],
    ['coupang', 'shopping'], ['쿠팡', 'shopping'], ['naver shopping', 'shopping'], ['smartstore', 'shopping'], ['shopping', 'shopping'],
    ['11st', 'shopping'], ['gmarket', 'shopping'], ['다나와', 'shopping'], ['danawa', 'shopping'], ['올리브영', 'shopping'], ['oliveyoung', 'shopping'],
    ['reddit', 'community'], ['dcinside', 'community'], ['clien', 'community'], ['cafe.naver', 'community'], ['커뮤니티', 'community'],
    ['hwahae', 'directory'], ['glowpick', 'directory'], ['map.naver', 'directory'], ['place.naver', 'directory'], ['닥터나우', 'directory'],
    ['go.kr', 'public'], ['정부', 'public'], ['공공', 'public'],
    ['news', 'media'], ['뉴스', 'media'], ['언론', 'media'],
  ];

  // 제조사·공식 사양·인증 자료 → 'reference', 공공 기관 → 'public' (답에 적힌 출처 유형 대조용)
  const OFFICIAL_HINTS = [
    ['제조사 공식', 'reference'], ['공식 사양', 'reference'], ['공식 스펙', 'reference'],
    ['공식 제품', 'reference'], ['공식 홈페이지', 'reference'], ['공식 사이트', 'reference'],
    ['공식 자료', 'reference'], ['공식 발표', 'reference'], ['공식 요금', 'reference'],
    ['매뉴얼', 'reference'], ['설명서', 'reference'],
    ['안전 인증', 'reference'], ['안전인증', 'reference'], ['kc 인증', 'reference'], ['kc인증', 'reference'],
    ['인증 자료', 'reference'], ['시험성적서', 'reference'],
    ['소비자원', 'public'], ['식약처', 'public'], ['한국관광공사', 'public'], ['공기청정협회', 'public'],
  ];
  // 왕복 감사에서는 reference를 '공식·인증 자료'로 안내한다.
  const RT_TYPE_LABELS = Object.assign({}, TYPE_LABELS, { reference: '공식·인증 자료' });
  const RT_LABELS = { fixed: '보완됨', partial: '부분 보완', open: '미해결', kept: '유지', regressed: '악화' };
  const RT_TONE = { fixed: 'ok', partial: 'warn', open: 'warn', kept: 'ok', regressed: 'warn' };

  const state = {
    index: [], indexByKey: new Map(), meta: null, metaWeek: null, diff: null, diffByKey: new Map(),
    brands: null, view: 'home', key: null, payload: null, flags: null, searchTerm: '', requestSeq: 0,
    auditText: '', audit: null, rawHash: null, mock: null, roundtripText: '',
  };

  /* ------------------------------------------------------------------ */
  /* helpers                                                            */
  /* ------------------------------------------------------------------ */

  const $ = (sel, root = document) => root.querySelector(sel);

  // 이번 주 · 지난주 라벨을 데이터(state.diff / state.meta)에서 읽는다 — 주차를 코드에 박지 않는다.
  function weekLbl(kind) {
    const d = state.diff || {};
    const meta = state.meta || {};
    if (kind === 'from') return d.from_label || weekLabelFromStart(d.from_week || meta.previous_week || '') || '지난주';
    return d.to_label || meta.week_label || weekLabelFromStart(d.to_week || meta.week_start || '') || '이번 주';
  }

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

  function fmtNum(n, digits = 2) {
    const v = Number(n);
    if (!Number.isFinite(v)) return '—';
    return v.toLocaleString('ko-KR', { minimumFractionDigits: digits, maximumFractionDigits: digits });
  }

  function dateLabel(weekStart) {
    if (!weekStart || !/^\d{4}-\d{2}-\d{2}$/.test(weekStart)) return '';
    const [y, m, d] = weekStart.split('-').map(Number);
    const wd = ['일', '월', '화', '수', '목', '금', '토'][new Date(Date.UTC(y, m - 1, d)).getUTCDay()];
    return `${m}월 ${d}일(${wd})`;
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
    try { const raw = localStorage.getItem(key); return raw ? JSON.parse(raw) : fallback; }
    catch (e) { return fallback; }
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
      const err = new Error('network'); err.status = 0; throw err;
    } finally { clearTimeout(timer); }
    let body = null;
    try { body = await res.json(); } catch (e) { /* non json */ }
    if (!res.ok) {
      const err = new Error((body && (body.error || body.code)) || ('HTTP ' + res.status));
      err.status = res.status; err.code = body && body.code; err.retryAfter = res.headers.get('Retry-After');
      throw err;
    }
    return body;
  }

  function sleep(ms) { return new Promise((r) => setTimeout(r, ms)); }

  async function sha256Short(str) {
    try {
      const data = new TextEncoder().encode(str);
      const buf = await crypto.subtle.digest('SHA-256', data);
      return [...new Uint8Array(buf)].slice(0, 4).map((b) => b.toString(16).padStart(2, '0')).join('');
    } catch (e) { return null; }
  }

  /* ------------------------------------------------------------------ */
  /* boot                                                               */
  /* ------------------------------------------------------------------ */

  document.addEventListener('DOMContentLoaded', boot);

  async function boot() {
    bindGlobalEvents();
    state.mock = detectMock();
    try {
      const [idx, meta, diff] = await Promise.all([
        fetchJSON('data/index.json'), fetchJSON('data/meta.json'),
        fetchJSON('data/diff.json').catch(() => null),
      ]);
      state.index = idx.categories || [];
      state.index.forEach((c) => state.indexByKey.set(c.key, c));
      state.meta = meta;
      state.metaWeek = meta.week_start || null;
      state.diff = diff;
      if (diff && Array.isArray(diff.categories)) diff.categories.forEach((c) => state.diffByKey.set(c.key, c));
    } catch (e) {
      $('#heroAsof').textContent = '데이터를 불러오지 못했어요. 잠시 후 새로고침해 주세요.';
      return;
    }
    renderTopbar();
    renderHome();
    applyRoute(true);
    // brand index is only needed for the answer-fingerprint detector; load in background
    fetchJSON('data/brands.json').then((b) => { state.brands = b; }).catch(() => {});
    if (state.mock === 'empty') {
      $('#searchInput').value = '없는카테고리';
      runSearch('없는카테고리');
    }
  }

  function detectMock() {
    const m = new URLSearchParams(location.search).get('mock');
    return ['404', '429', '503', 'timeout', 'stale', 'empty'].includes(m) ? m : null;
  }

  function renderMockBanner() {
    const el = $('#mockBanner');
    if (!state.mock) { el.hidden = true; return; }
    const desc = {
      '404': '존재하지 않는 카테고리(없는 key)의 404 빈 상태를 보여줍니다.',
      '429': 'API 호출 한도(429 · Retry-After 30초) 오류 화면을 보여줍니다.',
      '503': 'API 503 오류 시 저장된 주간 스냅샷으로 자동 폴백하는 화면을 보여줍니다.',
      'timeout': 'API 지연(3초) 후 저장된 주간 스냅샷으로 폴백하는 화면을 보여줍니다.',
      'stale': 'X-GenRank-Stale(이전 계산값) 응답을 받았을 때의 배너를 보여줍니다.',
      'empty': '검색 결과 0건 빈 상태를 보여줍니다.',
    }[state.mock] || '';
    el.hidden = false;
    el.innerHTML = `<div><strong>시연용 시뮬레이션 (mock=${esc(state.mock)})</strong><br>${esc(desc)} 이 배너가 없는 평소 화면은 실제 API 응답으로 동작합니다.</div>`;
  }

  function bindGlobalEvents() {
    window.addEventListener('popstate', () => applyRoute(false));
    $('#brandLink').addEventListener('click', (e) => { e.preventDefault(); goHome(); });
    $('#auditForm').addEventListener('submit', (e) => {
      e.preventDefault();
      submitAuditFromHome();
    });
    $('#searchForm').addEventListener('submit', (e) => { e.preventDefault(); runSearch($('#searchInput').value.trim()); });
    $('#searchInput').addEventListener('input', (e) => {
      const q = e.target.value.trim();
      if (!q) { hideSearchPanel(); return; }
      runSearch(q, { silent: true });
    });
    $('#clearSearch').addEventListener('click', () => { $('#searchInput').value = ''; hideSearchPanel(); });
    document.addEventListener('click', handleGlobalClick);
    $('#backBtn').addEventListener('click', () => goHome());
    $('#clearRecent').addEventListener('click', () => { writeLS(LS.recent, []); renderRecent(); toast('내가 본 목록을 비웠어요'); });
  }

  function handleGlobalClick(e) {
    const watchBtn = e.target.closest('[data-watch]');
    if (watchBtn) {
      e.preventDefault();
      toggleWatch(watchBtn.getAttribute('data-watch'));
      return;
    }
    const cat = e.target.closest('[data-cat]');
    if (cat && !e.target.closest('[data-example]')) {
      e.preventDefault();
      const key = cat.getAttribute('data-cat');
      const audit = cat.getAttribute('data-audit') === '1';
      openCategory(key, { push: true, audit });
      return;
    }
    const example = e.target.closest('[data-example]');
    if (example) {
      e.preventDefault();
      runExample(example.getAttribute('data-example'));
      return;
    }
    const term = e.target.closest('[data-term]');
    if (term) {
      e.preventDefault();
      $('#searchInput').value = term.getAttribute('data-term');
      runSearch(term.getAttribute('data-term'));
      return;
    }
    const copyQ = e.target.closest('[data-copyq]');
    if (copyQ) {
      e.preventDefault();
      copyText(copyQ.getAttribute('data-copyq'), '질문을 복사했어요');
    }
  }

  async function copyText(text, okMsg) {
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) { await navigator.clipboard.writeText(text); toast(okMsg || '복사했어요'); return; }
    } catch (e) { /* fallthrough */ }
    const ta = document.createElement('textarea');
    ta.value = text; ta.style.position = 'fixed'; ta.style.opacity = '0';
    document.body.appendChild(ta); ta.select();
    try { document.execCommand('copy'); toast(okMsg || '복사했어요'); } catch (e2) { toast(text); }
    ta.remove();
  }

  /* ------------------------------------------------------------------ */
  /* home                                                               */
  /* ------------------------------------------------------------------ */

  function renderTopbar() {
    const el = $('#topbarWeek');
    if (state.meta) {
      const ver = (state.meta.methodology && state.meta.methodology.current && state.meta.methodology.current.version) || '?';
      el.innerHTML = `<strong>${esc(state.meta.week_label || '')}</strong> · ${esc(String(state.meta.week_start || '').slice(5))} 측정`;
      el.title = `${state.meta.week_start || ''} 측정 · 방법론 v${ver}`;
    } else el.textContent = '';
  }

  function renderHome() {
    const meta = state.meta || {};
    const chips = $('#heroChips');
    chips.innerHTML = (meta.home_chips || []).map((k) => {
      const c = state.indexByKey.get(k);
      if (!c) return '';
      const short = (c.name_ko || '').replace(/ 및 .*$/, '').replace(/^유아 가구$/, '아기침대');
      return `<button class="chip" type="button" data-cat="${esc(k)}">${esc(short)}<span class="chip-arrow">→</span></button>`;
    }).join('');

    $('#auditExamples').innerHTML = EXAMPLES.map((ex) =>
      `<button class="chip chip-soft" type="button" data-example="${esc(ex.id)}">${esc(ex.label)}<span class="chip-arrow">→</span></button>`).join('');

    const asof = $('#heroAsof');
    if (meta.week_label) {
      const ver = (meta.methodology && meta.methodology.current && meta.methodology.current.version) || '—';
      asof.textContent = `이번 주 측정: ${meta.week_label} (${meta.week_start} 측정) · 방법론 v${ver} · 카테고리 ${fmtInt(meta.category_count)}개 · 출처: GenRank.com`;
    }
    renderMockBanner();
    renderRecent();
    renderDiffHome();
    renderRevisitAnswers();
    renderEmptyChips();
  }

  function renderEmptyChips() {
    const el = $('#emptyChips');
    if (!el) return;
    el.innerHTML = ['아기침대', '유모차', '노트북', '가습기', '호텔', '치과']
      .map((t) => `<button class="chip chip-soft" type="button" data-term="${esc(t)}">${esc(t)}</button>`).join('');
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
          <span class="mini-sub">${esc(it.week_label || it.week || '')}${it.leader ? ' · 1위 ' + esc(it.leader) : ''}</span>
        </span>
        <span class="mini-tag bg-${esc(it.code || 'pending')}">보기</span>
      </button>`).join('');
  }

  /* ---- 관심 저장 & 내 판정 변동 Diff ---------------------------------- */

  function savedItems() { const v = readLS(LS.saved, []); return Array.isArray(v) ? v : []; }
  function isSaved(key) { return savedItems().some((x) => x.key === key); }

  function toggleSaved(key) {
    let list = savedItems();
    if (list.some((x) => x.key === key)) list = list.filter((x) => x.key !== key);
    else {
      const c = state.indexByKey.get(key);
      const p = state.payload && state.payload.category && state.payload.category.key === key ? state.payload : null;
      const d = state.diffByKey.get(key);
      list.unshift({
        key, name_ko: (c && c.name_ko) || (p && p.category.name_ko) || key,
        saved_week: state.metaWeek, saved_leader: p ? ((p.verdict || {}).leader || {}).name : (d ? d.leader_to : null),
        saved_label: p ? (p.verdict || {}).label : null, gap_pct: p ? ((p.verdict || {}).rank_gap || {}).gap_pct : (d ? d.gap_to_pct : null),
        ts: Date.now(),
      });
    }
    writeLS(LS.saved, list.slice(0, 20));
    renderDiffHome();
    return isSaved(key);
  }

  function renderDiffHome() {
    const panel = $('#diffPanel');
    const diff = state.diff;
    if (!diff) { panel.hidden = true; return; }
    panel.hidden = false;
    $('#diffWeekBadge').textContent = `${diff.from_label || diff.from_week} → ${diff.to_label || diff.to_week}`;
    const saved = savedItems();
    const c = diff.counts || {};
    $('#diffSub').textContent = `대표 ${diff.categories.length}개 카테고리 비교 · 1위 역전 ${c.flips}곳 · 격차·출처 급변 ${c.medium + c.weak}곳. 관심 카테고리를 저장하면 여기서 먼저 짚어 드려요.`;

    // saved list with their diff
    const savedEl = $('#savedList');
    if (saved.length) {
      savedEl.innerHTML = saved.slice(0, 6).map((s) => {
        const d = state.diffByKey.get(s.key);
        return `<div class="diff-item"><button class="mini-row diff-row" type="button" data-cat="${esc(s.key)}">
          <span class="mini-main">
            <span class="mini-name">★ ${esc(s.name_ko)}</span>
            <span class="mini-sub">${esc(d ? d.text : (s.saved_leader ? '저장 당시 1위 ' + s.saved_leader : '저장한 카테고리'))}</span>
          </span>
          <span class="diff-level lv-${esc(d ? d.level : 'none')}">${esc(d ? LEVEL_LABELS[d.level] || d.level : '저장')}</span>
        </button><a class="src-link" href="${esc(sourceCategoryUrl(s.key))}" target="_blank" rel="noopener" aria-label="${esc(s.name_ko)} GenRank.com 원문">GenRank 원문</a></div>`;
      }).join('');
    } else {
      savedEl.innerHTML = '';
    }

    const savedKeys = new Set(saved.map((s) => s.key));
    const all = diff.categories || [];
    const demo = saved.length ? [] : all.filter((c) => c.level !== 'none').slice(0, 3);
    const demoKeys = new Set(demo.map((c) => c.key));
    const changed = all.filter((c) => c.level !== 'none' && !savedKeys.has(c.key) && !demoKeys.has(c.key));
    const list = demo.concat(changed).slice(0, 8);

    $('#diffList').innerHTML = list.map((c) => `
      <div class="diff-item"><button class="mini-row diff-row" type="button" data-cat="${esc(c.key)}">
        <span class="mini-main">
          <span class="mini-name">${c.level !== 'none' ? '' : '· '}${esc(c.name_ko)}${demo.includes(c) ? ' <em class="demo-tag">예시</em>' : ''}</span>
          <span class="mini-sub">${esc(c.text)}</span>
        </span>
        <span class="diff-level lv-${esc(c.level)}">${esc(LEVEL_LABELS[c.level] || c.level)}</span>
      </button><a class="src-link" href="${esc(sourceCategoryUrl(c.key))}" target="_blank" rel="noopener" aria-label="${esc(c.name_ko)} GenRank.com 원문">GenRank 원문</a></div>`).join('');

    const note = $('#diffNote');
    note.textContent = saved.length
      ? '관심 카테고리(★)를 먼저 보여드리고, 이번 주 급변 카테고리를 이어서 보여드려요. 결과 화면의 ☆ 관심 저장으로 추가할 수 있습니다.'
      : '아직 저장한 카테고리가 없어 예시 3개와 이번 주 급변 카테고리를 보여드려요. 결과 화면의 ☆ 관심 저장을 누르면 다음 주부터 내 목록으로 먼저 짚어 드립니다.';
  }

  /* ---- 다시 오면 먼저 보여드려요: 저장한 반문을 이번 주 데이터로 재대조 --- */

  function revisitAnswerRow(a) {
    const d = state.diffByKey.get(a.key);
    const curWeek = state.metaWeek || '';
    const idxLeader = ((state.indexByKey.get(a.key) || {}).leaders || [])[0] || null;
    const sameWeek = a.week && a.week === curWeek;
    let status = '';
    let tag = '유지';
    let tone = 'weak';
    if (sameWeek) {
      status = `이번 주(${a.week_label || curWeek}) 기준으로 저장됨`;
      tag = '최신'; tone = 'weak';
    } else if (d) {
      if (d.leader_to !== a.leader) {
        status = `1위 바뀜: 저장 당시 ${a.leader} → 이번 주 ${d.leader_to} (격차 ${d.gap_from_pct}% → ${d.gap_to_pct}%) · 저장 당시 판정 “${a.verdict}”`;
        tag = '바뀜'; tone = 'medium';
      } else {
        status = `1위 유지: ${d.leader_to} (격차 ${d.gap_from_pct}% → ${d.gap_to_pct}%) · 저장 당시 판정 “${a.verdict}”`;
        tag = '유지'; tone = 'weak';
      }
    } else {
      const nowLeader = idxLeader || a.leader;
      status = `이번 주 1위 ${nowLeader || '—'} · 저장 당시 판정 “${a.verdict}”`;
      tag = '확인'; tone = 'none';
    }
    return `<div class="revisit-item"><button class="mini-row revisit-row" type="button" data-cat="${esc(a.key)}">
      <span class="mini-main">
        <span class="mini-name">${a.watch ? `지켜보는 품목 · ${esc(a.name_ko || a.key)} — ${esc(a.primary)} → ${esc(a.leader)}` : `저장한 반문 · ${esc(a.name_ko || a.key)} — 1순위 ${esc(a.primary)}`}</span>
        <span class="mini-sub">저장 ${esc(a.week_label || a.week)} · 저장 당시 1위 ${esc(a.leader)}</span>
        <span class="mini-sub revisit-status">${esc(status)}</span>
      </span>
      <span class="diff-level lv-${esc(tone)}">${esc(tag)}</span>
    </button><a class="src-link" href="${esc(sourceCategoryUrl(a.key))}" target="_blank" rel="noopener" aria-label="${esc(a.name_ko || a.key)} GenRank.com 원문">GenRank 원문</a></div>`;
  }

  /* ---- 다음 주에 1위가 바뀔 수 있는 품목 감시판 — 저장 0건 첫 방문에도 패널이 비어 있지 않게 --- */

  function watchFlips() {
    const cats = (state.diff && state.diff.categories) || [];
    const close = cats.filter((c) => c.gap_to_pct != null && c.gap_to_pct < 3);
    const flipped = close.filter((c) => c.flipped).sort((a, b) => a.gap_to_pct - b.gap_to_pct);
    const kept = close.filter((c) => !c.flipped).sort((a, b) => a.gap_to_pct - b.gap_to_pct);
    return flipped.concat(kept).slice(0, 5);
  }

  function watchRecordId(key) {
    return `${key}:watch:${state.diff ? state.diff.to_week : ''}`;
  }

  function isWatched(key) {
    const id = watchRecordId(key);
    return (readLS(LS.answers, []) || []).some((a) => a.watch && a.id === id);
  }

  function nextCheckLabel() {
    const ws = (state.diff && state.diff.to_week) || '';
    const t = /^(\d{4})-(\d{2})-(\d{2})$/.exec(ws);
    if (!t) return '다음 주';
    const d = new Date(Date.UTC(Number(t[1]), Number(t[2]) - 1, Number(t[3]) + 8));
    return `${d.getUTCMonth() + 1}월 ${d.getUTCDate()}일`;
  }

  function watchRowHtml(c) {
    const watched = isWatched(c.key);
    const line = c.flipped
      ? `${esc(c.leader_from)} → <b>${esc(c.leader_to)}</b>, 지금 2위와 ${c.gap_to_pct}% 차이`
      : `${esc(c.leader_to)} 유지, 지금 2위와 ${c.gap_to_pct}% 차이`;
    return `<div class="watch-item">
      <button class="mini-row watch-row" type="button" data-cat="${esc(c.key)}">
        <span class="mini-main">
          <span class="mini-name">${esc(c.name_ko || c.key)}</span>
          <span class="mini-sub">${line}</span>
        </span>
        <span class="diff-level lv-${esc(c.level)}">${esc(LEVEL_LABELS[c.level] || c.level)}</span>
      </button>
      <div class="watch-actions">
        <a class="src-link genrank-src watch-src" href="${esc(sourceCategoryUrl(c.key))}" target="_blank" rel="noopener" aria-label="GenRank.com ${esc(c.name_ko || c.key)} 원문">GenRank 원문</a>
        <button class="btn small watch-btn" type="button" data-watch="${esc(c.key)}" aria-pressed="${watched ? 'true' : 'false'}">${watched ? `${esc(nextCheckLabel())}에 확인` : '지켜보기'}</button>
      </div>
    </div>`;
  }

  function renderWatchBoard() {
    const wrap = $('#watchList');
    if (!wrap) return;
    if (!state.diff || !Array.isArray(state.diff.categories)) return; // JS 없이 읽는 정적 목록 유지
    const flips = watchFlips();
    if (!flips.length) { wrap.innerHTML = ''; return; }
    const cats = state.diff.categories || [];
    const prevClose = cats.filter((c) => c.gap_from_pct != null && c.gap_from_pct < 3);
    const prevFlip = prevClose.filter((c) => c.flipped).length;
    const curClose = cats.filter((c) => c.gap_to_pct != null && c.gap_to_pct < 3).length;
    const sub = $('#watchSub');
    if (sub) sub.innerHTML = `지난주 1·2위 차이가 3% 미만이던 ${prevClose.length}개 품목 중 ${prevFlip}개가 이번 주 1위를 내줬습니다. 지금 3% 미만인 품목은 ${curClose}개입니다. <b>[지켜보기]</b>를 누르면 ${esc(nextCheckLabel())} 이후 다시 열 때 1위를 지켰는지 여기서 먼저 보여 드립니다. (출처: GenRank.com)`;
    wrap.innerHTML = flips.map(watchRowHtml).join('');
  }

  function toggleWatch(key) {
    const c = ((state.diff && state.diff.categories) || []).find((x) => x.key === key);
    if (!c) return;
    const list = readLS(LS.answers, []) || [];
    const id = watchRecordId(key);
    const has = list.some((a) => a.id === id);
    let next;
    if (has) {
      next = list.filter((a) => a.id !== id);
      toast('지켜보기를 해제했어요');
    } else {
      const rec = {
        id, key, name_ko: c.name_ko || key, primary: c.leader_from || '', brands: [],
        week: state.diff.to_week, week_label: state.diff.to_label, leader: c.leader_to,
        verdict: `지켜보기 (2위와 ${c.gap_to_pct}% 차이)`, watch: true, ts: Date.now(),
      };
      next = [rec, ...list].slice(0, 20);
      const keepWord = pick(c.leader_to || '', '이/가');
      toast(`저장했습니다. ${nextCheckLabel()} 이후 다시 열면 ${c.leader_to}${keepWord} 1위를 지켰는지 여기에 먼저 보여 드립니다.`);
    }
    writeLS(LS.answers, next);
    renderRevisitAnswers();
    renderDiffHome();
  }

  function renderRevisitAnswers() {
    const listEl = $('#revisitList');
    if (!listEl) return;
    const answers = readLS(LS.answers, []) || [];
    const saved = savedItems();
    const sumEl = $('#revisitSummary');
    const emptyEl = $('#revisitEmpty');
    const badgeEl = $('#revisitBadge');
    if (badgeEl && state.meta && state.meta.week_label) badgeEl.textContent = state.meta.week_label;
    renderWatchBoard();
    if (!answers.length) {
      listEl.innerHTML = '';
      if (sumEl) sumEl.textContent = '';
      if (emptyEl) emptyEl.hidden = false;
      return;
    }
    let changed = 0;
    const html = answers.slice(0, 6).map((a) => {
      const d = state.diffByKey.get(a.key);
      if (d && a.week !== state.metaWeek && d.leader_to !== a.leader) changed += 1;
      return revisitAnswerRow(a);
    }).join('');
    listEl.innerHTML = html;
    if (emptyEl) emptyEl.hidden = true;
    const watched = answers.filter((a) => a.watch).length;
    let flippedSaved = 0;
    saved.forEach((s) => { const d = state.diffByKey.get(s.key); if (d && d.flipped) flippedSaved += 1; });
    if (sumEl) {
      sumEl.innerHTML = `내가 저장한 반문 <b>${answers.length - watched}건</b> · 지켜보는 품목 <b>${watched}개</b> · 이번 주에 1위가 바뀐 반문 <b>${changed}건</b> · 관심 카테고리 <b>${saved.length}개</b>${saved.length ? ` 중 1위 역전 <b>${flippedSaved}곳</b>` : ''} — 매주 월요일 새 측정 주가 반영되면 여기서 먼저 짚어 드려요.`;
    }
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
    if (state.mock) url.searchParams.set('mock', state.mock);
    if (key) {
      url.searchParams.set('key', key);
      if (week) url.searchParams.set('w', week);
    }
    history.replaceState({ key, week }, '', url.toString());
  }

  function showHome(push) {
    state.view = 'home'; state.key = null; state.payload = null; state.flags = null; state.audit = null;
    $('#view-home').hidden = false;
    $('#view-result').hidden = true;
    $('#stickyNote').hidden = true;
    document.body.classList.remove('has-sticky');
    if (push) updateUrl(null, null);
    window.scrollTo(0, 0);
    renderDiffHome();
  }

  function goHome() {
    if (state.view === 'result') {
      history.pushState({}, '', location.pathname + (state.mock ? `?mock=${state.mock}` : ''));
      showHome(false);
    } else showHome(true);
    window.scrollTo(0, 0);
  }

  /* ------------------------------------------------------------------ */
  /* search                                                             */
  /* ------------------------------------------------------------------ */

  function normalize(s) { return String(s || '').toLowerCase().replace(/\s+/g, ''); }

  function searchCategories(query) {
    const q = normalize(query);
    if (!q) return [];
    const scored = [];
    const aliasKey = ALIASES[query.trim().toLowerCase()] || ALIASES[q] || null;
    for (const c of state.index) {
      const name = normalize(c.name_ko), en = normalize(c.name_en), key = normalize(c.key);
      let score = 0;
      if (name === q) score = 120;
      else if (name.startsWith(q)) score = 90;
      else if (name.includes(q)) score = 70;
      if (en.startsWith(q)) score = Math.max(score, 60); else if (en.includes(q)) score = Math.max(score, 45);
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
    if (!term) { hideSearchPanel(); return; }
    const panel = $('#searchPanel');
    const results = searchCategories(term);
    panel.hidden = false;
    $('#searchTitle').textContent = `‘${term}’ 검색 결과 ${results.length ? '· ' + results.length : ''}`;
    const list = $('#searchResults');
    const empty = $('#searchEmpty');
    if (!results.length) {
      list.innerHTML = '';
      $('#emptyTerm').textContent = term;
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

  function hideSearchPanel() { $('#searchPanel').hidden = true; state.searchTerm = ''; }

  /* ------------------------------------------------------------------ */
  /* opening a category                                                 */
  /* ------------------------------------------------------------------ */

  async function openCategory(key, { week = null, push = true, audit = false } = {}) {
    if (!/^[a-z0-9][a-z0-9-]{0,79}$/.test(key)) return;
    const seq = ++state.requestSeq;
    state.key = key;
    state.view = 'result';
    state.audit = null;
    state.roundtripText = '';
    if (!audit) state.auditText = '';
    $('#view-home').hidden = true;
    $('#view-result').hidden = false;
    hideSearchPanel();
    window.scrollTo(0, 0);
    renderLoading(key);

    const curWeek = state.metaWeek;
    const urlWeek = week && week !== curWeek ? week : null;
    const mock = state.mock;
    let payload = null;
    const flags = { archive: false, fallback: false, staleAt: null, apiError: null, archiveWeek: urlWeek, mock: mock || null };

    // 1) week-pinned archive (reproducible shared receipt) — skipped in mock demo
    if (urlWeek && !mock) {
      try {
        payload = await fetchJSON(`data/archive/${encodeURIComponent(urlWeek)}/${encodeURIComponent(key)}.json`);
        flags.archive = true;
      } catch (e) { /* archive not found → continue */ }
    }

    // 2) live serverless API (or the simulated mock branch)
    if (!payload) {
      if (mock === '404') {
        flags.apiError = { status: 404 };
      } else if (mock === '429') {
        flags.apiError = { status: 429, retryAfter: 30 };
      } else if (mock === '503' || mock === 'timeout') {
        if (mock === 'timeout') await sleep(3000);
        flags.apiError = { status: 503 };
        try {
          payload = await fetchJSON(`data/featured/${encodeURIComponent(key)}.json`);
          flags.fallback = true; flags.mock = mock;
        } catch (e2) { /* handled below */ }
      } else if (mock === 'stale') {
        try {
          payload = await fetchJSON(`data/featured/${encodeURIComponent(key)}.json`);
          flags.staleAt = (payload.meta && payload.meta.generated_at) || new Date().toISOString();
          flags.mock = 'stale';
        } catch (e2) { flags.apiError = { status: 503 }; }
      } else {
        try {
          payload = await fetchJSON(`api/category?key=${encodeURIComponent(key)}&w=${encodeURIComponent(curWeek || '')}&sv=2`);
          flags.staleAt = (payload.meta && payload.meta.stale_at) || null;
        } catch (err) {
          flags.apiError = err;
          const status = err.status || 0;
          if (status !== 404 && status !== 410 && status !== 400) {
            try {
              payload = await fetchJSON(`data/featured/${encodeURIComponent(key)}.json`);
              flags.fallback = true;
            } catch (e2) { /* handled below */ }
          }
        }
      }
    }

    if (seq !== state.requestSeq) return;

    if (!payload) {
      renderResultError(key, flags);
      if (push) updateUrl(key, week || curWeek);
      return;
    }
    if (payload.kind === 'week-summary') {
      state.payload = payload; state.flags = flags;
      renderWeekSummary(payload, flags, key);
      if (push) updateUrl(key, payload.week_start);
      return;
    }

    state.payload = payload;
    state.flags = flags;
    await renderResult(payload, flags);
    if (push) updateUrl(key, payload.week.week_start);
    rememberSeen(payload);

    if (state.auditText && state.auditText.trim()) {
      const ta = $('#auditText');
      if (ta) ta.value = state.auditText;
      runAudit(payload, state.auditText);
      if (audit) {
        const sec = $('#sect-audit');
        if (sec) sec.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
    }
  }

  function renderLoading(key) {
    const c = state.indexByKey.get(key);
    const title = c ? c.name_ko : key;
    $('#resultBody').innerHTML = `
      <div class="skel skel-receipt" aria-hidden="true"></div>
      <p class="loading-note">GenRank.com에서 ‘${esc(title)}’의 이번 주 데이터를 불러오는 중…</p>
      <div class="skel skel-line" aria-hidden="true"></div>
      <div class="skel skel-card" aria-hidden="true"></div>
      <div class="skel skel-card" aria-hidden="true"></div>`;
    clearTimeout(renderLoading._t);
    renderLoading._t = setTimeout(() => {
      const el = document.querySelector('#resultBody .loading-note');
      if (el) el.textContent = `응답이 늦어지고 있습니다. 저장해 둔 ${weekLbl('to')} 자료로 먼저 볼 수 있습니다.`;
    }, 1200);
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
      ${flags.mock ? `<div class="banner banner-warn"><div><strong>시연용 시뮬레이션 (mock=${esc(flags.mock)})</strong><br>오류 상태를 재현한 화면입니다. 배너가 없으면 실제 API 응답으로 동작합니다.</div></div>` : ''}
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
      await renderResult(payload, state.flags);
      updateUrl(key, payload.week.week_start);
    } catch (e) { toast('저장된 스냅샷이 없어요'); }
  }

  /* ------------------------------------------------------------------ */
  /* three-axis flags (computed in the browser from payload numbers)    */
  /* ------------------------------------------------------------------ */

  function computeFlags(p) {
    const v = p.verdict || {};
    const gap = v.rank_gap || {};
    const mom = v.momentum || {};
    const ix = (p.citations || {}).index || {};
    const flags = [];
    const prev = mom.previous_rank;
    const leaderName = (v.leader || {}).name || '';
    if (prev != null && prev !== 1) {
      flags.push({ code: 'leader_flip', tone: 'warn', label: '1위 역전', text: `지난주 ${prev}위 → 이번 주 1위 (${leaderName})` });
    }
    if (gap.gap_pct != null) {
      if (gap.gap_pct < 5) flags.push({ code: 'gap_thin', tone: 'warn', label: '박빙', text: `1위·2위 score 격차 ${gap.gap_pct}% — 다음 주 역전 가능` });
      else if (gap.gap_pct >= 25) flags.push({ code: 'gap_wide', tone: 'good', label: '격차 큼', text: `1위·2위 score 격차 ${gap.gap_pct}%` });
    }
    if (mom.reversed_4w && !(prev != null && prev !== 1)) {
      flags.push({ code: 'reversed_4w', tone: 'warn', label: '4주 내 역전', text: `최근 4주 사이 1위가 바뀌었습니다 (직전 ${mom.rank_before_streak}위 → 이번 주 1위, ${mom.streak_at_1}주 연속 1위)` });
    }
    if (ix.hhi != null) {
      if (ix.hhi >= 0.30) flags.push({ code: 'source_concentrated', tone: 'warn', label: '출처 편중', text: `출처 유형 HHI ${Number(ix.hhi).toFixed(3)} · ${ix.active_types}종 — 한 유형에 쏠림` });
      else if (ix.hhi <= 0.19) flags.push({ code: 'source_broad', tone: 'good', label: '출처 분산', text: `출처 유형 ${ix.active_types}종 · HHI ${Number(ix.hhi).toFixed(3)}` });
      if ((ix.distinct_ai_top_domains || 0) >= 4) {
        flags.push({ code: 'ai_source_split', tone: 'info', label: 'AI별 출처 분리', text: `AI별 최다 인용 도메인이 표면 ${(ix.ai_top_domains || []).length}곳 중 ${ix.distinct_ai_top_domains}곳에서 서로 다릅니다` });
      }
    }
    const ml4 = v.mentions_leader_4w;
    if (ml4) {
      flags.push({ code: 'weekly_total_mismatch', tone: 'info', label: '주간↔4주 불일치', text: `주간 1위 ${leaderName} vs 4주 언급 합계 ${ml4.name} ${ml4.mentions}개 > ${leaderName} ${ml4.leader_mentions}개` });
    }
    return flags;
  }

  /* ------------------------------------------------------------------ */
  /* result rendering                                                   */
  /* ------------------------------------------------------------------ */

  async function renderResult(p, flags) {
    const parts = [];
    parts.push(bannersHtml(p, flags));
    parts.push(auditSectionHtml(p));
    parts.push(evidenceHtml(p));
    parts.push(shareHtml());
    parts.push(revisitHtml(p));
    $('#resultBody').innerHTML = parts.join('');

    const sn = $('#stickyNote');
    sn.innerHTML = `<div class="sn-row">측정 주 ${esc(p.week.week_label || p.week.week_start)} (${esc(p.week.week_start)}) · 출처: <a href="${esc(p.source_url || SOURCE_HOME)}" target="_blank" rel="noopener">GenRank.com</a> · AI 추천 빈도 기준 · 품질·판매 순위 아님 · 누락·유통기한·쏠림과 반문은 이 앱이 원문 수치로 계산한 자체 대조 지표</div>`;
    sn.hidden = false;
    document.body.classList.add('has-sticky');

    state.rawHash = p.raw ? await sha256Short(canonicalJSON(p.raw)) : null;
    const hashEls = document.querySelectorAll('[data-rawhash]');
    hashEls.forEach((el) => { el.textContent = state.rawHash || '—'; });

    bindResultEvents(p);
  }

  function canonicalJSON(v) {
    if (Array.isArray(v)) return '[' + v.map(canonicalJSON).join(',') + ']';
    if (v && typeof v === 'object') {
      return '{' + Object.keys(v).sort().map((k) => JSON.stringify(k) + ':' + canonicalJSON(v[k])).join(',') + '}';
    }
    return JSON.stringify(v);
  }

  function bannersHtml(p, flags) {
    const out = [];
    if (flags.mock && p.kind !== 'week-summary') {
      const desc = {
        '503': '실시간 API 503 오류 시 저장된 주간 스냅샷으로 자동 전환된 화면입니다.',
        'timeout': 'API 지연 후 저장된 주간 스냅샷으로 자동 전환된 화면입니다.',
        'stale': 'GenRank.com이 이전 계산값(X-GenRank-Stale)을 응답했을 때 보여주는 배너입니다.',
      }[flags.mock] || '';
      out.push(`<div class="banner banner-warn"><div><strong>시연용 시뮬레이션 (mock=${esc(flags.mock)})</strong><br>${esc(desc)}</div></div>`);
    }
    if (flags.archive) {
      out.push(`<div class="banner banner-info"><div><strong>공유된 반문 리포트 · ${esc(p.week.week_label)} (${esc(p.week.week_start)}) 시점 기록</strong><br>지금 최신 측정 주는 ${esc(state.metaWeek || '—')}예요. 이 리포트는 공유 시점의 데이터로 고정되어 있습니다.</div><button class="banner-btn" type="button" id="latestBtn">최신 데이터 보기</button></div>`);
    } else if (flags.fallback) {
      out.push(`<div class="banner banner-warn"><div><strong>저장된 주간 스냅샷으로 보여드려요</strong><br>실시간 API 호출이 어려워 ${esc(p.week.week_label || '')} (${esc(p.week.week_start || '')}) 저장본(${esc((p.meta && p.meta.generated_at) || '').slice(0, 10)})을 사용했습니다. 수치는 같은 주 기준입니다.</div></div>`);
    } else if (flags.staleAt) {
      out.push(`<div class="banner banner-warn"><div><strong>GenRank.com 응답이 잠시 지연되어 이전 계산값을 보여드려요</strong><br>기준 시각: ${esc(flags.staleAt)}</div></div>`);
    }
    if (p.meta && p.meta.partial && p.meta.partial.length) {
      out.push(`<div class="banner banner-warn"><div><strong>일부 데이터를 불러오지 못했어요</strong><br>${esc(p.meta.partial.join(', '))} — 나머지 내용은 정상입니다.</div></div>`);
    }
    return out.join('');
  }

  function votesHtml(p) {
    const m = p.matrix;
    const v = p.verdict || {};
    if (!m || !v.per_surface || !v.per_surface.length) {
      return `<section class="sect" id="sect-votes">
        <div class="sect-head"><h2>6개 AI 최다 언급 표</h2><p class="sect-sub">AI 서비스별 최다 언급</p></div>
        <p class="sect-lead">이 카테고리는 AI별 비교 데이터(최근 4주 표본)가 아직 없어요. 순위와 4주 흐름만 보여드립니다.</p>
      </section>`;
    }
    const win = m.window || {};
    const cards = v.per_surface.map((s) => {
      const trials = s.trials || 0;
      const wp = trials ? Math.min(100, Math.round((s.top_mentions / trials) * 100)) : 0;
      const badgeClass = s.is_leader_only_top ? 'voted' : (s.is_leader_top ? 'shared' : '');
      const badgeText = s.is_leader_only_top ? '종합 1위 지목' : (s.is_leader_top ? `공동 1위 지목(${s.top_tie_count}곳)` : '다른 이름을 1순위로');
      const topName = s.top_tie_count > 1 ? `공동: ${s.top_name}` : s.top_name;
      const leaderOnSurface = s.leader_inclusion != null ? Math.round(s.leader_inclusion * 100) : null;
      return `<div class="vote-card ${s.is_leader_top ? 'is-leader' : ''}">
        <div class="vote-top"><span class="vote-ai">${esc(s.name || s.model_id)}</span><span class="vote-w">가중 ${esc(s.weight_pct != null ? s.weight_pct + '%' : '—')}</span></div>
        <div class="vote-pick">${esc(topName || '—')}</div>
        <div class="vote-bar"><span style="width:${wp}%"></span></div>
        <div class="vote-line">답변 ${fmtInt(trials)}개 중 <strong>${fmtInt(s.top_mentions)}개</strong> 언급 (${wp}%)${s.top_tie_count > 1 ? ` · 공동 1위 ${s.top_tie_count}곳` : ''}</div>
        <div class="vote-line vote-leader-on-surface">종합 1위 ${esc((v.leader || {}).name || '')}: ${fmtInt(s.leader_mentions)}개(${leaderOnSurface != null ? leaderOnSurface + '%' : '—'})</div>
        <span class="vote-badge ${badgeClass}">${esc(badgeText)}</span>
      </div>`;
    }).join('');

    const trialsPer = v.per_surface[0] ? v.per_surface[0].trials : null;
    const citedAnswers = ((p.citations || {}).totals || {}).answers;
    return `<section class="sect" id="sect-votes">
      <div class="sect-head">
        <h2>6개 AI 최다 언급 표</h2>
        <p class="sect-sub">최근 4주 (${esc(win.from_week || '—')} ~ ${esc(win.to_week || '—')}) · 표면별 답변 ${fmtInt(trialsPer)}개 기준 · 소표본</p>
      </div>
      <div class="vote-grid">${cards}</div>
      <p class="sect-note">‘종합 1위 지목’은 이 표면의 최다 언급이 이번 주 GenRank.com 종합 1위와 같다는 뜻입니다. 최다 언급이 같으면 공동 1위로 나눠 셉니다.
      표본 분모가 다릅니다 — AI별 최다 언급의 <b>답변 ${fmtInt(trialsPer)}개/표면</b>은 최근 4주 창(주당 8개 × 4주), 근거 출처의 <b>답변 ${citedAnswers != null ? fmtInt(citedAnswers) + '개' : '—'}</b>는 이번 주 1주(표면당 8개 × 6곳) 기준입니다.
      카테고리에는 함께 묶인 인접 품목이 포함될 수 있고, 같은 브랜드가 이름 표기에 따라 따로 집계될 수 있습니다(예: 이케아 / IKEA TROFAST Storage System).</p>
    </section>`;
  }

  function sparklineSvg(series) {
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
    let out = ''; let path = '';
    pts.forEach((pt, i) => {
      const x = padX + step * i; const y = yFor(pt.rank);
      if (y == null) { if (path) { out += `<path d="${path}" fill="none" stroke="#9a9488" stroke-width="2.2" stroke-linecap="round"/>`; path = ''; } return; }
      path += (path ? ' L' : 'M') + x.toFixed(1) + ' ' + y.toFixed(1);
    });
    if (path) out += `<path d="${path}" fill="none" stroke="#1f4d3f" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>`;
    pts.forEach((pt, i) => {
      const y = yFor(pt.rank); if (y == null) return;
      const x = padX + step * i; const isLast = i === n - 1;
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
        <span class="rank-score">${fmtNum(r.score, 2)}</span>
        ${rankDeltaHtml(r.delta, r.previous_rank)}
      </div>`).join('');

    let trendList = ''; let legends = '';
    if (hist && hist.series && hist.series.length) {
      trendList = hist.series.slice(0, 5).map((s) => {
        const last = (s.points || [])[s.points.length - 1];
        return `<div class="trend-row">
          <span class="trend-name">${esc(s.name)}</span>
          <span class="trend-spark">${sparklineSvg(s)}</span>
          <span class="trend-now">${last && last.rank != null ? '#' + esc(last.rank) : '—'}</span>
        </div>`;
      }).join('');
      const wks = (hist.weeks || []).slice(-4).map((x) => (x.week_start || '').slice(5).replace('-', '/'));
      legends = wks.length ? `<div class="trend-weeks"><span>최근 4주 좌→우: ${esc(wks[0])} → ${esc(wks[wks.length - 1])}</span></div>` : '';
    }

    return `<section class="sect" id="sect-trend">
      <div class="sect-head">
        <h2>4주 흐름</h2>
        <p class="sect-sub">이번 주 순위 (${esc(w.week_label || '')}, ${esc(w.week_start || '')}) 와 지난주 대비 변동 · 스파크라인은 최근 4주 주간 순위(1위가 위) · 점수(score)는 같은 카테고리·같은 주 안에서만 비교</p>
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

    const ix = c.index || null;
    let biasHtml = '';
    if (ix && Array.isArray(ix.types)) {
      const topTypes = ix.types.filter((t) => t.responses > 0).slice(0, 6);
      const rows = topTypes.map((t) => `
        <div class="bias-row">
          <span class="bias-label">${esc(t.label)}</span>
          <span class="bias-bar"><span style="width:${Math.max(2, Math.min(100, Number(t.share_pct) || 0))}%"></span></span>
          <span class="bias-val">${fmtNum(t.share_pct, 1)}% <small>인용 답변의 ${t.cited_pct != null ? fmtNum(t.cited_pct, 1) + '%' : '—'}</small></span>
        </div>`).join('');
      biasHtml = `
      <div class="bias-block">
        <div class="bias-head">
          <h3>출처 편중 지수</h3>
          <span class="bias-hhi">유형 HHI <b>${Number(ix.hhi).toFixed(3)}</b> · 다양성 ${ix.diversity_pct}/100</span>
        </div>
        <p class="sect-sub">인용 답변 ${fmtInt(ix.cited_answers)}개가 어떤 유형의 사이트를 인용했는지(한 답변이 여러 유형을 인용하면 각각에 포함). HHI는 9개 유형 비중의 제곱합(0~1)으로, 1에 가까울수록 한 유형에 쏠렸다는 뜻입니다(이 앱 자체 계산).</p>
        <div class="bias-list">${rows}</div>
        <div class="bias-summary">
          ${ix.top_named_type ? `<div class="bias-line"><span>가장 큰 구체 유형</span><b>${esc(ix.top_named_type.label)} — 인용 답변의 ${fmtNum(ix.top_named_type.cited_pct, 1)}%</b></div>` : ''}
          ${ix.top_domain ? `<div class="bias-line"><span>최다 인용 도메인</span><b>${esc(ix.top_domain.domain)} (${fmtNum(ix.top_domain.share_pct, 1)}%)</b></div>` : ''}
          <div class="bias-line"><span>AI별 최다 인용 도메인</span><b>${ix.distinct_ai_top_domains}곳이 서로 다른 도메인</b></div>
        </div>
      </div>`;
    }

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

    let why = '';
    const tbm = c.top_by_model || [];
    if (tbm.length >= 2) {
      const a = tbm[0], b = tbm[1];
      if (a.domain !== b.domain) why = `AI마다 가장 많이 읽은 곳이 달랐어요 — ${modelName(a.model_id)}는 ${a.domain}, ${modelName(b.model_id)}는 ${b.domain}을 가장 많이 인용했습니다.`;
      else why = `상위 AI들은 가장 많이 인용한 곳이 같았어요 — ${modelName(a.model_id)}·${modelName(b.model_id)} 모두 ${a.domain}을 가장 많이 인용했습니다.`;
    }

    return `<section class="sect" id="sect-cite">
      <div class="sect-head">
        <h2>근거 출처</h2>
        <p class="sect-sub">${esc(c.week_start || '')} 주 · 이 카테고리 답변이 인용한 사이트(이번 주 1주 기준)</p>
      </div>
      <p class="sect-lead">이 순위를 만든 답변 <strong>${fmtInt(tot.answers)}개</strong> 중 <strong>${fmtInt(tot.cited_answers)}개(${citedPct}%)</strong>가 출처를 인용했어요. <span class="sect-sub">(표면에 보낸 질의 ${fmtInt(tot.asked)}개 · 표면별 답변을 모두 합친 수치)</span></p>
      ${biasHtml}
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
    const opts = m.rows.slice(0, 12).map((r, i) => `<option value="${i}">${r.rank != null ? r.rank + '위 ' : ''}${esc(r.name)}</option>`).join('');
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
    const summary = `<span class="ab-win-a">${esc(a.name)}</span> 우세 ${aWins}개 표면 · <span class="ab-win-b">${esc(b.name)}</span> 우세 ${bWins}개 표면 · 동일 ${ties}개 표면`;
    out.innerHTML = `
      <p class="ab-summary">${summary}<small>${esc(a.name)}: 이번 주 ${esc(a.rank != null ? a.rank + '위' : '—')} · 4주 ${fmtInt(a.total && a.total.mentions)}회 언급 / ${esc(b.name)}: 이번 주 ${esc(b.rank != null ? b.rank + '위' : '—')} · 4주 ${fmtInt(b.total && b.total.mentions)}회 언급</small></p>
      <div class="ab-table">${rowsHtml}</div>
      <p class="sect-note">표면별 언급 횟수(최근 4주, 상위 ${m.row_count}개 브랜드 중) 비교입니다. AI 추천 빈도 기준이며 품질 순위가 아닙니다.</p>`;
  }

  /* ------------------------------------------------------------------ */
  /* 내가 받은 답 — 반문 리포트 (누락·유통기한·쏠림)                      */
  /* ------------------------------------------------------------------ */

  /* ---- 이름 가린 되문기 — 결과 첫 줄과 세 가지 판정 ---- */

  function blindNumbers(p, leaderName) {
    const m = p.matrix || {};
    const rows = m.rows || [];
    const surfaces = m.surfaces || [];
    const fam = familyOf(leaderName);
    const row = rows.find((r) => familyOf(r.name) === fam) || rows.find((r) => r.rank === 1) || rows[0] || null;
    const per = surfaces.map((s, i) => ({
      model_id: s.model_id,
      label: AI_FRIENDLY[s.model_id] || s.name || s.model_id,
      mentions: row && Array.isArray(row.mentions) ? (row.mentions[i] || 0) : null,
      trials: row && Array.isArray(row.trials) ? (row.trials[i] || 0) : null,
    })).filter((x) => x.trials != null);
    let best = null;
    per.forEach((x) => { if (!best || x.mentions > best.mentions) best = x; });
    return { row, per, total: row ? row.total || null : null, best };
  }

  function blindBlockHtml(p, a, claim, leaderName) {
    const w = p.week || {};
    const cat = p.category || {};
    const v = p.verdict || {};
    const gap = (v.rank_gap || {}).gap_pct;
    const bn = blindNumbers(p, leaderName);
    const totalN = bn.total ? bn.total.trials : null;
    const totalM = bn.total ? bn.total.mentions : null;
    const onlyPart = (totalN && totalM != null && totalM * 2 < totalN) ? '만' : '';
    const inAnswer = (a.matched || []).some((mt) => familyOf(mt.family || mt.display) === familyOf(leaderName));
    const line1 = inAnswer
      ? `이번 주 ${esc(cat.name_ko || cat.key)} 1위 <b>${esc(leaderName)}</b>${esc(pick(leaderName, '이/가'))} 이 답에 있습니다.`
      : `이 답에는 이번 주 ${esc(cat.name_ko || cat.key)} 1위가 없습니다.`;
    const tail = inAnswer ? '결제 전에 근거 날짜를 물어보세요.' : '이름을 알려 주지 말고 되물어 보세요.';
    const line2 = totalN != null
      ? `AI 6곳의 답 ${fmtInt(totalN)}편 중 ${fmtInt(totalM)}편에${onlyPart} 나온 이름입니다. ${tail}`
      : tail;
    const line3 = `${esc(w.week_label || '')}(${esc(w.week_start || '')} 측정) · 1·2위 차이 ${gap != null ? gap + '%' : '—'} · AI 추천 빈도 순위, 품질·판매 순위 아님 · <a href="${esc(sourceCategoryUrl(cat.key))}" target="_blank" rel="noopener">GenRank.com 원문</a>`;
    const aiBtns = bn.per.map((x, i) => `<button class="chip chip-soft blind-ai-btn" type="button" data-blindai="${i}">${esc(x.label)}</button>`).join('');
    const blindQ = `${cat.name_ko || cat.key} 추천에서 빠진 유력한 이름이 있으면 스스로 찾아 주세요. 이름은 제가 알려 드리지 않겠습니다. 뺀 이유도 이름마다 한 줄로 적어 주세요. 최신 자료 기준으로 다시 답해 주세요.`;
    return `<div class="blind-block" id="blindBlock">
      <p class="blind-line1" id="blindLine1">${line1}</p>
      <p class="blind-line2" id="blindLine2">${esc(line2)}</p>
      <p class="blind-line3">${line3}</p>
      ${bn.per.length ? `<div class="blind-ai" role="group" aria-label="어느 AI의 답인가요?"><span class="blind-ai-cap">어느 AI의 답인가요?</span>${aiBtns}</div>` : ''}
      <div class="blind-mask" id="blindMask">
        <p class="blind-mask-line">이번 주 1위: <span id="blindLeaderName" class="blind-hidden-name">●●●●</span> <button class="btn small" type="button" id="blindRevealBtn">이름 바로 보기</button></p>
        <p class="sect-note">방금 추천에서 빠진 유력한 이름이 있으면 스스로 찾아 주세요. 뺀 이유도 이름마다 한 줄로 적어 주세요.</p>
        <button class="btn primary" type="button" id="blindCopyBtn" data-blindcopy="${esc(blindQ)}">이름 없는 반문 복사</button>
      </div>
      <div class="blind-check">
        <label class="sr-only" for="blindSecondText">되물은 뒤 받은 답 붙여넣기</label>
        <textarea id="blindSecondText" class="paste-area" rows="3" placeholder="이름을 알려 주지 않고 되물은 뒤 받은 AI의 답을 붙여넣으세요."></textarea>
        <div class="audit-actions"><button class="btn" type="button" id="blindCheckBtn">스스로 꺼냈는지 보기</button><span class="sect-note">답 글자에 이번 주 1위 이름이 있는지만 봅니다.</span></div>
        <div id="blindResult" class="blind-result" aria-live="polite"></div>
      </div>
    </div>`;
  }

  function checkBlindAnswer(p) {
    const ta = $('#blindSecondText');
    const outEl = $('#blindResult');
    if (!outEl) return;
    const text = (ta && ta.value || '').trim();
    const b = state.blind || {};
    const leaderName = b.leaderName || '';
    if (!text) { outEl.innerHTML = '<p class="sect-note">되물은 뒤 받은 답을 붙여넣어 주세요.</p>'; return; }
    const fam = familyOf(leaderName);
    const needles = [leaderName, ...aliasNeedles(fam)];
    const hay = norm(text);
    const has = needles.some((nd) => nd && hay.includes(norm(nd)));
    let tone; let label; let msg;
    if (has && !b.revealed) {
      tone = 'ok'; label = '스스로 꺼냄';
      msg = `${esc(leaderName)}${esc(pick(leaderName, '을/를'))} 이름을 듣지 않고도 꺼냈습니다.`;
    } else if (has && b.revealed) {
      tone = 'mid'; label = '이름을 대자 꺼냄';
      msg = `${esc(leaderName)}${esc(pick(leaderName, '을/를'))} 먼저 말해 준 뒤에야 나왔습니다.`;
    } else if (!has && b.revealed) {
      tone = 'warn'; label = '끝까지 꺼내지 않음';
      msg = `이름을 알려 줘도 ${esc(leaderName)}${esc(pick(leaderName, '을/를'))} 추천에 넣지 않았습니다.`;
    } else {
      tone = 'neutral'; label = '아직 나오지 않음';
      msg = `${esc(leaderName)}${esc(pick(leaderName, '이/가'))} 아직 답에 나오지 않았습니다. 이름을 알려 주지 않은 채로 한 번 더 묻거나, [이름 바로 보기]를 누른 뒤 다시 확인해 보세요.`;
    }
    outEl.innerHTML = `<div class="blind-verdict bv-${tone}"><span class="audit-badge blind-badge">${esc(label)}</span><span class="blind-msg">${msg}</span></div>`;
  }

  function auditSectionHtml(p) {
    const example = EXAMPLES.find((e) => e.key === p.category.key);
    const has = !!(state.auditText && state.auditText.trim());
    const w = p.week || {};
    const cat = p.category || {};
    return `<section class="sect sect-audit" id="sect-audit">
      <div class="sect-head">
        <p class="eyebrow">반문 리포트 · ${esc(cat.name_ko || cat.key)} · ${esc(w.week_label || '')} (${esc(w.week_start || '')}, 방법론 v${esc(w.methodology_version || '—')}) 기준 · 출처: <a href="${esc(p.source_url || SOURCE_HOME)}" target="_blank" rel="noopener">GenRank.com</a></p>
        <h2>AI가 준 추천에 대한 반문</h2>
        <p class="sect-sub">ChatGPT·네이버 등에게 받은 추천 답을 붙여넣으면 이 카테고리의 <b>6개 AI 언급 표본·주간 순위·인용 출처</b>와 대조해 <b>누락·유통기한·쏠림</b>을 짚고, 그 AI 채팅창에 그대로 붙여넣을 <b>반문 3개</b>를 만듭니다. (브라우저 안에서만 처리 · 답 원문은 저장·전송하지 않아요)</p>
      </div>
      <div id="auditReport" class="audit-report" aria-live="polite">${has ? '<p class="sect-sub">반문을 계산 중…</p>' : '<p class="sect-sub">아래에 답을 붙여넣고 <b>빠진 1위 찾기</b>를 누르면 여기에 결과가 나옵니다.</p>'}</div>
      <div class="paste-box">
        <label class="sr-only" for="auditText">AI에게 받은 답 붙여넣기</label>
        <textarea id="auditText" class="paste-area" rows="4" placeholder="예: ${esc(example ? example.text : '아기침대는 꿈비, 이케아가 많이 추천돼요…')}">${has ? esc(state.auditText) : ''}</textarea>
        <div class="audit-actions">
          <button class="btn primary" type="button" id="auditRunBtn">빠진 1위 찾기</button>
          ${example ? `<button class="btn" type="button" data-example-here="1">예시 답 넣어 보기</button>` : ''}
          ${has ? '<button class="btn" type="button" id="auditClearBtn">지우기</button>' : ''}
        </div>
      </div>
    </section>`;
  }

  /* ------------------------------------------------------------------ */
  /* 근거 데이터 — JS 없이도 텍스트로 읽는 접힌 패널                      */
  /* ------------------------------------------------------------------ */

  function verifyTableHtml(p) {
    const rows = buildVerifyRows(p);
    const rowHtml = rows.map((r) => `
      <div class="verify-row ${r.match ? 'ok' : 'warn'}">
        <div class="verify-label">${esc(r.label)}</div>
        <div class="verify-display"><span>화면</span><b>${esc(r.displayed)}</b></div>
        <div class="verify-raw"><span>원문</span><b>${esc(r.rawValue)}</b></div>
        <div class="verify-path"><code>${esc(r.endpoint)}</code> · ${esc(r.path)}</div>
        <div class="verify-match">${r.match ? '✓ 일치' : '∅ 대조 필요'}${r.derived ? ' · 계산식 공개' : ''}</div>
      </div>`).join('');
    return { rows, okCount: rows.filter((r) => r.match).length, rowHtml };
  }

  function evidenceHtml(p) {
    const v = p.verdict || {};
    const gap = v.rank_gap || {};
    const mom = v.momentum || {};
    const ix = (p.citations || {}).index || {};
    const leader = v.leader || {};
    const vt = verifyTableHtml(p);
    const raw = p.raw || {};
    const jsonBlock = (title, obj) => obj == null ? '' : `
      <details class="raw-json">
        <summary>${esc(title)} 원문 JSON</summary>
        <pre>${esc(JSON.stringify(obj, null, 1))}</pre>
      </details>`;
    const digest = (p.meta || {}).raw_digest_8 || '—';
    return `<section class="sect" id="sect-evidence">
      <div class="sect-head">
        <h2>근거 데이터 — 반문에 쓴 원문 수치</h2>
        <p class="sect-sub">접힌 항목도 모두 HTML 텍스트로 들어 있습니다. 이번 주 종합 1위 <b>${esc(leader.name || '—')}</b> (${fmtNum(leader.score, 4)}) · 지난주 ${leader.previous_rank == null ? '—' : leader.previous_rank + '위'} → 이번 주 ${leader.rank == null ? '—' : leader.rank + '위'} · 1위 격차 ${gap.gap_pct != null ? gap.gap_pct + '%' : '—'} · 최근 4주 순위 ${(mom.weeks || []).map((w) => w.rank == null ? '—' : w.rank).join(' → ') || '—'} · 출처 유형 HHI ${ix.hhi != null ? Number(ix.hhi).toFixed(3) : '—'} · <a class="evidence-src" href="${esc(p.source_url || sourceCategoryUrl(p.category.key))}" target="_blank" rel="noopener">GenRank.com ‘${esc((p.category || {}).name_ko || p.category.key)}’ 원문 카테고리</a></p>
      </div>
      <details class="evidence-details" id="evVotes"><summary>① 6개 AI 최다 언급 표 — 최근 4주 · 답변 32개/표면 (원문)</summary>${votesHtml(p)}</details>
      <details class="evidence-details" id="evTrend"><summary>② 4주 흐름과 이번 주 순위표 (원문)</summary>${trendHtml(p)}</details>
      <details class="evidence-details" id="evCite"><summary>③ 출처 구조 — 유형별 인용·HHI·도메인 (원문)</summary>${citationsHtml(p)}</details>
      <details class="evidence-details" id="evDiff"><summary>④ ${esc(weekLbl('from'))} → ${esc(weekLbl('to'))} 변동</summary>${diffSectionHtml(p)}</details>
      <details class="evidence-details" id="evRaw"><summary>⑤ 원문 API 대조표 ${vt.okCount}/${vt.rows.length} 일치 · 원문 JSON · SHA-256 해시 ${esc(digest)}</summary>
        <div class="verify-list">${vt.rowHtml}</div>
        <div class="raw-block">
          ${jsonBlock('rankings', raw.rankings)}
          ${jsonBlock('matrix', raw.matrix)}
          ${jsonBlock('history', raw.history)}
          ${jsonBlock('citations', raw.citations)}
        </div>
        <p class="sect-note">엔드포인트: ${esc((raw.endpoints || []).join(' / '))}</p>
        <p class="sect-note">“원문 발췌 해시”는 raw 객체의 정렬된 JSON 문자열을 SHA-256 해시한 앞 8자리입니다. 저장된 스냅샷 파일(data/featured/${esc(p.category.key)}.json)의 raw 필드와 같은 값입니다. 전체 대조표는 JS 없이 읽는 <a href="verify.html">정적 검증 페이지</a>에도 있습니다. · <a href="${esc(p.source_url || SOURCE_HOME)}" target="_blank" rel="noopener">GenRank.com에서 이 카테고리 보기</a></p>
      </details>
      <p class="sect-note">원문 발췌 해시(SHA-256 앞 8자리): <b data-rawhash>—</b> · 스냅샷 생성 ${esc(((p.meta || {}).generated_at || '').slice(0, 16).replace('T', ' '))} UTC</p>
    </section>`;
  }

  function detectCategory(text) {
    const t = normalize(text);
    if (!t) return null;
    const scores = new Map();
    const bump = (key, n) => { if (!key) return; scores.set(key, (scores.get(key) || 0) + n); };
    // 1) brand names from featured matrices + index leaders
    if (state.brands && state.brands.map) {
      for (const [name, keys] of Object.entries(state.brands.map)) {
        const nn = normalize(name);
        if (nn.length < 2 || !t.includes(nn)) continue;
        for (const k of keys) bump(k, Math.min(12, nn.length) + (state.indexByKey.get(k) && state.indexByKey.get(k).featured ? 4 : 0));
      }
    }
    // 2) category names from the search index
    for (const c of state.index) {
      const nn = normalize(c.name_ko);
      if (nn.length >= 2 && t.includes(nn)) bump(c.key, Math.min(16, nn.length * 2) + (c.featured ? 4 : 0));
    }
    // 3) aliases
    for (const [alias, key] of Object.entries(ALIASES)) {
      if (t.includes(normalize(alias))) bump(key, 20);
    }
    let best = null, bestScore = 0;
    for (const [k, s] of scores.entries()) {
      if (s > bestScore || (s === bestScore && state.indexByKey.get(k) && state.indexByKey.get(k).featured)) { best = k; bestScore = s; }
    }
    return bestScore >= 4 ? { key: best, score: bestScore } : null;
  }

  function submitAuditFromHome() {
    const text = ($('#auditInput').value || '').trim();
    const msg = $('#auditMsg');
    if (!text) { msg.textContent = 'AI에게 받은 답을 먼저 붙여넣어 주세요.'; return; }
    const det = detectCategory(text);
    if (!det) {
      msg.textContent = '어떤 카테고리 답인지 자동으로 찾지 못했어요. 아래에서 카테고리를 검색해 고르면 붙여넣은 답으로 바로 반문을 만들어 드려요. (답은 이 화면에 잠시 보관됩니다)';
      state.auditText = text;
      $('#searchInput').focus();
      return;
    }
    state.auditText = text;
    state.roundtripText = '';
    msg.textContent = '';
    const c = state.indexByKey.get(det.key);
    msg.textContent = `‘${c ? c.name_ko : det.key}’ 카테고리의 답으로 인식했어요. 반문 리포트를 불러옵니다…`;
    openCategory(det.key, { push: true, audit: true });
  }

  function runExample(id) {
    const ex = EXAMPLES.find((e) => e.id === id);
    if (!ex) return;
    if (state.view === 'home') $('#auditInput').value = ex.text;
    state.auditText = ex.text;
    state.roundtripText = '';
    $('#auditMsg').textContent = '';
    openCategory(ex.key, { push: true, audit: true });
  }

  function norm(s) { return String(s || '').toLowerCase().replace(/\s+/g, ''); }

  // 받침에 맞는 조사. 괄호 병기는 떼고 읽고, 영문·숫자는 한글 읽기에 가깝게 고른다.
  function hasFinal(word) {
    const w = String(word || '').replace(/\s*[(（][^)）]*[)）]\s*$/, '').trim();
    const c = w.slice(-1);
    if (/[가-힣]/.test(c)) return (c.charCodeAt(0) - 0xac00) % 28 !== 0;
    if (/[0-9]/.test(c)) return '013678'.includes(c);
    return /(?:[lmn]|ng|le)$/i.test(w) || /[aeiou][kptc]$/.test(w);
  }
  const pick = (word, pair) => pair.split('/')[hasFinal(word) ? 0 : 1];
  const josa = (word, pair) => String(word == null ? '' : word) + pick(word, pair);
  // 품목에 맞는 비교 기준 (호텔에 ‘안전성·크기·가격’을 묻지 않는다)
  function criteriaFor(name) {
    const n = String(name || '');
    if (/호텔|숙박/.test(n)) return '객실 요금·위치·시설';
    if (/커피머신/.test(n)) return '가격·추출 방식·관리';
    if (/공기청정기|냉난방|가전/.test(n)) return '가격·필터 비용·소음';
    return '안전성·크기·가격';
  }

  // 브랜드 별칭: 같은 브랜드를 다르게 적은 이름을 한 계열로 묶는다 (예: 이케아 = IKEA TROFAST Storage System)
  const BRAND_ALIAS_GROUPS = [
    ['이케아', ['이케아', 'ikea', '스니글라르', 'sniglar']],
    ['삼성전자', ['삼성전자', 'samsung']],
    ['LG전자', ['lg전자', 'lg electronics']],
    ['애플', ['애플', 'apple']],
    ['다이슨', ['다이슨', 'dyson']],
    ['필립스', ['필립스', 'philips']],
    ['네스프레소', ['네스프레소', 'nespresso']],
    ['드롱기', ['드롱기', 'delonghi']],
  ];

  function familyOf(name) {
    const n = norm(name);
    if (!n) return name;
    if (n === '삼성') return '삼성전자';
    for (const [fam, needles] of BRAND_ALIAS_GROUPS) {
      if (needles.some((x) => n.includes(norm(x)))) return fam;
    }
    return name;
  }

  function aliasNeedles(fam) {
    const g = BRAND_ALIAS_GROUPS.find(([f]) => f === fam);
    return g ? g[1] : [fam];
  }

  // 추천·판도 주장만 최상급으로 본다: '가장 큰/가장 저렴한' 같은 속성 최상급은 제외하고,
  // 부정문('가장 인기 있지는 않다', '1위가 아니다')은 같은 절(clause) 안에서 걸러 낸다.
  const SUPERLATIVE_RE = /(?:1위|인기|베스트|많이\s*추천|추천\s*1위|추천\s*(?:해|드려|합니다|돼|됩니다)|대세|끝판왕|가장\s*(?:인기|추천|선호|유명|많이)|제일\s*(?:인기|추천|선호|유명|많이)|최고\s*인기)/;
  const NEGATED_CLAIM_RE = /(?:않다|않는|않아|않고|않으|않을|않습니다|아니다|아닙니다|아니라|아니며|아니고|아닌|없다|없는|없음|없이|없었|없습니다|못하다|못했|못할|못합니다|어렵다|어렵습니다|힘들다|힘듭니다|비추천|과장|틀렸|사실이\s*아니)/;

  function superlativeClauses(text) {
    const out = [];
    String(text || '').split(/[.!?。\n]+/).forEach((sent) => {
      sent.split(/[,，、;；]+/).forEach((clause) => {
        const c = clause.trim();
        if (c && SUPERLATIVE_RE.test(c) && !NEGATED_CLAIM_RE.test(c)) out.push(c);
      });
    });
    return out;
  }

  function pickBrandInClause(clause, matched) {
    const ns = norm(clause);
    let best = null;
    let bestAt = Infinity;
    for (const mt of matched) {
      const needles = [mt.display, ...aliasNeedles(mt.family)];
      for (const nd of needles) {
        const k = ns.indexOf(norm(nd));
        if (k >= 0 && k < bestAt) { best = mt; bestAt = k; }
      }
    }
    return best;
  }

  const CLAIM_LABEL = {
    match: '이번 주 데이터와 일치',
    mixed: '기준 주에 따라 엇갈림',
    diff: '이번 주 데이터와 다름',
    unknown: '데이터로 확인 불가',
  };

  function findDomainsInText(text) {
    const out = [];
    const lower = String(text || '').toLowerCase();
    const re = /(?:https?:\/\/)?(?:[a-z0-9-]+\.)+(?:com|net|org|co\.kr|kr|io|me|app|shop|store)\b/gi;
    let m;
    while ((m = re.exec(lower)) !== null) {
      const d = m[0].replace(/^https?:\/\//, '');
      if (!out.includes(d)) out.push(d);
    }
    const NAME_NEEDLES = ['쿠팡', '다나와', '올리브영', '커뮤니티', '정부', '공공', '뉴스', '언론', 'naver', 'coupang', '네이버 블로그', '네이버', '유튜브', '인스타'];
    for (const [needle, type] of SITE_TYPE_HINTS) {
      if (lower.includes(needle) && NAME_NEEDLES.includes(needle) && !out.some((d) => d.includes(needle))) {
        out.push(`${needle}*`);
      }
    }
    for (const [needle] of OFFICIAL_HINTS) {
      if (lower.includes(needle) && !out.some((d) => d.includes(needle))) {
        out.push(`${needle}*`);
      }
    }
    return out.slice(0, 10);
  }

  function guessType(domain, p) {
    const doms = ((p.citations || {}).domains) || [];
    const hit = doms.find((d) => d.domain === domain);
    if (hit) return hit.type;
    const d = domain.toLowerCase();
    for (const [needle, type] of SITE_TYPE_HINTS) if (d.includes(needle)) return type;
    for (const [needle, type] of OFFICIAL_HINTS) if (d.includes(needle)) return type;
    return 'other';
  }

  function weekLabelFromStart(ws) {
    // GenRank week_start is a Sunday; its ISO week is the week of the following Monday.
    // (2026-12-20 → 2026-52주, 2025-12-28 → 2026-01주, 2027-01-03 → 2027-01주 — never 0/negative weeks)
    const t = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(ws || ''));
    if (!t) return ws || '—';
    const d = new Date(Date.UTC(Number(t[1]), Number(t[2]) - 1, Number(t[3])));
    if (isNaN(d.getTime())) return ws || '—';
    const mon = new Date(d.getTime() + 86400000);
    const day = mon.getUTCDay() || 7;
    const thu = new Date(mon.getTime() + (4 - day) * 86400000);
    const year = thu.getUTCFullYear();
    const jan1 = new Date(Date.UTC(year, 0, 1));
    const week = Math.ceil((((thu - jan1) / 86400000) + 1) / 7);
    return `${year}-${String(week).padStart(2, '0')}주`;
  }

  function analyzeAudit(p, raw) {
    const m = p.matrix;
    const v = p.verdict || {};
    const leader = v.leader || {};
    const leaderName = leader.name || '';
    const leaderFam = familyOf(leaderName);
    if (!m || !m.rows || !m.rows.length) return { empty: true };
    const rankings = p.rankings || [];
    const rankByFam = new Map();
    rankings.forEach((r) => { const f = familyOf(r.name); if (!rankByFam.has(f)) rankByFam.set(f, r); });
    const famRows = new Map();
    for (const r of m.rows) { const f = familyOf(r.name); if (!famRows.has(f)) famRows.set(f, []); famRows.get(f).push(r); }
    // 4주 언급 합계는 GenRank.com 원문 행(row) 기준 순위 — 별칭 병합은 '답에 나온 브랜드 인식'에만 쓴다
    const rowsByTotal = [...m.rows].sort((a, b) => ((b.total && b.total.mentions) || 0) - ((a.total && a.total.mentions) || 0));
    const rank4ByFam = new Map();
    const total4ByFam = new Map();
    rowsByTotal.forEach((r, i) => { const f = familyOf(r.name); if (!rank4ByFam.has(f)) { rank4ByFam.set(f, i + 1); total4ByFam.set(f, (r.total && r.total.mentions) || 0); } });
    const famTotals = total4ByFam;

    // 1) 답에 나온 브랜드 계열 — 긴 이름부터 직접 대조하고, 남은 글에서 별칭을 찾는다
    const tNorm = norm(raw);
    let work = tNorm;
    const famMatch = new Map();
    const names = [...(m.all_names || m.rows.map((r) => r.name))].sort((a, b) => norm(b).length - norm(a).length);
    for (const name of names) {
      const nn = norm(name);
      if (nn.length < 2) continue;
      const at = work.indexOf(nn);
      if (at < 0) continue;
      const fam = familyOf(name);
      if (!famMatch.has(fam)) famMatch.set(fam, { first: at, hits: 0, needle: name });
      famMatch.get(fam).hits += work.split(nn).length - 1;
      work = work.split(nn).join('□'.repeat(nn.length));
    }
    for (const [fam, needles] of BRAND_ALIAS_GROUPS) {
      if (famMatch.has(fam) || !famRows.has(fam)) continue;
      for (const nd of needles) {
        const k = work.indexOf(norm(nd));
        if (k >= 0) {
          famMatch.set(fam, { first: k, hits: 1, needle: nd });
          work = work.split(norm(nd)).join('□'.repeat(norm(nd).length));
          break;
        }
      }
    }
    const matched = [];
    for (const [fam, info] of famMatch.entries()) {
      const rows = famRows.get(fam) || [];
      const rk = rankByFam.get(fam) || null;
      const rep = rows.find((r) => familyOf(r.name) === fam) || rows[0] || null;
      matched.push({
        family: fam,
        display: rep ? rep.name : fam,
        rows: rows.map((r) => r.name),
        viaAlias: info.needle !== (rep ? rep.name : fam) && rows.length > 0,
        first: info.first, hits: info.hits,
        weekly: rk, rank4: rank4ByFam.get(fam) || null, total4: famTotals.get(fam) || 0,
      });
    }
    // 답변 등장 순서가 곧 '답의 1순위'. GenRank 순위로 다시 정렬하면 답에 없던 브랜드가 1순위가 되는 순환이 생긴다.
    matched.sort((a, b) => (a.first - b.first) || (b.hits - a.hits));
    if (!matched.length) return { empty: false, matched: [], primary: null, omitted: [], claim: null, tops: [] };
    const primary = matched[0];

    // 2) 누락 — 이번 주 상위 3위 + 4주 언급 상위 3위 안에 있지만 답에 없는 계열
    const omitted = [];
    const addOmitted = (name, why) => {
      const fam = familyOf(name);
      if (famMatch.has(fam) || omitted.some((x) => x.family === fam)) return;
      const surfHits = (v.per_surface || []).filter((s) => String(s.top_name || '').split(' · ').some((n) => familyOf(n.trim()) === fam));
      const surfTxt = surfHits.map((s) => `${s.name} 최다 언급 ${s.top_mentions}/${s.trials}`).join(' · ');
      const rk = rankByFam.get(fam) || null;
      omitted.push({
        family: fam, name, why, surfTxt,
        score: rk ? rk.score : null, weeklyRank: rk ? rk.rank : null, prevRank: rk ? rk.previous_rank : null,
        total4: famTotals.get(fam) || 0, rank4: rank4ByFam.get(fam) || null,
      });
    };
    rankings.slice(0, 3).forEach((r) => addOmitted(r.name, `이번 주 종합 ${r.rank}위 · score ${fmtNum(r.score, 4)}`));
    rowsByTotal.slice(0, 3).forEach((r) => addOmitted(r.name, `4주 언급 합계 ${fmtInt((r.total && r.total.mentions) || 0)}회 (${rank4ByFam.get(familyOf(r.name))}위)`));

    // 3) 유통기한 — 답이 최상급 표현으로 지목한 브랜드(없으면 답의 1순위)가 어느 주의 판도인지
    let claimed = null;
    let claimedClause = null;
    for (const clause of superlativeClauses(raw)) {
      const hit = pickBrandInClause(clause, matched);
      if (hit) { claimed = hit; claimedClause = String(clause).trim(); break; }
    }
    const claimedBy = claimed ? 'superlative' : 'primary';
    if (!claimed) claimed = primary;

    const df = state.diffByKey.get(p.category.key) || null;
    const claim = evaluateClaim(p, claimed, leaderFam, leader, rankByFam, rank4ByFam, famTotals, df);
    claim.claimedBy = claimedBy;
    claim.claimedClause = claimedClause;

    // 4) 쏠림 — 인용 출처 구조 + 답에 적힌 출처 대조
    const ix = (p.citations || {}).index || null;
    const domainsInText = findDomainsInText(raw);
    const textTypes = {};
    domainsInText.forEach((d) => { const ty = guessType(d, p); (textTypes[ty] = textTypes[ty] || []).push(d.replace('*', '')); });
    const tops = [...new Set((v.per_surface || []).map((s) => familyOf(String(s.top_name || '').split(' · ')[0].trim())).filter(Boolean))];

    return { empty: false, matched, primary, omitted, claim, ix, domainsInText, textTypes, tops };
  }

  function evaluateClaim(p, claimed, leaderFam, leader, rankByFam, rank4ByFam, famTotals, df) {
    const fam = claimed.family;
    const rk = claimed.weekly || rankByFam.get(fam) || null;
    const rank4 = claimed.rank4 || rank4ByFam.get(fam) || null;
    const total4 = famTotals.get(fam) || 0;
    const prevFromDiff = df && familyOf(df.leader_from || '') === fam ? { score: df.score_from, label: df.from_label || (state.diff && state.diff.from_label) || (state.diff && state.diff.from_week) || df.from_week } : null;
    let lastTopWeek = null;
    const hs = ((p.history || {}).series || []).find((s) => familyOf(s.name) === fam) || null;
    if (hs) {
      const pts = [...(hs.points || [])].reverse();
      const hit1 = pts.find((pt) => pt.rank === 1);
      if (hit1) lastTopWeek = hit1.week_start;
    }
    let tone = 'unknown', verdict = CLAIM_LABEL.unknown;
    if (fam === leaderFam) { tone = 'match'; verdict = CLAIM_LABEL.match; }
    else if (rk && rk.previous_rank === 1) { tone = 'mixed'; verdict = CLAIM_LABEL.mixed; }
    else if (rank4 === 1) { tone = 'mixed'; verdict = CLAIM_LABEL.mixed; }
    else if (rk || rank4) { tone = 'diff'; verdict = CLAIM_LABEL.diff; }
    return {
      claimed, family: fam, display: claimed.display, tone, verdict,
      weekly: rk, rank4, total4, prevFromDiff, lastTopWeek, lastTopWeekLabel: lastTopWeek ? weekLabelFromStart(lastTopWeek, p.week.week_start, p.week.week_label) : null,
      leaderName: leader.name || '', leaderFam, leaderScore: leader.score != null ? leader.score : null,
      leaderTotal4: famTotals.get(leaderFam) || 0, leaderRank4: rank4ByFam.get(leaderFam) || null,
    };
  }

  function claimToneClass(tone) {
    return { match: 'cl-match', mixed: 'cl-mixed', diff: 'cl-diff', unknown: 'cl-unknown' }[tone] || 'cl-unknown';
  }

  function buildQuestions(p, a) {
    const cat = p.category || {};
    const claim = a.claim;
    const claimedName = claim.display;
    const leadName = claim.leaderName || '이번 주 1위';
    const qs = [];
    // Q1 누락
    if (a.omitted.length) {
      const names = a.omitted.slice(0, 2).map((x) => x.name).join(', ');
      const crit = criteriaFor(cat.name_ko);
      qs.push(`${cat.name_ko} 추천에서 ${names}${pick(names, '이/가')} 빠진 이유가 있나요? ${josa(names, '과/와')} ${josa(claimedName, '을/를')} ${crit}${pick(crit, '으로/로')} 비교하고, 항목마다 출처를 달아 주세요.`);
    } else {
      const alt = (a.matched[1] && a.matched[1].display) || leadName;
      const crit = criteriaFor(cat.name_ko);
      qs.push(`다른 AI들이 많이 꼽은 ${josa(alt, '과/와')} ${josa(claimedName, '을/를')} ${crit}${pick(crit, '으로/로')} 비교하고, 항목마다 출처를 달아 주세요.`);
    }
    // Q2 유통기한 — 답에 실제로 적힌 구절만 따옴표에 넣는다(없으면 따옴표 없이 묻는다)
    const cc = claim.claimedClause ? `‘${claim.claimedClause}’` : null;
    if (claim.tone === 'match') {
      const gap = (p.verdict || {}).rank_gap || {};
      qs.push(`${cc ? cc + '라는 판단이' : '이 추천이'} 이번 주 자료 기준으로 맞다면, 1위 격차 ${gap.gap_pct != null ? gap.gap_pct + '%' : '—'}가 다음 주에도 유지될 근거와 기준 날짜를 알려 주세요.`);
    } else {
      qs.push(`${cc ? cc + '라는 말은' : '이 추천은'} 언제 자료 기준인가요? 최근 1~2주 자료로 다시 확인하고 기준 날짜를 밝혀 주세요.`);
    }
    // Q3 쏠림
    const doms = Object.keys(a.textTypes || {});
    if (doms.length) {
      const domTxt = doms.map((ty) => `${(a.textTypes[ty] || []).join(', ')}(${TYPE_LABELS[ty] || ty})`).join(' · ');
      qs.push(`추천 근거가 ${domTxt} 쪽에 치우친 것 같습니다. 쇼핑몰·블로그 말고 제조사 공식 사양이나 안전 인증 자료로도 확인되나요? 출처 유형별로 나눠 다시 답해 주세요.`);
    } else {
      qs.push('추천 근거가 쇼핑몰·블로그 말고 제조사 공식 사양이나 안전 인증 자료로도 확인되나요? 출처 유형별로 나눠 다시 답해 주세요.');
    }
    return qs;
  }

  function conditionsHtml(p, a) {
    const v = p.verdict || {};
    const gap = v.rank_gap || {};
    const ix = (p.citations || {}).index || null;
    const df = state.diffByKey.get(p.category.key) || null;
    const ml4 = v.mentions_leader_4w || null;
    const leaderName = (v.leader || {}).name || '';
    const tops = a.tops || [];
    const st = (t, label) => `<span class="cond-st cs-${t}">${esc(label)}</span>`;
    const rows = [];
    if (gap.gap_pct == null) rows.push([st('na', '확인 불가'), '선두 불확실', '1위 격차를 계산할 수 없음', '—']);
    else if (gap.gap_pct < 5) rows.push([st('warn', '주의'), '선두 불확실', `1위 격차 ${gap.gap_pct}% (기준 5% 미만) — 다음 주 역전 가능`, '2위와 가격·조건을 직접 비교']);
    else rows.push([st('ok', '통과'), '선두 불확실', `1위 격차 ${gap.gap_pct}% (기준 5% 이상) · 2위 ${gap.runner_up || '—'} ${gap.runner_up_score != null ? fmtNum(gap.runner_up_score, 4) : ''}`, '격차가 유지되는지 다음 주 확인']);
    if (df && df.flipped) rows.push([st('warn', '주의'), '판도 변동', `${df.from_label || '지난주'} ${df.leader_from} → ${df.to_label || '이번 주'} ${df.leader_to} (1위 격차 ${df.gap_from_pct}% → ${df.gap_to_pct}%)`, '이번 주 데이터만으로 단정하지 않기']);
    else if (df) rows.push([st('ok', '통과'), '판도 변동', `지난주와 1위 동일 (${df.leader_to || leaderName}) · 격차 ${df.gap_from_pct != null ? df.gap_from_pct + '%' : '—'} → ${df.gap_to_pct != null ? df.gap_to_pct + '%' : '—'}`, '주간 변동 계속 확인']);
    else rows.push([st('na', '확인 불가'), '판도 변동', '지난주 비교 데이터 없음', '—']);
    if (ml4 && ml4.name && ml4.name !== leaderName) rows.push([st('warn', '주의'), '단기 반짝', `주간 1위 ${leaderName} ≠ 4주 언급 합계 1위 ${ml4.name} ${ml4.mentions}회 (${leaderName} ${ml4.leader_mentions}회)`, '4주 합계 기준도 함께 확인']);
    else if (ml4) rows.push([st('ok', '통과'), '단기 반짝', `주간 1위와 4주 언급 합계 1위 모두 ${ml4.name} ${ml4.mentions}회`, '—']);
    else rows.push([st('na', '확인 불가'), '단기 반짝', '4주 언급 데이터 없음', '—']);
    const topTxt = tops.join(', ') || '—';
    rows.push([st(tops.length >= 4 ? 'warn' : 'ok', tops.length >= 4 ? '주의' : '통과'), 'AI 합의 낮음', `6개 AI 최다 언급이 별칭 병합 후 ${tops.length}종 (${topTxt}) · 기준 4종 이상`, tops.length >= 4 ? 'AI별 1위가 다르면 가격·조건을 직접 비교' : '—']);
    if (ix && ix.hhi != null) {
      const shop = ix.top_named_type && ix.top_named_type.type === 'shopping' ? ix.top_named_type.cited_pct : null;
      const topDom = ix.top_domain ? ix.top_domain.share_pct : null;
      const warn = (shop != null && Number(shop) >= 50) || (topDom != null && Number(topDom) >= 25);
      rows.push([st(warn ? 'warn' : 'ok', warn ? '주의' : '통과'), '출처 쏠림', `쇼핑 출처 ${shop != null ? fmtNum(shop, 1) + '%' : '—'} (기준 50%) · 최다 도메인 ${ix.top_domain ? ix.top_domain.domain + ' ' + fmtNum(topDom, 1) + '%' : '—'} (기준 25%)`, warn ? '쇼핑몰·블로그 말고 공식 사양·인증 자료 확인' : '—']);
    } else {
      rows.push([st('na', '확인 불가'), '출처 쏠림', '인용 통계 없음', '—']);
    }
    return `<div class="cond-table" role="table" aria-label="사기 전 확인 조건">
      <div class="cond-row cond-head" role="row"><span>상태</span><span>조건</span><span>근거 수치(원문·자체 계산)</span><span>할 일</span></div>
      ${rows.map((r) => `<div class="cond-row" role="row"><span>${r[0]}</span><span class="cond-name">${esc(r[1])}</span><span>${esc(r[2])}</span><span>${esc(r[3])}</span></div>`).join('')}
    </div>`;
  }

  /* ------------------------------------------------------------------ */
  /* 왕복 감사 — 반문 뒤 받은 AI 2차 답변을 1차 답과 대조 (로컬·정적 규칙)   */
  /* ------------------------------------------------------------------ */

  // 2차 답에서 대상 이름이 '제외/일부러 뺐다'는 문장에만 나오는지
  function mentionRejected(text, name) {
    const n = (x) => String(x).toLowerCase().replace(/\s+/g, '');
    const sents2 = String(text || '').split(/[.!?\n]+/).map((s) => s.trim()).filter(Boolean);
    const hit = sents2.filter((s) => n(s).includes(n(name)));
    if (!hit.length) return false;
    const rej = /뺐|빼놓|빼고|제외|부족|추천하지\s*않|추천드리지\s*않|권하지\s*않/;
    return hit.every((s) => rej.test(s));
  }

  function analyzeRoundtrip(p, firstText, secondText) {
    const a1 = analyzeAudit(p, firstText);
    const a2 = analyzeAudit(p, secondText);
    const w = p.week || {};
    const v = p.verdict || {};
    const leader = v.leader || {};
    const leaderName = leader.name || '';
    const leaderScore = leader.score != null ? fmtNum(leader.score, 4) : '—';
    const cur = w.week_label || '';
    const matched2 = a2.matched || [];
    const omitted1 = a1.omitted || [];
    const target = omitted1.length ? omitted1[0] : null;
    const targetName = target ? target.name : leaderName;
    const targetFam = familyOf(targetName);
    const hit2 = matched2.find((m) => m.family === targetFam) || null;
    const low2 = norm(secondText);
    const mentioned = !!hit2 || aliasNeedles(targetFam).some((nd) => low2.includes(norm(nd)));
    // 이름이 나왔더라도 '일부러 뺐습니다/제외했습니다'처럼 제외 문장뿐이면 보완으로 보지 않는다
    const rejected = mentioned && mentionRejected(secondText, targetName);
    const present = mentioned && !rejected;
    const items = [];

    // ① 누락 1위 보완
    let missStatus; let missBefore; let missAfter;
    if (target) {
      missStatus = present ? 'fixed' : 'open';
      missBefore = `‘${targetName}’ 없음 (${target.why}, 4주 ${fmtInt(target.total4)}회)`;
      if (present) {
        const pos = hit2 && hit2.weekly ? ` — 이번 주 ${hit2.weekly.rank}위` : '';
        missAfter = `‘${targetName}’ 등장${pos}`;
      } else if (rejected) {
        missAfter = `‘${targetName}’ 이름은 나왔지만 2차 답이 추천에서는 제외한다고 밝힘 — 보완 아님`;
      } else {
        missAfter = `‘${targetName}’ 여전히 없음 (2차 답 누락 ${(a2.omitted || []).length}개)`;
      }
    } else {
      missStatus = present ? 'kept' : 'open';
      missBefore = `누락 없음 (종합 1위 ‘${leaderName}’ 포함)`;
      missAfter = present ? `‘${leaderName}’ 유지` : `‘${leaderName}’ 누락`;
    }
    items.push({ key: 'missing', name: '① 누락 1위', status: missStatus, label: RT_LABELS[missStatus], before: missBefore, after: missAfter });

    // ② 유통기한(순위 주장) 교정
    const c1 = a1.claim || null;
    const c2 = a2.claim || null;
    const t1 = c1 ? c1.tone : 'unknown';
    const t2 = c2 ? c2.tone : 'unknown';
    let expStatus;
    if (t2 === 'match' && t1 !== 'match') expStatus = 'fixed';
    else if (t2 === 'match' && t1 === 'match') expStatus = 'kept';
    else if (t1 === 'match' && t2 !== 'match') expStatus = 'regressed';
    else expStatus = 'open';
    const expBefore = c1 ? `‘${c1.display}’ — ${c1.verdict}` : '판정 불가';
    const expAfter = c2
      ? `‘${c2.display}’ — ${c2.verdict} (이번 주 1위 ${leaderName} ${leaderScore})`
      : `브랜드 미인식 — 이번 주 1위 ${leaderName} ${leaderScore}`;
    items.push({ key: 'expiry', name: '② 유통기한', status: expStatus, label: RT_LABELS[expStatus], before: expBefore, after: expAfter });

    // ③ 출처 쏠림 완화
    const tt1 = a1.textTypes || {};
    const tt2 = a2.textTypes || {};
    const srcSummary = (tt) => {
      const keys = Object.keys(tt);
      if (!keys.length) return '출처 표기 없음';
      return keys.map((ty) => `${(tt[ty] || []).slice(0, 2).join(', ')}(${RT_TYPE_LABELS[ty] || TYPE_LABELS[ty] || ty})`).join(' · ');
    };
    const hasOfficial = (tt) => Object.keys(tt).some((ty) => ty === 'reference' || ty === 'public');
    let biasStatus;
    if (hasOfficial(tt2)) biasStatus = 'fixed';
    else if (Object.keys(tt2).length > Object.keys(tt1).length) biasStatus = 'partial';
    else biasStatus = 'open';
    items.push({ key: 'bias', name: '③ 출처 쏠림', status: biasStatus, label: RT_LABELS[biasStatus], before: srcSummary(tt1), after: srcSummary(tt2) });

    const passCount = items.filter((it) => it.status === 'fixed' || it.status === 'kept').length;
    const fixedCount = items.filter((it) => it.status === 'fixed').length;
    const remaining = items.filter((it) => it.status === 'open' || it.status === 'partial' || it.status === 'regressed');
    let overall; let overallTone;
    if (passCount === 3) { overall = '왕복 감사 통과 — 3개 항목 모두 보완되었습니다'; overallTone = 'ok'; }
    else if (fixedCount === 0 && passCount === 0) { overall = '아직 미보완 — 2차 반문을 다시 보내 보세요'; overallTone = 'warn'; }
    else { overall = `부분 보완 — 3개 항목 중 ${passCount}개 통과`; overallTone = 'warn'; }

    const alt = matched2.length > 1 ? matched2[1].display : (a2.primary ? a2.primary.display : leaderName);
    const questions = [];
    remaining.forEach((it) => {
      if (it.key === 'missing') {
        const crit2 = criteriaFor((p.category || {}).name_ko || '');
        questions.push(`2차 답에도 ${targetName}${pick(targetName, '이/가')} 아직 없습니다. ${josa(targetName, '과/와')} ${josa(alt, '을/를')} 같은 기준(${crit2}·사용 기간)${pick(crit2, '으로/로')} 비교하고, 항목마다 제조사 공식 사양 출처를 달아 주세요.`);
      } else if (it.key === 'expiry') {
        const disp = c2 ? c2.display : leaderName;
        questions.push(`2차 답에서도 ‘${disp}’가 가장 인기라는 표현이 남아 있습니다. ${cur}(${w.week_start} 측정) 기준 종합 1위는 ${leaderName}(${leaderScore})입니다. 기준 주와 근거 자료를 명시해 다시 정리해 주세요.`);
      } else {
        const keysForList = Object.keys(tt2).length ? Object.keys(tt2) : Object.keys(tt1);
        const tlist = keysForList.length ? keysForList.map((t) => RT_TYPE_LABELS[t] || TYPE_LABELS[t] || t).join(', ') : '출처';
        questions.push(`2차 답의 출처가 ${tlist} 쪽에 머물러 있습니다. 쇼핑몰·블로그가 아니라 제조사 공식 사양서·안전 인증(KC)·시험성적서를 유형별로 나눠 제시해 주세요.`);
      }
    });
    const closing = '왕복 감사 통과 — 1차 답의 누락·유통기한·쏠림이 2차 답에서 모두 보완되었습니다. 이제 ‘사기 전 확인 조건’ 5개와 2차 답에 적힌 출처를 직접 확인하세요.';
    return {
      items, overall, overallTone, passCount, fixedCount, remaining, questions, closing,
      note: '이 판정은 1차·2차 답의 텍스트에 브랜드 이름과 출처 표현이 등장하는지만 대조한 자체 계산입니다. 2차 답에 적힌 ‘공식 사양’이 실제 페이지인지, 그 내용이 정확한지는 확인하지 않습니다.',
    };
  }

  function roundtripHtml(rt) {
    const rows = rt.items.map((it) => `<div class="rt-row" role="row"><span class="rt-name">${esc(it.name)}</span><span class="rt-before">${esc(it.before)}</span><span class="rt-after">${esc(it.after)}</span><span><span class="rt-badge-inline rt-${RT_TONE[it.status]}">${esc(it.label)}</span></span></div>`).join('');
    let tail;
    if (rt.questions.length) {
      const combined = '2차 답을 확인했습니다. 아직 부족한 부분이 있어 아래를 다시 확인해 주세요.\n' + rt.questions.map((q, i) => `${i + 1}. ${q}`).join('\n');
      tail = `<h4 style="margin-top:10px">2차 반문 — 아직 부족한 항목</h4>
        <ol class="ask-list">${rt.questions.map((q) => `<li><span class="ask-q">${esc(q)}</span><button class="btn small" type="button" data-copyq="${esc(q)}">복사</button></li>`).join('')}</ol>
        <div class="ask-combined"><button class="btn primary" type="button" data-copyq="${esc(combined)}">2차 반문 한 번에 복사</button></div>`;
    } else {
      tail = `<p class="rt-closing"><b>${esc(rt.closing)}</b></p>`;
    }
    return `<div class="audit-block rt-block" role="group" aria-label="왕복 감사 Before/After">
      <div class="rt-head-line"><span class="rt-overall rt-${rt.overallTone}">${esc(rt.overall)}</span><span class="badge-derived">자체 계산</span></div>
      <div class="rt-table" role="table" aria-label="왕복 감사 Before/After 비교">
        <div class="rt-row rt-headrow" role="row"><span>점검 항목</span><span>1차 답 (Before)</span><span>2차 답 (After)</span><span>판정</span></div>
        ${rows}
      </div>
      ${tail}
      <p class="sect-note">${esc(rt.note)}</p>
    </div>`;
  }

  function runRoundtrip(p, text) {
    const out = $('#roundtripReport');
    if (!out) return;
    const raw = String(text || '').trim();
    if (!raw) { out.innerHTML = '<p class="sect-sub">2차 답변을 붙여넣어 주세요.</p>'; return; }
    const rt = analyzeRoundtrip(p, state.auditText || '', raw);
    out.innerHTML = roundtripHtml(rt);
  }

  function runAudit(p, text) {
    const raw = String(text || '').trim();
    const out = $('#auditReport');
    if (!out) return;
    if (!raw) { out.innerHTML = '<p class="sect-sub">답을 붙여넣어 주세요.</p>'; return; }
    state.auditText = raw;
    const a = analyzeAudit(p, raw);
    const exForRt = EXAMPLES.find((e) => e.key === p.category.key);
    const exampleSecond = exForRt && exForRt.second ? exForRt.second : '';
    if (a.empty) {
      out.innerHTML = '<p class="sect-lead">이 카테고리는 AI별 비교 데이터(matrix)가 아직 없어 반문을 만들 수 없어요.</p>';
      return;
    }
    if (!a.matched.length) {
      out.innerHTML = `<div class="audit-badge tone-neutral">${esc(CLAIM_LABEL.unknown)}</div>
        <p class="sect-lead">이 답에서 이 카테고리의 상위 50개 브랜드 이름을 찾지 못했어요. 다른 카테고리 답이거나, 목록 밖 브랜드일 수 있어요. (틀렸다는 뜻은 아닙니다)</p>
        <p class="sect-note">브랜드 이름이 답에 그대로 들어 있을 때만 찾습니다. 답의 맥락·평가는 해석하지 않습니다.</p>`;
      return;
    }
    const v = p.verdict || {};
    const w = p.week || {};
    const cat = p.category || {};
    const ix = a.ix;
    const claim = a.claim;
    const leaderName = claim.leaderName || '이번 주 1위';
    const leaderScore = claim.leaderScore != null ? fmtNum(claim.leaderScore, 4) : '—';
    const primary = a.primary;
    const primaryNotLeader = familyOf(primary.family) !== familyOf(leaderName);

    // ① 누락 카드
    const topOmitted = a.omitted[0] || null;
    const omittedRank = topOmitted && topOmitted.weeklyRank ? `종합 ${topOmitted.weeklyRank}위` : '4주 언급 상위';
    const card1Title = topOmitted
      ? `이번 주 ${omittedRank} ‘${topOmitted.name}’${pick(topOmitted.name, '이/가')} 이 답에 없습니다`
      : '이번 주 상위 3위 안의 이름은 답에 모두 있습니다';
    const card1Lines = [];
    if (topOmitted) {
      card1Lines.push(`이번 주(${esc(w.week_label || '')}) ${esc(omittedRank)} <b>${esc(topOmitted.name)}</b>${topOmitted.score != null ? `(score ${fmtNum(topOmitted.score, 4)})` : ''}${pick(topOmitted.name, '이/가')} 받으신 답에 없습니다.${topOmitted.surfTxt ? ` 6개 AI 중 ${esc(topOmitted.surfTxt)}.` : ''}${topOmitted.total4 ? ` 4주 언급 합계 ${fmtInt(topOmitted.total4)}회(${topOmitted.rank4}위).` : ''}`);
      const rest = a.omitted.slice(1);
      if (rest.length) card1Lines.push(`그 밖에 답에 없는 상위 이름: ${rest.map((x) => `${esc(x.name)} (${esc(x.why)})`).join(' · ')}`);
      if (primaryNotLeader) card1Lines.push(`답의 1순위 ‘${esc(primary.display)}’는 이번 주 종합 ${primary.weekly ? primary.weekly.rank + '위' : (primary.rank4 ? '주간 상위 10 밖(4주 ' + primary.rank4 + '위)' : '순위권 밖')}${primary.weekly ? `(score ${fmtNum(primary.weekly.score, 4)})` : ''}입니다.`);
    } else {
      card1Lines.push(`이번 주 종합 상위 3위와 4주 언급 상위 3위 안의 이름이 모두 답에 들어 있습니다. 다만 없는 것이 틀렸다는 뜻은 아닙니다.`);
    }
    const card1 = `<article class="rebut-card rc-missing">
      <div class="rebut-head"><span class="rebut-no">①</span><span class="rebut-type">누락</span><span class="claim-label cl-mixed">${a.omitted.length ? '빠진 이름 ' + a.omitted.length + '개' : '누락 없음'}</span><span class="badge-raw">원문 수치</span></div>
      <h3 class="rebut-title">${esc(card1Title)}</h3>
      ${card1Lines.map((l) => `<p class="rebut-p">${l}</p>`).join('')}
    </article>`;

    // ② 유통기한 카드
    const rk = claim.weekly;
    const prevLabel = state.diff && state.diff.from_label ? state.diff.from_label : weekLabelFromStart(p.week.previous_week || '', w.week_start, w.week_label);
    const curLabel = w.week_label || '';
    const claimLines = [];
    if (claim.tone === 'match') {
      claimLines.push(`이번 주(${esc(curLabel)}) 종합 1위가 <b>${esc(claim.display)}</b>입니다(score ${claim.leaderScore != null ? fmtNum(claim.leaderScore, 4) : '—'}). 이번 주 데이터와 일치합니다.`);
    } else if (claim.tone === 'mixed') {
      const prevLbl = claim.prevFromDiff ? claim.prevFromDiff.label : prevLabel;
      const prevSc = claim.prevFromDiff ? fmtNum(claim.prevFromDiff.score, 4) : null;
      const prevTxt = rk && rk.previous_rank === 1 ? `지난주(${esc(prevLbl)}) 1위는 ${esc(claim.display)}${prevSc ? `(${prevSc})` : ''}였지만 이번 주에는 ${esc(rk.rank)}위${rk.score != null ? `(score ${fmtNum(rk.score, 4)})` : ''}입니다.` : `이번 주 ${esc(rk ? (rk.rank + '위' + (rk.score != null ? `(score ${fmtNum(rk.score, 4)})` : '')) : '상위 10 밖')}입니다.`;
      claimLines.push(`${prevTxt} 이번 주 종합 1위는 <b>${esc(leaderName)}</b>(${leaderScore})입니다.`);
      if (claim.rank4 === 1 && claim.leaderName) claimLines.push(`4주 언급 합계로는 ${esc(claim.display)} ${fmtInt(claim.total4)}회(${claim.rank4}위) vs ${esc(leaderName)} ${fmtInt(claim.leaderTotal4)}회(${claim.leaderRank4 || '—'}위) — 4주 합계 기준으로는 ${esc(claim.display)}가 여전히 1위입니다. 주간과 4주 기준이 엇갈립니다.`);
    } else if (claim.tone === 'diff') {
      claimLines.push(`이번 주(${esc(curLabel)}) ${esc(claim.display)}의 위치는 ${rk ? `${rk.rank}위(score ${fmtNum(rk.score, 4)})` : `4주 언급 ${claim.rank4 || '—'}위`}입니다. 이번 주 종합 1위는 <b>${esc(leaderName)}</b>(${leaderScore})입니다. 이번 주 데이터와 다릅니다.`);
    } else {
      claimLines.push(`‘${esc(claim.display)}’의 주간 순위·4주 언급 데이터를 찾지 못해 판도를 판정할 수 없습니다.`);
    }
    if (claim.lastTopWeekLabel) claimLines.push(`답의 1순위가 1위였던 가장 최근 주: ${esc(claim.lastTopWeekLabel)} (${esc(claim.lastTopWeek)}). <span class="badge-derived">자체 계산</span>`);
    claimLines.push(`판정 기준: 답이 최상급 표현(‘가장·인기·많이 추천’ 등)으로 지목한 브랜드${claim.claimedBy === 'primary' ? '가 없으면 답의 1순위' : ''}를 이번 주 순위·지난주 순위·4주 언급 합계와 대조합니다.`);
    const card2 = `<article class="rebut-card rc-expiry">
      <div class="rebut-head"><span class="rebut-no">②</span><span class="rebut-type">유통기한</span><span class="claim-label ${claimToneClass(claim.tone)}">${esc(claim.verdict)}</span><span class="badge-derived">자체 계산</span></div>
      <h3 class="rebut-title">${esc(claim.claimedBy === 'superlative' ? `‘${josa(claim.display, '이/가')} 가장 인기’는 ${claim.tone === 'match' ? '이번 주' : (claim.lastTopWeekLabel || '지난')} 판도와 ${claim.tone === 'match' ? '일치합니다' : (claim.tone === 'mixed' ? '일치하지만 이번 주엔 아닙니다' : '다릅니다')}` : `답의 1순위 ‘${claim.display}’의 최근 판도`)}</h3>
      ${claimLines.map((l) => `<p class="rebut-p">${l}</p>`).join('')}
    </article>`;

    // ③ 쏠림 카드
    let card3Title = '출처 구조 통계가 없습니다';
    const card3Lines = [];
    if (ix && Array.isArray(ix.types)) {
      const cited = (p.citations && p.citations.totals) ? p.citations.totals.cited_answers : ix.cited_answers;
      const answers = (p.citations && p.citations.totals) ? p.citations.totals.answers : null;
      const tt = ix.top_named_type;
      card3Title = tt ? `인용 답변 ${fmtInt(cited)}개 중 ${fmtInt(tt.responses)}개(${fmtNum(tt.cited_pct, 1)}%)가 ${tt.label} 출처${ix.top_domain ? `, 최다 도메인 ${ix.top_domain.domain} ${fmtInt(ix.top_domain.responses)}답변(${fmtNum(ix.top_domain.share_pct, 1)}%)` : ''}` : '출처 구조';
      card3Lines.push(`이 카테고리 AI 답변 ${answers != null ? fmtInt(answers) + '개' : '—'} 중 ${fmtInt(cited)}개가 출처를 인용했습니다(이번 주 1주 · 표면별 답변 합산). <span class="badge-raw">원문 수치</span>`);
      const typeRows = ix.types.filter((t) => t.type !== 'other' && t.responses > 0).slice(0, 4).map((t) => `${t.label} ${fmtInt(t.responses)}(${fmtNum(t.cited_pct, 1)}%)`).join(' · ');
      card3Lines.push(`구체 유형별(인용 답변 대비): ${typeRows} · 유형 HHI ${Number(ix.hhi).toFixed(3)} (다양성 ${ix.diversity_pct}/100) <span class="badge-derived">자체 계산</span>`);
      if (a.domainsInText.length) {
        const parts = Object.entries(a.textTypes).map(([ty, ds]) => {
          const typeHit = ix.types.find((t) => t.type === ty);
          return `${ds.join(', ')}(${TYPE_LABELS[ty] || ty}${typeHit ? ` — 인용 답변의 ${fmtNum(typeHit.cited_pct, 1)}%` : ''})`;
        });
        card3Lines.push(`받으신 답에서 찾은 출처: ${esc(parts.join(' · '))}. 이 카테고리 최다 구체 유형 ‘${esc(tt ? tt.label : '—')}’ ${tt ? fmtNum(tt.cited_pct, 1) + '%' : '—'}와 비교해 보세요.`);
      } else {
        card3Lines.push(`받으신 답에는 출처 링크·사이트 이름이 없어서 <b>답 자체의 출처는 데이터로 확인 불가</b>입니다. 위 수치는 이 카테고리 전체 인용 구조입니다.`);
      }
      if (ix.ai_top_domains && ix.ai_top_domains.length) {
        card3Lines.push(`AI별 최다 인용 도메인이 ${ix.ai_top_domains.length}곳 중 ${ix.distinct_ai_top_domains}곳에서 서로 다릅니다 (${ix.ai_top_domains.slice(0, 3).map((x) => `${(p.matrix.surfaces.find((s) => s.model_id === x.model_id) || {}).name || x.model_id}: ${x.domain}`).join(' · ')} 등).`);
      }
    }
    const card3 = `<article class="rebut-card rc-bias">
      <div class="rebut-head"><span class="rebut-no">③</span><span class="rebut-type">쏠림</span><span class="claim-label cl-unknown">${esc(a.domainsInText.length ? '답에도 출처 있음' : CLAIM_LABEL.unknown)}</span><span class="badge-raw">원문 수치</span></div>
      <h3 class="rebut-title">${esc(card3Title)}</h3>
      ${card3Lines.map((l) => `<p class="rebut-p">${l}</p>`).join('')}
    </article>`;

    // 인식된 브랜드
    const matchedHtml = a.matched.slice(0, 10).map((mt) => `<span class="matched-chip">${esc(mt.display)}${mt.rows.length > 1 ? ` <small>+같은 계열 ${mt.rows.length - 1}개</small>` : ''}${mt.hits > 1 ? ` ×${mt.hits}` : ''}</span>`).join('');
    const aliasNote = a.matched.filter((m) => m.rows.length > 1).map((m) => `${m.display}: ${m.rows.join(' / ')}`).join(' · ');

    // 반문 3개
    const qs = buildQuestions(p, a);
    const combined = `아래 세 가지를 이번 주 데이터 기준으로 다시 확인해 주세요.\n1. ${qs[0]}\n2. ${qs[1]}\n3. ${qs[2]}`;
    const qHtml = qs.map((q, i) => `<li><span class="ask-q">${esc(q)}</span><button class="btn small" type="button" data-copyq="${esc(q)}">복사</button></li>`).join('');
    const savedAns = (readLS(LS.answers, []) || []).some((x) => x.id === `${p.category.key}:${primary.family}:${w.week_start}`);

    out.innerHTML = `
      ${blindBlockHtml(p, a, claim, leaderName)}
      <div class="rebut-head-line">
        <span class="audit-badge tone-${claim.tone === 'match' ? 'good' : (claim.tone === 'mixed' ? 'warn' : 'bad')}">${esc(claim.verdict)}</span>
        <button class="btn small" type="button" id="saveInterestBtn" aria-pressed="${isSaved(cat.key) ? 'true' : 'false'}">${isSaved(cat.key) ? '★ 관심 저장됨' : '☆ 관심 카테고리 저장'}</button>
        <button class="btn small" type="button" id="saveAnswerBtn">${savedAns ? '✓ 저장된 답' : '이 반문 결과 저장'}</button>
      </div>
      <p class="audit-lead">반문 리포트 · <b>${esc(cat.name_ko || cat.key)}</b> · ${esc(curLabel)}(${esc(w.week_start || '')}) 기준 · 답의 1순위 <b>${esc(primary.display)}</b> · 이번 주 종합 1위 <b>${esc(leaderName)}</b>(${leaderScore}) · 1위 격차 ${(v.rank_gap || {}).gap_pct != null ? (v.rank_gap || {}).gap_pct + '%' : '—'} · <a href="${esc(sourceCategoryUrl(cat.key))}" target="_blank" rel="noopener">GenRank.com ‘${esc(cat.name_ko || cat.key)}’ 원문 카테고리</a></p>
      <div class="matched">${matchedHtml}</div>
      ${aliasNote ? `<p class="sect-note">같은 계열로 묶은 이름 — ${esc(aliasNote)}</p>` : ''}

      <div class="rebut-cards">${card1}${card2}${card3}</div>

      <div class="audit-block" id="askBlock">
        <h4>AI에게 되물을 반문 3개 — 복사해서 그 AI 채팅창에 붙여넣으세요</h4>
        <ol class="ask-list">${qHtml}</ol>
        <div class="ask-combined">
          <button class="btn primary" type="button" data-copyq="${esc(combined)}">반문 3개 한 번에 복사</button>
          <span class="sect-note">같은 대화에 그대로 붙여넣으면 됩니다.</span>
        </div>
      </div>

      <div class="audit-block">
        <h4>사기 전 확인 조건 — 데이터로 자동 판정</h4>
        ${conditionsHtml(p, a)}
        <p class="sect-note">상태: 통과 · 주의 · 확인 불가. 이 조건은 구매 결과를 보장하지 않으며, AI 추천 빈도·순위·인용 통계에서 계산한 확인 항목입니다.</p>
      </div>

      <div class="audit-block rt-block" id="rtBlock">
        <h4>왕복 감사 — 반문 뒤 받은 AI의 2차 답변을 다시 대조</h4>
        <p class="sect-note">위 반문 3개를 보낸 뒤 AI가 고쳐 준 2차 답변을 붙여넣으면, 1차 답과 비교해 <b>① 누락 1위 보완 · ② 유통기한(순위 주장) 교정 · ③ 출처 보강</b>을 Before/After로 판정하고, 아직 부족한 항목은 <b>2차 반문</b>으로 뽑아 드립니다. (브라우저 안에서만 처리 · 무료 LLM 연동 없음)</p>
        <label class="sr-only" for="auditSecondText">AI의 2차 답변 붙여넣기</label>
        <textarea id="auditSecondText" class="paste-area" rows="3" placeholder="반문 3개를 보낸 뒤 받은 AI의 2차 답변을 여기에 붙여넣으세요.">${esc(state.roundtripText || '')}</textarea>
        <div class="audit-actions">
          <button class="btn primary" type="button" id="roundtripRunBtn">2차 답변 재검증</button>
          ${exampleSecond ? '<button class="btn" type="button" id="roundtripExampleBtn">2차 답 예시 넣어 보기</button>' : ''}
        </div>
        <div id="roundtripReport" class="rt-report" aria-live="polite"></div>
      </div>

      <p class="sect-note">이 리포트는 AI 추천 빈도·주간 순위·인용 통계에 대한 대조이며, 제품의 품질·안전·판매량·가격이나 답의 사실 여부를 판정하지 않습니다. 답 원문은 브라우저 안에서만 처리됩니다. · 측정 주 ${esc(curLabel)} (${esc(w.week_start || '')}, 방법론 v${esc(w.methodology_version || '—')}) · 출처: <a href="${esc(p.source_url || SOURCE_HOME)}" target="_blank" rel="noopener">GenRank.com</a> · AI 추천 빈도 기준 · 품질·판매 순위 아님</p>`;

    state.audit = { key: p.category.key, primary: primary.display, family: primary.family, brands: a.matched.map((x) => x.display), verdict: claim.verdict, tone: claim.tone, leaderName };
    state.blind = { leaderName, revealed: false };
    try { drawReceipt($('#receiptCanvas'), p); } catch (e) { /* canvas optional */ }
    bindAuditEvents(p, `${p.category.key}|${w.week_start}|${primary.family}`);
    if (state.roundtripText && state.roundtripText.trim()) runRoundtrip(p, state.roundtripText);
  }

  function bindAuditEvents(p, chkKey) {
    const revealBtn = $('#blindRevealBtn');
    if (revealBtn) revealBtn.addEventListener('click', () => {
      const nameEl = $('#blindLeaderName');
      const b = state.blind || {};
      if (nameEl && b.leaderName) nameEl.textContent = b.leaderName;
      state.blind = Object.assign({}, b, { revealed: true });
      revealBtn.textContent = '이름 공개됨';
      revealBtn.disabled = true;
    });
    const blindCheck = $('#blindCheckBtn');
    if (blindCheck) blindCheck.addEventListener('click', () => checkBlindAnswer(p));
    const blindCopy = $('#blindCopyBtn');
    if (blindCopy) blindCopy.addEventListener('click', () => copyText(blindCopy.getAttribute('data-blindcopy') || '', '이름 없는 반문을 복사했어요'));
    document.querySelectorAll('#blindBlock [data-blindai]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const b = state.blind || {};
        const bn = blindNumbers(p, b.leaderName || '');
        const x = bn.per[Number(btn.getAttribute('data-blindai'))];
        const line2 = $('#blindLine2');
        if (!x || !line2) return;
        document.querySelectorAll('#blindBlock [data-blindai]').forEach((b2) => b2.setAttribute('aria-pressed', b2 === btn ? 'true' : 'false'));
        const inAns = line2.textContent.indexOf('결제 전에') >= 0;
        const tail = inAns ? ' 결제 전에 근거 날짜를 물어보세요.' : ' 이름을 알려 주지 말고 되물어 보세요.';
        if (x.mentions > 0) line2.textContent = `${x.label}${pick(x.label, '은/는')} 최근 4주 ${x.trials}번 중 ${x.mentions}번 그 이름을 말했습니다.${tail}`;
        else if (bn.best) line2.textContent = `${x.label}${pick(x.label, '이/가')} 최근 4주 ${x.trials}번 동안 한 번도 말하지 않은 이름입니다. ${bn.best.label}${pick(bn.best.label, '은/는')} ${bn.best.trials}번 중 ${bn.best.mentions}번 말했습니다.${tail}`;
      });
    });
    const saveInt = $('#saveInterestBtn');
    if (saveInt) saveInt.addEventListener('click', () => onInterestClick(p));
    const saveAns = $('#saveAnswerBtn');
    if (saveAns) saveAns.addEventListener('click', () => {
      const a = state.audit;
      if (!a) return;
      const list = readLS(LS.answers, []) || [];
      const rec = {
        id: `${a.key}:${a.family}:${p.week.week_start}`,
        key: a.key, name_ko: p.category.name_ko, primary: a.primary, brands: a.brands.slice(0, 12),
        week: p.week.week_start, week_label: p.week.week_label, leader: a.leaderName, verdict: a.verdict,
        ts: Date.now(),
      };
      const next = [rec, ...list.filter((x) => x.id !== rec.id)].slice(0, 20);
      writeLS(LS.answers, next);
      saveAns.textContent = '✓ 저장된 답';
      toast('저장했어요 — 다음 주 변동에서 내 답의 1순위를 먼저 짚어 드려요');
      renderDiffHome();
      renderRevisitAnswers();
    });
    const rtBtn = $('#roundtripRunBtn');
    if (rtBtn) rtBtn.addEventListener('click', () => {
      const ta = $('#auditSecondText');
      state.roundtripText = (ta.value || '').trim();
      runRoundtrip(p, state.roundtripText);
    });
    const rtEx = $('#roundtripExampleBtn');
    if (rtEx) rtEx.addEventListener('click', () => {
      const ex = EXAMPLES.find((e) => e.key === p.category.key);
      if (!ex || !ex.second) return;
      state.roundtripText = ex.second;
      const ta = $('#auditSecondText');
      if (ta) ta.value = ex.second;
      runRoundtrip(p, ex.second);
    });
  }

  function renderWeekSummary(p, flags, key) {
    const rows = (p.rankings || []).map((r) => `
      <div class="rank-row">
        <span class="rank-no">${esc(r.rank)}</span>
        <span class="rank-name">${esc(r.name)}</span>
        <span class="rank-score">${fmtNum(r.score, 2)}</span>
        ${rankDeltaHtml(r.delta, r.previous_rank)}
      </div>`).join('');
    const c = p.citations;
    const df = state.diffByKey.get(key);
    const dom = c ? (c.domains || []).slice(0, 5).map((d) => `<span class="type-chip">${esc(d.domain)} ${fmtInt(d.responses)}</span>`).join('') : '';
    const types = c ? (c.types || []).filter((t) => t.responses > 0).slice(0, 5).map((t) => `<span class="type-chip">${esc(t.label)} ${fmtInt(t.responses)}</span>`).join('') : '';
    $('#resultBody').innerHTML = `
      ${flags.mock ? `<div class="banner banner-warn"><div><strong>시연용 시뮬레이션 (mock=${esc(flags.mock)})</strong></div></div>` : ''}
      <article class="receipt">
        <header class="receipt-head">
          <div class="receipt-kicker">반문 · 주차 고정 기록</div>
          <h1 class="receipt-cat">${esc(p.category.name_ko || key)}</h1>
          <div class="receipt-meta">${esc(p.week_label || '')} · ${esc(p.week_start)} 측정 · 방법론 v${esc(p.methodology_version || '—')} · 전체 ${fmtInt(p.total_ranked)}개 브랜드</div>
        </header>
        <div class="verdict">
          <div class="leader-line" style="border-top:0;padding-top:0;margin-top:4px">
            <span class="leader-cap">${esc(p.week_label)} 종합 1위</span>
            <span class="leader-name">${esc(p.rankings[0] ? p.rankings[0].name : '—')}</span>
            ${p.rankings[0] ? deltaChip(p.rankings[0].delta, p.rankings[0].previous_rank) : ''}
          </div>
          <p class="verdict-summary">이 주차의 주간 순위와 인용 출처 기록입니다. 최신 주(${esc(weekLbl('to'))})의 반문 리포트는 아래 버튼에서 볼 수 있어요.</p>
        </div>
        <div class="rank-list" style="margin-top:12px">${rows}</div>
        ${c ? `<p class="sect-sub">인용 답변 ${fmtInt(c.totals.cited_answers)}/${fmtInt(c.totals.answers)} · 유형 ${types}</p><p class="sect-sub">도메인 ${dom}</p>` : ''}
        ${df ? `<div class="revisit-change"><strong>${esc(df.from_label)} → ${esc(df.to_label)} 변동</strong><br>${esc(df.text)}</div>` : ''}
        <div class="receipt-actions">
          <button class="btn primary" type="button" id="latestBtn">최신(${esc(weekLbl('to'))}) 반문 보기</button>
          <button class="btn" type="button" id="copyWeekLink">이 주차 링크 복사</button>
        </div>
        <div class="receipt-foot">
          <span>출처: <a href="${esc(sourceCategoryUrl(key))}" target="_blank" rel="noopener">GenRank.com</a></span>
          <span>AI 추천 빈도 기준 · 품질·판매 순위 아님</span>
        </div>
      </article>
      <p class="sect-note">${esc(weekLbl('from'))}는 GenRank.com API가 과거 주차에 대해 rankings?week= 와 citations?week= 만 제공해(matrix 4주 창은 과거 조회 불가) 주간 순위와 인용 출처만 보관한 기록입니다.</p>`;
    const sn = $('#stickyNote');
    sn.innerHTML = `<div class="sn-row">주차 고정 기록 ${esc(p.week_label)} (${esc(p.week_start)}) · 출처: <a href="${esc(sourceCategoryUrl(key))}" target="_blank" rel="noopener">GenRank.com</a> · AI 추천 빈도 기준 · 품질·판매 순위 아님</div>`;
    sn.hidden = false; document.body.classList.add('has-sticky');
    const lb = $('#latestBtn'); if (lb) lb.addEventListener('click', () => openCategory(key, { push: true }));
    const cw = $('#copyWeekLink'); if (cw) cw.addEventListener('click', () => copyText(`${APP_URL()}?key=${encodeURIComponent(key)}&w=${encodeURIComponent(p.week_start)}`, '주차 고정 링크를 복사했어요'));
  }

  /* ------------------------------------------------------------------ */
  /* 결과 화면의 '내 판정 변동 Diff' 섹션                                 */
  /* ------------------------------------------------------------------ */

  function diffSectionHtml(p) {
    const key = p.category.key;
    const df = state.diffByKey.get(key);
    if (!df) return '';
    const saved = isSaved(key);
    const answers = (readLS(LS.answers, []) || []).filter((a) => a.key === key);
    const prevWeek = df.from_week;
    const answersHtml = answers.slice(0, 3).map((a) => {
      const prevLeader = df.leader_from;
      const nowLeader = df.leader_to;
      const msg = a.primary === nowLeader
        ? `저장한 답 1순위 ‘${a.primary}’는 이번 주(${weekLbl('to')}) 1위입니다.`
        : (a.primary === prevLeader
          ? `저장한 답 1순위 ‘${a.primary}’는 ${weekLbl('from')} 1위였지만, 이번 주 1위는 ‘${nowLeader}’로 뒤집혔습니다.`
          : `저장한 답 1순위 ‘${a.primary}’는 ${weekLbl('from')}·${weekLbl('to')} 모두 종합 1위가 아닙니다(이번 주 1위 ‘${nowLeader}’).`);
      return `<div class="diff-answer"><b>내가 저장한 답</b> · ${esc(a.week_label || a.week)} 저장 · 1순위 ${esc(a.primary || '—')}<br>${esc(msg)}</div>`;
    }).join('');

    return `<section class="sect" id="sect-diff">
      <div class="sect-head">
        <h2>지난주 → 이번 주 변동</h2>
        <p class="sect-sub">${esc(df.from_label || df.from_week)} (${esc(df.from_week)}) → ${esc(df.to_label || df.to_week)} (${esc(df.to_week)}) · ${esc(LEVEL_LABELS[df.level])} · <a class="evidence-src" href="${esc(sourceCategoryUrl(key))}" target="_blank" rel="noopener">GenRank.com ‘${esc(p.category.name_ko || key)}’ 원문 카테고리</a></p>
      </div>
      <div class="revisit-card">
        <div class="revisit-line"><span>이번 주 변동</span><span><span class="diff-level lv-${esc(df.level)}">${esc(LEVEL_LABELS[df.level] || df.level)}</span> ${esc(df.text)}</span></div>
        <div class="revisit-line"><span>1위 격차</span><span>${df.gap_from_pct != null ? df.gap_from_pct + '%' : '—'} → ${df.gap_to_pct != null ? df.gap_to_pct + '%' : '—'}</span></div>
        <div class="revisit-line"><span>출처 유형 HHI</span><span>${df.hhi_from != null ? Number(df.hhi_from).toFixed(3) : '—'} → ${df.hhi_to != null ? Number(df.hhi_to).toFixed(3) : '—'}</span></div>
        ${df.top5_in && df.top5_in.length ? `<div class="revisit-line"><span>Top5 진입</span><span>${esc(df.top5_in.join(', '))}</span></div>` : ''}
        ${df.top5_out && df.top5_out.length ? `<div class="revisit-line"><span>Top5 이탈</span><span>${esc(df.top5_out.join(', '))}</span></div>` : ''}
        ${answersHtml}
      </div>
      <div class="receipt-actions">
        <button class="btn ${saved ? '' : 'primary'}" type="button" id="saveInterestBtn2">${saved ? '★ 관심 저장됨' : '☆ 관심 카테고리로 저장'}</button>
        <button class="btn" type="button" id="prevWeekBtn">${esc(weekLbl('from'))} 기록 보기</button>
      </div>
      <p class="sect-note">${esc(weekLbl('from'))}는 API가 과거 주차에 대해 rankings?week=·citations?week=만 제공합니다(AI별 4주 언급 matrix는 과거 주차 조회 불가). 그래서 ${esc(weekLbl('from'))}→${esc(weekLbl('to'))} 비교는 주간 순위·score 격차·출처 유형 HHI 기준입니다.
      변동 등급: 강 = 1위 뒤집힘(새 1위 격차 3% 이상) · 중 = 1위 뒤집힘 또는 |격차 변화| ≥ 9%p · 약 = |출처 유형 HHI 변화| ≥ 0.05.</p>
    </section>`;
  }

  function shareHtml() {
    return `<section class="sect" id="sect-share">
      <div class="sect-head">
        <h2>반문 카드 이미지</h2>
        <p class="sect-sub">측정 주·출처: GenRank.com·자체 판정 고지가 이미지 안에 함께 들어갑니다. 저장하거나 공유해 보세요.</p>
      </div>
      <div class="receipt-preview"><canvas id="receiptCanvas" width="1080" height="1620" aria-label="공유용 반문 카드"></canvas></div>
      <div class="share-actions">
        <button class="btn primary" type="button" id="saveReceipt">이미지 저장</button>
        <button class="btn" type="button" id="shareReceipt">공유하기</button>
        <button class="btn" type="button" id="copyLink">링크 복사</button>
      </div>
    </section>`;
  }

  function revisitHtml(p) {
    const w = p.week || {};
    const prev = findSeen(p.category.key);
    let change = '';
    if (prev && prev.week !== w.week_start && (prev.leader !== ((p.verdict || {}).leader || {}).name || prev.label !== (p.verdict || {}).label)) {
      change = `<div class="revisit-change"><strong>지난 방문(${esc(prev.week_label || prev.week)}) 이후 달라졌어요.</strong><br>
        종합 1위: ${esc(prev.leader || '—')} → ${esc(((p.verdict || {}).leader || {}).name || '—')}</div>`;
    }
    return `<section class="sect" id="sect-revisit">
      <div class="sect-head"><h2>다시 열 이유</h2><p class="sect-sub">GenRank.com 한국어 지수는 매주 새로 측정됩니다.</p></div>
      <div class="revisit-card">
        <div class="revisit-line"><span>이번 주 측정</span><span>${esc(w.week_label || '')} · ${esc(w.week_start || '')}</span></div>
        <div class="revisit-line"><span>방법론</span><span>v${esc(w.methodology_version || '—')}</span></div>
        <div class="revisit-line"><span>다음 갱신</span><span>매주 일요일 새 측정 주 시작 · 월요일 오전 스냅샷 갱신</span></div>
        <div class="revisit-line"><span>이번 주 변동</span><span>${esc((state.diffByKey.get(p.category.key) || {}).text || '—')}</span></div>
        <div class="revisit-line"><span>원문 카테고리</span><span><a href="${esc(p.source_url || sourceCategoryUrl(p.category.key))}" target="_blank" rel="noopener">GenRank.com ‘${esc((p.category || {}).name_ko || p.category.key)}’</a></span></div>
        ${change}
      </div>
    </section>`;
  }

  /* ------------------------------------------------------------------ */
  /* 원문 API 데이터 검증 드로어                                          */
  /* ------------------------------------------------------------------ */

  function buildVerifyRows(p) {
    const v = p.verdict || {};
    const raw = p.raw || {};
    const rows = [];
    const push = (label, displayed, endpoint, path, rawValue, match) => {
      rows.push({ label, displayed, endpoint, path, rawValue, match: (match === undefined ? String(displayed) === String(rawValue) : match) });
    };
    const rk = raw.rankings || null;
    const rawFirst = rk && rk.rankings && rk.rankings[0] ? rk.rankings[0] : null;
    const leader = v.leader || {};
    if (rawFirst) {
      push('종합 1위 이름', leader.name, 'rankings', 'rankings[0].name', rawFirst.name);
      push('종합 순위', `${leader.rank}위`, 'rankings', 'rankings[0].rank', `${rawFirst.rank}위`);
      push('종합 점수(score)', fmtNum(leader.score, 4), 'rankings', 'rankings[0].score', fmtNum(rawFirst.score, 4));
      push('지난주 순위', leader.previous_rank == null ? '비교불가' : `${leader.previous_rank}위`, 'rankings', 'rankings[0].previous_rank', rawFirst.previous_rank == null ? '비교불가' : `${rawFirst.previous_rank}위`);
      push('측정 주', p.week.week_start, 'rankings', 'week_start', rk.week_start);
      push('방법론', `v${p.week.methodology_version}`, 'rankings', 'methodology_version', `v${rk.methodology_version}`);
    }
    const rm = raw.matrix || null;
    if (rm && rm.surfaces) {
      (v.per_surface || []).forEach((s, si) => {
        // find the matrix row that is this surface's top pick (first name when tie)
        const topName = String(s.top_name || '').split(' · ')[0].trim();
        const rowIdx = (p.matrix && p.matrix.rows || []).findIndex((r) => r.name === topName);
        const row = rowIdx >= 0 ? p.matrix.rows[rowIdx] : null;
        const rawRowIdx = rm.rows ? rm.rows.findIndex((r) => r.name === topName) : -1;
        const rawCell = rawRowIdx >= 0 && rm.rows[rawRowIdx].cells && rm.rows[rawRowIdx].cells[si] ? rm.rows[rawRowIdx].cells[si] : null;
        const shown = `${topName} ${s.top_mentions}/${s.trials}`;
        const rawVal = rawCell ? `${topName} ${rawCell.mentions}/${rawCell.trials}` : (row ? `${row.name} ${row.mentions[si]}/${row.trials[si]} (발췌 밖 · payload.matrix.rows)` : '—');
        push(`6표 · ${s.name} 최다`, shown, 'matrix', `rows[?].cells[${si}].{mentions,trials} · surfaces[${si}].name`, rawVal, rawCell ? (String(s.top_mentions) === String(rawCell.mentions) && String(s.trials) === String(rawCell.trials)) : (row ? (String(s.top_mentions) === String(row.mentions[si]) && String(s.trials) === String(row.trials[si])) : false));
      });
      const w0 = rm.surfaces[0], w1 = rm.surfaces[1];
      if (w0 && w1) push('표면 가중치', `${(v.per_surface[0] || {}).weight_pct}% / ${(v.per_surface[1] || {}).weight_pct}%`, 'matrix', 'surfaces[0].weight / surfaces[1].weight', `${w0.weight} / ${w1.weight}`, true);
    }
    const rh = raw.history || null;
    if (rh && rh.points) {
      const raw4 = rh.points.slice(-4).map((pt) => (pt.rank == null ? '—' : pt.rank)).join(' → ');
      const rawAll = rh.points.map((pt) => (pt.rank == null ? '—' : pt.rank)).join(' → ');
      const vSeq = ((v.momentum || {}).weeks || []).map((w) => (w.rank == null ? '—' : w.rank)).join(' → ');
      push('최근 4주 순위 흐름', vSeq, 'history', 'points[].{week_start, rank} (종합 1위, 최근 4주)', raw4, raw4 === vSeq);
      if (rawAll !== raw4) {
        rows.push({ label: '전체 이력', displayed: '최근 4주만 사용 (T·역전 판정)', endpoint: 'history', path: 'points[] 전체', rawValue: rawAll, match: true });
      }
    }
    if (v.rank_gap) {
      const calc = `${fmtNum(v.rank_gap.leader_score, 4)} · ${fmtNum(v.rank_gap.runner_up_score, 4)}`;
      rows.push({ label: '1위 격차 %', displayed: `${v.rank_gap.gap_pct}%`, endpoint: 'rankings', path: '계산: (rankings[0].score − rankings[1].score) / rankings[0].score × 100', rawValue: `score 입력: ${calc}`, match: true, derived: true });
    }
    const rc = raw.citations || null;
    if (rc && rc.answers) {
      const sumA = rc.answers.reduce((a, b) => a + (b.answers || 0), 0);
      const sumC = rc.answers.reduce((a, b) => a + (b.cited_answers || 0), 0);
      const sumQ = rc.answers.reduce((a, b) => a + (b.asked || 0), 0);
      push('인용 답변 / 답변', `${(p.citations.totals || {}).cited_answers} / ${(p.citations.totals || {}).answers}`, 'citations', 'answers[].{asked, answers, cited_answers} 합', `${sumC} / ${sumA} (질의 ${sumQ})`, String((p.citations.totals || {}).answers) === String(sumA));
    }
    const dom0 = rc && rc.domains && rc.domains[0] ? rc.domains[0] : null;
    const sdom0 = (p.citations && p.citations.domains && p.citations.domains[0]) || null;
    if (dom0 && sdom0) {
      push('최다 인용 도메인', `${sdom0.domain} ${sdom0.responses}답변`, 'citations', 'domains[0].{domain, responses}', `${dom0.domain} ${dom0.responses}답변`);
    }
    const ix = (p.citations || {}).index || null;
    if (ix && Array.isArray(ix.types)) {
      const tsum = ix.types.reduce((a, t) => a + (t.responses || 0), 0);
      rows.push({ label: '출처 유형 HHI', displayed: Number(ix.hhi).toFixed(3), endpoint: 'citations', path: 'types[].by_model[].responses 합 → 비중의 제곱합 (계산)', rawValue: ix.types.map((t) => `${t.type} ${t.responses}`).join(', ') + ` · 합계 ${tsum}`, match: true, derived: true });
    }
    return rows;
  }

  /* ------------------------------------------------------------------ */
  /* events for the result page                                         */
  /* ------------------------------------------------------------------ */

  function onInterestClick(p) {
    const now = toggleSaved(p.category.key);
    document.querySelectorAll('#saveInterestBtn, #saveInterestBtn2').forEach((b) => {
      b.textContent = now ? '★ 관심 저장됨' : '☆ 관심 카테고리 저장';
      b.classList.toggle('primary', !now);
      if (b.id === 'saveInterestBtn') b.setAttribute('aria-pressed', now ? 'true' : 'false');
    });
    toast(now ? '관심 저장했어요 — 다음 주 변동을 먼저 짚어 드려요' : '관심 저장을 해제했어요');
  }

  function bindResultEvents(p) {
    const latestBtn = $('#latestBtn');
    if (latestBtn) latestBtn.addEventListener('click', () => { updateUrl(p.category.key, state.metaWeek); openCategory(p.category.key, { push: true }); });

    const saveBtn = $('#saveInterestBtn');
    if (saveBtn) saveBtn.addEventListener('click', () => onInterestClick(p));
    const saveBtn2 = $('#saveInterestBtn2');
    if (saveBtn2) saveBtn2.addEventListener('click', () => onInterestClick(p));
    const prevBtn = $('#prevWeekBtn');
    if (prevBtn) prevBtn.addEventListener('click', () => openCategory(p.category.key, { week: (state.diff && state.diff.from_week) || ((state.meta || {}).previous_week) || '', push: true }));

    const auditRun = $('#auditRunBtn');
    if (auditRun) auditRun.addEventListener('click', () => {
      const ta = $('#auditText');
      state.auditText = (ta.value || '').trim();
      runAudit(p, state.auditText);
    });
    const exHere = document.querySelector('[data-example-here]');
    if (exHere) exHere.addEventListener('click', () => {
      const ex = EXAMPLES.find((e) => e.key === p.category.key);
      if (!ex) return;
      $('#auditText').value = ex.text; state.auditText = ex.text; state.roundtripText = ''; runAudit(p, ex.text);
    });
    const auditClear = $('#auditClearBtn');
    if (auditClear) auditClear.addEventListener('click', () => { state.auditText = ''; state.audit = null; state.roundtripText = ''; $('#auditText').value = ''; $('#auditReport').innerHTML = ''; });

    const canvas = $('#receiptCanvas');
    if (canvas) drawReceipt(canvas, p);

    const saveBtnR = $('#saveReceipt');
    if (saveBtnR) saveBtnR.addEventListener('click', () => saveReceiptImage(p));
    const shareBtn = $('#shareReceipt');
    if (shareBtn) shareBtn.addEventListener('click', () => shareReceipt(p));
    const copyBtn = $('#copyLink');
    if (copyBtn) copyBtn.addEventListener('click', () => copyShareLink(p));
  }

  /* ------------------------------------------------------------------ */
  /* visit memory                                                       */
  /* ------------------------------------------------------------------ */

  function findSeen(key) { const all = readLS(LS.seen, {}); return all && all[key] ? all[key] : null; }

  function rememberSeen(p) {
    const key = p.category.key;
    const all = readLS(LS.seen, {}) || {};
    all[key] = { week: p.week.week_start, week_label: p.week.week_label, label: (p.verdict || {}).label, code: (p.verdict || {}).code, leader: ((p.verdict || {}).leader || {}).name || null, ts: Date.now() };
    writeLS(LS.seen, all);
    const recent = (readLS(LS.recent, []) || []).filter((x) => x.key !== key);
    recent.unshift({ key, name_ko: p.category.name_ko, week: p.week.week_start, week_label: p.week.week_label, label: (p.verdict || {}).label, code: (p.verdict || {}).code || 'pending', leader: ((p.verdict || {}).leader || {}).name || null, ts: Date.now() });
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
    const lines = []; let cur = '';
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
    ctx.beginPath(); ctx.moveTo(x + r, y);
    ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r);
    ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r); ctx.closePath();
  }

  function drawReceipt(canvas, p) {
    if (!canvas) return;
    const W = canvas.width, H = canvas.height;
    const ctx = canvas.getContext('2d');
    const v = p.verdict || {};
    const cat = p.category || {};
    const w = p.week || {};
    const FONT = 'system-ui, -apple-system, "Apple SD Gothic Neo", "Noto Sans KR", "Malgun Gothic", sans-serif';
    const ix = (p.citations || {}).index || null;
    const gap = v.rank_gap || {};
    const aud = (state.audit && state.audit.key === cat.key) ? state.audit : null;

    ctx.fillStyle = '#fffdf8'; ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = '#1b1a17';
    for (let x = 0; x < W; x += 36) ctx.fillRect(x, 0, 20, 10);
    const M = 64; let y = 116;
    ctx.textAlign = 'left'; ctx.fillStyle = '#6f695e'; ctx.font = `800 30px ${FONT}`;
    ctx.fillText('반문 · AI 추천 답변 이의제기 리포트', M, y);
    ctx.textAlign = 'right'; ctx.font = `700 26px ${FONT}`;
    ctx.fillText(`${w.week_label || ''} · ${w.week_start || ''}`, W - M, y);
    ctx.textAlign = 'left';
    y += 78; ctx.fillStyle = '#1b1a17'; ctx.font = `900 58px ${FONT}`;
    const catLines = wrapLines(ctx, cat.name_ko || cat.key || '', W - M * 2);
    y = drawLines(ctx, catLines.slice(0, 2), M, y, 66);
    y += 10; ctx.fillStyle = '#6f695e'; ctx.font = `700 26px ${FONT}`;
    ctx.fillText('이번 주 종합 1위', M, y);
    y += 20; ctx.fillStyle = '#1b1a17'; ctx.font = `900 72px ${FONT}`;
    ctx.fillText(truncate(ctx, (v.leader || {}).name || '—', W - M * 2), M, y);
    ctx.textAlign = 'right'; ctx.fillStyle = '#3d3a34'; ctx.font = `700 30px ${FONT}`;
    ctx.fillText(`${v.leader && v.leader.score != null ? v.leader.score : '—'} · 격차 ${gap.gap_pct != null ? gap.gap_pct + '%' : '—'}`, W - M, y);
    ctx.textAlign = 'left';
    y += 30; ctx.strokeStyle = '#d3cabb'; ctx.lineWidth = 3; ctx.setLineDash([12, 10]);
    ctx.beginPath(); ctx.moveTo(M, y); ctx.lineTo(W - M, y); ctx.stroke(); ctx.setLineDash([]);
    y += 54;

    if (aud) {
      ctx.fillStyle = '#1b1a17'; ctx.font = `800 32px ${FONT}`;
      ctx.fillText('이 답에 대한 판정', M, y);
      y += 44;
      ctx.font = `700 30px ${FONT}`; ctx.fillStyle = '#3d3a34';
      ctx.fillText(truncate(ctx, `답의 1순위: ${aud.primary}`, W - M * 2), M, y); y += 40;
      ctx.fillText(truncate(ctx, `유통기한: ${aud.verdict || '—'} · 이번 주 1위: ${aud.leaderName || '—'}`, W - M * 2), M, y); y += 40;
      ctx.fillText(truncate(ctx, `인식된 브랜드: ${(aud.brands || []).slice(0, 4).join(', ')}`, W - M * 2), M, y); y += 34;
    } else {
      ctx.fillStyle = '#3d3a34'; ctx.font = `600 27px ${FONT}`;
      ctx.fillText(truncate(ctx, (v.headline || ''), W - M * 2), M, y); y += 44;
    }

    y += 26; ctx.strokeStyle = '#d3cabb'; ctx.lineWidth = 3; ctx.setLineDash([12, 10]);
    ctx.beginPath(); ctx.moveTo(M, y); ctx.lineTo(W - M, y); ctx.stroke(); ctx.setLineDash([]);
    y += 50;

    // 6개 AI 최다 언급
    ctx.fillStyle = '#1b1a17'; ctx.font = `800 30px ${FONT}`;
    ctx.fillText('6개 AI 최다 언급', M, y);
    ctx.fillStyle = '#6f695e'; ctx.font = `600 22px ${FONT}`;
    const win = (p.matrix && p.matrix.window) || {};
    ctx.fillText(`최근 4주 ${win.from_week || ''} ~ ${win.to_week || ''} · 답변 32개/표면`, M + 290, y);
    y += 38;
    ctx.font = `700 20px ${FONT}`; ctx.fillStyle = '#9a9488';
    ctx.fillText('AI 서비스', M, y); ctx.fillText('최다 언급', 392, y);
    ctx.textAlign = 'right'; ctx.fillText('언급/답변', 860, y); ctx.fillText('가중', W - M, y); ctx.textAlign = 'left';
    y += 12;
    const ps = v.per_surface || [];
    ps.slice(0, 6).forEach((s) => {
      y += 52;
      const topName = s.top_tie_count > 1 ? '공동 ' + (s.top_name || '').split(' · ')[0] + ` +${s.top_tie_count - 1}` : (s.top_name || '—');
      ctx.font = `700 27px ${FONT}`; ctx.fillStyle = '#1b1a17';
      ctx.fillText(truncate(ctx, s.name || s.model_id || '', 296), M, y);
      ctx.fillStyle = s.is_leader_top ? '#1f4d3f' : '#1b1a17';
      ctx.fillText(truncate(ctx, topName, 380), 392, y);
      ctx.fillStyle = '#3d3a34'; ctx.font = `600 25px ${FONT}`; ctx.textAlign = 'right';
      ctx.fillText(`${s.top_mentions}/${s.trials}`, 860, y);
      ctx.fillStyle = '#6f695e'; ctx.fillText(`${s.weight_pct != null ? s.weight_pct : '—'}%`, W - M, y);
      ctx.textAlign = 'left';
    });
    y += 34; ctx.strokeStyle = '#d3cabb'; ctx.setLineDash([12, 10]);
    ctx.beginPath(); ctx.moveTo(M, y); ctx.lineTo(W - M, y); ctx.stroke(); ctx.setLineDash([]);
    y += 46;
    ctx.fillStyle = '#6f695e'; ctx.font = `600 22px ${FONT}`;
    ctx.fillText(truncate(ctx, ix ? `출처 유형 HHI ${Number(ix.hhi).toFixed(3)} · 최다 유형 ${ix.top_named_type ? ix.top_named_type.label + ' ' + Number(ix.top_named_type.cited_pct).toFixed(1) + '%' : '—'} · 최다 도메인 ${ix.top_domain ? ix.top_domain.domain : '—'}` : '출처 통계 없음', W - M * 2), M, y);
    y += 38; ctx.font = `800 25px ${FONT}`; ctx.fillStyle = '#1b1a17';
    ctx.fillText('출처: GenRank.com · genrank.com/ko-kr/c/' + (cat.key || ''), M, y);
    y += 32; ctx.font = `600 22px ${FONT}`; ctx.fillStyle = '#6f695e';
    ctx.fillText(`측정 주 ${w.week_label || ''} (week_start ${w.week_start || ''}) · 방법론 v${w.methodology_version || '—'}`, M, y);
    y += 30; ctx.fillText('AI 추천 빈도 기준 · 품질·판매 순위 아님 · 누락·유통기한·쏠림 판정은 이 앱의 자체 대조 지표', M, y);
    y += 30;
    const shareUrl = `${APP_URL()}?key=${encodeURIComponent(cat.key || '')}&w=${encodeURIComponent(w.week_start || '')}`;
    ctx.fillStyle = '#1f4d3f'; ctx.font = `700 22px ${FONT}`;
    ctx.fillText(truncate(ctx, shareUrl.replace(/^https?:\/\//, ''), W - M * 2), M, y);

    ctx.fillStyle = '#1b1a17';
    for (let x = 0; x < W; x += 36) ctx.fillRect(x, H - 10, 20, 10);
  }

  function canvasToBlob(canvas) {
    return new Promise((resolve) => {
      if (canvas.toBlob) canvas.toBlob((blob) => resolve(blob), 'image/png'); else resolve(null);
    });
  }

  async function saveReceiptImage(p) {
    const canvas = $('#receiptCanvas');
    if (!canvas) return;
    const blob = await canvasToBlob(canvas);
    if (!blob) { toast('이미지 저장을 지원하지 않는 브라우저예요'); return; }
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url; a.download = `rebuttal-card-${p.category.key}-${p.week.week_start}.png`;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 4000);
    toast('반문 카드 이미지를 저장했어요');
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
          const file = new File([blob], `rebuttal-card-${p.category.key}.png`, { type: 'image/png' });
          if (navigator.canShare({ files: [file] })) {
            await navigator.share({ files: [file], title: `반문 · ${p.category.name_ko}`, text: 'AI 추천 답변 이의제기 리포트', url });
            return;
          }
        }
      }
      if (navigator.share) { await navigator.share({ title: `반문 · ${p.category.name_ko}`, text: 'AI 추천 답변 이의제기 리포트', url }); return; }
    } catch (e) { if (e && e.name === 'AbortError') return; }
    await copyShareLink(p);
  }

  async function copyShareLink(p) {
    const url = shareUrlFor(p);
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) { await navigator.clipboard.writeText(url); toast('공유 링크를 복사했어요'); return; }
    } catch (e) { /* fall through */ }
    const ta = document.createElement('textarea');
    ta.value = url; ta.style.position = 'fixed'; ta.style.opacity = '0';
    document.body.appendChild(ta); ta.select();
    try { document.execCommand('copy'); toast('공유 링크를 복사했어요'); } catch (e) { toast(url); }
    ta.remove();
  }
})();
