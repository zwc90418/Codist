# DRW-0018 / T01 自评审任务（r4，r3 整改后复审）

你是只读评审者。r3 判“不可收”，唯一 P2 是 `+` 的词法优先级；本轮已修，请复核并找新问题。
**不要运行测试套件**（会跑 5 分钟且写临时根；只读沙箱里也跑不了）。只读文件与 diff，
按 P0/P1/P2/P3 给 `file:line`，最后给 `可收 / 不可收`。

## 1 r3 结论与整改

r3（`dispatch/DRW-0018/T01/codex-r3.md`）唯一 P2 原文：

> 名字正则吞掉 `+` 分隔符，导致显式登记的技术被误拒。`_HEAD_NAME` 的字符集包含 `+`
> 且采用贪婪匹配：`decision="argparse+json"` 只产生 `{"argparse+json"}`，声明
> `tech=["json"]` 会收到 `E_TECH_SUBSET`；`"argparse+ json"` 同样漏掉 `json`。
> 更直接的反例是将 c4 决定改成 `"portalocker+flock（不同平台各用一种，决定记录）"`：
> 虽然明确登记了两种实现，`flock` 仍会落入“双实现”拒绝。合同没有要求 `+` 前必须有空格。
> 建议明确名字与分隔符的词法优先级，补无空格、单侧空格及四个名字逐项放行的断言，
> 并明确 `C++` 等含加号名字的处理。

整改（`src/codist/drawing_checks.py:1170`–`1200`）：

```python
_HEAD_NAME = re.compile(r"[A-Za-z][A-Za-z0-9_.-]*(?:\+\+)?")
_HEAD_SEPARATOR = re.compile(r"\s*[+/、,，]\s*")
```

词法合同（写进 `_arch_names` docstring）：

- 名字 = 字母开头的拉丁标识符，可含数字、`_`、`.`、`-`；
- **`+` 默认是分隔符**（有无空格都一样：`argparse+json` / `argparse+ json` /
  `argparse +json` 都给两个名字）；
- **只有 `++` 结尾属于名字**，用来保留 `C++` / `g++` / `clang++` 这类名字；
- `/`、`,`、`、` 同 `+` 一样是显式分隔符；
- 遇到中文、括号、空白即停；否定/说明性散文不进入已选面。

`tests/test_m5c_rules.py` 本轮新增/调整：

1. c3：三种 `+` 写法（无空格、单侧空格）下 `json` 都放行；
   `decision="C++ + Python（工具链）"` 下声明 `C++` 放行（`++` 结尾保留为名字）。
2. c4：显式登记两种实现的决定同时用 `"portalocker + flock（…）"` 与
   `"portalocker+flock（…）"` 两种写法，声明 `flock` 都放行。
3. 保留 r2/r3 的其它断言：否定性决定 `不采用 flock` 仍拒；说明尾巴 `rebuild` 仍拒；
   显式列表 `argparse + json + ...` 四名字；`chosen="pytest 7"` 与未选项
   `"pytest 8"` 共享名字时仍放行；未登记 `flock` 仍走双实现拒绝。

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
- 已登记值先放行（r1 修），未登记值才区分“双实现”与“未登记”。

## 3 改动清单（相对 HEAD `4e467b5`）

与 r3 相比，本轮只改了 `src/codist/drawing_checks.py` 的名字正则/docstring 与
`tests/test_m5c_rules.py` 的 c3/c4 断言；`drawing_schema.py` 与
`test_m5b_checks.py` 自 r1 后未再改。另有未跟踪 `tests/test_m5c_rules.py`。

## 4 证据（r4 复跑，原始输出 `dispatch/DRW-0018/T01/evidence-r4.txt`）

```text
$ py -m unittest tests.test_m5c_rules.TechSubset.test_c1        EXIT=0  Ran 1 test ... OK
$ py -m unittest tests.test_m5c_rules.TechSubset.test_c2        EXIT=0  Ran 1 test ... OK
$ py -m unittest tests.test_m5c_rules.TechSubset.test_c3        EXIT=0  Ran 1 test ... OK
$ py -m unittest tests.test_m5c_rules.TechSubset.test_c4        EXIT=0  Ran 1 test ... OK
$ py -m codist.drawing check drawings/DRW-0018.md --stage list  EXIT=0  pass
$ py -m unittest tests.test_m5b_checks                          EXIT=0  Ran 52 tests ... OK
$ py -m unittest tests.test_m5c_rules.TechSubset                EXIT=0  Ran 5 tests ... OK
```

全量（后台，`dispatch/DRW-0018/T01/full-suite5.log`）：

```text
Ran 2481 tests in 353.901s
FAILED (failures=1)
FAIL: tests.test_review_record.ReviewRecordShapeTest.test_real_root_with_real_record_has_zero_findings
AssertionError: 1 != 0
```

该失败为既有失败（`evaluate.run_chain` 的 `drawing.scope_refs`：真实
`DRW-0018.scope.req_refs` 在测试钉住的 PRD rev17 里不存在），HEAD `4e467b5`
干净 worktree 单跑同样失败；除它之外全过。

## 5 请重点复核

- `_HEAD_NAME` / `_HEAD_SEPARATOR` 的词法是否闭合：`argparse+json`、
  `argparse+ json`、`argparse +json`、`C++ + Python`、`g++/clang++`、
  `pytest-asyncio`、dotted 名字各给判断；是否还有名字吞分隔符或分隔符吞名字的路径。
- 已选面是否仍不包含：否定项（`不采用 flock`）、说明尾巴（`rebuild`）、
  括号内排除项（`不引入 requests`）；正向显式列表是否完整取到每个名字。
- 已登记值先放行 + 未登记值双实现拒绝的顺序是否仍符合 REQ-124/AC-149。
- 新增断言是否有效、非空断言、非整句文案断言；`test_m5b_checks.py` 是否仍只动
  `TechSubset` 类及其 helper/注释/docstring。
- 是否引入新的 P0/P1/P2。
- 收据：`dispatch/DRW-0018/T01/receipt.md`（r1–r3 行已记，r4 行待本轮后填）。

## 6 输出格式

逐条列 `[P0|P1|P2|P3] file:line — 问题 — 建议`；P0/P1/P2 必须修，P3 可留但会写进收据。
最后一行给 `结论：可收` 或 `结论：不可收`，并说明理由。
