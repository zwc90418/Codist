# 施工 r2：DRW-0054 / T01「常驻督导透传显式重派目标」——清掉独立评审的 5 条 P1

你是施工 worker（codex `gpt-6.2-sol`，high，工作区 `F:\codist`）。T01 r1 已交（`dispatch/DRW-0054/T01/report.md`，`task.completed` 1499），但独立评审 `dispatch/DRW-0054/T01/astra-r1.md` 判 **暂不受理**：P0 无，**P1 五条**。本轮只做一件事：把这五条 P1 修到「删掉某行必须变红」的程度，不扩范围。

## 0 硬约束（违反即返工）

1. **只准改这五个文件**：`src/codist/supervisor_wake.py`、`src/codist/supervisor_preview.py`、`src/codist/worker.py`、`src/codist/supervisor_judge.py`、`tests/test_m10_dispatch_wiring.py`。
2. **行数硬顶**：`supervisor_wake.py` **≤400**（现在正好 400，**净增必须 ≤0**）、`supervisor_preview.py` **≤400**（现在正好 400，**净增 ≤0**）、`worker.py` ≤477（现 452）、`supervisor_judge.py` ≤706（现 546）。**不许**改 ARCH、不许写 `ratchet.allocated`/`grant`、不许新建模块。若某条 P1 在净增 ≤0 下确实做不到，**停下写报告说明**，不要硬超。
3. **不许**改图纸、账本、`.codist/**`、`arch/**`、`prd/**`、`drawings/**`、`reviews/**`；不许 Git；不许新增事件类型/队列 schema/第二份 `current_task`。
4. **不许**动 T02 的测试方法（`test_dispatch_spool_is_external_and_logs_remain_readable` / `test_dispatch_scan_denies_unreadable_non_runtime` / `test_dispatch_rejects_unsafe_spool_parent`）——它们还没写，`drawing audit` 的 5 条 `E_CREATED_COVERAGE` 是预期的，**不要为了让体检变绿去造它们**。
5. **不许**改既有断言去迎合代码；不许把 P1 写成注释或「已知限制」。`tests/test_m10_dispatch_wiring.py` 只许**加**断言/加测试方法；删改现有断言必须说明理由。
6. **不要跑 `scripts/review.py`**（沙箱里必失败，评审由督导起）。只跑题面点名的 `unittest`。
7. 已披露、**不许重复报也不许拿来当理由**：`tests.test_supervisor_wake` 的 2 failures + 1 error 是既有夹具缺评审通道（backlog K2，reason 以 `review-model: effective review for worker (code), channels=[]` 打头）；`BLOCK_WORKER_DENYLIST` 不进接线负例码；T01 只保证离线接缝。

## 1 五条 P1 与验收判据

### P1-1「已派运行在阶段不再是 dispatch 时失管、收口断链」

现状：`_tick` 用清单/`select_stage` 决定 `stage`；`stage != "dispatch"` 直接 `return None`（`supervisor_wake.py:146`）。因此在**已收口里程碑**（`stage=done`，正是 REQ-190 的适用场景）里，重派出去的那次运行：

- 清单缺失/变空 → 不再 `_poll`；
- `task.completed` 写入后（`supervisor_wake.py:314`）`current_task` 消失 → 下个 tick 无候选、走不到 `:317` 的 `review.requested`，**永远到不了 `task.accepted`**。

**必须做到**：把「能不能新派」与「处理已派运行」分开。已派运行用**已验证的 dispatch + 旧 pin + 账本状态**继续轮询/终态/评审/受理，**不补激活、不授予新写权、不新派**。

**机制证据**（新增测试方法，名字自定，必须真跑）：

- 构造 `stage=done` 的常驻夹具，重派一次 → 只启动一次；
- 制造该次运行的 `ready_to_accept` 终态包 + `task.completed`，**随后把清单清空/删掉**；
- 继续 tick：必须仍能推进到 `review.requested` 再到 `task.accepted`，全程**只启动一次**、`dispatch.requested` 只有一条、不派后继任务；
- 受理后再 tick：必须回到静默（`None`），不许反复重放终态。

### P1-2「漂移拒绝晚于探针」

现状：`validated_prepare` 先调真实 `prepare_fn`（其中 `worker.py:288` 已 `channel_adapter.probe`），返回后才复核 pin/任务/guidance（`supervisor_preview.py:390-395`）。**拒绝启动但不是零探针**。

**必须做到**：常驻路径在**探针之前**完成一次 pin/任务/guidance 复核；漂移时零探针、零启动。做法自定（例如给 `worker.prepare` 加一个可选的 `pre_probe` 回调，在选组与 `channel_adapter.probe` 之前调用；`supervisor_preview.validated_prepare` 传入复核闭包）。CLI 入口不带该回调时行为不变。

**机制证据**：测试里在「包装器首次校验之后、探针之前」让 guidance（或 pin）变化 → `channel_adapter.probe` **0 次**、`dispatch.requested/started` **0 条**；删掉那次 pre-probe 调用后该用例必须变红。

### P1-3「`forwards_target` 没证明目标来自选择器而非普通路由」

现状：把 `supervisor_wake.py:147` 改成始终取 `route_fields` 的普通目标，两个正例仍绿（夹具里普通目标与显式目标恰好同为 `DRW-0001/T01`），且发射前复制匹配行也测不出。

**必须做到**：断言纯选择器返回的**同一对象**（identity）一路传到包装器、真实 `worker.prepare` 与 `judge_redispatch`；断言命中显式重派时**没有**去取普通路由目标（例如 patch `next_model.route_fields` 并断言未被调用，或断言其调用参数不含该分支）。

### P1-4「`denial_does_not_launch` 没锁住无候选时的原分流」

现状：把 `supervisor_wake.py:149` 的路线不一致拒绝改成静默 `return None`，错行场景仍绿（`tests/test_m10_dispatch_wiring.py:85` 丢弃了 tick 返回值）。

**必须做到**：三个反例分别断言**不同**结果，并各自重复 tick、监视启动入口（`service.start`）与探针/派工事件增量：

1. 缺行且 `stage=done` → **走原分流**（`_tick` 返回 `None`，非唤醒、非启动）；
2. 错行且后继图普通路由生效 → **原路线不一致唤醒**（`E_SUPERVISOR_WAKE_INVALID`，reason 含 `active drawing does not match the verified next route`）；
3. 匹配但 revision 漂移 → 本轮 `supervisor.wake.rejected` 的 `data.code == "E_FIELD_OUT_OF_RANGE"`，零启动。

**不许**把前两种也要求成 `E_FIELD_OUT_OF_RANGE`——那会改掉无候选合同。

### P1-5「`rejects_invalid_list` 未证明结构化原码与严格排序」

现状：把 `supervisor_judge.py` 的 `<=` 弱化成 `==`，现有输入（同键重复）仍绿；断言又在整份日志里搜字符串，`data.code` 改成别的码也能过（只因 `reason` 含原码）。

**必须做到**：

- 补一条**不同键逆序**输入（例如 `[B, A]`），必须拒绝；
- 解析**本 tick 新增**的 `supervisor.wake.rejected` JSON 行的 `data.code`（等于 `E_FIELD_OUT_OF_RANGE`）与 `data.path`（等于清单路径），**不要**用整文件子串搜索；
- 同一用例断言零启动、零探针。

## 2 现有 12 条证据必须继续全绿

`C-01…C-12`（图纸 `drawings/DRW-0054.md` T01 的 `steps`）逐条仍要 exit 0；`tests.test_m10_dispatch_wiring`、`tests.test_m10_redispatch`、`tests.test_m10_preflight` 三套仍绿。改动不得削弱 `C-02…C-11` 的既有断言。

## 3 自检（把这些输出原样写进报告）

```
{py} -X utf8 -m unittest tests.test_m10_dispatch_wiring
{py} -X utf8 -m unittest tests.test_m10_redispatch
{py} -X utf8 -m unittest tests.test_m10_preflight
{py} -X utf8 -m unittest tests.test_supervisor_converge tests.test_supervisor_judge
```
（`{py}` 用你沙箱里能跑的真解释器；`py` 代启动器枚举不到解释器时按 r1 的做法换成真实 CPython 3.12 路径，并写明。）

逐条跑 `C-01…C-12` 的 `cmd`（把 `{python}` 换真解释器）。

## 4 报告（写 `dispatch/DRW-0054/T01/report-r2.md`）

```
STATUS: done | blocked
## 结论（一段，说清五条 P1 各自是怎么被证明的）
## P1 逐条处置
| P1 | 改了什么（文件:行） | 证明它的用例 | 删掉哪一行会让它变红 |
## 交付与行数
| 文件 | 实测/硬顶 |
## 证据退出码
（C-01…C-12 与四组套件的退出码，原样）
## 剩余风险（如实，不要把 P1 留成「已披露」）
```

**停住**：不要写 `task.accepted`、不要写 `drawing.*`、不要跑评审、不要 Git。受理与评审由督导按 `report-r2.md` + 独立评审决定。
