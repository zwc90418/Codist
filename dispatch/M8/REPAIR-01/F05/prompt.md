# F05：派工前置失守（`codist.next preflight`）

<!-- preflight: task=REPAIR-01/F05 order=dispatch/M8/REPAIR-01/F05/order.json stage=build write=src/codist/next.py,src/codist/codes.py,tests/test_next_preflight.py,dispatch/M8/tools/run_worker.py -->

你是施工 worker。按 `dispatch/M8/REPAIR-01/SPEC.md` 的 **F05** 施工。**先读 SPEC。**

## 为什么放 `next.py` 而不是 `worker.py`（这是裁定，不是建议）

`src/codist/worker.py` 现在是 **400/400 行**，而它**不在棘轮基线里**（未登记，硬限 400），
所以它**一行都不能长**。把 preflight 塞进 `worker.py` 就得先抽行，抽行又会牵动 `worker_runtime.py`
与 `ARCH` 的模块切片——那是 rev31 的活，不是本单的活。

`src/codist/next.py` 现在 **514/658 行**（余量 144），而且语义上更对：**preflight 判的是"这次该不该派"，
不是"怎么执行"**。所以：

- 新子命令是 `py -m codist.next preflight --prompt-file <p> [--json]`；
- `worker.py` / `worker_runtime.py` / `channel_adapter.py` **一个字都不许改**（写集里已列 no_write）；
- `run_worker.py` 在启动通道前调用它，**非 0 不启动**。

## 缺陷（本夜真实发生，不是推演）

M8a T07 交付了 `src/codist/worker.py`：它**运行时**才算三轴路由、在 `BLOCK_ROUTE_MISMATCH` 上拒跑、
跑前快照禁止写集。但督导派工时**绕过了它**：用 `dispatch/M8/tools/run_worker.py` 直接把手写 prompt
喂给通道。于是下面四类错误在派发前**没有任何一处拦截**，全部由 worker 在施工中途发现再 `propose` 回来：

| 本夜实例 | 后果 | 本该在派发前被拦 |
|---|---|---|
| 漏写 `task.activated`，`next` 只给"激活候选" | worker 第一轮空转 | 「目标任务不是 `current_task`」 |
| prompt 里写 `tests.test_review_checks`（模块不存在） | worker 停下来问 | 「回归命令里的测试模块不存在」 |
| 授权集漏了要改的文件（如 `arch/discipline.json`、测试夹具） | worker 撞写权限 | 「写集 ∉ 图纸 declarations / order.write」 |
| 收紧全局前置条件后旧夹具必红，但没在派发前告知 | worker 反复 `propose` | 「受影响测试不在写集内」 |

## 输入契约：prompt 里的机器头（本单同时定死格式）

prompt 前 10 行必须有一行，形如：

```
<!-- preflight: task=DRW-0024/T05 drawing=DRW-0024 stage=build write=src/codist/a.py,tests/test_a.py -->
```

修补单任务则用 `order=` 代替 `drawing=`：

```
<!-- preflight: task=REPAIR-01/F05 order=dispatch/M8/REPAIR-01/F05/order.json stage=build write=src/codist/next.py,src/codist/codes.py,tests/test_next_preflight.py,dispatch/M8/tools/run_worker.py -->
```

- `task` = `DRW-####/T##` 或修补单任务 `REPAIR-01/F0x`；`stage` ∈ `STAGES`；`write` = 逗号分隔相对路径（可空）。
- **图纸任务**（`drawing=DRW-####`）：写集权威 = 该 task 的 `declarations.created` / `declarations.modified`；
  第 1 条（当前任务）照判。
- **修补单任务**（`order=...json`，形状 `{schema:"codist/repair-order@1", task, write[], no_write[], spec}`）：
  写集权威 = `order.write`；`order.task` 必须等于 `task`；**第 1 条（当前任务）跳过**（修补单不在图纸任务集里）。
- 缺机器头 → block `E_PREFLIGHT_HEADER_MISSING`（message 给出上面两种模板之一）。
- 字段取值非法（stage 不在闭集、路径不是安全相对路径、`write` 里出现绝对路径或 `..`）→ `E_FIELD_OUT_OF_RANGE`。

## 四类 block

1. **目标任务是当前任务**：`preflight.task` 必须等于 `next` 事实里的当前任务（`route["target"]`）；
   不等 → `BLOCK_ROUTE_MISMATCH`，message 同时给出 `next` 实际指向谁。（T01 第一轮空转就是这条。）
2. **三轴一致**：`stage` 与 `next_tool.recommendation(facts)` 的 `stage` 不一致 → `BLOCK_ROUTE_MISMATCH`
   （沿用 `_run` 现有判据与文案口径，抽公共函数，别复制两份判定）。
3. **回归命令存在**：prompt 全文匹配 `tests\.(test_[A-Za-z0-9_]+)` 的每个模块，`tests/<name>.py` 必须存在；
   缺 → `E_PREFLIGHT_TEST_MISSING`（新码，登记进 `codes`，带可执行 fix），message 列出缺失模块。
4. **写集被授权**：机器头 `write=` 的每个路径必须逐字出现在权威声明里（见上）；
   不在 → `E_PREFLIGHT_WRITE_UNAUTHORIZED`（新码，带可执行 fix），message 列出越权路径与权威声明条目。

## 一类 warn（不 block，但必须出现在回执里）

5. **受影响测试不在写集**：扫 prompt 里出现的命令入口（如 `-m codist.review run`、`-m codist.submit`），
   在 `tests/*.py` 里 grep 同一入口字面量，减去 `write=` 集合
   → `W_AFFECTED_TEST_OUTSIDE_WRITES`，列出文件。

## 输出

`--json`：`{"ok": bool, "blocks": [{code, message, path}], "warns": [...], "route": {...}, "task": ...}`，
退出码 0 / 2。人读模式：每个 block 一行 `CODE path: message`。
**不许**在 preflight 里写任何文件（账本、registry、`dispatch/` 都不许）；它是纯读。

## 授权写集（越界先 propose）

- `src/codist/next.py`（+`preflight()` 与 `preflight` 子命令）
- `src/codist/codes.py`（只许加 `E_PREFLIGHT_HEADER_MISSING` / `E_PREFLIGHT_TEST_MISSING` /
  `E_PREFLIGHT_WRITE_UNAUTHORIZED` 三条，带可执行 fix）
- `tests/test_next_preflight.py`（**新建**；类 `NextPreflight`）
- `dispatch/M8/tools/run_worker.py`（派发前调用；非 0 不启动；`--skip-preflight <理由>` 逃生口写进 `done.json`）

**不许**改 `src/codist/worker.py`、`src/codist/worker_runtime.py`、`src/codist/channel_adapter.py`、
`arch/ratchet.json`、`tests/test_worker_contract.py`（后者 2600 行，别再长）。

## 必须的用例（类 `NextPreflight`，全部离线、临时仓）

1. `test_preflight_blocks_task_not_current`（缺 `task.activated` → `BLOCK_ROUTE_MISMATCH`）
2. `test_preflight_blocks_stage_mismatch`（`stage` 与 next 不符 → `BLOCK_ROUTE_MISMATCH`）
3. `test_preflight_blocks_unknown_unittest_module`（prompt 写 `tests.test_review_checks` → `E_PREFLIGHT_TEST_MISSING`）
4. `test_preflight_blocks_write_outside_declarations`（`write=` 含未授权路径 → `E_PREFLIGHT_WRITE_UNAUTHORIZED`）
5. `test_preflight_warns_affected_test_outside_writes`（warn 命中且 `ok` 仍为 true）
6. `test_preflight_is_read_only`（跑完账本字节、registry 字节、`dispatch/` 下文件都没变）
7. `test_preflight_accepts_repair_order_mode`（`order=` 头 + 写集 ⊆ `order.write` → `ok`；
   塞一个不在 `write[]` 的路径 → `E_PREFLIGHT_WRITE_UNAUTHORIZED`）

## 红证据

改之前 `py -X utf8 -m codist.next preflight --help` 应当不认识该子命令（退出码非 0），贴出来。
再取一条真实反例：故意写错的机器头（`task=DRW-0024/T99`、`write=src/codist/nope.py`）跑改后的
preflight，必须给两条 block，贴回执。

## 绿证据

```
py -X utf8 -m unittest tests.test_next_preflight.NextPreflight
py -X utf8 -m unittest tests.test_next_preflight
py -X utf8 -m unittest tests.test_worker_entry
py -X utf8 -m unittest tests.test_next_stage
py -X utf8 -m codist.arch check arch/ARCH-0001.md
```

再跑一次**真仓**的 preflight（对已验收的 `dispatch/DRW-0024/T04/prompt.md`，它有机器头但没有
`task.activated` 指向当前任务——当前任务是 T05）：

```
py -X utf8 -m codist.next preflight --prompt-file dispatch/DRW-0024/T04/prompt.md --json
```

应给 `BLOCK_ROUTE_MISMATCH`（不是崩溃，也不是 ok=true）。这条同时证明"旧 prompt 会被真拦"。

## 自评审与回执

自评审用 `py -X utf8 scripts/review.py --prompt-file <评审任务书> --out dispatch/M8/REPAIR-01/F05/review-rN.json --model gpt-6.2-astra --effort high --timeout 900 --retries 2`，
P0/P1/P2 清零再写回执。

回执 `dispatch/M8/REPAIR-01/F05/report.md`：结论 → 红证据两条 → 新码与注册位置 → 四类 block 各一条用例 →
warn 一条 → 只读证据 → `run_worker.py` 在 block 时不启动的证据（日志无通道子进程、退出码 2）→
真仓 preflight 输出 → 行数实测（`next.py` 必须 ≤ 658）→ 自评审轮次与结论 → 未做/不确定项。
末行 `STATUS: done` 或 `STATUS: propose`。

**报告交接**：`run_worker` 用 `codex -o` 把你的**最后一条聊天消息**写进 `report.md`，
所以最后一条消息必须是完整回执本体，别另写一份再被覆盖。
