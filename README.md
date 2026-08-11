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

## 특징

- **발굴조사 내장** (`references/discovery.md`) — 표기 변형 병렬 투입 · 교차검색 ·
  **인접 채굴**(식별번호 ±5~15) · 공개상태 🟢🟡🔴 3단계 실검색 판정 · "제목만 믿으면 틀린다" 메타데이터 검증
- **실물 이미지 소싱** (`references/image-sourcing.md`) — 위키미디어 Commons API,
  archive.org `.thumbs` 프레임 추출(ffmpeg 불요), 헤드리스 크롬 카탈로그 캡처,
  라이선스 4단계 판정표, **이미지별 출처 대장(sources.txt)**
- **검증된 디자인 시스템** (`assets/card_styles.html` + `references/layouts.md`) —
  고대비 팔레트, 파노라마 필름스트립·부채꼴 스택·지도 여정·인물 카드·빅넘버,
  하단 안전영역으로 텍스트 겹침 구조적 방지
- **원커맨드 렌더러** (`scripts/make_carousel.py`) — `{{img:...}}` 토큰 base64 임베드
  → 카드 분리 → Chrome/Edge 헤드리스 캡처 → 크기 검증. `--only`(부분 재렌더) ·
  `--expect N`(장수 보증) · `--size 1080x1350`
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

## 렌더러 단독 사용

스킬 없이 스크립트만 써도 됩니다:
```bash
python scripts/make_carousel.py template.html --outdir out --expect 8
```

## 실전 검증

8·15 광복 81주년 시리즈 등 **캐러셀 12종·250+장** 제작으로 다듬어진 워크플로입니다.
반복 결함(하단 텍스트 겹침·세로 넘침·부정확한 출처)의 해법이 스킬에 규칙으로 박제되어 있습니다.

## License

MIT — 단, 이 스킬로 만든 콘텐츠에 쓰는 **이미지의 라이선스는 별개**입니다.
스킬이 안내하는 출처·권리 확인 절차를 따라 주세요.
