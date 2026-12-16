# 한국 주간 트래블 브리프 V2 — 작업 규칙

이 폴더(= GitHub 저장소 `weekly-travel-brief`)에서 작업하는 Claude 세션은 이 문서를 따른다. 사람이 연 세션, Orca 세션, GitHub Actions 안의 Claude 모두 해당한다.

## 배포 (2026-11-15 결정 · 2026-11-28 게재처 변경)

- **게재: claude.ai 아티팩트** — https://claude.ai/artifact/AWgnMffftFo9pfrKJvuqbb (「한국 주간 트래블 브리프 V2」, EJ 계정, 비공개 — 공유는 EJ가 Share 메뉴에서). 2026-11-28 EJ 지시로 GitHub Pages 게재를 없애고 이 아티팩트로 옮겼다. **Pages를 다시 켜지 않는다.**
  - 재발행: 이 PC의 Orca 자동화 「주간 브리프 아티팩트 재발행」(아래 「자동화」)이 저장소를 받아 `build.py` → `dist/index.html`을 이 URL로 발행한다. 사람 세션에서 올릴 때도 같은 순서: `git pull` → `python -I scripts/build.py` → Artifact 도구로 `dist/index.html`을 `url`=위 주소로 발행(`capabilities`·`icon` 생략) → `python -I scripts/artifact_state.py --mark`.
  - 아티팩트에 저장된 기능 선언(assets·db·downloads·sample)은 그대로 둔다. 화면 코드가 아티팩트 안에서는 `claude.use('downloads')`로 저장하고, 유류할증료 탭의 아티팩트 DB 입력도 읽는다.
  - V1 아티팩트(9qyt3S…)는 건드리지 않는다. 새 아티팩트를 만들지 않는다(`url` 없이 발행 금지).
- **저장소**: 공개 저장소 `elf03190123-glitch/weekly-travel-brief` — 수집·작성·유류할증료 처리용으로 계속 쓴다. 공개 범위는 사용자가 알고 정한 것이다.
- **수집: GitHub Actions** (`.github/workflows/collect.yml`, 6시간마다).
- **작성: GitHub Actions 안의 Claude Agent SDK** (`.github/workflows/weekly.yml` → `scripts/write_edition.py`, 매주 월 10:13 KST 예약 — 정각 예약은 GitHub가 6~7시간 늦게 돌려(11/16 16:28·11/23 17:25 시작) 2026-11-28 정각을 피했다. 그래도 늦을 수 있다). 저장소 Secret `ANTHROPIC_API_KEY`를 쓴다. 이 키의 Console 조직에 Max 요금제 월 API 크레딧($100)이 연결돼 있다. 모델은 저장소 변수 `BRIEF_MODEL`(없으면 `claude-opus-5-5`).
  - **claude-code-action(=Claude Code)을 쓰지 않는다.** Max 요금제 API 크레딧은 Claude Code에는 적용되지 않아 "Credit balance is too low"로 실패한다(2026-11-15 확인). Agent SDK는 크레딧 대상이다(같은 날 시험 실행 성공).
  - 크레딧이 바닥나면 다음 결제 주기까지 API가 멈춘다. 월 사용액은 `runs/<라벨>/agent-result.json`의 `total_cost_usd`(추정치)로 본다.
  - 수동 실행: Actions → weekly → Run workflow. `smoke`를 켜면 짧은 확인만 한다.
- **빌드 검사: GitHub Actions** (`.github/workflows/check.yml`, 예전 `pages.yml`) — `data/`·`src/`가 바뀌어 push되거나 weekly·fuel 실행이 끝나면 `build.py`로 검사만 한다(배포 없음).
- **유류할증료: GitHub Actions** (`.github/workflows/fuel.yml`) — `fuel-inbox/`에 자료가 올라오면 반영하고 커밋한다(아래 「유류할증료 월간 갱신」). 아티팩트에는 다음 Orca 실행 때 반영된다.
- 기존 스킬의 「산출물」「5단계 · 발행」 절은 V2에 적용하지 않는다. 발행은 위 아티팩트 재발행 절차만 따른다.

## 자동화

| 자동화 | 어디서 | 일정 | 하는 일 |
|---|---|---|---|
| `collect` · `weekly` · `fuel` · `check` | GitHub Actions | 아래 각 절 | 수집·작성·유류할증료 반영·빌드 검사 (저장소에 커밋) |
| 주간 브리프 아티팩트 재발행 | 이 PC의 Orca (`orca automations list`) | 매일 13:00·19:00 KST(cron `0 13,19 * * *`), 사전 점검 통과 시 | 지침 `automations/artifact-publish.md` |

- **사전 점검** `python -I scripts/artifact_state.py --check`: `git pull` 후 마지막 발행 이후 `data/brief-data.json`·`src/template.html`·`scripts/build.py`가 바뀌었을 때만 실행(0 = 실행). 바뀐 게 없으면 Claude를 부르지 않아 비용이 없다. 발행 기록은 `.artifact-state.json`(저장소 제외). `--status`로 마지막 발행 이후 변경 커밋을 본다.
- weekly 작성은 10~20분 걸리지만 GitHub 예약 지연으로 월요일 오후 늦게 끝나는 일이 많아, 13:00에 더해 19:00에도 돈다(2026-11-28 EJ 승인). 바뀐 게 없으면 사전 점검에서 끝나 비용이 없다. PC가 꺼져 있으면 다음 실행 때 따라잡는다.

## 개인 정보

- **업로더 개인 메일을 어디에도 넣지 않는다.** 작성자(작성·Prepared by)는 **"EJ"**(2026-11-24 「EJ Park」 → 2026-12-06 EJ 지시로 「EJ」만, 메일 없이), 문의처는 넣지 않고 **회사 브랜드("AVIAREPS Korea") 표기도 넣지 않는다**(2026-12-06 EJ — 개인이 만든 결과물). 기사 내용에 회사가 나오는 것(예: 아줄항공의 GSA 지정 뉴스)은 사실 보도라 그대로 둔다. 스킬이 고정 표기로 메일을 지정해도 이 규칙이 우선한다. `build.py`가 결과물에 개인 메일이 있으면 빌드를 멈춘다.
- **구독 신청은 받지 않는다 (2026-11-15 EJ 결정).** 리포트 화면·HTML 내보내기·뉴스레터 복사본의 「뉴스레터 신청」 버튼 코드는 지웠다. `subscribeTo` 같은 신청 주소를 다시 넣지 않는다.
- 커밋 작성자는 GitHub noreply 주소를 쓴다.

## 파일 구조

| 경로 | 내용 | 직접 수정 |
|---|---|---|
| `src/template.html` | 화면 코드(V1 + 관광청 필터 + 브라우저 다운로드). 데이터 자리는 `__BRIEF_DATA__` | 화면을 고칠 때만 |
| `data/brief-data.json` | 전체 데이터: `sections`·`std`·`roster`·`urls`·`bsp`·`fuelTab`·`fuelTabTrn`·`editions`, 추가 영문명 `tagenx`·`outenx`, 월간 시사점 `monthlyNotes` | 스크립트로만 |
| `fuel-inbox/` | 유류할증료 자료 올리는 곳. 파일이 push되면 `fuel.yml`이 처리하고 비운다 | 파일만 올림 |
| `fuel-sources/<YYYY-MM>/` | 처리한 유류할증료 원본·`report-*.md`·`patch-*.json`. 반영 못 한 것은 `not-applied-*` | 하지 않음 |
| `scripts/fuel_apply.py` | 유류할증료 패치 JSON → `fuelTab`·`fuelTabTrn` 반영(검사 포함). `--card`는 주간 `fuel` 카드 출력 | |
| `scripts/update_fuel.py` | Actions에서 `fuel-inbox/` 자료를 Agent SDK로 읽혀 `fuel_apply.py`로 반영 | |
| `data/inbox/items.jsonl` | 수집 기사 누적(링크 기준 중복 제거) | 하지 않음 |
| `data/inbox/health.jsonl` | 수집 실행별 소스 상태 | 하지 않음 |
| `runs/<YYYY-Www>/` | 주차별 작업 폴더: `candidates.md/json`, `fx.json`, `edition.json`, `report.md` | 작업 중 |
| `dist/` | 빌드 결과(저장소에 올리지 않음) | 하지 않음 |
| `scripts/collect.py` | RSS 수집 + 기간 후보 목록 | |
| `scripts/write_edition.py` | Actions에서 Agent SDK로 주간 실행 3~8단계를 맡기는 스크립트(대화 내용은 로그에 남기지 않음) | |
| `scripts/add_edition.py` | 판본 JSON을 데이터에 추가하고 검사 | |
| `scripts/artifact_state.py` | 아티팩트 재발행 필요 여부 확인(`--check`)·기록(`--mark`)·현황(`--status`). 로컬 전용 | |
| `automations/artifact-publish.md` | Orca 재발행 자동화 지침 | 절차가 바뀔 때 |
| `scripts/build.py` | 검사 + 개인 메일 검사 + `dist/index.html` 빌드 + 스크립트 문법 검사 | |
| `scripts/make_template.py` | V1 → V2 1회성 이관 도구. 로컬 전용 원본(`src/v1-live.html`, 저장소 제외)이 있어야 돈다. **다시 실행하지 않는다** | |
| `.claude/skills/korea-weekly-travel-report/SKILL.md` | 편집 기준(선별·작성 규칙) 사본. 개인 메일은 지운 판 | 기준이 바뀔 때 |

Python은 `python -I`(Actions에서는 `python3 -I`)로 실행한다.

## 수집이 0건으로 막혔던 이유와 V2 방식

- 10월 이후 claude.ai 클라우드 예약 실행에서 웹 가져오기 도구가 사전 승인되지 않은 RSS 주소를 막았다(`PROVENANCE_REQUIRED`). W42(10/13–19) 이후 발행이 멈춘 원인이다.
- V2는 `scripts/collect.py`가 RSS를 직접 받는다(LLM 도구를 쓰지 않음). 2026-11-14 이 PC와 GitHub Actions(미국 서버) 모두에서 15개 소스가 성공했다.
- 대부분의 RSS는 최근 1~4일치만 보여 준다(디스커버리뉴스·TTL뉴스·인사이트코리아·연합·뉴시스 약 하루, 이데일리 한 시간). 그래서 수집은 6시간마다, 작성은 매주 한다.
- W43–W46(10/19 이후) 공백은 소급하지 않고 건너뛴다(2026-11-15 결정).

## 주간 실행 (매주 월요일 10:00 KST · weekly.yml이 1~2단계를 미리 해 둔다)

1. **기간과 라벨**: 직전 월요일 10:00 ~ 이번 월요일 10:00(KST). 라벨은 기간 시작일의 ISO 주차(`2026-W46`), 판본 key는 `w46`.
2. **후보 목록**: `python3 -I scripts/collect.py --window <START> <END> --label <라벨>` → `runs/<라벨>/candidates.md`, `fx.json`, `ccsi.json`, `outbound.json`.
3. **보강 발견**: 후보에 없는 것만 WebSearch로 찾는다. Section 10(아프리카·남미)은 스킬 「1단계 · C」, 기관·관광청 본사는 「1단계 · B」. 접근 실패는 실패로 기록하고 다른 경로를 반복해서 찾지 않는다. ECOS는 호출하지 않는다(bok.or.kr 메인은 CCSI용으로만 `collect.py`가 읽는다).
4. **선별·정독·작성**: 스킬 `korea-weekly-travel-report`의 「2단계 · 선별」「3단계 · 정독」「4단계 · 작성」「고정 표기」를 따른다(작성자 표기는 EJ). `candidates.md`에서 누락 금지 플래그가 붙은 기사는 채택하지 않더라도 `runs/<라벨>/report.md`에 검토 사유를 남긴다.
5. **판본 JSON**: `runs/<라벨>/edition.json`. 형식은 직전 판본과 같다.
   - `key`, `label`, `sublabel`(예: `NOV 9–15`), `issue {no, range, count}`, `meta`(수록·수집·채택·제약·작성=EJ), `ind`, `fuel`, `board`, `items`, `gap`, `foot`
   - `ind`: 환율은 `fx.json` 값, `ken`·`suben` 필수. CCSI는 **한국은행 원자료 기준** (2026-11-24 EJ 지시): `collect.py`가 한국은행 홈페이지 메인의 최신 「<YYYY>년 <M>월 소비자동향조사 결과」 요약을 읽어 `runs/<라벨>/ccsi.json`(year·month·value·change·released·src=한은 보도자료 URL)에 남긴다. 그 달이 직전 값보다 새 달이면 그 값으로 바꾸고, 출처는 `["한국은행 「<YYYY>년 <M>월 소비자동향조사 결과」", "<공표일>", "<src>"]`. 새 달이 아니면 직전 값 유지. `ccsi.json`이 실패면 WebSearch로 「<YYYY>년 <M>월 소비자심리지수」 보도를 찾아 2곳 이상 수치가 같을 때만 쓰고, 출처를 「한국은행 소비자동향조사 (<매체> 보도)」로 적는다. ECOS는 쓰지 않는다. 경위: RSS 제목 키워드만 기다리다 10월분(10/27 공표)을 놓쳐 W46·W47이 9월 값으로 나갔다 → 11/24 W46=10월 105.4, W47=11월 103.1(한은 보도자료 확인)로 고침. 2026-08-29엔 bok.or.kr 접근이 안 됐지만 11/24 메인·보도자료 페이지는 HTML로 읽혔다.
   - **출국자 지표 (2026-11-28 EJ 승인)**: `ind` 세 번째 카드 = `runs/<라벨>/outbound.json`의 `card`를 그대로 넣는다(국민 해외 출국자 최신 월, 전년 동월 대비, 2019년 대비 — market-data 사이트 `korea-outbound.json`, 관광공사 데이터랩 기준, 약 2달 늦음). 실패면 직전 호의 카드를 그대로 쓴다. 영문 내보내기는 `ve`·`ue`(예: 2.27M)를 쓴다. 손으로 값을 만들지 않는다.
   - `fuel`: `python3 -I scripts/fuel_apply.py --card` 출력을 그대로 쓴다(유류할증료 탭의 최신 월 기준 — 대한항공은 구간표, 아시아나는 계정별 값). `fuelTab`은 주간 실행에서 건드리지 않는다.
   - `board`: 6개 계정 모두. 수는 그 계정 `acc` 태그 기사 수.
   - 새 매체·태그는 최상위 `"outenx"`·`"tagenx"`에 영문명을 넣는다.
   - **지역 `rg` (2026-11-29 EJ)**: 모든 기사에 `"rg":["<data.regions id>", …]` — 기사가 실제로 다루는 곳. 없으면 `[]`(시장 전반). 기준은 「화면」의 「섹션별 지역 탭」. `acc` 태그나 `cl`의 D(경쟁)에서 옮기지 않는다(예: SAS 코펜하겐 → `europe`, 스페인 아님. 트리니티 분기 실적 → `[]`).
   - **고객사 배치 `cl`** (아래 「고객사별 보고서」): 01–03(s1·s4·s2)이 아닌 기사마다, 관련 고객사와 칸을 `"cl":[{"c":"hawaii","s":"B"}, …]`로 넣는다. 한 기사가 여러 고객사에 들어갈 수 있다. 관련 고객사가 없으면 `cl`을 빼고 내부 전체판에만 둔다.
   - **고객사 메모 `clientNotes`**: 이번 호에 기사가 0건인 고객사는 `"clientNotes":{"<id>":{"watch":[["<영문 대문자 키>","<상시 모니터링 대상 — 이번 호 신규 없음>"]]}}`를 넣는다.
   - **시사점 초안 `soDraft` (2026-11-28 EJ 결정)**: 고객사 15곳마다 `clientNotes.<id>.soDraft`에 2~3문장 초안을 쓴다. 문장마다 근거 기사 코드를 괄호로 단다(예: `(CW-02·AL-01)`). 문장 사이는 줄바꿈(`\n`). 기사가 0건인 고객사는 확인 필요 사항만 한 줄. 화면 F칸에 「초안 · 검수 전」으로 보인다. **확정본 `so`는 사람만 쓴다** — Claude는 `so`를 쓰거나 고치지 않는다. 같은 초안을 report.md에도 남긴다.
   - **기사 카드 강화 (2026-11-28 EJ 결정)** — 모든 기사(01–10)에 적용:
     - **핵심 수치 상자(`kf`)는 쓰지 않는다** — 11/28 넣었다가 같은 날 EJ가 "불필요"라고 해서 뺐다. 수치는 본문에 쓴다.
     - **맥락**: 본문에 전년·전월·2019년 대비, 시장 내 순위·비중 중 하나 이상을 넣는다. 출처에 없으면 1차 자료(통계·보도자료)에서 찾아 그 출처를 함께 단다.
     - **출처 2곳 이상**: 서로 다른 매체 2곳 이상, 또는 기관·기업 원문 1곳 이상을 목표로 한다. 원문은 매체명을 `<기관명> 보도자료 (1차 출처)`로 적는다(예: `한국관광공사 보도자료 (1차 출처)`). 화면이 출처 목록으로 근거 배지(1차 자료 확인 / 복수 매체 교차 / 단일 매체)를 자동으로 붙인다. 수치가 매체마다 다르면 원문 값을 쓰고 report.md에 적는다.
6. **추가·검사**: `python3 -I scripts/add_edition.py runs/<라벨>/edition.json` — 오류 0건이 될 때까지 고친다.
7. **빌드 확인**: `python3 -I scripts/build.py`.
8. **보고**: `runs/<라벨>/report.md` — 지표 2개 값, 유류할증료 유지/갱신, 섹션별·계정별 건수, 소스별 수집 건수와 실패 소스, 누락 금지 키워드 검토 결과, 사람 확인 필요 항목.
9. **게시**: Actions에서는 Claude가 끝나면 워크플로가 `data/`·`runs/`를 커밋하고 빌드 검사(check.yml)를 부른다. 로컬 세션에서는 `git add data runs && git commit && git push`. 아티팩트 반영은 Orca 재발행 자동화(13:00)가 하고, 급하면 「배포」의 수동 재발행 순서로 바로 올린다.

### 작성 규칙 개선 제안 (2026-11-24 EJ)

스킬 `korea-weekly-travel-report`와 이 문서의 작성 규칙은 Claude 사용 초기에 만든 것이다. 더 좋은 보고서를 위해 필요하면 언제든 수정을 제안한다(이유와 구체안). 편집 기준 변경은 EJ 승인 후 반영하고 이 문서에 결정을 기록한다. 주간 자동 실행은 `report.md`에 「규칙 개선 제안」 항목으로 남길 수 있다.

### 섹션 분류 결정 기록

- **2026-11-15 (EJ 지시)**: Section 06 이름을 「OTA · 플랫폼 · 여행사 동향」(OTA, Platform & Travel Agency Watch)으로 바꿨다. **BSP 발권 상위 여행사(스킬의 BSP 명단)의 동향은 Section 06에 싣는다** — 예약 추이·실적·전략·채널·제휴. 소비자 심리(02)나 여행업계(05)에 넣지 않는다. 패키지 상품 기획·럭셔리 출시는 계속 Section 07. Section 05에는 유통구조·KATA 제도·명단 밖 업계 일반 건이 남는다. 첫 적용: W46 교원투어 4분기 중국 예약 기사를 02 → 06(PL-03)으로 옮김.

### 수집이 거의 없을 때

후보가 30건 미만이면 판본을 만들지 말고 `runs/<라벨>/report.md`에 원인(수집 실행 날짜, 실패 소스)을 적고 끝낸다.

## 고객사별 보고서 (2026-11-15 EJ 결정)

고객사 15곳 — 목록과 역할은 워크스페이스 `_shared/clients.md`, 화면·작성용 정의는 `data/brief-data.json`의 `clients`(id·이름·유형·목적지 `dest`·브랜드 `kw`·경쟁 목록 `comp`).

- **구조**: 공통 01 정치·경제 · 02 소비자 심리 · 03 아웃바운드 동향(모든 고객사 같은 내용) + 고객사별 A–F.
- **고객사 칸** (`clientSlots`):
  - **A 목적지 수요** — 그 고객사 목적지(`dest`)의 검색·예약·출국 데이터, 목적지 수요 기사
  - **B 항공·접근성** — 그 목적지 노선·좌석·운임·항공사 제휴. 항공 고객사(American Airlines·Airlink·Azul)는 자사·연결 항공 동향
  - **C 판매 채널** — 여행사·OTA·홈쇼핑 상품과 판매, 기업 출장·MICE, BSP·GDS(항공 GSA 고객사)
  - **D 경쟁 동향** — 고객사의 `comp` 목록(경쟁 목적지·호텔·항공사)에 해당하는 기사
  - **E 고객사 소식** — 고객사 본사·브랜드·현지 파트너 발표, 고객사 목적지 홍보 콘텐츠
  - **F 시사점·액션** — 사람이 `clientNotes.<id>.so`에 확정. 확정 전에는 주간 작성 Claude의 초안 `soDraft`가 「초안 · 검수 전」으로 보인다(2026-11-28). 확정본이 있으면 확정본만 보인다
- **찾는 범위**: `candidates.md`의 `고객사` 플래그 기사 — **`구글뉴스·<브랜드>` 소스(2026-11-28 EJ 승인)는 `collect.py`가 6시간마다 호텔 5곳·항공 3곳 브랜드를 구글 뉴스 검색 RSS(최근 7일, 제목에 브랜드명 있는 것만)로 모은 것이다. 링크가 news.google.com 경유라 정독 때는 제목·매체명으로 원문을 찾아 원문 URL을 출처로 단다** — 그리고 매주 WebSearch로 고객사 브랜드 소식(예: Regal Hotels Hong Kong, Ascott Vietnam/Indonesia(Somerset·Citadines·Oakwood·lyf), Renaissance Honolulu, Halekulani Okinawa, Mandarin Oriental 신규 오픈·한국 활동, American Airlines, Airlink, Azul)을 확인한다. 고객사마다 1건 이상이 목표지만, 억지로 채우지 않고 0건이면 `clientNotes` 워치리스트를 남긴다.
- **겹치는 고객사**: 하와이 = 하와이관광청 + 르네상스 호놀룰루. 오키나와 = 할레쿨라니 오키나와의 목적지이면서 하와이의 경쟁 목적지. 같은 기사를 각 고객사 칸에 따로 배치하고, 다른 고객사를 낮추는 표현은 쓰지 않는다.
- **건수**: 공통 01–03은 기존 기준. 전체 기사 수는 30건 안팎(최대 36건)까지 허용한다.

## 월간 브리프 (2026-11-15 EJ 결정)

- **같은 형식, 기간만 한 달**: 매달 1일~말일 날짜의 기사를, 이미 주간 브리프에 실린 기사에서 모은다. 새로 쓰지 않는다(LLM 비용 없음). 고객사 보고서도 주간과 같은 구조(공통 01–03 + A–F)다.
- **저장하지 않고 화면에서 계산 (2026-11-15 EJ 결정)**: 월간은 데이터에 저장하지 않는다. 페이지를 열 때 화면 코드의 `buildMonthly()`가 주간 `editions`에서 바로 만든다. 그래서 따로 갱신하는 단계가 없고, 주간 호가 추가되면 월간에 자동으로 반영된다. 페이지 크기도 늘지 않고, 주간 작성 때 읽는 데이터에도 섞이지 않는다. (이전의 `make_monthly.py`·`data.monthly` 방식은 폐기)
  - 기사 날짜 = 첫 출처의 날짜. 같은 기사(첫 출처 URL)가 여러 주에 실렸으면 최근 호의 것을 쓴다. 기사 코드는 월간 안에서 다시 매긴다. 기사가 5건 미만인 달은 만들지 않는다.
  - `cl`이 없는 예전 주간 기사(W35–W42)는 관광청 태그·섹션으로 고객사 칸을 추정한다.
  - 지표·유류할증료·워치리스트는 그 달의 마지막 주간 호 기준이다. 미발행 기간은 데이터의 `gaps`에 적어 두면 해당 달 꼬리말에 자동으로 표시된다.
  - **월간 시사점(F)**: 사람이 정한 내용을 `data/brief-data.json`의 `monthlyNotes`에 `{"2026-11": {"hawaii": {"so": "…"}}}` 형태로 넣고 push한다. Claude가 지어내지 않는다.
- **완성 시점**: 그 달 마지막 주 기사는 다음 달 첫 주간 호(월요일)에 실린다. 그래서 **다음 달 첫 월요일 주간 발행 뒤**가 그 달 월간을 고객사에 보낼 시점이다. 그 전에 열면 "진행 중인 달"로 보인다.
- **화면**: 판본 선택에 「주간 브리프 / 월간 브리프」 묶음이 있고, 빠른 버튼은 최신 주간 호와 최신 월간이다. 월간을 고르면 제목·브랜드 줄(Korea Monthly Travel Report)·문서 만들기 제목·파일명이 월간으로 바뀐다.

## 화면 (V2)

- 상단 `고객사` 줄: 전체(내부용) · 관광청 6 · 호텔 6 · 항공 3. 고객사를 고르면 공통 01–03 + 그 고객사 A–F 보고서가 되고, 유류할증료 카드·워치리스트·`문서 만들기`(뉴스레터 복사·PDF·Word·HTML)도 그 형태로 나간다.
- 링크: 주소 끝에 고객사 id — `#hawaii` `#new-york` `#san-francisco` `#las-vegas` `#spain` `#tahiti` `#regal-hk` `#ascott-vietnam` `#ascott-indonesia` `#renaissance-honolulu` `#halekulani-okinawa` `#mandarin-oriental` `#american-airlines` `#airlink` `#azul`.
- `cl`이 없는 예전 판본(W35–W42)은 관광청 `acc` 태그와 섹션으로 칸을 추정해 보여 준다(호텔 고객사는 비어 있다).
- 전체(내부용)는 기존 10개 섹션 그대로다.
- **섹션별 지역 탭 (2026-11-28 국가 탭 → 2026-11-29 EJ 지시로 지역 탭)**: 전체(내부용) 보기에서 섹션마다 `전체 · <지역> … · 시장 전반` 탭. 기사의 지역 = 기사마다 `rg`(지역 id 목록) — **기사가 실제로 다루는 곳**이다. 계정 태그(`acc`)·고객사 배치(`cl`, 특히 D 경쟁 동향)로 정하지 않는다. 경위: 국가 탭이 cl·acc로 정해져 엘알·SAS 증편(W47 AL-03)·트리니티 실적(AL-04)이 스페인 탭에 나왔다 → EJ: 빼지 말고 다른 지역이면 그 지역 탭으로. 지역 목록은 `data.regions`(순서 = 탭 순서): 미국(아랫줄: 하와이·뉴욕·샌프란시스코·라스베가스·**미국 직항 도시**(한국 직항이 있는 그 외 도시: LA·시애틀·애틀랜타·시카고·댈러스·워싱턴DC·보스턴 등)·**미국 기타**(직항 없는 도시·주: 유타·필라델피아·오리건 등)) · 스페인 · 타히티 · 일본 · 중화권 · 동남아 · 괌·사이판 · 유럽(스페인 외, 튀르키예 포함) · 중동 · 아프리카 · 중남미 · 그 외 미주(캐나다 등) · 기타 지역(오세아니아·중앙아시아·러시아·남아시아·몰디브). 미국 전역 기사(항공대란·Brand USA 전반)는 `us`로 — 미국 탭에만 보이고 아랫줄 도시 탭에는 없다. 여러 지역을 다루면 id를 여러 개(각 탭에 같은 기사). `rg: []` = 시장 전반(환율·유가·업계 제도·항공사·여행사 실적·여러 목적지를 고루 다룬 예약 통계 등, 예시로 특정 노선 금액을 든 유류할증료 기사 포함). California 주 단위 기사는 `san-francisco`+`us-direct`. 330건 전부 2026-11-29에 붙였다. `build.py`가 rg 없음·없는 id를 오류로 막는다. 고객사 보기에서는 탭이 없다.
- **기사 카드 (2026-11-28)**: 머리 줄 오른쪽에 근거 배지(출처에서 자동 계산, 화면에만). 기사 중간의 핵심 수치 상자는 EJ 지시로 뺐다 — 다시 넣지 않는다.

## 유류할증료 월간 갱신 (2026-11-15 EJ 결정)

EJ가 매달 항공사 사이트에서 자료를 내려받거나 캡처해서 올린다. Claude가 값을 찾아 나서지 않는다(스킬 0-B·0-C 원칙 유지).

- **올리는 곳**: GitHub 저장소 `fuel-inbox/` — https://github.com/elf03190123-glitch/weekly-travel-brief/upload/main/fuel-inbox (끌어다 놓고 Commit changes). 리포트 `유류할증료` 탭의 `파일 업로드` 상자도 이 주소로 안내한다. 저장소가 공개라 올린 파일도 공개된다 — 항공사 공지 같은 공개 자료만.
- **자료 종류**: 대한항공 구간표(마일 구간별 편도 금액), ROE(적용 환율), 아시아나 유류할증료표(계정별 값), 트리니티항공 부과군표. 형식은 png·jpg·pdf·xlsx·docx·csv·txt.
- **처리 (`.github/workflows/fuel.yml`, 자동)**: `scripts/update_fuel.py`가 엑셀·워드를 글자로 바꾸고 → Agent SDK가 자료를 읽어 `fuel-inbox/_work/patch.json`을 쓴 뒤 `scripts/fuel_apply.py`로 반영 → 원본·보고를 `fuel-sources/<YYYY-MM>/`로 옮기고 커밋 → (Orca가 아티팩트 재발행). API 크레딧을 쓴다(1회 몇십 센트 수준 예상).
- **다음 해 자료 (2026-12-16 EJ: 2027년 1월분을 Pages 유류할증료 보드의 새 연도 탭으로)**: `fuelTab.year`+1 해 자료는 `fuelTab`을 건드리지 않고 `fuelTabNext`(트리니티는 `fuelTabTrnNext`)에 쌓는다. 처음 들어올 때 `fuelTab`의 구간·도시·안내문을 본떠 1~12월 빈칸으로 만들고, 달·아시아나에 묶인 안내 문장은 옮기지 않는다. 아시아나는 다음 해 탭을 만들지 않는다. 브리프 화면의 유류할증료 탭과 주간 `fuel` 카드는 여전히 `fuelTab`(2026년)을 보여 준다 — 브리프 쪽 연도 전환은 아직 정하지 않음(아래). market-data `fuel_sync.py`가 두 탭을 모두 읽어 보드에 2026·2027 연도 탭으로 보인다. 2027-01 대한항공 구간표는 EJ가 채팅으로 준 공지 캡처로 넣었다(`fuel-sources/2027-01/`, 단계 없음). 1월 ROE 1318.802329는 같은 날 EJ가 채팅으로 준 값(`patch-roe-2027-01.json`).
- **`fuel_apply.py`가 막는 것**: 두 해 이상 떨어진 자료, 중간 달을 건너뛴 자료, 탭에 없는 구간 키(항공사가 구간 경계를 바꾼 경우), 범위 밖 ROE. 전월 대비 ±60% 넘는 변동·구간 순서 이상·ROE 없음은 '주의'로 보고서에 남긴다.
- **ROE가 없으면** 그 달 달러 탭 값이 비어 보인다. ROE 자료를 따로 올리면 그 달 칸만 채운다.
- **주간 카드**: 다음 주간 호의 `fuel` 카드가 `fuel_apply.py --card`로 새 달 값을 따른다. 이미 발행된 호는 소급하지 않는다.
- **로컬 세션에서 받은 경우**: 채팅으로 자료를 받으면 `fuel-inbox/`에 넣고 push해 같은 워크플로를 태운다. 급하면 직접 patch.json을 써서 `python -I scripts/fuel_apply.py <patch> --dry-run` → 반영 → `build.py` → push.
- **아시아나는 작업하지 않는다 (2026-12-06 EJ)**: 2026-12-17 대한항공 통합으로 없어진다. 아시아나 유류할증료는 10월분이 마지막이며 새 자료를 요청하거나 찾지 않는다. 탭의 기존 값은 그대로 둔다.
- **트리니티항공은 Claude가 찾아 반영해도 된다 (2026-11-20 EJ 요청)**: 공식 공지 원문 대신 공개 기사·정보 페이지에서 찾는다(2026-12분: airtravelinfo.kr 「항공 유류할증료(YYYY년 MM월)」 글, 톱스타뉴스 기사). **두 곳 이상에서 금액이 같고, 그 자료의 전월 금액이 탭에 저장된 전월 값과 일치할 때만** 반영한다. 근거는 `fuel-sources/<YYYY-MM>/patch-trn-*.json`의 `source`에 적는다. 대한항공·아시아나는 지금처럼 EJ가 준 자료로만 반영한다.
- **아직 모름**: 자료를 받는 사이트 주소. 알게 되면 여기 적는다.

## 결정 기록 — 2026-11-28 컨설팅 수준 개편 (EJ)

- 배경: 팀원들이 매주 영어로 직접 채우던 구글 시트 「AVIAREPS Korea Weekly Travel Report」(5개 섹션·약 11건·영어만·출처 1개)를 V2로 대체한다. **시트 관련 기능(시트 형식 복사·자동 기록)은 만들지 않는다.**
- 적용: 섹션별 국가→관광청 2단 탭(관광청만), 기사 카드 강화(맥락·출처 2곳 이상·근거 배지), 고객사 시사점 Claude 초안 표시(`soDraft`).
- **같은 날 철회**: 기사 중간의 핵심 수치 상자(`kf`) — EJ: "기사 중간에 넣은 키워드 같은 것들 빼. 불필요해." 화면·내보내기·작성 규칙에서 모두 뺐다.
- 교훈: 화면 변경은 시안(지금 모습/바뀔 모습)을 먼저 보여 주고 확인받은 뒤 적용한다.
- 보류(EJ가 고르지 않음): 이번 주 핵심 5줄 요약, market-data 출국·노선 통계 패널, 고객사별 필수 조사 목록. 다시 제안할 수 있다.
- W47은 report.md 시사점 초안을 소급해 넣었다(새 조사 없음). 처음부터 새 기준으로 쓰는 호는 W48(12/1)이다.

## 아직 정하지 않은 것

- 섹션 개편안(`proposals/2026-11-15-section-redesign.md` 수정안 1 — 04 이하 7개 → 6개, 계정 직결 확대): EJ 판단 대기. 정해지기 전에는 지금 10개 섹션 그대로 쓴다.
- 유류할증료 탭 연도 전환(브리프 화면): 2027년 자료는 `fuelTabNext`에 쌓이고 Pages 보드는 연도 탭으로 보여 준다(2026-12-16). 브리프의 유류할증료 탭과 주간 `fuel` 카드를 언제·어떻게 2027년으로 넘길지(1월 호부터 카드에 1월 값을 쓸지 포함)는 아직 정하지 않았다.
