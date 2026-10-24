# T05 阻断项裁决（R1 修轮）

> 督导裁决，2026-10-24 21:15 +08。基线：T05 已提交 `6de013a`、`132ea84`、`d745336`；全量 **636 tests / 634 OK / 2 FAIL / 0 skip**。
> 两条阻断项**我都独立复现过**，裁决都是「批准修，按最小改法」。

## 结论

| # | 阻断项 | 我的复现 | 裁决 |
|---|---|---|---|
| 1 | `tests/test_check_registry.py::make_root` 只复制 `prd/`、`ledger/`，新检查器读不到 `docs/plan.milestones.json` → 2 条既有测试红 | `unittest tests.test_check_registry` → 7 条里 2 条 FAIL，报 `E_MILESTONE_UNKNOWN` / 顶掉 `E_REGISTRY_MISMATCH` | **批准 A**：`make_root` 的复制列表加 `"docs"`，一处改动 |
| 2 | `scope_drift` 自审配方退 3：`ownership._check_created_global` 把带尾斜杠的 `created` 目录条目交给只收文件的 `owner_of` | 在 `009c6db` 的 worktree 里用空 diff 复现：`scope_drift: 参数/输入错误：该声明不接受目录条目` / exit 3 | **批准 A**：`_check_created_global` 里把目录条目规范化后再查属主 + 1 条回归 |

两条都不是 T05 的越界，是「新检查器接进既有夹具/工具」时暴露的两处组合缺陷。**批它们，是为了让全量回归和自审配方都回到可复核状态**，不是放宽判定。

## 授权（跨任务写权，仅本轮）

这两处文件不属于 T05，按既有惯例（T02 的 C-12/C-13、T04 的 C-05）由督导**显式授权**，只许下面列出的改动：

1. `tests/test_check_registry.py`（T01 的文件）
   - `make_root` 里 `for name in ("prd", "ledger"):` → `("prd", "ledger", "docs"):`
   - 允许加**一句**注释说明「图纸校验需要 plan 输入」。
   - 除此之外不许动该文件；那两条断言（`E_REGISTRY_MISMATCH` 的精确集）保持原样。
2. `src/codist/ownership.py`（T02 的模块）
   - `_check_created_global` 开头、`if not blocks or label is None: return` 之后，加一行目录规范化：
     `path = path.rstrip("/")`，配一句注释说明「目录条目按路径名查属主；逐文件判定仍由 `judge_file` 的 `matches` 兜住」。
   - **不改** `owner_of` / `relative_path` / `matches` 的签名与语义；不动其它函数。
3. 回归测试放 `tests/test_ownership.py`（T02 的测试，授权同轮追加）：
   - 正例：`declaration_issues(block, task, blocks=[本图块])` 遇到 `created: ["tests/fixtures/x/"]` 目录条目**不抛异常、不报** `E_SCOPE_DECL_INVALID`；
   - 负例：同一声明机制对**具体文件**仍按全局属主判（拿一条别的任务的模块路径，期望 `E_SCOPE_DECL_INVALID`）；
   - 一条断言就够，别扩成新的测试族。

## 修完必须复跑（全写进收据）

```powershell
{python} -m unittest tests.test_check_registry          # 7/7 OK
{python} -m unittest tests.test_ownership               # 含新增回归
{python} -m unittest discover -s tests -t .             # 0 FAIL / 0 skip
{python} -m codist.prd_revision scan --root .           # 0
{python} -m codist.drawing check drawings/DRW-0001.md   # 0
{python} -m codist.drawing check drawings/DRW-0002.md   # 0
```

**自审配方按字面跑**（不再用「目录展开」的等价审计）；在 `6de013a` 之前那个派工基线（`c893e2e`）的临时 worktree 里跑，期望 **0 条**：

```powershell
git worktree add F:\codist-t05-r1-base c893e2e
git diff c893e2e HEAD > F:\codist-t05-r1-base\t05.diff
cd F:\codist-t05-r1-base
{python} -m codist.scope_drift check --diff t05.diff --drawing drawings/DRW-0002.md --task T05 --root .
git worktree remove F:\codist-t05-r1-base --force
```

注意：**不要**拿 `c893e2e..HEAD` 判我自己并发提交的 `009c6db`（那 3 条 `E_OWNER_UNKNOWN`/`E_SCOPE_DRIFT` 是我的文档提交，不是你的）；如果按上面的基线跑仍出现只来自 `009c6db` 的条目，在收据点名并把它们与 T05 的条目分开列。

## 记账

- 收据追加 §11「R1 修轮」：两条阻断项、改法、修前/修后条数、`scope_drift` 字面结果、跨任务授权声明（点名督导裁决 `ruling-r1.md`）。
- 提交信息带 `T05-R1`。
- 新增债务由督导入册：`dispatch/**` 里被**修改**的文件没有属主派生（`E_OWNER_UNKNOWN`）→ rev15 的 OWNERS/排除规则（R15-12）；`tests/test_check_registry.py` 的属主在 rev15 迁到 T10（inventory #25）。

## 仍然不许做

- 不许动 `drawings/**`、`prd/**`、`docs/plan.milestones.json`、`ledger/**`、码表、`drawing.py`。
- 不许为了让回归变绿而放宽 `check_milestone`（比如「plan 缺失时跳过」）；红的是夹具缺输入，不是判定太严。
- 不许顺手做 T06/T07 的事。
