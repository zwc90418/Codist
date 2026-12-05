<!-- preflight: task=DRW-0025/T04 drawing=DRW-0025 stage=build write=src/codist/supervisor_queue.py,src/codist/supervisor.py,tests/test_supervisor_queue.py -->

# T04：`supervisor_queue`（queue.json 原子读写 + 入队校验 + repair 压栈/弹回 + 队列耗尽分流）

按 `drawings/DRW-0025.md`（rev1）的 **T04** 施工。上游 pin：PRD **rev40**、ARCH **rev37**（`517a9eb1…`）。
T01/T02/T03 均已 `task.completed`（seq 429/432/435）；`task.activated` **seq 436**。
`py -X utf8 -m codist.next --json` 的 `target` 应为 `DRW-0025/T04`。

## 硬规矩（与 T02/T03 相同，违反任何一条本轮作废）

1. 只申请不自裁：说不清或要改白名单外文件 → `blocked.md`（`STATUS: blocked` + `PROPOSE:` + 理由）停手。
2. **禁止写**：`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`reqdiscuss/**`、
   `docs/plan.milestones.json`、`docs/MILESTONES.draft.md`、`docs/prd-contract-baseline.json`、
   `docs/PROGRESS.md`、`src/codist/arch_ratchet.py`、`src/codist/closure_model.py`、`src/codist/portability.py`。
3. 不写 Git、不写**仓库**账本（测试只在临时根造账本）、不跑 `drawing check --stage full`、不跑全量套件。
4. 先红后绿：`QueueOrder.test_three_drawings_in_order` 必须先是真失败（`AssertionError`，非 `ImportError`）。
5. 报告只在评审产物落盘后写。
6. **不新增错误码**（用现有 `E_SUPERVISOR_QUEUE_INVALID` / `E_SUPERVISOR_QUEUE_CYCLE`）；确需新码 → `blocked.md`。

## 交付（图里 T04 的 6 步）

1. `src/codist/supervisor_queue.py`（domain，≤400 行）+ `supervisor.py` 的 `queue add|drop|list`：
   `run/supervisor/queue.json`，schema `codist/supervisor-queue@1`，**同目录临时文件 + `os.replace`** 原子写；
   **不入账本**；1 激活 + 有序 pending。
2. 入队校验（全部 fail-closed）：未注册图纸、重复入队、**跨图 `depends_on` 拓扑倒置**（后图被前图反向依赖）、
   损坏/截断 `queue.json`、以及环（`E_SUPERVISOR_QUEUE_CYCLE`）。
3. repair 图压栈：独立 repair 图可抢占激活；其 `drawing.closed` 后**自动弹回**原主激活图并继续未完任务。
4. 阶段代签委派：有范围匹配的委派时从已注册 PRD 自动推进到施工；**缺该阶段委派**时停 `BLOCK_CONFIRM_REQUIRED`。
5. 队列耗尽分流：pending 为空且**覆盖当前里程碑全部 REQ** → 进 `stage=close`、生成 L4 并唤醒收口；
   **未覆全** → 仅停机待命，**不进** `stage=close`。
6. 时钟注入、错误分类（business_reject / input_error / conflict）与稳定键序序列化（`sort_keys`）。

数据来源一律**只读**：图纸用 `drawings/REGISTRY.json` + `codist.drawing_parse`，账本用 `Ledger`，
里程碑/REQ 覆盖用 `codist.milestones` / `codist.prd_parse` 的只读 API。**不许**自己解析 PRD 正文之外的字段。

## 自评审（只读；按契约范围判）

```
codex exec -m gpt-6.2-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/DRW-0025/T04/codex-r1.md -
```
提示里写死：**每条 finding 必须引用图里 T04 的 `expect`/`must_not` 或 PRD `AC-199` 具体子条款**；
引用不上的只能标 `advisory`（不进 verdict 的 P0/P1）。`codex-r1.json` 形状照 `dispatch/DRW-0025/T03/codex-r5.json`，
`findings` 带 `"scope": "contract"|"advisory"`。P0/P1 修完再复审；**最多 3 轮**，第 3 轮仍不收敛就把
剩余项写 `known-risks.md`（owner=supervisor, due=2026-12-31）后落 `report.md`。

## 证据落盘

`dispatch/DRW-0025/T04/run/01..06-*.out`（六条 `steps[].run.cmd` 逐字）、`07-targeted.out`
（`py -X utf8 -m unittest tests.test_supervisor_queue tests.test_supervisor_loop tests.test_supervisor_budget`）、
`08-arch-check.out`（`py -X utf8 -m codist.arch check arch/ARCH-0001.md`，0 findings）。
