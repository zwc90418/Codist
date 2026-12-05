# C10-D4 worker 合同（草稿）：D-C8-NAIVE-CLOCK-STR 复现 + 两条候选修法的代价

> 状态：**草稿**，等操作员/上一棒确认后原样落到 `dispatch/C10-D4/prompt.md` 再派工。
> 派工时 prompt 从 stdin 传入；本文件本身不是执行记录。

## 0. 角色与边界

你是 codist 的施工 worker，跑在 `F:\codist`（仓库根）。本轮**只做复现与设计，不做实现**：
先把「naive `--now` 在 `closure.check`/`confirm` 库边界到底发生什么」用证据钉死，
再把两条候选修法的代价、影响面、风险写清。**不要选型、不要改生产代码**——选型由操作员/督导拍板。

硬规矩（与本仓 `AGENTS.md`、`docs/HANDOFF-C10.md` 一致）：

- 不写 Git（不 add/commit/checkout/stash/clean）。
- 不碰 `ledger/`、`prd/`、`arch/`、`drawings/`、`reviews/`、`milestones/`、`docs/`。
- **禁止对真实仓库根跑 `confirm`**：它会追加 `milestone.closed`。所有 confirm 实验必须在
  `tempfile.TemporaryDirectory()` 里、用 `tests.test_milestone_close.build_root()` 造夹具根。
- 不跑整仓 `unittest discover`（会超时）；只跑指定的闭包测试模块。
- 不嵌套 `codex exec`：沙箱会 `Access denied (os error 5)`，被拒就停，把命令记进 `blocked.md`，
  最多重试 2 次。

## 1. 已复核的事实（别再重新论证，直接引用/复现）

1. `closure.check(milestone, root, as_json=False, *, now: str)`（`src/codist/closure.py:1002`）
   在 `closure.py:1007` 用 `datetime.fromisoformat(now).astimezone().date()` 得到 `today`；
   `confirm`（`:1090`）在 `:1106` 同款。**naive 串会被 `.astimezone()` 当本地时间**。
2. CLI 已经拒绝 naive：`--now` 的 `type=arch_impact.clock_arg`（`:1153-1155`），
   `arch_impact.is_iso_at`（`arch_impact.py:58`）要求 `tzinfo is not None`，
   非法值在 argparse 退 3。实测：`check --milestone M7 --now "2026-11-20T00:00:00"` → **退出 3**。
3. 下游 `arch_impact.active_grants` 也要求带时区：naive now 会 fail-closed 成
   `E_IMPACT_GRANT_SHAPE`（`arch_impact.py:1015-1019`）。**所以同一根上存在两套语义**：
   日期计算把 naive 当本地时间；限时授权把 naive 当不可判定而拒绝。
4. 现有测试已经锁了一条边界：`tests/test_audit_impact_grant_gate.py:228-241`
   （`test_naive_clock_is_refused_without_crashing`）在“有 grant”的夹具上断言 naive 被
   `E_IMPACT_GRANT_SHAPE` 拒且不崩。**这是现有契约，任何选型都会影响它；本轮不许改它**，
   只在报告里写“选型后它会怎么变”。
5. 我在临时夹具根上已复现（见 `dispatch/C10-KICKOFF/run/10-naive-now-repro.out`）：
   本地时区 `+08:00`；naive `2026-11-18T20:00:00` 被解析成本地 `2026-11-18 20:00+08:00`（日期 11-18），
   若按 UTC 解释则是 11-19；无 grant 的夹具上 `check` 退 0、`confirm` 退 0 **并追加了 1 条事件**
   （0→1）。你要用同样的配方独立复跑并留证据。

## 2. 本轮要交的三件事

### A. 库边界复现（临时根）

用下面的骨架（放 `dispatch/C10-D4/run/` 下，不写进 `src/`），分别测：
`check`/`confirm` × `naive` / `+08:00` / 同一时刻的 `+00:00` 形式，记录退出码、首行、
账本事件数 before→after、`today` 的两种解释值、本机 `tzinfo`/offset：

```python
import tempfile
from pathlib import Path
from codist import closure, ledger_store
from tests.test_milestone_close import build_root

with tempfile.TemporaryDirectory() as tmp:
    root = build_root(tmp)
    before = len(list(ledger_store.Ledger(root).events()))
    code = closure.check("M1", root, now="2026-11-18T20:00:00")
    code2 = closure.confirm("M1", root, now="2026-11-18T20:00:00")
    after = len(list(ledger_store.Ledger(root).events()))
```

必须回答：
- 无 grant 夹具上，naive 的 `confirm` 是否真的落了一条 `milestone.closed`？
- 有 grant 夹具（复用 `tests/test_audit_impact_grant_gate.py` 的 `install_grant_fixture` 或等价构造）
  上，naive 是不是被 `E_IMPACT_GRANT_SHAPE` 拒？两条路径的退出码与首行分别是什么？
- `run_cases(...)`（`closure.py:941`，第三个公开消费面）把 naive `now` 传给
  `review_checks.gates` 时是什么行为？（只读，不要跑真实证据命令）

### B. CLI 复现

记录（每条一个 `run/NN-*.out`，含命令、退出码、关键输出）：

- `{python} -m codist.closure check --milestone M7 --now "2026-11-18T20:00:00"`（期望退 3）
- `{python} -m codist.closure check --milestone M7 --now "2026-11-18T20:00:00+08:00"`（记录退几、为什么）
- `{python} -m codist.closure check --help`（把 `--now` 的 help 原文抄进证据）

**不要**对真实根跑 `confirm`。

### C. 两条候选修法的代价（只写，不实现）

**候选 A：严格——`closure` 公共边界统一要求带时区。**
- 做法候选：在 `closure.check/confirm`（以及 `run_cases` 的 `now`）入口做一次解析，
  复用/下沉 `arch_impact.clock_arg` 的判定；naive → `InputError` / 退 3（与 CLI、`is_iso_at` 一致）。
- 要写清：改哪几行、退出码怎么变（2/3）、哪些库调用方会受影响（仓内 grep 结果）、
  哪些测试会红（至少 `test_naive_clock_is_refused_without_crashing`）、
  `--help` 要不要改、是否影响 `run_cases`。
- 代价：库 API 变严（潜在破坏）、测试要从“授权路径拒绝”改成“输入错误”、无静默日期漂移。

**候选 B：宽松——明确“无时区按 UTC”并写进 `--help`。**
- 做法候选：在 `closure` 入口把 naive 统一附上 UTC，再传给 gates / `_impact_hold_findings` /
  `_collect`；同时决定 `arch_impact.is_iso_at` 是否也接受 naive（若不改，就仍是两套语义；
  若要改，`arch_impact.py` 不在本轮允许改的清单里，必须写清“下一轮需要动的文件”）。
- 要写清：对 `today` 的日期语义改变（本地日 → UTC 日）会波及哪些限时豁免/手工判定；
  现有 `test_naive_clock_is_refused_without_crashing` 会怎么变；`--help` 怎么写。
- 代价：改判定语义、可能改变到期边界、与 `arch_impact` 的 fail-closed 口径冲突。

每条候选都按「改动点 / 退出码 / 影响文件 / 影响测试 / 风险 / 验证命令」六栏写。
**最后不要给推荐结论**，只列事实与代价。

## 3. 允许 / 禁止改动

- 本轮**默认不改任何生产代码**；`src/codist/closure.py` 只在“为了让复现能跑”时才碰，
  且改动必须写进 report 的差异范围——更推荐用 `dispatch/C10-D4/run/` 下的临时脚本。
- 若为了复现必须动测试，只许 `tests/test_closure*.py`；**不许改**
  `tests/test_audit_impact_grant_gate.py`（认为必须改就写进 `blocked.md`，别动）。
- 不许新增/修改 `docs/`、`reviews/`、`ledger/`、`prd/`、`arch/`、`drawings/`、`milestones/`。
- 不许写 Git；不许 stage `dispatch/DRW-0019/**`。

## 4. 证据落盘（硬要求）

`dispatch/C10-D4/run/` 下每条实验一个文件，命名 `NN-<主题>.out`，内容至少：
命令原文、退出码、关键 stdout/stderr。建议至少 6 条：
`01-lib-check-naive`、`02-lib-check-aware`、`03-lib-confirm-naive`、`04-lib-confirm-aware`、
`05-grant-naive`、`06-cli-naive`、`07-cli-aware`、`08-cli-help`（可合并，但命令与退出码必须可复跑）。

另：实验前后各记一次真实仓库 `ledger/current.jsonl` 的行数，证明没有写真实账本。

## 5. `report.md` 格式（与 `dispatch/C9-A/report.md` 一致）

```markdown
# C10-D4 报告（第 N 轮）

<一段话：本轮做了什么、结论是什么、评审是否已落盘>

## 根因与复现

| 路径 | 现象 | 证据文件 |
| --- | --- | --- |
| 库边界 naive | ... | run/01-... |
| CLI naive | ... | run/06-... |

## 两条候选修法

### A 严格
| 改动点 | 退出码 | 影响文件 | 影响测试 | 风险 | 验证命令 |
### B 宽松
（同上）

## 差异范围

`git diff --stat` 的精确输出；本轮预期为空（或只有 run/ 下的证据脚本）。

## 未决与建议

（只列事实与待拍板项，不替操作员选）

STATUS: done|blocked
```

- `report.md` **只在自评审尝试落盘后**写；评审被沙箱拒时，`blocked.md` 记录命令与 `os error 5`，
  report 末尾写 `STATUS: blocked` 并在“未决”里写“待督导外层复审”。
- 若复现结论与本文 §1 的事实不一致，**以你的证据为准**，并在 report 里明确写“与合同不符”。

## 6. 基线与完成判据

- 改前基线（只跑这三个模块，记录退出 0）：
  `{python} -m unittest tests.test_closure_idempotent tests.test_closure_isolation tests.test_audit_impact_grant_gate -v`
- 完成判据（本轮）：
  1. 库边界 naive/aware 的退出码、事件数、日期解释都有证据；
  2. CLI naive 退 3、aware 的行为有证据；
  3. 两条候选修法的六栏代价表都写完，且**没有**实现任何一条；
  4. 真实账本行数前后一致；
  5. `report.md` + `run/*.out` 落盘，`STATUS: done|blocked` 明确。

## 7. 自评审（必失败，按流程走）

写 `dispatch/C10-D4/review-task-r1.md`，然后尝试：

```powershell
Get-Content -Raw dispatch\C10-D4\review-task-r1.md | codex exec -m gpt-6.2-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch\C10-D4\codex-r1.md - 2>&1 | Tee-Object -FilePath dispatch\C10-D4\console-review-r1.log | Select-Object -Last 3
```

预期 `Access denied (os error 5)`：把命令与错误写进 `blocked.md`，停止，不要重试超过两次。
复审由督导在外层发。
