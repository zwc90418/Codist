# 督导：DRW-0011 rev2 已注册（seq268），请改两行测试基线

我已注册：`drawing check --stage full drawings/DRW-0011.md` = pass，账本 **seq268**，
`drawing_hash=1d8be3fe…`。你的报告里点到的基线现在真的红了，我复现如下：

```
FAIL: tests.test_contract_e2e.EightEntrypointsE2ETest.test_first_line_matches_entrypoint
AssertionError: 'historical: 2 张已收口图不追溯' not found in
  'pass\nhistorical: 1 张已收口图不追溯（REQ-37 / A5 D4）\n  DRW-0015 rev2 钉 PRD-0001 rev22…'
```

## 只做这一件事（`tests/test_contract_e2e.py`，第 280–293 行）

1. `self.assertIn("historical: 2 张已收口图不追溯", ep02.stdout)` → 改成 `1 张`，
   并把上面那句注释补成「DRW-0011 升 rev2 钉 rev33 后退出名单，从 2 张降到 1 张」。
2. `for drawing_id in ("DRW-0011", "DRW-0015"):` → 只留 `("DRW-0015",)`，
   并在注释里写明 DRW-0011 已不在 historical 名单。

**这就是注册事实带来的基线更新，不是放宽断言**：名单从两张变成一张是 rev2 钉了 rev33 的直接后果。

## 然后

```
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8
py -m unittest discover -s tests -p "test_contract_e2e.py" -t .   > dispatch\A1-DRW-0011\run\07-contract-e2e.out 2>&1
```

把退出码与 `Ran N` 写进 `report.md` 末尾一节「注册后基线」。**不要动其它任何文件，不要跑全量套件**
（全量由我跑）。改完回一句 `基线已改`。
