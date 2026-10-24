# T02 proposal-1：T01 的“ownership 检查器缺席”断言已被本任务证伪

## gap

`tests/test_check_registry.py`（OWNERS 表里属 `DRW-0002/T01`）有两条断言把
“ownership 检查器还不存在”当成前提：

- `test_first_registration_without_checkers_is_rejected_by_default`（第 155 行）
  断言首次注册的缺项消息里必须出现 `ownership`；
- `test_require_checks_rejects_one_missing_checker`（第 199 行）
  把 `ownership` 从 `STUBS` 里拿掉来模拟“六项缺一项”。

T02 交付 `ownership.check_registration` 之后，这两条前提必然为假：缺项集合变成
`checklist / decision / drawing_relations / prd_revision`，`ownership` 已就位。
`discover` 因此是 **522 tests / 2 failures**，且两条失败都是这一个文件。

该文件不在 T02 的 `authority_of`、`created` 或 `writes` 里，也不是
`tests/test_<模块>_*.py`；按派工书 §3 它属于“别的任务的文件”，改它就是一次新的
`E_SCOPE_DRIFT`（T01 复核 §4.1 已因改共享夹具记过一次）。所以停在这里等裁。

## options

| 选项 | 内容 | 代价 |
|---|---|---|
| A（推荐） | 授权 T02 做最小改动：第 155 行断言 `prd_revision`；第 199 行改成拿掉 `prd_revision`，第 205–206 行同步换名 | 2 行断言，无生产代码；立刻恢复 discover 全绿 |
| B | 由 rev15 / T10 C-11 一并改（T10 反正要移除 `STUBS` 占位、用真实六项跑 `--require-checks`） | T02 的终局 discover 保持 2 红到 T10，T10 C-17 前必须先修 |
| C | 保持现状，只登记在 rev15 待办 | 与 B 相同，但没有到期点 |

## 影响

- T02 的 C-01…C-08 全部 0；生产行为没有缺口，`--require-checks` 的真实缺项证据
  已在 `tests/test_ownership.py::test_registration_reports_missing_ownership_as_present`
  给出：`missing = checklist / decision / drawing_relations / prd_revision`，不含 `ownership`。
- 只有 discover 的两条旧断言红；它们测的是“检查器缺席”，而该缺席状态已被本任务消除。
- 若选 A，不需要改 `src/**`、`drawings/**`、账本或任何共享夹具。

## 建议

批准 A。改动只有 `tests/test_check_registry.py` 两处：

```diff
-            self.assertIn("ownership", messages)
+            self.assertIn("prd_revision", messages)
...
-            present = {name: attr for name, attr in STUBS.items() if name != "ownership"}
+            present = {name: attr for name, attr in STUBS.items() if name != "prd_revision"}
...
-            self.assertIn("ownership", output)
+            self.assertIn("prd_revision", output)
```

（若想保留“ownership 真实存在”的正向断言，可另加一条
`self.assertNotIn("ownership", output)`；这不改变上面两处的语义。）
