"""从 DRW-0043/T01 生成 DRW-0044 rev1 草稿（操作员裁决 B：终态 closed 优先、顺序无关）。"""

import json
from pathlib import Path

SRC = Path("drawings/DRW-0043.md")
OUT = Path("dispatch/M9/DRAW-0044/DRW-0044.draft.md")

raw = SRC.read_text(encoding="utf-8")
fence = "```" + "codist-drawing"
start = raw.index(fence) + len(fence)
end = raw.index("```", start)
block = json.loads(raw[start:end])

task = block["tasks"][0]
block = {
    "schema": block["schema"],
    "drawing_id": "DRW-0044",
    "revision": 1,
    "milestone": block["milestone"],
    "title": "M9 修复：评审/债务/透镜 9 条 P2（终态 closed 优先、顺序无关）",
    "prd": block["prd"],
    "architecture": {
        "arch": block["architecture"]["arch"],
        "layers": block["architecture"]["layers"],
        "modules": [m for m in block["architecture"]["modules"] if m["id"] != "supervisor_preview"],
        "forbidden_edges": block["architecture"]["forbidden_edges"],
        "ceilings": {"file_lines": 2200, "method_lines": 150, "type_members": 24},
        "entrypoints": [e for e in block["architecture"]["entrypoints"] if e["id"] == "EP-01"],
        "wiring": [],
    },
    "entry": "T01",
    "scope": {"req_refs": ["REQ-169", "REQ-174"], "ac_refs": ["AC-195", "AC-200"]},
    "forbidden": block["forbidden"],
    "tasks": [task],
}

old_wiring = {w["id"]: w for w in json.loads(raw[start:end])["architecture"]["wiring"]}
for wid in ("W-01", "W-02", "W-04"):
    w = old_wiring[wid]
    if wid == "W-04":
        w = {**w, "id": "W-03"}
    block["architecture"]["wiring"].append(w)

task["order_reason"] = (
    "九条都在同一条「评审入口 → 债表读写 → 争议/豁免合并 → 透镜作答核对」链上，且 review.py 的自取锁与服务自取锁"
    "是同一个调用点的两面：只修一边会让 CLI 与 API 继续各决定一次事务起点。九条共用同一组回归跑道"
    "（dispute_atomic / single_read / concurrency / p2_debt_gate / review_lenses / supervisor_wake），"
    "一次统筹能避免反复改同一段合并分支。它由 DRW-0043/T01 升格而来：那张图的 expected 冻结在"
    "「waived 优先」口径，与已关闭的 D-28e341c7 F-02 及 P2-0004 既有断言冲突；操作员 2026-11-28 裁决"
    "取「永久修复优先于有时限豁免」，故另开本图，DRW-0043/T01 以 task.skipped(superseded) 交接。"
)

for item in task["expected"]:
    if item["id"] == "X-03":
        item["assert"] = (
            "同一 ID 的 closed 与合法 waived 无论谁先落盘都收敛为 closed 并剥离 waiver"
            "（永久修复优先于有时限豁免，沿用已关闭 D-28e341c7 F-02 的已决口径）；"
            "可重试的快照竞争传播原始错误码 E_LEDGER_BUSY，不再伪装成 E_REVIEW_DEBT_SHAPE。"
        )

fails = task["done_when"]["fail"]
task["done_when"]["fail"] = [
    "同 ID 的 closed 与 waived 合并仍取决于写入顺序，或豁免仍能覆盖已修复的 closed，或可重试竞争仍报债表形状错误"
    if "waived" in item else item
    for item in fails
]

for dl in task["deliverables"]:
    if dl["id"] == "D-02":
        dl["shape"] = (
            "投影后复检 WAL 与主表；稳定路径单次读取；同 ID 终态与写入顺序无关地收敛为 closed"
            "（剥离 waiver，永久修复优先）；可重试竞争传播 E_LEDGER_BUSY 而非形状错误；review_debt.py 不超过 1988 行"
        )

for step in task["steps"]:
    if step["n"] == 2:
        step["do"] = step["do"].replace(
            "③同 ID 合并按 closed < waived 取高并保留 waived 的授权与到期；",
            "③同 ID 合并与写入顺序无关地收敛为 closed 并剥离 waiver（永久修复优先，保留既有 P2-0004 断言不动）；",
        )

prose = """# DRW-0044 M9 修复：评审/债务/透镜 9 条 P2（REQ-169 / REQ-174）

> rev1（2026-11-28T23:55:00+08:00）：M9 收口班的第三张修复图。它是 `DRW-0043/T01` 的升格版。
>
> 起因：`DRW-0043/T01` 未改一行代码就报出规格冲突——它要求「同 ID 的 `closed` 与随后提交的合法 `waived`
> 按图纸取 waived」，而这条与**已关闭**的 `D-28e341c7 F-02`（豁免覆盖已修复的 closed 后，豁免到期会让
> 已修债务重新阻塞收口）及 `tests/test_review_debt_dispute_atomic.py:186-193`（P2-0004）逐条相反的断言冲突。
> 操作员 2026-11-28 裁决：**取永久修复优先于有时限豁免**（方案 B），终态与写入顺序无关地收敛为 `closed`。
> `DRW-0043/T01` 的 `expected` 属冻结字段、无法在原图改写，故另开本图承接全部九条；`DRW-0043/T01` 以
> `task.skipped(kind=superseded, superseded_by=DRW-0044/T01)` 交接，原图的 3 条预览 P2 仍由 `DRW-0043/T02` 完成。
>
> 本图装 9 条：`D-24d8b225` F-05/F-06、`D-ceeceaf8` F-32-01/02/03、`D-c8f3d106` F-01、`D-5c37a92c` F-01/F-02、
> 以及 F-32-01 的终态口径（与 F-32-02/03 同源）。
>
> 不做的事：不动 `supervisor_wake.py`（保护路径）、`supervisor_preview.py`（DRW-0043/T02 写集）、
> `ledger_store.py`；不改冻结字段；不删既有断言；不做 Git 写操作。

## 1. 范围

| 项 | 内容 |
|---|---|
| 里程碑 | M9（单任务修复图，接替 `DRW-0043/T01`） |
| 需求 | `REQ-169`（账本四层投影与历史查询）、`REQ-174`（评审透镜与 P2 债表） |
| 验收 | `AC-195`（c1 四层过滤、c2 L4 只在 close 且 P2 阻塞、c3 四层逐字节一致）、`AC-200`（c1–c4 自动推进与唤醒包） |
| PRD | `PRD-0001` rev43（`72944783618d535635e1f70ce3176d233016b135c2768650fa006bee66271181`） |
| ARCH | `ARCH-0001` rev47（`68f57278cd69a580ef2f7a9e4f8d4ee08c92566a74f4848c07a6b7f2cc5dbd34`） |
| 任务 | `T01`（`kind=fix-only`，单任务） |
| 写集 | `src/codist/review.py`、`src/codist/review_debt.py`、`src/codist/review_lenses.py` + 8 个测试文件 |

## 2. 判据（要达成的性质）

1. **一处决定事务起点**：评审入口不再自己取账本锁再让服务跳过取锁；CLI 与 API 走同一条持锁操作。
2. **投影与账本同一时刻**：只读投影在读完账本并算出结果后复核 WAL 与主表，变化即重试；稳定路径只读一次。
3. **终态收敛、错误分类**：同一 ID 的 `closed` 与合法 `waived` 与写入顺序无关地收敛为 `closed` 并剥离 waiver
   （永久修复优先，沿用 `D-28e341c7 F-02` 的已决口径）；可重试快照竞争传播原始错误码，不伪装成债表损坏。
4. **回归锁住行为**：别名回退与 delta 受保护键的增删都有正反用例；提示词回归在输入快照之外断言七字段。

"""

body = json.dumps(block, ensure_ascii=False, indent=2)
footer = """
## 3. 缺口清单

1. [P2] **升格关系**：本图承接 `DRW-0043/T01` 的全部九条；原任务以 `task.skipped(superseded)` 交接，P2 债表不改归属。
2. [P2] **终态口径**：只按操作员裁决 B 改「谁赢」，同时做到两个方向都收敛为 `closed`，消除顺序依赖；既有 P2-0004 断言一行不动。
3. [P2] **只改测试不算修好**：别名回归必须让「移除 casefold 回退」真的变红；`X-04` 与 `C-03` 挡这一手。
4. [P2] **单读不许退化**：`review_debt.py` 已由 `DRW-0035` 落地无 WAL 单读快路径，本轮只在 `F-06` 改动中保持并加双计数回归。
5. [P3] **行数**：`review_debt.py` 棘轮零余量（1988 行）、`review_lenses.py` 398 行；先腾再增，不许为腾行删判据。

## 4. 处置

| 编号 | 处置 |
|---|---|
| 1 | 已闭环：图头与 `order_reason` 写明升格关系；`DRW-0043` 交接口径见账本 `task.skipped`。 |
| 2 | 已闭环：`X-03`、`D-02` 与 `steps[1]` 都写成「与顺序无关收敛为 closed」，双向对称。 |
| 3 | 已闭环：`X-04` 要求参数化两组别名输入，并写明只提交歧义拼写裁决仍不推进。 |
| 4 | 已闭环：`D-02` 写明「稳定路径单次读取」，`C-01` 红证与 `C-02` 绿证都含双计数用例。 |
| 5 | 已闭环：写进 `must_not`、`D-02` 与 `done_when.fail`。 |

## 5. 我确认没问题的点

- 只有一个 `fix-only` 任务、三个实现文件；没有新增 build 任务、没有改 scope 或 milestone、没有动 ADR/层/边/technology。
- `supervisor_wake.py`、`supervisor_preview.py`、`ledger_store.py` 在禁改清单里；回归跑道文件一行不改。
- 判据只收紧：终态只改「谁赢」且双向对称，错误码传播只是把原始码透出，P0/P1 门禁与既有断言一条不放宽。
"""

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(prose + "```codist-drawing\n" + body + "\n```\n" + footer, encoding="utf-8", newline="\n")
print("wrote", OUT, "task", block["tasks"][0]["task_id"], "wiring", [w["id"] for w in block["architecture"]["wiring"]])
