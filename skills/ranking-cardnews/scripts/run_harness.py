#!/usr/bin/env python3
"""
run_harness.py — TOP-N 랭킹 카드뉴스 하네스 (한 번에 렌더 → 검증 → 시트 → 리포트)

    python3 run_harness.py --spec ranking.json --out ./out
    python3 run_harness.py --spec ranking.json --out ./out --force-art

동작
 1) render_ranking_carousel.py 로 전 장 렌더
 2) check_ranking_carousel.py 로 품질 게이트 9종 실행
 3) 실패가 있으면 HARNESS.md 에 '고칠 항목'과 함께 FAIL 로 기록, 종료코드 1
성공 시 out/ 에 slide_*.png · contact_sheet.jpg · caption.txt · gate_report.json · GATE_REPORT.md
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))


def run(cmd: list[str]) -> tuple[int, str]:
    p = subprocess.run(cmd, capture_output=True, text=True)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def main() -> int:
    ap = argparse.ArgumentParser(description="랭킹 카드뉴스 하네스 실행")
    ap.add_argument("--spec", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--force-art", action="store_true", help="아이템 아트를 다시 생성")
    args = ap.parse_args()

    py = sys.executable
    t0 = time.time()
    if args.force_art:
        os.environ["RANKING_FORCE_ART"] = "1"
    rc, out = run([py, os.path.join(HERE, "render_ranking_carousel.py"), "--spec", args.spec, "--out", args.out])
    print(out)
    if rc != 0:
        print("[harness] 렌더 실패")
        return rc

    rc2, out2 = run([py, os.path.join(HERE, "check_ranking_carousel.py"), "--dir", args.out, "--spec", args.spec])
    print(out2)

    report_path = os.path.join(args.out, "gate_report.json")
    gates = []
    if os.path.exists(report_path):
        gates = json.load(open(report_path, encoding="utf-8")).get("gates", [])
    failed = [g for g in gates if g["status"] == "FAIL"]

    md = ["# HARNESS — TOP-N 랭킹 카드뉴스", "",
          f"- 실행: {time.strftime('%Y-%m-%d %H:%M:%S')}",
          f"- spec: `{os.path.abspath(args.spec)}`",
          f"- 출력: `{os.path.abspath(args.out)}`",
          f"- 결과: **{'PASS' if rc2 == 0 else 'FAIL'}** ({len(gates) - len(failed)}/{len(gates)})",
          f"- 소요: {time.time() - t0:.1f}s", "",
          "## 게이트", "", "| 게이트 | 결과 | 근거 |", "|---|---|---|"]
    for g in gates:
        md.append(f"| {g['gate']} | {g['status']} | {g['detail'].replace('|', '/')} |")
    if failed:
        md += ["", "## 고칠 항목", ""] + [f"- **{g['gate']}** — {g['detail']}" for g in failed]
        md += ["", "수정 → `--force-art`(아트 재생성) 또는 spec 값 조정 후 재실행."]
    md += ["", "## 산출물", "", "- `contact_sheet.jpg` — 전 장 한눈에 보기",
           "- `caption.txt` — 게시 캡션", "- `gate_report.json` / `GATE_REPORT.md` — 수치 리포트",
           "- `debug/` — 대비 측정용 under_*.png, 그림자 레이어 shadow_*.png"]
    with open(os.path.join(args.out, "HARNESS.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print(f"[harness] {'PASS' if rc2 == 0 else 'FAIL'} · {time.time() - t0:.1f}s → {os.path.join(args.out, 'HARNESS.md')}")
    return rc2


if __name__ == "__main__":
    raise SystemExit(main())
