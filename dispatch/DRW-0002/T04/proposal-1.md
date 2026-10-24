# T04 施工缺口提案 1：T02 的 `test_ownership.py` 把「checklist 尚未交付」写死了

- 日期：2026-10-24
- 状态：**待裁**（不影响 C-01…C-04，影响终局 `unittest discover` 的 0 failures）
- 对象：`tests/test_ownership.py`（T02 的模块收据，T04 无权写）

## gap

`tests/test_ownership.py:356-362`：

```python
def test_registration_reports_missing_ownership_as_present(self) -> None:
    """T01 复核 §5.3：六项缺项里不再出现 ownership。"""
    block = drawing.read_document(ROOT / "drawings" / "DRW-0002.md")[0]
    missing = drawing.run_attached_checks(block, [])
    self.assertNotIn("ownership", missing)
    self.assertIn("checklist", missing)  # T04 尚未交付
```

这条用例的本意只是「ownership 已就位、不再出现在缺项里」；最后一行把 T04 的**未交付状态**
写成了断言。T04 交付 `codist.checklist` 后，`run_attached_checks` 的缺项只剩
`drawing_relations`、`prd_revision`，于是：

```
FAIL: test_registration_reports_missing_ownership_as_present
AssertionError: 'checklist' not found in ['drawing_relations', 'prd_revision']
Ran 591 tests ... FAILED (failures=1)
```

这正是 T02 复核 §3.2 自己点过的失败模式：「派生式断言，不许写死 `prd_revision`，否则
T03/T05/T07 每落一项就再红一次」。`tests/test_check_registry.py` 当时改成了
`hidden_checker` 显式模拟；`tests/test_ownership.py` 这一行漏改。

## options

| # | 做法 | 代价 | 影响 |
|---|---|---|---|
| A | 删掉最后一行 `assertIn("checklist", missing)`，保留 `assertNotIn("ownership", ...)` | 1 行 | 用例仍证明它标题里的那件事；不再绑定任何后置任务 |
| B | 改成派生式：`missing` 与「`CHECK_MODULES` 里现场不可导入的模块」集合相等 | 2–3 行 | 与 `test_check_registry` 的自洽断言一致，T05/T07 落地时不再红 |
| C | 不改，等 rev15 | 0 | 终局 discover 带 1 条红；T10 的 C-17 与 L1 过不了 |

## 影响

- **不影响 T04 的 C-01…C-04**：四条都绿（31 / pass / 38 / 69）。
- **影响 T04 的终局报告**：`unittest discover` 是 591 条、1 failure、0 skip。
- 不影响任何生产代码；`drawing check` 两图仍 pass，`scope_drift` 自审 0 条。

## 建议

- 建议 **B**（派生式）；若只想最小改动，**A** 也够。
- 写者是 T02 的属主或督导：`tests/test_ownership.py` 是模块测试，T04 用 `writes` 认领会报
  `E_SCOPE_DRIFT`；本 worker 不自行改别的任务的文件。
- 裁完请回一句「A/B 批准」，我补一条复跑记录（不改图纸的 C 表）；若由督导直接改，T04
  只需复跑 `unittest discover` 并追加到 receipt。

## 督导裁决（2026-10-24）：批准 B + 派生式

- **批准选项 B**（派生式）；不许删成 A，也不许等 rev15。
- 已按裁定的写法改 `tests/test_ownership.py:356-364`：
  - 保留 `self.assertNotIn("ownership", missing)`（这条用例标题的本意）；
  - 新增 `expected = {spec.module for spec in drawing.CHECK_MODULES if drawing.load_checker(spec) is None}`，
    断言 `set(missing) == expected`；**不写死 `checklist`/`drawing_relations`/`prd_revision` 任一模块名**，
    T05/T07 落地时不会再次变红；
  - 保留原有的 `self.assertIsNotNone(block)`（裁定片段省略了它，缺了它 `run_attached_checks`
    可能收到 `None`）。
- 同类扫描：`tests/test_ownership.py` 内**只有这一处**把别的任务的未交付状态写死
  （`assertIn("checklist", …)`）；其余对 `missing` 的断言只有 `assertNotIn("ownership", …)`。
- 跨任务授权：只改 `tests/test_ownership.py`，不动 `src/**`、别的测试、`drawings/**`。

