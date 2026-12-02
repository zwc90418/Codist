# 独立复审：DRW-0054 / T02 / revision 1（第一轮）

你是只读复审者。不要改任何文件、不要跑完整测试套件（会挂死）。只读源码、测试与回执，给结论。

## 任务与验收

T02 对应 **REQ-192 / AC-218**：真实派工前必须做可枚举性预检、仓外 spool、持久日志兼容布局、1 MiB 直读交付。图纸 `drawings/DRW-0054.md` 第 13–21 行是正文，第 480–600 行是 C-01..C-08、D-01..D-05、X-01..X-08。

写集（硬约束）：`src/codist/worker.py` ≤489、`src/codist/channel_adapter.py` ≤475、`tests/test_m10_dispatch_wiring.py` 追加 ≤225、`tests/test_channel_adapter.py` 迁移旧断言。只读：`tests/test_m10_preflight.py`、`review_channel.py`。

## 必判条目

1. **C-01 / X-01（仓外 spool 与日志）**：非 fake adapter 是否在**创建侧**就拒绝仓内 spool 父路径（`E_FIELD_OUT_OF_RANGE`，不调 runner）；瞬态文件是否只进每轮私有仓外 spool 且成败都清理；子进程是否只拿到仓外 `TEMP/TMP/TMPDIR` 而**父环境不变**；仓内 `channel-*/` 是否只有 `stdout.log`/`stderr.log` 两个普通文件；`worker._execute` 是否按同一组持久路径实时 drain（偏移追加 + 终态补读）且不引用已清理的外部路径。
2. **C-06（预检后扫描、双入口）**：同一不可枚举的 `dispatch/**/channel-*` 在 **CLI `worker run`** 与**常驻 `worker.prepare`** 两个入口是否都被 `BLOCK_WORKER_DENYLIST` 拒绝并带路径；是否做到**零探针、零子进程、零新增派工事件**；顶层 `run/` 的可枚举故障是否仍按容错对照、不被这条拒绝误伤。扫描是否发生在 `doctor.preflight` 之后、选组/探针/返回 `PreparedRun`/预算扣次/`start_dispatch` 之前。
3. **C-07（父路径边界）**：是否真的走到适配器创建侧（不是 doctor 预检、不是 fake 快返），假 runner 未被调用，仓内未创建瞬态 spool，worker 的 reason 保留原码。
4. **C-08 / 输出交付**：custom-cli 是否复用 `_MAX_RECORD_BYTES`（1 MiB）只读上限 +1 字节探测、安全打开普通文件（拒链接/特殊文件）；`ExecResult.output_bytes` 是否原字节交付、`read_channel_outputs` 优先 `output_file`；**超限只把该候选标 `output_file_too_large`、不改进程终态、不回退 stdout**、同批 `lens-answer.json` 仍可交付；`review_channel.review_once` 是否未改；`tests/test_channel_adapter.py` 的旧路径断言是否真的迁移（不是删掉）。
5. **容量与写集**：两个源文件是否 ≤489 / ≤475；`tests/test_m10_preflight.py`、`review_channel.py` 是否一字未改；有无为了装下而删掉既有断言或降低既有失败边界。

## 反向判据（每条都要给）

- 删掉"创建侧拒绝仓内父路径"那几行，C-07 是否变红？
- 删掉"预检后可枚举性检查"那几行，C-06 是否变红（两个入口都试）？
- 把"超限只标候选"改成"改终态"或"回退 stdout"，哪条用例变红？
- 把 spool 目录挪回仓内，C-01 是否变红？

## 已知既有失败（不算本任务）

`tests.test_supervisor_wake` 有两条与本任务无关的既有失败；`arch check` 有两条已知 ratchet 错误（`supervisor_judge 506→706`、`worker 457→458`），由督导随 ARCH 升版结算。

## 输出

结论先行：**accept / accept-with-notes / reject**；按 1–5 逐条 `pass|fail` + 文件:行 + 反例；最后列 P0/P1/P2（每条给"改哪里 / 怎么断言 / 删哪行会变红"）。不要修改任何文件。
