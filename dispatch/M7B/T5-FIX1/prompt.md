# M7B T5-FIX1 派工单（按 astra r1 的 9 P1 / 1 P2 定向修复 + 提交）

仓库 `F:\codist`，`HEAD = 9052ecb`。上一轮 T5 的代码已在工作树（`tests/gate_remedies.py`、`tests/fixtures/emitted-codes.json`、`tests/test_gate_liveness.py`、`tests/test_six_ac_tightening_e2e.py`），但自审没有跑完就被中止；督导已代跑一次**完整评审**并落盘：

- 评审原文：`dispatch/M7B/T5/review/codex-r1.md`（`gpt-6.2-astra` / high，只读静态评审）
- 结论：**P0=0 P1=9 P2=1 P3=0，CONCLUSION: fail**
- 先读它，再读 `docs/M7B-IMPACT-ALIGNMENT-DESIGN.md` §3 任务 T5（215–238 行）

## 1. 必须闭环的 9 条 P1 + 1 条 P2

| 编号 | 位置 | 要修成什么 |
|---|---|---|
| **P1-1** | 扫描器（`tests/gate_remedies.py:30` 附近） | 现在漏掉「码写在错误消息开头」的真实 CLI 拒绝码：`python -m codist.prd check --fail-on E_MADE_UP` → `E_FAIL_ON_UNKNOWN`，`E_FAIL_ON_EMPTY` 同理（`tests/test_prd_fail_on.py:93` 已有反例）。扫描口径要覆盖这类产出路径，让 407 变成真实全集 |
| **P1-2** | `tests/fixtures/emitted-codes.json:211` | `E_PLACEHOLDER_MISSING` 不是「只改候选即可通过」：`tests/test_artifact_review.py:343` 证明它要写入匹配摘要的独立评审占位才能解除。按语义移到 `STATE_GATES`（或正确类别），并让它进入跃迁覆盖断言 |
| **P1-3** | `tests/gate_remedies.py:107` 等人工裁决条目 | `BLOCK_REVIEW_WAIVER` 的 remedy 只有 `review waive --root {root}`，实跑退 2 缺 `--type/--artifact-id/--revision/--expires-at/--authorization/--reason`。人工裁决条目必须是**可执行**的操作员决定命令；`flow check --ladder` 这类只读诊断不能当 remedy |
| **P1-4** | `tests/test_gate_liveness.py:474`、`:999` | 真实状态变更发生在声明的 remedy 序列之外（F2 靠测试直接追加 `task.accepted` 才清零；F6 是先改源码/清例外/删债务，表内 CLI 只是复验）。把「必要状态变更」并入可核对的序列，或把「复验」与「解除」分开记录；并逐码核对完整序列（给 `E_ARCH_CLOCK_READ`、`E_RUN_DEBT_EXPIRED` 的 remedy 塞无效 argv 时测试必须失败） |
| **P1-5** | `tests/test_gate_liveness.py:99`、`:704` | 探针失败（空 stdout / 非法 JSON / 只有 stderr 的 `E_INPUT`）被当成「活跃集为空」而判绿。必须区分「没有码」与「没读到码」：探针解析失败要显式失败，不能静默为空集 |
| **P1-6** | `tests/test_gate_liveness.py:1170` | F7 删的是 `arch/REGISTRY.json`，不是注册快照，`E_ARCH_SNAPSHOT_MISSING` 从未真正触发。按 `tests/test_arch_snapshot.py:64` 的仓内做法删/篡改真快照触发拒绝，再恢复原始字节并证明 rebuild 通过 |
| **P1-7** | `tests/test_six_ac_tightening_e2e.py:213`、`:297` | 「已收口且被收紧的老图不追溯」没被演练：夹具写的是 `drawing.validated` 而非 `drawing.closed`，`DRW-0001 rev1` 命中 `AC-70` 却无关闭事件（`src/codist/prd_revision.py:329` 不豁免）。先证明受影响图已关闭，再按 `drawing_id` 核对 `historical` 与 `stale_drawings` 对象数组；无关图保留作对照 |
| **P1-8** | `tests/test_six_ac_tightening_e2e.py:416`、AC-48 段 | AC-81 的 `check_subst(True, "unittest")` 在缺 `ac_id`/原命令/实际命令/理由/替换账本事件/收口计数时仍返回 `"recorded"` 并判绿；AC-48 只比较传入判定值集合，事件类型或错误码漂移不影响结果。这两条要有**行为级**证据（真实契约输入 → 拒绝/接受），收口绿不能替代 |
| **P1-9** | 验收收据 | 旧 `dispatch/M7B/T5/full-suite.out` 记录 3449 tests / 2 failures（除允许的 M6 红，还有 `test_current_segment_references_have_explicit_repository_allowlist`）。该字面量（`tests/gate_remedies.py:371` 的 `current.jsonl` note）现已不在，但**必须补一份当前写集的验收收据**证明只剩允许的那一条红 |
| **P2-1** | `tests/test_gate_liveness.py:1342` | F9 在阻塞态直接调 `milestones.arch_gate_report()` 却把点位记为 `codist.milestones confirm`。改记真实函数名，或补阻塞态 CLI 观测 |

`rejected-overengineering`：若你认为其中某条属于低概率加固，必须给出「仓内无真实反例」的证据才能驳回；有反例的一律修。评审员本轮提的**新**问题只作 P2 advisory（须附可复现输入），不阻断。

## 2. 评审入口：必须用 `scripts/review.py`（新增，已实测可用）

上一轮卡死的根因已定位，**不要自己拼 `codex exec ... -`**：`codex exec` 一次评审会往 stdout 打 300KB 级过程输出，父进程用管道收却不排空时，codex 会阻塞在 write —— 表现为「进程活着、CPU 空闲、无 socket、`-o` 文件 0 字节」，看起来像模型挂了。用固定入口，输出落文件、显式关 stdin、超时杀整棵进程树、失败重试：

```
C:\Users\cui\AppData\Local\Programs\Python\Python312\python.exe scripts\review.py ^
  --prompt-file dispatch\M7B\T5\review-task-r2.md ^
  --out dispatch\M7B\T5\review\codex-r2.md ^
  --timeout 300 --retries 2 --fallback-model gpt-6.2-sol
```

- `--timeout 300`：5 分钟无结果即重试，不要等 15 分钟。
- 退出码 0 = 评审落盘；2 = 两次都失败，**不要**在此状态下写「pass」。
- 评审提示词 ≤40KB：只内联本轮改动的关键片段 + 上述 10 条 + 验收要求，**不要内联全量源码**。
- **串行**：不要在全量测试还在跑的时候发评审（两者并发会把一次假死拖成半小时）。

## 3. 写集与禁区

写集：`tests/gate_remedies.py`、`tests/fixtures/emitted-codes.json`、`tests/test_gate_liveness.py`、`tests/test_six_ac_tightening_e2e.py`、`tests/test_code_capability_trace.py`、`docs/capability-baseline.json`（仅当测试侧能力被计入）、`dispatch/M7B/T5/**`。

允许为修复真实自锁做最小改动的生产文件（**不得放宽既有校验**）：`slice_digest.py`、`impact_points.py`、`alignment.py`、`impact_cone.py`、`impact_cone_inputs.py`、`debt_due.py`、`closure.py`、`arch_evidence.py`、`drawing_prd.py`。零余量按 §2.3：净增 ≤ 0，先整块抽取到有余量模块再调用。

禁区：`prd/**`、`arch/**`（含 `REGISTRY.json`、`impacts/**`、`ratchet.json`、快照）、`drawings/**`、`ledger/**`、`reviews/**`、`docs/TODO.md`、`drawings/DRW-0016.md`、`dispatch/M7B/OPS-LOG.md`、`scripts/**`（`scripts/review.py` 只调用不修改）、其他 `dispatch/**`。

> P1-6/P1-7 需要在**临时根**里删/篡改快照或造关闭事件；真实仓的 `arch/**`、`drawings/**`、`ledger/**` 一个字节都不许动。

## 4. 验收（实跑，贴退出码）

解释器：`C:\Users\cui\AppData\Local\Programs\Python\Python312\python.exe`，`$env:PYTHONPATH='src'`。

1. `python -m unittest tests.test_gate_liveness tests.test_six_ac_tightening_e2e tests.test_code_capability_trace` → 0
2. `python -m codist.arch check arch/ARCH-0001.md` → 0
3. `python -m codist.impact_cone check --pair PRD-0001.rev36__ARCH-0001.rev27` → 0
4. `python -m unittest discover -s tests -t .`

**两条已知红，原样接受、不得修**（T6 的活）：

- `test_m6_check_adds_no_prd_resigned_to_copy_ledger`：`arch/ARCH-0001.md` 仍把 `alignment.py` 标 `planned`。
- `python -m codist.impact_cone check`（不带 `--pair`）退 2：历史记录 `rev35__rev26` 的 `cone.sha256` 不符，T6 重生成。

全量必须贴汇总行，并证明**除那条 M6 红外没有第二个失败**（P1-9）。

## 5. pass 判据与提交

- pass = `P0=0` 且上述 10 项 `P1/P2=0`；评审最多 **2 轮**（r2、r3），第 2 轮不过就如实报残留。
- 达到 pass 后**必须提交**：只 `git add` 写集内实际改动 + `dispatch/M7B/T5/**`（逐文件确认，禁 `git add -A`；`*.log` 被忽略不用管）。提交信息：`M7B T5：全码 AST 扫描、三分类与九族跃迁证明（astra rN P0=0 P1=0）`。
- 提交后贴 `git log -1 --stat` 与 `git status`。

## 6. 回执 `dispatch/M7B/T5-FIX1/report.md`（评审落盘后再写）

`STATUS: pass|partial`；10 条逐条「修法 + 回归用例/断言名 + 证据命令」；扫描出的码总数与三类计数（由测试输出给出）；九族逐族「触发的码 / remedy 序列 / 结束活跃码集 / override 计数」；六 AC 逐条行为级证据；`rejected-overengineering` 清单（如有）；自审逐轮表；门禁退出码表（含全量汇总行与唯一已知红说明）；行数改前/改后；提交哈希；未决项。

## 7. 硬约束

- 不新增产品模块；不改 PRD/ARCH/图纸/账本/评审目录；不做与 T5 无关的重构。
- 不为凑覆盖写假 remedy：某码确实无法触发时，诚实归类并在回执写原因。
- 遇必须越界才能完成：停下，写清「卡在哪个对象哪条规则」，不要自行扩权。
- 结论先行、中文、表格不超过两屏。
