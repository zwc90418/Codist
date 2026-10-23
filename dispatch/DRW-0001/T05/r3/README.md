# T05 实现记录（DRW-0001 rev22）

> 结论：**空新文件认 `new file mode`、finding 带行摘要，都已实现；提交 `1380af4` 被反向判为 0。**

## 1. 身份与参数

| 项 | 值 |
|---|---|
| 图纸 | `DRW-0001` rev22，`drawing_hash = c9c0b13f…` |
| 任务 | `T05`，rev22 新增 D-05 / D-06，收据 C-07 |
| 提交 | `1380af4`（2 文件） |

## 2. 交付

### D-05 新文件判定（`src/codist/scope_drift.py`）

`FileDiff.is_new` 改为 `created or (old_seen and old is None)`：

- `new file mode` 这一行本身置 `created=True`。git 对**空文件**只发这一行，没有 `---/+++`，rev21 按 `old is None` 判就漏了。
- 保留 `--- /dev/null` 这条老路，是为了不动手写的测试夹具（`tests/test_scope_drift.py` 的 `diff(new=True)` 只发 `--- /dev/null`，两种来源都能证明"这是新文件"）。
- 顺带放宽了解析：只有 `deleted file mode` 或 `rename from/to` 的文件段不再被"缺 ---/+++"拒掉（rev21 的 30 条既有用例里就有这种形状）。

### D-06 finding 的行摘要（同文件）

`_drift()`：finding 的 `detail` 在有变更行时追加 `；该行：<摘要>`。

- 摘要取**首个新增行**（没有新增行才退回落到的第一行）：新增行才是被判越界的那个实体。
- 换行 / 回车 / 制表换成空格，按字符截到 **≤60**。
- 没有变更行（空新文件、纯 mode 变更、纯删除）时用固定文案，不要求摘要。
- 字段名仍是 `detail`（不是 `message`），CLI 打印的也是它。

收据 `tests/test_scope_drift_rev22.py`（8 条）：空新文件是 new；老横幅形状仍是 new；空新文件在 `tests/**` 下放行；`prd/**` 下被 forbidden 先拦；有变更行的 detail 带摘要；摘要截到 60 字符；无变更行不用摘要；制表被压平。

## 3. 收据实跑

```
$env:PYTHONPATH='src'
python -m unittest tests.test_scope_drift         → Ran 30 tests, OK
python -m unittest tests.test_scope_drift_rev22   → Ran 8 tests, OK
```

## 4. 债务

| 债务 | 依据 |
|---|---|
| 只有 `diff --git` + `index`、没有内容也没有 mode/rename 元数据的"header-only"段仍被当零变更接受 | T05 r2 review 的 p2，本轮没扩大范围 |
| 摘要只给首个新增行 | 多条变更行时其余行不摘要；定位够用，不是判定依据 |
