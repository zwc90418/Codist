# DRW-0024 rev1 / T04 施工回执

**结论：申请签收。** 裁定十的两条回归已从红转绿，九个必跑模块均 `OK`。R19 独立只读复审 `pass`，**0 P0、0 P1**；保留两项既有 P2。`arch check` 退出 0，`review_schema.py` 逐字节未变。未写 Git、账本或 `report.md`，未运行 `--stage full`。

## 七步证据

以下命令均以 `py -X utf8` 开头；表中 `R` 代表 `tests.test_review_report.ReviewReport`。

| 步骤 | 命令参数 | exit |
|---|---|---:|
| C-01 | `-m unittest R.test_single_json_source_of_truth`，隔离目录中仅换回 HEAD 的 `review.py` | 1（预期红） |
| C-02 | `-m unittest R.test_single_json_source_of_truth` | 0 |
| C-03 | `-m unittest R.test_derived_view_regenerates_identically` | 0 |
| C-04 | `-m codist.review check reviews/RV-0007 --blast` | 0 |
| C-05 | `-m unittest R.test_block_codes_code_only_allowlist_and_history_compat` | 0 |
| C-06 | `-m unittest R.test_deterministic_check_and_no_failed_artifacts` | 0 |
| C-07 | `-m unittest R.test_cli_blast_rejects_unreported` | 0；内层负例退出 2 |

C-01 实跑触发真实 CLI，失败在目标断言，不是导入错误：

```text
FAIL: test_single_json_source_of_truth (tests.test_review_report.ReviewReport.test_single_json_source_of_truth)
AssertionError: 2 != 0 : E_FIELD_MISSING: /argv: the following arguments are required: --type
Ran 1 test in 1.071s
FAILED (failures=1)
```

## AC 验收

- **AC-20 / AC-21**：正式报告是单文件 `codist/review@2` JSON；`reviews/` 下出现 `review.jsonl` 即拒绝，只有 Markdown 不能放行。`check --view` 只输出到 stdout；删除派生视图后可逐字节重建，校验不写盘。
- **AC-23 正例**：实跑 `py -X utf8 -m codist.review check reviews/RV-0007 --blast`，未传 `--type`，输出 `review check: type=code root=. records=ok`，exit 0。独立复算 `changed − declared = {dispatch/DRW-9997/T01/sample.py}`，`declared=[]`，break finding 覆盖同一路径；报告所绑定的束实测 694 字节，SHA-256 为 `19accbd94152348da8592396219f4820da8a1a927e8c8420d10e5948f8f5b1ed`。
- **AC-23 负例**：临时根内保持同一束，撤掉 break 覆盖并更新对应收据；真实 CLI exit 2，首行为 `E_REVIEW_BLAST_UNREPORTED: dispatch/DRW-9997/T01/sample.py: 未声明的改动缺少指向该路径的 break finding`。
- **AC-24**：17 个 block 码保留阻断语义及可执行 `fix`；12 个 finding 码的闭集只约束 code。code 顶层或透镜作答中的闭集外码均以 `E_REVIEW_CODE_UNKNOWN` 拒绝；非 code 沿用原规则。`reviews/PRD-0001.rev34.review.json:1` 与 HEAD 字节相同，回放仍为 `pass`，保留 `P2-JOINT-AC`；SHA-256 `57442f4cc5871676fc42fc8fd3cce6ef1a98ec741e0d8c193085561f1d8d7142`。
- **AC-25**：两次校验 stdout 逐字节相同、stderr 均为空；下列每个摘要两次一致，经 `hashlib` 与 `certutil` 交叉确认。失败双跑未写任何产物。

| `check reviews/RV-0007 --blast` | 第一次 = 第二次 SHA-256 |
|---|---|
| 默认 | `25252b47577aea2e6f55189611db44102eda55dd1581a399c7d6fb49e70c6e57` |
| `--json` | `849be324e40a2ae6fabdd7f072433c9029e1c5ae289ee075144e8c08f89d7a00` |
| `--view` | `06707e38be1da62eab962173ea6966f0aeed7c56da45b3b76131355ec047765e` |

## 放行、迁移与额度

- `src/codist/review_report.py:1` 负责收据绑定、当轮束快照重验、只读派生与 blast，复用 `src/codist/review_schema.py:1` 的纯结构校验。后者**未搬迁、净 0**，仍为 976 行。码表登记在 `src/codist/codes.py:114`。
- 同束、同报告入口对照：有效签收报告是 `review check` exit 0 / `submit.accept_code` → `accepted`；闭集外码两处均拒 `E_REVIEW_CODE_UNKNOWN`；作答篡改、当轮候选或束快照缺失，两处均拒 `E_REVIEW_RECORD_STALE`。没有冻结清单也不改变正式验收或公开注册判据。最高轮证据缺失不回退；提交点前未发布，提交点后不撤回正式 JSON。
- 冻结旧字节由 `reviews/RV-0007.json:1` 迁至 `tests/fixtures/arch-history/RV-0007.json:1`；清单只改路径，与 HEAD 旧文件实比 1610 字节完全一致，SHA-256 未变：`dd1734fa56b63380d1328bf240ad949e15cdef68b988e6edb6c91d9b4a39aadb`。当前 `RV-0007` 正例走完整收据，不享受冻结豁免。两处旧夹具的收据补齐见 `tests/test_code_bundle.py:79`、`tests/test_worker_contract.py:2610`。
- 裁定十仅迁移 `tests/test_worker_contract.py:304` 与 `tests/test_agents_config.py:132` 的指定用例。前者从 `run` 回执读正式 JSON，保留三个契约断言及逐字未改的缺字段负例；后者用首轮正式 JSON 绑定第二轮，第三轮断言 `E_FIELD_OUT_OF_RANGE` / `max_rounds_reached`、通道零调用、文件字节不变。两例修改前 exit 1、修改后 exit 0。
- `src_slack.py` exit 0：`review.py` 2102/2102，`review_report.py` 400/400，`review_schema.py` 976/1016（余 40），`codes.py` 245（+30），`submit.py` 712/800。`arch check arch/ARCH-0001.md` exit 0，无 `E_ARCH_RATCHET*`；保留施工期告警。`git diff --check` exit 0，`arch/ratchet.json` 未改。

## 回归实跑

以下每行均单独运行 `py -X utf8 -m unittest tests.<模块>`：

| 模块 | 用例数 | 实际结果 |
|---|---:|---|
| `test_worker_contract` | 178 | exit 0，`OK (skipped=1)`；既有 `symlink unavailable` |
| `test_agents_config` | 6 | exit 0，`OK` |
| `test_m6_review` | 66 | exit 0，`OK` |
| `test_review_report` | 7 | exit 0，`OK` |
| `test_submit_review_report` | 14 | exit 0，`OK` |
| `test_code_bundle` | 5 | exit 0，`OK` |
| `test_review_channel` | 34 | exit 0，`OK` |
| `test_review_lenses` | 6 | exit 0，`OK` |
| `test_arch_rubric` | 6 | exit 0，`OK` |
| `test_review_model` | 10 | exit 0，`OK` |
| `test_review_record` | 14 | exit 0，`OK` |

独立加载器复算：九个必跑模块 322 项；核心评审回归 162 项；全部 346 项，345 通过、1 个既有跳过。裁定七的三条输出：

```text
py -X utf8 -m unittest tests.test_m6_review.ReviewEntry.test_c2
Ran 1 test in 0.044s
OK
exit=0

py -X utf8 -m unittest tests.test_m6_review.ReviewEntry.test_c3
Ran 1 test in 0.330s
OK
exit=0

py -X utf8 -m unittest tests.test_m6_review
Ran 66 tests in 3.311s
OK
exit=0
```

## 自评审与未做项

R19 使用 `scripts/review.py`、`gpt-6.2-astra`、`high`，首轮尝试 exit 0。收据 `dispatch/DRW-0024/T04/review-r19.json:1` 为 `pass`，无新增发现。R18 的 #3、#4 已随两条消费者用例迁移核销。

- **P0：无。P1：无。**
- **P2 #1（保留）**：`src/codist/review_report.py:335` 全量扫描可能跳过已损坏的自定义名称报告；显式 `check` 仍拒。
- **P2 #2（保留）**：`src/codist/review_channel.py:1253` 提交点前中断可留下锁及空目录；锁生命周期不在本轮处理。
- 本轮在当前 Windows 工作树复验；未重新做跨文件系统实测。若最高轮正式报告和候选均已被完全抹去，现有证据不能证明该轮曾发布；没有为此新增第二发布权威。

STATUS: done