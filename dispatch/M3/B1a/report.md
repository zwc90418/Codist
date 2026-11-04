# B1a 报告：DRW-0011「M3 施工闭环」候选

- 轮次：B1a（只做 DRW-0011 候选；不改 `drawings/**`，不写账本、不写 Git）。
- 时间：2026-11-05（Asia/Shanghai）。
- 派工：`dispatch/M3/B1a/prompt.md`；本报告 + `DRW-0011.candidate.md` + `codex.md` + `dispatch/DRW-0011/dry-run.md`。

## 1. 结论（先行）

**候选完成且可注册：`check --stage list` exit 0 / `[]`，`audit` exit 0 / 0 findings，codex 最终 `P0=0 / P1=0 / P2=0`。**

- 候选：`dispatch/M3/B1a/DRW-0011.candidate.md`（`codist/drawing@6`，`DRW-0011` rev1，M3，PRD rev17，ARCH-0001 rev3 pin）。
- `drawing_hash = ebd3d7c8fa9f165fef189e86712da1548508f17483a6cd8344fe7f37325fd0be`（不含 `confirmation`，督导签名不会改变它）。
- 过程事实：候选在 06:2x 首次校验时只剩 2 条 `E_AC_UNREACHABLE`（AC-10/AC-12 指向尚未实现的 `codist.flow`），`--no-strict` 已是 `[]`；**06:49 并行 B2a 会话落了真实的 `src/codist/flow.py` + `flow_model.py` 与三个测试**（`dispatch/M3/B2a/`），B1a 未写 `src/`；之后复跑严格门与 `audit` 均为 exit 0。也就是说 B1 与 B2 的顺序冲突由 B2a 先行落地解决，图纸本身一字未为过门而改。

| 验收 | 结果 |
|---|---|
| 候选 `check --stage list` exit 0 | **成立**（`[]`） |
| codex 无 P0/P1 | **成立**（round2：`P0=0 / P1=0 / P2=0`；round1 的 3 条 P0 均以代码/文件事实驳回） |
| 无 Git/账本/图纸/PRD/reqdiscuss/arch 改动 | **成立**（B1a 只写 `dispatch/M3/B1a/**` 与 `dispatch/DRW-0011/dry-run.md`；工作区里的 A6b/B2a 改动来自并行会话） |

## 2. 候选内容

| 项 | 值 |
|---|---|
| 图纸 | `dispatch/M3/B1a/DRW-0011.candidate.md` |
| schema / revision / milestone | `codist/drawing@6` / 1 / M3 |
| PRD pin | `PRD-0001` rev17 `fbf19548…c447` |
| ARCH pin | `ARCH-0001` rev3 `42e3bd4f…eeab` |
| scope.req_refs | REQ-06 / REQ-07 / REQ-09 / REQ-10 |
| scope.ac_refs | AC-10 / AC-11 / AC-12 / AC-14 / AC-15（AC-13 属 REQ-08/M5，未收） |
| 模块 | `flow_model`(domain) / `flow`(cli) / `dispatch`(service) / `note`(io)，均在 ARCH rev3 §2.2 |
| 任务 | T01 状态机与出口、T02 失败四档与 8 码、T03 dispatch 事件对、T04 note/inbox、T05 集成自检（kind=integration，最后） |
| 入口 | EP-01 `check --dead-ends`、EP-02 `check --ladder`（`created_by:T01` + `resolution_by:["T02"]`）、EP-03 `dispatch --once`、EP-04/05 `note post/poll`（后两者带 `--root tests/fixtures/…`，避免写仓库真账本）；e2e 与 invoke 同签名 |
| 接线 | 13 条 wiring，正/负例齐全；每条入口链上的符号只落在 `created_by`/`resolution_by` 属主 |
| 产物 | T01 `codist.flow_model` → T02 消费；T02/T03 `codist.dispatch`；T04 `codist.note`；T05 全部消费（L1.5 闭合，无未消费产物、无 W_ORDER_DECLARED_ONLY） |
| handover / confirmation | 均未写：没有 M1/M2 已注册图与本图有写权交集；签名留给督导 |

## 3. 检查与干跑

| 命令 | 结果 |
|---|---|
| `{python} -m codist.drawing check --stage list dispatch/M3/B1a/DRW-0011.candidate.md --root . --json` | **exit 0，`[]`**（B2a 之前是 exit 2 + 2 条 `E_AC_UNREACHABLE`） |
| 同命令 `--no-strict --json` | exit 0，`[]`（B2a 之前也是 `[]`） |
| `{python} -m codist.drawing audit dispatch/M3/B1a/DRW-0011.candidate.md --json` | **exit 0，`findings: []`**（只读；B2a 之前只有同 2 条 `E_AC_UNREACHABLE`） |
| `{python} -m codist.flow check --dead-ends` / `--ladder` | 各 exit 0（`8 个状态，0 死路` / `4 档、8 个 blocked 码、依赖门槛一致`） |
| `{python} -m unittest tests.test_flow_model tests.test_flow_ladder tests.test_flow_dependency_gate` | `Ran 53 tests … OK`（B2a 交付的测试） |
| dry-run 缺口/处置解析（`drawing_relations._gaps/_dispositions`） | 缺口 1–8 全部有处置，无 `未处置/待定/TODO/open` |

完整的逐条缺口与处置见 `dispatch/DRW-0011/dry-run.md`。

## 4. codex 只读评审

- 模型：`gpt-6-astra`，`model_reasoning_effort=high`，`-s read-only`；任务书：`dispatch/M3/B1a/codex-task.md`。
- 全文：`dispatch/M3/B1a/codex.md`（最终）；历史：`codex.round1.md`、`codex.round2.md`。

| 轮 | 结论 | 内容与处置 |
|---|---|---|
| round1 | `P0=3 / P1=0 / P2=0` | ①T05 收据无 `produces` 会触发 `E_TRACE_WITHOUT_ARTIFACT`；②缺 `confirmation` 会触发 `E_CONFIRMATION_MISSING`；③缺 `dispatch/DRW-0011/dry-run.md` 会触发 `E_DRY_RUN_MISSING`。三条都用实现/文件事实逐条驳回：①`_check_trace_without_artifact` 对无 `produces` 的任务直接跳过，三条显式 `consumes` 已由 T01–T04 的 `produces` 闭合；②`confirmation` 按派工留给督导，`--stage list` 不跑签名门；③干跑文件存在且缺口 1–8 均有处置（`Test-Path` 为真）。 |
| round2 | **`P0=0 / P1=0 / P2=0`** | 三条 round1 P0 全判“驳回”，新发现“无”。环境阻塞项单列（当时 `codist.flow` 未实现；现已由 B2a 关闭，见 §3）。 |

round1/round2 的原文均保存在 `dispatch/M3/B1a/`；最终结论以 `codex.md` 为准。

## 5. 边界与工作区

`git status`（本会话结束前）：

```
 M dispatch/M3/A6b/codex-task.md
 M dispatch/M3/A6b/codex.md
 M dispatch/M3/A6b/report.md
?? dispatch/DRW-0011/
?? dispatch/M3/B1a/
?? dispatch/M3/B2a/
?? src/codist/flow.py
?? src/codist/flow_model.py
?? tests/test_flow_dependency_gate.py
?? tests/test_flow_ladder.py
?? tests/test_flow_model.py
```

- B1a 只写了两处：`dispatch/M3/B1a/**`（candidate、codex、report、task）与 `dispatch/DRW-0011/dry-run.md`。
- `dispatch/M3/A6b/**` 的改动与本会话并行（时间戳 6:22–6:23），不是 B1a 写的。
- `dispatch/M3/B2a/**`、`src/codist/flow*.py`、`tests/test_flow*.py` 是 **06:49 的并行 B2a 会话**落的，不是 B1a 写的；B1a 未写 `src/`、`tests/`。
- `drawings/`、`prd/`、`reqdiscuss/`、`arch/`、`ledger/` **无任何改动**（`git status --short -- drawings prd reqdiscuss arch ledger` 为空）。
- 没有写 Git、没有写账本。
- 说明：`dispatch/M3/B1a/` 下另有 `codex-run.log`、`codex-run-tiny.log`、`codex-task-short.md`、`codex-task-tiny.md` 不是本会话创建的（本会话只创建 `codex-task.md`、`codex.round1/2.md`、`codex.md`、`report.md`、candidate），提交前请督导按需清理或确认来源。

## 6. 给督导的注册步骤

1. 复核：`{python} -m codist.drawing check --stage list dispatch/M3/B1a/DRW-0011.candidate.md --root .` → 期望 exit 0。
2. 应用候选：把 `dispatch/M3/B1a/DRW-0011.candidate.md` 整份复制为 `drawings/DRW-0011.md`（含围栏，机器块一字不改）。
3. 在机器块加 `confirmation`：`by` 用 `operator`，或 `supervisor` + 非空 `capability_ref`；`drawing_hash` 用 `ebd3d7c8fa9f165fef189e86712da1548508f17483a6cd8344fe7f37325fd0be`（`drawing_hash` 不含 `confirmation`，加签名不会让它变化）。
4. 复跑 `{python} -m codist.drawing check --stage full --root .` → 期望 exit 0；随后按现有注册链落 `drawing.validated` 事件（B1 预算 3 条里的第 1 条）。
5. 注册后：`{python} -m codist.drawing audit DRW-0011 --json` → 期望 `findings: []`；`dispatch/DRW-0011/dry-run.md` 已按首次注册的干跑门写好（`rev1` + 缺口 1–8 的处置）。
6. 选做：B2a 的 `flow check --dead-ends/--ladder` 已实跑 exit 0；B2/B3 的测试与 dispatch/note 收据由后续轮补，届时复跑 `check` 即可。

## 7. 遗留与提示

- **无未处置 P0/P1**。
- B2a 与 B1a 是并行落地的：如果督导先注册 B1a 再合并 B2a，注意 `src/codist/flow.py` 的 `dispatch`/`note` 子命令目前仍是 B3 的 TODO（`flow.py` 文档已注明），与本图 EP-03/04/05 的注册形态一致，不冲突。
- 本报告不代督导签 `confirmation`；也不替 B2a 宣称它的测试/收据归 B1a。
