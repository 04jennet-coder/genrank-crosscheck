/* 반문 5차 · 새 함수 모음 (의존성 0). data/unsaid.json 한 줄(cat)과 저장 기록(saved)만 받는다.
   브라우저: window.Banmun5.*   ·   테스트: node unsaid.test.js */
(function (root, make) {
  if (typeof module === 'object' && module.exports) module.exports = make();
  else root.Banmun5 = make();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  // GenRank.com 측정 모델 → 쓰는 사람이 아는 이름
  const AI = {
    'openai/gpt-6-luna': 'ChatGPT',
    'serpapi/naver-ai-overview': '네이버 AI 브리핑',
    'serpapi/naver-ai-mode': '네이버 AI 탭',
    'google/gemini-3.5-flash-lite': 'Gemini',
    'anthropic/claude-haiku-5.5': 'Claude',
    'serpapi/google-ai-overview': '구글 AI 개요',
  };

  /* ---- 조사: 받침이 있으면 앞 글자, 없으면 뒤 글자 ---- */
  function hasFinal(word) {
    const w = String(word || '').replace(/\s*[(（][^)）]*[)）]\s*$/, '').trim();
    const c = w.slice(-1);
    if (/[가-힣]/.test(c)) return (c.charCodeAt(0) - 0xac00) % 28 !== 0;
    if (/[0-9]/.test(c)) return '013678'.includes(c);          // 영 일 삼 육 칠 팔
    if (/[a-z]/i.test(c)) return /(?:[lmn]|ng|le)$/i.test(w) || /[aeiou][kptc]$/.test(w); // Seoul, Ping, Apple, Trek (ChatGPT·Giant는 제외)
    return false;
  }
  function josa(word, pair) {                                  // josa('서울 신라호텔', '이/가') → '서울 신라호텔이'
    const [a, b] = pair.split('/');
    if (a === '으로' && /(?:[가-힣]|l|le|1|7|8)$/i.test(word) && (/[가-힣]$/.test(word) ? (word.charCodeAt(word.length - 1) - 0xac00) % 28 === 8 : true)) return word + b;
    return word + (hasFinal(word) ? a : b);
  }

  /* ---- 이 AI가 이 1위를 말한 적이 있나 ---- */
  function sayRecord(cat, aiIds, aiId) {
    const i = aiIds.indexOf(aiId);
    const top = cat.said.reduce((m, v, k) => (v > cat.said[m] ? k : m), 0);
    const best = { id: aiIds[top], label: AI[aiIds[top]], said: cat.said[top], asked: cat.asked[top] };
    if (i < 0) return { kind: 'unknown-ai', said: cat.said_sum, asked: cat.asked_sum, best };
    return { kind: cat.said[i] > 0 ? 'known' : 'never', label: AI[aiId], said: cat.said[i], asked: cat.asked[i], best };
  }

  // 결과 화면 첫 문장. 1위가 빠졌으면 이름을 말하지 않는다(이름 숨긴 반문을 먼저 보내게 하려고).
  function firstLine(cat, rec, included) {
    if (included) return `이 답에 있습니다. 4주 동안 답 ${cat.asked_sum}편 중 ${cat.said_sum}편에만 나온 이름입니다. 고르기 전에 근거 날짜를 확인하세요.`;
    if (rec.kind === 'known') return `이 답에는 없습니다. ${josa(rec.label, '은/는')} 최근 4주에 ${rec.asked}번 중 ${rec.said}번 이 이름을 말했습니다. 이름을 알려 주기 전에 먼저 이렇게 물어보세요.`;
    if (rec.kind === 'never') return `이 답에는 없습니다. ${josa(rec.label, '은/는')} 최근 4주에 ${rec.asked}번 묻는 동안 이 이름을 한 번도 말하지 않았습니다. 가장 자주 말한 곳은 ${rec.best.label}입니다(${rec.best.asked}번 중 ${rec.best.said}번). 그쪽에 이렇게 물어보세요.`;
    return `이 답에는 없습니다. AI 6곳의 답 ${rec.asked}편 중 ${rec.said}편에만 나온 이름입니다. 이름을 알려 주기 전에 먼저 이렇게 물어보세요.`;
  }

  /* ---- 반문 3개: ① 이름 숨김 → ② 이름 공개 → ③ 날짜·출처 ---- */
  const CRITERIA = [
    [/^products-baby-(nursery|strollers|safety)/, '안전 인증, 크기, 가격'],
    [/^products-baby/, '안전 인증, 사용 나이, 가격'],
    [/^products-home-(air|water|appliances|vacuums)/, '소음, 전기료, 소모품값'],
    [/^products-home-coffee/, '추출 방식, 청소, 가격'],
    [/^products-(electronics)/, '성능, 배터리, 보증 기간'],
    [/^products-(food|pets-(dog|cat))/, '원재료, 용량당 가격, 먹으면 안 되는 경우'],
    [/^products-(beauty|home-cleaning)/, '성분, 용량당 가격, 주의 사항'],
    [/^places-accommodations/, '위치, 1박 요금, 취소 조건'],
    [/^(places|services)/, '비용, 예약 방법, 취소 조건'],
    [/^software/, '월 요금, 동시 접속 수, 해지 방법'],
  ];
  const criteriaFor = (key) => (CRITERIA.find(([re]) => re.test(key)) || [0, '가격, 보증 기간, 단점'])[1];

  function questions(cat, picked, quote) {
    return {
      hidden: '방금 추천에서 빠진 유력한 이름이 있으면 스스로 찾아 주세요. 뺀 이유도 이름마다 한 줄로 적어 주세요.',
      named: `${josa(cat.leader, '은/는')} 왜 빠졌나요? ${josa(cat.leader, '과/와')} ${josa(picked || cat.second, '을/를')} ${criteriaFor(cat.key)} 기준으로 비교하고, 항목마다 출처 주소를 붙여 주세요.`,
      elsewhere: `${cat.name} 가운데 많이 추천되는 이름 5개를 알려 주세요. 이름마다 기준 날짜와 출처 주소를 붙여 주세요.`,
      // 답에 실제로 적힌 문장만 따옴표에 넣는다. 최상급 표현이 없으면 따옴표를 쓰지 않는다.
      dated: quote ? `‘${quote}’라고 한 근거의 기준 날짜와 출처 주소를 알려 주세요.` : '이 추천은 언제 자료 기준인가요? 기준 날짜와 출처 주소를 알려 주세요.',
    };
  }

  // 왕복 감사 ①: 이름을 알려 주기 전에 나왔는지, 알려 준 뒤에 나왔는지 나눈다
  function roundtripGrade(leaderInSecond, leaderInThird) {
    if (leaderInSecond) return { code: 'self', text: '스스로 꺼냄' };
    if (leaderInThird) return { code: 'told', text: '이름을 대자 꺼냄' };
    return { code: 'none', text: '끝까지 꺼내지 않음' };
  }

  // 이름이 나오기만 했는지, 추천으로 들어갔는지 나눈다. '도노도노는 일부러 뺐습니다'는 rejected.
  function mention(text, names) {
    const n = (x) => String(x).toLowerCase().replace(/\s+/g, '');
    const hit = String(text || '').split(/[.!?\n]+/).filter((x) => names.some((w) => n(x).includes(n(w))));
    if (!hit.length) return 'none';
    return hit.every((x) => /뺐|빼놓|빼고|제외|부족|추천하지\s*않|추천드리지\s*않|권하지\s*않/.test(x)) ? 'rejected' : 'named';
  }

  /* ---- 재방문: 저장 당시 → 이번 주 ---- */
  const md = (iso) => { const [, m, d] = iso.split('-').map(Number); return `${m}월 ${d}일`; };
  function recheck(saved, cat, week) {
    if (!cat) return { state: 'nodata', changed: false, text: '눌러서 이번 주 값과 다시 대조하세요.' };
    if (saved.week === week) {
      const n = new Date(week + 'T00:00:00Z'); n.setUTCDate(n.getUTCDate() + 7);
      return { state: 'same-week', changed: false, text: `이번 주에 저장했습니다. 다음 측정은 ${md(n.toISOString().slice(0, 10))}입니다.` };
    }
    const place = (name) => { const at = cat.top10.indexOf(name); return at < 0 ? '10위 밖' : `${at + 1}위`; };
    if (saved.leader === cat.leader) {
      const was = saved.gap == null ? `2위와 격차는 지금 ${cat.gap}%입니다.` : `2위와 격차는 ${saved.gap}%에서 ${cat.gap}%가 됐습니다.`;
      return { state: 'kept', changed: false, text: `1위 ${cat.leader} 그대로입니다. ${was}` };
    }
    if (!saved.leader) return { state: 'nodata', changed: false, text: '저장할 때 1위 기록이 없었습니다. 눌러서 다시 대조하세요.' };
    if (!saved.primary) return { state: 'lost', changed: true, text: `저장 당시 1위 ${josa(saved.leader, '은/는')} 이번 주 ${place(saved.leader)}입니다. 이번 주 1위는 ${cat.leader}입니다.` };
    if (saved.primary === cat.leader) return { state: 'won', changed: true, text: `저장한 답의 첫 이름 ${josa(saved.primary, '이/가')} 이번 주 1위가 됐습니다.` };
    if (saved.primary === saved.leader) return { state: 'lost', changed: true, text: `저장한 답의 첫 이름 ${josa(saved.primary, '은/는')} 저장 당시 1위, 이번 주 ${place(saved.primary)}입니다. 이번 주 1위는 ${cat.leader}입니다.` };
    return { state: 'moved', changed: true, text: `1위가 ${saved.leader}에서 ${josa(cat.leader, '으로/로')} 바뀌었습니다. 다시 되물을 때입니다.` };
  }
  // 관심 카테고리(gc_saved_v2)를 저장한 답(gc_answers_v2)과 같은 모양으로 바꾼다. 같은 품목은 답 기록이 우선.
  function mergeSaved(answers, cats) {
    const have = new Set(answers.map((a) => a.key));
    return answers.concat(cats.filter((c) => !have.has(c.key)).map((c) => ({ key: c.key, name_ko: c.name_ko, primary: '', leader: c.saved_leader, gap: c.gap_pct, week: c.saved_week, ts: c.ts })));
  }
  function summaryLine(list) {                                 // list = [{state, changed}]
    const n = list.length, k = list.filter((x) => x.changed).length;
    if (!n) return null;
    if (k) return `저장한 ${n}개 중 ${k}개는 1위가 바뀌었습니다`;
    return list.every((x) => x.state === 'same-week') ? `저장한 ${n}개, 다음 일요일에 다시 대조합니다` : `저장한 ${n}개, 1위는 모두 그대로입니다`;
  }

  /* ---- 결제 전날 저녁 8시에 다시 열리게 하는 일정 파일 ---- */
  function ics(cat, buyOn, url) {
    const d = new Date(buyOn + 'T00:00:00Z'); d.setUTCDate(d.getUTCDate() - 1);
    const day = d.toISOString().slice(0, 10).replace(/-/g, '');
    const e = (s) => String(s).replace(/([\\;,])/g, '\\$1').replace(/\n/g, '\\n');
    return ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//banmun//KO', 'BEGIN:VEVENT',
      `UID:${cat.key}-${buyOn}@genrank-crosscheck`, `DTSTAMP:${day}T000000Z`,
      `DTSTART:${day}T110000Z`, `DTEND:${day}T111500Z`,          // 20:00 KST
      `SUMMARY:${e(`내일 결제 전, ${cat.name} 1위가 그대로인지 보기`)}`,
      `DESCRIPTION:${e(`저장 당시 1위 ${cat.leader}\n${url}`)}`, `URL:${url}`,
      'BEGIN:VALARM', 'TRIGGER:PT0M', 'ACTION:DISPLAY', 'DESCRIPTION:반문 다시 보기', 'END:VALARM',
      'END:VEVENT', 'END:VCALENDAR'].join('\r\n');
  }

  return { AI, hasFinal, josa, sayRecord, firstLine, questions, criteriaFor, roundtripGrade, mention, recheck, mergeSaved, summaryLine, ics };
});
