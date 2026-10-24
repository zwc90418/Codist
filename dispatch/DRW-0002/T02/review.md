# T02 复核：属主派生与仓库级 OWNERS

> 复核对象：`dispatch/DRW-0002/T02`（合同 rev14，`953991a6…`，seq 60）；基线 `1a93ac3`（T01 复核提交之后）。
> 方式：不看自述先行，自己复跑门禁、自己跑越权审计、自己核对 `drawing.py` 的 hunk 与 `OWNERS.json` 的幂等。
> **结论：通过（accept）。** 附 1 条例外、1 条派工书的错、4 条观察。

## 1. 结论

- C-01…C-08 全 0；C-12/C-13 是我追加的两轮收尾（见 §3），终局 **523 tests OK、0 skip**；工作树干净、13 个本地提交、未 push。
- 属主判定（AC-78 rev11 口径）、`OWNERS.json` 的物化与幂等、`scope_drift` 拆到 272 行、`forced` 彻底删除，都按合同落地。
- 唯一的实质偏差是 `ownership.py` **779 行 > 图纸声明的 `ceilings.file_lines: 400`**，但那是合同自己把三项职责塞进一个模块造成的（见 §4.1），不是 worker 自裁。

## 2. 独立复跑

| # | 项 | 结果 |
|---|---|---|
| 1 | `prd check` / `sources check` / `milestones check` / `plan --check` | 0 / 0 / 0 / 0（23 warning 仍全是未来的 `E_AC_UNREACHABLE`） |
| 2 | `drawing check` DRW-0002 / DRW-0001 | pass / pass |
| 3 | `ledger verify --full` | 0 |
| 4 | `unittest discover` | **523 OK，skipped=0** |
| 5 | `git diff 1a93ac3 HEAD -- src/codist/drawing.py` | **恰好两行**：`from .ownership import write_owners` + `_commit()` 尾部 `write_owners(block, root=root)` |
| 6 | 越权审计（`1a93ac3` 的临时 worktree 里跑 `scope_drift check`） | **2 条，都是授权项**：`drawing.py:44`（派工书 §3.1）、`tests/test_check_registry.py:8`（C-12 裁决）；其余全部在授权范围内 |
| 7 | `OWNERS.json` | 33 条、无重复路径、`reason` 全填、属主全是已注册任务标签；连续两次 full check sha256 均 `A9C29CFC…` |
| 8 | 换图不覆写 | 跑 `drawing check drawings/DRW-0001.md` 后 `OWNERS.json` 字节不变（0001 无 `declarations.owners`，`write_owners` 直接返回 `None`） |
| 9 | `--require-checks` 现状 | 缺项 = `checklist / decision / drawing_relations / prd_revision`，**不含 ownership**（T01 复核 §5.3 的约束达成） |
| 10 | 坏图不会打 traceback | `owner-conflict.md` 在 list 阶段报两条 `E_OWNER_DUPLICATE`，不是异常栈 |

## 3. 未决 / 风险的处置

| # | 事项 | 处置 |
|---|---|---|
| 3.1 | `proposal-1`：T01 的 `test_check_registry.py` 有两条断言以「ownership 检查器缺席」为前提，T02 落地后必然红（522 条里 2 红） | **批准 A**，但要求**派生式断言**（不许写死 `prd_revision`），否则 T03/T05/T07 每落一项就再红一次 |
| 3.2 | C-12 之后两条门禁用例改成 `if not EXPECTED_MISSING: skipTest(...)` | **打回**：T07 之后六项齐全，这两条会自动跳过 —— 注册门禁唯一的负例从此不再执行，等于静默降级。→ C-13 改为 `hidden_checker` 显式模拟缺席，**删掉 skipTest**，并留一条不模拟的自洽断言（`ownership ∈ DELIVERED`、`ALL_CHECKERS - DELIVERED == EXPECTED_MISSING`） |
| 3.3 | `ownership.py` 779 行 > `ceilings.file_lines: 400` | **记 ratchet 例外**：owner=supervisor，到期=rev15 注册时，动作=拆成 `ownership.py`（六条规则 + 注册口检查）与 `owners_table.py`（OWNERS 读写/校验/物化），modules 表加一行（R15-6）。理由见 §4.1 |
| 3.4 | `drawing.py` 一处越权（我授权的例外） | 已按 §3.1 只改两行、已贴 hunk；rev15 把 `ownership#write_owners` 与 `drawing#main → ownership#write_owners` 的 wiring 边正式入册（R15-7） |

## 4. 我方发现

**4.1 `ownership.py` 超线是合同的锅，不是 worker 的。** 图纸的 modules 表给 `ownership` 写的是三件事：「属主派生、声明判定、仓库级 OWNERS 表」；`scope_drift.py` 又要从 539 行压到 ≤400，多出来的逻辑只能进 `ownership.py`。合同一边要求「新建模块」，一边声明 `file_lines: 400`，自相矛盾。处置见 3.3，**不返工**。

**4.2 我的派工书有一处错。** §5 交代自审基线写 `a6b5615`，但我在派工后提交了 `1a93ac3`（T01 复核），所以「期望 0 条」在那个基线下不可能成立；worker 自己发现并换用 `1a93ac3` 重跑，是对的。以后派工书写基线要写「派工时的 HEAD」，不要写常量。

**4.3 `drawing check` 不判声明合法性。** `illegal-writes.md`（T02 声明了有主路径的 `writes`）在 `--stage list` 下 `pass`；写权只在审 diff 时由 `scope_drift` 判，注册时只判属主声明（`E_OWNER_DUPLICATE` / `E_OWNER_UNKNOWN`）。这符合 AC-78 的分工，但**注册前的"八问"必须覆盖它**，否则「图纸带越权 writes 也能注册」会是缺口 → 列为 T04 的验收点。

**4.4 `write_owners` 的 `RuntimeError` 是死枝。** 属主冲突在注册口已被 `check_registration` 报成 `E_OWNER_DUPLICATE`（第 10 条实测），走不到 `_commit`；留作兜底可以，但别在测试里依赖它。

## 5. 对 T03 的约束（派工前生效）

1. 码名与 fix 以 `docs/DRAWING-CODES.md` 为准；`E_DECISION_*` 已在表里。
2. 收据必须含 `scope_drift` 自审，基线写**派工时的 HEAD**。
3. 不得改 `tests/test_check_registry.py`（它的负例现在是显式模拟，T03 落地 `checklist` 不会让它红）；不得改共享夹具。
4. 若你新增的 `checklist.check(block, findings)` 会让注册口多一条 finding，先确认那是合同要的（`E_CHECK_*`），别顺手改 `drawing.py`。

## 6. rev15 增补（并入 T01 复核的 R15-1…R15-5）

| 项 | 内容 |
|---|---|
| R15-6 | `ownership.py` 拆成 `ownership.py` + `owners_table.py`（各自 ≤400），modules 表加一行，两处都进 wiring |
| R15-7 | 补 `ownership#write_owners` 符号 + `drawing#main → ownership#write_owners` 边；`_commit` 的物化调用正式入册 |
| R15-8 | `tests/test_check_registry.py` 的属主从 `DRW-0002/T01` 改成 `DRW-0002/T10`（它是注册口收据，随检查器交付一路变化，归收口任务） |
| R15-9 | 派工书模板：自审基线写「派工时 HEAD」，不写常量（项目规则文件里加一句） |

## 7. 复现（一条命令）

```powershell
# 越权审计（基线必须是派工时的 HEAD）
git worktree add <tmp> 1a93ac3
git diff 1a93ac3 HEAD > <tmp>\t02.diff
cd <tmp>; {python} -m codist.scope_drift check --diff t02.diff --drawing drawings/DRW-0002.md --task T02 --root .
# 期望：2 条，且只可能是 drawing.py:44 与 tests/test_check_registry.py:8
```

## 8. 附记（2026-10-24，整体审查之后）

- codex 整体审查（`dispatch/DRW-0002/review-round2-codex.md`）从 T02 的产物里复现了 4 条：registry 缺失即误拒（F1）、旧图改已移交模块放行（F2）、`writes:["docs/"]` 吃掉别人的文件（F3）、`check_registration` 在没有 `owners` 声明的图上整段跳过。
- 连同督导补的 F6（`--root` 被 `ownership` 忽略）与 F5（跨版本不可变未接线），全部在 **T-R1** 修完并复核通过：`dispatch/DRW-0002/T-R1/review.md`。
- 后果：检查器签名统一成 `(block, findings, root)`；`ownership.py` 涨到 871 行，R15-6 的拆分必须在 rev15 之前做。