"""DRW-0018 rev2（repair）：统一测试文件命名，并补上 REQ-124 需要的 tech 声明字段。

rev1 的三处缺口：
1. D-02/D-04/D-06 与 wiring e2e 指向三个从未声明的测试文件，而 steps 与
   declarations.created 只认 tests/test_m5c_rules.py；
2. REQ-124 要求"图纸层或任务层显式声明 tech 集合"，但 codist/drawing@6 的
   TOP_KEYS 是闭集，图纸无处声明 -> 需要 drawing_schema.py 加字段；
3. 因此 T01 还要交付 src/codist/drawing_schema.py，并给该模块一条 wiring。

只改名字、补一条模块/交付物/接线；不动 scope、milestone、已有步骤与既有交付物。
"""

from __future__ import annotations

import json
import pathlib
import re
import sys

sys.path.insert(0, r"F:\codist\src")

from codist import review_placeholder as rp  # noqa: E402
from codist.drawing_schema import drawing_hash  # noqa: E402

ROOT = pathlib.Path(r"F:\codist")
MD = ROOT / "drawings" / "DRW-0018.md"
TEST = "tests/test_m5c_rules.py"


def load_block(text: str) -> dict:
    start = text.index("```codist-drawing") + len("```codist-drawing")
    end = text.index("```", start)
    return json.loads(text[start:end])


def main() -> int:
    block = json.loads(json.dumps(load_block(MD.read_text(encoding="utf-8"))))
    block["revision"] = block["revision"] + 1
    block["confirmation"]["at"] = "2026-11-11T22:20:00+08:00"

    module_ids = {item["id"] for item in block["architecture"]["modules"]}
    if "drawing_schema" not in module_ids:
        block["architecture"]["modules"].append({
            "id": "drawing_schema",
            "layer": "domain",
            "path_prefix": "src/codist/drawing_schema.py",
            "responsibility": "图纸 schema 的闭集键与类型",
            "change_reason": "M5C/REQ-124：tech 显式声明字段",
        })

    wiring_ids = {edge["id"] for edge in block["architecture"]["wiring"]}
    if "W-04" not in wiring_ids:
        block["architecture"]["wiring"].append({
            "id": "W-04",
            "from": "entrypoint:EP-01",
            "to": "drawing_schema#check_structure",
            "negative_case": "tech 字段不是字符串数组时结构校验拒绝",
            "e2e": {"cmd": "{python} -m unittest tests.test_m5c_rules.TechSubset", "expect_exit": 0},
            "negative": {"cmd": "{python} -m unittest tests.test_m5c_rules.TechSubset.test_c2",
                         "expect_exit": 0},
        })

    for task in block["tasks"]:
        for item in task["deliverables"]:
            if item["id"] in ("D-02", "D-04", "D-06"):
                item["name"] = TEST
        if task["task_id"] == "T01":
            authority = task["declarations"]["authority_of"]
            if "drawing_schema#check_structure" not in authority:
                authority.append("drawing_schema#check_structure")
        if task["task_id"] == "T01" and not any(
            item["id"] == "D-08" for item in task["deliverables"]
        ):
            task["deliverables"].append({
                "id": "D-08",
                "kind": "artifact",
                "name": "src/codist/drawing_schema.py",
                "shape": "tech 字段：图纸层与任务层，字符串数组，未声明不判",
                "req_refs": ["REQ-124"],
            })
        migrated = {"T01": ("D-09", "TechSubset"), "T02": ("D-10", "CreatedCoverage")}
        if task["task_id"] in migrated:
            new_id, cls = migrated[task["task_id"]]
            if not any(item["id"] == new_id for item in task["deliverables"]):
                task["deliverables"].append({
                    "id": new_id,
                    "kind": "artifact",
                    "name": "tests/test_m5b_checks.py",
                    "shape": f"{cls} 类迁到显式声明口径（REQ-124/125 取代文本抽取与文件级 AST）",
                    "req_refs": ["REQ-124" if task["task_id"] == "T01" else "REQ-125"],
                })

    classes = {"W-01": ("TechSubset", "test_c2"), "W-02": ("CreatedCoverage", "test_c3"),
               "W-03": ("SchemaPromotion", "test_c1")}
    for edge in block["architecture"]["wiring"]:
        if edge["id"] not in classes:
            continue
        cls, negative = classes[edge["id"]]
        edge["e2e"]["cmd"] = f"{{python}} -m unittest tests.test_m5c_rules.{cls}"
        edge["negative"]["cmd"] = f"{{python}} -m unittest tests.test_m5c_rules.{cls}.{negative}"

    block["confirmation"]["drawing_hash"] = drawing_hash(block)
    digest = block["confirmation"]["drawing_hash"]
    MD.write_text("# DRW-0018 M5C：图纸契约提升\n\n```codist-drawing\n"
                  + json.dumps(block, ensure_ascii=False, indent=2) + "\n```\n",
                  encoding="utf-8")

    dry = ROOT / "dispatch" / "DRW-0018" / "dry-run.md"
    dry.write_text(
        f"# DRW-0018 注册干跑（rev{block['revision']} / repair amend）\n\n"
        f"- 图纸：DRW-0018 rev{block['revision']}，drawing_hash 前 8 位 `{digest[:8]}`\n"
        "- 缺口 1（D-02/D-04/D-06 指向未声明的测试文件）→ 已处置：统一到 "
        "`tests/test_m5c_rules.py`，与 steps 的 C-01…C-15 一致。\n"
        "- 缺口 2（REQ-124 的 tech 显式声明无处可写）→ 已处置：新增 "
        "`drawing_schema.py` 的 tech 字段交付（D-08）与 W-04 接线。\n"
        "- 缺口 3（wiring e2e 指向不存在的模块）→ 已处置：W-01…W-03 改为 "
        "`tests.test_m5c_rules.<Class>`。\n"
        "- 缺口 4（REQ-124/125 会让 M5B 的 TechSubset / CreatedCoverage 旧口径测试转红）\n"
        "  → 已处置：T01/D-09、T02/D-10 声明迁移 `tests/test_m5b_checks.py`。\n"
        "- 评审：注册前先落占位债。\n",
        encoding="utf-8",
    )

    data = rp.make_placeholder(
        kind="drawing",
        artifact_id="DRW-0018",
        revision=block["revision"],
        digest=digest,
        reason=(
            f"M5C 过渡图 rev{block['revision']}（repair）：统一测试文件命名，"
            "补 tech 声明字段与旧口径测试迁移的交付；评审机器化前落占位债。"
        ),
        target_milestone="M5C",
        created_by="supervisor",
        at="2026-11-11T22:20:00+08:00",
    )
    print(rp.write_placeholder(str(ROOT), data))
    print("rev", block["revision"], "hash", digest[:8])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
