# T05 阻断项 1：`tests/test_check_registry.py::make_root` 缺 `docs/`

> 状态：**等裁**。T05 按派工 §5.4「若它红了，报告，不要改它」与 §11（既有测试红掉而修法要越过写权 → 出 proposal 并停）上报，未自行修改该文件。
> 影响面：全量 `python -m unittest discover -s tests -t .` = 636 tests，**2 failures**，均在本文件；T05 的 C-01…C-08 与其余 634 条全绿。

## 1. gap（缺口）

派工 §4.4 钉死：`docs/plan.milestones.json` 读不到、坏 JSON、`milestones` 不是数组 → `E_MILESTONE_UNKNOWN`，**不许静默跳过**。T05 的 `check_milestone(block, findings, root)` 按此实现，并由 `drawing.CHECK_MODULES` 接进 `drawing check`。

`tests/test_check_registry.py::make_root()` 为临时项目根只复制了

```python
for name in ("prd", "ledger"):
```

，没有复制 `docs/`。于是临时根里的 `drawing.check_file(..., root=root)` 一旦调用真实的 `prd_revision#check_milestone`，就必然读不到 `docs/plan.milestones.json`，按合同报 `E_MILESTONE_UNKNOWN`。这不是实现缺陷：同一份临时根在「没有 plan」这一点上确实不成立「已确认划分可读」。

失败的两条：

| 用例 | 断言 | 实际 |
|---|---|---|
| `test_event_only_is_accepted` | `drawing.check_file(...) == []` | `[E_MILESTONE_UNKNOWN /milestone: 读不到已确认的里程碑划分（读不到 docs/plan.milestones.json：…No such file or directory…）；不得静默跳过]` |
| `test_hash_conflict_is_a_registry_mismatch` | findings 恰为 `["E_REGISTRY_MISMATCH"]` | `["E_MILESTONE_UNKNOWN"]`（`E_REGISTRY_MISMATCH` 被前一条 finding 顶掉） |

复现：

```powershell
{python} -m unittest tests.test_check_registry
# FAIL: test_event_only_is_accepted
# FAIL: test_hash_conflict_is_a_registry_mismatch
# Ran 7 tests, FAILED (failures=2)
```

派工 §5.4 原先的判断「缺项断言从 2 变 1，它应当自己变绿」**是对的**：`test_checker_derivation_is_self_consistent` 与另外 5 条都保持绿，`--require-checks` 实测缺项只剩 `drawing_relations`。红的是同文件里另外两条**真实跑检查器链**的用例，根因是夹具根缺 `docs/`。

## 2. options（选项）

| # | 做法 | 代价 | 评价 |
|---|---|---|---|
| A | 把 `make_root` 的复制列表改成 `("prd", "ledger", "docs")` | 改 1 行，属 T01 的文件 | **推荐**。已实测：隔离副本里改这一行后 `tests.test_check_registry` **7/7 OK**。`docs/plan.milestones.json` 本来就是项目根的必备输入；`test_registration_idempotent` 也用 `make_root`，但它把 `prd_revision` 打桩，行为不变 |
| B | 授权 T05 自己改这一行 | 越权：该文件属 T01，且 `scope_drift` 会报 `E_SCOPE_DRIFT`，还需一条 `modified` 移交声明 | 可行但要额外的手续与裁决，不如 A 干净 |
| C | 改合同：已注册版本的重复校验跳过里程碑门 | 与 §4.4「不许静默跳过」冲突；会漏掉 plan 损坏；要 rev15 | 不推荐：这是第二个收窄，且掩盖真问题 |
| D | 让这两条测试继续红到 rev15 | 全量回归不绿，T10 的 C-17 过不去 | 不可接受 |

## 3. 影响（impact）

- 全量：**636 tests / 634 OK / 2 failures / 0 skip**；2 条失败都在 `tests/test_check_registry.py`。
- T05 自身：C-01…C-08 全绿；`scan --root .` 退 0；两图 `drawing check` 与 `--stage list` 均 pass。
- 未改该文件：`git status` 干净，`git diff 009c6db HEAD -- tests/test_check_registry.py` 为空。

## 4. 建议（recommendation）

按 A 修：由 T01 的属主（或督导在 rev15 批次里）把 `make_root` 的复制列表补上 `"docs"`，并在 `test_check_registry` 里留一句注释说明「图纸校验需要 plan 输入」。修完复跑：

```powershell
{python} -m unittest tests.test_check_registry
{python} -m unittest discover -s tests -t .
```

期望 7/7 OK 与 636/0。
