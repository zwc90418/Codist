# 派工：DRW-0002 / T03「裁决留痕：五段记录」

> 你是施工 worker。工作区 `F:\codist`（Windows，PowerShell 7）。只做这一件事：按已注册的施工合同完成 **T03**，并逐条交回收据。
> 合同：`drawings/DRW-0002.md` **rev14**，`drawing_hash = 953991a67afbe233a59d71fc13601a82f07255663434110d73bc982c7fba8c12`，账本 seq 60，钉 PRD-0001 **rev11**。
> 前置：T01、T02 已交付并复核通过；`dispatch/DRW-0002/T0{1,2}/review.md` 必读（尤其 T02 复核 §5 的四条约束）。
> 只读参考：`AGENTS.md`、PRD rev11 的 **AC-79**、`docs/DRAWING-CODES.md`、`docs/HANDOFF-SUPERVISOR.md` §9。

## 0. 环境（照抄，别猜）

- Python：`E:\python\python.exe`（3.12.9）；`PYTHONPATH=F:\codist\src`；`PYTHONIOENCODING=utf-8`。
- 命令一律 `{python} -m codist.<模块>`；只用标准库。
- 只本地提交，**永不 push**；小步提交（每步一个，信息带 C 编号）。
- 不重启、不停 DSH 服务。
- **自审基线 = 本次派工时的 HEAD**（开工前自己 `git rev-parse HEAD` 记下来，不要用任何写死的哈希）。

## 1. 你在造什么

T03 是「缺口裁决必须留痕」的唯一权威：每条裁决必须是五段记录，形状与引用关系由 `decision.check` 判。

| id | 交付物 | 关键要求 |
|---|---|---|
| D-01 | `src/codist/decision.py`（新建） | 五段：`gap` / `options` / `decision` / `owner` / `revisit`，`id` 形如 `DEC-01`；`check(block, findings)` 逐段判空与形状，缺段报 `E_DECISION_INCOMPLETE`；注册时每个未覆盖缺口必须被 `decision_refs` 指到，否则 `E_DECISION_MISSING` |
| D-02 | 记录的不可变与单向状态 | 同一 `DEC` id 不得改写 `decision` 段；状态单向 `proposed→decided→done`；评审只能引用或反驳，重开同一 gap 报 `E_DECISION_REOPENED`；本图 22 条记录同时是机制的示范 |
| D-03 | `tests/test_decision_record.py` + 夹具 | AC-79 收据：缺段拒、无记录拒、引用放行、改写 `decision` 段拒、同一 gap 第二次裁决拒；夹具 `tests/fixtures/declarations/decision-incomplete.md` **只缺 `owner` 一段** |

## 2. 步骤（每条都要真跑、留收据）

| C | 命令 | 期望退出码 |
|---|---|---|
| C-01 | `{python} -m unittest tests.test_decision_record` | 0 |
| C-02 | `{python} -m codist.drawing check drawings/DRW-0002.md` | 0（本图 22 条记录过注册口） |
| C-03 | `{python} -m codist.drawing check --stage list drawings/DRW-0002.md` | 0（确认前自检不因缺记录变贵，且不写盘） |
| C-04 | `{python} -m unittest tests.test_declaration_model tests.test_decision_record` | 0 |

## 3. 写权限（只许这些）

- `authority_of` → `decision#check`：可写 **新建** `src/codist/decision.py`。
- `created` → `tests/fixtures/declarations/decision-incomplete.md`；`tests/test_decision_record.py` 按 `tests/test_<模块>_*.py` 规则。
- **禁止**：`src/codist/drawing.py`（T02 的书面例外只给了物化钩子，你不动它）、`tests/test_check_registry.py`（它的缺项负例已改成显式模拟，会随你落 `decision` 自动收紧——**它变红就是你的回归**）、共享夹具 `tests/support.py` 与 `tests/drawing_support.py`、`prd/**`、`reqdiscuss/**`、`drawings/**`、`ledger/**`、别的任务的文件。
- 发现合同缺口：**不要自裁**，写 `dispatch/DRW-0002/T03/proposal-<n>.md`（gap / options / 影响 / 建议），停下等督导裁。

## 4. 五条硬约束（不遵守就算没交付）

1. **别把旧图判红**：`drawing check drawings/DRW-0001.md` 现在必须仍然 `pass`。0001 是 `@1`、**0 条决策记录**；`decision.check` 不能因为"没有记录"就把已注册的 `@1` 图判红。判据以 AC-79 为准：缺字段/有缺口却没记录才拒。
2. **本图必须仍然 `pass`**：22 条记录（分散在各任务 `declarations.decisions[]`）要全部通过，且 C-02 的复跑**不得新增账本事件**（该 rev 已注册，事件数 +0）。
3. **`list` 阶段不写盘、不跑注册门禁**：`--stage list` 退出 0，工作树无新增/改动文件（`git status --porcelain` 为空）。注册门禁 `register_check` 只在 full 跑——别把它挪进 `validate_machine`。
4. **码名与 fix 以 `docs/DRAWING-CODES.md` 为准**，不新造码。`E_DECISION_*` 已在表里；确需新码先写 `proposal-<n>.md`。
5. **收据必须含 `scope_drift` 自审**（配方见 §5）。

## 5. 自审配方（必须真跑并贴结果）

```powershell
$base = git rev-parse HEAD          # 开工前记下，写进收据
git worktree add F:\codist-t03-base $base
git diff $base HEAD > F:\codist-t03-base\t03.diff
cd F:\codist-t03-base
{python} -m codist.scope_drift check --diff t03.diff --drawing drawings/DRW-0002.md --task T03 --root .
git worktree remove F:\codist-t03-base --force
```

期望：**0 条 finding**（T03 的写权限应当正好覆盖你的改动；有 finding 就收回改动或写 `proposal`）。

## 6. 交付与报告

- 每完成一条 C，在 `dispatch/DRW-0002/T03/receipt.md` 追加一行：`C-xx | 命令 | 退出码 | 输出摘要`。
- 最后交回报告（正文）：
  1. 每条 C 的命令、退出码、关键输出（失败也贴首行码）；
  2. 变更文件清单（新增/修改）；
  3. 提交哈希；
  4. `scope_drift` 自审结果（含基线哈希）；
  5. C-02 前后账本事件数（必须相等）；
  6. 未决/风险（没有就写“无”）；
  7. 终局自检：`{python} -m unittest discover -s tests -t .` 的条数与结果（**不得低于 523，且 0 failures / 0 skip**）。
