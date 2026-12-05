"""演练探针：新图钉旧版 ARCH 时 ``E_ARCH_STALE`` 的判定（在临时副本里跑）。

用法（在仓库副本根，已注册 ARCH rev4 之后）::

    py -3 dispatch/M4/A2/tools/probe_stale.py

输出两行：引用 rev4 新增模块的合成图 → ``['E_ARCH_STALE']``；只引用未受影响模块的合成图
→ 空列表（``minor`` 只挡受影响集合）。用合成块而不是整张图纸，是为了让这条判据只依赖
pin 门本身，不掺进图纸的结构/步骤校验。
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path("src").resolve()))

from codist.drawing_arch_pin import check_arch_pin  # noqa: E402
from codist.ledger_store import Ledger  # noqa: E402


def main() -> int:
    events = Ledger(".").verified_events()
    rev3 = [event["payload"]["arch_hash"] for event in events
            if event["type"] == "arch.registered" and event["payload"].get("revision") == 3]
    rev4 = [event for event in events
            if event["type"] == "arch.registered" and event["payload"].get("revision") == 4]
    if not rev3 or not rev4:
        print("E_INPUT: 需要已注册的 ARCH rev3 与 rev4（先在副本里 arch register）")
        return 3

    def probe(modules: list[str], label: str) -> list[str]:
        block = {
            "schema": "codist/drawing@6",
            "drawing_id": "DRW-9001",
            "revision": 1,
            "prd": {"id": "PRD-0001", "rev": 19, "hash": "0" * 64},
            "architecture": {
                "arch": {"arch_id": "ARCH-0001", "revision": 3, "hash": rev3[0]},
                "layers": [{"id": "domain"}],
                "modules": [{"id": module, "component": "core", "layer": "domain"}
                            for module in modules],
            },
        }
        findings: list[dict[str, str]] = []
        check_arch_pin(block, findings, ".", events=events)
        codes = sorted({item["code"] for item in findings})
        print(f"{label} {codes}")
        return codes

    stale = probe(["arch_impact"], "pin rev3 + 引用 rev4 新增模块 →")
    unaffected = probe(["plan_model"], "pin rev3 + 只引用未受影响模块 →")
    ok = "E_ARCH_STALE" in stale and "E_ARCH_STALE" not in unaffected
    print("VERDICT", "ok" if ok else "unexpected")
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
