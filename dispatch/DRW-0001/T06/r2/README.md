# T06 实现记录（DRW-0001 rev22）

> 结论：**drawing / milestones 的 busy 出口补齐；半账本夹具的 `missing_ok` 保留（依据见下）。提交 `53d2188` 被反向判为 0。**

## 1. 身份与参数

| 项 | 值 |
|---|---|
| 图纸 | `DRW-0001` rev22，`drawing_hash = c9c0b13f…` |
| 任务 | `T06`，rev22 新增 D-03，收据 C-13 |
| 提交 | `53d2188`（3 文件） |

## 2. 交付

### drawing / milestones 的 busy 出口（D-16 的 T06 部分）

`src/codist/drawing.py`、`src/codist/milestones.py` 的 `except LedgerBusy` 分支从

```
codist.drawing: 账本被另一个写者持有，可稍后重试：{exc}
```

改成

```
{exc.code}: {exc.detail}
```

退出码仍 4。首行现在是 `E_LEDGER_BUSY: …`，与 prd / plan 一致。

`tests/test_drawing_contract.py` 里那条 busy 断言从"含「稍后重试」"改成"首行以 `E_LEDGER_BUSY: ` 开头"——断言的是码，不是文案。

### 半账本夹具（D-03）

`tests/test_cli_exit.py` 的 `half_ledger()` **本来就已经**在 HEAD 缺失时调 `Ledger(root).last()` 重建，rev22 不改它造 HEAD 的方式。

`missing_ok=True` 的处理：**保留**。理由：

- 干净克隆里 `ledger/HEAD.json` 不存在（被 `.gitignore` 忽略），`test_half_ledger_rebuilds_missing_ignored_head` 要表达的就是"HEAD 缺失时也能重建"。
- 把它改成裸 `unlink()` 在干净副本里直接 `FileNotFoundError`，实测：`ERROR test_half_ledger_rebuilds_missing_ignored_head → FileNotFoundError tests/test_cli_exit.py:99`。
- 因此 `missing_ok=True` 不是"为让别人变绿而放宽的守卫"，它是这条用例要覆盖的场景本身。图纸 D-03 早期草稿写"必须撤掉"，是写反了；修订版已改为"先把存在性判断写清楚"，实现上保留。

## 3. 收据实跑

```
$env:PYTHONPATH='src'
python -m unittest tests.test_cli_exit           → Ran 6 tests, OK（工作区，有被忽略的 HEAD.json）
python -m unittest tests.test_drawing_contract   → OK
```

干净副本（`git archive HEAD`，无 `ledger/HEAD.json`）里同一条用例也过：

```
python -m unittest tests.test_cli_exit           → Ran 6 tests, OK
```

## 4. 债务

| 债务 | 依据 |
|---|---|
| 事件 append 早于产物写 | T06 r1 的 p3，rev21 就有的顺序问题 |
| 快照不含 `.lock` | 同上 |
