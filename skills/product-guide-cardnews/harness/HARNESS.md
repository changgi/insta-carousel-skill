# HARNESS — 가이드 카드뉴스 제작 파이프라인

```
deck.json ──render──▶ deck.html ──chromium──▶ slides/NN.png(1080×1350)
      │                                   │
      └──capture_ui.py──▶ screens/*.png + *.json(정규화 앵커)
                                          ▼
                              check_guide_carousel.py ──▶ gate_report.md / .json
                                                      ──▶ contact_sheet.jpg
                 caption ──▶ captions.md (인스타·페북)
```

## 실행

```bash
bash harness/run.sh deck.json out            # 전 과정, 게이트 실패 시 종료코드 1
bash harness/run.sh deck.json out --only 3   # 3장만 다시 렌더
python scripts/check_guide_carousel.py --self-test   # 게이트가 고장을 잡는지 확인
```

## 스테이지

| 단계 | 도구 | 실패 시 |
|---|---|---|
| 검증 | `validate_deck()` (render 내부) | 필수 키·슬라이드 수·콜아웃 대상·이미지 경로 오류를 목록으로 출력, exit 2 |
| 렌더 | `render_guide_carousel.py` | HTML은 남고, 실패한 슬라이드 번호를 알려 줌 |
| 게이트 | `check_guide_carousel.py` | `gate_report.md`에 코드별 위반 목록, exit 1 |
| 시트 | 동일 | `contact_sheet.jpg` — 4열, 슬라이드 번호·타입 라벨 |
| 캡션 | `render --caption` | `caption` 블록이 없으면 헤더만 |

## 게이트 판정 기준

| 코드 | 통과 조건 |
|---|---|
| R1 | 모든 PNG·DOM 슬라이드가 1080×1350, 장수 일치 |
| R2 | 모든 텍스트 런이 WCAG 4.5:1(큰 글자 3:1) 이상 |
| R3 | 텍스트·블록·기기 프레임이 여백 72/64/48px 안 |
| R4 | 클리핑 컨테이너의 넘침 0, 목업 화면 넘침 0, 캔버스 밖 0 |
| R5 | 400/500/700/800 로드 + 한글 글리프 적용(대체 폰트 폭과 다름) |
| R6 | 콜아웃이 대상의 99% 이상을 덮고, 기기 프레임 ±8px 안 |
| R7 | 푸터 배지·시리즈·화살표 위치 편차 ≤1px, 문구 동일, 표시 여부 일치 |
| R8 | 표지 흰 배경 + 속 빈 아웃라인, 본문 브랜드 컬러, 아이콘 안전영역 |

## CI로 옮길 때

```yaml
- run: pip install playwright pillow && python -m playwright install chromium
- run: bash skills/product-guide-cardnews/harness/run.sh decks/release.deck.json out
```

- 실패 시 `out/gate_report.md`를 아티팩트로 올리면 어느 슬라이드의 무엇이 기준을 넘었는지 바로 보인다.
- 폰트가 없는 러너에서는 R5가 FAIL한다. `fonts-noto-cjk`를 설치하거나 레포에 폰트를 동봉한다.
- 렌더는 슬라이드당 약 0.3초(8장 ≈ 3초), 게이트는 2~3초다.

## 게이트를 고칠 때

1. `--self-test`가 6개 케이스 모두 PASS인지 확인한다(저대비·푸터 문구·콜아웃·넘침·안전영역·팔레트·해상도).
2. 검사를 추가하면 `CODES`와 `evaluate()`에 함께 넣고, `report_md()`의 근거 열도 채운다.
3. 게이트를 느슨하게 만들어 통과시키지 않는다. 통과하지 못하면 덱을 고친다.
