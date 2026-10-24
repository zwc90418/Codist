# 派工：DRW-0002 / T02「属主派生与仓库级 OWNERS」

> 你是施工 worker。工作区 `F:\codist`（Windows，PowerShell 7）。只做这一件事：按已注册的施工合同完成 **T02**，并逐条交回收据。
> 合同：`drawings/DRW-0002.md` **rev14**，`drawing_hash = 953991a67afbe233a59d71fc13601a82f07255663434110d73bc982c7fba8c12`，账本 seq 60，钉 PRD-0001 **rev11**（`975fdf07…`）。
> 前置：T01 已交付并复核通过（`dispatch/DRW-0002/T01/review.md` 必读，尤其 §5「对 T02 的绑定约束」）。
> 只读参考：`AGENTS.md`、`prd/PRD-0001.md`（rev11 的 AC-78）、`docs/DRAWING-CODES.md`、`dispatch/M1-CLOSE/issue-inventory.md`。

## 0. 环境（照抄，别猜）

- Python：`E:\python\python.exe`（3.12.9）；`PYTHONPATH=F:\codist\src`；`PYTHONIOENCODING=utf-8`。
- 命令一律 `{python} -m codist.<模块>`；只用标准库。
- 只本地提交，**永不 push**；一次提交只含本任务的精确文件。
- 不重启、不停 DSH 服务。基线提交是 `a6b5615`。

## 1. 你在造什么

T02 是属主判定与仓库级 `OWNERS` 的唯一权威。写权口径按 **AC-78 rev11**：路径等于模块 `path_prefix` **且**该图 `modules` 里声明了该模块 → 该模块；`authority_of` 只作引用、不授予写权。

| id | 交付物 | 关键要求 |
|---|---|---|
| D-01 | `src/codist/ownership.py`（新建） | 六条有序派生规则：①DEC-01 移交表 ②无移交时数候选声明（两图都声明 → `E_OWNER_DUPLICATE`）③模块测试最长前缀 ④仓库级 `OWNERS` ⑤校验器产物 ⑥任务产物，都不中 → `E_OWNER_UNKNOWN`；另导出 `owner_of(drawing_id, path)` |
| D-02 | `OWNERS.json`（仓库根，派生） | 33 条（条数从本图 `declarations.owners` 派生，不写字面量）：20 个入口级测试 + 9 份文档 + 3 份新文档 + `docs/PROGRESS.md`；一文件一属主、`reason` 必填；同路径两属主 `E_OWNER_DUPLICATE`；模块测试按规则③派生、不进表；**由任何一次 full check 物化**：同内容不重写、变化时先校验再原子替换（DEC-20） |
| D-03 | `scope_drift` 先拆再加 | 539 行 → **≤400**，净增 0；diff 解析与按序判定留 `scope_drift.py`，声明形状与目标判定移入 `ownership.py`；`@2` 语义下**删 `forced`**；`created` 只吃 `--baseline`（不跑 git）；`modified` 判行区间与字段并覆盖纯删除 |
| D-04 | `tests/test_ownership.py`、`tests/test_scope_drift_owners.py` | AC-78 收据：模块声明 + `path_prefix`、最长前缀、`writes` 越权（`src/**` 与模块测试本人也不许用 `writes`）、本人对 `OWNERS` 路径的 `writes/modified` 放行、非本人认领拒绝、`created` 正反例、`modified` 纯删除与越区、`OWNERS` 冲突、双声明 `E_OWNER_DUPLICATE`、目录前缀覆盖子树、非属主 `generated` 放行 |
| D-05 | 夹具与坏图 | `tests/fixtures/owners/{head.txt,owners-sample.json,owners-conflict.json,owner-conflict.md,illegal-writes.md}`、`tests/fixtures/scope-drift/{owned.diff,unknown-owner.diff,created.diff}`、`tests/test_owner_handover.py`（合计 9 条 `created`） |

## 2. 步骤（每条都要真跑、留收据）

| C | 命令 | 期望退出码 |
|---|---|---|
| C-01 | `{python} -m unittest tests.test_ownership` | 0 |
| C-02 | `{python} -m unittest tests.test_scope_drift_owners` | 0 |
| C-03 | `{python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/import-only.diff --drawing drawings/DRW-0001.md --task T01` | 0 |
| C-04 | `{python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/undeclared.diff --drawing drawings/DRW-0001.md --task T01` | 2（首行 `E_SCOPE_DRIFT`） |
| C-05 | `{python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/owned.diff --drawing tests/fixtures/owners/illegal-writes.md --task T02 --baseline tests/fixtures/owners/head.txt` | 2（**首行** `E_SCOPE_DECL_INVALID`，不许先被 forbidden 拦） |
| C-06 | `{python} -m unittest tests.test_scope_drift` | 0（既有越界用例一条不少） |
| C-07 | `{python} -m codist.drawing check drawings/DRW-0002.md` | 0，且 `OWNERS.json` 落盘 |
| C-08 | `{python} -m unittest tests.test_owner_handover` | 0（两图注册序 + 移交表 + 模拟 rev24） |

`import-only.diff` / `undeclared.diff` 与 `tests/fixtures/owners/head.txt` 等属 D-05 的 `created`；C-03/C-04 不传 `--baseline`（缺席即放行），C-05 必须传。

## 3. 写权限（只许这些）

- `authority_of` → `ownership#owner_of`、`scope_drift#check`：可写 `src/codist/ownership.py`（新建）、`src/codist/scope_drift.py`。
- `created` → 上表 D-05 的 8 份夹具/坏图 + `tests/test_owner_handover.py`；`tests/test_ownership.py`、`tests/test_scope_drift_owners.py` 按 `tests/test_<模块>_*.py` 规则。
- **禁止**：`prd/**`、`reqdiscuss/**`、`drawings/**`、`ledger/**`（事件只由校验器写）、别的任务的文件、**共享夹具** `tests/support.py` 与 `tests/drawing_support.py`（T01 曾因改后者被判一次 `E_SCOPE_DRIFT`；你要用就写 `proposal-<n>.md` 停等）。

### 3.1 唯一一处书面例外（督导裁决，rev15 补入合同）

D-02 要求「表由**任何一次** full check 物化」，而组合根是 `drawing.py`、T02 的 authority 里没有 `drawing`。**特批**你改 `src/codist/drawing.py` 两处，别的行一行都不许动：

1. 顶部 import（如 `from .ownership import write_owners`）；
2. `_commit()` 函数**尾部**加一行物化调用（`_commit` 在已注册版本的重复校验里也会走，T01 的 C-11 已证明它幂等）。

收据里必须贴出这两处的 diff hunk（`git diff` 原文），并说明「除此之外 `drawing.py` 无改动」（`git diff --stat` 佐证）。若你还想改第三处，停下写 `proposal-<n>.md`。

## 4. 三条绑定约束（T01 复核留的，不遵守就算没交付）

1. **`ownership.check_registration(block, findings)`**：`drawing.py` 的注册口按 `(block, findings)` 调用第六个检查器（`CHECK_MODULES` 里 `("ownership", "check_registration")`），**签名不许改、名字不许改**；该函数只判不写（写盘只在 `write_owners`）。
2. **码名与 fix 以 `docs/DRAWING-CODES.md` 为准**，不新造码。`E_OWNER_*`、`E_SCOPE_*` 已在表里；确需新码先写 `proposal-<n>.md`。
3. **收据必须含 `scope_drift` 自审**（审你自己的 diff），配方见 §5。

## 5. 自审配方（必须真跑并贴结果）

```powershell
git worktree add F:\codist-t02-base a6b5615      # 基线，非破坏性
git diff a6b5615 HEAD > F:\codist-t02-base\t02.diff
cd F:\codist-t02-base
{python} -m codist.scope_drift check --diff t02.diff --drawing drawings/DRW-0002.md --task T02 --root .
git worktree remove F:\codist-t02-base --force   # 用完删掉
```

期望：**0 条 finding**。若报 `E_SCOPE_DRIFT`，要么收回改动，要么写 `proposal`（`drawing.py` 那两处例外若被报出来，在报告里点名并引 §3.1）。

## 6. 交付与报告

- 每完成一条 C，在 `dispatch/DRW-0002/T02/receipt.md` 追加一行：`C-xx | 命令 | 退出码 | 输出摘要`。
- 小步提交，提交信息带 C 编号；不混格式化。
- 最后交回报告（正文）：
  1. 每条 C 的命令、退出码、关键输出（失败也贴首行码）；
  2. 变更文件清单（新增/修改），含 `drawing.py` 两处 hunk 与 `git diff --stat`；
  3. 提交哈希；
  4. `scope_drift` 自审结果；
  5. `OWNERS.json` 的条数与前后两次 full check 是否字节相同（幂等证据）；
  6. 未决/风险（没有就写“无”）；
  7. 终局自检：`{python} -m unittest discover -s tests -t .` 的条数与结果（**不得低于 470**）。
- 发现合同缺口：**不要自裁**，写 `dispatch/DRW-0002/T02/proposal-<n>.md`（gap / options / 影响 / 建议），停下等督导裁。
