# DRW-0018 / T01 自评审任务（r3，r2 整改后复审）

你是只读评审者。r2 判“不可收”，唯一 P2 已按“显式名字面合同”整改，请复核并找新问题。
**不要运行测试套件**（会跑 5 分钟且写临时根；只读沙箱里也跑不了）。只读文件与 diff，
按 P0/P1/P2/P3 给 `file:line`，最后给 `可收 / 不可收`。

## 1 r2 结论与整改

r2（`dispatch/DRW-0018/T01/codex-r2.md`）唯一 P2 原文：

> decision 中提到的未选技术也被当成已登记，提前放行可绕过双实现拒绝。静态反例：
> `decision="采用 portalocker，不采用 flock"`，同一能力 `chosen="portalocker"`、
> `options=["portalocker","flock"]`，声明 `tech=["flock"]`。`_latin_tokens(decision)`
> 仍把 `flock` 加入 `selected_tokens`，随后第 1307 行直接放行，不再进入 `dual_rows`。
> 这里明确记录的是“不采用”，不满足 REQ-124 的已选子集要求。建议明确并校验 ARCH
> 已选名称的提取合同，不能把 decision 中任意拉丁词都视为已选；增加上述拒绝反例，
> 同时保留本轮两个放行用例。

整改：删除“整句拉丁分词”，新增显式、可复核的**名字面合同**
`src/codist/drawing_checks.py` 的 `_arch_names`：

```python
def _arch_names(text: str) -> set[str]:
    """ARCH 决定 / 已选 / 选项里的**名字面**（显式、可复核的提取合同）。

    只认字符串开头的名字，以及用 ``+`` / ``/`` / ``,`` / ``、`` 显式连接的
    后继名字：``Python 3.12（只用标准库）`` → ``python``；``argparse + json``
    → ``argparse`` / ``json``；``portalocker，不采用 flock`` → 只有
    ``portalocker``。说明性散文（否定、理由、括号里的排除项）不进入已选面，
    不做整句分词。
    """
```

- 已选面 = `technology[].decision` / `build_buy[].chosen` / `options` 的
  **整名字符串**（忽略大小写）∪ `_arch_names(...)` 给出的名字。
- `_arch_names` 只取“开头名字 + 紧跟 `+`/`/`/`,`/`、` 的后继名字”；遇到中文、
  括号、空白、其它标点即停。`不采用`、`不引入`、括号里的排除项、说明性尾巴
  （如 `rebuild 只重建投影`）都不进入已选面。
- 双实现判定：已登记值先放行（r1 修）；未登记值若命中“已有 chosen 的行的未选项”
  → “同一能力出现两种实现”，否则 → 未登记。r2 的拒绝反例仍走双实现路径。

`tests/test_m5c_rules.py` 新增/调整的断言：

1. c2：`decision="Python 3.12（不引入 requests）"`、声明 `requests` → 仍拒绝
   （说明性/否定散文不产生已登记）。
2. c2：`decision="sidecar 快照；rebuild 只重建投影"`、声明 `rebuild` → 仍拒绝
   （说明性尾巴里的普通拉丁词不是名字）。
3. c3：`decision="argparse + json + pathlib + unittest（全部标准库）"`、声明
   `json` → 放行（`+` 显式列表里的名字都算已选）。
4. c4：`decision="portalocker + flock（不同平台各用一种，决定记录）"`、声明
   `flock` → 放行（已明确登记两种实现）。
5. c4：r2 的反例两种写法（`"采用 portalocker，不采用 flock"` 与
   `"portalocker，不采用 flock"`）→ 都拒绝，消息含“两种实现”。
6. 保留 r1 的两个用例：`chosen="pytest 7"` / `options=["pytest 7","pytest 8"]`
   声明 `pytest` → 放行；未登记 `flock` → 双实现拒。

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
  schema 的 `tech` 也按 `@7` 字段处理（r1 已认定合理）。

## 3 改动清单（相对 HEAD `4e467b5`）

与 r2 相比，本轮只改了 `src/codist/drawing_checks.py` 的名字提取/已选面与
`tests/test_m5c_rules.py` 的 c2/c3/c4 断言；`drawing_schema.py` 与
`test_m5b_checks.py` 自 r1 后未再改。

```text
 src/codist/drawing_checks.py | ... 
 src/codist/drawing_schema.py |  42 ++++-
 tests/test_m5b_checks.py     | 148 ++++++---------
 另加未跟踪 tests/test_m5c_rules.py
```

## 4 证据（r3 复跑，原始输出 `dispatch/DRW-0018/T01/evidence-r3.txt`）

```text
$ py -m unittest tests.test_m5c_rules.TechSubset.test_c1        EXIT=0  Ran 1 test ... OK
$ py -m unittest tests.test_m5c_rules.TechSubset.test_c2        EXIT=0  Ran 1 test ... OK
$ py -m unittest tests.test_m5c_rules.TechSubset.test_c3        EXIT=0  Ran 1 test ... OK
$ py -m unittest tests.test_m5c_rules.TechSubset.test_c4        EXIT=0  Ran 1 test ... OK
$ py -m codist.drawing check drawings/DRW-0018.md --stage list  EXIT=0  pass
$ py -m unittest tests.test_m5b_checks                          EXIT=0  Ran 52 tests ... OK
$ py -m unittest tests.test_m5c_rules.TechSubset                EXIT=0  Ran 5 tests ... OK
```

全量（后台，`dispatch/DRW-0018/T01/full-suite4.log`）：

```text
Ran 2481 tests in 340.324s
FAILED (failures=1)
FAIL: tests.test_review_record.ReviewRecordShapeTest.test_real_root_with_real_record_has_zero_findings
AssertionError: 1 != 0
```

该失败为既有失败（`evaluate.run_chain` 的 `drawing.scope_refs`：真实
`DRW-0018.scope.req_refs` 在测试钉住的 PRD rev17 里不存在），HEAD `4e467b5`
干净 worktree 单跑同样失败；除它之外全过。

## 5 请重点复核

- r2 的反例（两种 `不采用 flock` 写法）现在是否真的落进双实现拒绝，而没有被
  “decision 名字面”洗白。
- 名字面合同是否仍有“任意拉丁词当已选”的路径：说明性尾巴、否定句、括号内排除项、
  多名字列表各给一个判断；`argparse + json + ...` 是否按预期取到四个名字。
- 已登记值先放行的顺序是否仍符合 REQ-124/AC-149（r1 的误拒已修，拒绝路径仍在）。
- 新增断言是否有效、非空断言、非整句文案断言；`test_m5b_checks.py` 是否仍只动
  `TechSubset` 类及其 helper/注释/docstring。
- 是否引入新的 P0/P1/P2（例如多名字语法的边界、空字符串、大小写、dotted 名字）。
- 收据：`dispatch/DRW-0018/T01/receipt.md`（r1/r2 行已记，r3 行待本轮后填）。

## 6 输出格式

逐条列 `[P0|P1|P2|P3] file:line — 问题 — 建议`；P0/P1/P2 必须修，P3 可留但会写进收据。
最后一行给 `结论：可收` 或 `结论：不可收`，并说明理由。
