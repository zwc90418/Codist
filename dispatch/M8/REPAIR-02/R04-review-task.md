# M8 收口夜独立复核（只读）

你是独立只读复核者，审的是 `F:\codist` 里 M8 收口这批落盘事实，不是代码风格。**只读**：不改文件、不写账本、不跑测试套件、不跑会写盘的 codist 命令。

## 要审的对象

1. `dispatch/RUN11/run.json`：M8 冷启动复跑记录。逐字段核：
   - `schema`/`run_id`/`at`（带时区）/`sandbox`/`agent`/`commit`（40 hex）/`tool_src_tree_sha256`/`plugin_tree_sha256`；
   - `prefix`（`from`/`ledger_events`/`last_hash`）与 `dispatch/RUN11/run/ledger-current.jsonl` 是否一致；
   - `gate_calls`/`gate_nonzero` 与 `dispatch/RUN11/run/gates.log` 逐行复算是否一致（行前缀 `RUN11 |`）；
   - `first_round.total` 是否等于 `codes` 之和，且与 `run/first-round.json`、`run/calls/01-list.out.txt` 一致；
   - `outcome=blocked` + `drawing` 计数（8 任务/42 步/17 交付物/13 AC/26 case/6 入口/24 wiring）与 `drawing` 机器块是否一致；
   - `evidence` 每条的 `sha256` 是否等于目标文件字节；是否恰好一份 `gates.log`。
2. `dispatch/RUN11/worker-report.md`、`receipt.md`、`codex-r1.md`、`codex-r2.md`：`STATUS: blocked` 是不是**如实**（图纸 rev1 已注册、自评审 r1 判 fail 3 条图纸 P1），有没有把 P1 抹成 0、把没跑的写成跑过。
3. `docs/teaching/M8.json`：`increments` 的行范围是否落在文档内；`rerun` 的 `run_id/wall_hits/record.path/record.sha256/baseline/previous_run/previous_hits` 是否与 `run.json` 互证（`wall_hits` 应等于 `gate_nonzero`，`previous_hits` 应等于 RUN10B 已登记的 3）；`debt` 状态是否都在"已清零"闭集内且理由与事实一致。
4. `docs/WORKER.md` 第 182–192 行的 RUN11 复核结论：四条断言（`full` 落账即锁 rev1、代签须绑 capability_ref、干跑记录不得由被派 worker 自写、ADR 两位命名触发 `E_ARCH_STALE` 假阳性）是否都能在 `dispatch/RUN11/` 证据或 `src/codist` 里找到依据；有没有把"推测"写成"事实"。
5. `docs/closure/M8.json` 与账本 `milestone.closed`（seq411）：`content_digest`、`evidence` 条目是否与 `closure check --milestone M8`（缺口 0）一致；`docs/teaching/M8.json` 的 rerun 是否真的被收口读取（`closure_gaps` 无 `/rerun` 缺口）。
6. `dispatch/M8/OPS-LOG.md` §30：数字（3632 tests / 0 failures、4 调用 2 非零、428→459、394 条夹具、6/6、seq411、`gate_nonzero` 3→2）是否与仓库事实一致；有没有未发生的声明。

## 输出

写 `dispatch/M8/REPAIR-02/R04-review-r1.md`：先给 `P0/P1/P2/P3` 计数与一句结论，再逐条列证据（文件:行）。发现"把没发生的事写成发生"的一律 P0。最后一句回答：**这批收口事实能否作为 M8 已收口的证据**。
