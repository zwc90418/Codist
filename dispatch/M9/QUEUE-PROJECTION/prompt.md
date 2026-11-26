# 本班职责：修复 REQ-169 队列激活未投影到 next 路由事实（M9b 交接阻断）

你是施工 worker。本单只修一个真实缺陷，**不要扩大范围**，**不要重构**。

## 缺陷（已由督导实测定位，不是猜测）

M9b 把四张待建图（DRW-0027…0030）入队后首次启动机器督导 `codist.supervisor run --max-ticks 2`，结果**没有派工，反而推了一张“可以收口 M9”的假唤醒**并停机：

```
{"action":"wake","trigger":"stage=close","head_seq":474,"milestone":"M9",
 "reason":"queue exhausted and closed drawings cover the milestone",
 "missing_projection":"REQ-169","wake_packet":"run/supervisor/wake_packet.json"}
```

事实探针（`next.collect_facts` + `next_model.select_stage` 实测）：

```
n events 474 head 474 drawing.activated      <- seq 474 = drawing.activated DRW-0027
stage close
active_drawing  null
drawing         {"id": "DRW-0026", "revision": 2, ...}   <- 已被 drawing.closed 的上一张图
task_states     {"T01": "accepted", "T02": "accepted", "T03": "accepted"}
pending_task    null
```

根因：`src/codist/next.py::_latest_drawing_for` **只遍历 `drawing.validated`**，完全不看 `drawing.activated` / `drawing.closed`。于是：

- 队列把 DRW-0027 激活（seq 474，payload `{"drawing": {"id": "DRW-0027", "rev": 1}}`）；
- 但 `collect_facts` 仍取最后一张 validated 的图（DRW-0026 rev2，seq 456，已 closed、三个 task 全 accepted）；
- 于是 `_pending_task` 为 null、`select_stage` 返回 `close`；
- `supervisor_wake._tick` 据此发 `stage=close` 唤醒并 `request_stop`，机器督导在第一次接手时就自我停机。

这正是 REQ-169 在唤醒包里标出的 `missing_projection`：**队列侧的激活事实没有被投影进 next 路由**。此前所有施工都是手工派工、`run/supervisor/queue.json` 从未生成过，所以这条路径从未被真实执行过——这不是回归，是从未跑通。

## 必须达成（可执行判据）

1. 当账本里存在“更晚的 `drawing.activated` 且该图没有被 `drawing.closed`”时，`next.collect_facts(root)` 的 `facts["drawing"]` 必须是**那张被激活的图**（按 `drawing_id` + `revision` 读注册块），`facts["active_drawing"]` 必须非 null，`next_model.select_stage(facts)` 必须是 `"dispatch"`。
2. 某张图写了 `drawing.closed` 之后，无论它的 `drawing.validated` 多晚，都**不得**再被选成 `facts["drawing"]`。
3. 没有 `drawing.activated` 事件的旧账本（M1–M8 的全部既有流程）行为**逐字节不变**：仍取 `milestone` 命中的最后一条 `drawing.validated`。既有测试一条都不许改语义。
4. 当前真实账本（head_seq=474）跑出的结果必须是：`stage=dispatch`、`drawing.id=DRW-0027`、`pending_task.task_id=T01`。

## 落地范围（只许动这些）

- `src/codist/next.py`（当前 635 行，`arch/ratchet.json` 上限 **641** 行——只有 6 行余量；不许用让 `enumerate_inventory` 看不见的折叠写法，不许靠加文件绕门禁）
- `tests/test_next_stage.py` 或 `tests/test_next.py`（新增用例；既有断言语义一字不改）

**禁改**：`src/codist/supervisor_queue.py`、`src/codist/supervisor_wake.py`、`src/codist/supervisor.py`、`drawings/**`、`ledger/**`、`prd/**`、`arch/**`、`docs/PROGRESS.md`、`run/**`。

理由：本缺陷的权威归属在 next 路由侧（`drawing.activated` 的投影），修 supervisor 侧只会把同样的错误再写一遍。

## 步骤

1. **先写红探针**：新增用例构造事件序列 `validated(DRW-A) → closed(DRW-A) → validated(DRW-B) → activated(DRW-B)`，断言 `collect_facts` 选 DRW-B 且 `select_stage == "dispatch"`；再构造 `activated(DRW-A) → closed(DRW-A)` 断言不得选 DRW-A。跑 `{python} -m unittest` 确认**先红**。
2. 改 `next.py`：让当前图判定优先采用“最后一张 `drawing.activated` 且其 `drawing_id` 不在 `drawing.closed` 集合里”的图；没有激活事件时回退到现有 `_latest_drawing_for` 语义。注意 `drawing.activated` 的 payload 形状是 `{"drawing": {"id": ..., "rev": ...}}`，与 `drawing.validated` 的 `{"drawing_id": ..., "revision": ...}` **不同**，别混用字段名。
3. 跑真实账本探针，确认 `stage=dispatch / DRW-0027 / T01`。
4. 跑靶向测试 + 13 门禁 + 全量套件，全部落盘。

## 证据命令（逐条落盘到 `dispatch/M9/QUEUE-PROJECTION/run/`）

| id | 命令 | 期望 |
|---|---|---|
| C-01 | `{python} -m unittest tests.test_next_stage` | 退出 0，且包含新增两条用例 |
| C-02 | `{python} -m unittest tests.test_next tests.test_next_stage tests.test_next_preflight tests.test_next_model_preflight tests.test_next_model_preflight_readonly` | 退出 0 |
| C-03 | 真实账本探针（打印 `stage`/`drawing.id`/`pending_task`） | `dispatch` / `DRW-0027` / `T01` |
| C-04 | `{python} dispatch/M9/gates.py --milestone M8 --no-suite` | 13 条全 `exit=0`，末行 `ALL GREEN` |
| C-05 | `{python} -m unittest discover -s tests -t .` | 全绿（当前基线 3731 tests；只允许因为新增用例而上升） |

## 硬约束

- 一个事实一个权威：状态只从账本派生；不许把 `drawing.activated` 的判定塞进 `supervisor.py`。
- 不要动 `ledger/current.jsonl`、不要写 `run/supervisor/**`、不要删 `run/supervisor/wake_packet.json`（那张假唤醒由督导处置）。
- 不许放宽任何既有断言；不许跳过或 `@skip` 任何用例。
- `next.py` 超过 641 行一律不许提交；压缩注释可以，删既有校验不行。
- 施工期间不写 Git 提交。

## 自评审（必须做，落盘后才写 report）

评审者只读、不许跑测试套件（会挂死）：

```
py -X utf8 scripts/review.py --prompt-file dispatch/M9/QUEUE-PROJECTION/review-task.md --out dispatch/M9/QUEUE-PROJECTION/review-r1.md --model gpt-6.2-astra --timeout 1800
```

`review-task.md` 里写清：本单改动、5 条判据、diff 摘要。P0/P1/P2 修完再复审，直到 0 条。

## 报告

写 `dispatch/M9/QUEUE-PROJECTION/report.md`，结构：

```
STATUS: done | blocked
CHANGED: <逐文件 + 行数>
EVIDENCE: C-01..C-05 的退出码与关键输出摘要
RULING: <与 5 条判据逐条对应>
REVIEW: <最终轮 P0/P1/P2/P3 计数>
NEXT: <已知残留，没有就写 none>
```

`report.md` 只能在评审报告落盘之后写。
