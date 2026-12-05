"""把 DRW-0025 草稿的上游 pin 升到 PRD rev40 / ARCH rev34，产出 drawings/DRW-0025.md。

只换 pin（7 处 `"rev": 39`、1 处 `"revision": 33`、两组 hash 共 10 处、正文表格两行），
其余字节逐字保留；写盘后再回报各处计数，便于复核。
"""

from __future__ import annotations

import io
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "dispatch" / "M9" / "DRAW-M9A" / "DRW-0025.draft.md"
DST = ROOT / "drawings" / "DRW-0025.md"

OLD_PRD = "35fdee149a2f34a0ed4dcf5a24304a11c84e0f8be1a88ea739973743eb84f1b5"
NEW_PRD = "54fae0aff72f32e36cdd1bfa88491ec106980b3c5c6408368ec4cfddf70284cd"
OLD_ARCH = "a9ee91d312f1e7609ed16d94ad9cba28e287dcbe7f42dac2fe3fa34fc75c11c1"
NEW_ARCH = "4e52872e85b0e2cec0f5ed558eddd61a0578dc96e8cb9a4c3964424382a7438b"


def main() -> int:
    text = SRC.read_text(encoding="utf-8")
    before = {
        "rev39": text.count('"rev": 39'),
        "revision33": text.count('"revision": 33'),
        "old_prd": text.count(OLD_PRD),
        "old_arch": text.count(OLD_ARCH),
        "prose_rev39": text.count("rev39（"),
        "prose_rev33": text.count("rev33（"),
    }
    assert before == {"rev39": 7, "revision33": 1, "old_prd": 8, "old_arch": 2,
                      "prose_rev39": 1, "prose_rev33": 1}, before

    text = text.replace('"rev": 39', '"rev": 40')
    text = text.replace('"revision": 33', '"revision": 34')
    text = text.replace(OLD_PRD, NEW_PRD)
    text = text.replace(OLD_ARCH, NEW_ARCH)
    text = text.replace("rev39（", "rev40（")
    text = text.replace("rev33（", "rev34（")

    crlf = text.count("\r\n")
    DST.parent.mkdir(parents=True, exist_ok=True)
    with io.open(DST, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    after = {
        "rev40": text.count('"rev": 40'),
        "revision34": text.count('"revision": 34'),
        "new_prd": text.count(NEW_PRD),
        "new_arch": text.count(NEW_ARCH),
        "stale_old_prd": text.count(OLD_PRD),
        "stale_old_arch": text.count(OLD_ARCH),
        "crlf_in_source": crlf,
    }
    print("before:", before)
    print("after :", after)
    print("wrote", DST.relative_to(ROOT), len(text), "chars")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
