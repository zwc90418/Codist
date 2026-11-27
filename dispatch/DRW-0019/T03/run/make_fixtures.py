"""生成 T03 的三组夹具（rules / plan / skills），可重复执行、内容稳定。

夹具本身是交付物（D-07/D-08/D-09）；本脚本只让"怎么造出来的"可复核：

    py dispatch/DRW-0019/T03/run/make_fixtures.py

规则夹具的时间戳、digest 都不取墙钟：``stale`` 用固定的全零 digest，
``missing-version`` 只省略 version 字段。``plan/clean`` 的 PROGRESS.md 由
``codist.plan --write`` 生成，不手写。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "src"))

from codist import doctor, plan  # noqa: E402

FIXTURES = ROOT / "tests" / "fixtures"

ZERO_DIGEST = "0" * 64

RULES_FIXTURES = {
    "agents-only/AGENTS.md": (
        "# 夹具项目规则\n\n"
        "这是个只有 AGENTS.md 的项目：还没有 codist 规则块，首次注入要请人确认。\n"
    ),
    "claude-only/CLAUDE.md": (
        "# 夹具项目规则（Claude）\n\n"
        "这个项目只有 CLAUDE.md；规则块要写进这里，不许另建 AGENTS.md。\n"
    ),
    "none/README.md": (
        "# 没有规则文件的项目\n\n"
        "四种候选（AGENTS.md / CLAUDE.md / .cursorrules / copilot）都不存在；"
        "判断不了就不许默认 AGENTS.md，必须先问人。\n"
    ),
    "stale/AGENTS.md": (
        "# 夹具项目规则\n\n"
        "```text\n这不是围栏，下面才是规则块\n```\n\n"
        + doctor.RULES_BEGIN
        + "\n"
        + f"{doctor.RULES_VERSION_KEY}: {doctor.RULES_VERSION}\n"
        + f"{doctor.RULES_DIGEST_KEY}: {ZERO_DIGEST}\n\n"
        + "旧版规则正文（与工具当前正文不一致）。\n"
        + doctor.RULES_END
        + "\n"
    ),
    "missing-version/AGENTS.md": (
        "# 夹具项目规则\n\n"
        + doctor.RULES_BEGIN
        + "\n"
        + f"{doctor.RULES_DIGEST_KEY}: {ZERO_DIGEST}\n\n"
        + "缺 version 的规则块：不可判定，必须拒绝。\n"
        + doctor.RULES_END
        + "\n"
    ),
}

PLAN_PRD = {
    "schema": "codist/prd@2",
    "prd_id": "PRD-9001",
    "revision": 1,
    "title": "进度报告夹具",
    "requirements": [
        {
            "req_id": "REQ-01",
            "statement": "夹具需求：用来派生进度报告的六档状态",
            "origin": "user",
            "acceptance": ["AC-01"],
        }
    ],
    "acceptance": [
        {
            "ac_id": "AC-01",
            "criterion": "夹具验收",
            "verify": {
                "kind": "command",
                "cmd": "{python} -m unittest tests.test_demo",
                "expect_exit": 0,
            },
        }
    ],
}

PLAN_MILESTONES = {
    "schema": "codist/plan-milestones@1",
    "milestones": [{"id": "M1", "scope": "夹具范围"}],
    "requirement_milestone": {"REQ-01": "M1"},
    "requirement_short": {"REQ-01": "夹具需求"},
}

PLAN_EVENT = {
    "seq": 1,
    "type": "prd.registered",
    "payload": {"prd_id": "PRD-9001", "revision": 1},
}


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def build_rules() -> None:
    base = FIXTURES / "rules"
    for relative, text in RULES_FIXTURES.items():
        _write(base / relative, text)


def _plan_inputs(root: Path) -> None:
    _write(
        root / "prd" / "PRD-9001.md",
        "# 进度报告夹具\n\n```codist-prd\n"
        + json.dumps(PLAN_PRD, ensure_ascii=False, indent=2)
        + "\n```\n",
    )
    _write(
        root / "docs" / "plan.milestones.json",
        json.dumps(PLAN_MILESTONES, ensure_ascii=False, indent=2) + "\n",
    )
    _write(root / "ledger" / "current.jsonl", json.dumps(PLAN_EVENT, ensure_ascii=False) + "\n")
    _write(root / "drawings" / ".gitkeep", "")


def build_plan() -> None:
    base = FIXTURES / "plan"
    clean = base / "clean"
    _plan_inputs(clean)
    code = plan.main(["--write", "--root", str(clean)])
    if code != 0:  # pragma: no cover - 夹具生成失败就别继续
        raise SystemExit(f"plan --write 在夹具上失败：{code}")

    (base / "bom" / "docs").mkdir(parents=True, exist_ok=True)
    bom_text = "# 进度报告夹具\n\n| 需求 | 状态 |\n|---|---|\n| REQ-01 | 当前任务 |\n"
    (base / "bom" / "docs" / "PROGRESS.md").write_bytes(
        b"\xef\xbb\xbf" + bom_text.encode("utf-8")
    )

    _write(
        base / "fence" / "docs" / "PROGRESS.md",
        "# 进度报告夹具\n\n下面这段不该出现（进度报告必须是纯表格）：\n\n"
        "```text\nREQ-01 当前任务\n```\n",
    )


SLICE_TEMPLATE = """\
---
name: {name}
description: 夹具：{title}片的占位 skill，只用来验证清单与漂移判据。
---

# 夹具：{title}

一次只加载一片。

```bat
{{python}} -m codist.next
```
"""

ROUTER_TEMPLATE = """\
---
name: codist-router
description: 夹具：路由片占位。
---

# 夹具：路由

一次只加载一片。

```bat
{{python}} -m codist.next
```
"""


def _skill_files(include_missing: str = "") -> dict[str, str]:
    files: dict[str, str] = {}
    for name, title in doctor.SKILL_SLICES:
        if name == include_missing:
            continue
        files[f"skills/{name}/SKILL.md"] = SLICE_TEMPLATE.format(name=name, title=title)
    files[f"skills/{doctor.SKILL_ROUTER[0]}/SKILL.md"] = ROUTER_TEMPLATE
    return files


def build_skills() -> None:
    base = FIXTURES / "skills"
    for name, files in (
        ("complete", _skill_files()),
        ("missing-one", _skill_files("codist-supervisor")),
        ("drift", _skill_files()),
    ):
        for relative, text in files.items():
            _write(base / name / relative, text)

    over = _skill_files()
    over[f"skills/{doctor.SKILL_ROUTER[0]}/SKILL.md"] = ROUTER_TEMPLATE.rstrip("\n") + (
        "\n\n" + "\n".join(f"（夹具填充第 {number} 行）" for number in range(1, 61)) + "\n"
    )
    for relative, text in over.items():
        _write(base / "over-limit" / relative, text)

    drift = dict(_skill_files())
    drift["skills/codist-requirements/SKILL.md"] = (
        SLICE_TEMPLATE.format(name="codist-requirements", title="记需求")
        + "\n```bat\n{python} -m codist.nonexistent --bogus-flag\n```\n"
    )
    for relative, text in drift.items():
        _write(base / "drift" / relative, text)


def main() -> int:
    build_rules()
    build_plan()
    build_skills()
    print("夹具已生成：tests/fixtures/{rules,plan,skills}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
