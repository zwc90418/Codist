# DRW-0002 / T03 收据：裁决留痕（五段记录）

合同：`drawings/DRW-0002.md` rev14（`drawing_hash 953991a6…`，账本 seq 60，钉 PRD-0001 rev11）。
基线：开工时 `git rev-parse HEAD` = `aa9729b`；督导随后提交派工记录 `65859bb`（只含
`dispatch/DRW-0002/T03/`），自审因此改用 `65859bb` 作基线（派工时 HEAD），见「自审」一节。
环境：`{python}` = `E:\python\python.exe`（3.12.9）；`PYTHONPATH=F:\codist\src`；`PYTHONIOENCODING=utf-8`。

| C | 命令 | 退出码 | 输出摘要 |
|---|---|---|---|
| C-01 | `{python} -m unittest tests.test_decision_record` | 0 | `Ran 22 tests in 0.043s` / `OK` |
| C-02 | `{python} -m codist.drawing check drawings/DRW-0002.md` | 0 | `pass`；本图 22 条记录逐条过 `decision#check`；账本事件 **60 → 60（+0）**，`DRW-0002` rev14 的 `drawing.validated` 仍为 1 条 |
| C-03 | `{python} -m codist.drawing check --stage list drawings/DRW-0002.md` | 0 | `pass`；`git status --porcelain` 前后逐字相同（无新增/改动）；同一命令对缺 `owner` 夹具只报 `E_DECISION_INCOMPLETE`、**不报** `E_CHECK_MISSING`，证明 `register_check` 只在 full 跑 |
| C-04 | `{python} -m unittest tests.test_declaration_model tests.test_decision_record` | 0 | `Ran 30 tests in 0.051s` / `OK`（8 + 22） |

## 五条硬约束的证据

1. **旧图不判红**：`{python} -m codist.drawing check drawings/DRW-0001.md` → `pass` / 0。该图
   `@1`、0 条决策记录，`decision.check` 对“没有缺口也没有记录”不报码（AC-79 的判据是缺字段/
   有缺口却没记录，不是“没有记录就红”）。
2. **本图仍 pass**：C-02；复跑账本事件 `60 → 60`（+0），`DRW-0002` rev14 的
   `drawing.validated` 仍是 1 条。
3. **list 不写盘、不跑注册门禁**：C-03；`register_check` 仍在 `drawing.py` 的 full 分支，
   本任务没有改 `drawing.py`，也没有把它挪进 `validate_machine`。
4. **码名**：只发 `E_DECISION_INCOMPLETE` / `E_DECISION_MISSING` / `E_DECISION_REOPENED`，
   全部来自 `docs/DRAWING-CODES.md` §8.12 与 `drawing_codes.py`，没有新造码。
5. **`scope_drift` 自审**：见「自审（scope_drift）」一节（0 条 finding）。

附带：`{python} -m codist.drawing check --require-checks drawings/DRW-0002.md` 现在的缺项是
`checklist / drawing_relations / prd_revision`，**`decision` 已不在缺项里**（退 2 是 T04/T05/T07
未交付的预期）。

## W-05 负例（合同接线）

```
$ {python} -m codist.drawing check tests/fixtures/declarations/decision-incomplete.md
E_DECISION_INCOMPLETE /tasks/0/declarations/decisions/0/owner: 缺 owner 段；五段不齐不能入库
  fix: 补全五段 gap / options / decision / owner / revisit；缺哪段补哪段
exit=2
```

夹具 `tests/fixtures/declarations/decision-incomplete.md` **只缺 `owner` 一段**（其余四段齐全，
且 `decision_refs` 指到它）；断言见 `tests/test_decision_record.py` 的
`DecisionDrawingReceiptTest.test_incomplete_fixture_is_rejected_by_the_registration_cli`。

## AC-79 收据 → 测试

| AC-79 的要求 | 断言 |
|---|---|
| 缺字段拒 | `test_every_section_is_required`（五段逐个缺）、`test_blank_section_is_rejected`、`test_owner_must_be_a_known_role` |
| 没有记录拒 | `test_reference_without_record_is_missing`、`test_proposed_gap_must_be_referenced` |
| 引用记录放行 | `test_reference_to_record_in_another_task_is_accepted`、`test_drawing_0002_has_22_complete_records` |
| 不重开同一缺口 | `test_same_gap_twice_is_reopened_in_one_block`、`test_same_gap_under_new_id_is_reopened_across_revisions` |
| `decision` 段不可改写 | `test_decision_section_cannot_be_rewritten` |
| 状态单向 | `test_status_only_moves_forward`、`test_can_transition_helper_matches_the_machine` |

## `E_DECISION_MISSING` 的口径（施工解读，留给复核）

合同原话是「注册时每个未覆盖缺口必须被 `decision_refs` 指到」。rev14 是冻结且已注册的一版，
22 条记录里 `DEC-17/18/21/22` 没有被任何任务的 `decision_refs` 指到（它们是 deferred 交接项），
所以机器判据不能写成“每条记录都必须被引用”，否则本图自己会红。`decision.check` 因此把
“未覆盖缺口”判成两种可机器确证的情形：

1. `decision_refs` 指到 `DEC-nn`，但本图没有这条记录（引用悬空 = 缺口没有记录）；
2. 记录 `status=proposed`（还没裁定的缺口），却没有任何 `decision_refs` 指到它。

“没有缺口、也没有记录”的图（DRW-0001）不报码：缺字段 / 有缺口却没记录才拒。

## 不可变的执行面

`decision.check(block, findings)` 是注册口签名（`drawing.py` 按 `CHECK_MODULES` 调用，本任务
不得改 `drawing.py`），只看当前机器块：同图内 id 复用、同一 gap 两次裁决、`decision` 段的
重复记录都在这里拒绝。跨版本的两条不可变判定（同一 id 的 `decision` 段被改写、状态回退）
落在同模块的纯函数 `check_supersession(previous, current, findings)`：调用方把已注册的上一版
机器块传进来即可，`DecisionImmutabilityTest` 逐条证明。当前注册链没有把上一版块传进来的
位置——这是合同的 `(block, findings)` 签名与写权限共同决定的边界，不是漏接线。

## 自审（scope_drift）

```
$base = git rev-parse 65859bb          # 派工时 HEAD（督导的派工提交）
git worktree add F:\codist-t03-base $base
git diff $base HEAD > F:\codist-t03-base\t03.diff
cd F:\codist-t03-base
{python} -m codist.scope_drift check --diff t03.diff --drawing drawings/DRW-0002.md --task T03 --root .

exit=0            # 0 条 finding
```

- 审计区间：`65859bb..fabd4e9`（C-01…C-04 四个提交），4 个新增文件、+872 行，全部落在
  `authority_of → decision#check`（`src/codist/decision.py`）、`created` 夹具与
  `tests/test_<模块>_*.py` 的授权范围内。
- 收据定稿前又以同一基线对最终 `HEAD`（`ff21b6e`）复跑，同样 `exit=0` / 0 条；此后唯一
  改动是本收据的文字。
- 开工时 `git rev-parse HEAD` 是 `aa9729b`；督导在我记录基线后提交了 `65859bb`（只含
  `dispatch/DRW-0002/T03/` 的派工记录）。自审改用 `65859bb`，这样 diff 只含本任务改动，
  不把督导的派工文件算进来——与 T02 复核 §4.2 的教训一致（基线写“派工时 HEAD”，不写常量）。
- 审计后只追加本节文字（`dispatch/DRW-0002/T03/receipt.md`），不改代码。

## 终局自检

```
$ {python} -m unittest discover -s tests -t .
Ran 545 tests in 12.462s
OK
```

`523 → 545`（+22），0 failures / 0 skip。
