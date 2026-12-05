"""填两层覆盖账本的判定（M8 rev37 批次，督导自用工具）。

用法（只读先看）：python dispatch/M8/tools/fill_notes.py --dry
      （真写）  python dispatch/M8/tools/fill_notes.py --write

只动两处：`reqdiscuss/codist/coverage.json` 的 11 个章节判定、
`reqdiscuss/codist/claims.json` 的 96 条条款判定。摘要字段一律沿用 init 生成的，
本脚本只填 verdict / target / reason。写回时保持 2 空格缩进 + sort_keys（与工具一致）。
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

DOC = "codist/2026-11-23-m8-worker-review-channels"
COVERAGE = Path("reqdiscuss/codist/coverage.json")
CLAIMS = Path("reqdiscuss/codist/claims.json")

# 章节判定：prd 指向主 REQ；out_of_scope 必须给理由。
SECTION: dict[str, dict[str, str]] = {
    "#01": {
        "verdict": "out_of_scope",
        "reason": (
            "来源与里程碑双向置换说明（不是需求）：置换由 plan.milestones.json 承担，"
            "三条明确不做与暂缓项不产生新 REQ。"
        ),
    },
    "#02": {"verdict": "prd", "target": "REQ-158"},
    "#03": {"verdict": "prd", "target": "REQ-12"},
    "#04": {"verdict": "prd", "target": "REQ-14"},
    "#05": {"verdict": "prd", "target": "REQ-142"},
    "#06": {"verdict": "prd", "target": "REQ-160"},
    "#07": {"verdict": "prd", "target": "REQ-162"},
    "#08": {"verdict": "prd", "target": "REQ-164"},
    "#09": {"verdict": "prd", "target": "REQ-166"},
    "#10": {"verdict": "prd", "target": "REQ-167"},
    "#11": {
        "verdict": "out_of_scope",
        "reason": (
            "与 rev36 的冲突处置映射与编号草案（不是独立需求）：逐条语义已由 #03/#04/#05 的"
            "原地修订条款与 #02/#06/#07/#08/#09/#10 的新增条款承载；旧机制退役口径并入 REQ-167。"
        ),
    },
}

# 条款判定：覆盖全部 96 条，缺一条即报错（防止静默漏判）。
CLAIM: dict[str, dict[str, str]] = {}


def _prd(anchor: str, req: str, *ids: str) -> None:
    for i in ids:
        CLAIM[f"{anchor}#{i}"] = {"verdict": "prd", "target": req}


def _oos(anchor: str, reason: str, *ids: str) -> None:
    for i in ids:
        CLAIM[f"{anchor}#{i}"] = {"verdict": "out_of_scope", "reason": reason}


# #01 全部是置换说明与明确不做 —— 不产生新 REQ。
_oos("#01", "里程碑置换由 plan.milestones.json 承担，不是 PRD 需求条目。",
     "c01", "c02", "c10")
_oos("#01", "置换表表头，随表归属 #01 整体判定。", "c03")
_oos("#01", "REQ 归属搬迁（迁移本身由里程碑计划承担）；语义改动见 #03/#04/#05。",
     "c04", "c05", "c06", "c07", "c08")
_oos("#01", "编号草案行，正式号以 PRD rev37 为准（L3/L4 另拆 REQ-169，见 #08）。", "c09")
_oos("#01", "明确不做：不引入允许写集，只保留禁止写集；禁止写集由 REQ-161 承载。", "c11")
_oos("#01", "明确不做：不新建可写账本真值文件，只做只读投影（REQ-164/169）。", "c12")
_oos("#01", "明确不做：不做插件框架/消息总线；薄适配器与文件信箱由 REQ-168/163 承载。", "c13")
_oos("#01", "暂缓至 M9：tick 循环与信箱消费；M8 只交付通知单与 SupervisorNotifier（REQ-163）。", "c14")

# #02 五条护城河 → REQ-158
_prd("#02", "REQ-158", "c01", "c02", "c03", "c04", "c05", "c06", "c07")

# #03 三段评审 → REQ-12（原地修订）
_prd("#03", "REQ-12", "c01", "c02", "c03", "c04", "c05", "c06", "c07", "c08")

# #04 报告契约与结论门
_prd("#04", "REQ-14", "c01")
_prd("#04", "REQ-159", "c02")
_oos("#04", "findings 分级与放行规则沿用 REQ-15/REQ-18，不产生新条款；本条只声明一致性。", "c03")
_prd("#04", "REQ-17", "c04")

# #05 轮内自审与上限
_prd("#05", "REQ-142", "c01", "c02", "c05")
_prd("#05", "REQ-06", "c03")
_prd("#05", "REQ-143", "c04")

# #06 worker 标准入口
_prd("#06", "REQ-160", "c01", "c02", "c03", "c04", "c05", "c06", "c08")
_prd("#06", "REQ-161", "c07")

# #07 进度监听与完工通知
_prd("#07", "REQ-162", "c01")
_prd("#07", "REQ-163", "c02", "c04")
_prd("#07", "REQ-168", "c03")

# #08 四层投影（L1/L2 → REQ-164/165，L3/L4 → REQ-169）
_prd("#08", "REQ-164", "c01", "c05")
_prd("#08", "REQ-165", "c02")
_prd("#08", "REQ-169", "c03", "c04", "c06")

# #09 教学三件套
_prd("#09", "REQ-166", "c01", "c02", "c03", "c04")

# #10 统一配置与薄适配器
_prd("#10", "REQ-167", "c01", "c02", "c03", "c09")
_prd("#10", "REQ-168", "c04", "c05", "c06", "c07", "c08", "c10", "c11")

# #11 全是处置映射与编号草案
_oos("#11", "总原则声明（老 REQ 不动、增量立新号），处置逐条见 c03–c06。", "c01")
_oos("#11", "原地修订分组标题，逐条见 c03–c06。", "c02")
_oos("#11", "REQ-06 的原地修订动作，语义在 #05#c01–c05 与 REQ-06 本体。", "c03")
_oos("#11", "REQ-12 的原地修订动作，语义在 #03 与 REQ-12 本体。", "c04")
_oos("#11", "REQ-14/17 的原地修订动作，语义在 #04 与 REQ-14/REQ-17 本体。", "c05")
_oos("#11", "REQ-142/143 的原地修订动作，语义在 #05 与 REQ-142/REQ-143 本体。", "c06")
_oos("#11", "「明确不动」名单声明，不新增能力，故不产生 REQ 回指。", "c07")
_oos("#11", "约束性声明：AC-17 属 REQ-11 不得退役/改写，AC-22/23 随 REQ-16 保留；无新增。", "c08")
_oos("#11", "旧机制只读兼容与 M9 收口退役口径，已并入 REQ-167 正文。", "c09")
_oos("#11", "编号草案标题，正式号以 PRD rev37 为准。", "c10", "c11")
_oos("#11", "编号草案映射行，需求正文分别见 #02/#04/#06/#07/#08/#09/#10。",
     "c12", "c13", "c14", "c15", "c16", "c17", "c18", "c19", "c20", "c21", "c22")
_oos("#11", "净新增能力汇总标题，逐条见 c24/c25。", "c23")
_oos("#11", "汇总行：#07 已由 REQ-162（status/watch）与 REQ-163（通知信封）承载。", "c24")
_oos("#11", "里程碑顺延说明（tick 改挂 M9），由 plan.milestones.json 承担。", "c25")


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _dump(path: Path, data: dict) -> None:
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n",
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--dry", action="store_true")
    args = ap.parse_args(argv)

    coverage = _load(COVERAGE)
    anchors = coverage["anchors"]
    ours = {f"{DOC}{k}": v for k, v in SECTION.items()}
    missing = [k for k in ours if k not in anchors]
    if missing:
        print(f"FATAL: coverage 缺锚点骨架 {missing}；先跑 codist.sources init")
        return 2
    for key, entry in ours.items():
        anchors[key].update(entry)
        if entry["verdict"] == "out_of_scope":
            anchors[key].pop("target", None)
        else:
            anchors[key].pop("reason", None)

    claims_doc = _load(CLAIMS)
    claims = claims_doc["claims"]
    ours_c = {f"{DOC}{k}": v for k, v in CLAIM.items()}
    missing_c = [k for k in ours_c if k not in claims]
    if missing_c:
        print(f"FATAL: claims 缺条款骨架 {len(missing_c)} 条，例 {missing_c[:3]}")
        return 2
    for key, entry in ours_c.items():
        claims[key].update(entry)
        if entry["verdict"] == "out_of_scope":
            claims[key].pop("target", None)
        else:
            claims[key].pop("reason", None)

    # 只允许 96 条本节条款，多一条就是切分漂移。
    section_ids = [k for k in claims if k.startswith(DOC)]
    if len(section_ids) != 96:
        print(f"FATAL: 本节条款数 {len(section_ids)} != 96（文档被改过？）")
        return 2

    print(f"coverage: {len(ours)} 个锚点判定；claims: {len(ours_c)} 条条款判定")
    by_target: dict[str, int] = {}
    for entry in ours_c.values():
        target = entry.get("target") or "<out_of_scope>"
        by_target[target] = by_target.get(target, 0) + 1
    for target in sorted(by_target):
        print(f"  {target}: {by_target[target]} 条")
    if not args.write:
        print("（dry-run：未写盘；加 --write 落盘）")
        return 0
    _dump(COVERAGE, coverage)
    _dump(CLAIMS, claims_doc)
    print("已写盘 coverage.json 与 claims.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
