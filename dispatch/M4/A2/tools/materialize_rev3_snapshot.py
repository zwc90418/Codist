"""把当前 ``arch/ARCH-0001.md``（rev3）物化成 ``arch/ARCH-0001.rev3.md`` 快照（可证）。

rev3 注册于 ``arch@2`` 时代，没有内容快照。``impact@1`` 的 diff 要按内容复核，
所以补一份**内容与账本事件 hash 对得上**的快照：脚本先算 ``content_digest``，与账本里
``arch.registered`` rev3 事件的 ``arch_hash`` 比，一致才写；不一致就拒（不猜）。

用法（仓库根）::

    py -3 dispatch/M4/A2/tools/materialize_rev3_snapshot.py [--dry-run]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path("src").resolve()))

from codist.arch_schema import content_digest, parse  # noqa: E402
from codist.ledger_store import Ledger  # noqa: E402

BODY = Path("arch") / "ARCH-0001.md"
SNAPSHOT = Path("arch") / "ARCH-0001.rev3.md"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    if not BODY.is_file():
        print(f"E_INPUT: 找不到 {BODY.as_posix()}")
        return 3
    text = BODY.read_text(encoding="utf-8")
    block, findings = parse(text)
    if block is None or findings:
        print("E_INPUT: 正文没有可解析的 codist-arch 机器块")
        return 3
    if block.get("revision") != 3:
        print(f"E_INPUT: 正文是 rev{block.get('revision')}，不是 rev3；不物化")
        return 3
    digest = content_digest(block)
    events = Ledger(".").verified_events()
    event_hashes = {
        event["payload"]["arch_hash"] for event in events
        if event["type"] == "arch.registered"
        and event["payload"].get("revision") == 3
        and event["payload"].get("arch_id") == "ARCH-0001"
    }
    if event_hashes != {digest}:
        print(f"E_VERIFY: 正文内容 hash={digest} 与账本 rev3 事件 {sorted(event_hashes)} 不一致")
        return 2
    if args.dry_run:
        print(f"dry-run: {SNAPSHOT.as_posix()} 将写入 {len(text)} 字节，内容 hash={digest}")
        return 0
    SNAPSHOT.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {SNAPSHOT.as_posix()} ({len(text.encode('utf-8'))} bytes, content hash {digest})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
