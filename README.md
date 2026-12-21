# 반문(反問) — AI 추천 답변 이의제기 리포트

**받은 AI 추천 답을 붙여넣으면, 이번 주 GenRank.com 실측 데이터로 그 답에서 빠진 것(누락)·묵은 것(유통기한)·쏠린 것(쏠림)을 짚고, 그 AI 채팅창에 그대로 붙여넣을 반문 3개와 사기 전 확인 조건을 만들어 주는 웹앱**입니다.

- 배포 주소: **https://genrank-crosscheck.vercel.app** (로그인 없음 · 모바일 우선 360px · 외부 라이브러리 0)
- **JS 없이 읽는 정적 검증 페이지**: **https://genrank-crosscheck.vercel.app/verify.html** — API 원문 JSON 발췌 ↔ 화면 계산치 26/26 대조표, SHA-256 해시 `7110dac7`, 51→52 변동 전수 목록, 오류 화면 재현, 테스트·QA 로그 원문
- 시연 영상: **https://genrank-crosscheck.vercel.app/demo/** · MP4 `/demo/genrank-crosscheck-demo.mp4`
- 정적 예시 리포트(JS 없음): 첫 화면의 “예시 반문 리포트” 섹션 = `index.html`에 빌드 시점에 미리 렌더링된 사본
- 데이터: GenRank.com 공개 API v2 · **2026-52주 (week_start 2026-12-20, 방법론 v7.2)** 스냅샷 + **2026-51주 (2026-12-13)** 아카이브

## 누구의, 어떤 문제인가

아기침대·노트북·호텔처럼 큰 지출을 앞두고 ChatGPT·네이버 등에게 추천을 받은 소비자는 그 답을 그대로 믿기 어렵습니다. 2026-52주 아기침대에서 6개 AI(OpenAI·네이버·Anthropic·Google)의 최다 언급은 각각 이케아 / IKEA TROFAST Storage System / 보니스마트 원목침대 / 꿈비 / 이케아·일룸·한샘 / 도노도노로 모두 달랐고, 인용 답변 46개 중 24개(52.2%)는 쇼핑 출처에 몰렸으며, 1위는 지난주 꿈비에서 이번 주 도노도노로 뒤집혔습니다. 기존 앱들은 “AI끼리 비교”에서 멈추지만, 소비자에게 필요한 것은 **내가 이미 받은 그 답을 한 번 되묻는 일**입니다.

이 앱은 받은 답을 브라우저 안에서만 처리해(원문 저장·전송 없음) 브랜드 이름을 인식하고, 세 장의 **반문 카드**와 **반문 3개**, **사기 전 확인 조건 5개**를 만듭니다. GenRank.com 데이터가 없으면 반문도, 확인 조건도 나오지 않습니다.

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

## 검증 결과 (2026-12-21, 360×800 iPhone UA)

- 단위 테스트: `python3 -m unittest discover -s tests -v` → **32개 전부 통과** (`docs/unittest.log`) — 판정 로직 27개 + 3차 추가 5개(별칭 병합 이케아/IKEA TROFAST, 예시 분석이 스냅샷 수치와 일치, `index.html` 정적 예시가 같은 스냅샷에서 생성됨, `verify.html` 대조표 26/26·해시, 옛 정체성 어휘·키 0건)
- Playwright 360px QA: **로컬 64/64 PASS** (`docs/qa-local.log`) · **라이브 64/64 PASS** (`docs/qa-live.log`)
  - 홈 18(헤드라인·예시 3·정적 예시 리포트·수치 일치·어휘 0·오버플로 0) · 검색·빈 상태 3 · 결과·근거 데이터 8(접힌 details 5·대조표 18+행 전부 일치·해시) · 반문 리포트 14(카드 3·반문 3+한번에·조건 5·저장) · 주차 고정 2 · mock/실제 오류 9(404/400 실측 포함) · 라이브 API 4 · verify.html 2 · 터치 타깃 ≥44px 1 · 콘솔 오류 0 1 · 데스크톱 캡처
- 모바일 360px: 가로 오버플로 0, 터치 타깃 44px 이상, 콘솔 오류 0.
- 보안: API 키 노출 0건 · 개인정보 0건 · 심사 대상에게 내리는 지시문 0건 · `.env.local` 미커밋.

## 정직한 한계

- GenRank.com 점수·순위는 **AI 추천 빈도** 기준이며 제품의 품질·안전·판매량·가격 순위가 아닙니다.
- 이 앱은 “이 브랜드가 더 좋다”, “그 AI가 틀렸다”, “광고다”를 판정하지 않습니다. 대조 결과는 “6개 AI 중 이 답에 이 이름이 없다”, “출처 답변의 52.2%가 쇼핑이다”, “지난주와 이번 주 1위가 다르다”처럼 원문 수치로 확인되는 사실만 말합니다.
- 표본이 작습니다(표면별 답변 32개 = 주당 8개 × 4주, 인용 답변 46개 = 이번 주 1주). 방향성으로만 읽어야 합니다.
- 2026-51주는 API가 과거 주차에 `rankings?week=`·`citations?week=`만 제공하므로(AI별 4주 언급 `matrix`는 과거 조회 불가) 51→52 비교는 주간 순위·score 격차·출처 유형 HHI 기준입니다.
- 브랜드 인식은 답에 적힌 이름(상위 50개 + 별칭 8계열)만 봅니다. 목록 밖 브랜드나 간접 표현은 인식하지 못하며, 그 경우 “데이터로 확인 불가”로 표시합니다.
- 스냅샷은 주 1회 갱신입니다(다음 갱신 12-27 측정 주 → 12-28 월요일). “유통기한” 판정도 측정 주 기준입니다.

## 아키텍처 · 보안 · 비용

- `index.html` · `styles.css` · `app.js` — 모바일 우선 프런트(의존성 0). 첫 화면에 빌드 시점 정적 예시 리포트 포함.
- `api/category.py` — Vercel Python 서버리스 함수 1개. `GENRANK_API_KEY`(서버 환경변수)로 4개 라우트를 병렬 호출(`ThreadPoolExecutor`)해 분석·원문 발췌까지 계산. 오류는 400/404/410/429(`Retry-After`)/503으로 매핑, 성공 응답은 주차·카테고리 단위 CDN 캐시(`s-maxage=604800`).
- 폴백 — 실시간 API가 429·503·네트워크 오류면 `data/featured/{key}.json` 스냅샷으로 자동 전환하고 배너로 알립니다.
- `scripts/build_static_example.py` — `index.html`에 예시 반문 리포트를 빌드 시점에 렌더링(JS 없이 읽힘). `scripts/build_verify.py` — `verify.html` 생성. `scripts/build_snapshot.py`·`build_prev_week.py`·`build_diff.py` — 주간 스냅샷·지난주 아카이브·변동.
- 키 보안 — 키는 `.env.local`(gitignore)과 Vercel 환경변수에만 있고 저장소·화면·문서·로그 어디에도 없습니다.
- 호출 예산: 주간 스냅샷 ~212회 + 지난주 아카이브 ~104회(최초 1회) + 온디맨드 cache miss 1건 4회 → 월 3,000회 미만(대회 기간 한도 10,000회/월).
- 로컬 실행:
  ```bash
  cp .env.example .env.local   # GENRANK_API_KEY 입력 (저장소에 커밋되지 않음)
  python3 scripts/dev_server.py            # http://127.0.0.1:4321
  python3 -m unittest discover -s tests -v
  python3 tests/qa_playwright.py --base http://127.0.0.1:4321 --out tmp/qa_shots
  python3 scripts/build_static_example.py && python3 scripts/build_verify.py
  ```

## AI 도구 사용 내역

- **구현·테스트·배포·QA**: Pickle AI 에이전트(자동화 코딩 에이전트) — 코드, 단위 테스트·Playwright QA, 스냅샷, 배포, 모바일 QA.
- **3차 재설계 비평·설계(2026-12-21)**: Anthropic Claude Opus 5.5 — 정체성 전면 재설계(「반문」), 누락·유통기한·쏠림 3카드 구조, 반문 템플릿, 판정 라벨 4단계와 문구 가드레일, 정적 예시 리포트·`verify.html` 증거 설계.
- **1·2차 설계 비평**: Anthropic Claude Opus 5.5 · OpenAI ChatGPT (GPT-6.2 Sol, High) — 지표·아키텍처 리뷰.
- 외부 라이브러리·외부 폰트·외부 이미지·CDN은 사용하지 않았습니다.

## 출처·면책

- 데이터 출처: **GenRank.com** (https://www.genrank.com). 모든 결과 화면과 이미지에 `출처: GenRank.com`, 측정 주, `AI 추천 빈도 기준 · 품질·판매 순위 아님`을 표시합니다.
- 누락·유통기한·쏠림 판정, 1위 격차·출처 유형 HHI·별칭 병합 계열 수는 이 앱의 자체 대조 지표이며 GenRank.com의 결론이 아닙니다. 원문 수치는 항상 함께 표시합니다.
- GenRank.com 데이터 라이선스(서비스 제3조)에 따라 원본 지수 전체를 재제공하지 않으며, 카테고리별 상위 일부와 파생 지표만 표시합니다.

## 라이선스

MIT (see `LICENSE`).
