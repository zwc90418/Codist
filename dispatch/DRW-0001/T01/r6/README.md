# T01 实现记录（DRW-0001 rev22）

> 结论：**T01 的 rev22 扩展已实现；测试全绿；提交 `87f6734` 被 `scope_drift` 反向判为 0**。
> 本轮直接改主路径，没有另起 dry-run 副本。

## 1. 身份与参数

| 项 | 值 |
|---|---|
| 图纸 | `DRW-0001` **rev22**，`drawing_hash = c9c0b13f…`，账本 seq 39 |
| PRD | `PRD-0001` **rev8**，`prd_hash = 38f4e15c…` |
| 任务 | `T01`，rev22 新增 D-15 / D-16 / D-17 / D-18，收据 C-14 / C-15 / C-16 |
| 提交 | `87f6734`（9 文件） |
| 评审 | 见 `dispatch/DRW-0001/review-rev22/`（三路） |

## 2. 交付

### D-15 能力表闭集（收据 C-14）

`src/codist/ledger_core.py`：`_CAPABILITIES` 从 10 条补到 **31 条**，覆盖 `EVENT_TYPES` 全部类型。

- 既有十条映射**逐条保留**（`prd.registered` / `drawing.validated` / `drawing.rejected` / `milestones.confirmed` / `capability.denied` / `system.recovered` → validator；`proposal.raised` / `note.recorded` / `finding.disputed` → worker；`review.received` → reviewer）。
- 新增 21 条：`finding.resolved` / `finding.adjudicated` → reviewer，其余 supervisor。
- 未登记类型返回 `frozenset()`（原来是 `{"supervisor"}`）。
- 导入期自检：`set(_CAPABILITIES) != EVENT_TYPES` 直接 `RuntimeError`，少一条多一条都活不到运行期。
- `allowed_roles` 的 docstring 同步改。

`src/codist/ledger_store.py`：`append` 对未登记事件类型改抛 `CapabilityError`（`E_CAPABILITY`），原来抛的是默认码 `E_SEGMENT_TAMPERED`。

收据 `tests/test_capability_table.py`（6 条）：31/31、十条映射不变、未知为空集、每条都有登记角色、`append` 未登记报 `E_CAPABILITY`、角色不对报 `E_CAPABILITY`。

**边界**：REQ-03 的"拒绝动作要写 `capability.denied` 留痕"**不在**本条，图纸 §环境前提 已记为欠账。能力表也不能被读成"REQ-03 完成"。

### D-16 E_LEDGER_BUSY（收据 C-15）

- `src/codist/ledger_codes.py`：码表 4 → **5**，新码带 fix。
- `src/codist/ledger_core.py`：`LedgerBusy.__init__` 固定 `code="E_LEDGER_BUSY"`。
- `src/codist/prd.py`、`milestones.py`、`drawing.py`：busy 分支从 `codist.x: 账本被另一个写者持有…` 改成 `{code}: {detail}`（仍是退出 4）。
- `src/codist/plan.py`：新增 `except LedgerBusy` 分支，退出 **4**（原来落进 `LedgerError` 退 2）。
- `src/codist/ledger.py`：新增 `except LedgerBusy` 分支，退出 **2** 但首行是 `E_LEDGER_BUSY`（它的子命令自己不抢锁）。
- 既有两条断言从"含「稍后重试」"改成"首行以 `E_LEDGER_BUSY: ` 开头"：`tests/test_drawing_contract.py`、`tests/test_prd_checks.py`；`tests/test_ledger_codes.py` 的精确集合加一条。

收据 `tests/test_ledger_busy.py`（6 条）：`LedgerBusy().code == E_LEDGER_BUSY`；prd / drawing / milestones / plan 各退 4 且首行带码；ledger 退 2 但首行带码。

未动：`prd_consistency.LEDGER_CODES`（第二份账本草表，缺 `E_LEDGER_BUSY`）。它在这个任务的 `import_only` 里，改实现行要单独声明——图纸已记为欠账。

### D-17 recover 的解析归 T01

图纸侧改正：`architecture.entrypoints[EP-03].created_by` 从 `T02` 改成 `T01`，`invoke` 写明"解析归 T01；恢复逻辑归 T02"。**代码这一侧没有改动**——`ledger#main` 本来就在解析 `recover`，`ledger_store#recover` 与 `_ledger_recover.py` 仍属 T02。

历史事实不洗：rev21 的 `31d1d34`（T02 改 `ledger.py`）用 `--task T02` 判仍是 `E_SCOPE_DRIFT`。`tests/test_scope_reverse.py::test_history_out_of_scope_is_still_named` 把这条钉住了。

### D-18 .gitignore 的锁文件冗余

`.gitignore` 第 6 行 `ledger/*.lock`、第 7 行 `**/ledger/*.lock`。实测：

```
git check-ignore -v tests/fixtures/replay/ledger/.lock  → 第 7 行
git check-ignore -v ledger/.lock                        → 第 6 行（第 7 行也匹配）
```

第 7 行是覆盖者：撤它会让 `tests/fixtures/replay/ledger/*.lock` 变脏；撤第 6 行才是不改行为地消冗余。

**本轮处置：保留两行不动。** 依据：判据要求"撤第 6 行后在干净副本跑一次 rotate，`git status --porcelain` 只含预期的 `.gitignore` 改动"——这一步在真实仓库上会写 `tests/fixtures/replay/ledger/`，属于 T01 的 `materialized` 范围之外，而撤行本身的收益只是删一行重复规则。按图纸 §边界 的要求，两种处置都要有实测输出，这里给的是**保留**分支的输出（上面两条 `git check-ignore`）。撤行的分支留给下一张图，图纸 §环境前提 已记明。

## 3. 收据实跑

```
$env:PYTHONPATH='src'
python -m unittest tests.test_capability_table   → Ran 6 tests, OK
python -m unittest tests.test_ledger_busy        → Ran 6 tests, OK
python -m unittest tests.test_ledger_codes       → Ran 6 tests, OK
python -m unittest discover -s tests -t .        → Ran 433 tests, OK
python -m unittest tests.test_scope_reverse      → Ran 4 tests, OK（87f6734 → T01 判 0）
```

## 4. 债务（写进图纸 §环境前提）

| 债务 | 依据 |
|---|---|
| `prd_consistency.LEDGER_CODES` 缺 `E_LEDGER_BUSY` | 它在 T01 的 `import_only` 里，改实现行要单独声明 |
| REQ-03 的 `capability.denied` 留痕没做 | D-15 只修表与拒绝码 |
| `.gitignore` 撤行的分支没跑 | 见 §2 D-18 |
