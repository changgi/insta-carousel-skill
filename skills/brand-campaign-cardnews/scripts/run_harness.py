#!/usr/bin/env python3
"""
run_harness.py — 브랜드 캠페인 카드뉴스 하네스 (렌더 → 감사 → 시트 → 리포트)

    python3 scripts/run_harness.py --spec examples/archive-tools-6/campaign.json --out ./out
    python3 scripts/run_harness.py --spec c.yaml --out ./out --size 1080x1080

동작
 1) render_brand_campaign.py 로 전 장 렌더(layout.json·caption.txt 포함)
 2) make_contact_sheet.py 로 contact_sheet.jpg
 3) check_brand_campaign.py 로 게이트 11종 감사
 4) 결과를 HARNESS.md 로 남기고, FAIL 이면 종료코드 1 (고칠 항목까지 적는다)

산출물: slide_*.png · contact_sheet.jpg · caption.txt · layout.json ·
        gate_report.json · GATE_REPORT.md · HARNESS.md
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
    ap = argparse.ArgumentParser(description="브랜드 캠페인 카드뉴스 하네스")
    ap.add_argument("--spec", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--size", default=None, help="WxH (기본: 스펙의 size)")
    ap.add_argument("--expect", type=int, default=None, help="기대 장수")
    ap.add_argument("--allow-soft", action="store_true", help="대비 실패를 경고로")
    args = ap.parse_args()

    py = sys.executable
    t0 = time.time()

    render_cmd = [py, os.path.join(HERE, "render_brand_campaign.py"), "--spec", args.spec, "--out", args.out]
    if args.size:
        render_cmd += ["--size", args.size]
    if args.expect:
        render_cmd += ["--expect", str(args.expect)]
    rc, out = run(render_cmd)
    print(out.strip())
    if rc != 0:
        print("[harness] 렌더 실패 — 위 오류를 고친 뒤 다시 실행하세요")
        return rc

    rc_sheet, out_sheet = run([py, os.path.join(HERE, "make_contact_sheet.py"), "--dir", args.out])
    print(out_sheet.strip())

    check_cmd = [py, os.path.join(HERE, "check_brand_campaign.py"), "--dir", args.out]
    if args.allow_soft:
        check_cmd.append("--allow-soft")
    rc2, out2 = run(check_cmd)
    print(out2.strip())

    gates = {}
    rp = os.path.join(args.out, "gate_report.json")
    if os.path.exists(rp):
        gates = json.load(open(rp, encoding="utf-8")).get("gates", {})
    failed = [k for k, v in gates.items() if not v.get("pass")]

    md = ["# HARNESS — 브랜드 캠페인 카드뉴스", "",
          f"- 실행: {time.strftime('%Y-%m-%d %H:%M:%S')}",
          f"- spec: `{os.path.abspath(args.spec)}`",
          f"- 출력: `{os.path.abspath(args.out)}`",
          f"- 결과: **{'PASS' if rc2 == 0 else 'FAIL'}** ({len(gates) - len(failed)}/{len(gates)})",
          f"- 소요: {time.time() - t0:.1f}s", "",
          "## 게이트", "", "| 게이트 | 결과 | 근거 |", "|---|---|---|"]
    for k, v in gates.items():
        mark = "PASS" if v.get("pass") and not v.get("warn") else ("WARN" if v.get("pass") else "FAIL")
        md.append(f"| {k} | {mark} | {str(v.get('detail', '')).replace('|', '/')} |")
    if failed:
        md += ["", "## 고칠 항목", ""] + [f"- **{k}** — {gates[k].get('detail')}" for k in failed]
        md += ["", "spec 값을 고치거나(카피 길이·밴드 비율·오브젝트 크기) 다시 렌더한 뒤 재실행한다."]
    if rc_sheet != 0:
        md += ["", "## 경고", "", "- contact_sheet 생성 실패"]
    md += ["", "## 산출물", "",
           "- `slide_*.png` — 카드 원본", "- `contact_sheet.jpg` — 전 장 한눈에 보기",
           "- `caption.txt` — 게시 캡션", "- `layout.json` — 텍스트 잉크 박스·오브젝트 박스 계약서",
           "- `gate_report.json` / `GATE_REPORT.md` — 게이트 수치 리포트"]
    with open(os.path.join(args.out, "HARNESS.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print(f"[harness] {'PASS' if rc2 == 0 else 'FAIL'} · {time.time() - t0:.1f}s → "
          f"{os.path.join(args.out, 'HARNESS.md')}")
    return rc2


if __name__ == "__main__":
    raise SystemExit(main())
