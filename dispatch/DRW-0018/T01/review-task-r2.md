# DRW-0018 / T01 自评审任务（r2，整改后复审）

你是只读评审者。这是 r1 之后的复审：r1 判“不可收”，唯一 P2 已修，请复核修复是否成立、
有没有引入新问题。**不要运行测试套件**（会跑 5 分钟且写临时根；只读沙箱里也跑不了）。
只读文件与 diff，按 P0/P1/P2/P3 给 `file:line`，最后给 `可收 / 不可收`。

## 1 r1 结论与整改

r1（`dispatch/DRW-0018/T01/codex-r1.md`）唯一 P2 原文：

> 双实现判定优先于已选集合，误拒已登记技术。`dual_rows` 非空便直接拒绝，没有排除
> 已经命中 `selected_strings/selected_tokens` 的声明。例如 chosen="Python 3.12"、
> options=["Python 3.12","Python 3.13"]，声明 tech=["Python"] 同时命中 chosen 和
> 未选项的 token，最终被报“两种实现”。这违反 REQ-124 的子集判据及 AC-149 的
> 已登记放行要求。建议先判已选集合；仅对未登记声明区分“双实现”和“未登记”消息，
> 并保留拒绝路径；c4 应补充同时命中 selected/dual，以及双实现已明确登记后放行的用例。

整改（`src/codist/drawing_checks.py:1301`–`1331`）：

```python
    selected_strings, selected_tokens, rows = _tech_selected_sets(arch)
    for path, value in declarations:
        norm = value.lower()
        # 已登记的值先放行：同一个库可能同时出现在某行的 chosen 与另一行的
        # options 里（散文 token 还会重叠），不能因为“某行的未选项也含这个词”
        # 把已登记的技术误判成双实现。
        if norm in selected_strings or norm in selected_tokens:
            continue
        dual_rows = {
            index
            for index, chosen, _chosen_tokens, options in rows
            if chosen
            and any(
                norm == option or norm in option_tokens
                for option, option_tokens in options
            )
        }
        if dual_rows:
            add(findings, "E_TECH_SUBSET", path,
                f"{value}：同一能力出现两种实现（已选方案与未选方案并存）")
        else:
            add(findings, "E_TECH_SUBSET", path,
                f"{value} 没有命中 ARCH technology[].decision 或 build_buy[].chosen")
```

`tests/test_m5c_rules.py` 的 `test_c4` 新增两例（保留原有“flock 双实现拒”“portalocker
已选放行”“Python decision 放行”）：

1. `chosen="pytest 7"`、`options=["pytest 7","pytest 8"]`、声明 `pytest` →
   期望放行（已登记值不得因未选项共享 token 被误拒）。
2. `technology[].decision = "portalocker 与 flock 分别用于不同平台"`、同一行
   chosen=portalocker、声明 `flock` → 期望放行（该能力已明确登记两种实现）。
3. 原双实现反例仍保留：`chosen=portalocker`、`options=[portalocker,flock]`、
   声明 `flock`（未登记）→ 仍报 `E_TECH_SUBSET`，消息含“两种实现”。

## 2 合同与判据（不变）

- REQ-124：`tech` 集合必须是已注册 ARCH `technology[].decision` 或
  `build_buy[].chosen` 的子集；不得从 `do`/`expect`/`criterion` 等文本抽词；
  未声明 `tech` 不判；拒绝码 `E_TECH_SUBSET`。
- AC-149：c1 散文词 + 空 `tech` 放行；c2 未登记第三方库拒；c3 已登记库放行；
  c4 同一能力双实现拒、已登记放行并留决定记录。
- 图纸 T01：C-01…C-04 = `tests.test_m5c_rules.TechSubset.test_c1`…`test_c4`；
  C-05 = `py -m codist.drawing check drawings/DRW-0018.md --stage list`；
  D-01/D-02/D-08/D-09 与 `must_not`（不得文本抽词）不变。
- `check_tech_subset` 仍只对 `@7` 生效（`_needs_v7`），`@6` 已注册图不回溯；
  schema 的 `tech` 也按 `@7` 字段处理（r1 认定合理）。

## 3 改动清单（相对 HEAD `4e467b5`）

```text
 src/codist/drawing_checks.py | 424 ++++++++++---------------------------------
 src/codist/drawing_schema.py |  42 ++++-
 tests/test_m5b_checks.py     | 148 ++++++---------
 3 files changed, ...
```

另加未跟踪 `tests/test_m5c_rules.py`。与 r1 相比，本轮只改了
`src/codist/drawing_checks.py` 的判定顺序与 `tests/test_m5c_rules.py::test_c4`；
`drawing_schema.py` 与 `test_m5b_checks.py` 未再改。

## 4 证据（r2 复跑，原始输出 `dispatch/DRW-0018/T01/evidence-r2.txt`）

```text
$ py -m unittest tests.test_m5c_rules.TechSubset.test_c1        EXIT=0  Ran 1 test ... OK
$ py -m unittest tests.test_m5c_rules.TechSubset.test_c2        EXIT=0  Ran 1 test ... OK
$ py -m unittest tests.test_m5c_rules.TechSubset.test_c3        EXIT=0  Ran 1 test ... OK
$ py -m unittest tests.test_m5c_rules.TechSubset.test_c4        EXIT=0  Ran 1 test ... OK
$ py -m codist.drawing check drawings/DRW-0018.md --stage list  EXIT=0  pass
$ py -m unittest tests.test_m5b_checks                          EXIT=0  Ran 52 tests ... OK
$ py -m unittest tests.test_m5c_rules.TechSubset                EXIT=0  Ran 5 tests ... OK
```

全量（后台，`dispatch/DRW-0018/T01/full-suite3.log`）：

```text
Ran 2481 tests in 338.194s
FAILED (failures=1)
FAIL: tests.test_review_record.ReviewRecordShapeTest.test_real_root_with_real_record_has_zero_findings
AssertionError: 1 != 0
```

该失败与 T01 无关：失败点是 `evaluate.run_chain` 的 `drawing.scope_refs`，真实
`DRW-0018.scope.req_refs`（REQ-124/125/126）在测试钉住的 PRD rev17 里不存在。
在 HEAD `4e467b5` 的干净 `git worktree` 上单跑同一条测试同样失败；除它之外 2480 条全过。

## 5 请重点复核

- 修复后的优先级是否符合 REQ-124/AC-149：已登记值放行，未登记值才区分“双实现”与
  “未登记”；`dual_rows` 的 rejection path 没有被绕过（c4 原反例仍红）。
- 新增两个 c4 断言是否真的覆盖 r1 指出的两种误拒场景，而不是同义反复；
  `pytest` 用例是否确实同时命中 chosen 与未选项的 token（`_latin_tokens` 对
  `"pytest 7"` / `"pytest 8"` 都给出 `{"pytest"}`）。
- 是否引入了新的 P0/P1/P2（例如：已登记值先 `continue` 后，是否还有本该拒的路径被放行；
  `technology[].decision` 的散文 token 是否过宽）。
- 仍请确认：文本抽词已全部删除、`tech` 只从声明面读取、path 指向声明处、
  `tests/test_m5b_checks.py` 只动了 `TechSubset` 类及其 helper/注释/docstring、
  没有空断言/`skipTest`/吞异常/整句文案断言。
- 收据：`dispatch/DRW-0018/T01/receipt.md`（r1 行已记，r2 行待本轮后填）。

## 6 输出格式

逐条列 `[P0|P1|P2|P3] file:line — 问题 — 建议`；P0/P1/P2 必须修，P3 可留但会写进收据。
最后一行给 `结论：可收` 或 `结论：不可收`，并说明理由。
