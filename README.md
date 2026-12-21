# AI 교차검증 영수증

**AI 교차검증 영수증**은 아기침대·유모차처럼 큰 지출을 앞두고, AI에게 추천을 물어봤는데 6곳이 서로 다른 답을 내 결정을 못 한 소비자를 위한 웹앱입니다.

- 배포 주소: **https://genrank-crosscheck.vercel.app** (로그인 없음 · 모바일 우선)
- 시연 영상(42초, 소리 없음): **https://genrank-crosscheck.vercel.app/demo/** · MP4 직접: `/demo/genrank-crosscheck-demo.mp4`
- 데이터: GenRank.com 공개 API v2 · **2026-52주 (week_start 2026-12-20, 방법론 v7.2)** 스냅샷 수록

<p>
  <img src="docs/screenshot-home.png" width="270" alt="첫 화면: 검색과 인기 카테고리, 이번 주 1위가 바뀐 카테고리">
  <img src="docs/screenshot-receipt.png" width="270" alt="결과 화면: 판정 영수증 카드와 측정 주·출처 표기">
</p>

## 지금은 이렇게 → 이 앱을 쓰면

고가 제품을 사기 전에 AI에게 물어보면, 어느 AI에 묻느냐에 따라 1위가 달라집니다. 2026-52주 아기침대(유아 가구 및 아기침대)에서 GPT-6 Luna는 이케아를, Gemini 3.5 Flash-Lite는 꿈비를, Claude Haiku 5.5는 보니스마트 원목침대를, Naver AI Tab은 도노도노를 가장 많이 언급했습니다. 그래서 지금은 결국 다시 검색과 후기로 돌아가 밤을 새우게 됩니다.

이 앱은 GenRank.com이 매주 6개 AI 서비스(OpenAI·네이버·Anthropic·Google)에 같은 질문을 던져 모은 공개 API 응답만으로 **① 6개 AI가 각각 누구를 1순위로 꼽았는지(6표 패널) ② 종합 1위가 최근 4주 동안 지켜졌는지(4주 흐름) ③ 그 순위가 어떤 출처(사이트) 위에 서 있는지(근거 출처 ④ 두 후보를 표면별로 맞대어 보는 후보 맞대결)**를 한 장의 "영수증"으로 판정합니다. GenRank.com 데이터가 없으면 판정도, 영수증도 나오지 않습니다.

- 첫 화면 1문장: **"큰돈 쓰기 전, 여섯 AI의 답을 영수증 한 장으로."**
- 로그인 없음 · 모바일 우선(360px) · 정적 프런트 + Vercel Python 서버리스 함수 1개.
- 모든 결과 화면에 **측정 주(`week_start`)**, **`출처: GenRank.com`(링크)**, **`AI 추천 빈도 기준 · 품질·판매 순위 아님`**, **자체 조합 지표 고지**를 상시 표시합니다.

## 사용 흐름

1. **검색** — 622개 카테고리 인덱스를 브라우저에서 즉시 자동완성(API 호출 0회). 인기 카테고리 칩 제공.
2. **후보 선택** — 카테고리 이름·질문 수·브랜드 수·상위 3개 브랜드를 보고 하나를 고릅니다.
3. **판정 카드** — `만장일치` / `강한 합의` / `다수파 1위` / `높은 근접도` / `표심 분열` / `의견 대립` / `판정 보류` 중 하나와 한 줄 판정, 이번 주 종합 1위, 지난주 대비 변동.
4. **6표 패널** — 6개 AI 서비스별 최다 언급 브랜드와 "답변 N개 중 M개 언급", 가중치, 종합 1위를 지목했는지 여부.
5. **4주 흐름** — 이번 주 상위 5개 브랜드의 지난주 대비 변동(▲▼)과 최근 4주 순위 스파크라인.
6. **근거 출처** — 답변 중 출처를 인용한 비율, 가장 많이 인용된 도메인 Top 5와 유형, AI별 최다 인용 도메인.
7. **후보 맞대결** — 두 브랜드를 골라 6개 AI 표면별 언급 횟수를 맞대어 비교.
8. **내가 받은 답 대조** — 다른 AI에게 받은 답을 붙여넣으면 상위 브랜드와 6개 AI의 표를 브라우저 안에서 대조.
9. **영수증 이미지** — 측정 주·출처·면책이 함께 들어간 공유용 카드(Canvas)를 이미지 저장·Web Share·링크 복사.
10. **다시 열 이유** — "이번 주 측정/다음 갱신" 안내, 내가 본 목록(localStorage), 지난 방문 이후 1위·판정이 바뀌었으면 변경 배너.

## 로컬 실행

파이썬 표준 라이브러리만 사용합니다(Node 의존성 0개).

```bash
git clone <repository-url> genrank-crosscheck
cd genrank-crosscheck

# 1) API 키 설정 (저장소에 커밋되지 않음)
cp .env.example .env.local
#   .env.local 에 GENRANK_API_KEY=... 입력 (키 발급: https://www.genrank.com/api-key)

# 2) 로컬 서버: 정적 파일 + /api/category 를 한 번에
python3 scripts/dev_server.py
#   → http://127.0.0.1:4321

# 3) 단위 테스트
python3 -m unittest discover -s tests -v

# 4) (선택) 주간 스냅샷 다시 만들기 — 52개 카테고리 × 4회 호출, 약 8분
python3 scripts/build_snapshot.py
```

배포(Vercel): 프로젝트에 환경변수 `GENRANK_API_KEY`만 등록하면 됩니다. 키는 서버리스 함수(서버)에서만 사용하며 브라우저로 내려가지 않습니다.

## 저장소 구조

```
index.html · styles.css · app.js   모바일 우선 프런트 (의존성 0)
api/category.py                    Vercel Python 함수 + 판정 로직 (공용)
scripts/build_snapshot.py          주간 스냅샷 빌더 (API 4라우트 → data/)
scripts/dev_server.py              로컬 개발 서버 (정적 + /api/category)
tests/test_verdict.py              판정 로직 단위 테스트 (21개)
data/index.json                    622개 카테고리 검색 인덱스
data/meta.json                     측정 주·방법론·패널·대표 목록·1위 변동
data/featured/{key}.json           대표 52개 카테고리 주간 스냅샷 (API와 동일 스키마)
data/archive/{week}/{key}.json     공유 시점 재현용 주차 고정 스냅샷
demo/                              42초 시연 영상(MP4·포스터)과 재생 페이지
vercel.json · .gitignore · LICENSE
```

## 판정 지표 (이 앱의 자체 조합 지표 — GenRank.com 점수가 아님)

GenRank.com API는 순위(`rank`, `score`), 표면별 언급 횟수(`matrix`: `mentions`/`trials`), 주간 순위 이력(`history`), 인용 출처(`citations`)를 제공합니다. 이 앱은 그 원문 수치를 그대로 보여 주면서, 아래 조합 지표를 추가로 계산해 등급을 냅니다. **원 수치는 항상 함께 표시**하며, 자체 지표는 GenRank.com의 결론처럼 제시하지 않습니다.

| 지표 | 정의 |
|---|---|
| **V · 1위 지목률** | 최근 4주 표면별 최다 언급이 이번 주 종합 1위와 같은 표면의 **가중 비율**. 공동 1위는 1/공동 수로 나눔. 가중치 없는 표면 수(`top_surface_count/6`)도 함께 표기. |
| **C · 근접 합의도** | 표면별 `(종합 1위 언급 수 / 그 표면 최다 언급 수)`의 가중 평균. 100%면 모든 표면에서 최다 언급. |
| **S · 언급 확산도** | 표면 답변의 50% 이상에서 종합 1위가 언급된 표면 수 / 표면 수. (50% 기준은 이 앱이 정한 값) |
| **T · 4주 수성력** | 비교 가능한 최근 4개 보관 주 중 종합 1위가 1위였던 주 수 / 주 수. |

등급은 V와 C의 조합으로 정합니다.

| 등급 | 조건 |
|---|---|
| 만장일치 | V = 100% (6개 표면 모두 종합 1위를 단독 1순위로 지목) |
| 강한 합의 | V ≥ 85% |
| 다수파 1위 | V ≥ 50% |
| 높은 근접도 | V < 50% 이지만 C ≥ 85% (1순위 지목은 갈렸어도 모든 표면에서 최다 언급과 거의 같은 빈도) |
| 표심 분열 | C ≥ 50% |
| 의견 대립 | C < 50% |
| 판정 보류 | 순위·매트릭스 데이터가 없을 때 (0점 처리하지 않음) |

- **방법론 7.0은 4.x~6.x와 비교 가능**합니다(API 변경로그 2.9.4). 8.x 이상으로 메이저가 바뀌면 스파크라인을 끊고 T 계산에서 제외합니다.
- 표면별 최다 언급은 API `matrix?limit=50`의 **상위 50개 브랜드** 기준입니다. 50위 밖 브랜드는 계산에 포함되지 않습니다.
- 주간 순위(`week_start`)와 4주 누적 언급(`matrix` 4주 창)은 기간이 다릅니다. 둘의 선두가 다르면 판정 카드에 그 사실을 명시합니다(예: 2026-52 아기침대는 주간 1위 도노도노, 4주 언급 합계는 꿈비 35 > 도노도노 31).

## 데이터·API 사용

GenRank.com 공개 API v2만 사용합니다(스크래핑 없음, 모든 라우트 GET).

| 라우트 | 쓰는 필드 | 화면 |
|---|---|---|
| `GET /categories?language=ko&limit=1000` | `key, name_ko, name_en, level, parent_key, questions, regional_questions, brands, leaders` | 검색 인덱스·후보 카드·인기 칩 (주 1회 스냅샷) |
| `GET /categories/{key}/rankings?language=ko&limit=10` | `week_start, previous_week, methodology_version, total, rankings[].{name,rank,score,previous_rank}` | 종합 1위·변동·측정 주 |
| `GET /categories/{key}/matrix?language=ko&limit=50` | `window, surfaces[].{model_id,name,weight,role}, rows[].cells[].{trials,mentions}` | 6표 패널, V·C·S |
| `GET /categories/{key}/history?language=ko&weeks=8&top=10` | `weeks[].{week_start,methodology_version}, entities[], points[].{week_start,entity_id,rank}` | 4주 스파크라인, T |
| `GET /categories/{key}/citations?language=ko&limit=8&urls=2` | `week_start, answers[]`, `types[].by_model[]`, `domains[].{domain,type,responses,models,by_model[]}` | 근거 출처 패널 |
| `GET /models?language=ko` · `/methodology?language=ko` · `/runs?language=ko&weeks=4` | 패널 가중치·방법론 버전·run 상태 | 메타(스냅샷) |

**아키텍처**

- `api/category.py` — Vercel Python 함수. `GENRANK_API_KEY`(서버 환경변수)로 4개 라우트를 병렬 호출(`ThreadPoolExecutor`)해 판정까지 계산한 JSON을 돌려줍니다. 성공 응답은 `Cache-Control: public, s-maxage=604800, stale-while-revalidate=86400`로 CDN에 카테고리·주차 단위로 캐시되고(요청 URL에 `w=<week_start>` 포함), `X-GenRank-Stale`·부분 실패 응답은 짧은 TTL(900초)로만 캐시합니다. 오류는 400/404/410/429(`Retry-After` 동봉)/503으로 매핑합니다.
- **폴백** — 실시간 API가 429·503·네트워크 오류면 프런트가 `data/featured/{key}.json` 스냅샷으로 자동 전환하고 배너로 알려 줍니다. 404/410은 빈 상태 UI.
- **주간 스냅샷** — `scripts/build_snapshot.py`가 `/categories` 전수 + 대표 52개 카테고리 4라우트 + `/models`·`/methodology`·`/runs`를 호출해 `data/`를 갱신합니다(약 210회 호출, 일 한도 1,000회·월 10,000회 안). 월요일 오전에 새 측정 주를 확인한 뒤 실행하고 커밋합니다.
- **재현 가능한 영수증** — 공유 링크는 `?key=<key>&w=<week_start>`를 담습니다. 지난 주차 링크로 열면 `data/archive/{week}/{key}.json`의 그 주차 스냅샷을 그대로 보여주고, 최신 판정으로 가는 버튼을 제공합니다.
- **키 보안** — 키는 `.env.local`(gitignore)과 Vercel 환경변수에만 있습니다. 저장소·화면·로그·문서 어디에도 없습니다.

**호출 예산**: 주간 스냅샷 ~210회/주 · 온디맨드 cache miss 1건 = 4회 · `/runs` 확인은 주 1~2회 → 월 3,000회 미만(대회 기간 개발 트랙 키 한도 10,000회/월).

## 오류·빈 상태 처리

| 상황 | 화면 |
|---|---|
| 검색 0건 | "이 이름의 카테고리는 아직 없어요" + 인기 검색어 칩 |
| 로딩 | 스켈레톤 카드 + "GenRank.com에서 불러오는 중…" |
| matrix 없음 | "AI별 비교 데이터가 아직 없어요" — 판정 보류, 순위·흐름만 표시 |
| 429 | 재시도 안내(Retry-After 초 표시) + 다시 시도 버튼, 대표 카테고리는 스냅샷 보기 |
| 503 / 네트워크 오류 | 저장된 주간 스냅샷 자동 폴백 배너, 없으면 재시도 안내 |
| `X-GenRank-Stale` | "GenRank.com 응답이 잠시 지연되어 이전 계산값을 보여드려요" 배너(기준 시각 표기) |
| 404 / 410 | 찾을 수 없음 / 제외됨 안내 + 인기 카테고리로 이동 |
| 301 | 서버가 리다이렉트를 따라 최종 응답을 사용 |
| 데이터 없음과 0표 구분 | 지표를 0으로 채우지 않고 `—` + "데이터 없음" 표시 |

## AI 도구 사용 내역

- **구현·테스트·배포**: Pickle AI 에이전트(Claude Code 계열 자동화 코딩 에이전트) — 코드 작성, 단위 테스트 작성·실행, 스냅샷 빌드, Vercel 배포, 모바일 QA.
- **설계 비평·판정식·문구 검토**: Anthropic Claude (Opus 5.5) — 독립 비평가로 감점 요인·판정식 결함·카피 검토.
- **구조·리스크 리뷰**: OpenAI ChatGPT (GPT-6.2 Sol, High) — 아키텍처 실패 지점·판정식·우선순위 점검.
- 외부 라이브러리·외부 폰트·외부 이미지·CDN은 사용하지 않았습니다. 모든 화면과 영수증 이미지는 브라우저에서 직접 HTML/CSS/Canvas로 그립니다.

## 출처·면책

- 데이터 출처: **GenRank.com** (https://www.genrank.com). 각 결과 화면과 영수증 이미지에 `출처: GenRank.com`과 측정 주를 표시합니다.
- GenRank.com의 점수·순위는 **AI 추천 빈도** 기준이며 제품의 품질·판매 순위가 아닙니다. 이 앱은 특정 브랜드를 평가·비방하지 않습니다.
- V·C·S·T 지표와 등급(만장일치/강한 근접도 등)은 **이 앱의 자체 조합 지표**이며 GenRank.com의 결론이 아닙니다.
- 표본이 작습니다(표면별 답변 7~32개). 질문 단위 수치는 방향성으로만 읽어야 합니다.
- GenRank.com 데이터 라이선스(서비스 제3조)에 따라 원본 지수 전체를 재제공하지 않으며, 이 앱은 카테고리별 상위 일부와 파생 지표만 화면에 표시합니다.

## 라이선스

MIT (see `LICENSE`).
