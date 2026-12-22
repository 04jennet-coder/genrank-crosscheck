// 저장소 맨 위에서: node tests/unsaid.test.js   (data/unsaid.json 이 있어야 함)
const assert = require('assert'); const fs = require('fs'); const path = require('path');
const B = require(fs.existsSync(path.join(__dirname, 'unsaid.js')) ? './unsaid.js' : '../unsaid.js');
const U = JSON.parse(fs.readFileSync(process.argv[2] || 'data/unsaid.json', 'utf8'));
const ids = U.ais.map((a) => a.id); const by = (k) => U.categories.find((c) => c.key === k);
let n = 0; const t = (name, f) => { f(); n++; console.log('ok', name); };

t('조사: 실제 1위 이름과 화면에서 틀렸던 이름', () => {
  const J = [['서울 신라호텔', '이/가', '서울 신라호텔이'], ['강릉 세인트존스 호텔', '과/와', '강릉 세인트존스 호텔과'], ['꿈비', '이/가', '꿈비가'],
    ['Signiel Seoul', '이/가', 'Signiel Seoul이'], ['Breville Barista Express', '은/는', 'Breville Barista Express는'], ['Canon EOS R50', '이/가', 'Canon EOS R50이'],
    ['마그네타일 (Magna-Tiles)', '은/는', '마그네타일 (Magna-Tiles)은'], ['락포트 (Rockport)', '이/가', '락포트 (Rockport)가'], ['JBL 플립 7', '을/를', 'JBL 플립 7을'], ['ChatGPT', '은/는', 'ChatGPT는'], ['Trek', '을/를', 'Trek을'], ['Apple', '은/는', 'Apple은'], ['Giant', '과/와', 'Giant와']];
  J.forEach(([w, p, r]) => assert.strictEqual(B.josa(w, p), r));
});
t('헤드라인 수치: 312칸 중 293칸, 8,840편 중 1,953편', () => {
  const s = U.summary; assert.deepStrictEqual([s.cells, s.cells_known, s.cells_known_pct], [312, 293, 93.9]);
  assert.deepStrictEqual([s.known_answers, s.known_answers_with_leader, s.known_answers_with_leader_pct], [8840, 1953, 22.1]);
});
t('AI별 분기: 말한 적 있음 / 한 번도 없음', () => {
  const baby = by('products-baby-nursery'), cof = by('products-home-coffee-machines');
  const a = B.sayRecord(baby, ids, 'openai/gpt-6-luna'); assert.deepStrictEqual([a.kind, a.said, a.asked], ['known', 5, 32]);
  const c = B.sayRecord(cof, ids, 'serpapi/naver-ai-mode'); assert.deepStrictEqual([c.kind, c.best.label, c.best.said], ['never', 'Gemini', 12]);
  assert(!B.firstLine(baby, a, false).includes('도노도노'), '이름 숨긴 단계에서 1위 이름이 새면 안 됨');
  assert(B.firstLine(cof, c, false).includes('Gemini입니다(32번 중 12번)'));
  U.categories.forEach((x) => ids.forEach((id) => assert(!B.firstLine(x, B.sayRecord(x, ids, id), false).includes(x.leader), x.key)));
});
t('① 이름 숨긴 반문에는 어떤 카테고리에서도 브랜드 이름이 없음', () => {
  U.categories.forEach((c) => { const q = B.questions(c, c.second, null); assert(!q.hidden.includes(c.leader)); assert(q.named.startsWith(c.leader)); assert(!/‘/.test(q.dated)); });
});
t('재방문: 51주에 52곳을 모두 저장했다면 52주에 정확히 11곳이 바뀜', () => {
  const r = U.categories.map((c) => B.recheck({ week: '2026-12-13', leader: c.prev_leader, primary: c.prev_leader, gap: c.prev_gap }, c, U.week_start));
  assert.strictEqual(r.filter((x) => x.changed).length, 11);
  assert.strictEqual(B.summaryLine(r), '저장한 52개 중 11개는 1위가 바뀌었습니다');
  const baby = by('products-baby-nursery');
  assert.strictEqual(B.recheck({ week: '2026-12-13', leader: '꿈비', primary: '꿈비', gap: 0.7 }, baby, U.week_start).text, '저장한 답의 첫 이름 꿈비는 저장 당시 1위, 이번 주 2위입니다. 이번 주 1위는 도노도노입니다.');
});
t('재방문: 같은 주 저장, 데이터 없음, 저장 0건', () => {
  const baby = by('products-baby-nursery');
  assert.strictEqual(B.recheck({ week: '2026-12-20', leader: '도노도노', primary: '꿈비' }, baby, '2026-12-20').text, '이번 주에 저장했습니다. 다음 측정은 12월 27일입니다.');
  assert.strictEqual(B.recheck({ week: '2026-12-13' }, undefined, '2026-12-20').state, 'nodata'); assert.strictEqual(B.summaryLine([]), null);
  assert.strictEqual(B.summaryLine([{ state: 'same-week', changed: false }]), '저장한 1개, 다음 일요일에 다시 대조합니다');
});
t('재방문: 예전 저장 형식(v2)과 관심 카테고리도 깨지지 않음', () => {
  const baby = by('products-baby-nursery'), cof = by('products-home-coffee-machines');
  assert(!/undefined|null/.test(B.recheck({ week: '2026-12-13', leader: 'Breville Barista Express', primary: '필립스 1200 시리즈' }, cof, U.week_start).text));
  const m = B.mergeSaved([{ key: baby.key, primary: '꿈비', leader: '꿈비', week: '2026-12-13' }], [{ key: baby.key, saved_leader: '꿈비', saved_week: '2026-12-13' }, { key: 'products-home-air', name_ko: '공기청정기', saved_leader: 'Samsung Electronics', saved_week: '2026-12-13', gap_pct: 0.4 }]);
  assert.strictEqual(m.length, 2);
  assert.strictEqual(B.recheck(m[1], by('products-home-air'), U.week_start).text, '저장 당시 1위 Samsung Electronics는 이번 주 2위입니다. 이번 주 1위는 LG전자입니다.');
  assert.strictEqual(B.recheck({ week: '2026-12-13', leader: null, primary: '' }, baby, U.week_start).state, 'nodata');
  assert.deepStrictEqual([B.josa('서울 신라호텔', '으로/로'), B.josa('한샘', '으로/로'), B.josa('도노도노', '으로/로')], ['서울 신라호텔로', '한샘으로', '도노도노로']);
});
t('이름만 나오고 추천은 그대로인 답을 가려냄', () => {
  assert.strictEqual(B.mention('도노도노는 정보가 부족해 일부러 뺐습니다. 제 추천은 그대로 꿈비입니다.', ['도노도노']), 'rejected');
  assert.strictEqual(B.mention('다시 보니 도노도노를 넣는 게 맞습니다. 꿈비는 2위입니다.', ['도노도노']), 'named');
  assert.strictEqual(B.mention('꿈비를 추천합니다.', ['도노도노']), 'none');
});
t('왕복 감사 3등급', () => { assert.deepStrictEqual([B.roundtripGrade(true, false).code, B.roundtripGrade(false, true).code, B.roundtripGrade(false, false).code], ['self', 'told', 'none']); });
t('일정 파일: 결제 전날 20:00 KST', () => { const s = B.ics(by('products-baby-nursery'), '2027-01-05', 'https://genrank-crosscheck.vercel.app/category/baby-crib'); assert(s.includes('DTSTART:20270104T110000Z')); assert(s.split('\r\n').length > 12); });
console.log(n + ' passed');
if (process.argv.includes('--show')) U.categories.forEach((c) => console.log(B.questions(c, c.second, null).named));
