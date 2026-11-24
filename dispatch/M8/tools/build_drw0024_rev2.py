"""生成 DRW-0024 rev2 候选（一次升版做完四件事）。

1. 重钉：`architecture.arch` rev29 → 目标版（默认 rev31，等 ARCH rev31 注册后跑）。
2. 声明回登：把 T01–T05 实际改过但 rev1 没登记的文件补进 `declarations.modified` / `created`
   （清单来自 `dispatch/M8/tools/drawing_decl_audit.py`，不是回忆）。
3. 假消费边：删掉 `T02/D-01`、`T02/D-02` 的 `consumes: code_bundle#CodeBundle`（domain 消费 service，
   层方向违法），改挂到 `EP-06.consumes: review_report#ReviewReport`（cli → service，合法）。
4. 契约补登：`T02/D-01` 的 shape 写明纪律清单的唯一权威是 `codist/discipline@1`
   （`arch/discipline.json`），不内嵌副本。

只写 `dispatch/M8/M8B/` 下的候选文件，不动 `drawings/`；apply 走 `codist.drawing amend --reason repair --of 1`。
"""

from __future__ import annotations

import copy
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from codist import declarations  # noqa: E402
from codist.ledger_store import Ledger  # noqa: E402

DOC = ROOT / "drawings/DRW-0024.md"
OUT = ROOT / "dispatch/M8/M8B/DRW-0024.rev2.md"
BLOCK_OUT = ROOT / "dispatch/M8/M8B/DRW-0024.rev2.block.json"
CAP = "operator@2026-11-23T01:45+08:00:M8 夜间授权全链代签#DRW-0024-rev2-repin-and-declare"
AT = "2026-11-24T10:40:00+08:00"

#: 补登的声明。键是 task_id，值是 (kind, 条目列表)；每条 reason 必须能对上一次真实提交。
REPAIR: dict[str, dict[str, list[tuple[str, str]]]] = {
    "T01": {"modified": [
        ("tests/test_agents_config.py", "T01 轮次上限夹具：为 AC-193 的 max_rounds_reached 补通道零调用与产物不变断言（随 T02 提交）"),
        ("tests/test_review_channel.py", "T01 通道夹具：补 review run 的当次派发收据，使旧字节重验走各自当轮快照"),
        ("tests/test_worker_contract.py", "T01 worker 合同夹具：补束内字节重验所需的当次派发与通道收据"),
    ]},
    "T02": {"modified": [
        ("src/codist/agents_config.py", "T02 只读组声明：read_only 组字段参与 reviewer 解析（AC-18 的只读证明需要它）"),
        ("src/codist/review_channel.py", "T02 把 baseline 三透镜接进一次 execute，并从作答文件读正文（裁定五/六）"),
        ("tests/review_fakes.py", "T02 假通道与基准作答夹具（离线可跑整轮）"),
        ("tests/test_agents_config.py", "T02 只读组与轮次上限的支撑用例"),
        ("tests/test_code_bundle.py", "T02 给 code-bundle 正例补当次派发与通道收据"),
        ("tests/test_review_channel.py", "T02 一次调用与作答文件读取的支撑用例"),
        ("tests/test_review_model.py", "T02 delta 轮次轴的 net-0 迁移"),
        ("tests/test_worker_contract.py", "T02 review run 的 code 路径与作答文件用例"),
    ]},
    "T03": {"modified": [
        ("src/codist/review_record_gate.py", "T03 评审记录门改为同一次读取取 (path, sha256)，避免二次读到别的字节（裁定十七场外授权，rev1 漏登）"),
        ("tests/review_rubric/arch_macro/probe.py", "T03 arch 宏探针夹具（AC-184 历史回放需要它）"),
        ("tests/test_m6_review.py", "T03 axes 轴签名改为 [root,type,artifact,prior_report]，并从 Markdown 断言迁到 JSON 断言"),
        ("tests/test_review_record_gate.py", "T03 记录门的冒烟用例"),
    ]},
    "T04": {"modified": [
        ("src/codist/review_channel.py", "T04 正式 JSON 在同一轮锁内最后原子落位、不可覆盖；发布原语探针拒绝降级"),
        ("src/codist/review_checks.py", "T04 公开注册不再因冻结清单短路"),
        ("src/codist/review_record_gate.py", "T04 记录门与正式 JSON 真值同链（path/sha256 同一读）"),
        ("src/codist/submit.py", "T04 accept_code 与 review check 共用同一条报告验证链"),
        ("tests/fixtures/arch-history-45.json", "T04 清单只迁路径：RV-0007 旧字节移到 tests/fixtures/arch-history/（sha 未变）"),
        ("tests/test_agents_config.py", "T04 裁定十：轮次上限用例改用闭集内 finding 码并以前一轮正式 JSON 绑定"),
        ("tests/test_arch_rubric.py", "T04 arch 判据与报告 JSON 真值对齐"),
        ("tests/test_code_bundle.py", "T04 束验与报告绑定的支撑用例"),
        ("tests/test_m6_review.py", "T04 review run 产正式 JSON 后断言迁移"),
        ("tests/test_review_channel.py", "T04 发布接缝（提交点前/后、残留、原语不可用）用例"),
        ("tests/test_review_lenses.py", "T04 三透镜作答与正式报告同链的支撑用例"),
        ("tests/test_worker_contract.py", "T04 裁定十：ReviewEntry.test_c5 从 Markdown 围栏迁到正式 JSON"),
    ], "created": [
        ("tests/test_submit_review_report.py", "T04 accept_code 侧的发布/验收对照用例（新建）"),
        ("tests/fixtures/arch-history/RV-0007.json", "T04 把 reviews/RV-0007.json 的旧字节迁到此（逐字节相同，sha dd1734fa…）"),
    ], "removed": [
        ("src/codist/review_schema.py", "rev1 把它登记为 modified，但实测逐字节未改（净 0）；本版删掉这条不实声明，AC-24 的判据是它不变"),
    ]},
}

CONSUME_REF = {"kind": "symbol", "ref": "code_bundle#CodeBundle"}
DISCIPLINE_NOTE = ("；纪律清单的唯一权威是 `codist/discipline@1`（`arch/discipline.json`），"
                   "模块内不得内嵌副本或第二份常量表")

OLD_ARCH_ROW = "| ARCH | ARCH-0001 rev29（5 个模块在 rev29 里是 `planned`，本图落地后转 `existing` 由 rev30 一次做） |"
NEW_ARCH_ROW = "| ARCH | ARCH-0001 rev31（rev30 转正 10 个模块、rev31 转正最后 3 个并把棘轮基线按实测重冻；本图 rev2 重钉到 rev31） |"

SECTION = """## 6. rev2 变更说明（2026-11-24：重钉 ARCH rev31 + 声明回登 + 假消费边改挂）

> 触发：本图 rev1 是施工前画的，T01–T05 施工期间有 29 处**实际改动的文件没登记**（其中有 4 个是
> T03 场外授权、其余是督导在派工书里给的口头授权）。图上写空的，账就会说谎：`declarations` 是
> `codist.worker preflight` 与 `drawing check` 唯一的写集权威，漏登记就等于把越权写成合规。
> 同时 rev1 的 `T02/D-01`、`D-02` 声明 `consumes: code_bundle#CodeBundle`——`review_lenses` 是 **domain**、
> `code_bundle` 是 **service**，这是条**层方向违法**的假边（F04 修好检查器后立刻判 `E_LAYER_VIOLATION`）。

**本版四件事，范围与验收条款一字未改**

1. **重钉**：`architecture.arch` rev29 → **rev31**（rev30 把 10 个模块转正、rev31 把最后 3 个转正并把
   棘轮基线按实测重冻）。不重钉的话，本图在收口批会被判 `E_ARCH_STALE`。
2. **声明回登**：按 `dispatch/M8/tools/drawing_decl_audit.py`（按提交信息认领 `<Tnn> 施工`，逐条比对
   「图纸声明」与「实际改动」）把 28 条 `modified` / `created` 补进 T01–T05；并**删掉** rev1 把
   `src/codist/review_schema.py` 登记为 `modified` 的不实条目（实测逐字节未改，AC-24 的判据就是它不变）。
3. **假消费边改挂**：删掉 `T02/D-01`、`D-02` 的 `consumes`，把 `code_bundle#CodeBundle` 的消费关系挂到
   **`EP-02.consumes`**（T02 的测试入口驱动 `review run` 的 code 路径、吃 `code_bundle` 的 `code_facts`；
   生产者 T01 早于消费者 T02）。`review_report#ReviewReport` 仍走既有 `not_consumed` 豁免（同任务 CLI 专用）。
4. **契约补登**：`T02/D-01` 的 `shape` 写明纪律清单的唯一权威是 `codist/discipline@1`
   （`arch/discipline.json`）——T02 施工期新增的合同，rev1 只写在派工书里。

**不受理事实**：本版只改 `declarations` 与两个 `consumes`/`shape` 描述，**不动任何任务的
`traces`、`expected`、`done_when.evidence`**（这三类是 `accepted_freeze` 的冻结字段）。
即便如此，任务块字节变了，所以升版后**必须由督导逐条重写受理事实**（`task.completed` / `task.accepted`
带新 `object.rev`），不许复制旧断言——块的字节变了，"同一验收对新块成立"就是要重新声明一次。

"""

#: 章节插到 `## 4. 机器块` 之前（散文区末尾）
SECTION_ANCHOR = "\n## 4. 机器块"


def target_pin() -> dict:
    if len(sys.argv) > 1 and sys.argv[1] == "--pin":
        return {"arch_id": "ARCH-0001", "revision": int(sys.argv[2]), "hash": sys.argv[3]}
    for event in Ledger(ROOT).verified_events():
        if event.get("type") == "arch.registered":
            payload = event.get("payload") or {}
            last = {"arch_id": payload.get("arch_id", "ARCH-0001"),
                    "revision": payload.get("revision"), "hash": payload.get("arch_hash")}
    return last


def main() -> int:
    text = DOC.read_text(encoding="utf-8")
    match = re.search(r"```codist-drawing\n(.*?)\n```", text, re.S)
    if match is None:
        raise SystemExit("找不到 codist-drawing 块")
    block = json.loads(match.group(1))
    if block.get("revision") != 1:
        raise SystemExit(f"图纸 revision 是 {block.get('revision')}，本脚本只处理 rev1→rev2")
    new = copy.deepcopy(block)
    new["revision"] = 2
    pin = target_pin()
    if not pin.get("hash") or not pin.get("revision"):
        raise SystemExit(f"读不到目标 ARCH 钉子：{pin}")
    new["architecture"]["arch"] = pin
    new_tasks = {t["task_id"]: t for t in new["tasks"]}

    # 声明回登
    for tid, groups in REPAIR.items():
        task = new_tasks[tid]
        decl = task.setdefault("declarations", {})
        for kind in ("modified", "created"):
            for path, reason in groups.get(kind, []):
                bucket = decl.setdefault(kind, [])
                if any(item.get("path") == path for item in bucket):
                    continue
                bucket.append({"path": path, "reason": reason})
        for path, _reason in groups.get("removed", []):
            decl["modified"] = [item for item in (decl.get("modified") or [])
                                if item.get("path") != path]

    # 假消费边：删 D-01/D-02 的 consumes（domain→service 违法），
    # 真正的消费者是 T02 的测试入口 EP-02（它驱动 review run 的 code 路径、吃 code_bundle 的 code_facts）
    for deliverable in new_tasks["T02"].get("deliverables") or []:
        if deliverable.get("id") in ("D-01", "D-02"):
            deliverable.pop("consumes", None)
    for entrypoint in new["architecture"]["entrypoints"]:
        if entrypoint.get("id") == "EP-02":
            entrypoint["consumes"] = [dict(CONSUME_REF)]

    # 纪律契约写进 T02/D-01 的 shape
    for deliverable in new_tasks["T02"].get("deliverables") or []:
        if deliverable.get("id") == "D-01":
            if DISCIPLINE_NOTE not in str(deliverable.get("shape")):
                deliverable["shape"] = str(deliverable.get("shape", "")).rstrip("。") + DISCIPLINE_NOTE

    new.pop("confirmation", None)
    digest = declarations.drawing_hash(new)
    new["confirmation"] = {"by": "supervisor", "at": AT, "capability_ref": CAP, "drawing_hash": digest}
    body = json.dumps(new, ensure_ascii=False, indent=2)
    start = text.index("```codist-drawing\n") + len("```codist-drawing\n")
    end = text.index("\n```", start)
    prose = text[:start] + body + text[end:]
    if OLD_ARCH_ROW in prose:
        prose = prose.replace(OLD_ARCH_ROW, NEW_ARCH_ROW)
    elif NEW_ARCH_ROW not in prose:
        raise SystemExit("§1 的 ARCH 行既不是旧文本也不含新文本，拒绝盲改")
    if "## 6. rev2 变更说明" not in prose:
        if SECTION_ANCHOR not in prose:
            raise SystemExit("找不到 §4 机器块这个锚，拒绝盲插")
        prose = prose.replace(SECTION_ANCHOR, "\n" + SECTION + SECTION_ANCHOR.lstrip("\n"), 1)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(prose, encoding="utf-8", newline="\n")
    BLOCK_OUT.write_text(body + "\n", encoding="utf-8", newline="\n")
    added = sum(len(v.get("modified", [])) + len(v.get("created", [])) for v in REPAIR.values())
    print(json.dumps({"candidate": OUT.relative_to(ROOT).as_posix(), "pin": pin,
                      "drawing_hash": digest, "declared_entries": added,
                      "dropped": sum(len(v.get("removed", [])) for v in REPAIR.values())},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
