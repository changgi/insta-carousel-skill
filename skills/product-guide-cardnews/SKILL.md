---
name: product-guide-cardnews
description: >
  제품·기능·정책을 알리는 **가이드형 카드뉴스**(4:5, 1080×1350)를 표지 + 5종 본문 레이아웃
  (iPhone UI 목업 · 글로우 하이라이트 콜아웃 · 좌우 2분할 목업 · 체크리스트 · 에디토리얼 텍스트)으로
  기획하고, HTML/CSS로 렌더해 PNG로 뽑고, 품질 게이트(R1~R8)로 검증한 뒤 인스타·페이스북 캡션까지
  만드는 스킬. 레퍼런스는 Meta/Facebook 공식 "New! On Facebook" 가이드 덱 13장.
  "가이드 카드뉴스", "기능 소개 카드", "업데이트 안내 카드", "UI 목업 카드뉴스", "정책 안내 카드",
  "제품 사용법 카드", "앱 화면 설명 카드" 같은 요청이면 — 이름을 말하지 않아도 — 이 스킬을 쓴다.
  (TOP-N 순위 카운트다운은 `ranking-cardnews`, 정사각 인스타 캐러셀은 `insta-carousel`.)
version: 1.0.0
metadata:
  author: ai-dev-toolkit
  tags: [cardnews, instagram, product-guide, ui-mockup, "4:5", harness]
---

# product-guide-cardnews — 가이드형 UI 목업 카드뉴스

제품의 **한 가지 변화**를 8장 안에 설명하는 포맷이다. 독자는 카드뉴스를 넘기며 "무엇이 바뀌었나 →
어떻게 동작하나 → 나에게 무슨 일이 생기나 → 무엇을 하면 되나"를 따라간다. 그래서 이 덱의 심장은
**실제 화면(또는 실제처럼 만든 화면)과, 그 화면의 한 요소를 짚는 하이라이트 콜아웃**이다.

레퍼런스 13장을 픽셀 단위로 분석한 결과는 `references/reference-deck-analysis.md`,
레이아웃별 규칙은 `references/layout-archetypes.md`, 캡션 구조는 `references/caption-playbook.md`에 있다.

---

## Purpose

제품의 **한 가지 변화**를 8장 카드로 설명하는 가이드형 덱을, 레퍼런스(Meta/Facebook 「New! On Facebook」
13장)와 같은 조판 규칙으로 **다시 뽑기 위한 하네스**다. 표지(아웃라인 시리즈명) + 5종 본문 레이아웃
(2분할 목업 · 좌우 2목업 · 체크리스트 · 에디토리얼 텍스트)을 `deck.json` 하나로 정의하고,
실제 화면을 폰 목업에 넣어 PNG 1080×1350으로 렌더한 뒤 R1~R8 게이트로 검증한다.

## Available Scripts

| 스크립트 | 하는 일 | 주요 인자 |
|---|---|---|
| `scripts/render_guide_carousel.py` | deck.json → `deck.html` · `slides/*.png`(1080×1350) · 캡션 | `deck.json --outdir out --caption out/captions.md` |
| `scripts/capture_ui.py` | 실제 화면을 폰 크기로 캡처 + 정규화 앵커 JSON | `--url --out --wait-for --anchor` |
| `scripts/check_guide_carousel.py` | R1~R8 품질 게이트 → `gate_report.md/.json` · `contact_sheet.jpg` | `deck.json --outdir out --contact-sheet` |
| `harness/run.sh` | 렌더→게이트→시트→캡션 한 줄 (자체 시험 `--self-test` 6케이스) | `<deck.json> <outdir>` |

스크립트는 셸에서 직접 실행한다. `run_script()` 처럼 에이전트마다 이름이 다른 도구 호출 규약에
기대지 않으므로 어느 환경에서도 같은 명령이 통한다.

## 0. 30초 사용법

| 하려는 일 | 명령 | 결과 |
|---|---|---|
| 덱 렌더 | `python scripts/render_guide_carousel.py deck.json --outdir out --caption out/captions.md` | `out/deck.html`, `out/slides/01.png…` (1080×1350), 캡션 |
| 실제 화면 캡처 | `python scripts/capture_ui.py --url … --out screens/x.png --wait-for "…" --anchor ".card=card"` | 폰 크기 PNG + `x.json`(정규화 앵커) |
| 품질 게이트 | `python scripts/check_guide_carousel.py deck.json --outdir out --contact-sheet` | `gate_report.md/.json`, `contact_sheet.jpg`, PASS 8/8 |
| 게이트 자체 검증 | `python scripts/check_guide_carousel.py --self-test` | 고장 덱 6종을 넣어 각 검사가 실제로 FAIL을 내는지 확인 |
| 전 과정 | `bash harness/run.sh deck.json out` | 렌더 → 게이트 → 컨택트시트 → 캡션, 실패 시 종료코드 1 |

의존성: `playwright`(+ `python -m playwright install chromium`), `Pillow`. 한글 폰트는 시스템의
Noto Sans KR 400/500/700/800을 쓴다(없으면 `fonts-noto-cjk` 설치).

---

## 1. 이 스킬이 재현하는 것

레퍼런스에서 측정한 값(1638×2048 원본 → 1080×1350 환산):

| 요소 | 레퍼런스 실측 | 이 스킬의 기본값 |
|---|---|---|
| 비율·해상도 | 4:5, 1080×1350 | 동일, `R1`이 강제 |
| 표지 | 흰 배경 `#FFFFFF`, 우상단 원형 브랜드 아이콘, 좌상단 **속 빈(아웃라인) 타이포**, 좌하단 굵은 브랜드 컬러 제목, 우하단 화살표 | `type: "cover"` |
| 본문 배경 | 브랜드 블루 `rgb(6,101,255)` 단색 | `theme.body_bg` |
| 본문 텍스트 | 흰색, 핵심 구절만 볼드, 좌측 단(약 43%) | `.body-p` 37px / 1.52 |
| 기기 목업 | 흰 프레임 + 라운드 코너 + 연한 링 그림자, 화면 비율 390:844 | `.device`/`.screen` |
| 하이라이트 | 밝은 하늘색 라운드 링(3~4px) + 외곽 글로우, 특정 UI 행을 감쌈 | `.callout` (테두리 5px + 38px 글로우) |
| 푸터 | 좌측 원형 배지 + 시리즈 문구(“New! On …”), 우측 화살표 | `.footer` |
| 페이지 수 | 표지 1 + 본문 12 | 표지 1 + 본문 5~7 |

---

## 2. 기획 — 8장 서사 아크

장수는 **6~8장**이 기본(인스타 캐러셀 최대 10). 사용자가 장수를 지정하면 그 수에 맞춰 합친다.

| # | 역할 | 레이아웃 | 쓰는 내용 |
|---|---|---|---|
| 1 | 표지 | `cover` | 시리즈명(아웃라인) + 한 문장 제목. 숫자·기간·대상이 있으면 각주로 |
| 2 | 무엇이 바뀌나 | `split` | 핵심 정의 + 첫 화면 목업 + 콜아웃 1개 |
| 3 | 어떻게 동작하나 | `dual` | 전/후, 원본/결과, 알림/상세처럼 **두 화면 비교** |
| 4 | 무엇을 근거로 | `checklist` | 3개 이내 체크 항목 + 근거 화면 |
| 5 | 어디서 쓰나 | `split` | 진입 경로·실사용 장면 목업 |
| 6 | 원칙 | `text` | "~하지 않습니다" 같은 선언 3~4문단 |
| 7 | 무엇이 남나 | `split` | 산출물·저장·공유 목업 |
| 8 | 마무리 | `text` | 숫자 요약 + 링크 CTA (마지막 장은 화살표 생략 가능) |

**카피 규칙**
- 한 문단 = 한 호흡. 45자 안쪽, 2~4줄. 문단 사이 26px.
- 볼드(`**…**`)는 **문단당 한 곳**: 독자가 눈으로 잡아야 하는 결론만.
- 제품 용어는 그대로 쓰되, 첫 등장에 한 줄 설명. (예: `curation_lacuna` = 빈칸 추정 엔진)
- 이모지·감탄사·"혁신적인" 같은 형용사는 쓰지 않는다. 숫자와 동작만.
- 정책·기능 안내라면 **제한·예외·철회 방법**을 반드시 한 장에 넣는다(레퍼런스의 "두 가지 선택" 슬라이드).

---

## 3. 5종 레이아웃 아키타입

| type | 구성 | 필수 |
|---|---|---|
| `cover` | 아웃라인 시리즈 + 브랜드 컬러 제목 + 아이콘 + 화살표 | `outline`, `title` |
| `split` | 좌측 본문 + 우측 폰 목업 + 콜아웃 | `body[]`, `screen` |
| `dual` | 상단 설명 + 하단 2대 목업(라벨은 목업 위) | `top[]`, `screens[2]` |
| `checklist` | 좌측 ✓ 항목 2~3개 + 우측 목업 | `intro[]`, `items[]`, `screen` |
| `text` | 큰 헤드라인 + 문단 + (선택) CTA | `body[]` (선택 `headline`, `cta`) |

본문 슬라이드는 모두 `footer`(배지+시리즈+화살표)를 공유한다. 화살표는 `"arrow": false`로 끌 수 있고,
마지막 장에서 끄는 것이 자연스럽다.

---

## 4. 덱 JSON

```jsonc
{
  "meta":   { "title": "…", "lang": "ko", "source": "…", "link": "https://…" },
  "theme":  { "brand": "#1D3FA8", "cover_bg": "#FFFFFF", "body_bg": "#1D3FA8",
              "on_brand": "#FFFFFF", "callout": "#8FBBFF", "icon": "古",
              "series": "New! On archive-tools" },
  "caption": { "hook": "…", "paragraphs": ["…"], "bullets": ["…"], "question": "…",
               "hashtags": ["#…"] },
  "slides": [ { "type": "cover", … }, { "type": "split", … } ]
}
```

### 화면(screen) 두 종류

```jsonc
// ① 선언형 UI 목업 — 좌표를 코드가 계산하므로 콜아웃이 정확히 붙는다
"screen": { "kind": "ui", "nav": {"title": "빈칸 복원", "back": true},
            "blocks": [ {"type": "doc", "meta": "EP.145#1", "title": "차첩 · 兼□□使",
                         "lines": ["원문 兼□□使 …"]},
                        {"type": "candidates", "head": "후보 글자", "anchor": "cand",
                         "items": [{"word":"防禦","score":"0.82","primary":true}]} ],
            "footnote": "curation_lacuna v1.7.0",
            "tabbar": ["고르기","읽기","복원","저장"] }

// ② 실제 캡처 — capture_ui.py 가 준 정규화 앵커를 그대로 쓴다
"screen": { "kind": "image", "src": "screens/studio.png", "fit": "cover" },
"callouts": [ { "anchor": "0.0,0.821,1.0,0.078", "pad": 9 } ]
```

블록 타입: `doc` · `candidates` · `chips` · `note`(info/warn) · `list` · `button` · `text` ·
`hero` · `spacer` · `tabbar` · `footnote` · `nav` · `statusbar`.
UI 요소를 콜아웃 대상으로 쓰려면 그 블록(또는 list 행)에 `"anchor": "이름"`을 주고
`callouts: [{"anchor": "이름"}]`로 부른다. 이미지 화면은 `capture_ui.py`가 만든 `x.json`의
`anchors` 값을 `"x,y,w,h"`(0~1)로 넣는다.

---

## 5. 실제 화면을 쓸 때

```bash
python scripts/capture_ui.py \
  --url "https://…/studio.html?id=EP.145%231" \
  --out screens/studio.png --width 390 --height 844 --dpr 2 \
  --wait-for "#panel .card" --scroll-to "#panel" --offset 60 \
  --crop-selector "#panel" \
  --anchor "#panel .card=card" --anchor "#panel .warn=warn"
```

- `--dpr 2`로 잡아야 1080 캔버스에 넣어도 글자가 뭉개지지 않는다.
- 늦게 로딩되는 콘텐츠 때문에 화면이 밀리므로 스크립트가 스크롤을 **두 번** 한다.
- 캡처한 화면이 어둡거나 밝으면 `fit: "cover"`로 프레임을 채우고, 잘리는 부위가 정보를 잃지 않는지
  PNG를 눈으로 확인한다.
- 실제 화면을 쓰면 **촬영 시점**을 캡션의 자료 항목에 적는다.

---

## 6. 품질 게이트 (R1~R8)

`check_guide_carousel.py`가 렌더된 DOM과 PNG를 **다시 재서** 판정한다. 통과 기준은 숫자다.

| 코드 | 검사 | 기준 |
|---|---|---|
| R1 | 캔버스 | PNG·DOM 모두 1080×1350, 장수 일치 |
| R2 | WCAG 명도 대비 | 본문 4.5:1, 큰 글자(≥24px 또는 ≥18.66px 볼드) 3:1 — 목업 내부 텍스트 포함 |
| R3 | 안전영역 | 모든 텍스트·블록·기기 프레임이 여백(72/64/48px) 안 |
| R4 | 오버플로 | 클리핑되는 컨테이너의 텍스트 넘침 0, 목업 화면 넘침 0, 캔버스 밖 0 |
| R5 | 폰트 | 400/500/700/800 로드, 한글 프로브가 대체 폰트와 폭이 다름 |
| R6 | 목업·콜아웃 정합 | 콜아웃이 대상의 **99% 이상**을 덮고, 기기 프레임 밖으로 나가지 않음 |
| R7 | 푸터 일관성 | 배지·시리즈·화살표의 위치/크기 편차 ≤1px, 문구 동일, 표시 여부가 덱 규격과 일치 |
| R8 | 팔레트 | 표지 흰 배경·속 빈 아웃라인, 본문 브랜드 컬러, 브랜드 아이콘 안전영역 |

```bash
python scripts/check_guide_carousel.py deck.json --outdir out --contact-sheet --self-test
```

`--self-test`는 일부러 고장 낸 덱(저대비·푸터 문구 불일치·없는 콜아웃·넘치는 목업·안전영역 침범·
팔레트 이탈·해상도 오류)으로 게이트가 실제 FAIL을 내는지 확인한다. 게이트를 고친 뒤에는 항상 돌린다.

---

## 7. 캡션

`--caption`이 `caption` 블록에서 인스타·페이스북 공통 캡션을 만든다(상세: `references/caption-playbook.md`).

```
후킹 질문 1줄
→ 무엇이 바뀌었나 2문단 (각 2~3줄)
→ · 핵심 포인트 3~4개
→ 참여 질문
→ ▪️ 자료 / ▪️ 링크 / ▪️ 제작
→ #해시태그 8~12개
```

첫 줄은 저장·공유를 부르는 질문, 마지막은 "직접 해보게" 만드는 행동 유도. 링크는 괄호 없이 단독 줄.

---

## 8. 마무리 체크리스트

1. `bash harness/run.sh deck.json out` → `8/8 PASS`
2. `contact_sheet.jpg`를 **눈으로** 확인 — 같은 덱으로 보이는가, 8장이 리듬을 갖는가
3. 표지·목업 슬라이드·캡션 3종을 사용자에게 보여줄 파일로 복사
4. 제품 사실(수치·기능명·링크)이 최신인지 원본 문서와 대조
5. 필요하면 `repos/insta-carousel-skill`, `repos_tmp/ai-dev-toolkit`에 스킬 사본을 넣고 커밋

---

## 9. 저장소 연동

- 워크스페이스 원본: `skills/product-guide-cardnews/`
- 사본: `insta-carousel-skill/skills/product-guide-cardnews/`, `ai-dev-toolkit/skills/product-guide-cardnews/`
- 두 저장소 모두 `git commit`까지 로컬에서 끝낼 수 있고, 푸시는 GitHub 연결 상태를 먼저 확인한다
  (`gh auth status`). 토큰이 만료(`needs_reauth`)면 커밋 해시와 함께 **푸시 대기**로 보고한다.

## 10. 다른 OS에서

- macOS/Windows는 `python -m playwright install chromium`만 하면 된다(`LD_LIBRARY_PATH` 처리는
  Linux CI용이며, `/workspace/.libs/chromerun`이 없으면 자동으로 건너뛴다).
- 한글 폰트가 없으면 렌더는 되지만 R5가 FAIL한다. `Noto Sans KR` 설치가 정답이다.
- 파일 경로는 `pathlib`로만 다루고, 산출물 인코딩은 UTF-8(BOM 없음)이다.

## 요구 사항 (Requirements)

- Python 3.10 이상 + Pillow
- `capture_ui.py`로 실제 화면을 찍을 때만 Chromium 계열 브라우저(Playwright)와 그 화면의 접속 권한이 필요하다
- 한글 제목용 폰트(시스템 폰트 또는 동봉 폰트) — 없으면 두부(□)가 생긴다
- 렌더(HTML→PNG)는 브라우저 엔진을 쓰므로 로컬에서 돈다. 외부 API 키는 쓰지 않는다

## 한계 (Limitations)

- **실제 화면**이 주인공이다. 캡처 권한이 없는 화면은 목업을 흉내 내야 하고, 그 순간 설득력이 떨어진다
  (`references/layout-archetypes.md`의 목업 규칙을 따른다).
- 브랜드 로고·제품 사진은 권리 문제가 있다. 레퍼런스의 로고는 형태만 참고하고 실제 게시에는 권리 확인.
- R1~R8 게이트는 조판(넘침·겹침·안전영역·대비·앵커)을 본다. **문구의 사실 확인은 하지 않는다** —
  수치·날짜·정책 문구는 사람이 원문과 대조한다.
- 8장 구성이 기준이다. 5장 미만이면 서사 아크(무엇이 바뀌었나→어떻게 동작하나→나에게 무슨 일이→무엇을 하나)가 끊긴다.

## 문제 해결 (Troubleshooting)

| 오류 (Error) | 원인 (Cause) | 해결 (Solution) |
|---|---|---|
| `R3 콜아웃 FAIL` — 하이라이트가 화면 밖 | `--anchor`가 잡은 요소가 캡처 영역 밖이거나 좌표가 갱신되지 않음 | `x.json`의 정규화 앵커를 확인하고 deck.json의 콜아웃 좌표를 고친다 |
| 캡처가 흰 화면·스피너 | `--wait-for` 문구가 실제로 나타나기 전에 찍음 | 실제로 늦게 뜨는 요소(예: 카드 목록)를 대기 조건으로 준다 |
| 한글이 □로 보임 | 폰트 없음 | 동봉 폰트를 지정하거나 시스템 한글 폰트 설치 |
| `gate_report.md`가 FAIL인데 이유가 한 줄 | 게이트가 결함을 잡았다는 뜻 — 정상 동작 (error handling) | 어느 R인지 확인하고 deck.json을 고친 뒤 `check_guide_carousel.py` 재실행 |
| 렌더가 중간에 멈춤 | deck.json 스키마 위반(필수 키 누락·타입 불일치) | `schema/deck.schema.json`으로 검증한 뒤 재실행 |
