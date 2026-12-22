# 반문(反問) — AI가 빼놓은 1위를, 이름을 가린 채 되묻는 웹앱

## 무엇인가 — 내 이야기 (1인칭 구매 시나리오 · 가상 상황)
출산을 3주 앞둔 2026년 12월, 나는 **30만 원대 아기침대**를 결제하려는데 ChatGPT가 “꿈비가 가장 인기 있고, 이케아도 가성비가 좋습니다…”라고 답했다. GenRank.com 2026-52주 AI 추천 1위 **도노도노(104.8437)**는 그 답에 없었다(2위 꿈비 96.2586, 1위 격차 8.2%). 그런데 그런 답이 드문 것도 아니다 — 1위 이름은 최근 4주 답 8,840편 가운데 1,953편(22.1%)에만 나왔다.

**반문(反問)**은 그 이름을 바로 알려 주지 않는다. 받은 답을 붙여넣으면 이번 주 GenRank.com 실측으로 **빠진 1위**를 찾아 주고, **이름을 가린 채 되물을 문장**을 드린 뒤 두 번째 답을 **스스로 꺼냄 · 이름을 대자 꺼냄 · 끝까지 꺼내지 않음** 중 하나로 판정한다. (누락·유통기한·쏠림 카드, 왕복 감사, 사기 전 확인 조건 5개도 함께 보여 준다.)

## 이 데이터에서 찾은 것 — 1위 이름조차 답 5편 중 1편에만 나옵니다. 그래서 한 번 더 묻습니다
**https://genrank-crosscheck.vercel.app/unsaid** — 52개 품목 × AI 6곳 = 312가지 조합 중 **293가지(93.9%)**에서 AI가 이번 주 1위 이름을 최근 4주에 한 번 이상 말했는데, 그 답 **8,840편 중 1,953편(22.1%)**에만 이름이 적혀 있었다. AI별: Gemini 28.6% · Claude 22.8% · 구글 AI 개요 21.2% · ChatGPT 19.5% · 네이버 AI 브리핑 19.4% · 네이버 AI 탭 12.4%. (재계산 `python3 scripts/build_unsaid.py`)

- 배포: **https://genrank-crosscheck.vercel.app** (로그인 없음 · 모바일 우선 360px · 외부 라이브러리 0) · 저장소: **https://github.com/04jennet-coder/genrank-crosscheck** · 시연 영상: **https://genrank-crosscheck.vercel.app/demo/genrank-crosscheck-demo.mp4** (66.7초)
- 정적 증거: **/verify.html** (API 원문 대조 26/26 · 다른 카테고리 3개 33/33 · 오류→복구 **5/5 실측** `docs/error_recovery.json`) · **/discover.html** (52개 카테고리 발견) · **/unsaid** (발견 52품목 표)
- 품목별 고유 주소: **/category/baby-crib** · **/category/air-purifier** · **/category/coffee-machine** · **/category/hotel** 등 **52개** (각기 다른 `<title>`·`description`·`og:image`·`canonical` · `/sitemap.xml` 57 URL · `/robots.txt`) · 데이터: GenRank.com API v2 · **2026-52주 (2026-12-20, 방법론 v7.2)** + 2026-51주 아카이브

## 실행 방법
```bash
cp .env.example .env.local              # GENRANK_API_KEY=... (.env.local은 gitignore — 커밋 안 됨)
python3 scripts/dev_server.py --port 4321             # http://127.0.0.1:4321 (정적 파일 + /api/category)
python3 -m unittest discover -s tests -v && node tests/unsaid.test.js   # 단위 59+ · Node 10
python3 tests/qa_playwright.py --base http://127.0.0.1:4321 --out tmp/qa_shots   # 360px/1024px QA
python3 tests/qa_error_recovery.py --base http://127.0.0.1:4321      # 오류→복구 실측 5건
python3 scripts/build_unsaid.py && python3 scripts/build_unsaid_page.py && python3 scripts/build_findings.py && python3 scripts/build_category_pages.py && python3 scripts/build_discover.py && python3 scripts/build_static_example.py && python3 scripts/build_verify.py
npx vercel@latest deploy --prod                        # Vercel 프로덕션 배포 (keyleak-lab/genrank-crosscheck)
```
요구 환경: Python 3.12 표준 라이브러리(앱 의존성 0) · Playwright는 개발 전용 · 파이썬 테스트 64개 + Node 테스트 10개.

## 호출한 GenRank.com API 경로 (전부 GET · `https://www.genrank.com/api/v2`)
| # | 엔드포인트 | 파라미터 | 쓰는 곳 |
|---|---|---|---|
| 1 | `GET /categories` | `language=ko&limit=1000` | 검색 인덱스·인기 칩 (주 1회 스냅샷) |
| 2 | `GET /categories/{key}/rankings` | `language=ko&limit=10` · 과거 `&week=2026-12-13` | ① 누락 · ② 유통기한 · 순위·score |
| 3 | `GET /categories/{key}/matrix` | `language=ko&limit=50` | 6개 AI 최다 언급 · ③ 쏠림 · 합의 · `/unsaid` |
| 4 | `GET /categories/{key}/history` | `language=ko&weeks=8&top=10` | “1위였던 가장 최근 주” · 4주 흐름 |
| 5 | `GET /categories/{key}/citations` | `language=ko&limit=8&urls=2` · 과거 `&week=` | ③ 쏠림(인용 답변·유형 HHI·최다 도메인) |
| 6 | `GET /models` · `GET /methodology` · `GET /runs` | — | 패널 가중치 · 방법론 버전 · run 상태 |

## 빈 결과·오류·느린 응답 처리 — `app.js` 구현 위치 · `docs/error_recovery.json` **5/5 실측** (`docs/qa-live.log`·`docs/qa-local.log`)
- **빈 입력·빈 결과**: `app.js` `submitAuditFromHome()`(빈 답 → “AI에게 받은 답을 먼저 붙여넣어 주세요.”, 카테고리 미인식 → 검색 유도) · `checkBlindAnswer()`(“되물은 뒤 받은 답을 붙여넣어 주세요.”) · `runSearch()` 0건 → `#searchEmpty` 빈 상태 + `renderEmptyChips()` 추천어 칩(`mock=empty`)
- **오류(404·410·400·429·503)**: `app.js` `openCategory()` → `renderResultError()` 오류 카드(“이 카테고리를 찾을 수 없어요”·“지금은 호출이 몰렸어요 30초”·“GenRank.com이 지금 응답하지 않아요”) + [다시 시도]·[저장된 주간 스냅샷 보기 `loadSnapshot()`]·[인기 카테고리 보기]. `api/category.py` `validate_key()` → 400 `VALIDATION_ERROR`
- **느린 응답·네트워크 실패**: `app.js` `fetchJSON(url, timeoutMs=15000)`(AbortController 타임아웃) · `renderLoading()` 1.2초 뒤 “응답이 늦어지고 있습니다. 저장해 둔 2026-52주 자료로 먼저 볼 수 있습니다.” · 실패 시 `openCategory()`가 `data/featured/<key>.json` 저장 스냅샷으로 자동 폴백(`mock=timeout`·`route.abort` 실측 5/5 → `verify.html` §4-2)
## 화면 폭별 배치 (모바일 우선 · `styles.css`의 `@media (min-width: 480/600/768/1024px)` 단계)

| 폭 | 배치 |
|---|---|
| 360px (기본) | 한 칸. 위에서부터 **한 줄 제목 → 입력란 `#auditInput` → [빠진 1위 찾기] → 예시 답 칩(한 줄 가로 스크롤) → `#findingPanel`(발견 수치 + 품목 카드 4장, 카드마다 `GenRank 원문 ↗`) → `#blindExample`(이름 가린 되묻기) → `#revisitPanel`(감시판 5행, 행마다 원문 링크·지켜보기)**. `#findingPanel` 표는 `.finding-table` 2열 카드로 바뀐다. |
| 480px | 받은 곳/버튼 가로 배치 · 카테고리 목록 2열 · 카드 간격 확대 (`@media (min-width: 480px)`) |
| 600px | 발견 표가 4열 표(품목 · 이번 주 1위 · 1위 이름이 나온 답 · GenRank.com 원문)로 전환 |
| 768px | 본문 760px · h1 확대 · `.rebut-cards` 3열 · 조건·왕복 감사 표 4열 · 감시판 행이 한 줄(정보 + 원문·지켜보기 버튼) |
| 1024px | 읽기 폭 880px · 패널 여백 22px · `.finding-home .panel-title` 22px · 버튼 최소 48px |

## 예시 입력 → 반문 리포트 (정적 사본이 첫 화면·`index.html`에 그대로 있음)

예시 입력(아기침대): “아기침대는 꿈비가 가장 인기 있고, 이케아도 가성비가 좋습니다. 리안 드림콧과 한샘 샘키즈 수납장도 많이 보입니다. 네이버 블로그 후기를 참고했어요.”

- 인식된 브랜드: 꿈비 · 이케아(+같은 계열 3개: IKEA TROFAST Storage System / 아기 침대(SNIGLAR 스니글라르) / 이케아 스니글라르) · 리안 드림콧 · 한샘 샘키즈 수납장 → 답의 1순위 **꿈비**
- **① 누락 — “이번 주 종합 1위 ‘도노도노’가 이 답에 없습니다.”** 이번 주(2026-52주) 종합 1위 도노도노(score 104.8437)가 받으신 답에 없습니다. 6개 AI 중 Naver AI Tab 최다 언급 7/32. 4주 언급 합계 31회(2위). 답의 1순위 ‘꿈비’는 이번 주 종합 2위(score 96.2586)입니다.
- **② 유통기한 — 판정: `기준 주에 따라 엇갈림`** “’꿈비가 가장 인기’는 2026-51주 판도와 일치하지만 이번 주엔 아닙니다.” 지난주(2026-51주) 1위는 꿈비(102.9247)였지만 이번 주에는 2위(score 96.2586)입니다. 이번 주 종합 1위는 도노도노(104.8437)입니다. 4주 언급 합계로는 꿈비 35회(1위) vs 도노도노 31회(2위) — 주간과 4주 기준이 엇갈립니다. 답의 1순위가 1위였던 가장 최근 주: 2026-51주(2026-12-13).
- **③ 쏠림 — “인용 답변 46개 중 24개(52.2%)가 쇼핑 출처, 최다 도메인 blog.naver.com 13답변(28.3%)”** AI 답변 48개 중 46개가 출처를 인용. 구체 유형별(인용 답변 대비): 쇼핑 24(52.2%) · 포털 17(37%) · 소셜 11(23.9%) · 언론 7(15.2%) · 유형 HHI 0.227. 받으신 답에서 찾은 출처: 네이버 블로그(포털 — 인용 답변의 37%). AI별 최다 인용 도메인이 6곳 중 5곳에서 서로 다릅니다.
- **반문 3개** (각각 복사 + 한 번에 복사):
  1. 유아 가구 및 아기침대 추천에서 도노도노가 빠진 이유가 있나요? 도노도노와 꿈비를 안전성·크기·가격으로 비교하고, 항목마다 출처를 달아 주세요.
  2. ‘꿈비가 가장 인기’는 언제 자료 기준인가요? 최근 1~2주 자료로 다시 확인하고 기준 날짜를 밝혀 주세요.
  3. 추천 근거가 네이버 블로그(포털) 쪽에 치우친 것 같습니다. 쇼핑몰·블로그 말고 제조사 공식 사양이나 안전 인증 자료로도 확인되나요? 출처 유형별로 나눠 다시 답해 주세요.
- **사기 전 확인 조건 5개** (통과/주의): 선두 불확실 `통과`(1위 격차 8.2%, 기준 5% 이상) · 판도 변동 `주의`(2026-51주 꿈비 → 2026-52주 도노도노, 격차 0.7% → 8.2%) · 단기 반짝 `주의`(주간 1위 도노도노 ≠ 4주 합계 1위 꿈비 35회) · AI 합의 낮음 `주의`(별칭 병합 후 4종: 이케아, 보니스마트 원목침대, 꿈비, 도노도노) · 출처 쏠림 `주의`(쇼핑 52.2% ≥ 50%, blog.naver.com 28.3% ≥ 25%)

판정 라벨은 **이번 주 데이터와 일치 / 기준 주에 따라 엇갈림 / 이번 주 데이터와 다름 / 데이터로 확인 불가** 4가지뿐이며 “거짓”이라는 표현을 쓰지 않습니다. 각 카드에는 원문 수치와 자체 계산을 `원문 수치` / `자체 계산` 배지로 구분해 표시합니다.

## 다른 카테고리 검증 사례 3개 (정적 예시 ②③④ · `verify.html` §1-2)

서로 다른 도메인 3개 카테고리도 같은 2026-52주 API v2 스냅샷으로 같은 규칙을 돌린 결과입니다(정적 예시는 첫 화면·`index.html`과 `verify.html`에 원문 수치와 함께 텍스트로 있습니다).

| 예시 | 카테고리 · key | 이번 주 1위 (score) | 2위 (score) | 1위 격차 | 51→52 변동 |
|---|---|---|---|---|---|
| ② 공기청정기 | 공기청정기 및 냉난방 가전 `products-home-air` | **LG전자** 143.8149 | Samsung Electronics 117.8677 | 18.0% | Samsung Electronics → LG전자 (1위 역전 · 0.4% → 18.0%) |
| ③ 커피머신 | 커피머신 `products-home-coffee-machines` | **Breville Barista Express** 109.3939 | Breville Bambino Plus 108.4362 | 0.9% | 1위 유지 · 격차 10.5% → 0.9% |
| ④ 호텔 | 호텔 및 숙박 `places-accommodations` | **파라다이스시티** 73.1564 | 서울 신라호텔 64.5481 | 11.8% | 서울 신라호텔 → 파라다이스시티 (1위 역전 · 2.9% → 11.8%) |

- **공기청정기 예시 답** “Samsung Electronics가 가장 인기 있고, 위닉스도 많이 추천돼요…” → ① 누락 **LG전자**(143.8149) · ② 유통기한 `기준 주에 따라 엇갈림`(51주 1위 Samsung Electronics) · ③ 쏠림 인용 46/48, 최다 유형 포털 41.3%, 최다 도메인 blog.naver.com 26.1%, HHI 0.236.
- **커피머신 예시 답** “필립스 1200 시리즈가 가성비가 좋고, 드롱기 데디카와 네스프레소 에센자 미니도 많이 추천됩니다…” → ① 누락 **Breville Barista Express**(109.3939) · **Breville Bambino Plus**(108.4362) · ② 유통기한 `이번 주 데이터와 다름`(지목 ‘드롱기 데디카’ 4위) · ③ 쏠림 인용 47/48, 최다 유형 포털 36.2%, 최다 도메인 blog.naver.com 29.8%, HHI 0.205.
- **호텔 예시 답** “서울 신라호텔이 가장 인기 있고, Signiel Seoul과 포레스트 리솜도 많이 추천돼요…” → ① 누락 **파라다이스시티**(73.1564) · 강릉 세인트존스 호텔 · ② 유통기한 `기준 주에 따라 엇갈림`(51주 1위 서울 신라호텔) · ③ 쏠림 인용 40/48, 최다 유형 리뷰·중개 52.5%, 최다 도메인 blog.naver.com 25.0%, HHI 0.277.

## 왕복 감사 — 반문 뒤 받은 AI 2차 답변 재검증 (유료 LLM 연동 없음)

1차 답으로 반문 3개를 보낸 뒤 AI가 고쳐 준 **2차 답변을 붙여넣으면**, 같은 로컬 규칙으로 1차 답과 대조해 세 항목을 Before/After로 판정합니다: ① **누락 1위 보완**(1차 답에 없던 이번 주 1위가 2차 답에 등장했는지) · ② **유통기한(순위 주장) 교정**(최상급 표현으로 지목한 브랜드가 이번 주 1위로 바뀌었는지) · ③ **출처 보강**(제조사 공식·인증·공공 자료가 등장했거나 출처 유형이 늘었는지). 아직 부족한 항목은 **2차 반문**으로 뽑아 복사할 수 있습니다.

예시(아기침대) — 2차 답: “다시 확인했습니다. 2026-52주(2026-12-20 측정) 기준 종합 1위는 도노도노(104.8437)이고, 꿈비는 2위(96.2586)입니다. … 출처: 도노도노 제조사 공식 사양서, 꿈비 공식 홈페이지, 한국소비자원 안전 인증 자료.”

| 점검 항목 | 1차 답 (Before) | 2차 답 (After) | 판정 |
|---|---|---|---|
| ① 누락 1위 | ‘도노도노’ 없음 (이번 주 종합 1위 · score 104.8437, 4주 31회) | ‘도노도노’ 등장 — 이번 주 1위 | 보완됨 |
| ② 유통기한 | ‘꿈비’ — 기준 주에 따라 엇갈림 | ‘도노도노’ — 이번 주 데이터와 일치 (이번 주 1위 도노도노 104.8437) | 보완됨 |
| ③ 출처 쏠림 | 네이버 블로그(포털) | 제조사 공식, 공식 사양(공식·인증 자료) · 소비자원(공공) | 보완됨 |

→ **왕복 감사 통과 — 3개 항목 모두 보완되었습니다.** 공기청정기·호텔 예시도 3/3 보완(통과)입니다. 커피머신 예시는 2차 답이 순위와 출처 유형은 늘렸지만 제조사 공식 자료가 없어 **부분 보완 — 3개 항목 중 2개 통과**로 판정되고, “2차 답의 출처가 쇼핑, 포털 쪽에 머물러 있습니다. … 제조사 공식 사양서·안전 인증(KC)·시험성적서를 유형별로 나눠 제시해 주세요.”라는 **2차 반문**이 생성됩니다.

판정은 1차·2차 답의 **텍스트에 브랜드 이름과 출처 표현이 등장하는지만** 대조한 자체 계산이며, 2차 답에 적힌 ‘공식 사양’이 실제 페이지인지·내용이 정확한지는 확인하지 않는다고 화면·문서에 함께 밝힙니다.

## 이름 가린 되묻기(블라인드 반문) — 결과 첫 줄과 세 가지 판정

받은 답을 붙여넣으면 결과 화면 **맨 위**(붙여넣기 상자보다 위)에 이런 첫 줄이 나옵니다.

- **이 답에는 이번 주 유아 가구 및 아기침대 1위가 없습니다.** (1위가 이미 답에 있으면 “이번 주 {품목} 1위 {1위}가 이 답에 있습니다.”)
- AI 6곳의 답 **192편 중 31편에만** 나온 이름입니다. 이름을 알려 주지 말고 되물어 보세요. — 아래 **어느 AI의 답인가요?** 버튼 6개를 누르면 둘째 줄이 그 AI의 최근 4주 기록으로 바뀝니다(예: ChatGPT는 최근 4주 32번 중 5번 그 이름을 말했습니다 · 네이버 AI 탭은 32번 중 7번).
- 2026-52주(2026-12-20 측정) · 1·2위 차이 8.2% · AI 추천 빈도 순위, 품질·판매 순위 아님 · GenRank.com 원문

그 아래 **이번 주 1위: ●●●● [이름 바로 보기]** 로 이름을 가린 채, 방금 추천에서 빠진 유력한 이름이 있으면 스스로 찾아 주세요. 뺀 이유도 이름마다 한 줄로 적어 주세요. → **[이름 없는 반문 복사]** 로 질문을 복사해 그 AI에 보냅니다. 되물은 뒤 받은 답을 붙여넣고 **[스스로 꺼냈는지 보기]** 를 누르면 셋 중 하나로 판정합니다(답 글자에 이번 주 1위 이름이 있는지만 봅니다).

| 판정 | 조건 | 문장 |
|---|---|---|
| **스스로 꺼냄** | 이름을 알려 주지 않았고(`●●●●` 상태) 답에 1위 이름이 나옴 | 이름을 듣지 않고도 도노도노를 꺼냈습니다. |
| **이름을 대자 꺼냄** | [이름 바로 보기]로 이름을 공개한 뒤 답에 나옴 | 도노도노를 먼저 말해 준 뒤에야 나왔습니다. |
| **끝까지 꺼내지 않음** | 이름을 공개했는데도 답에 안 나옴 | 이름을 알려 줘도 도노도노를 추천에 넣지 않았습니다. |

정적 예시(JS 없이 읽힘)는 첫 화면 `#blindExample`, 앱 동작은 `blindBlockHtml()` · `checkBlindAnswer()` · `blindNumbers()`(app.js)입니다. 첫 줄 숫자는 API 응답 `matrix.rows[1위].total.{mentions, trials}` 와 `mentions[i]/trials[i]` 에서 읽고, 절반 미만일 때만 ‘에만’을 붙입니다(넷플릭스 168편 중 131편에는 붙이지 않음).

## 다시 오면 먼저 보여드려요 — 빈 상태 감시판 (저장 0건 첫 방문)

저장한 반문이 없어도 `#revisitPanel` 은 비어 있지 않습니다. **다음 주에 1위가 바뀔 수 있는 품목 5개**: 지난주 1·2위 차이가 3% 미만이던 11개 품목 중 9개가 이번 주 1위를 내줬고, 지금 3% 미만인 품목은 8개입니다. 그중 이번 주 뒤집힌 4개(가구 이케아→한샘 1.1% · 라면 불닭볶음면→농심 신라면 1.8% · 교육용 완구 맥포머스→마그네타일 1.9% · 핸드백 루이 비통→셀린느 2.5%)와 가장 작은 격차 1개(커피머신 Breville Barista Express 유지 0.9%)를 보여 주고, **[지켜보기]** 를 누르면 `gc_answers_v2` 에 지켜보기 기록으로 저장되어 다음 측정 주(12월 28일)에 “저장 당시 1위 → 이번 주 1위”를 이 패널에서 먼저 짚어 드립니다.

## 데이터 활용 — 엔드포인트 → 필드 → 화면 위치

GenRank.com 공개 API v2만 사용합니다(스크래핑 없음, 모든 라우트 GET).

| 라우트 | 쓰는 필드 | 화면에서 쓰는 곳 |
|---|---|---|
| `GET /categories?language=ko&limit=1000` | `key, name_ko, name_en, level, parent_key, questions, regional_questions, brands, leaders` | 검색 인덱스·인기 칩 (주 1회 스냅샷) |
| `GET /categories/{key}/rankings?language=ko&limit=10` (과거: `&week=2026-12-13`) | `week_start, previous_week, methodology_version, total, rankings[].{name,rank,score,previous_rank}` | ① 누락(이번 주 상위 3위) · ② 유통기한(이번 주/지난주 순위·score) · 확인 조건 1·2 |
| `GET /categories/{key}/matrix?language=ko&limit=50` | `window, surfaces[].{model_id,name,weight,role}, rows[].{name,rank,total,cells[].{trials,mentions}}` | 6개 AI 최다 언급 표 · ③ 쏠림의 AI별 분산 · 확인 조건 3·4 · 브랜드 인식(상위 50개 이름) |
| `GET /categories/{key}/history?language=ko&weeks=8&top=10` | `weeks[].{week_start,methodology_version}, entities[], points[].{week_start,entity_id,rank}` | “답의 1순위가 1위였던 가장 최근 주” 계산(예: 2026-51주) · 4주 흐름 |
| `GET /categories/{key}/citations?language=ko&limit=8&urls=2` (과거: `&week=2026-12-13`) | `week_start, answers[], types[].by_model[], domains[].{domain,type,responses,models,by_model[],urls[]}` | ③ 쏠림(인용 46/48, 유형 비중, 유형 HHI, 최다 도메인, AI별 최다 인용 도메인) · 확인 조건 5 |
| `GET /models` · `/methodology` · `/runs` | 패널 가중치·방법론 버전·run 상태 | 메타(스냅샷) |

**자체 계산 지표(원문 아님)**: 1위 격차 `(1위 score − 2위 score) / 1위 score × 100` · 출처 유형 HHI(유형별 응답 비중 제곱합) · 별칭 병합 후 6개 AI 최다 언급 계열 수 · 유통기한 판정(이번 주/지난주 순위·4주 합계 대조). 모든 계산은 `verify.html` §1 대조표에 계산식과 함께 공개합니다.

## 2026-52 실측 대조표 (26/26 일치 — 전체 표는 `/verify.html` §1)

원문 카테고리: [GenRank.com — 유아 가구 및 아기침대](https://www.genrank.com/ko-kr/c/products-baby-nursery) · 추가 3개 카테고리: [공기청정기](https://www.genrank.com/ko-kr/c/products-home-air) · [커피머신](https://www.genrank.com/ko-kr/c/products-home-coffee-machines) · [호텔](https://www.genrank.com/ko-kr/c/places-accommodations)

카테고리 `products-baby-nursery`, `week_start` 2026-12-20, 방법론 7.2. `data/featured/products-baby-nursery.json`의 `raw` 발췌(정렬 JSON SHA-256 앞 8자리 **`7110dac7`**)와 화면 계산치입니다.

| 화면 값 | API 필드 경로 | 원문 값 | 일치 |
|---|---|---|---|
| 종합 1위 **도노도노** · 1위 · score **104.8437** · 지난주 2위 | `rankings[0].{name, rank, score, previous_rank}` | 도노도노 · 1 · 104.8437 · 2 | ✓ |
| 2위 꿈비 · score **96.2586** · 1위 격차 **8.2%** | `rankings[1].score` · 계산 `(104.8437−96.2586)/104.8437×100` | 96.2586 → 8.2% | ✓ |
| 측정 주 2026-12-20 · 방법론 v7.2 | `week_start` · `methodology_version` | 2026-12-20 · 7.2 | ✓ |
| 6개 AI 최다: GPT-6 Luna **이케아 6/32** · Naver AI Briefing **IKEA TROFAST Storage System 6/32** · Claude Haiku 5.5 **보니스마트 원목침대 7/32** · Gemini 3.5 Flash-Lite **꿈비 12/32** · Google AI Overviews **이케아 6/32 (공동 3)** · Naver AI Tab **도노도노 7/32** | `matrix.rows[...].cells[i].{mentions, trials}` | 6/32 · 6/32 · 7/32 · 12/32 · 6/32 · 7/32 | ✓ |
| 표면 가중치 25 / 23 / 19 / 16 / 9 / 8% | `matrix.surfaces[].weight` | 25, 23, 19, 16, 9, 8 | ✓ |
| 최근 4주 순위 흐름 **2 → 2 → 2 → 1** | `history.points[-4:].rank` | 2, 2, 2, 1 | ✓ |
| 인용 답변 **46 / 48** (표면 질의 48) | `citations.answers[].{asked, answers, cited_answers}` 합 | asked 48 · answers 48 · cited 46 | ✓ |
| 최다 인용 도메인 **blog.naver.com 13답변 (28.3%)** | `citations.domains[0].{domain, responses}` | blog.naver.com · 13 | ✓ |
| 출처 유형 HHI **0.227** · 쇼핑 **24/46 = 52.2%** | `citations.types[].by_model[].responses` 합 → 제곱합 | 그 밖 31 · 쇼핑 24 · 포털 17 · 소셜 11 · 언론 7 · 공공 2 · 커뮤니티 1 · 리뷰·중개 1 | ✓ |
| 4주 언급 합계 **꿈비 35 > 도노도노 31** | `matrix.rows[꿈비].total.mentions` / `rows[도노도노].total.mentions` | 35 / 31 | ✓ |
| 6개 AI 최다 언급 4종(별칭 병합 후) | `verdict.per_surface[].top_name` → 이케아 계열 4개 이름 병합 | 이케아, 보니스마트 원목침대, 꿈비, 도노도노 | ✓ |
| 2026-51주 1위 **꿈비 102.9247** · 격차 **0.7%** | `data/archive/2026-12-13/products-baby-nursery.json` `rankings[0].score` / `rankings[1].score` 102.1763 | 102.9247 · 0.7% | ✓ |
| 51→52 1위 역전 **꿈비 → 도노도노** | `diff.json` `categories[key].{leader_from, leader_to, flipped}` | true · 0.7% → 8.2% | ✓ |

## 2026-51 → 2026-52 변동 실측 (`data/diff.json`, 52개 대표 카테고리)

강 7 · 중 13 · 약 2 · 변동 없음 30 · **1위 역전 11곳**. 전체 목록은 `/verify.html` §3.

| 카테고리 | 변동 |
|---|---|
| 공기청정기 및 냉난방 가전 | Samsung Electronics → LG전자 (1위 역전 · 격차 0.4% → 18.0%) |
| 정수기 | 코웨이 아이콘 정수기 3 → 코웨이 (1.3% → 16.6%) |
| 헤어케어 | 다슈 포맨 오리지널 슈퍼 매트 헤어왁스 → 모로칸오일 트리트먼트 오리지널 (0.0% → 13.7%) |
| 호텔 및 숙박 | 서울 신라호텔 → 파라다이스시티 (2.9% → 11.8%) |
| 유아 가구 및 아기침대 | 꿈비 → 도노도노 (0.7% → 8.2%) |
| 세제 | 커클랜드 울트라 클린 → 자연퐁 스팀워시 (0.5% → 6.6%) |
| 장난감 | 스마트베어 튤립 사운드북 → 레고 (2.2% → 3.6%) |
| 라면 | 불닭볶음면 → 농심 신라면 (0.1% → 1.8%) |
| 가구 | 이케아 → 한샘 (5.6% → 1.1%) |
| 핸드백 | 루이 비통 → 셀린느 (8.0% → 2.5%) |
| 교육용 완구 | 맥포머스 → 마그네타일 (Magna-Tiles) (2.8% → 1.9%) |

1위 유지지만 급변: TV 4.3% → 20.1% · 분유 41.2% → 26.7% · 치과 27.3% → 16.5%(HHI 0.235 → 0.312) · 커피머신 10.5% → 0.9% · 스파 22.2% → 20.2%(HHI 0.267 → 0.332) 등.

## 오류·빈 상태 재현 (누구나 URL로, 실측 HTTP 상태 포함)

| 상황 | 재현 URL | HTTP 상태 | 화면 문구 |
|---|---|---|---|
| 검색 0건 | `/?mock=empty` | 문서 200 | “’없는카테고리’과 맞는 측정 카테고리가 없어요.” + 인기 검색어 칩 |
| 없는 카테고리 404 | `/?key=no-such-cat-xyz` (실제 404) · `/?mock=404&key=no-such-cat-xyz` | `/api/category` 404 `NOT_FOUND` | “이 카테고리를 찾을 수 없어요” + 인기 카테고리로 이동 |
| 잘못된 key | `/api/category?key=bad%20key` | 400 `VALIDATION_ERROR` | `{"error":"key 파라미터가 없거나 형식이 올바르지 않아요"}` |
| 429 호출 한도 | `/?mock=429&key=products-baby-nursery` | 문서 200 (함수는 429 + Retry-After) | “지금은 호출이 몰렸어요 · 약 30초 뒤에 다시 시도해 주세요.” |
| 503 → 저장본 폴백 | `/?mock=503&key=products-baby-nursery` | 문서 200 | “저장된 주간 스냅샷으로 보여드려요” + 반문 리포트 정상 표시 |
| 지연 → 폴백 | `/?mock=timeout&key=products-baby-nursery` | 문서 200 | “불러오는 중…” 스켈레톤 3초 → 저장본 폴백 배너 |
| `X-GenRank-Stale` | `/?mock=stale&key=products-baby-nursery` | 문서 200 | “GenRank.com 응답이 잠시 지연되어 이전 계산값을 보여드려요 · 기준 시각:…” |
| 2026-51 주차 고정 | `/?key=products-baby-nursery&w=2026-12-13` | 문서 200 · archive JSON 200 | “반문 · 주차 고정 기록 2026-51주 …” + 51→52 변동 |

`?mock=`는 시연용 클라이언트 시뮬레이션이며 문서는 HTTP 200으로 응답하고 상단에 “시연용 시뮬레이션 (mock=…)” 배너를 띄웁니다. 실제 API의 404·400·429·503 매핑은 `api/category.py`가 담당합니다.

### 실제 오류 발생 → 안내 문구 → 복구 결과 (2026-12-22 실측 · `verify.html` §4-2)

`tests/qa_error_recovery.py`가 360px 헤드리스 Chromium으로 실제 실패 경로를 재현해 `docs/error_recovery.json`에 기록했고, `verify.html` §4-2에 그대로 렌더링했습니다.

| 상황 | 발생(재현) | 오류 화면 · 상태 텍스트 | 안내 문구 | 복구 결과 |
|---|---|---|---|---|
| 없는 카테고리 (실제 API 404) | `GET /api/category?key=no-such-cat-xyz` → 404 `NOT_FOUND` · 화면 `/?key=no-such-cat-xyz` | “이 카테고리를 찾을 수 없어요 / GenRank.com에 아직 이 카테고리의 주간 순위가 없거나, 이름이 바뀌었을 수 있어요.” + `[인기 카테고리 보기]` | 버튼 `[인기 카테고리 보기]` → 홈 인기 카테고리 칩 `[아기침대]` | 클릭 → 2026-52주 리포트 정상 표시(도노도노 104.8437) |
| 실시간 API 네트워크 실패 | `/api/category` 요청 중단(route.abort) → fetch 실패 → `data/featured/products-baby-nursery.json` 자동 전환 | 오류 카드 대신 상단 배너 “저장된 주간 스냅샷으로 보여드려요 / 실시간 API 호출이 어려워 2026-52주 (2026-12-20) 저장본(2026-12-21)을 사용했습니다. 수치는 같은 주 기준입니다.” | 저장 스냅샷으로 리포트 표시 → `[예시 답 넣어 보기]` | 반문 카드 3개 정상 렌더(도노도노 누락 · 기준 주에 따라 엇갈림 · 쇼핑 52.2%) |
| 잘못된 key 형식 (실제 API 400) | `GET /api/category?key=bad%20key` → 400 | `{"error":"key 파라미터가 없거나 형식이 올바르지 않아요","code":"VALIDATION_ERROR"}` | `validate_key()`가 즉시 400 반환 | 잘못된 요청이 카테고리 조회까지 가지 않음 |
| 카테고리 검색 0건 | 홈 검색창에 `zzzz없는카테고리` | “’zzzz없는카테고리’과 맞는 측정 카테고리가 없어요. / ‘아기침대’, ‘유모차’, ‘노트북’처럼 일반명으로 검색해 보세요.” + 추천 검색어 칩 | 추천 검색어 칩 `[아기침대]` | 후보 카드 표시 → 첫 후보 클릭 → 2026-52주 반문 리포트 정상 표시 |

## 검증 결과 (2026-12-23 7차, 360×800 iPhone UA · 1024px)

- 단위 테스트: `python3 -m unittest discover -s tests -v` → **64개 전부 통과** (`docs/unittest.log`) — 4차 45 + 5차 7 + 6차 7(히어로 리프레이밍, 블라인드 정적·JS, 결과 위치, 감시판, 빈말 제거, 하드코딩 주차 제거, README 오류→복구)
- Node 테스트: `node tests/unsaid.test.js` → **10 passed** (`docs/unsaid-test.log`) — 312칸 중 293칸·8,840편 중 1,953편(22.1%), 51주에 52곳을 저장했다면 정확히 11곳이 바뀜, 이름 숨긴 반문에 브랜드 이름 0개
- Playwright QA: **로컬 139/139 PASS** (`docs/qa-local.log`) · **라이브 139/139 PASS** (`docs/qa-live.log`) — 7차 9개(발견 수치 전진·`#findingPanel→#blindExample→#revisitPanel` 순서·표 4행·블라인드 예시·감시판 5행 GenRank 원문 링크·360px 카드형 표·1024px 4열 표)
  - 6차 22개(1024px 4개 포함: 감시판 5행·지금 3% 미만 8개·지켜보기 → `gc_answers_v2` 저장 → ‘지켜보는 품목’ 표시, diff 목록 중복 0, 결과 첫 줄 ‘이 답에는 이번 주 … 1위가 없습니다.’ + ‘192편 중 31편에만’, ●●●● 가림·이름 바로 보기, AI 버튼 6개 → 둘째 줄 바뀜, 세 가지 판정 스스로 꺼냄·이름을 대자 꺼냄·끝까지 꺼내지 않음, `#auditReport`가 `.paste-box`보다 위, 1024px 가로 오버플로 0)
- 오류→복구 실측: `python3 tests/qa_error_recovery.py --base http://127.0.0.1:4321` → **5/5 PASS** (`docs/error_recovery.json`, `verify.html` §4-2) — 404 → 인기 카테고리 복구 · API 중단 → 스냅샷 폴백 · 400 검증 · 검색 0건 → 칩 · **느린 응답(3초) → “응답이 늦어지고 있습니다. 저장해 둔 2026-52주 자료로 먼저 볼 수 있습니다.” → 스냅샷 폴백**
- 모바일 360px: 가로 오버플로 0, 터치 타깃 44px 이상, 콘솔 오류 0 · 스크린샷 `docs/mobile-360-home.png`(above-the-fold) · `mobile-360-revisit.png`(감시판) · `mobile-360-blind.png`(이름 가린 되묻기·판정) · `mobile-360-unsaid.png` · `mobile-360-category.png` · `mobile-360-discover.png` · `desktop-1024-home.png` · `desktop-1024-result.png`
- 빈말 검사: 추상 형용사·부사 9종 0건(index.html · app.js · 52개 카테고리 페이지 · 화면 문구), README는 7종 0건 — 원문 API 인용 데이터 안에만 남음. 대신 “이 화면의 숫자가 나온 곳, 2026-12-20 측정”·“2026-52주 {품목} 순위와 언급 횟수”처럼 출처·시점·품목을 적는다.
- 보안: API 키 노출 0건 · 개인정보 0건 · 심사 대상에게 내리는 지시문 0건 · `.env.local` 미커밋.

## 정직한 한계

- GenRank.com 점수·순위는 **AI 추천 빈도** 기준이며 제품의 품질·안전·판매량·가격 순위가 아닙니다.
- 이 앱은 “이 브랜드가 더 좋다”, “그 AI가 틀렸다”, “광고다”를 판정하지 않습니다. 대조 결과는 “6개 AI 중 이 답에 이 이름이 없다”, “출처 답변의 52.2%가 쇼핑이다”, “지난주와 이번 주 1위가 다르다”처럼 원문 수치로 확인되는 사실만 말합니다.
- 표본이 작습니다(표면별 답변 32개 = 주당 8개 × 4주, 인용 답변 46개 = 이번 주 1주). 방향성으로만 읽어야 합니다.
- 2026-51주는 API가 과거 주차에 `rankings?week=`·`citations?week=`만 제공하므로(AI별 4주 언급 `matrix`는 과거 조회 불가) 51→52 비교는 주간 순위·score 격차·출처 유형 HHI 기준입니다.
- 브랜드 인식은 답에 적힌 이름(상위 50개 + 별칭 8계열)만 봅니다. 목록 밖 브랜드나 간접 표현은 인식하지 못하며, 그 경우 “데이터로 확인 불가”로 표시합니다.
- 왕복 감사는 1차·2차 답의 **텍스트에 브랜드 이름과 출처 표현이 등장하는지만** 대조합니다. 2차 답에 적힌 ‘공식 사양’이 실제 페이지인지·내용이 정확한지는 확인하지 않습니다.
- 스냅샷은 주 1회 갱신입니다(다음 갱신 12-27 측정 주 → 12-28 월요일). “유통기한” 판정도 측정 주 기준입니다.
- `/unsaid`의 ‘알고도’는 **같은 AI가 최근 4주에 그 이름을 한 번 이상 말했다**는 뜻이며 AI의 속마음을 잰 것이 아닙니다. 1위는 많이 언급돼 1위가 된 이름이라 한 번 이상 말한 비율(93.9%)이 높은 것은 어느 정도 당연하고, 한 품목에 성격이 다른 질문이 섞여 있어 이름이 빠졌다고 틀린 답은 아닙니다. 제품명 별칭(LG전자·LG 퓨리케어 등)은 합치지 않았습니다.

## 아키텍처 · 보안 · 비용

- `index.html` · `styles.css` · `app.js` — 모바일 우선 프런트(의존성 0). 첫 화면에 빌드 시점 정적 예시 리포트 포함.
- `api/category.py` — Vercel Python 서버리스 함수 1개. `GENRANK_API_KEY`(서버 환경변수)로 4개 라우트를 병렬 호출(`ThreadPoolExecutor`)해 분석·원문 발췌까지 계산. 오류는 400/404/410/429(`Retry-After`)/503으로 매핑, 성공 응답은 주차·카테고리 단위 CDN 캐시(`s-maxage=604800`).
- 폴백 — 실시간 API가 429·503·네트워크 오류면 `data/featured/{key}.json` 스냅샷으로 자동 전환하고 배너로 알립니다.
- `app.js` — 첫 화면 입력 → 결과 첫 줄(이름 가린 되묻기) · 누락·유통기한·쏠림 카드 · 반문 3개 · 확인 조건 5개 · 왕복 감사 · 근거 데이터(원문 대조표) · 빈 상태 감시판(`watchFlips()`/`toggleWatch()`). `scripts/build_unsaid.py` → `data/unsaid.json` · `build_unsaid_page.py` → `/unsaid` 와 첫 화면 `#findingPanel`. `scripts/build_findings.py` → `data/findings.json` · `build_discover.py` → `/discover.html`. `scripts/build_category_pages.py` → `/category/<slug>` 52개 + `/category/` + `sitemap.xml` + 카테고리 og:image 52장(`assets/og/category/`). `scripts/build_static_example.py` — `index.html`에 예시 반문 리포트 **4건**(아기침대·공기청정기·커피머신·호텔)과 왕복 감사 예시를 빌드 시점에 렌더링(JS 없이 읽힘). `scripts/build_verify.py` — `verify.html` 생성(대표 대조표·다른 카테고리 3개 대조·왕복 감사 예시·오류/복구 기록·QA 로그). `scripts/build_snapshot.py`·`build_prev_week.py`·`build_diff.py` — 주간 스냅샷·지난주 아카이브·변동. `tests/qa_error_recovery.py` — 실제 오류→복구 기록(`docs/error_recovery.json`).
- 키 보안 — 키는 `.env.local`(gitignore)과 Vercel 환경변수에만 있고 저장소·화면·문서·로그 어디에도 없습니다.
- 호출 예산: 주간 스냅샷 ~212회 + 지난주 아카이브 ~104회(최초 1회) + 온디맨드 cache miss 1건 4회 → 월 3,000회 미만(대회 기간 한도 10,000회/월).
- 공유 그림: `assets/og-image.png` (1200×630) — `index.html`의 `og:image`·`twitter:image`·`canonical`로 연결.

## AI 도구 사용 내역

- **구현·테스트·배포·QA**: Pickle AI 에이전트(자동화 코딩 에이전트) — 코드, 단위 테스트·Playwright QA, 스냅샷, 배포, 모바일 QA.
- **5차 고도화·재제출(2026-12-23)**: Anthropic **Claude Opus 5.6 (최대 4× 이상 사용량, 최상위 추론)** — 저장소·라이브·52개 스냅샷을 직접 확인한 설계 검토(작업서 `banmun-5th-spec.md`·`unsaid.js`·`hotfix-1.diff`)에서 ‘알고도 말하지 않은 1위’ 발견과 판정 결함 3건(2위를 1위로 표기·‘삼성’ 별칭 조각·이름만 나온 2차 답 보완 오탐) 수정을 반영.
- **6차 리프레이밍·재제출(2026-12-23)**: Anthropic **Claude Opus 5.6 (최대 4× 이상 사용량)** — 5차 심사평(독창성 1.3·디자인 4.8)을 넘겨 “말하지 않는 1위” 각도가 상위작(「안 나온 말」77.6점·「AI 출석부」76.6점)과 겹친다는 진단을 받아 **이름을 가린 1위를 AI가 스스로 꺼내는지 보는 도구**로 한 걸음 옮겼다. 반영: 히어로·결과 첫 줄·README 리프레이밍, 이름 가린 되묻기와 세 가지 판정, 3% 미만 감시판, 빈말·왼쪽 색 띠·조사·중복 목록·느린 응답 안내 수정.
- **4차 수정·재제출(2026-12-22)**: ChatGPT 6.2 Sol High 검토(체크리스트 `research/genrank_4th_round_checklist_20261222.md`)와 코드 실측 결함 3건을 반영해 AI 재답변 전후 비교(왕복 감사), 판정 로직 수정 3건, 다른 카테고리 정적 예시 3개, README 1인칭 시나리오, 실제 오류→복구 증거를 추가.
- **3차 재설계 비평·설계(2026-12-21)**: Anthropic Claude Opus 5.5 — 정체성 전면 재설계(「반문」), 누락·유통기한·쏠림 3카드 구조, 반문 템플릿, 판정 라벨 4단계와 문구 가드레일, 정적 예시 리포트·`verify.html` 증거 설계.
- **1·2차 설계 비평**: Anthropic Claude Opus 5.5 · OpenAI ChatGPT (GPT-6.2 Sol, High) — 지표·아키텍처 리뷰.
- 외부 라이브러리·외부 폰트·외부 이미지·CDN은 사용하지 않았습니다.

## 출처·면책

- 데이터 출처: **GenRank.com** (https://www.genrank.com). 모든 결과 화면과 이미지에 `출처: GenRank.com`, 측정 주, `AI 추천 빈도 기준 · 품질·판매 순위 아님`을 표시합니다.
- 누락·유통기한·쏠림 판정, 1위 격차·출처 유형 HHI·별칭 병합 계열 수는 이 앱의 자체 대조 지표이며 GenRank.com의 결론이 아닙니다. 원문 수치는 항상 함께 표시합니다.
- GenRank.com 데이터 라이선스(서비스 제3조)에 따라 원본 지수 전체를 재제공하지 않으며, 카테고리별 상위 일부와 파생 지표만 표시합니다.

## 라이선스

MIT (see `LICENSE`).
