"""生成 ``tests/fixtures/review/`` 的合法/非法 type 与只读夹具（只增不改）。"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / "src"))

from codist import review_placeholder  # noqa: E402

FIXTURES = REPO / "tests" / "fixtures" / "review"

ARTIFACTS = {
    "prd": ("PRD-9901.md", "# PRD-9901 夹具\n\nT07 的 PRD type 夹具；评审只读，不得改这一份。\n"),
    "arch": ("ARCH-9901.md", "# ARCH-9901 夹具\n\nT07 的 ARCH type 夹具；评审只读。\n"),
    "milestones": ("MS-9901.md", "# MS-9901 夹具\n\nT07 的 milestones type 夹具；评审只读。\n"),
    "drawing": ("DRW-9901.md", "# DRW-9901 夹具\n\nT07 的 drawing type 夹具；评审只读。\n"),
}
IDS = {"prd": "PRD-9901", "arch": "ARCH-9901", "milestones": "MS-9901", "drawing": "DRW-9901"}
AT = "2026-11-14T00:00:00+08:00"

CUSTOM_NOTE = """# custom 夹具（D-04）

`type=custom` 只留字段位：REQ-127 的闭集是 `prd|arch|milestones|drawing`，
运行时必须明确报不支持，不得落到默认 type。本目录没有合法占位，防止误读。
同级的 `prd/ arch/ milestones/ drawing/` 是四个合法 type 根（各带一份合法占位），
`readonly/` 是只读反例（报告不得指向制品/账本）。`p2-debt/` 是 DRW-0019/T01 的
既有夹具，本任务只新增子目录，不动它。
"""

READONLY_NOTE = """# 只读反例夹具

评审者只读：`--report` 指向制品或账本时必须被拒；`reviews/` 是唯一可写目录。
"""


def main() -> int:
    FIXTURES.mkdir(parents=True, exist_ok=True)
    for kind, (name, body) in ARTIFACTS.items():
        base = FIXTURES / kind
        base.mkdir(exist_ok=True)
        artifact = base / name
        artifact.write_text(body, encoding="utf-8", newline="\n")
        digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
        placeholder = review_placeholder.make_placeholder(
            kind,
            IDS[kind],
            1,
            digest,
            reason=f"T07 的合法 {kind} type 夹具：check 必须进入并退出 0",
            target_milestone="M6",
            created_by="supervisor",
            at=AT,
        )
        target = base / "reviews" / f"{IDS[kind]}.rev1.placeholder.json"
        target.parent.mkdir(exist_ok=True)
        target.write_text(
            json.dumps(placeholder, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8", newline="\n",
        )
    custom = FIXTURES / "custom"
    custom.mkdir(exist_ok=True)
    (custom / "NOTES.md").write_text(CUSTOM_NOTE, encoding="utf-8", newline="\n")
    readonly = FIXTURES / "readonly"
    readonly.mkdir(exist_ok=True)
    (readonly / "PRD-9901.md").write_text(
        "# PRD-9901（只读反例）\n\n评审只能写 reviews/ 下的报告，不得改这份制品。\n",
        encoding="utf-8", newline="\n",
    )
    (readonly / "README.md").write_text(READONLY_NOTE, encoding="utf-8", newline="\n")
    print(f"fixtures: {FIXTURES}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
