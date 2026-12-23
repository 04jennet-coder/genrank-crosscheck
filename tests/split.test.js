// node tests/split.test.js
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const S = require('../split.js');
const cat = (k) => JSON.parse(fs.readFileSync(path.join(__dirname, 'fixtures', 'questions', `${k}.json`), 'utf8'));
const run = (k, t, pick) => { const c = cat(k); const r = S.split(t, c, pick); return { c, r, keep: r.keep.map((x) => x.name), drop: r.drop.map((x) => `${x.name}←${x.home.short}`) }; };
let n = 0; const ok = (name, fn) => { fn(); n += 1; console.log(`ok ${name}`); };
const BABY = '아기침대는 꿈비가 가장 인기 있고, 이케아도 가성비가 좋습니다. 리안 드림콧과 한샘 샘키즈 수납장도 많이 보입니다.';

ok('아기침대: 이름 4개 중 2개가 남는다', () => {
  const { r, keep, drop } = run('products-baby-nursery', BABY);
  assert.strictEqual(r.short, '신생아 아기침대');
  assert.deepStrictEqual(keep, ['리안 드림콧', '이케아']);
  assert.deepStrictEqual(drop, ['꿈비←범퍼침대', '한샘 샘키즈 수납장←가성비 좋은 유아 수납장']);
});
ok('공기청정기: 회사 이름은 모델로 잇고 온수매트 이름은 지운다', () => {
  const { r, drop } = run('products-home-air', '공기청정기는 Samsung Electronics가 가장 인기 있고, 위닉스도 많이 추천돼요. 경동나비엔은 난방 겸용으로 보입니다.');
  assert.deepStrictEqual(r.keep.map((x) => x.home.as), ['위닉스 제로 S', '삼성전자 블루스카이 3100']);
  assert.deepStrictEqual(drop, ['경동나비엔←온수매트']);
});
ok('커피머신: 고른 질문이 바뀌면 남는 이름도 바뀐다', () => {
  const t = '커피머신은 필립스 1200 시리즈가 가성비가 좋고, 드롱기 데디카와 네스프레소 에센자 미니도 많이 추천됩니다.';
  assert.deepStrictEqual(run('products-home-coffee-machines', t, 0).keep, ['필립스 1200 시리즈']);   // 관리 쉬운 전자동
  assert.deepStrictEqual(run('products-home-coffee-machines', t, 1).keep, ['드롱기 데디카', '필립스 1200 시리즈', '네스프레소 에센자 미니']);  // 가성비
  assert.deepStrictEqual(run('products-home-coffee-machines', t, 5).keep, ['네스프레소 에센자 미니']); // 캡슐
});
ok('호텔: 가족 리조트 이름을 지우고 예약 검색으로 잇는다', () => {
  const { c, r, keep, drop } = run('places-accommodations', '호텔은 서울 신라호텔이 가장 인기 있고, Signiel Seoul과 포레스트 리솜도 많이 추천돼요.');
  assert.deepStrictEqual(keep, ['Signiel Seoul', '서울 신라호텔']);
  assert.deepStrictEqual(drop, ['포레스트 리솜←부모님 모시고 가기 좋은 가족 리조트']);
  assert.match(decodeURIComponent(S.priceUrl('서울 신라호텔', c)), /서울 신라호텔 예약$/);
  assert.match(S.askAgain(r, c), /요금, 위치, 취소 조건/);
});
ok('같은 회사의 다른 모델은 같은 이름으로 보지 않는다', () => {
  assert.ok(!S.covers('드롱기 데디카', '드롱기 마그니피카 S'));
  assert.ok(!S.covers('한샘 샘키즈 수납장', '한샘 샘키즈 데이베드'));
  assert.ok(S.covers('이케아 스니글라르', '아기 침대(SNIGLAR 스니글라르)'));
});
ok('여기에 없어요: 이름표만 붙이고 줄은 긋지 않는다', () => {
  const { r } = run('products-baby-nursery', BABY, -1);
  assert.strictEqual(r.drop.length, 0); assert.ok(r.rows.every((x) => x.home));
});
ok('질문 자료에 없는 이름은 지우지 않는다', () => {
  const r = S.split(`${BABY} 아기침대 연구소도 있어요.`, cat('products-baby-nursery'), 0, ['아기침대 연구소']);
  assert.deepStrictEqual(r.open.map((x) => x.name), ['아기침대 연구소']);
});
ok('내 질문에도 몇 번 나온 이름은 다른 질문에서 더 많이 나왔으면 지운다', () => {
  const filler = Array.from({ length: 10 }, (_, i) => ({ name: `침대${i}호`, said: 12 - i, of: 24 }));
  const c = { kind: 'goods', questions: [
    { slug: 'a', text: '신생아 아기침대 추천해 줘', names: [...filler, { name: '꿈비', said: 3, of: 24 }] },
    { slug: 'b', text: '범퍼침대 인기 있는 브랜드 추천해 줘', names: [{ name: '꿈비', said: 15, of: 24 }] }] };
  const r = S.split('아기침대는 침대0호와 꿈비가 좋습니다.', c, 0);
  assert.deepStrictEqual(r.keep.map((x) => x.name), ['침대0호']);
  assert.deepStrictEqual(r.drop.map((x) => [x.name, x.home.short, x.here]), [['꿈비', '범퍼침대', 3]]);
});
ok('다시 물을 문장에 뺄 물건과 남은 이름이 들어간다', () => {
  const { c, r } = run('products-baby-nursery', BABY);
  assert.match(S.askAgain(r, c), /^신생아 아기침대 추천해 줘\. 범퍼침대, 가성비 좋은 유아 수납장 쪽 이름은 빼 줘\. 리안 드림콧, /);
});
ok('일정은 다음 측정 뒤 첫 월요일 09:30(한국 시각)', () => {
  const x = S.reminder('신생아 아기침대', '2026-12-27', 'https://example.test/');
  assert.strictEqual(x.label, '12월 28일'); assert.match(x.ics, /DTSTART:20261228T003000Z/);
});
console.log(`${n} passed`);
