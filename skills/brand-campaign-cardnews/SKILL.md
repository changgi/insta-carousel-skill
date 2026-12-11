---
name: brand-campaign-cardnews
description: >
  브랜드 캠페인형 카드뉴스를 4:5(1080×1350) 또는 1:1(1080×1080) PNG 세트로 만드는 스킬.
  스튜디오 누끼 + 키네틱 타이포 표지, 브랜드 필 배지 + 오브젝트 클러스터, 상단 풀블리드
  현장컷 + 하단 화이트 캡션, 2×3 포토 그리드 콜라주 — 네 가지 타입을 JSON 하나로 렌더하고
  게이트 11종(안전영역·대비·누끼·그림자·겹침·글리프·팔레트·지오메트리·캡션)으로 감사한다.
  Use for: "캠페인 카드뉴스", "브랜드 카드", "누끼 카드", "제품/서비스 홍보 카드 세트",
  "지하철 광고 톤 카드", "콜라주 카드뉴스", "인스타 이벤트 카드" 요청 — 카드뉴스라는 말이
  없어도 흰 배경·큰 글씨·제품 누끼 조합의 홍보 이미지가 필요하면 이 스킬. 랭킹(순위)은
  ranking-cardnews, 기능 가이드(단계 설명)는 product-guide-cardnews, 사각 매거진형은
  insta-carousel 을 쓴다.
version: 1.0.0
metadata:
  author: ai-dev-toolkit
  tags: [cardnews, campaign, brand, instagram, "4:5", pillar, cutout, harness, korean]
---

# 브랜드 캠페인 카드뉴스

카카오맵 초정밀 캠페인 카드뉴스 4장(표지·이벤트·현장 분할·6컷 콜라주)을 실측해
**같은 품질이 다시 나오는 엔진**으로 옮긴 스킬이다. 사람이 정하는 것은 주제·카피·자산·강조어뿐이고,
레이아웃·타이포·누끼 그림자·흰 여백·검증은 스크립트가 결정론적으로 처리한다.

```
campaign.json  →  render  →  check(게이트 11종)  →  contact_sheet + caption
```

## Purpose

흰 바탕 위에 **제품/화면 누끼 + 큰 글씨 + 브랜드 컬러 한 점**으로 승부하는 캠페인 카드 세트를,
주제만 바꿔 다시 뽑기 위한 하네스다. 결과물은 카드 PNG 묶음, 게시 캡션, 판정 근거
(`gate_report.json`), 컨택트시트(`contact_sheet.jpg`)까지 한 번에 나온다.

## Available Scripts

| 스크립트 | 하는 일 | 주요 인자 |
|---|---|---|
| `scripts/run_harness.py` | 렌더 → 컨택트시트 → 게이트 11종 → `HARNESS.md` 원샷 (FAIL이면 종료코드 1) | `--spec <json/yaml>` · `--out <폴더>` · `--size` · `--expect` |
| `scripts/render_brand_campaign.py` | spec → 카드 PNG · `caption.txt` · `layout.json`(좌표·색 계약서) | `--spec` · `--out` · `--size` · `--only` |
| `scripts/check_brand_campaign.py` | 게이트 11종 감사 → `gate_report.json` · `GATE_REPORT.md` | `--dir` · `--min-contrast` |
| `scripts/make_contact_sheet.py` | 전 장을 한 장으로 붙인 `contact_sheet.jpg` | `--dir` · `--cols` |
| `scripts/selftest_gates.py` | 일부러 망가뜨린 사본으로 **게이트가 실제로 잡는지** 자체 시험 | `--dir` |
| `scripts/bc_core.py` | 폰트·대비·누끼·그림자·오브젝트 코어 모듈 (직접 실행하지 않는다) | — |

스크립트는 셸에서 `python3 scripts/...`로 직접 실행한다. 에이전트마다 이름이 다른 도구 호출
규약에 기대지 않으므로 어느 환경에서도 같은 명령이 통한다.

## 0. 입력을 먼저 고정한다

| 항목 | 확인할 것 |
|---|---|
| 주제·목적 | 무엇을 알리는 캠페인이고, 마지막 카드에서 독자가 할 행동 하나 |
| 장수 | 보통 4~6장. 사용자가 장수를 지정했으면 **정확히** 그 수(`--expect`) |
| 카피 | 한 줄 10자 안팎, 카드당 2줄. 강조 단어는 1개만 |
| 자산 | **우리가 만든 화면 캡처·직접 찍은 사진**을 쓴다. 남의 로고·제품 사진·인물 사진은 권리 문제 — `references/cutout-and-photo.md` |
| 브랜드 컬러 | 1종. 밝은 노랑·주황이어도 엔진이 배지 글자 대비를 맞춰 명도만 낮춘다 |

## 1. 네 가지 타입 — 무엇을 언제 쓰나

| 타입 | 생김새 | 쓰는 때 | 카피 |
|---|---|---|---|
| `cover_cutout` | 순백 + 큰 누끼(폰·문서·제품) + 두 줄 굵은 제목 + 좌하단 아이콘·필 배지·서브카피 | 표지, 시리즈 커버, 강한 한 방 | 제목 2줄(질문형이 잘 붙는다), `speed_lines` 선택 |
| `showcase_pill` | 상단 브랜드 필 배지 + 중앙 오브젝트 클러스터(바닥 그림자) + 하단 두 줄 헤드라인 | 이벤트·신제품·구성 소개 | 배지 1단어 + 헤드라인 2줄, 핵심 1단어만 브랜드 컬러 |
| `split_photo` | 상단 ~66% 풀블리드 현장컷 + 하단 순백 캡션 | 현장·공간·설치물·전시 | 2줄, 12자 안팎 |
| `grid_collage` | 상단 ~68% 2×3 흰 거터 그리드 + 하단 순백 캡션 | 여러 장면을 한 번에, "이만큼 있다" | 2줄, 12자 안팎 |

한 세트는 **타입을 섞어** 만든다(예: 표지 1 + 클러스터 1 + 분할 2 + 그리드 1 + 마무리 1).
같은 타입 반복은 스와이프를 죽인다.

## 2. spec 작성

`examples/archive-tools-6/campaign.json`을 복사해 값만 바꾸는 것이 가장 빠르다.
스키마: `schema/campaign.schema.json`. 최소 형태:

```json
{
  "size": "1080x1350",
  "palette": {"brand": "#1F4ED8", "bg": "#FFFFFF", "ink": "#0B0B0C", "sub": "#55565C"},
  "brand": {"name": "archive-tools", "tag": "빈칸복원", "sub": "고문서 한 장, 1분", "glyph": "doc"},
  "cards": [
    {"type": "cover_cutout",
     "headline": ["뭐가", "비었나?"],
     "speed_lines": true, "brand_row": true,
     "object": {"kind": "phone", "screen": "assets/screen.png", "rotate": -5,
                "zone": {"x": 44, "x1": 97, "y": 4}, "scale": 0.92}},
    {"type": "showcase_pill", "badge": "EXHIBITION",
     "headline": ["서랍 속 726점,", "지금 열려 있다"],
     "highlight": {"line": 2, "word": "지금"},
     "cluster": [{"kind": "document", "height": 0.38, "label": "빈칸 추정"},
                 {"kind": "phone", "height": 0.50, "screen": "assets/screen.png", "lift": 0.01}]},
    {"type": "split_photo", "photo": {"src": "assets/shot.png", "focus": [0.5, 0.45]},
     "headline": ["기록은 서랍에", "잠겨 있지 않다"], "brand_corner": true},
    {"type": "grid_collage", "photos": [{"src": "assets/a.png"}, {"src": "assets/b.png"},
      {"src": "assets/c.png"}, {"src": "assets/d.png"}, {"src": "assets/e.png"}, {"src": "assets/f.png"}],
     "headline": ["브라우저만 있으면", "걸어 들어간다"], "brand_corner": true}
  ],
  "caption": {"hook": "...", "body": ["..."], "cta": "...", "period": "상시 공개",
              "link": "https://...", "source": "...", "photo": "...", "author": "...",
              "hashtags": ["고문서", "기록관리", "디지털전시", "아카이브", "카드뉴스"]}
}
```

- 카드 순서 = 파일 번호. `size`는 `1080x1350`(4:5) 또는 `1080x1080`(1:1), `--size`로 덮어쓴다.
- 오브젝트는 `kind`(phone·scroll·document·card·book·tile)로 절차 생성하거나,
  `cutout`/`src`에 **투명 PNG 누끼**를 주면 그대로 쓴다. 사진에서 누끼를 딸 때는 `cutout_mode: "white_key"`.
- 자산 경로는 **스펙 파일 기준 상대경로**다(`assets/...`).

## 3. 렌더 → 감사 (한 명령)

```bash
cd skills/brand-campaign-cardnews
python3 scripts/run_harness.py --spec examples/archive-tools-6/campaign.json --out ../../deliverables/<name>
```

산출물: `slide_01_cover_cutout.png` …, `contact_sheet.jpg`, `caption.txt`, `layout.json`,
`gate_report.json`, `GATE_REPORT.md`, `HARNESS.md`.

개별 실행:

```bash
python3 scripts/render_brand_campaign.py --spec <spec> --out <dir>
python3 scripts/make_contact_sheet.py      --dir <dir>
python3 scripts/check_brand_campaign.py    --dir <dir>
```

## 4. 품질 게이트 — FAIL이면 끝난 것이 아니다

| 게이트 | 기준 | 실패 시 |
|---|---|---|
| G1 포맷 | 캔버스·장수·타입·파일명이 스펙과 일치 | `--size`·`--expect` 확인 |
| G2 안전영역·잘림 | 모든 글자 잉크가 좌우 여백(≈W×6.5%) 안, 실제 잉크량이 기대의 65% 이상 | 제목 줄 길이 축약, `headline_width` 조정 |
| G3 대비 | 글자 아래 실제 배경 대비 ≥ 4.5:1 (표시용 ≥90px는 3:1) | 강조색을 `darken_for_text`가 자동 보정, 밴드 배경 확인 |
| G4 누끼 | 알파 존재, 불투명 2~97%, 경계 페더(사진 누끼는 넓게) | `cutout_mode`·`tolerance`·`feather` 조정 |
| G5 그림자 | 오브젝트마다 바닥/드롭 그림자 레이어, 배경과 구분됨 | `shadow.opacity`·`floor_opacity` 확인 |
| G6 겹침 | 글자끼리, 글자↔오브젝트 침범 1% 이하 | 카피 줄이기, `zone`·`baseline` 조정 |
| G7 글리프 | 모든 문자의 폰트 글리프 존재(두부 0) | 특수문자 교체 |
| G8 팔레트 | 모든 카드에 브랜드 컬러 존재, 글자색은 허용 목록 안 | 배지·`brand_corner` 추가 |
| G9 지오메트리 | 사진 밴드 흰 비율 50%↑, 거터 흰색, 셀마다 사진 존재 | 밴드 비율(`photo_ratio`·`grid_ratio`)·`gutter` 조정 |
| G10 캡션 | 기간·링크·자료·글 4요소 + 해시태그 5개↑ + '미지정' 없음 | caption 실제 값 채우기 |
| G11 시트 | `contact_sheet.jpg` 생성 | `make_contact_sheet.py` 재실행 |

수치가 궁금하면 `gate_report.json`의 `gates[].data`를 연다.
게이트가 정말 잡는지는 `python3 scripts/selftest_gates.py --dir <렌더 폴더>`로 확인한다
(일부러 겹침·저대비·흰밴드 훼손·장수 변경을 만들어 각 게이트가 FAIL 하는지 5케이스 검사).

## 5. 육안 검수 (생략 금지)

게이트가 11/11이어도 **contact_sheet.jpg를 직접 열어** 본다.
확인: 표지에서 제목이 누끼를 가리지 않는가 / 오브젝트가 "떠 있는" 느낌인가(그림자 방향) /
강조 단어가 한 카드에 하나인가 / 사진 크롭에서 잘린 글자·버튼이 거슬리지 않는가 /
마지막 카드가 행동 하나로 끝나는가.

## 6. 디자인 토큰 — 숫자로 지킨다

| 항목 | 값(1080×1350 기준) |
|---|---|
| 여백 | 좌우 70px(W×6.5%), 상단 배지 84px, 하단 브랜드 로우 60px |
| 표지 제목 | em ≈ H×12%, 줄 간격 0.92em 이상(잉크 겹침 자동 보정), 가로 좁힘 0.76 |
| 사진 카드 카피 | em ≈ H×8.8~9.2%, 밴드 위 여백 74px |
| 배지 | 높이 H×5%, 글자 높이의 50%, 알약 반경 = 높이/2 |
| 브랜드 로우 | 아이콘 H×5.2%, 워드마크 H×2%, 필 배지 H×2.6% |
| 거터(그리드) | W×0.85% (≈9px) — 사진이 붙어 보이지 않을 만큼만 |
| 그림자 | 바닥 타원 opacity 0.12~0.17, blur ≈ ry×0.8 / 드롭 opacity 0.10~0.15 |

색은 **브랜드 1종 + 순백 + 딥블랙 + 보조 회색**만 쓴다. 두 번째 컬러가 필요하면
브랜드 컬러의 명도 변주(`mix`)로 만든다.

## 7. 캡션

`caption.txt`가 자동 생성된다.
- 후킹 한 줄 → 본문 2~3문장(사실·맥락) → 행동 1개 → `▪️기간 / ▪️링크 / ▪️자료 / ▪️글` → 해시태그 5~8
- 링크는 **괄호 없이 단독 줄**로 둔다(괄호의 `)`가 눌려 404가 나는 사고를 막는다).
- 수치·고유명사는 카드와 캡션이 일치해야 한다.

## 8. 파일 지도

```
skills/brand-campaign-cardnews/
  SKILL.md
  VERSION
  schema/campaign.schema.json
  scripts/bc_core.py                 폰트·대비·누끼·그림자·오브젝트 코어
  scripts/render_brand_campaign.py   4타입 렌더러(+caption.txt·layout.json)
  scripts/check_brand_campaign.py    게이트 11종 감사
  scripts/make_contact_sheet.py      컨택트시트
  scripts/run_harness.py             원샷 하네스
  scripts/selftest_gates.py          게이트 자체 시험(일부러 망가뜨린 사본)
  assets/fonts/Pretendard-*.otf      Black/ExtraBold/Bold (OFL 1.1 동봉)
  references/layout-spec.md          4타입 실측 좌표·비율
  references/typography-and-color.md 타이포 스케일·좁힘·색·배지 규칙
  references/cutout-and-photo.md     누끼·그림자·사진 크롭·권리
  references/copy-rules.md           카피 규칙·캡션 양식
  references/quality-gates.md        게이트 정의·임계값·수정 루틴
  examples/archive-tools-6/          실전 샘플(우리 3D 전시관 화면 6장)
```

## 9. 다른 스킬·저장소와의 관계

- `ranking-cardnews` — 순위·카운트다운(1위→N위)이면 그쪽. 이 스킬은 **캠페인 톤**이다.
- `product-guide-cardnews` — 기능·정책을 단계로 설명하는 가이드 덱이면 그쪽(폰 목업 + 콜아웃).
- `changgi/insta-carousel-skill` — 1080×1080 사각 매거진형 캐러셀(HTML·크롬 렌더). 이 스킬은
  같은 저장소의 `references/brand-campaign.md`에서 안내만 하고, 엔진은 여기(ai-dev-toolkit)에 둔다.
- `changgi/ai-dev-toolkit` — `skills/brand-campaign-cardnews/` 가 정본이다(도구 모음 배포용 사본).

## Requirements

- Python 3.10 이상 + Pillow 9 이상 + numpy (이미지 생성에 GPU·API 키·네트워크 불필요)
- 한글 굵은 제목용 Pretendard Black/ExtraBold/Bold OTF — `assets/fonts/`에 동봉(OFL 1.1, 설치 불필요)
- 글리프 검사(G7)는 `fonttools`가 있으면 더 정확하다(없으면 렌더 잉크 유무로 대체 판정)
- 실행 위치: `skills/brand-campaign-cardnews` (스크립트·예제 경로가 이 폴더 기준 상대 경로다)
- 캠페인 사실(수치·기간·링크)은 **사람이 확인해 스펙에 적는다** — 엔진은 수집하지 않는다

## Limitations

- 오브젝트는 **절차 생성 그래픽**(폰 목업·두루마리·문서·카드·책·앱 타일) 또는 우리가 만든
  투명 PNG 누끼만 쓴다. 실사 인물·타사 제품 사진은 권리 확인 없이 넣지 않는다.
- 흰 배경 키아웃(`white_key`)은 배경이 고른 단색일 때만 잘 된다. 복잡한 배경은 미리 누끼를 따서
  투명 PNG로 준비한다.
- 폰트는 Pretendard 범위다. 희귀 한자·이모지는 두부가 될 수 있어 G7이 잡는다.
- 카드 수는 4~10장을 전제로 한다(인스타 캐러셀 최대 10장). 10장을 넘기면 두 세트로 나눈다.
- 게이트는 "규격·대비·겹침·지오메트리"를 본다. **메시지의 설득력과 사실 확인은 사람 몫**이다.

## Troubleshooting

| 오류 (Error) | 원인 (Cause) | 해결 (Solution) |
|---|---|---|
| `G2 안전영역·텍스트 잘림 FAIL` | 제목이 여백을 넘거나 오브젝트가 글자를 덮음 | 줄 길이를 줄이거나 `headline_width`·`display_size` 하향 |
| `G3 대비 FAIL` | 강조색이 너무 밝거나 밴드 배경이 흰색이 아님 | `highlight.color`를 브랜드 원색으로 두면 자동 보정, `photo_ratio` 확인 |
| `G4 누끼 알파·경계 FAIL` | 알파 없는 JPG를 누끼로 지정, 또는 키아웃 tolerance 과소 | `cutout_mode: "white_key"`, `tolerance` 20~40 |
| `G6 겹침 FAIL` | 클러스터가 헤드라인을 침범, 배지가 오브젝트와 겹침 | `baseline`을 올리고 `cluster` 높이 합계를 줄임 |
| `G8 팔레트 FAIL` | 사진 카드에 브랜드 컬러가 하나도 없음 | `brand_corner: true` 또는 배지 추가 |
| `G9 지오메트리 FAIL` | `photo_ratio`/`grid_ratio`가 크거나 `gutter`가 0 | 0.55~0.75 범위로, `gutter` ≥ 0.006 |
| `FileNotFoundError: Pretendard-Black.otf` | 실행 위치가 스킬 폴더가 아님 | `skills/brand-campaign-cardnews`에서 다시 실행 |
| 원샷이 종료코드 1로 멈춤 | 게이트가 결함을 잡았다는 뜻 — 정상 동작 | `gate_report.json`의 `detail`을 읽고 스펙을 고친 뒤 재실행 |
