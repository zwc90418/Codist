**结论：propose(fix-only)，不申请验收。** C-01 真红，C-02 至 C-07 全绿，191 项定向回归通过。R10 的四项 P1 已修三项并有回归；仍不能签 0 P1。请授权修 `src/codist/review_channel.py:1235` 的发布提交点及对应的发布中断回归：按现实现，正式 JSON 先可见，`candidate.json` 最后发布，两个动作之间无法区分「发布中」和「已发布后候选丢失」。裁定六要求前者不是已发布轮、后者必须拒，不能以下降轮次绕开。建议把正式 JSON 放在同一个发布锁内最后落位，保留 no-clobber 和整批回滚，并验证停在提交点前后及已发布候选被删除三种状态。当前锁入口以最后一个文件识别候选；直接在 CLI 调换字典顺序会跳过锁，故未做。另请确认裁定六字面上的 `input.run{dispatch_id,round}` 是否必须另加字段；当前绑定来源是 `rubric.lenses{dispatch_id,round}`，未新增同一事实的第二处权威。

**七步（命令均以 `py -X utf8` 开头）**

| 步骤 | 命令参数 | 退出码 |
|---|---|---:|
| C-01 | `-m unittest tests.test_review_report.ReviewReport.test_single_json_source_of_truth`（仅在临时导入目录使用 HEAD 的旧 CLI） | 1 |
| C-02 | `-m unittest tests.test_review_report.ReviewReport.test_single_json_source_of_truth` | 0 |
| C-03 | `-m unittest tests.test_review_report.ReviewReport.test_derived_view_regenerates_identically` | 0 |
| C-04 | `-m codist.review check reviews/RV-0007 --blast` | 0 |
| C-05 | `-m unittest tests.test_review_report.ReviewReport.test_block_codes_code_only_allowlist_and_history_compat` | 0 |
| C-06 | `-m unittest tests.test_review_report.ReviewReport.test_deterministic_check_and_no_failed_artifacts` | 0 |
| C-07 | `-m unittest tests.test_review_report.ReviewReport.test_cli_blast_rejects_unreported` | 0 |

```text
FAIL: test_single_json_source_of_truth (tests.test_review_report.ReviewReport.test_single_json_source_of_truth)
    self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8"))
AssertionError: 2 != 0 : E_FIELD_MISSING: /argv: the following arguments are required: --type
Ran 1 test in 2.111s
FAILED (failures=1)
```

**职责与额度**
- `review_report.py` 351/400：报告路径、JSON 与码表闭集、束快照/作答/前报/通道重验、blast、确定性 Markdown；`review.py` 2062/2102 接入 CLI 与 JSON 发布；`submit.py` 712/800 接入同一校验器。
- `review_schema.py` 976 行、净 0、字节未改，继续负责纯 @2 结构判定。没有将 domain 变为 service 转发。旧码闭集装配在 `codes.py` 245 行（+30）。
- `review_checks.py` 1817/1831，`review_record_gate.py` 235/400，`arch_register.py` 489/493。公开注册与正式 code 放行不使用冻结清单短路。old fixture 兼容路径仍可用。
- `py -X utf8 -m codist.arch check arch/ARCH-0001.md` → 0，无 `E_ARCH_RATCHET*`；`py -X utf8 dispatch/M8/tools/src_slack.py` → 0，schema 余量 40；`git diff --check` → 0（限定任务文件）。

**AC-20/21/23/24/25**
- `reviews/` 无 `review.jsonl`；临时根中的 JSONL 被拒。只读视图写 stdout，删掉保存的视图后可逐字节重生；视图不能取代正式报告。
- 正例不带 `--type`：`review check: type=code root=. records=ok`，退出 0。独立复算：`changed − declared = {dispatch/DRW-9997/T01/sample.py}`；break 栏覆盖同一路径，束为 694 字节、SHA-256 `19accbd94152348da8592396219f4820da8a1a927e8c8420d10e5948f8f5b1ed`。同束移除该 finding，重建作答收据和候选，不带 `--type`：退出 2，`E_REVIEW_BLAST_UNREPORTED: dispatch/DRW-9997/T01/sample.py: 未声明的改动缺少指向该路径的 break finding`。
- 17 个码均保留 block 和可执行 fix；code 顶层及作答出现闭集外 `P2-JOINT-AC` 都被 `E_REVIEW_CODE_UNKNOWN` 拒绝。非 code 不应用该闭集；`PRD-0001.rev34.review.json` 原字节原判 `pass`、保留 `P2-JOINT-AC`，SHA-256 `57442f4cc5871676fc42fc8fd3cce6ef1a98ec741e0d8c193085561f1d8d7142`。
- 旧 `reviews/RV-0007.json` → `tests/fixtures/arch-history/RV-0007.json`，清单仅迁路径，SHA-256 仍为 `dd1734fa56b63380d1328bf240ad949e15cdef68b988e6edb6c91d9b4a39aadb`。新正例不享受豁免。
- 同一命令 `check reviews/RV-0007 --blast --json` 两次均退出 0，stdout SHA-256 均为 `849be324e40a2ae6fabdd7f072433c9029e1c5ae289ee075144e8c08f89d7a00`。改用 `--view` 两次 stdout 均为 `06707e38be1da62eab962173ea6966f0aeed7c56da45b3b76131355ec047765e`；四次 stderr 都是空字节。失败双跑也逐字节一致、文件快照不变。
- 两入口对照（`tests/test_submit_review_report.py`）：同一有效签收报告和束，`check` 退出 0、`accept_code` 返回 `accepted`；闭集外码、作答篡改、当前轮候选缺失分别在两入口同码拒绝。已发第二轮候选移除、首轮完好，首轮仍不能验收；首轮可按本轮快照单查。只存在未发布轮的锁文件时首轮仍可验收。

**回归与自评审**

```text
py -X utf8 -m unittest tests.test_m6_review.ReviewEntry.test_c2
.
Ran 1 test in 0.044s
OK (exit 0)
py -X utf8 -m unittest tests.test_m6_review.ReviewEntry.test_c3
.
Ran 1 test in 0.332s
OK (exit 0)
py -X utf8 -m unittest tests.test_m6_review
..................................................................
Ran 66 tests in 3.342s
OK (exit 0)
```

- `py -X utf8 -m unittest tests.test_review_report.ReviewReport tests.test_m6_review tests.test_review_model tests.test_review_channel tests.test_review_record tests.test_review_record_gate tests.test_submit_review_report tests.test_review_lenses tests.test_code_bundle tests.test_arch_rubric` → 191 项，退出 0。发布替换测试断言注入确实执行、运行非零退出、制品字节不变且替换目录为空。
- R9：1 P1；R10：4 P1。两轮工具均退出 0，但评审结论均是 `fail`。R10 后修复正式前报规则不对称、原运行报告的布尔/整数比较、无关非对象 JSON 造成验收异常；这三项已有回归，尚未重新独立签收。发布提交点 P1 如首段，未改未豁免。
- R10 P2 逐项：① `--blast` 查询冻结清单（已改为直接拒绝非正式路径）；② 自定义文件名的损坏非 code JSON 在批量扫描中未必被识别（留待明确正式报告识别规则）；③ 旧 Markdown 兼容因后缀判定被拒（已拆开路径与后缀）；④ 失败发布的锁文件/空目录残留（未获 `review_channel.py` 写权限）；⑤ `tests/test_worker_contract.py:383` 的旧 Markdown 消费者（未改）；⑥ `tests/test_agents_config.py:146` 的闭集外码与旧 Markdown 轮次夹具（未改）；⑦ `tests/test_m6_review.py:165` 的注入及目录断言（已补，三条复验全绿）。当前作答/候选夹具迁移参见 `tests/test_submit_review_report.py:126`、`tests/test_submit_review_report.py:170`。
- 不写 Git、账本、图纸或 ratchet，不跑 `--stage full`。下一步：督导授权调整发布提交点后，复跑中断/丢失对照、定向回归和自评审；确认 0 P1 再提交完成回执。

STATUS: propose
