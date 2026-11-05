"""演练探针：缺快照时 ``arch rebuild`` 必须拒绝（不猜），恢复后重建成功。

用法（在仓库副本根，已注册 rev4 之后）::

    py -3 dispatch/M4/A2/tools/rebuild_missing_snapshot.py

退出码 0 表示"缺快照 → 拒（``E_ARCH_SNAPSHOT_MISSING``）→ 恢复后重建成功"这条链成立。
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path("src").resolve()))

from codist import arch_register  # noqa: E402

SNAPSHOT = Path("arch") / "ARCH-0001.rev4.md"
BACKUP = Path("arch") / "ARCH-0001.rev4.md.bak"
REGISTRY = Path("arch") / "REGISTRY.json"


def main() -> int:
    if not SNAPSHOT.exists():
        print("E_INPUT: 副本里没有 rev4 快照（先 arch register）")
        return 3
    SNAPSHOT.rename(BACKUP)
    print("moved", SNAPSHOT.as_posix(), "->", BACKUP.as_posix())
    result = arch_register.rebuild_file(".")
    codes = sorted({item["code"] for item in result["findings"]})
    print("rebuild ok", result["ok"], "codes", codes, "written", result["written"])
    refused = not result["ok"] and "E_ARCH_SNAPSHOT_MISSING" in codes and not result["written"]
    BACKUP.rename(SNAPSHOT)
    print("restored", SNAPSHOT.as_posix())
    again = arch_register.rebuild_file(".")
    print("rebuild after restore ok", again["ok"])
    ok = refused and again["ok"] and REGISTRY.exists()
    print("VERDICT", "ok" if ok else "unexpected")
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
