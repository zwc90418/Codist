from __future__ import annotations

import json

from run_steps import ROOT, RUN, block


def main() -> None:
    target = ROOT / "dispatch/DRW-0014/dry-run.md"
    heading = "\n## rev3 干跑索引\n"
    if heading.encode("utf-8") in target.read_bytes():
        raise ValueError("rev3 index already exists; do not rewrite history")
    dryrun = RUN / "dryrun/summary.json"
    if not json.loads(dryrun.read_bytes()):
        raise ValueError("initial dry run has not been captured")
    assert block()["revision"] == 3
    with target.open("a", encoding="utf-8", newline="\n") as stream:
        stream.write(
            heading + "\n"
            "- 本节新增，以上 rev2 原文逐字保留。\n"
            "- 逐步真实输出和实际退出码见 `dispatch/A1-DRW-0014-rev3/run/dryrun/summary.json`；"
            "逐边结果见同目录下 `negatives/summary.json`。两份摘要是结果权威。\n"
            "- 评审及真实根计划状态见 `dispatch/A1-DRW-0014-rev3/report.md`，本索引不授予放行。\n"
        )


if __name__ == "__main__":
    main()
