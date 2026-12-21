# AI 교차검증 영수증 — 내가 받은 AI 답을 6개 AI와 대조하는 영수증

**AI 교차검증 영수증**은 ChatGPT·네이버 등에게 추천을 받았는데 그 답이 6개 AI의 공통된 판단인지 확인하고 싶은, 아기침대·노트북·호텔처럼 큰 지출을 앞둔 소비자를 위한 웹앱입니다.

- 배포 주소: **https://genrank-crosscheck.vercel.app** (로그인 없음 · 모바일 우선 360px)
- 시연 영상: **https://genrank-crosscheck.vercel.app/demo/** · MP4 직접: `/demo/genrank-crosscheck-demo.mp4`
- JS 없이 숫자만 읽는 정적 스냅샷: **https://genrank-crosscheck.vercel.app/demo/snapshot-baby-nursery.html** · `/demo/snapshot-home-air.html`
- 데이터: GenRank.com 공개 API v2 · **2026-52주 (week_start 2026-12-20, 방법론 v7.2)** 스냅샷 + **2026-51주 (week_start 2026-12-13)** 아카이브 수록

<p>
  <img src="docs/mobile-360-home.png" width="270" alt="360px 모바일 첫 화면: AI 답을 붙여넣는 감사 상자와 내 판정 변동 Diff">
  <img src="docs/mobile-360-audit.png" width="270" alt="360px 모바일: 답변 지문·감사 리포트(3축 스탬프·출처 편중 진단·체크리스트)">
  <img src="docs/mobile-360-receipt.png" width="270" alt="360px 모바일: 판정 영수증 카드와 3축 교차 신호">
</p>
<p>
  <img src="docs/mobile-360-verify.png" width="270" alt="360px 모바일: 원문 API 데이터 검증 드로어">
  <img src="docs/mobile-360-diff.png" width="270" alt="360px 모바일: 내 판정 변동 Diff(2026-51 → 2026-52)">
  <img src="docs/mobile-360-week-summary.png" width="270" alt="360px 모바일: 2026-51주 주차 고정 기록">
</p>

## 지금은 이렇게 → 이 앱을 쓰면

고가 제품을 사기 전에 AI에게 물어보면, 어느 AI에 묻느냐에 따라 1위가 달라집니다. 2026-52주 아기침대에서는 GPT-6 Luna가 이케아를, Naver AI Briefing이 IKEA TROFAST를, Claude Haiku 5.5가 보니스마트 원목침대를, Gemini 3.5 Flash-Lite가 꿈비를, Naver AI Tab이 도노도노를 가장 많이 언급했습니다. 그래서 지금은 받은 답 하나를 그대로 믿거나, 결국 다시 검색과 후기로 돌아가 밤을 새우게 됩니다.

이 앱은 **내가 실제로 받은 AI 답**을 붙여넣으면, GenRank.com이 매주 6개 AI 서비스(OpenAI·네이버·Anthropic·Google)에 같은 질문을 던져 모은 공개 API 응답과 대조해

1. **답변 지문** — 그 답이 6개 AI 중 누구의 언급 성향을 닮았는지,
2. **3축 교차 신호** — ① 언급 빈도(V·C) ② 주간 순위 변동·역전(1위 격차, 4주 흐름) ③ 인용 출처 편중(유형 HHI·최다 도메인)이 각각 그 답과 맞는지,
3. **빠진 강자·주간 변동·출처 편중 진단·구매 전 3축 체크리스트·AI에게 되물을 질문 3개**,

를 한 장의 **"교차검증 영수증"**으로 판정합니다. GenRank.com 데이터가 없으면 판정도, 지문도, 영수증도 나오지 않습니다.

- 첫 화면 1문장: **"AI가 준 추천, 6개 AI 중 누구를 닮았을까?"**
- 로그인 없음 · 모바일 우선(360px) · 정적 프런트 + Vercel Python 서버리스 함수 1개 · 외부 라이브러리 0개.
- 모든 결과 화면에 **측정 주(`week_start`)**, **`출처: GenRank.com`(링크)**, **`AI 추천 빈도 기준 · 품질·판매 순위 아님`**, **자체 조합 지표 고지**를 상시 표시합니다.

## 1차 심사(59/80) 감점 요인 → 이번 고도화 대응

| 배점 | 1차 심사평 요지 | 이번 고도화 대응 | 확인할 위치 |
|---|---|---|---|
| 독창성 14/25 | "다른 참가작의 AI 표심·AI 노출 진단과 겹친다. 영수증 형식과 내 답 대조 기능이 있으나 새 쓰임은 약하다" | **첫 화면부터 '내가 받은 AI 답'의 답변 지문·감사 리포트**로 흐름을 바꿨습니다. 받은 답의 브랜드 구성으로 6개 AI 표면별 언급 성향 비중을 계산해 "이 답은 ○○형"을 내고, 합의·흐름·출처 3축 스탬프, 이 답에 없는 강자, 주간 변동, 출처 편중 진단, 구매 전 체크리스트, 되물을 질문 3개를 한 리포트로 묶습니다. 카테고리 검색은 보조 진입로입니다. | 첫 화면 `#auditForm`, 결과 `#sect-audit`, `app.js` `runAudit()/computeFingerprint()`, `demo/snapshot-baby-nursery.html` |
| 데이터 활용 17/20 | "핵심 판정은 언급 빈도 하나에 기대고, 배포 화면에서 결과 수치와 해당 주 API 데이터 일치 여부는 확인되지 않는다" | 판정·감사에 **V/C(언급 빈도) + 1위 격차·4주 모멘텀/역전(순위) + 출처 유형 HHI·최다 유형·최다 도메인·AI별 최다 인용 도메인 분산(인용)**을 결합하고, 배포 화면에서 누르는 **"원문 API 데이터 검증" 드로어**(화면 값 ↔ API 필드 18행 대조 + 원문 JSON 4블록 + SHA-256 앞 8자리 지문)를 넣었습니다. README 아래에 2026-52 실측 대조표를 수록했습니다. | `#verifyBtn` → `#drawer`, `buildVerifyRows()`, `api.category.raw_excerpts()`, 아래 "2026-52 실측 대조표" |
| 완성도 16/20 | "휴대폰 표시·오류 대응·실제 동작의 증거가 부족하다" | 360px 모바일 실기기 뷰 스크린샷·오류/빈 상태 스크린샷을 README에 수록하고, 오류 상태를 누구나 URL로 재현할 수 있게 `?mock=404|429|503|timeout|stale|empty`를 넣었습니다. Playwright 자동 QA 58항목(로컬·라이브)을 리포에 포함(`tests/qa_playwright.py`)하고 결과를 수록했습니다. 시연 영상을 새 기능 중심으로 다시 녹화했습니다. | 아래 "오류·빈 상태", "Playwright 자동 QA 결과", `tests/qa_playwright.py` |
| 문제와 사용자 13/15 | "'다시 열 이유'는 다소 일반적이다" | 관심 카테고리·내가 받은 답을 저장해 두면 **2026-51 → 2026-52 실제 비교**로 1위 뒤집힘·격차 급변·출처 쏠림 변화를 **"내 판정 변동 Diff"**로 먼저 짚어 주는 재방문 루프를 넣었습니다(52개 대표 카테고리 중 1위 역전 11곳, 격차·출처 급변 15곳). `?key=…&w=2026-12-13`으로 2026-51주 주차 고정 기록도 열립니다. | 첫 화면 `#diffPanel`, 결과 `#sect-diff`, `data/diff.json`, `data/archive/2026-12-13/` |

## 사용 흐름 (첫 화면부터)

1. **첫 화면 — 내가 받은 AI 답 붙여넣기** — ChatGPT·네이버 등에게 받은 추천 답을 붙여넣고 `내 답 지문·감사하기`를 누릅니다(또는 예시 답 3개 중 하나로 바로 해 보기). 답 원문은 브라우저 안에서만 처리되고 저장·전송하지 않으며, 서버에는 아무것도 보내지 않습니다. 브랜드 이름(피처드 52개 카테고리 상위 50개 + 622개 카테고리 대표 브랜드, `data/brands.json`)으로 카테고리를 자동 인식합니다.
2. **답변 지문·감사 리포트** (`#sect-audit`)
   - **답변 지문** — 답에 나온 브랜드들의 표면별 최근 4주 언급 횟수 비중(6개 AI 표면 %)으로 "이 답은 ○○형 ○○%"를 계산합니다. (언급 성향 기준이며 실제 작성 AI를 뜻하지 않는다고 화면에 명시)
   - **3축 스탬프** — 그 답의 1순위 브랜드 기준으로 ① 합의(6개 AI 중 몇 곳이 최다 언급 1순위로 지목했는지, 가중 V) ② 흐름(이번 주 순위·지난주 대비·최근 4주 순위·1위 격차) ③ 출처(유형 HHI·최다 유형·최다 도메인).
   - **이 답에 없는 강자** — 이번 주 순위·4주 언급 상위 3위 안에 있지만 답에 없는 이름.
   - **이번 주 판정 변동(51→52)** — 그 카테고리의 1위 뒤집힘·격차·HHI 변화.
   - **출처 편중 진단** — 카테고리 전체 인용 구조(인용 답변 대비 유형 비율·HHI·최다 도메인·AI별 최다 인용 도메인 분산)와, 답에 URL·사이트 이름이 들어 있으면 그 유형을 대조 표시.
   - **구매 전 3축 체크리스트** — 데이터로 자동 판정된 항목(합의·주간 1위·역전·순위·격차·출처 편중·표본)과 직접 확인 항목 2개(가격·배송·반품 / 내 구매 조건)로 구성, 직접 확인 항목은 체크할 수 있습니다.
   - **AI에게 되물을 질문 3개** — 복사 버튼으로 바로 그 AI에게 되물을 수 있습니다.
   - **이 감사 결과 저장** — 저장하면 다음 주 Diff에서 내 답의 1순위 변동을 먼저 짚어 줍니다(원문이 아니라 브랜드 목록·지문·주차만 localStorage에 저장).
3. **판정 영수증** — 등급(`만장일치`/`강한 합의`/`다수파 1위`/`높은 근접도`/`표심 분열`/`의견 대립`/`판정 보류`), 자체 지표 V·C·S·T, **3축 교차 신호 카드 3장**, 경고/참고 배지, `☆ 관심 저장`, `🔎 원문 API 데이터 검증`, 원문 발췌 지문.
4. **6표 패널** — 6개 AI 서비스별 최다 언급 브랜드와 "답변 N개 중 M개 언급", 가중치. 6표의 답변 수(최근 4주 창)와 근거 출처의 답변 수(이번 주 1주)는 분모가 다르다는 점을 화면에 명시합니다.
5. **4주 흐름** — 상위 5개 브랜드의 weekly score·지난주 대비 변동과 4주 스파크라인.
6. **근거 출처 + 출처 편중 지수** — 인용 답변 비율, 유형별 비중 막대(정규화 비중 %, 인용 답변 대비 % 병기), 유형 HHI·다양성, 도메인 Top 5, AI별 최다 인용 도메인, "AI마다 가장 많이 읽은 곳이 달랐어요".
7. **후보 맞대결** — 두 브랜드를 골라 6개 표면별 언급 횟수 비교.
8. **영수증 이미지** — 측정 주·출처·면책·3축·내 답 감사 한 줄이 들어간 공유용 Canvas 카드(저장/Web Share/링크 복사).
9. **내 판정 변동 Diff** — 2026-51 → 2026-52 변동 요약, `☆ 관심 저장`, `2026-51주 기록 보기`.
10. **다시 열 이유** — 다음 갱신 안내, 내가 본 목록, 방문 사이 변경 배너.

## 3축 결합 지표와 경고 배지 (자체 지표 · GenRank.com 점수 아님)

GenRank.com API는 순위(`rank`, `score`), 표면별 언급 횟수(`matrix`: `mentions`/`trials`), 주간 순위 이력(`history`), 인용 출처(`citations`)를 제공합니다. 이 앱은 **원문 수치를 항상 함께 표시**하면서 아래 조합 지표를 추가로 계산합니다. 자체 지표는 GenRank.com의 결론처럼 제시하지 않습니다.

| 지표 | 정의 | 원천 필드 |
|---|---|---|
| **V · 1위 지목률** | 표면별 최다 언급(4주 `matrix`)이 이번 주 종합 1위와 같은 표면의 **가중 비율**. 공동 1위는 1/공동 수 | matrix surfaces weight·rows cells, rankings[0] |
| **C · 근접 합의도** | 표면별 `(종합 1위 언급 수 / 그 표면 최다 언급 수)`의 가중 평균 | matrix |
| **S · 언급 확산도** | 표면 답변의 50% 이상에서 종합 1위가 언급된 표면 수 / 표면 수 (50% 기준은 이 앱이 정한 값) | matrix |
| **T · 4주 수성력** | 비교 가능한 최근 4개 보관 주 중 종합 1위가 1위였던 주 수 / 주 수 | history |
| **1위 격차 `gap_pct`** | `(1위 score − 2위 score) / 1위 score × 100` (같은 카테고리·같은 주 안에서만) | rankings[0], rankings[1] |
| **4주 모멘텀** | 지난주 대비 변동, 최근 4주 순위 시퀀스, 연속 1위 주 수, 4주 내 역전 여부 | history, rankings.previous_rank |
| **답변 지문** | 받은 답에 나온 브랜드들의 표면별 4주 언급 횟수 합의 비중(6개 %). 최댓값 표면을 "○○형", 그 비중을 일치도로 표시 | matrix |
| **출처 유형 HHI** | 9개 출처 유형(`citations.types`)별 응답 비중의 제곱합(0~1). 클수록 한 유형에 쏠림. 다양성 = 100×(1−HHI) | citations types by_model responses |
| **최다 유형 인용 비율** | 가장 큰 구체 유형(`other` 제외)의 응답 ÷ 이번 주 인용 답변 수 | citations types, answers.cited_answers |
| **최다 도메인 점유** | 1위 도메인 응답 ÷ 이번 주 인용 답변 수 | citations domains[0].responses, answers.cited_answers |
| **AI별 최다 인용 도메인 분산** | 표면별 최다 인용 도메인이 서로 다른 표면 수 (응답에 포함된 상위 8개 도메인 기준) | citations domains[].by_model[] |
| **51→52 변동 등급** | **강** = 1위 뒤집힘(새 1위 격차 ≥ 3%) · **중** = 그 외 1위 뒤집힘 또는 |1위 격차 변화| ≥ 9%p · **약** = |출처 유형 HHI 변화| ≥ 0.05 | 51·52 rankings, citations types |

**경고·참고 배지 규칙 (결과 화면의 3축 교차 신호 아래)** — 1위 역전(지난주 2위 이하 → 이번 주 1위) · 박빙(격차 < 5%) / 격차 큼(≥ 25%) · 4주 내 역전 · 출처 편중(HHI ≥ 0.30) / 출처 분산(HHI ≤ 0.19) · AI별 출처 분리(표면 4곳 이상에서 최다 인용 도메인이 다름) · 주간↔4주 불일치(4주 언급 합계 1위 ≠ 주간 1위).

**등급**은 V와 C의 조합입니다.

| 등급 | 조건 |
|---|---|
| 만장일치 | V = 100% (6개 표면 모두 종합 1위를 단독 1순위로 지목) |
| 강한 합의 | V ≥ 85% |
| 다수파 1위 | V ≥ 50% |
| 높은 근접도 | V < 50% 이지만 C ≥ 85% |
| 표심 분열 | C ≥ 50% |
| 의견 대립 | C < 50% |
| 판정 보류 | 순위·매트릭스 데이터가 없을 때 (0점 처리하지 않음) |

- **방법론 7.0은 4.x~6.x와 비교 가능**합니다(API 변경로그 2.9.4). 8.x 이상으로 메이저가 바뀌면 스파크라인을 끊고 T 계산에서 제외합니다.
- 표면별 최다 언급은 API `matrix?limit=50`의 **상위 50개 브랜드** 기준입니다.
- 주간 순위(`week_start`)와 4주 누적 언급(`matrix` 4주 창)은 기간이 다릅니다. 둘의 선두가 다르면 판정 카드에 그 사실을 명시합니다(예: 2026-52 아기침대는 주간 1위 도노도노, 4주 언급 합계 꿈비 35 > 도노도노 31).

## 2026-52 실측 대조표 — 화면 숫자 ↔ GenRank.com API v2 원문

아래는 대표 카테고리 **유아 가구 및 아기침대** (`products-baby-nursery`, 2026-52주, `week_start` 2026-12-20, 방법론 7.2)의 화면 숫자와 원문 응답 필드입니다. 배포 화면의 `🔎 원문 API 데이터 검증` 드로어가 같은 표를 **자동 생성**하며, 원문 JSON 발췌(`raw`)와 SHA-256 앞 8자리 지문(`7110dac7`, `meta.raw_digest_8`)이 함께 들어 있습니다. `data/featured/products-baby-nursery.json`의 `raw` 필드가 원문 발췌입니다.

| 화면에 보이는 값 | API 라우트 | JSON 필드 경로 | 원문 값 | 일치 |
|---|---|---|---|---|
| 측정 주 `2026-52주 · 2026-12-20` | `GET /categories/products-baby-nursery/rankings?language=ko&limit=10` | `week_start` (라벨은 ISO 주차 변환) | `"2026-12-20"` | ✓ |
| 방법론 `v7.2` | 같은 응답 | `methodology_version` | `"7.2"` | ✓ |
| 종합 1위 이름 **도노도노** | 같은 응답 | `rankings[0].name` | `"도노도노"` | ✓ |
| 종합 순위 `1위` | 같은 응답 | `rankings[0].rank` | `1` | ✓ |
| 종합 점수 `104.8437` | 같은 응답 | `rankings[0].score` | `104.8437` | ✓ |
| 지난주 순위 `2위` (▲1) | 같은 응답 | `rankings[0].previous_rank` | `2` | ✓ |
| 1위 격차 `8.2%` | 같은 응답 | 계산: `(104.8437 − 96.2586) / 104.8437 × 100` | `rankings[1]` = 꿈비 `96.2586` | ✓ |
| 6표 · GPT-6 Luna 최다 **이케아 6/32** | `GET /categories/products-baby-nursery/matrix?language=ko&limit=50` | `surfaces[0].name` = GPT-6 Luna, `rows[이케아].cells[0].{mentions,trials}` | `mentions 6`, `trials 32` | ✓ |
| 6표 · Naver AI Briefing 최다 **IKEA TROFAST Storage System 6/32** | 같은 응답 | `rows[IKEA TROFAST Storage System].cells[1]` | `6 / 32` | ✓ |
| 6표 · Claude Haiku 5.5 최다 **보니스마트 원목침대 7/32** | 같은 응답 | `rows[보니스마트 원목침대].cells[2]` | `7 / 32` | ✓ |
| 6표 · Gemini 3.5 Flash-Lite 최다 **꿈비 12/32** | 같은 응답 | `rows[꿈비].cells[3]` | `12 / 32` | ✓ |
| 6표 · Google AI Overviews 최다 **이케아·일룸·한샘 6/32 (공동 3)** | 같은 응답 | `rows[이케아·일룸·한샘].cells[4].mentions` 최댓값 | `6` (공동 3) | ✓ |
| 6표 · Naver AI Tab 최다 **도노도노 7/32** | 같은 응답 | `rows[도노도노].cells[5]` | `7 / 32` | ✓ |
| 표면 가중치 25 / 23 / 19 / 16 / 9 / 8% | 같은 응답 | `surfaces[].weight` | `25, 23, 19, 16, 9, 8` | ✓ |
| 4주 언급 합계 꿈비 35 > 도노도노 31 | 같은 응답 | `rows[꿈비].total.mentions` / `rows[도노도노].total.mentions` | `35` / `31` | ✓ |
| V `8%` · C `70%` · S `0%` · T `25%` | matrix + history | 계산: V=표면 가중 1위 지목률(8%×1), C=가중 근접 평균 0.705, S=50% 이상 언급 표면 0/6, T=최근 4주 중 1위 1/4 | 아래 history 값 | ✓ |
| 최근 4주 순위 `2 → 2 → 2 → 1` | `GET /categories/products-baby-nursery/history?language=ko&weeks=8&top=10` | `points[]`(entity_id `18a3d830-…`, 도노도노) `2026-11-29`=2, `12-06`=2, `12-13`=2, `12-20`=1 | `2, 2, 2, 1` | ✓ |
| 인용 답변 `46 / 48` (표면 질의 48) | `GET /categories/products-baby-nursery/citations?language=ko&limit=8&urls=2` | `answers[].{asked, answers, cited_answers}` 합 | asked 48 · answers 48 · cited 46 | ✓ |
| 최다 인용 도메인 **blog.naver.com 13답변** | 같은 응답 | `domains[0].{domain, responses}` | `"blog.naver.com"`, `13` | ✓ |
| 출처 유형 HHI `0.227` · 쇼핑 `인용 답변의 52.2%` | 같은 응답 | `types[].by_model[].responses` 합(쇼핑 24) ÷ `answers[].cited_answers` 합(46) | 유형 합계: 그 밖 31 · 쇼핑 24 · 포털 17 · 소셜 11 · 언론 7 · 공공 2 · 커뮤니티 1 · 리뷰·중개 1 · 참고 자료 0 → 비중 제곱합 0.227 | ✓ |

**51 → 52 변동 (같은 카테고리)**

| 항목 | 2026-51 (week_start 2026-12-13) | 2026-52 (week_start 2026-12-20) | 변동 |
|---|---|---|---|
| 1위 / score | 꿈비 `102.9247` | 도노도노 `104.8437` | 1위 역전 (**강**) |
| 2위 / score | 도노도노 `102.1763` | 꿈비 `96.2586` | — |
| 1위 격차 | `0.7%` | `8.2%` | +7.5%p |
| 출처 유형 HHI | `0.214` | `0.227` | +0.013 |

다른 예: **공기청정기 및 냉난방 가전**은 2026-51 `Samsung Electronics 134.696` → 2026-52 `LG전자 143.8149`로 1위가 뒤집혔고 1위 격차가 `0.4% → 18.0%`가 됐습니다(강). **커피머신**은 1위 `Breville Barista Express` 유지이지만 격차가 `10.5% → 0.9%`로 좁아졌습니다(중). **치과**는 1위 유지·격차 `27.3% → 16.5%`에 더해 출처 유형 HHI가 `0.235 → 0.312`로 쏠렸습니다(중).

## 내 판정 변동 Diff — 재방문 루프 (2026-51 → 2026-52 실측)

- 홈의 **`내 판정 변동 Diff`** 패널은 저장한 관심 카테고리(★)와 저장한 AI 답을 먼저 보여주고, 이번 주 급변 카테고리를 이어서 보여줍니다. 저장이 없으면 예시 3개(표시 있음)를 보여줍니다.
- 결과 화면의 **`내 판정 변동 Diff`** 섹션은 그 카테고리의 1위 격차·HHI·Top5 진입/이탈을 2026-51 값과 나란히 보여주고, 저장한 답이 있으면 "저장한 답 1순위가 51·52에서 1위였는지"를 문장으로 짚어 줍니다.
- **`2026-51주 기록 보기`** (`?key=…&w=2026-12-13`)는 2026-51주의 주간 순위·인용 출처를 주차 고정으로 보여줍니다. 공유 링크(`?key=…&w=2026-12-20`)는 `data/archive/2026-12-20/`의 그 주차 스냅샷으로 고정됩니다.
- 52개 대표 카테고리 2026-51 → 2026-52: **1위 뒤집힘 11곳**, 변동 등급 **강 7 · 중 13 · 약 2 · 변동 없음 30** (`data/diff.json`).

| 카테고리 | 등급 | 변동 |
|---|---|---|
| 공기청정기 및 냉난방 가전 | 강 | Samsung Electronics → LG전자 (1위 역전 · 격차 0.4% → 18.0%) |
| 정수기 | 강 | 코웨이 아이콘 정수기 3 → 코웨이 (1.3% → 16.6%) |
| 헤어케어 | 강 | 다슈 포맨 오리지널 슈퍼 매트 헤어왁스 → 모로칸오일 트리트먼트 오리지널 (0.0% → 13.7%) |
| 호텔 및 숙박 | 강 | 서울 신라호텔 → 파라다이스시티 (2.9% → 11.8%) |
| 유아 가구 및 아기침대 | 강 | 꿈비 → 도노도노 (0.7% → 8.2%) |
| TV 및 디스플레이 | 중 | 1위 Samsung S95H OLED 유지 · 격차 4.3% → 20.1% |
| 분유 | 중 | 1위 압타밀 유지 · 격차 41.2% → 26.7% |
| 치과 | 중 | 1위 서울대학교치과병원 유지 · 격차 27.3% → 16.5% (HHI 0.235 → 0.312) |
| 커피머신 | 중 | 1위 Breville Barista Express 유지 · 격차 10.5% → 0.9% |
| 스파 및 마사지 | 약 | 1위 반얀트리 클럽 앤 스파 서울 유지 · 출처 유형 HHI 0.267 → 0.332 |

> 2026-51주는 GenRank.com API가 과거 주차에 대해 `rankings?week=`와 `citations?week=`만 제공하고(`matrix` 4주 창은 과거 조회 불가), 그래서 51→52 비교는 주간 순위·score 격차·출처 유형 HHI 기준입니다. **V·C 등급은 2026-52주부터** 계산하며 화면에도 그렇게 적습니다.

## 오류·빈 상태·지연 대응 (누구나 URL로 재현)

시연용 `mock` 파라미터는 화면 상단에 **"시연용 시뮬레이션 (mock=…)"** 배너를 띄웁니다. 파라미터가 없으면 실제 API 응답으로 동작합니다.

| 상황 | 화면 | 재현 URL (배포 주소 뒤에) |
|---|---|---|
| 검색 0건 | "‘…’과 맞는 측정 카테고리가 없어요" + 인기 검색어 칩 | `/?mock=empty` |
| 존재하지 않는 카테고리 404 | "이 카테고리를 찾을 수 없어요" + 인기 카테고리로 이동 | `/?key=no-such-cat-xyz` (실제 API 404) 또는 `/?mock=404&key=no-such-cat-xyz` |
| API 429 (Retry-After) | "지금은 호출이 몰렸어요 · 약 30초 뒤에 다시 시도" + 다시 시도 버튼 | `/?mock=429&key=products-baby-nursery` |
| API 503 → 저장본 폴백 | 노란 배너 "저장된 주간 스냅샷으로 보여드려요" + 영수증 정상 표시 | `/?mock=503&key=products-baby-nursery` |
| API 지연 → 폴백 | 3초 스켈레톤 "불러오는 중…" → 저장본 폴백 배너 | `/?mock=timeout&key=products-baby-nursery` |
| `X-GenRank-Stale` | "GenRank.com 응답이 잠시 지연되어 이전 계산값을 보여드려요 · 기준 시각" | `/?mock=stale&key=products-baby-nursery` |
| matrix 없음 | "AI별 비교 데이터가 아직 없어요" — 판정 보류, 순위·흐름만 표시 | `compute_verdict()` `no_matrix` 경로 (단위 테스트) |
| 410 제외 / 400 잘못된 key | "이 카테고리는 제외되었어요" / key 검증 400 | 서버리스 `resolve_category()` |
| 301 병합 | 서버가 리다이렉트를 따라 최종 응답 사용 | `api/category.py` `genrank_get()` |
| 부분 실패 | "일부 데이터를 불러오지 못했어요 … 나머지 내용은 정상입니다" 배너 | `meta.partial` |
| 데이터 없음과 0표 구분 | 지표를 0으로 채우지 않고 `—` + "데이터 없음" | 결과 화면 |

스크린샷: `docs/state-empty-search.png`, `docs/state-404.png`, `docs/state-429.png`, `docs/state-503-fallback.png`, `docs/state-stale.png`

## 로컬 실행

파이썬 표준 라이브러리만 사용합니다(런타임 의존성 0개). Playwright는 QA 스크립트를 돌릴 때만 필요합니다.

```bash
git clone <repository-url> genrank-crosscheck
cd genrank-crosscheck

# 1) API 키 설정 (저장소에 커밋되지 않음)
cp .env.example .env.local
#   .env.local 에 GENRANK_API_KEY=... 입력 (키 발급: https://www.genrank.com/api-key)

# 2) 로컬 서버: 정적 파일 + /api/category 를 한 번에
python3 scripts/dev_server.py
#   → http://127.0.0.1:4321

# 3) 단위 테스트 (27개)
python3 -m unittest discover -s tests -v

# 4) Playwright 모바일(360px) 자동 QA — 58항목
python3 tests/qa_playwright.py --base http://127.0.0.1:4321 --out tmp/qa_shots
#   (CHROME_PATH 로 Chromium 실행 파일 경로를 바꿀 수 있습니다)

# 5) (선택) 스냅샷·아카이브·변동 Diff·정적 스냅샷 HTML 다시 만들기
python3 scripts/build_snapshot.py          # 이번 주 52개 카테고리 × 4라우트 (~210회, 약 8분)
python3 scripts/build_prev_week.py --week 2026-12-13   # 지난주 rankings?week=·citations?week=
python3 scripts/build_diff.py              # data/diff.json + data/brands.json
python3 scripts/build_static_demo.py       # demo/snapshot-*.html
```

배포(Vercel): 프로젝트에 환경변수 `GENRANK_API_KEY`만 등록하면 됩니다. 키는 서버리스 함수(서버)에서만 사용하며 브라우저로 내려가지 않습니다.

## 저장소 구조

```
index.html · styles.css · app.js   모바일 우선 프런트 (의존성 0)
api/category.py                    Vercel Python 함수 + 판정·3축·원문 발췌 로직 (공용)
scripts/build_snapshot.py          주간 스냅샷 빌더 (API 4라우트 → data/)
scripts/build_prev_week.py         지난주 아카이브 빌더 (rankings?week=, citations?week=)
scripts/build_diff.py              51→52 변동 Diff(data/diff.json) + 브랜드 인덱스(data/brands.json)
scripts/build_static_demo.py       JS 없이 읽는 정적 스냅샷 HTML(demo/snapshot-*.html)
scripts/dev_server.py              로컬 개발 서버 (정적 + /api/category)
tests/test_verdict.py              판정·3축·원문 발췌 단위 테스트 (27개)
tests/qa_playwright.py             360px 모바일 Playwright QA (58항목, 개발용)
data/index.json                    622개 카테고리 검색 인덱스
data/meta.json                     측정 주·방법론·패널·대표 목록·1위 변동
data/diff.json                     2026-51 → 2026-52 판정 변동 Diff (52개)
data/brands.json                   브랜드 이름 → 카테고리 (답변 지문 자동 인식용, 3,705개 이름)
data/featured/{key}.json           대표 52개 카테고리 주간 스냅샷 (API 원문 발췌 raw + raw_digest_8 포함)
data/archive/2026-12-20/{key}.json 이번 주 주차 고정 스냅샷 (공유 링크 재현용)
data/archive/2026-12-13/{key}.json 2026-51주 주간 순위·인용 출처 (주차 고정 기록)
demo/                              시연 영상(MP4·포스터)과 재생 페이지, 정적 스냅샷 HTML 2장
vercel.json · .gitignore · LICENSE
```

## Playwright 자동 QA 결과 (2026-12-21, 360×800 iPhone UA)

스크립트: `tests/qa_playwright.py` — 로컬(dev_server)과 라이브(https://genrank-crosscheck.vercel.app)에 같은 58항목을 실행해 둘 다 58/58 통과했습니다(2026-12-21).

| 구분 | 항목 수 | 로컬 결과 | 라이브 결과 |
|---|---|---|---|
| 홈(감사 상자·예시 3·칩·주차·Diff 패널·360px 오버플로 0) | 11 | 11 PASS | 11 PASS |
| 검색·빈 상태 | 3 | 3 PASS | 3 PASS |
| 영수증·3축·6표·스파크라인·출처·편중 HHI·분모 표기·Canvas | 12 | 12 PASS | 12 PASS |
| 원문 지문(표시값 = python digest = JS canonical SHA-256) | 2 | 2 PASS | 2 PASS |
| 답변 지문·감사 리포트(배지·지문·매칭·빠진 강자·체크리스트 9·질문 3·스탬프 3·저장) | 9 | 9 PASS | 9 PASS |
| 원문 API 검증 드로어(18행 전부 일치·원문 JSON 4블록·지문·열고 닫기) | 5 | 5 PASS | 5 PASS |
| 관심 저장·홈 Diff 반영·2026-51 주차 고정 기록 | 4 | 4 PASS | 4 PASS |
| mock 상태(404·429·503 폴백·timeout 스켈레톤/폴백·stale·empty) | 8 | 8 PASS | 8 PASS |
| 라이브 API 경로(dev server `/api/category` 응답 렌더·지문) | 3 | 3 PASS | 3 PASS |
| 터치 타깃 ≥ 44px · 콘솔 오류 0 | 2 | 2 PASS | 2 PASS |
| **합계** | **58** | **58/58 PASS** | **58/58 PASS** |

- 단위 테스트: `python3 -m unittest discover -s tests -v` → **27개 전부 통과** (아기침대·OTT 실측 고정, V/C/S/T, 동률 1/n, 방법론 7.x 브리지, 1위 격차, 4주 모멘텀·역전, 출처 HHI·다이버시티, 원문 발췌 raw).
- 라이브 QA 원본 로그: `docs/qa-live.log` / 로컬 로그: `docs/qa-local.log`.

## 시연 영상 (66초 · 390×844 → 780×1688 MP4 · 30fps)

- 재생 페이지: **https://genrank-crosscheck.vercel.app/demo/** · MP4: `/demo/genrank-crosscheck-demo.mp4` (9.3MB, 65.8초, H.264 780×1688 30fps)
- 배포된 사이트를 Playwright로 실제 조작해 녹화했고, 상단 캡션으로 각 장면을 표시합니다(소리 없음).

| # | 장면 | 실제 조작 | 캡션 요지 |
|---|---|---|---|
| 1 | 첫 화면 | 홈 진입 | "AI가 준 추천, 6개 AI 중 누구를 닮았을까?" |
| 2 | 예시 답으로 감사 | '아기침대 예시 답' 칩 클릭 → 자동 카테고리 인식 | 내가 받은 AI 답을 붙여넣으면 답변 지문·감사 리포트 |
| 3 | 답변 지문 | 감사 리포트로 스크롤 | 답변 지문 ○○형 ○% · 3축 스탬프 |
| 4 | 빠진 강자·변동·출처 편중 | 스크롤 | 이 답에 없는 강자 · 51→52 변동 · 출처 편중 진단 |
| 5 | 체크리스트·되물을 질문 | 스크롤, 질문 복사 클릭 | 구매 전 3축 체크리스트 · 되물을 질문 3개 |
| 6 | 판정 영수증·3축 | 영수증으로 스크롤 | 판정·V/C/S/T·3축 교차 신호 |
| 7 | 6표·4주 흐름·출처 | 섹션 이동 | 6개 AI 표심·4주 흐름·출처 편중 지수 |
| 8 | 원문 API 데이터 검증 | `🔎 원문 API 데이터 검증` 클릭 → 드로어 스크롤 | 화면 숫자 ↔ 원문 필드 대조 + 원문 JSON + 지문 |
| 9 | 내 판정 변동 Diff | Diff 섹션·2026-51 기록 | 관심 저장 → 이번 주 변동 Diff |
| 10 | 오류·빈 상태 | `?mock=empty` 검색 0건, `?key=no-such-cat-xyz` 404, `?mock=503` 폴백 | 빈 상태·404·503 폴백 배너 |
| 11 | 영수증 이미지 | 공유 카드로 스크롤, 이미지 저장 클릭 | 측정 주·출처·면책·지문이 이미지에 함께 |
| 12 | 마무리 | 홈 상단 | 출처: GenRank.com · 2026-52주 · AI 추천 빈도 기준 · 품질·판매 순위 아님 |

## 데이터·API 사용

GenRank.com 공개 API v2만 사용합니다(스크래핑 없음, 모든 라우트 GET).

| 라우트 | 쓰는 필드 | 화면 |
|---|---|---|
| `GET /categories?language=ko&limit=1000` | `key, name_ko, name_en, level, parent_key, questions, regional_questions, brands, leaders` | 검색 인덱스·후보 카드·인기 칩 (주 1회 스냅샷) |
| `GET /categories/{key}/rankings?language=ko&limit=10` (과거: `&week=2026-12-13`) | `week_start, previous_week, methodology_version, total, rankings[].{name,rank,score,previous_rank}` | 종합 1위·변동·측정 주·1위 격차·51→52 Diff |
| `GET /categories/{key}/matrix?language=ko&limit=50` | `window, surfaces[].{model_id,name,weight,role}, rows[].{name,rank,total,cells[].{trials,mentions}}` | 6표 패널, V·C·S, 답변 지문, 후보 맞대결, 원문 발췌 |
| `GET /categories/{key}/history?language=ko&weeks=8&top=10` | `weeks[].{week_start,methodology_version}, entities[], points[].{week_start,entity_id,rank}` | 4주 스파크라인, T, 4주 모멘텀·역전 |
| `GET /categories/{key}/citations?language=ko&limit=8&urls=2` (과거: `&week=2026-12-13`) | `week_start, answers[], types[].by_model[], domains[].{domain,type,responses,models,by_model[],urls[]}` | 근거 출처, 출처 편중 HHI·최다 유형·최다 도메인·AI별 분산, 51→52 Diff |
| `GET /models?language=ko` · `/methodology?language=ko` · `/runs?language=ko&weeks=4` | 패널 가중치·방법론 버전·run 상태 | 메타(스냅샷) |

**아키텍처**

- `api/category.py` — Vercel Python 함수. `GENRANK_API_KEY`(서버 환경변수)로 4개 라우트를 병렬 호출(`ThreadPoolExecutor`)해 판정·3축·원문 발췌까지 계산한 JSON을 돌려줍니다. 성공 응답은 `Cache-Control: public, s-maxage=604800, stale-while-revalidate=86400`로 CDN에 카테고리·주차 단위로 캐시되고(요청 URL에 `w=<week_start>` 포함), `X-GenRank-Stale`·부분 실패 응답은 짧은 TTL(900초)로만 캐시합니다. 오류는 400/404/410/429(`Retry-After` 동봉)/503으로 매핑합니다.
- **폴백** — 실시간 API가 429·503·네트워크 오류면 프런트가 `data/featured/{key}.json` 스냅샷으로 자동 전환하고 배너로 알려 줍니다. 404/410은 빈 상태 UI.
- **주간 스냅샷** — `scripts/build_snapshot.py`가 `/categories` 전수 + 대표 52개 카테고리 4라우트 + `/models`·`/methodology`·`/runs`를 호출해 `data/`를 갱신합니다(약 210회 호출, 일 한도 1,000회·월 10,000회 안). 월요일 오전에 새 측정 주를 확인한 뒤 실행하고 커밋합니다.
- **지난주 아카이브·변동 Diff** — `scripts/build_prev_week.py --week 2026-12-13`이 지난주 `rankings?week=`·`citations?week=`를 받아 `data/archive/2026-12-13/`에 저장하고, `scripts/build_diff.py`가 52개 카테고리의 1위 뒤집힘·1위 격차 변화·출처 유형 HHI 변화를 `data/diff.json`으로 계산합니다.
- **재현 가능한 영수증** — 공유 링크는 `?key=<key>&w=<week_start>`를 담습니다. 지난 주차 링크로 열면 `data/archive/{week}/{key}.json`의 그 주차 기록을 그대로 보여주고, 최신 판정으로 가는 버튼을 제공합니다.
- **원문 검증** — `payload.raw`에 화면에 쓴 필드만 발췌(raw rankings top 3 · matrix surfaces + 상위 3행 + 표면별 1위 행 · history 종합 1위 points · citations answers/types/top 2 domains)를 담고, `meta.raw_digest_8`에 정렬 JSON의 SHA-256 앞 8자리를 기록합니다. 드로어는 브라우저에서 같은 해시를 다시 계산해 표시하며, 같은 값이 `data/featured/{key}.json`의 `raw`에 있습니다.
- **키 보안** — 키는 `.env.local`(gitignore)과 Vercel 환경변수에만 있습니다. 저장소·화면·로그·문서 어디에도 없습니다.

**호출 예산**: 주간 스냅샷 ~212회/주 · 지난주 아카이브 ~104회/주(최초 1회) · 온디맨드 cache miss 1건 = 4회 · `/runs` 확인은 주 1~2회 → 월 3,000회 미만(대회 기간 개발 트랙 키 한도 10,000회/월).

## AI 도구 사용 내역

- **구현·테스트·배포·QA**: Pickle AI 에이전트(자동화 코딩 에이전트) — 코드 작성, 단위 테스트·Playwright QA 작성·실행, 스냅샷 빌드, Vercel 배포, 모바일 QA.
- **설계 비평·지표·카피 검토(2026-12-21 고도화)**: Anthropic Claude Opus 5.5 — 1차 심사 감점 분석, "내가 받은 답의 답변 지문" 개념, 3축 결합(언급 빈도·순위 모멘텀·출처 HHI)과 분모 구분(6표 4주 창 32 vs 인용 1주 48), 오류 상태 재현 파라미터(`?mock=`), JS 없이 읽는 정적 스냅샷 HTML 제안을 검토·반영.
- **1차 제작 설계 비평**: Anthropic Claude Opus 5.5 · OpenAI ChatGPT (GPT-6.2 Sol, High) — 판정식(V/C/S/T)·아키텍처 리뷰 (1차 제출분).
- 외부 라이브러리·외부 폰트·외부 이미지·CDN은 사용하지 않았습니다. 모든 화면과 영수증 이미지는 브라우저에서 직접 HTML/CSS/Canvas로 그립니다.

## 출처·면책

- 데이터 출처: **GenRank.com** (https://www.genrank.com). 각 결과 화면과 영수증 이미지에 `출처: GenRank.com`과 측정 주를 표시합니다.
- GenRank.com의 점수·순위는 **AI 추천 빈도** 기준이며 제품의 품질·판매 순위가 아닙니다. 이 앱은 특정 브랜드를 평가·비방하지 않습니다.
- V·C·S·T·답변 지문·1위 격차·출처 유형 HHI·51→52 변동 등급은 **이 앱의 자체 조합 지표**이며 GenRank.com의 결론이 아닙니다. 원문 수치(rank·score·mentions/trials·인용 수)는 항상 함께 표시합니다.
- 답변 지문은 "받은 답이 어느 AI의 언급 성향과 가장 비슷한가"를 보는 것이며, 그 답을 실제로 작성한 AI를 판별하거나 답의 사실 여부를 판정하지 않습니다.
- 표본이 작습니다(표면별 답변 7~32개). 질문 단위 수치는 방향성으로만 읽어야 합니다.
- GenRank.com 데이터 라이선스(서비스 제3조)에 따라 원본 지수 전체를 재제공하지 않으며, 이 앱은 카테고리별 상위 일부와 파생 지표만 화면에 표시합니다.

## 라이선스

MIT (see `LICENSE`).
