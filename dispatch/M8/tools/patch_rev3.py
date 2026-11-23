"""DRW-0023 rev3：把 T01 实际改到的 channel_probe.py / review_channel.py 补进 modified（越界改动的处置）。"""

from __future__ import annotations

from pathlib import Path

P = Path(r"F:\codist\dispatch\M8\tools\build_drw0023_v3.py")


def main() -> int:
    t = P.read_text(encoding="utf-8")
    t = t.replace('"revision": 2,', '"revision": 3,')
    t = t.replace('"at": "2026-11-23T14:20:00+08:00"', '"at": "2026-11-23T14:50:00+08:00"')
    t = t.replace(
        '        "modified": [{"path": "src/codist/review.py", "fields": [],',
        '        "modified": [{"path": "src/codist/channel_probe.py", "fields": [],\n'
        '                      "reason": "T01 增 WorkerPlanMissing 子类，让「没有 plan」与「配置非法」可区分（REQ-167/AC-193）"},\n'
        '                     {"path": "src/codist/review_channel.py", "fields": [],\n'
        '                      "reason": "T01 把自审轮次拒绝接进通道调用前的路径（REQ-167/AC-193/c3）"},\n'
        '                     {"path": "src/codist/review.py", "fields": [],')
    P.write_text(t, encoding="utf-8", newline="")
    compile(t, str(P), "exec")
    print("patched rev3")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
