/* memo.js: split.js의 결과를 줄 긋는 메모로 그린다.
   화면 상태는 다섯 가지다: 불러오는 중, 늦어짐(1.2초), 자료 없음, 불러오기 실패, 아는 이름 없음. 문구는 STATES에 모았다. */
(function () {
  'use strict';

  const S = window.BanmunSplit;
  const KEY = 'banmun_memo_v1';
  const STATES = {
    loading: { text: '질문별 답을 불러오는 중입니다.' },
    slow: { text: '응답이 늦어지고 있습니다. 붙여넣은 답은 그대로 있으니 잠시만 기다려 주세요.' },
    none: { text: '이 품목은 질문별 답을 아직 저장하지 않았습니다. 아래 ‘더 따져 물을 말’은 그대로 쓸 수 있습니다.' },
    failed: { text: '질문별 답을 불러오지 못했습니다. 연결을 확인하고 다시 불러오세요.', act: '다시 불러오기' },
    noname: { text: '이 답에서 아는 이름을 찾지 못했습니다. 상표나 모델 이름이 그대로 적힌 답을 붙여넣어 주세요.', act: '답 고치기' },
  };

  const esc = (v) => String(v == null ? '' : v).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const qUrl = (slug) => `https://www.genrank.com/ko-kr/q/${slug}`;
  const final = (w) => { const c = String(w).slice(-1); return /[가-힣]/.test(c) && (c.charCodeAt(0) - 0xac00) % 28 !== 0; };
  const j = (w, a, b) => `${w}${final(w) ? a : b}`;
  const load = () => { try { return JSON.parse(localStorage.getItem(KEY)) || []; } catch (e) { return []; } };
  const save = (v) => { try { localStorage.setItem(KEY, JSON.stringify(v.slice(0, 12))); return true; } catch (e) { return false; } };
  const day = (iso) => `${Number(iso.slice(5, 7))}월 ${Number(iso.slice(8, 10))}일`;

  function show(el, name, onAct) {
    const st = STATES[name];
    el.innerHTML = `<p class="memo-state" data-state="${name}" role="${name === 'failed' ? 'alert' : 'status'}">${esc(st.text)}</p>${st.act ? `<button type="button" class="btn">${esc(st.act)}</button>` : ''}`;
    if (st.act) el.querySelector('button').addEventListener('click', onAct);
  }

  const count = (h) => [h.rank ? `${h.rank}위` : '', h.said ? `답 ${h.of}편 중 ${h.said}편` : ''].filter(Boolean).join(', ');
  function row(r) {
    const h = r.home;
    const model = r.state === 'keep' && S.norm(h.as) !== S.norm(r.name) ? ` <span class="memo-model">${esc(h.as)}</span>` : '';
    const name = r.state === 'drop' ? `<del class="memo-name">${esc(r.name)}</del>` : `<b class="memo-name">${esc(r.name)}</b>${model}`;
    const why = h ? `<a href="${esc(qUrl(h.slug))}" target="_blank" rel="noopener">‘${esc(h.short)}’</a> 질문에서 ${esc(count(h))}${r.here ? `, 내 질문에서는 ${r.here}편` : ''}` : '이 품목의 질문에 나오지 않은 이름이라 줄을 긋지 않았습니다';
    return `<li class="is-${r.state}">${name}<span class="memo-why">${why}</span></li>`;
  }

  function draw(el, cat, o, pick) {
    const res = S.split(o.text, cat, pick, o.names);
    if (!res.rows.length) { show(el, 'noname', o.onEdit); return; }
    const n = res.rows.length; const first = res.keep[0];
    const title = !res.question ? `이름 ${n}개가 나온 질문입니다`
      : (res.drop.length ? `이름 ${n}개 중 ${n - res.drop.length}개가 남았습니다` : `이름 ${n}개에 섞인 물건이 없습니다`);
    const lead = res.question ? `‘${esc(res.short)}’${final(res.short) ? '을' : '를'} 사려던 것으로 보고 골랐습니다. 다르면 바꾸세요.` : '사려는 물건이 질문에 없어 줄을 긋지 않았습니다.';
    const chips = cat.questions.map((q, i) => [i, S.shortOf(q.text)]).concat([[-1, '여기에 없어요']])
      .map(([i, t]) => `<button type="button" class="want" data-want="${i}" aria-pressed="${i === res.pick}">${esc(t)}</button>`).join('');
    const re = S.reminder(res.short || cat.name, cat.next_week_start, location.href);
    el.innerHTML = `
      <h2 class="memo-title" id="memoTitle">${esc(title)}</h2>
      <p class="memo-lead">${lead}</p>
      <div class="wants" role="group" aria-label="사려는 물건">${chips}</div>
      <ul class="memo-list">${[...res.keep, ...res.open, ...res.drop].map(row).join('')}</ul>
      ${res.absent.length ? `<p class="memo-absent">이 질문의 답에 자주 나왔는데 빠진 이름: ${esc(res.absent.join(', '))}</p>` : ''}
      <div class="memo-acts">
        ${res.question ? `<button type="button" class="btn primary" data-act="ask">이 질문으로 다시 묻기</button>` : ''}
        ${first ? `<a class="btn" data-act="price" href="${esc(S.priceUrl(first.home.as, cat))}" target="_blank" rel="noopener">${esc(first.name)} ${cat.kind === 'goods' ? '가격' : '예약'} 보기</a>` : ''}
        ${first ? `<button type="button" class="btn" data-act="keep">메모에 담기</button>` : ''}
      </div>
      <div class="memo-again" hidden>
        <p>복사했습니다. 쓰던 채팅창에 붙여넣고, 다시 받은 답을 여기에 넣으세요.</p>
        <textarea class="paste-area" rows="3" aria-label="다시 받은 답"></textarea>
        <button type="button" class="btn" data-act="check">지운 이름이 빠졌는지 보기</button>
        <p class="memo-check" role="status"></p>
      </div>
      <p class="memo-src">${esc(cat.week_label)}(${esc(day(cat.week_start))}) 측정, 출처 <a href="https://www.genrank.com/ko-kr/c/${esc(cat.key)}" target="_blank" rel="noopener">GenRank.com</a>. 다음 측정 ${esc(day(cat.next_week_start))}, 이 화면은 ${esc(re.label)}에 바뀝니다. AI 답에 나온 횟수이며 품질이나 판매 순위가 아닙니다.</p>`;

    const on = (act, fn) => { const b = el.querySelector(`[data-act="${act}"]`); if (b) b.addEventListener('click', () => fn(b)); };
    el.querySelectorAll('[data-want]').forEach((b) => b.addEventListener('click', () => {
      const x = b.parentElement.scrollLeft; draw(el, cat, o, Number(b.dataset.want)); el.querySelector('.wants').scrollLeft = x;
    }));
    on('ask', async () => {
      const t = S.askAgain(res, cat); const box = el.querySelector('.memo-again'); box.hidden = false;
      try { await navigator.clipboard.writeText(t); } catch (e) { box.querySelector('p').textContent = `이 문장을 복사해 채팅창에 붙여넣으세요: ${t}`; }
      box.querySelector('textarea').focus({ preventScroll: true });
    });
    on('check', () => {
      const t = el.querySelector('.memo-again textarea').value.trim(); const out = el.querySelector('.memo-check');
      if (!t) { out.textContent = '다시 받은 답을 먼저 붙여넣어 주세요.'; return; }
      const b = S.split(t, cat, res.pick, o.names); const fresh = b.keep.filter((k) => !res.keep.some((r) => r.home.as === k.home.as)).map((k) => k.name);
      out.textContent = `지울 이름 ${res.drop.length}개 → ${b.drop.length}개, 남은 이름 ${res.keep.length}개 → ${b.keep.length}개.${fresh.length ? ` 새로 나온 이름: ${fresh.join(', ')}.` : ''}${b.drop.length ? ` 아직 섞인 이름: ${b.drop.map((r) => r.name).join(', ')}.` : ''}`;
    });
    on('keep', (btn) => {
      if (btn.dataset.done) {
        const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([re.ics], { type: 'text/calendar' })); a.download = 'banmun.ics'; a.click();
        setTimeout(() => URL.revokeObjectURL(a.href), 1000); return;
      }
      const rec = { key: cat.key, slug: res.question.slug, short: res.short, names: res.keep.map((r) => r.home.as), first: res.question.names[0].name, week: cat.week_start, check: re.label };
      const ok = save([rec, ...load().filter((m) => m.slug !== rec.slug)]);
      btn.dataset.done = '1'; btn.textContent = ok ? `담았습니다. ${re.label} 달력에 넣기` : `${re.label} 달력에 넣기`;
    });
  }

  async function mount(el, o) {
    if (!el || !S) return;
    show(el, 'loading');
    const slow = setTimeout(() => show(el, 'slow'), 1200);
    try {
      const r = await fetch(`data/questions/${encodeURIComponent(o.key)}.json`);
      clearTimeout(slow);
      if (r.status === 404) { show(el, 'none'); return; }
      if (!r.ok) throw new Error(String(r.status));
      draw(el, await r.json(), o, null);
    } catch (e) { clearTimeout(slow); show(el, 'failed', () => mount(el, o)); }
  }

  // 첫 화면: 담아 둔 메모. 새 측정 주가 오면 가장 많이 나온 이름이 바뀌었는지 먼저 적는다.
  async function home(el) {
    const list = load();
    if (!el || !list.length) return;
    const rows = await Promise.all(list.slice(0, 5).map(async (m) => {
      let now = `${m.check}에 다시 확인`;
      try {
        const cat = await (await fetch(`data/questions/${encodeURIComponent(m.key)}.json`)).json();
        const q = cat.questions.find((x) => x.slug === m.slug);
        if (cat.week_start !== m.week && q) now = q.names[0].name === m.first ? `${cat.week_label}에도 ${j(m.first, '이', '가')} 가장 많이 나왔습니다` : `가장 많이 나온 이름이 바뀌었습니다: ${m.first} → ${q.names[0].name}`;
      } catch (e) { /* 자료를 못 읽으면 저장한 내용만 보여 준다 */ }
      return `<li><a href="?key=${encodeURIComponent(m.key)}"><b>${esc(m.short)}</b></a> ${esc(m.names.join(', '))}<span class="memo-why">${esc(now)}</span></li>`;
    }));
    el.innerHTML = `<h2 class="memo-title">내 메모 ${list.length}개</h2><ul class="memo-list">${rows.join('')}</ul>`;
    el.hidden = false;
  }

  window.BanmunMemo = { mount, home, STATES };
})();
