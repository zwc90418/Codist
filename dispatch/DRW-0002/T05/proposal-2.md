# T05 阻断项 2：`created` 目录条目让 `scope_drift` 退 3（`ownership.owner_of` 拒绝尾斜杠）

> 状态：**等裁**（工具缺陷，`src/codist/ownership.py` 属 T02，T05 无写权）。
> 影响面：派工 §7 的 `scope_drift` 自审配方**按字面跑不起来**；与 T05 的 diff 无关（空 diff 同样复现）。

## 1. gap（缺口）

T05 的 `created` 第一次使用**目录条目**（`tests/fixtures/prd-revision/{stale,early,unknown,close-bootstrap}/`，以 `/` 结尾，合同规则⑤允许且 §7 要求）。`scope_drift check` 的声明面判定链：

```
scope_drift.check
  → ownership.declaration_issues(block, task, blocks=<已注册图>)
    → `_check_created_global(path, …)`
      → ownership.owner_of(drawing_id, path, blocks=…)
        → relative_path(path)            # 未传 allow_dir=True
        → ValueError("该声明不接受目录条目（目录条目以 / 结尾）")
  → scope_drift.main 捕获 ValueError → "参数/输入错误" → 退 3
```

`check_path()` 已经用 `relative_path(..., allow_dir=True)` 放行了目录，但 `_check_created_global` 又把**带尾斜杠的原串**交给只接受文件的 `owner_of`，于是自相矛盾。

复现（在派工 §7 的临时 worktree 里，`--drawing drawings/DRW-0002.md`，**不传任何 diff 内容**）：

```powershell
Set-Content empty.diff -Value '' -NoNewline
{python} -m codist.scope_drift check --diff empty.diff --drawing drawings/DRW-0002.md --task T05 --root .
# scope_drift: 参数/输入错误：该声明不接受目录条目（目录条目以 / 结尾）
# exit 3
```

同一命令换成真实 diff（`git diff <开工 HEAD>..HEAD`）结果相同。因此这是 rev14 的 T05 声明与 T02 实现的组合缺陷，**在 T05 动任何代码之前就存在**。

## 2. options（选项）

| # | 做法 | 评价 |
|---|---|---|
| A | `_check_created_global` 里给 `owner_of` 传目录安全的路径（`path.rstrip("/")`），或 `owner_of` 内部改 `relative_path(path, allow_dir=True)` | **推荐**。目录条目会命中声明它的任务（规则⑥自匹配），`global_label == label` → 放行；逐文件判定仍由 `judge_file` 的 `matches(entry, path)` 兜住 |
| B | `_check_created_global` 对 `path.endswith("/")` 直接返回（目录不做全局属主判定） | 也能解除崩溃，但把「目录覆盖了别人文件」的检查丢掉；逐文件判定其实已覆盖，可作为次选 |
| C | 让 T05 的四个 `created` 改写成 17 个文件条目 | 要改 `drawings/**`（T05 禁写）；且与「目录条目覆盖子树」的合同写法相悖 |

建议 A，并在 `tests/test_ownership.py` / `tests/test_scope_drift_owners.py` 补一条回归：带目录 `created` 的图纸跑 `declaration_issues(..., blocks=...)` 不抛异常、也不误报 `E_SCOPE_DECL_INVALID`。

## 3. 影响（impact）

- 派工 §7 的字面配方退 3，拿不到「0 条」的结论；这是工具缺陷，不是 T05 越界。
- T05 用**等价审计**绕过：把四个目录条目按规则⑤展开成它们覆盖的 17 个文件（其余声明不变），在临时 worktree 里跑：
  - `009c6db..HEAD`（T05 的提交，22 个文件）→ **0 条**；
  - `c893e2e..HEAD`（含督导施工期间并发提交的 `009c6db`）→ **3 条**，全部来自 `009c6db` 的 3 个文件，**没有一条来自 T05**：
    - `dispatch/DRW-0002/T05/dispatch.md:8`（`E_OWNER_UNKNOWN`，督导回填会话 id）
    - `dispatch/M1-CLOSE/issue-inventory.md:1`（`E_OWNER_UNKNOWN`）
    - `docs/HANDOFF-SUPERVISOR.md:84`（`E_SCOPE_DRIFT`，全局属主 DRW-0002/T06）
- 详情见 `dispatch/DRW-0002/T05/receipt.md` §5。

## 4. 建议（recommendation）

由 T02 属主（或 rev15 批次）按 A 修 `ownership.py`（1–2 行 + 1 条回归测试），然后按派工 §7 的原样配方复跑；预期 T05 的 22 个文件 0 条。T05 不改 `ownership.py`。
