"""给两份新文档的锚点与 claims 写判定（coverage.json + claims.json）。"""

from __future__ import annotations

import json
import pathlib

DISCUSS = pathlib.Path(r"F:\codist\reqdiscuss\codist")
COVERAGE = DISCUSS / "coverage.json"
CLAIMS = DISCUSS / "claims.json"

M5C = "codist/2026-11-11-m5c-drawing-contract"
M6 = "codist/2026-11-11-m6-review"

# 锚点 -> (标题, 判定, 目标/理由)
ANCHORS: dict[str, tuple[str, str, str]] = {
    f"{M5C}#01": ("来源与不做的部分", "out_of_scope", "来源说明与边界，不是需求"),
    f"{M5C}#02": ("图纸技术选型只认显式声明", "prd", "REQ-124"),
    f"{M5C}#03": ("本图创建的测试文件免方法级 AST", "prd", "REQ-125"),
    f"{M5C}#04": ("@7 生效点提升", "prd", "REQ-126"),
    f"{M6}#01": ("来源、拆分与不做的部分", "out_of_scope", "来源说明与里程碑拆分，不是需求"),
    f"{M6}#02": ("评审工具与类型闭集", "prd", "REQ-127"),
    f"{M6}#03": ("三轴由机器判定", "prd", "REQ-128"),
    f"{M6}#04": ("输入包、哈希与覆盖声明", "prd", "REQ-129"),
    f"{M6}#05": ("报告契约 review@2", "prd", "REQ-130"),
    f"{M6}#06": ("findings P0–P3 与三道门", "prd", "REQ-131"),
    f"{M6}#07": ("PRD baseline 六问", "prd", "REQ-132"),
    f"{M6}#08": ("PRD delta 与影响面档位", "prd", "REQ-133"),
    f"{M6}#09": ("ARCH 双线评审", "prd", "REQ-134"),
    f"{M6}#10": ("里程碑评审", "prd", "REQ-135"),
    f"{M6}#11": ("图纸评审", "prd", "REQ-136"),
    f"{M6}#12": ("argue 占位", "prd", "REQ-137"),
    f"{M6}#13": ("全局 reviewer 通道", "prd", "REQ-19"),
    f"{M6}#14": ("历史评审记录与债务", "prd", "REQ-138"),
}


def main() -> None:
    coverage = json.loads(COVERAGE.read_text(encoding="utf-8"))
    for anchor, (title, verdict, extra) in ANCHORS.items():
        entry: dict[str, str] = {"title": title, "verdict": verdict}
        if verdict == "prd":
            entry["target"] = extra
        else:
            entry["reason"] = extra
        coverage["anchors"][anchor] = entry
    COVERAGE.write_text(json.dumps(coverage, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    claims = json.loads(CLAIMS.read_text(encoding="utf-8"))
    updated = 0
    for key, item in claims["claims"].items():
        anchor = item.get("anchor")
        if anchor not in ANCHORS:
            continue
        title, verdict, extra = ANCHORS[anchor]
        item["verdict"] = verdict
        if verdict == "prd":
            item["target"] = extra
            item.pop("reason", None)
        else:
            item["reason"] = extra
            item.pop("target", None)
        item["note"] = title
        updated += 1
    CLAIMS.write_text(json.dumps(claims, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("anchors", len(ANCHORS), "claims", updated)


if __name__ == "__main__":
    main()
