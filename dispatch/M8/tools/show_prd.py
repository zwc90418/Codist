"""打印 PRD 指定 REQ / AC（督导核对用）。用法：python dispatch/M8/tools/show_prd.py req 158 169 06 12"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path("src").resolve()))

from codist import prd_parse  # noqa: E402


def main(argv: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    block, problems = prd_parse.parse_document(
        Path("prd/PRD-0001.md").read_text(encoding="utf-8")
    )
    if block is None:
        print("解析失败", problems[:3])
        return 2
    print(f'revision={block["revision"]} REQ={len(block["requirements"])} AC={len(block["acceptance"])}')
    mode, ids = argv[1], argv[2:]
    if mode == "req":
        wanted = {f"REQ-{i}" for i in ids}
        for item in block["requirements"]:
            if item["req_id"] in wanted:
                print(f'\n--- {item["req_id"]} len={len(item["statement"])}')
                print(f'    {item["statement"]}')
                print(f'    refs: {item["source_refs"]}')
                print(f'    acc:  {item["acceptance"]}')
    elif mode == "ac":
        wanted = {f"AC-{i}" for i in ids}
        for item in block["acceptance"]:
            if item["ac_id"] in wanted:
                print(f'\n--- {item["ac_id"]}')
                print(f'    {item["criterion"]}')
                print(f'    verify: {item["verify"]}')
    elif mode == "range":
        lo, hi = int(ids[0]), int(ids[1])
        for item in block["requirements"]:
            n = int(item["req_id"][4:])
            if lo <= n <= hi:
                print(f'{item["req_id"]} len={len(item["statement"])} :: {item["statement"]}')
    else:
        print("mode 只支持 req / ac / range")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
