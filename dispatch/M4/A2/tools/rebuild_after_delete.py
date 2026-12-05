"""演练探针：删掉投影后只凭事件 + 快照重建 ``arch/REGISTRY.json``（REQ-96 / AC-116）。

用法（在仓库副本根，已注册 rev4 之后）::

    py -3 dispatch/M4/A2/tools/rebuild_after_delete.py

删 ``arch/REGISTRY.json`` → ``arch rebuild`` → 断言投影重建成功且包含 rev4 的快照。
退出码 0 表示"删掉后确实能从事件 + 快照重建"，不是"重建本身成功"。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path("src").resolve()))

from codist import arch_register  # noqa: E402

REGISTRY = Path("arch") / "REGISTRY.json"


def main() -> int:
    if REGISTRY.exists():
        REGISTRY.unlink()
        print("deleted", REGISTRY.as_posix())
    result = arch_register.rebuild_file(".")
    print("rebuild ok", result["ok"], "written", result["written"])
    if not result["ok"]:
        print("findings", result["findings"])
        return 2
    document = json.loads(REGISTRY.read_text(encoding="utf-8"))
    rows = document["archs"]
    print("archs", [(row["arch_id"], row["revision"], row["legacy"]) for row in rows])
    rev4 = [row for row in rows if row["revision"] == 4]
    if len(rev4) != 1 or not rev4[0]["snapshot"]:
        print("E_VERIFY: 投影里没有 rev4 的快照")
        return 2
    print("rev4 snapshot", rev4[0]["snapshot"])
    print("orphans", document.get("orphans", []))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
