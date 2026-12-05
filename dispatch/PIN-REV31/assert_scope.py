"""证明「只换 pin」：逐字段对比 rev16 → rev17、以及 MILESTONES 机器块相对 git HEAD。

只读；仓库根从脚本位置推导（dispatch/PIN-REV31/<本文件> → parents[2]），可用 --root 覆盖。
断言：
- ARCH：除 revision / prd / confirmation 外，其余顶层字段逐一相等；
- MILESTONES：除 prd / arch 外，其余顶层字段逐一相等。
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import subprocess
import sys

from codist.arch_schema import parse as parse_arch

ROOT = pathlib.Path(__file__).resolve().parents[2]


def milestones_block(text: str) -> dict:
    match = re.search(r"```codist-milestones\n(.*?)\n```", text, re.S)
    assert match is not None
    return json.loads(match.group(1))


def compare(label: str, old: dict, new: dict, ignore: set[str], failures: list[str]) -> None:
    print(f"== {label} ==")
    for key in sorted(set(old) | set(new)):
        if key in ignore:
            print(f"  ~ {key}: ignored（合同允许改动的字段）")
            continue
        same = old.get(key) == new.get(key)
        print(f"  {'=' if same else '!'} {key}: {'相同' if same else '不同'}")
        if not same:
            failures.append(f"{label}.{key}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="只换 pin 的逐字段证明（只读）")
    parser.add_argument("--root", default=str(ROOT))
    args = parser.parse_args(argv)
    root = pathlib.Path(args.root).resolve()
    failures: list[str] = []

    old_arch_text = (root / "arch" / "ARCH-0001.rev16.md").read_text(encoding="utf-8")
    new_arch_text = (root / "arch" / "ARCH-0001.md").read_text(encoding="utf-8")
    old_arch, old_findings = parse_arch(old_arch_text)
    new_arch, new_findings = parse_arch(new_arch_text)
    assert old_arch is not None and not old_findings, old_findings
    assert new_arch is not None and not new_findings, new_findings
    compare("ARCH rev16 -> rev17", old_arch, new_arch,
            {"revision", "prd", "confirmation"}, failures)
    print("  old prd", old_arch["prd"], "rev", old_arch["revision"])
    print("  new prd", new_arch["prd"], "rev", new_arch["revision"])
    print("  new confirmation", json.dumps(new_arch["confirmation"], ensure_ascii=False))

    old_ms_text = subprocess.run(
        ["git", "-C", str(root), "show", "HEAD:docs/MILESTONES.draft.md"],
        capture_output=True, text=True, encoding="utf-8", check=True,
    ).stdout
    new_ms_text = (root / "docs" / "MILESTONES.draft.md").read_text(encoding="utf-8")
    compare("MILESTONES HEAD -> 工作稿", milestones_block(old_ms_text),
            milestones_block(new_ms_text), {"prd", "arch"}, failures)

    block = milestones_block(new_ms_text)
    print("  milestones", [item["id"] for item in block["milestones"]])
    print("  req_refs total", sum(len(item["req_refs"]) for item in block["milestones"]))
    print("  scale_hint", json.dumps(block["scale_hint"], ensure_ascii=False))
    print("  new prd", block["prd"], "arch", block["arch"])

    if failures:
        print("FAILED:", failures)
        return 1
    print("OK：除允许的 pin/revision/confirmation 外逐字段相同")
    return 0


if __name__ == "__main__":
    sys.exit(main())
