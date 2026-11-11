"""ARCH-0001 rev16：重钉 PRD rev30、13 个组件补 req_refs、加 7 个评审模块。"""

from __future__ import annotations

import json
import pathlib
import re

PATH = pathlib.Path(r"F:\codist\arch\ARCH-0001.md")
PRD_HASH = "c2b9b9bbdfa1f46efc98dc698394f85736c6a842be850d9dfe85dfba4c6a9458"

REFS = {
    "ledger": ["REQ-01", "REQ-02", "REQ-47", "REQ-48", "REQ-49", "REQ-50", "REQ-51", "REQ-52", "REQ-53", "REQ-54", "REQ-55"],
    "spec-prd": ["REQ-76", "REQ-77", "REQ-78", "REQ-79", "REQ-80", "REQ-85", "REQ-90", "REQ-132", "REQ-133"],
    "spec-drawing": ["REQ-20", "REQ-21", "REQ-22", "REQ-23", "REQ-24", "REQ-25", "REQ-26", "REQ-27", "REQ-61", "REQ-62",
                     "REQ-63", "REQ-64", "REQ-65", "REQ-71", "REQ-74", "REQ-117", "REQ-118", "REQ-119", "REQ-120",
                     "REQ-121", "REQ-122", "REQ-123", "REQ-124", "REQ-125", "REQ-136"],
    "spec-sources": ["REQ-60", "REQ-67", "REQ-75", "REQ-81"],
    "spec-arch": ["REQ-82", "REQ-83", "REQ-84", "REQ-86", "REQ-87", "REQ-88", "REQ-89", "REQ-91", "REQ-92", "REQ-93",
                  "REQ-94", "REQ-95", "REQ-96", "REQ-97", "REQ-98", "REQ-99", "REQ-101", "REQ-134"],
    "gates": ["REQ-30", "REQ-31", "REQ-56", "REQ-57", "REQ-100", "REQ-112", "REQ-113", "REQ-114", "REQ-115", "REQ-116",
              "REQ-131"],
    "ownership": ["REQ-06", "REQ-34", "REQ-58", "REQ-73", "REQ-126"],
    "plan": ["REQ-33", "REQ-66", "REQ-102", "REQ-103", "REQ-135"],
    "closure": ["REQ-56", "REQ-57", "REQ-69", "REQ-73", "REQ-116"],
    "review": ["REQ-12", "REQ-13", "REQ-14", "REQ-15", "REQ-16", "REQ-17", "REQ-18", "REQ-19", "REQ-72", "REQ-108",
               "REQ-109", "REQ-110", "REQ-111", "REQ-127", "REQ-128", "REQ-129", "REQ-130", "REQ-137", "REQ-138", "REQ-139"],
    "dispatch": ["REQ-08", "REQ-11", "REQ-32", "REQ-35", "REQ-36", "REQ-37", "REQ-38"],
    "adapters": ["REQ-19", "REQ-54", "REQ-55"],
    "tooling": ["REQ-05", "REQ-29", "REQ-30", "REQ-31", "REQ-41", "REQ-45", "REQ-59", "REQ-104", "REQ-105", "REQ-106",
                "REQ-107"],
}

MODULES = [
    {"id": "review", "component": "review", "layer": "cli"},
    {"id": "review_schema", "component": "review", "layer": "domain"},
    {"id": "review_model", "component": "review", "layer": "domain"},
    {"id": "review_rubric", "component": "review", "layer": "domain"},
    {"id": "review_checks", "component": "review", "layer": "service"},
    {"id": "review_store", "component": "review", "layer": "io"},
    {"id": "review_channel", "component": "adapters", "layer": "io"},
]

text = PATH.read_text(encoding="utf-8")
match = re.search(r"```codist-arch\n(.*?)\n```", text, re.S)
block = json.loads(match.group(1))
block["revision"] = 16
block["prd"] = {"id": "PRD-0001", "rev": 30, "hash": PRD_HASH}
block["confirmation"] = {
    "by": "supervisor",
    "at": "2026-11-11T21:10:00+08:00",
    "capability_ref": "operator@2026-11-11T20:20+08:00:M5C 与 M6 需求及计划由督导代签（操作员本会话明确授权）",
    "reason": "重钉 PRD rev30；按 REQ-118 给 13 个组件补 req_refs；按 REQ-127..139 加 7 个评审模块；组件集合、层与既有 ADR 不变。",
}
for component in block["components"]:
    component["req_refs"] = REFS[component["id"]]
existing = {module["id"] for module in block["modules"]}
for module in MODULES:
    if module["id"] not in existing:
        block["modules"].append(module)

text = text[: match.start(1)] + json.dumps(block, ensure_ascii=False, indent=2) + text[match.end(1):]
PATH.write_text(text, encoding="utf-8", newline="\n")
print("rev", block["revision"], "components", len(block["components"]), "modules", len(block["modules"]))
