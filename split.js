/* split.js: 답에 적힌 이름마다 그 이름이 나온 질문을 찾고, 내가 고른 질문의 이름만 남긴다.
   입력은 붙여넣은 답과 data/questions/<품목>.json뿐이다. 외부 라이브러리와 네트워크 호출이 없다. */
(function (root) {
  'use strict';

  const SEP = '\\s·.,\'"“”‘’°/()（）\\-';
  const norm = (s) => String(s || '').toLowerCase().replace(new RegExp(`[${SEP}]+`, 'g'), '');

  // 같은 회사를 다르게 적은 이름. 답에는 '위닉스', 질문 자료에는 '위닉스 제로 S'처럼 모델명까지 적힌 경우도 잇는다.
  const SAME = [
    ['이케아', 'ikea', 'sniglar', '스니글라르'], ['samsungelectronics', '삼성전자', '삼성', 'samsung'],
    ['lg전자', 'lgelectronics', 'lg'], ['breville', '브레빌'], ['필립스', 'philips'],
    ['네스프레소', 'nespresso'], ['드롱기', 'delonghi'], ['애플', 'apple'], ['다이슨', 'dyson'],
  ];
  const formsOf = (name) => { const n = norm(name); return SAME.find((g) => g.includes(n)) || [n]; };
  const covers = (name, entity) => {
    const e = norm(entity);
    if (formsOf(name).some((f) => e.startsWith(f) || (f.length >= 3 && e.includes(f)))) return true;
    // '이케아 스니글라르' ↔ '아기 침대(SNIGLAR 스니글라르)': 회사 이름을 뺀 나머지 낱말이 모두 들어 있을 때
    const [brand, ...rest] = String(name).split(/[\s()]+/).map(norm).filter(Boolean);
    return rest.length > 0 && rest.join('').length >= 3 && rest.every((t) => e.includes(t))
      && (e.includes(brand) || SAME.some((g) => g.includes(brand)));
  };

  // '신생아 아기침대 추천해 줘' → '신생아 아기침대'
  const shortOf = (text) => String(text || '')
    .replace(/\s*(추천해 ?줘|추천 좀 해 ?줘|알려 ?줘)[.?]?$/, '')
    .replace(/\s*(유명한 데|괜찮은 거|(괜찮은|좋은|인기 있는) 브랜드|(어디|어느) 브랜드가 좋아\?|(어디|뭐)가 좋아\?)$/, '')
    .replace(/(은|는)?\?$/, '').trim();

  // 답에서 이름 찾기: 긴 이름부터 찾고, 한 번 쓴 자리는 다시 쓰지 않는다.
  function findNames(text, cat, extra) {
    const src = String(text || '');
    const pool = new Set(extra || []);
    cat.questions.forEach((q) => q.names.forEach((n) => pool.add(n.name)));
    SAME.forEach((g) => g.forEach((f) => pool.add(f)));
    const used = new Array(src.length).fill(false);
    const out = [];
    [...pool].filter((n) => norm(n).length >= 2).sort((a, b) => norm(b).length - norm(a).length).forEach((name) => {
      const re = new RegExp([...norm(name)].map((c) => c.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join(`[${SEP}]*`), 'i');
      const m = re.exec(src);
      if (!m) return;
      const a = m.index; const b = a + m[0].length;
      if (used.slice(a, b).some(Boolean)) return;
      if (/^[a-z]+$/.test(norm(name)) && /[a-z]/i.test((src[a - 1] || '') + (src[b] || ''))) return;
      for (let i = a; i < b; i += 1) used[i] = true;
      if (!out.some((x) => formsOf(x.name).some((f) => formsOf(m[0]).includes(f)))) out.push({ name: m[0], at: a });
    });
    return out.sort((x, y) => x.at - y.at);
  }

  // 이름 하나가 나온 질문 전부. 답에 많이 나온 질문부터, 편수가 없으면 순위가 높은 질문부터.
  function askedIn(name, cat) {
    const hits = [];
    cat.questions.forEach((q, qi) => {
      const pos = q.names.findIndex((n) => covers(name, n.name));
      const e = q.names[pos];
      if (e) hits.push({ qi, pos, slug: q.slug, short: shortOf(q.text), as: e.name, said: e.said, of: e.of, rank: e.rank });
    });
    return hits.sort((a, b) => ((b.said || 0) - (a.said || 0)) || ((a.rank || 99) - (b.rank || 99)) || (a.qi - b.qi));
  }

  // 무엇을 사려던 답인지 먼저 짚는다: 첫머리의 물건 이름(‘아기침대는’)과 겹치는 이름 수. 사용자가 바꿀 수 있다.
  function guess(text, cat, names) {
    const head = (/^[\s"“]*([가-힣A-Za-z ]{2,14}?)(?:은|는|이|가|,)\s/.exec(String(text || '')) || [])[1];
    let best = 0; let top = -1;
    cat.questions.forEach((q, qi) => {
      const hit = names.filter((n) => q.names.some((e) => covers(n.name, e.name))).length;
      const s = hit * 2 + (head && norm(shortOf(q.text)).endsWith(norm(head)) ? 3 : 0) - qi * 0.01;
      if (s > top) { top = s; best = qi; }
    });
    return best;
  }

  const KEEP_TOP = 10;
  const KEEP_SAID = 3;

  // pick: 고른 질문 번호. -1이면 '여기에 없어요'(이름표만 붙이고 줄은 긋지 않는다)
  function split(text, cat, pick, extra) {
    const names = findNames(text, cat, extra);
    const p = pick == null ? guess(text, cat, names) : pick;
    const q = cat.questions[p] || null;
    const rows = names.map((n) => {
      const hits = askedIn(n.name, cat);
      const mine = hits.find((h) => h.qi === p) || null;
      // 남김: 내 질문의 답에 많이 나온 이름 10개 안이고 3편 이상. 지움: 그 밖이면서 다른 질문의 답에 더 많이 나온 이름.
      if (mine && mine.pos < KEEP_TOP && (mine.said == null || mine.said >= KEEP_SAID)) return { name: n.name, home: mine, state: 'keep' };
      const away = hits[0] && hits[0] !== mine && (!mine || (hits[0].said || 0) > (mine.said || 0)) ? hits[0] : null;
      if (away && q) return { name: n.name, home: away, here: mine ? mine.said : 0, state: 'drop' };
      return { name: n.name, home: mine || hits[0] || null, state: 'open' };
    });
    const by = (s) => rows.filter((r) => r.state === s);
    const keep = by('keep').sort((a, b) => ((b.home.said || 0) - (a.home.said || 0)) || ((a.home.rank || 99) - (b.home.rank || 99)));
    return {
      pick: p, question: q, short: q ? shortOf(q.text) : '', rows, keep, drop: by('drop'), open: by('open'),
      absent: q ? q.names.slice(0, 3).map((n) => n.name).filter((n) => !keep.some((k) => k.home.as === n)) : [],
    };
  }

  // 다시 물을 문장: 고른 질문 + 뺄 물건 + 남은 이름
  function askAgain(res, cat) {
    if (!res.question) return '';
    const t = res.question.text;
    const away = [...new Set(res.drop.map((r) => r.home.short))].slice(0, 2);
    const what = cat.kind === 'goods' ? '모델명, 크기, 가격' : '요금, 위치, 취소 조건';
    const who = res.keep.map((r) => r.home.as).join(', ');
    return t + (/[?.]$/.test(t) ? '' : '.')
      + (away.length ? ` ${away.join(', ')} 쪽 이름은 빼 줘.` : '')
      + (who ? ` ${who}의 ${what}을 한 표에 적고, 더 나은 이름이 있으면 하나만 이유와 함께 알려 줘.` : ` 이름마다 ${what}을 적어 줘.`);
  }

  const priceUrl = (name, cat) => `https://search.naver.com/search.naver?query=${encodeURIComponent(`${name} ${cat.kind === 'goods' ? '최저가' : '예약'}`)}`;

  // 다음 측정 뒤 첫 월요일 09:30(한국 시각) 일정 파일
  function reminder(short, nextWeekStart, url) {
    const d = new Date(`${nextWeekStart}T00:30:00Z`); d.setUTCDate(d.getUTCDate() + 1);
    const f = (x) => x.toISOString().replace(/[-:]|\.\d{3}/g, '');
    const ics = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//banmun//ko', 'BEGIN:VEVENT', `UID:${f(d)}-${encodeURIComponent(short)}@banmun`,
      `DTSTAMP:${f(new Date())}`, `DTSTART:${f(d)}`, `DTEND:${f(new Date(d.getTime() + 9e5))}`, `SUMMARY:${short} 메모 다시 보기`, `DESCRIPTION:${url}`,
      'END:VEVENT', 'END:VCALENDAR'].join('\r\n');
    return { ics, label: `${d.getUTCMonth() + 1}월 ${d.getUTCDate()}일` };
  }

  const api = { norm, covers, shortOf, findNames, askedIn, guess, split, askAgain, priceUrl, reminder };
  root.BanmunSplit = api;
  if (typeof module !== 'undefined') module.exports = api;
})(typeof window !== 'undefined' ? window : globalThis);
