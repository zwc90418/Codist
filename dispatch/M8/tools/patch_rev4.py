"""DRW-0023 rev4：T02 的 wiring 负例改绑 AC-194/c2（非法占位），并升 revision。"""

from __future__ import annotations

from pathlib import Path

P = Path(r"F:\codist\dispatch\M8\tools\build_drw0023_v3.py")


def main() -> int:
    t = P.read_text(encoding="utf-8")
    t = t.replace('"revision": 3,', '"revision": 4,')
    t = t.replace('"at": "2026-11-23T14:50:00+08:00"', '"at": "2026-11-23T15:20:00+08:00"')
    t = t.replace('(pairs[1][2] if tid == "T01" and len(pairs) > 1',
                  '(pairs[1][2] if tid in ("T01", "T02") and len(pairs) > 1')
    P.write_text(t, encoding="utf-8", newline="")
    compile(t, str(P), "exec")
    print("patched rev4")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
