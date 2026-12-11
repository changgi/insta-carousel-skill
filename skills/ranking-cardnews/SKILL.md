---
name: ranking-cardnews
description: >
  인스타그램·스레드용 4:5(1080×1350) TOP-N 랭킹 카운트다운 카드뉴스를 자동 제작하는 스킬.
  "○○ TOP 7 카드뉴스", "랭킹 카드", "카운트다운 카드뉴스", "1위부터 7위까지 카드로",
  "매출/이용자/검색량 순위를 카드뉴스로" 처럼 숫자 순위를 세로 카드 묶음으로 만들 때 —
  인스타·카드뉴스라는 말이 없어도 순위+카드 조합이면 — 반드시 이 스킬을 쓴다.
  표지(콜라주+제목 하이라이트) → N위→1위 카운트다운 → 인스타 캡션(집계 기간·기준·출처·📷·✍️)
  까지 한 번에 렌더하고, 품질 게이트 9종(해상도·장수·대비·누끼·그림자·겹침·글리프·캡션·시트)을
  자동 검증한다.
version: 1.0.0
metadata:
  author: ai-dev-toolkit
  tags: [cardnews, instagram, ranking, "4:5", harness, korean, pillow]
---

# TOP-N 랭킹 카드뉴스

레퍼런스(인스타 랭킹 카드뉴스 8장)를 그대로 재현 가능한 파이프라인으로 만든 것.
**표지 1장 + 순위 N장 = N+1장**, 4:5 세로형, 어두운 보케 배경, 굵은 흰 글자, 포인트 컬러 바.

```
ranking.json  →  render  →  check(게이트 9종)  →  contact_sheet + caption
```

## Purpose

숫자 순위(TOP N)를 인스타·스레드용 4:5 카드 N+1장으로 **같은 품질로 다시 뽑기 위한 하네스**다.
사람이 정하는 것은 **주제·순위·근거 수치·출처**뿐이고, 표지 콜라주·타이포·배경·그림자·캡션 서식·
검증은 엔진이 결정론적으로 처리한다. 결과물은 카드 PNG 묶음과 판정 근거(`gate_report.json`),
인스타 캡션(`caption.txt`)까지 한 번에 나온다.

## Available Scripts

| 스크립트 | 하는 일 | 주요 인자 |
|---|---|---|
| `scripts/run_harness.py` | 렌더 → 게이트 → 컨택트시트 → 캡션 → `HARNESS.md` 원샷 (실패하면 종료코드 1) | `--spec <ranking.json>` · `--out <폴더>` |
| `scripts/render_ranking_carousel.py` | spec → 표지·순위 카드 PNG · `caption.txt` · `layout.json` | `--spec` · `--out` |
| `scripts/check_ranking_carousel.py` | 품질 게이트 9종 판정 → `gate_report.json` · `GATE_REPORT.md` | `--dir <출력 폴더>` |
| `scripts/make_contact_sheet.py` | 전 장을 한 장으로 붙인 `contact_sheet.jpg` | `--dir` |
| `scripts/rc_core.py` | 폰트·배경·아트·그림자 코어 모듈 (직접 실행하지 않는다) | — |

스크립트는 셸에서 `python3 scripts/...`로 직접 실행한다. `run_script()` 처럼 에이전트마다 이름이 다른
도구 호출 규약에 기대지 않으므로, 어느 환경에서도 같은 명령이 통한다.

## 0. 입력을 먼저 고정한다 (여기서 틀리면 뒤가 전부 틀린다)

| 항목 | 확인할 것 |
|---|---|
| 주제·N | "무엇의 TOP 몇" 인지. N은 3~10(인스타 캐러셀 최대 10장) |
| 순위 근거 | **실제 수치와 출처**. 뉴스·공식 발표·조사기관 리포트에서 확인하고, 확인 안 되면 그 항목은 빼거나 "추정"이라 명시 |
| 집계 기간/기준 | 캡션 필수 요소. 예: "2026년 10월 1개월", "국내 안드로이드·iOS MAU, PC 웹 제외" |
| 아이템 아트 | 기본은 **자체 생성 그래픽**(앱 아이콘·카드). 브랜드 로고·제품 사진은 저작권/상표 이슈 — 쓰려면 `references/art-and-rights.md` |

## 1. spec 작성

`examples/ai-apps-top7/ranking.json`을 복사해 값만 바꾸는 것이 가장 빠르다.
스키마: `schema/ranking.schema.json`. 최소 형태:

```json
{
  "topic": "한국인이 가장 많이 쓰는 AI 앱",
  "accent": "#E5251A",
  "theme": {"bg_base": "#1B2346", "bokeh": ["#33439C", "#4155BE"], "center_glow": 0.3, "seed": 11},
  "brand": {"name": "AI 브리프", "sub": "TREND REPORT"},
  "cover": {"tag": "AI 브리프 | PICK",
            "title_lines": ["한국인이 가장 많이 쓰는", "AI 앱 MAU TOP 7"],
            "highlight_line": 1},
  "items": [
    {"rank": 1, "name": "챗GPT", "value": "2,551만 명", "sub": "국내 1위",
     "art": {"kind": "icon", "glyph": "bubble", "color1": "#12B48C", "color2": "#06705A"}}
  ],
  "caption": {"hook": "...", "summary": "...", "surprise": "...", "question": "...",
              "period": "...", "basis": "...", "source": "...", "photo": "...", "author": "...",
              "hashtags": ["AI앱", "챗GPT"]}
}
```

- `items`는 rank 1..N이 빠짐없이. 렌더러가 **N위 → 1위 순서로 자동 정렬**한다.
- 표지 제목 둘째 줄에 포인트 컬러 바가 깔린다(`highlight_line`). 제목이 길면 폰트가 자동 축소된다.
- 아이템 아트 종류·글리프·팔레트는 `references/art-and-rights.md` 참고.

## 2. 렌더 → 검증 (한 명령)

```bash
cd skills/ranking-cardnews
python3 scripts/run_harness.py --spec examples/ai-apps-top7/ranking.json --out ../../deliverables/<name>
```

산출물: `slide_01_cover.png`, `slide_02_rank07.png` … `slide_08_rank01.png`,
`contact_sheet.jpg`, `caption.txt`, `layout.json`, `debug/`, `gate_report.json`, `GATE_REPORT.md`, `HARNESS.md`.

개별 실행도 가능하다:

```bash
python3 scripts/render_ranking_carousel.py --spec <spec> --out <dir>
python3 scripts/check_ranking_carousel.py  --dir <dir>
python3 scripts/make_contact_sheet.py      --dir <dir>
```

## 3. 품질 게이트 — FAIL이면 끝난 것이 아니다

| 게이트 | 기준 | 실패 시 |
|---|---|---|
| G1 포맷 | 1080×1350 PNG, N+1장, 표지+카운트다운 순서 | spec의 items rank 확인 |
| G2 안전영역 | 모든 텍스트가 여백(64/56px) 안, 배지·아이템 겹침 0 | `layout` 좌표 또는 제목 길이 축소 |
| G3 대비 | 글자 아래 실제 배경 대비 ≥ 4.5:1 (최악값) | 배경 어둡게(`vignette`, `center_glow`↓) 또는 그림자 강화 |
| G4 누끼 | 알파 채널 + 투명/부분투명/불투명 비율 정상 | `--force-art`로 재생성 |
| G5 그림자 | 슬라이드마다 부드러운 그림자 레이어 존재 | `add_art`의 blur/opacity 확인 |
| G6 겹침 | 텍스트 잉크 박스 교차 0 | 좌표 조정, `value` 문구 축약 |
| G7 글리프 | 모든 문자에 폰트 글리프 존재(두부 0) | 특수문자 제거 또는 폰트 추가 |
| G8 캡션 | 집계 기간·기준·출처·📷·✍️ + 해시태그 ≥5, 2200자 이하, '미지정' 없음 | caption 실제 값 채우기 |
| G9 시트 | contact_sheet.jpg 생성 | `make_contact_sheet.py` 재실행 |

수치가 궁금하면 `gate_report.json`(`min_contrast`, `min_margin_px`, `min_coverage` 등)을 연다.

## 4. 육안 검수 (생략 금지)

게이트가 전부 PASS여도 **contact_sheet.jpg를 직접 열어** 본다.
확인: 표지 콜라주가 텍스트를 가리지 않는가 / 1위 슬라이드가 가장 강해 보이는가 /
수치·고유명사 오타 / 아이콘 색이 배경과 붙지 않는가 / 하단 여백이 인스타 UI에 잘리지 않는가.
고칠 것이 있으면 spec을 고치고 2번을 다시 돈다.

## 5. 캡션

`caption.txt`가 자동 생성된다(양식: `references/caption-template.md`).
- 후킹 질문 → 1위 요약 → 의외의 포인트 → 참여 질문 → `▪️집계 기간 / ▪️집계 기준 / ▪️자료 출처 / 📷 / ✍️` → 해시태그
- 출처는 **보도 매체명 + 발표 기관 + 발표 시점**까지. 캡션에 '미지정'이 남으면 게이트가 FAIL로 잡는다.
- 숫자는 카드와 캡션이 반드시 일치해야 한다(자동 대조는 `layout.json`의 value와 caption.txt 비교).

## 6. 파일 지도

```
skills/ranking-cardnews/
  SKILL.md
  schema/ranking.schema.json
  scripts/rc_core.py                  폰트·배경·아트·그림자 코어
  scripts/render_ranking_carousel.py  렌더러(표지·순위·캡션·layout.json)
  scripts/check_ranking_carousel.py   품질 게이트 9종
  scripts/make_contact_sheet.py       contact sheet
  scripts/run_harness.py              원샷 하네스
  assets/fonts/Pretendard-*.otf       Black/ExtraBold/Bold(한글 굵은 제목)
  references/layout-spec.md           좌표·타이포 규격(레퍼런스 실측)
  references/art-and-rights.md        아트 종류·저작권 규칙
  references/caption-template.md      캡션 양식
  references/quality-gates.md         게이트 정의·임계값·수정 루틴
  examples/ai-apps-top7/ranking.json  실전 샘플(와이즈앱·리테일 2026-10)
```

## 7. 다른 저장소와의 관계

- `changgi/insta-carousel-skill` — 1080×1080 정사각 캐러셀(HTML·크롬 렌더) 스킬. 이 스킬은 그 변형이 아니라
  **4:5 랭킹 전용 엔진**이다. 사각 캐러셀과 섞지 말고, 순위/카운트다운이면 이쪽을 쓴다.
- `changgi/ai-dev-toolkit` — `skills/ranking-cardnews/` 로 동일 사본이 들어간다(도구 모음 배포용).

## 요구 사항 (Requirements)

- Python 3.10 이상 + Pillow(9 이상) — 이미지 생성에 GPU·API 키·네트워크가 필요 없다
- 한글 굵은 제목용 Pretendard Black/ExtraBold/Bold OTF — `assets/fonts/`에 동봉(OFL 1.1, 설치 불필요)
- 실행 위치: `skills/ranking-cardnews` (스크립트·예제 경로가 이 폴더 기준 상대 경로다)
- 순위 근거 수치·출처는 **사람이 확인해 `ranking.json`에 적는다** — 엔진은 수집하지 않는다

## 한계 (Limitations)

- 아이템 아트는 **절차 생성 그래픽(아이콘·카드)** 만 만든다. 실사 제품 사진이 필요하면 별도 소스와
  권리 확인이 필요하다(`references/art-and-rights.md`).
- N은 3~10 (인스타 캐러셀 최대 10장). 11장 이상은 두 덱으로 나눈다.
- 글리프는 Pretendard 범위다. 희귀 한자·이모지는 두부(□)가 될 수 있어 게이트 G7이 잡는다.
- 순위·집계 수치의 사실 확인과 인스타 업로드는 자동화하지 않는다.

## 문제 해결 (Troubleshooting)

| 오류 (Error) | 원인 (Cause) | 해결 (Solution) |
|---|---|---|
| `G3 대비 FAIL` | 배경이 밝거나 포인트 컬러가 밝아 흰 글자가 묻힘 | `theme.center_glow`·`vignette` 낮추기, 그림자 강화 후 재렌더 |
| `G7 글리프 FAIL` | 폰트에 없는 문자(희귀 한자·이모지) | 문자를 바꾸거나 폰트를 추가 |
| `G8 캡션 FAIL` | caption에 '미지정'이 남음, 해시태그 5개 미만 | period·basis·source·photo·author 채우기 |
| `FileNotFoundError: Pretendard-Black.otf` | 실행 위치가 `skills/ranking-cardnews`가 아님 | 그 폴더에서 다시 실행 |
| 원샷이 종료코드 1로 멈춤 (error handling) | 게이트가 결함을 잡았다는 뜻 — 정상 동작 | `gate_report.json`의 `gates[].detail`을 읽고 spec을 고친 뒤 재실행 |
