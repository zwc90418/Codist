"""把被 PowerShell 单引号写进去的字面 `r`n 还原成真换行。"""

from __future__ import annotations

from pathlib import Path

P = Path(r"F:\codist\dispatch\M8\tools\build_drw0023_v3.py")


def main() -> int:
    t = P.read_text(encoding="utf-8")
    before = t.count("`r`n")
    t = t.replace("`r`n", "\r\n")
    P.write_text(t, encoding="utf-8", newline="")
    print(f"replaced {before} literal escapes")
    compile(t, str(P), "exec")
    print("compiles ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
