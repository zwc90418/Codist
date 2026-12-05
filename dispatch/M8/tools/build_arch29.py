"""Build ARCH-0001 rev29: pin PRD rev37, register 13 planned M8 modules + ADR-019."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(r"F:\codist")
DOC = ROOT / "arch" / "ARCH-0001.md"
FENCE = "```codist-arch"

NEW_MODULES = [
    ("review_lenses", "review", "domain"),
    ("arch_rubric", "review", "domain"),
    ("review_report", "review", "service"),
    ("code_bundle", "review", "service"),
    ("worker", "worker-runtime", "cli"),
    ("worker_status", "worker-runtime", "io"),
    ("worker_notifier", "worker-runtime", "io"),
    ("ledger_view", "ledger", "service"),
    ("deferred_resume", "plan", "domain"),
    ("teaching_cards", "tooling", "service"),
    ("agents_config", "agent-channels", "io"),
    ("config", "agent-channels", "cli"),
    ("channel_adapter", "agent-channels", "adapter"),
]

M8_REQS = ["REQ-12", "REQ-13", "REQ-14", "REQ-16", "REQ-17"] + [f"REQ-{n}" for n in range(158, 169)]

TARGET_STATEMENT = (
    "M8 的 worker 入口、评审报告与透镜、通道配置与薄适配、只读四层投影、"
    "延迟恢复提示、教学卡与骨架：13 个规划模块按 REQ-12/13/14/16/17 与 REQ-158..168 落地。"
)

ADR_019 = {
    "id": "ADR-019",
    "gap": "同一份受审材料既能由 --task 又能由 --artifact 指定，通道又各自组装 argv，容易长出第二个评审真值",
    "options": "保留 --task 与 --artifact 双签名 / 只认本地预筛生成的 code-bundle.json 作单一签名 + 通道薄协议只暴露 probe/execute / 每个通道各写一套编排",
    "decision": (
        "受审对象只有一个：本地机器预筛确定性生成的 dispatch/<图>/<任务>/code-bundle.json，"
        "报告输入哈希绑定该清单字节与受审材料；--task 只是定位同一清单的便捷入口，不构成第二签名，"
        "报告不得脱离清单验收。通道只实现 probe(group)->ProbeResult 与 execute(group,request)->ExecResult，"
        "argv 组装、EOF 处理、流式落盘与超时进程树回收由共用基座承担；custom-cli 只许六个占位符且 shell=False。"
    ),
    "owner": "operator",
    "revisit": (
        "若出现必须脱离 code-bundle 才能评测的受审对象（例如跨仓联调制品），"
        "再加显式 artifact 种类并升 schema，而不是让 --task 长出第二套真值。"
    ),
}

PROSE = """## rev29 变更说明（M8 规划：十三模块 planned，钉 PRD rev37）

> 变更范围：① `prd` pin 从 rev36 升到 **PRD-0001 rev37**（`{hash}`）；
> ② 预登记 13 个 M8 `planned` 模块并全部写入 `target_state` 的 `M8` 行：
> `review_lenses`（`review`/`domain`）、`arch_rubric`（`review`/`domain`）、
> `review_report`（`review`/`service`）、`code_bundle`（`review`/`service`）、
> `worker`（`worker-runtime`/`cli`）、`worker_status`（`worker-runtime`/`io`）、
> `worker_notifier`（`worker-runtime`/`io`）、`ledger_view`（`ledger`/`service`）、
> `deferred_resume`（`plan`/`domain`）、`teaching_cards`（`tooling`/`service`）、
> `agents_config`（`agent-channels`/`io`）、`config`（`agent-channels`/`cli`）、
> `channel_adapter`（`agent-channels`/`adapter`）；
> ③ `target_state` 新增 `M8` 行，`req_refs` 认领 `REQ-12`/`REQ-13`/`REQ-14`/`REQ-16`/`REQ-17`
> 与 `REQ-158..168`；`REQ-169`（L3/L4 投影）随唯一消费者归 M9，本版不登记模块；
> ④ 新增 **ADR-019**（受审对象单一签名与通道薄协议）；
> ⑤ 散文区原样保留 rev25 的棘轮基线标记行（`marker == parent_marker`），不新增基线文件、
> 不改 `arch/ratchet.json`；13 个计划模块保持 `status: "planned"`，不为尚未存在的源码
> 填写 `current_state` 证据。施工期 `arch check` 对已落盘的 planned 模块只出
> `W_ARCH_PLANNED_MATERIALIZED` 告警；转正（`status: "existing"`）留到下一版，转正前禁止收口。
"""


def prd_rev37_hash() -> str:
    reg = json.loads((ROOT / "prd" / "REGISTRY.json").read_text(encoding="utf-8"))
    for entry in reg["entries"]:
        if entry.get("prd_id") == "PRD-0001" and entry.get("revision") == 37:
            return entry["prd_hash"]
    raise SystemExit("registry has no PRD-0001 rev37")


def main() -> int:
    text = DOC.read_text(encoding="utf-8")
    m = re.search(r"```codist-arch\n(.*?)\n```", text, re.S)
    if not m:
        raise SystemExit("no codist-arch block")
    block = json.loads(m.group(1))

    if block["revision"] != 28:
        raise SystemExit(f"expected rev28, got {block['revision']}")

    prd_hash = prd_rev37_hash()
    block["revision"] = 29
    block["title"] = "codist 的系统架构（rev29：M8 十三模块规划）"
    block["prd"] = {"id": "PRD-0001", "rev": 37, "hash": prd_hash}
    block["confirmation"] = {
        "by": "supervisor",
        "at": "2026-11-23T08:35:00+08:00",
        "capability_ref": "operator@2026-11-23T01:45+08:00:M8-ARCH29",
        "reason": (
            "M8 夜间值守（操作员授权全链代签）：ARCH rev28 只钉 PRD rev36，把 pin 跟到 rev37，"
            "预登记 M8 的 13 个 planned 模块并补 target_state 的 M8 行与 ADR-019；"
            "模块保持 planned，源码落地后另升一版转正。"
        ),
    }

    existing = {mod["id"] for mod in block["modules"]}
    for name, component, layer in NEW_MODULES:
        if name in existing:
            raise SystemExit(f"module {name} already registered")
    block["modules"].extend(
        {"id": name, "component": component, "layer": layer, "status": "planned"}
        for name, component, layer in NEW_MODULES
    )
    # 保持既有 121 条顺序不变，新 13 条按上表顺序追加（列表顺序本身就是确定性声明）。

    block["target_state"].append(
        {
            "id": "M8",
            "statement": TARGET_STATEMENT,
            "modules": [name for name, _c, _l in NEW_MODULES],
            "req_refs": M8_REQS,
        }
    )

    adr_ids = {adr["id"] for adr in block["adrs"]}
    if "ADR-019" in adr_ids:
        raise SystemExit("ADR-019 already present")
    block["adrs"].append(ADR_019)

    dumped = json.dumps(block, ensure_ascii=False, indent=2)
    new_text = text[: m.start(1)] + dumped + text[m.end(1):]

    # 版本说明插在标题之后、rev28 说明之前，保持「新在上」的顺序。
    anchor = "## rev28 变更说明"
    if anchor not in new_text:
        raise SystemExit("cannot find rev28 heading")
    prose = PROSE.replace("{hash}", prd_hash[:16] + "…")
    new_text = new_text.replace(anchor, prose + "\n" + anchor, 1)

    DOC.write_text(new_text, encoding="utf-8")
    print(f"rev29 written: prd rev37 {prd_hash[:12]}… modules={len(block['modules'])} "
          f"target_state={len(block['target_state'])} adrs={len(block['adrs'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
