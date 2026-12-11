# insta-carousel — 발굴조사 → 인스타 캐러셀 카드뉴스 스킬

Claude Code / Claude용 **Agent Skill**. 한 문장이면 됩니다:

> "○○ 관련 기록 찾아서 캐러셀 8장으로 만들어줘"

그러면 이 스킬이 **발굴조사 → 실물 이미지 소싱(라이선스 판정) → 서사 설계 → 카드 디자인
→ 헤드리스 크롬 PNG 렌더링 → 육안 검수 → 후킹형 캡션·해시태그**까지 한 번에 수행합니다.

*An agent skill that turns one sentence — "find records about X and make a carousel" — into
research-backed 1080×1080 Instagram card news: archival discovery, licensed image sourcing,
design, headless-Chrome PNG rendering, visual QA, and a hooking caption.*

| | | |
|---|---|---|
| ![cover](docs/showcase_01_cover.png) | ![pano](docs/showcase_02_pano.png) | ![map](docs/showcase_03_map.png) |

▶ **[웹에서 실제 출력 8장을 넘겨 보기 → changgi.github.io/insta-carousel-skill](https://changgi.github.io/insta-carousel-skill/)**
슬라이드 넘기기 · **실전 예시 프리셋 갤러리(실제 렌더 표지 7종)** · **브라우저 내 실시간 빌더(프리셋 7종 · KO/EN)** · **1클릭 브랜드 컬러·톤 프리셋 4종** · **📦 원클릭 풀패키지 `.zip`(PNG + 기획안 `.doc` + 캡션·3채널 + 발행 `.ics` + README)** · **전 슬라이드 1080×1080 PNG/ZIP 내보내기** · **실시간 자가진단 배지(대비·여백·글자수)** · **전체 슬라이드 문구·캡션 CSV(UTF-8 BOM)** · **SNS 캡션·해시태그 자동 생성(1클릭 복사)** · **3채널 원고 변환(인스타·링크드인·블로그)** · **발행 일정 `.ics`** · **카드뉴스 제작·게시 기획안 `.doc`** · JSON 스펙 확인 · 설치 가이드가 한 페이지에 있습니다.

## 형제 스킬 — ranking-cardnews (4:5 TOP-N 랭킹)

`"○○ TOP 7 카드뉴스"`처럼 **순위를 N위→1위로 카운트다운**하는 4:5(1080×1350) 카드뉴스는
[`skills/ranking-cardnews/`](skills/ranking-cardnews/SKILL.md) 가 담당합니다.
표지 콜라주 + 포인트 컬러 하이라이트 + 순위 슬라이드 + 인스타 캡션을 렌더하고,
**품질 게이트 9종**(해상도·장수·WCAG 대비·누끼 알파·드롭섀도·텍스트 겹침·글리프·캡션 5요소·contact sheet)을
자동 검증합니다. 실전 샘플: `skills/ranking-cardnews/examples/ai-apps-top7/` (2026-10 와이즈앱·리테일 MAU TOP 7, 9/9 PASS).

## 특징

- **발굴조사 내장** (`references/discovery.md`) — 표기 변형 병렬 투입 · 교차검색 ·
  **인접 채굴**(식별번호 ±5~15) · 공개상태 🟢🟡🔴 3단계 실검색 판정 · "제목만 믿으면 틀린다" 메타데이터 검증
- **실물 이미지 소싱** (`references/image-sourcing.md`) — 위키미디어 Commons API,
  archive.org `.thumbs` 프레임 추출(ffmpeg 불요), 헤드리스 크롬 카탈로그 캡처,
  라이선스 4단계 판정표, **이미지별 출처 대장(sources.txt)**
- **검증된 디자인 시스템** (`assets/card_styles.html` + `references/layouts.md`) —
  고대비 팔레트, 파노라마 필름스트립·부채꼴 스택·지도 여정·인물 카드·빅넘버,
  하단 안전영역으로 텍스트 겹침 구조적 방지
- **캠페인 톤은 형제 스킬** (`skills/brand-campaign-cardnews/`) — 흰 바탕·누끼·키네틱
  타이포의 브랜드 캠페인 카드(4:5·1:1)는 그쪽 엔진이 만듭니다. 고르는 기준과 한 피드에
  섞는 규칙은 `references/brand-campaign.md`
- **원커맨드 렌더러** (`scripts/make_carousel.py`) — `{{img:...}}` 토큰 base64 임베드
  → 카드 분리 → Chrome/Edge 헤드리스 캡처 → 크기 검증. `--only`(부분 재렌더) ·
  `--expect N`(장수 보증) · `--size 1080x1350` · `--no-sandbox`(컨테이너·CI)
- **JSON 스펙 빌더** (`scripts/build_carousel.py`) — HTML을 손으로 쓰지 않고
  `carousel.json` 하나로 8장을 조립. 렌더 전 `--check`가 장수·필수 필드·텍스트 예산·
  출처 누락을 잡아냅니다 (`schema/carousel.schema.json`)
- **🖼️ 실전 예시 프리셋 갤러리** (페이지 02번 섹션) — 실제 프로젝트 **7종 49장**의 표지를
  1080×1080 PNG로 렌더해 그대로 줄여 겁니다. 카드마다 세트 이름·한줄 훅·장수·아키타입 수가
  보이고, **「이 예시로 시작 →」**을 누르면 그 세트가 빌더에 올라오면서 해당 섹션으로 이동합니다.
  표지·해시태그·출처까지 실제 프리셋 값을 쓰므로 빈 템플릿에서 시작하지 않아도 됩니다
- **브라우저 내 실시간 빌더** (페이지 03번 섹션) — 프로젝트 프리셋 **7종**을 불러와
  아키타입·제목·리드·강조 수치를 고치면 1080×1080 프리뷰가 즉시 바뀌고, 리드 140자
  예산을 바로 경고합니다. 완성된 `carousel.json` · `caption.txt` · `sources.txt`를
  복사·다운로드하면 그대로 `build_carousel.py`에 넣을 수 있습니다(외부 CDN 0)
- **🎨 1클릭 브랜드 컬러·톤 프리셋 4종** — 빌더 상단에서 **공공 아카이브 네이비 ·
  기록유산 한지 베이지 · 금융·핀테크 다크골드 · 에디토리얼 모노** 중 하나를 누르면
  전체 슬라이드 팔레트가 즉시 바뀝니다. HTML 프리뷰·캔버스 PNG·WCAG 대비 진단이 같은
  토큰을 쓰기 때문에 명도 대비가 다시 계산되고, 내려받는 PNG와 `carousel.json`의
  `theme` 블록도 같은 색으로 나옵니다. 사진 위 카드(커버·CTA)는 자동으로 밝은 글자로
  전환되고, 밝은 테마는 사진 톤 필터(세피아·그레이스케일)까지 함께 바뀝니다
- **전 슬라이드 1080×1080 PNG · ZIP 내보내기** — 빌더의 프리뷰(표지~마무리)를 **실제
  1080×1080 캔버스에 다시 그려** 개별 PNG 또는 ZIP 한 묶음으로 내려받습니다. 압축 없이
  묶은 ZIP에는 PNG와 함께 `carousel.json` · `caption.txt` · `sources.txt` · `copy.csv`도
  들어가고, 내보낸 카드는 썸네일로 확인한 뒤 개별 저장할 수 있습니다. 이미지·폰트·문구는
  브라우저 안에서만 처리되어 **외부 전송 0**(Canvas 2D, 외부 라이브러리 0)
- **📥 전체 슬라이드 문구·캡션 CSV (UTF-8 BOM)** — 카드 번호·레이아웃·제목·본문·출처에
  게시용 카드 캡션·해시태그·전체 게시 캡션을 더한 8열 표를 **엑셀에서 한글이 깨지지 않는
  UTF-8 BOM CSV**(CRLF, 셀 안 줄바꿈도 CRLF)로 이 브라우저에서 만듭니다. 캡션 열은
  실제 캡션 엔진이 쓰는 그 줄(표지 후킹 / 중간 요약 / 마무리)이고, 해시태그와 전체
  캡션은 표지 행에만 들어갑니다. 결재·검토용 문구 대장을 따로 만들 필요가 없습니다
- **KO / EN 문구 전환** — 프리셋 7종의 카드 문구·브랜드·캡션·출처가 한국어/영어 두 벌로
  들어 있고, 빌더 UI 라벨·진단 문구·내보내는 JSON/캡션/출처도 같은 언어로 따라갑니다.
  영어 카드뉴스를 같은 화면에서 바로 뽑아낼 수 있습니다
- **📣 SNS 캡션 · 해시태그 자동 생성** — 빌더에서 지금 편집/선택한 프리셋(7종 49장,
  KO/EN)의 카드 문구로 인스타그램 게시용 본문(훅 → 핵심 3~4개 → 출처 → 브랜드)을
  다시 조립하고, 프리셋 태그에서 **10~15개**를 골라 중복을 지웁니다. `본문 + 태그` /
  `본문` / `해시태그` 세 보기 + 1클릭 복사(본문만·태그만 따로도). 2,200자 한도를 넘으면
  배지가 즉시 경고합니다
- **📑 카드뉴스 제작·게시 기획안 (.doc)** — 공공기관 담당자가 내부 결재·검토에 바로 쓰는
  **A4 공문서형 `.doc`**(HTML 기반, UTF-8 BOM, 로컬 Blob 생성, Word에서 바로 열림). 개요 · 슬라이드별
  문구 표(표지~마무리) · 게시 캡션·해시태그 · 카드별 자동 검수 결과(WCAG 2.1 AA 명도
  대비·등급·제목 줄수·밀도·안전여백) · 10항목 체크리스트 · 담당·검토·결재란. 검수 수치는
  빌더의 진단 엔진과 같은 값이라 미리보기와 문서가 어긋나지 않고, `미리보기`로 A4 모양을
  먼저 확인할 수 있습니다
- **📮 3채널 원고 자동 변환 — 인스타 · 링크드인 · 블로그** — 같은 카드 문구 하나로 세 채널
  글을 동시에 만듭니다. ① **인스타그램** 캐러셀 캡션+해시태그(게시 세트와 같은 캡션 엔진,
  태그 15 + 첫 댓글 태그 15) ② **링크드인** 전문가 포스트(첫 두 줄 후킹 · 번호 목록 ·
  출처 · 태그 5) 또는 500자로 줄인 **스레드**판 ③ **네이버 블로그·뉴스레터** 요약글
  (`[카드뉴스]` 제목 + ■ 소제목별 본문 + 출처 + 태그 10). 채널별 글자 한도
  (2,200 / 3,000 / 500자)를 넘으면 배지가 경고하고, 채널별 복사·`.txt` 내려받기와
  3채널 한 번에 복사가 있습니다. KO/EN 모두 지원, 변환은 브라우저 안에서(외부 전송 0B)
- **🗓 발행 일정 캘린더 (.ics)** — 시작일·발행 시간·주기(주 1회/주 2회/주 3회/격주/매일)·
  편수를 고르면 **RFC 5545 표준 `.ics`**를 만듭니다. UTF-8 · CRLF · 75옥텟 폴딩,
  `VTIMEZONE Asia/Seoul`(KST), 편마다 `VALARM`(게시 30분 전 + 하루 전 검수), 일정 설명에는
  표지·핵심 카드·출처·준비 순서가 들어갑니다. UID가 날짜 기반이라 다시 받아도 중복되지 않고
  갱신되며, 애플 캘린더·구글 캘린더·아웃룩에서 바로 열립니다
- **가독성·여백·대비 자동 진단** — 카드마다 ① 제목 줄바꿈·글자수 ② 본문 밀도(글자 예산·세로
  넘침) ③ 배경-글자 명도 대비(WCAG 2.1 AA, 사진 위에서는 글자 뒤 픽셀을 직접 샘플링)
  ④ 안전여백(하단 150px·좌우 60px·브랜드 겹침)을 실시간 계산해 통과/주의/위험 배지로
  보여 줍니다. 카드별 칩으로 덱 전체를 한눈에 훑고, '안전영역 겹쳐 보기'로 150px 경계를
  카드 위에 직접 확인합니다
- **⚡ 실시간 자가진단 배지** — 카드 아래 한 줄에 **대비(AA/AAA)·여백(침범 px)·글자수(밀도 %·자)·
  제목 줄수·출처 표기** 5개 배지가 붙고, 지금 고치는 글자를 칠 때마다 다시 잽니다.
  **5/5 통과** 점수도 함께 보여서, 내보내기 전에 무엇이 걸리는지 한눈에 확인합니다
- **📦 원클릭 풀패키지 `.zip`** — 「풀패키지 .zip」 버튼 하나로 발행 준비를 끝냅니다:
  `png/`(1080×1080 전 장) · `plan/`(**A4 기획안 `.doc`**) · `copy/`(caption · sources · CSV ·
  **인스타·링크드인·스레드·블로그 4벌**) · `schedule/`(**발행 `.ics`**) · `carousel.json` ·
  **`README.txt`**(구성·올리는 순서·자동 검수 요약·재렌더 명령). 폴더로 나뉘어 압축 없이 저장되고,
  기획안·원고·일정은 빌더의 진단·캡션 엔진과 **같은 값**을 써서 서로 어긋나지 않습니다
- **규격 검증기** (`scripts/verify_output.py`) — 1080×1080 픽셀·장수·빈 카드·중복 카드·
  캡션/출처 동반 여부를 한 번에 확인
- **후킹형 캡션 가이드** (`references/copywriting.md`) — 한 줄 한 호흡 리듬, 훅 공식 4종, 표준 출처 표기

## 설치

**방법 1 — Claude에서 바로**: [`insta-carousel.skill`](insta-carousel.skill) 파일을 Claude 대화에
첨부하면 카드에 **Save skill** 버튼이 뜹니다.

**방법 2 — Claude Code 프로젝트 스킬**:
```bash
git clone https://github.com/changgi/insta-carousel-skill 내프로젝트/.claude/skills/insta-carousel
```

**방법 3 — 플러그인으로**: [korea-archive-marketplace](https://github.com/changgi/korea-archive-marketplace)의
`korea-archive` 플러그인(v1.13+)에 아카이브 검색 MCP 도구 20종과 함께 포함되어 있습니다.

의존성: Python 3 + Pillow, Chrome 또는 Edge.

## JSON 스펙으로 만들기 (권장)

카드 HTML을 직접 쓰지 않아도 됩니다. 스펙 한 파일이면 8장이 나옵니다.

```bash
# 1) 스펙 검사 — 넘침·누락을 렌더 전에 잡는다
python scripts/build_carousel.py examples/sample_carousel.json --check

# 2) 카드 HTML 생성 + PNG 렌더 (8장 보증)
python scripts/build_carousel.py examples/sample_carousel.json --outdir out

# 3) 규격 검증 — 1080×1080 · 장수 · 빈 카드 · 중복
python scripts/verify_output.py out/png --expect 8
```

```json
{
  "brand": "기록발굴 프로젝트",
  "slides": [
    { "layout": "cover", "kicker": "8·15 광복 81주년", "title": ["이 필름을 본 한국인은", "거의 없다"],
      "accent": "last", "lead": "**111-ADC-5280**에서 방금 꺼낸 장면.",
      "image": "images/cover.jpg", "credit": "출처: 미국 NARA RG 111, 111-ADC-5280 (퍼블릭 도메인)" },
    { "layout": "panorama", "title": "한 캔에서 나온 세 컷", "images": ["a.jpg","b.jpg","c.jpg"] }
  ]
}
```

| layout | 쓰임 |
|---|---|
| `cover` | 실물 이미지 + 2줄 훅 + 도장 |
| `photo` `duo` `panorama` | 증거 이미지 1·2·3컷 |
| `bignum` `timeline` `tiers` `list` | 숫자·연도·3단계·기록 목록 |
| `quote` `fan` `cta` | 인용 박스·부채꼴 스택·행동 유도 |

전체 필드는 [`schema/carousel.schema.json`](schema/carousel.schema.json),
실제 8장 예시는 [`examples/sample_carousel.json`](examples/sample_carousel.json)에 있습니다.
샘플의 렌더 결과(PNG 8장)는 [`docs/preview/`](docs/preview/)에 커밋되어 있습니다.

## 브라우저에서 풀패키지로 바로 내보내기

[스킬 페이지](https://changgi.github.io/insta-carousel-skill/) 03번 섹션의 빌더에서
프리셋을 골라 문구를 고친 뒤 **📦 풀패키지 .zip** 버튼을 누릅니다.

- **📦 풀패키지 .zip** — `png/`(1080×1080 전 장) · `plan/카드뉴스_기획안_….doc` ·
  `copy/`(caption.txt · sources.txt · copy.csv · instagram.txt · linkedin.txt · threads.txt ·
  blog.txt) · `schedule/카드뉴스_발행일정_….ics` · `carousel.json` · `README.txt`를
  한 번에 받습니다. README에는 구성·올리는 순서·이 세트의 자동 검수 요약이 들어 있습니다
- **ZIP 한 번에 받기** — PNG와 `carousel.json` · `caption.txt` · `sources.txt` · `copy.csv`만
  간단히 묶습니다
- **현재 카드 PNG / 개별 PNG 모두** — 한 장만, 또는 파일을 하나씩 따로 내려받습니다
- 파일명 접두어는 입력칸에서 바꿀 수 있습니다(`my-deck_03_list.png`처럼 저장)
- 내보낸 카드는 패널 썸네일로 바로 확인하고, 각 썸네일의 **저장**으로 개별 보관할 수 있습니다
- **KO / EN 토글** — 같은 레이아웃·같은 수치로 카드 문구를 영어판으로 바꿔 뽑습니다

렌더는 미리보기와 같은 좌표·여백·글자 크기를 쓰는 **Canvas 2D** 위에서 일어납니다.
서버·CDN·외부 라이브러리가 없고 네트워크 요청도 보내지 않습니다.

## 렌더러 단독 사용

스킬 없이 스크립트만 써도 됩니다:
```bash
python scripts/make_carousel.py template.html --outdir out --expect 8
```

컨테이너·CI에서 Chrome 샌드박스 오류가 나면 `--no-sandbox`(또는 `CHROME_NO_SANDBOX=1`)를 붙입니다.

## 실전 검증

8·15 광복 81주년 시리즈 등 **캐러셀 12종·250+장** 제작으로 다듬어진 워크플로입니다.
반복 결함(하단 텍스트 겹침·세로 넘침·부정확한 출처)의 해법이 스킬에 규칙으로 박제되어 있습니다.

## 함께 쓰는 스킬 — product-guide-cardnews

정사각 8~10장 캐러셀이 이 저장소의 `insta-carousel`이라면, **제품·기능·정책 안내**는
`skills/product-guide-cardnews`가 맡습니다(4:5, 1080×1350).

| | insta-carousel | product-guide-cardnews |
|---|---|---|
| 비율 | 1080×1080 | 1080×1350 (4:5) |
| 주제 | 발굴·서사·홍보 | 제품 업데이트·사용법·정책 |
| 화면 | 실물 이미지 중심 | **iPhone UI 목업 + 하이라이트 콜아웃** |
| 검증 | `verify_output.py` (규격) | `check_guide_carousel.py` (R1~R8: 대비·안전영역·콜아웃 정합·푸터) |

```bash
cd skills/product-guide-cardnews
bash harness/run.sh deck.json out      # 렌더 → 게이트 → 컨택트시트 → 캡션
```

## 함께 쓰는 스킬 — brand-campaign-cardnews (브랜드 캠페인 카드)

발굴·서사가 아니라 **브랜드 캠페인 톤**(순백 위 누끼 + 굵고 좁은 검정 타이포 + 브랜드 컬러
한 점)이 필요하면 `skills/brand-campaign-cardnews`가 맡습니다(4:5 1080×1350 · 1:1 1080×1080).

| | insta-carousel | brand-campaign-cardnews |
|---|---|---|
| 비율·장수 | 1080×1080, 6~10장 | 1080×1350·1080×1080, 4~6장 |
| 인상 | 매거진 — 실물 이미지·서사 | 캠페인 — 누끼·키네틱 타이포·브랜드 1색 |
| 레이아웃 | 파노라마·스택·지도 등 11종 | `cover_cutout`·`showcase_pill`·`split_photo`·`grid_collage` 4종 |
| 검증 | `verify_output.py` (규격) | `check_brand_campaign.py` (게이트 11종) + `selftest_gates.py` |

```bash
cd skills/brand-campaign-cardnews
python3 scripts/run_harness.py --spec examples/archive-tools-6/campaign.json --out ../../deliverables/<name>
```

실전 샘플: `skills/brand-campaign-cardnews/examples/archive-tools-6/` (우리 3D 전시관 화면 6장,
게이트 11/11 PASS).

## License

MIT — 단, 이 스킬로 만든 콘텐츠에 쓰는 **이미지의 라이선스는 별개**입니다.
스킬이 안내하는 출처·권리 확인 절차를 따라 주세요.
