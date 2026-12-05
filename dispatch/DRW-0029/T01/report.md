STATUS: done

# DRW-0029/T01 施工报告（Dispatch `D-2a25889b7f41474ca9a358c80e951781` / Run `ea5249e2630d482e8f6acc9d217c8825`）

## 1. 结论摘要

- **本轮收尾状态**：三轮带时区 `--at` 的独立代码评审已通过并满足全部放行依据（**`pass-with-notes`**，**P0=0、P1=0**，`at="2026-11-28T15:04:36+08:00"`，`independence_declared=true`，`check_release_basis=[]`，`codist.review check` 返回 `records=ok`；仅余 1 条非阻断 P2 备注 `F-06` 交督导裁决；不自行宣布验收）。
- **模块交付与行数实测**：
  - `src/codist/supervisor_judge.py`（新建 `domain` 层）：**`399` 行**（上限 `<= 400`，最长方法 `35` 行，最大类成员 `15` 个；零 IO / 零墙钟 / 零 service·io·cli 反向导入），交付可替换判断接口 `SupervisorJudge`（六类闭集动作：`adjudicate_finding`、`insert_repair`、`pause_stop`、`select_channel`、`sign_drawing`、`escalate`）、离线确定性假实现 `FakeJudge`、REQ-08 `fold_retry_states`（15m/1h/3h 退避、`deferred` 不计 `attempts`、真实生产 `outcome=returned` 与 `ok` 归零）、单动作 tick 调度器 `DeterministicTickLoop` 及有界只读 `plan_dry_run_ticks`（`MAX_DRY_RUN_TICKS=1000`）。
  - `src/codist/supervisor.py`（修改 `cli` 层）：**`399` 行**（上限 `<= 400`，最长方法 `35` 行，最大类成员 `11` 个），先腾再增显式声明 `dry-run` 子命令与 `--ticks` 开关并交付 `SupervisorDryRunCli`（只读零落账、单 tick 至多推进 1 个动作，非法/超界/超长数字 `--ticks` 报 `E_FIELD_OUT_OF_RANGE` 退出 2）。
  - `docs/capability-baseline.json`（修改）：登记 `cli:codist.supervisor#dry-run` 与 `cli:codist.supervisor#opt:--ticks`（均归属 `REQ-08` / `M9`），总数 `506 -> 508`。
  - `tests/test_supervisor_judge.py`（新建离线测试）：覆盖 `AC-16` 离线替换整轮六动作与落账权守卫、`AC-13` `dry-run` 空转零落账与单动作推进、REQ-08 退避与真实账本 `returned` 归零接缝、`W-01` 与 `W-02` 全部负例。

---

## 2. 注册门与架构检查证据

### 2.1 红步骤证据表（严格六列，文件名与回执哈希一一对应）

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---|---|---|
| C-01 | red | {python} -m unittest tests.test_supervisor_judge | 1 | run/01-C-01.out | 4deb8bda907fe8771510e1fa7db9cd40b34be01e25d32575d0cee6cdb183abcd |

> 红证说明：`dispatch/DRW-0029/T01/run/01-C-01.out`（`7,380` 字节，mtime 严格早于全部实现文件）原样镜像至 `run/workers/ea5249e2630d482e8f6acc9d217c8825/01-C-01.out`，5 个失败全为 `AssertionError`（零 `ImportError`），字节哈希完全一致。

### 2.2 全部五道注册门与架构检查汇总（`run/workers/ea5249e2630d482e8f6acc9d217c8825/gate-results.json`）

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---|---|---|
| C-01 | red | {python} -m unittest tests.test_supervisor_judge | 1 | run/01-C-01.out | 4deb8bda907fe8771510e1fa7db9cd40b34be01e25d32575d0cee6cdb183abcd |
| C-02 | green | {python} -m unittest tests.test_supervisor_judge | 0 | run/02-C-02.out | 2df4ddc0fc6692537885281db98ba21bdb747d6d9a7174a0e236d0746f1580ea |
| C-03 | green | {python} -m codist.supervisor dry-run --ticks 1 | 0 | run/03-C-03.out | 7cfc329a128628bb5fda895c545c15bf194f6ba1c512ec6f0b7ee5ca4f2af586 |
| C-04 | green | {python} -m unittest tests.test_supervisor_judge.DryRunTick.test_invalid_ticks_rejected | 0 | run/04-C-04.out | 5d51c0daa7b1632a4ec0cb86239e8d256fffcf7afff6c8cd57749fa3e2942265 |
| C-05 | green | {python} -m unittest tests.test_supervisor_judge.JudgeContract.test_unknown_or_direct_write_action_rejected | 0 | run/05-C-05.out | 6fc45cc76095afaf9ba845b690b0a00de5a41b50f544f208a89e26f6c4340084 |
| ARCH | check | {python} -m codist.arch check arch/ARCH-0001.md --root . --json | 0 | `run/workers/ea5249e2630d482e8f6acc9d217c8825/06-arch-check.out` | 7ba389fe1de8b69699676c8cf4def6e14712fa02b4ed1376275a296c91379a4a |

---

## 3. 受审束与三轮带时区代码评审轨迹

- **最终受审束（Round 3，字节绑定完好）**：
  - `dispatch/DRW-0029/T01/task.diff`：`107,710` 字节，SHA-256 `90264d505f1abc561904df45486ae2a39c2daa7cee1009da9018f92d2f2f5113`
  - `dispatch/DRW-0029/T01/code-bundle.json`：`2,973` 字节，SHA-256 `518cc1394d50899b9f8e22141c227b6b484cd2ed16f3f4c8ab1b589eb9075f63`（`changed = declared = ["docs/capability-baseline.json", "src/codist/supervisor.py", "src/codist/supervisor_judge.py", "tests/test_supervisor_judge.py"]`，`undeclared = []`）
- **三轮评审轨迹（均带 `+08:00` 时区 `--at`，并经 `codist.review check` 校验 `records=ok`）**：
  - Round 1（`baseline`，`at="2026-11-28T14:48:54+08:00"`）：`reviews/D-2a25889b7f41474ca9a358c80e951781.json`（SHA-256 `bdaf5e64be0e2715c4fe4140888c73724673defc1d4557fc08527df6835793f7`）— `fail`（2 P1 `F-01`/`F-02` + 6 P2 `F-03`–`F-08`），日志 `08-review-run-1.out` / `09-review-check-1.out`。
  - Round 2（`delta`，`at="2026-11-28T14:59:15+08:00"`）：`reviews/D-2a25889b7f41474ca9a358c80e951781-r2.json`（SHA-256 `47231f21b69a26d3a3f16b0001a575d18b832cec5b5bdc509719de5df4227289`）— `fail`（`F-01`–`F-05`、`F-07`、`F-08` 全部核销 `resolved`；新增 2 P1 `F-09`/`F-10`，`F-06` P2 仍开），日志 `10-review-run-2.out` / `11-review-check-2.out`。
  - Round 3（`delta`，`at="2026-11-28T15:04:36+08:00"`）：`reviews/D-2a25889b7f41474ca9a358c80e951781-r3.json`（SHA-256 `107294a98dba5013565d5fc00b88cd4f771e980a22c20219535c1e4babea6873`）— **`pass-with-notes`**（`F-09`/`F-10` 全部核销 `resolved`；**P0=0、P1=0**，仅余 1 条非阻断 P2 `F-06`；`check_release_basis=[]`），日志 `12-review-run-3.out` / `13-review-check-3.out`。

---

## 4. 遗留非阻断 P2 备注（交督导裁决，不自行挂债）

- **`F-06`（P2 / `src/codist/supervisor_judge.py:72,360,364` / R22）**：`_events_digest` 已纳入 `actor`/`at`/`object`/`payload`/`seq`/`type`，以及 `dry-run` 的 `tick_interval_s` 和 `run_round` 的逐 tick `events_provider` 快照与 `signals`；但事件投影未包含 `grant.revoked` 撤销匹配读取的 `cause_seq`。当同图同版本同授权串存在两条有效 `grant.recorded` 且仅靠 `grant.revoked.cause_seq` 区分撤销目标时，`consumed_grant_seq` 不同而 `input_hash` 仍相同。

该项为非阻断 P2，已满足本轮 P0/P1 清零与放行依据标准，交由督导裁决是否记 P2 债或后续在 T02–T05 顺带补齐 `cause_seq`。

---

## 5. 纪律核对

- 仅新建/修改声明集合内文件（`src/codist/supervisor_judge.py`、`src/codist/supervisor.py`、`docs/capability-baseline.json`、`tests/test_supervisor_judge.py`）及本任务运行证据（`dispatch/DRW-0029/T01/*`、`run/workers/ea5249e2630d482e8f6acc9d217c8825/*`）；`reviews/D-2a25889b7f41474ca9a358c80e951781*.json` 仅由 `codist.review run` 生成。
- 零触碰任何禁写集文件（`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reqdiscuss/**`、`docs/plan.milestones.json`、`src/codist/supervisor_wake.py`、`src/codist/ledger_view.py`、`src/codist/ledger_query.py` 等均未改动）。
- 未执行任何 Git 写操作；未启用宿主 Goal / 自循环；未宣布验收。
