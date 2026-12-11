# examples — archive-tools-6 (실전 샘플)

archive-tools 3D 전시관 《사람의 서랍》 캠페인 6장. 네 타입을 모두 쓰는 기준 덱이다.

```
campaign.json          스펙(카드 6 · 캡션)
assets/shot_*.png      전시 화면 캡처 — 상·하단 브라우저 크롬을 잘라 1200px로 줄임
assets/*_portrait.png  분할 카드용 세로 크롭(1.05~1.25 비율)
assets/screen_vitrine.png  폰 목업에 넣는 세로 화면 캡처
```

```bash
cd skills/brand-campaign-cardnews
python3 scripts/run_harness.py --spec examples/archive-tools-6/campaign.json --out ../../deliverables/<name>
```

## 카드별로 배우는 것

| 카드 | 타입 | 포인트 |
|---|---|---|
| 1 | `cover_cutout` | `object.zone`으로 누끼 자리(오른쪽 46~97%)를 잡고, 제목 잉크 오른쪽 끝 + 2%W만큼 띄운다. `speed_lines`는 제목 왼쪽에만 |
| 2 | `showcase_pill` | `cluster_gap -0.26`으로 겹쳐 세우고 `lift`로 살짝 띄운다 — 겹침이 곧 밀도다 |
| 3 | `split_photo` | 세로 크롭(1.25) → 밴드 0.70. 캡처의 내비게이션 바가 밴드 경계에 걸리지 않게 잘라 둔다 |
| 4 | `grid_collage` | 6장 각각에 `zoom 1.15` — 칸이 작아 UI 글씨가 뭉개지지 않게 디테일만 남긴다 |
| 5 | `split_photo` | 강조어 `복원`만 브랜드 컬러(대비 6.7:1) |
| 6 | `showcase_pill` | 마무리 카드 — 오브젝트 3개로 줄이고 행동 하나만 남긴다 |

## 자산 교체

`assets/`를 우리 캡처·사진으로 바꾸고 `campaign.json`의 경로만 고치면 된다.
다른 브랜드는 `palette.brand`·`brand`만 바꾼다(밝은 색이면 배지 글자 대비를 엔진이 보정).
