# T04 实现记录（DRW-0001 rev22）

> 结论：**plan 的 busy 出口补齐；`DIRECT_ACCESS_ALLOWLIST` 由 T04 正式裁定保留。提交 `64da722` 被反向判为 0。**

## 1. 身份与参数

| 项 | 值 |
|---|---|
| 图纸 | `DRW-0001` rev22，`drawing_hash = c9c0b13f…` |
| 任务 | `T04`，rev22 新增 D-05，收据 C-07 |
| 提交 | `64da722`（1 文件） |

## 2. 交付

### plan 的 busy 出口

`src/codist/plan.py` 新增 `except LedgerBusy` 分支：退出 **4**，首行 `E_LEDGER_BUSY: {detail}`。原来 `LedgerBusy` 落进 `except LedgerError`，退出 2 且首行是 `E_SEGMENT_TAMPERED`。

### e2e 直读白名单的裁定

`tests/test_plan_segments.py` 的 `DIRECT_ACCESS_ALLOWLIST` 里那一行 `tests/test_ledger_e2e.py` 是 rev21 的 T03 越权加的。rev22 由 T04（这条规则的属主）正式裁定：**保留**。

理由：`tests/test_ledger_e2e.py` 的 seed、HEAD 断言与字节不变断言**必须**直读段文件——它是夹具构造，不是消费者读。把它从白名单里删掉会让 `test_current_segment_references_have_explicit_repository_allowlist` 报出 4 处 `current.jsonl` 引用（实测），而"把字节级断言删掉"又违反 T03 的 must_not。

处置方式：白名单项保留，但**属主明确是 T04、理由写在这里**，不再是"T03 自己给自己开后门"。

## 3. 收据实跑

```
$env:PYTHONPATH='src'
python -m unittest tests.test_plan_segments   → OK
python -m unittest tests.test_ledger_e2e      → OK
```

## 4. 债务

| 债务 | 依据 |
|---|---|
| `load_events` 在一次命令里被读两遍 | T04 r1 的 p3 |
| 空账本的语义（2 还是 3） | T04 r1 的 p3 |
