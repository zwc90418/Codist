# F05：派工前置失守（`codist.worker preflight`）

<!-- preflight: task=REPAIR-01/F05 order=dispatch/M8/REPAIR-01/F05/order.json stage=build write=src/codist/worker.py,src/codist/codes.py,tests/test_worker_contract.py,dispatch/M8/tools/run_worker.py -->
你是施工 worker。按 `dispatch/M8/REPAIR-01/SPEC.md` 的 **F05** 施工。**先读 SPEC。**

## 缺陷（本夜真实发生，不是推演）

M8a T07 交付了 `src/codist/worker.py`：它**运行时**才算三轴路由（`next_tool.recommendation`）、
在 `BLOCK_ROUTE_MISMATCH` 上拒跑、跑前快照禁止写集。但督导派工时**绕过了它**：
用 `dispatch/M8/tools/run_worker.py` 直接把手写 prompt 喂给通道。于是下面四类错误
在派发前**没有任何一处拦截**，全部由 worker 在施工中途发现再 `propose` 回来：

| 本夜实例 | 后果 | 本该在派发前被拦 |
|---|---|---|
| 漏写 `task.activated`，`next` 只给"激活候选" | worker 第一轮空转 | 「目标任务不是 `current_task`」 |
| prompt 里写 `tests.test_review_checks`（模块不存在） | worker 停下来问 | 「回归命令里的测试模块不存在」 |
| 授权集漏了要改的文件（如 `arch/discipline.json`、测试夹具） | worker 撞写权限 | 「写集 ∉ 图纸 declarations」 |
| 收紧全局前置条件后旧夹具必红，但没在派发前告知 | worker 反复 `propose` | 「受影响测试不在写集内」 |

## 本单裁定

新增 `codist.worker preflight`：**派工前**把上述四类判掉，**fail-closed**（有 block 就退出码 2，
`run_worker.py` 拿到非 0 **不启动**通道子进程）。它复用 `worker._run` 的前半段，但**不执行**、
不建 run_dir、不写任何账本或 registry。

### 输入契约：prompt 里的机器头（本单同时定死格式）

prompt 前 10 行必须有一行：

```
```

- `task` = `DRW-####/T##` 或修补单任务 `REPAIR-01/F0x`，`stage` ∈ `STAGES`，`write` = 逗号分隔的相对路径（可空）。
- 两种模式（由 `drawing=` 还是 `order=` 决定）：
  - **图纸任务**：`drawing=DRW-####` 给出图号；
  - **修补单任务**：`order=dispatch/M8/REPAIR-01/F0x/order.json`，其内容为
    `{schema:"codist/repair-order@1", task, write[], no_write[], spec}`（我已落五份）。
- 缺这一行 → block `E_PREFLIGHT_HEADER_MISSING`（message 给出上面这行的两种模板）。
- 字段取值非法 → block `E_FIELD_OUT_OF_RANGE`（复用既有码）。
- 用 `order=` 时，**第 1 条（当前任务）跳过**（修补单不在图纸任务集里），其余照判：
  写集权威来自 `order.json` 的 `write[]`，且 `order.task` 必须等于 `task`。

### 四类判（block 级别）

1. **目标任务是当前任务**：`preflight.task` 必须等于 `next_tool` 给的 `facts` 里的当前任务标识
   （`route["target"]`）；不等 → `BLOCK_ROUTE_MISMATCH`，message 同时给出 `next` 实际指向谁。
   这条正是 M8b T01 第一轮空转的原因。
2. **三轴一致**：`--stage` / `--worker-type` / `--artifact-kind` 与 `next_tool.recommendation(facts)`
   不一致 → `BLOCK_ROUTE_MISMATCH`（沿用 `_run` 现有判据与文案口径）。
3. **回归命令存在**：prompt 全文匹配 `tests\.(test_[A-Za-z0-9_]+)` 的每个模块，
   `tests/<name>.py` 必须存在；缺 → `E_PREFLIGHT_TEST_MISSING`（新码，登记进 `codes`），message 列出缺失模块。
4. **写集被授权**：机器头 `write=` 的每个路径，必须出现在**权威声明**里（逐字比对）：
   图纸任务 → 该 `task` 的 `declarations.created` / `declarations.modified` 的 `path` 字段；
   修补单任务 → `order.json` 的 `write[]`。
   不在 → `E_PREFLIGHT_WRITE_UNAUTHORIZED`（新码），message 列出越权路径与权威声明的条目。

### 一类 warn（不 block，但必须出现在回执里）

5. **受影响测试不在写集**：扫 prompt 里出现的命令入口（如 `-m codist.review run`、`-m codist.submit`），
   在 `tests/*.py` 里 grep 同一入口字面量，得到的文件减去 `write=` 集合
   → `W_AFFECTED_TEST_OUTSIDE_WRITES`，列出文件。理由：收紧前置条件时这些夹具多半会红，
   督导要先知道，而不是等 worker `propose`。

### 输出

`--json`：`{"ok": bool, "blocks": [{code, message, path}], "warns": [...], "route": {...}, "task": ...}`，
退出码 0 / 2。人读模式：每个 block 一行 `CODE path: message`。**不许**在 preflight 里写任何文件。

## 授权写集（越界先 propose）

- `src/codist/worker.py`（加 `preflight()` + `main` 的 `preflight` 子命令；`_run` 的现有判据抽公共函数复用，不许复制粘贴两份）
- `src/codist/codes.py`（只许加 `E_PREFLIGHT_HEADER_MISSING` / `E_PREFLIGHT_TEST_MISSING` / `E_PREFLIGHT_WRITE_UNAUTHORIZED` 三条，带可执行 fix）
- `tests/test_worker_contract.py`（加类 `WorkerPreflight`）
- `dispatch/M8/tools/run_worker.py`（派发前调用；非 0 不启动；`--skip-preflight <理由>` 逃生口写进 done.json）

**不许**改 `next.py` / `next_model.py` / `worker_status.py` / `channel_adapter.py`。

## 必须的用例（类 `WorkerPreflight`）

1. `test_preflight_blocks_task_not_current`（`task.activated` 缺失 → block，码 `BLOCK_ROUTE_MISMATCH`）
2. `test_preflight_blocks_route_mismatch`（`--stage` 与 next 不符 → block）
3. `test_preflight_blocks_unknown_unittest_module`（prompt 写 `tests.test_review_checks` → `E_PREFLIGHT_TEST_MISSING`）
4. `test_preflight_blocks_write_outside_declarations`（`write=` 含未授权路径 → `E_PREFLIGHT_WRITE_UNAUTHORIZED`）
5. `test_preflight_warns_affected_test_outside_writes`（warn 命中且 `ok` 仍为 true）
6. `test_preflight_is_read_only`（跑完账本字节、registry 字节、`dispatch/` 下的文件都没变）
7. `test_preflight_accepts_repair_order_mode`（`order=` 头 + 写集 ⊆ `order.write` → `ok` 为 true；
   把写集里塞一个不在 `write[]` 的路径 → `E_PREFLIGHT_WRITE_UNAUTHORIZED`）

## 红证据

`py -m codist.worker preflight --help` 在改之前应当不认识该子命令（退出码非 0）。
再取一条真实反例：用一个**故意写错**的机器头（`task=DRW-0024/T99`）与 `write=src/codist/nope.py` 跑改后的 preflight，
必须给两条 block。两条都贴回执。

## 绿证据

```
py -X utf8 -m unittest tests.test_worker_contract.WorkerPreflight
py -X utf8 -m unittest tests.test_worker_contract
py -X utf8 -m unittest tests.test_next_stage tests.test_next_model_preflight
py -X utf8 -m codist.arch check arch/ARCH-0001.md
```

再跑一次**真仓**的 preflight（对已存在的 DRW-0024/T02 prompt，它没有机器头）：

```
py -X utf8 -m codist.worker preflight --prompt-file dispatch/DRW-0024/T02/prompt.md --json
```

应给 `E_PREFLIGHT_HEADER_MISSING`。这条说明"旧 prompt 全部会被拦"——**这是预期**，
督导会给后续 prompt 补机器头。

## 自评审与回执

自评审同上（`--out dispatch/M8/REPAIR-01/F05/review-rN.json`），P0/P1/P2 清零再写回执。

回执 `dispatch/M8/REPAIR-01/F05/report.md`：结论 → 红证据两条 → 新码与注册位置 → 四类 block 各一条用例 →
warn 一条 → 只读证据 → `run_worker.py` 在 block 时不启动的证据（日志里没有通道子进程、退出码 2）→
真仓 preflight 输出 → 自评审轮次与结论 → 未做/不确定项。末行 `STATUS: done` 或 `STATUS: propose`。
