"""DRW-0023 rev2：按 T01 的 propose(repair) 改两处（c3 的交接归属、W-01/W-02 的负例），并升 revision。"""

from __future__ import annotations

from pathlib import Path

P = Path(r"F:\codist\dispatch\M8\tools\build_drw0023_v3.py")


def main() -> int:
    t = P.read_text(encoding="utf-8")

    # ① 负例：T01 的两条 wiring 用 AC-193/c2（拒绝无效配置），不再用 c6（旧布局只读，退出 0）。
    t = t.replace('"negative": {"cmd": pairs[-1][2], "expect_exit": 0,',
                  '"negative": {"cmd": (pairs[1][2] if tid == "T01" and len(pairs) > 1\n'
                  '                                        else pairs[-1][2]), "expect_exit": 0,')

    # ② revision 升到 2。
    t = t.replace('"revision": 1,', '"revision": 2,')
    t = t.replace('"at": "2026-11-23T13:30:00+08:00"', '"at": "2026-11-23T14:20:00+08:00"')

    P.write_text(t, encoding="utf-8", newline="")
    compile(t, str(P), "exec")
    print("patched rev2")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
