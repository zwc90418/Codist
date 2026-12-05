"""把 ``codist.review`` 的新能力**只追加**进 ``docs/capability-baseline.json``。

用法：
    py dispatch/DRW-0016/T07/run/_update_baseline.py            # 只报告 diff
    py dispatch/DRW-0016/T07/run/_update_baseline.py --write    # 追加并同步 ratchet.total

约束（本任务的 §4）：只追加，不删改既有条目；claimed_by=AC-152、owner=supervisor、due=M6；
``json.dumps(sort_keys=True)`` 的既有字节必须能原样重放（脚本先验证，不一致就拒写）。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / "src"))

from codist.canonical import content_hash  # noqa: E402
from codist.checklist import enumerate_inventory  # noqa: E402

BASELINE = REPO / "docs" / "capability-baseline.json"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args(argv)

    raw = BASELINE.read_text(encoding="utf-8")
    data = json.loads(raw)
    items = data["items"]
    frozen = {item["capability"] for item in items}
    inventory = enumerate_inventory(REPO)
    new = sorted(set(inventory) - frozen)
    missing = sorted(frozen - set(inventory))
    print(f"inventory={len(inventory)} baseline={len(items)} new={len(new)} missing={len(missing)}")
    for name in new:
        print(f"  + {name}")
    for name in missing:
        print(f"  - {name}")
    if missing:
        print("E_BASELINE: 既有条目不在这轮枚举里；不许删改，先查清", file=sys.stderr)
        return 3
    if not new:
        print("nothing to append")
        return 0
    if not args.write:
        print(f"digest(after)={content_hash(items + _entries(new))}")
        return 0

    # 先验证既有文件就是 sort_keys 的规范序列化；不一致就不写，避免顺手重排别人的条目。
    canonical = json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if canonical.replace("\r\n", "\n") != raw.replace("\r\n", "\n"):
        print("E_BASELINE: 既有文件不是规范序列化（sort_keys/indent=2），拒写", file=sys.stderr)
        return 3
    data["items"] = items + _entries(new)
    data["ratchet"]["total"] = len(data["items"])
    BASELINE.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n",
    )
    print(f"wrote total={data['ratchet']['total']} digest={content_hash(data['items'])}")
    return 0


def _entries(names: list[str]) -> list[dict[str, str]]:
    """CLI 能力的登记形状与既有条目一致（code 能力不存在于本任务）。"""
    return [
        {
            "capability": name,
            "claimed_by": "AC-152",
            "due": "M6",
            "kind": "cli",
            "owner": "supervisor",
        }
        for name in names
    ]


if __name__ == "__main__":
    raise SystemExit(main())
