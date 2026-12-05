<!-- 复原件：run_worker 的 `-o` 把 worker 最终聊天消息写进 report.md，覆盖了它自己先落的详细回执。
     本文件由 dispatch/M8/tools/t04_recover_report.py 从 report.md.log 的双重编码 + patch 正文中还原；
     仅供审计，权威判据是督导复验与 review-r*.json。 -->

# DRW-0024 rev1 / T04 施工回执

**结论：申请签收。** AC-20/21/23/24/25 的七步符合预期；Windows NTFS 指定回归 162 项通过，Linux ext4 发布边界 6 项通过。独立只读复审 R18："'`pass`，0 P0 / 0 P1 / 4 P2。未写 Git 或账本，未运行 `--stage full`。

## 七步证据

以下命令均以 `py -X utf8` 开头：

| 步骤 | 命令参数 | exit |
|---|---|---:|
| C-01 | `-m unittest tests.test_review_report.ReviewReport.test_single_json_source_of_truth`（临时包只换回 HEAD 的 `review.py`，真实 CLI） | 1 |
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
Ran 1 test in 1.331s
FAILED (failures=1)
```

## 职责、放行与额度

- 新建 `src/codist/review_report.py` 与 `tests/test_review_report.py`。服务复用 domain 结构校验，负责 JSON 真值、只读派生视图、束快照/作答/前报/通道重验、闭集与 blast；`review_schema.py` **没有搬迁、净 0、逐字节不变**，保持纯 `@2` 判定。`codes.py` 集中登记 17 个 block 码和 12 个 code finding 码。
- CLI 接入位置参数、类型推断、`--blast`、`--view`；`--view` 只写 stdout。只有旧 Markdown 不能放行，`reviews/**/review.jsonl` 被拒。失败的 `check` 双跑均不写产物。
- `review check` / `submit.accept_code` 同链对照：同一有效签收报告与束为 `exit 0` / `accepted`；闭集外码均拒 `E_REVIEW_CODE_UNKNOWN`；作答篡改、候选或当轮束快照缺失均拒 `E_REVIEW_RECORD_STALE`。正式放行与公开注册不因冻结清单短路。旧活束夹具按 `tests/test_code_bundle.py:79`、`tests/test_worker_contract.py:2614` 补当次派发与通道收据；旧字节重验走各自当轮快照，不回落 live 束。
- 正式 JSON 在同一轮锁内最后原子落位且不可覆盖。启动探测同目录硬链接与 `st_nlink`，并试跑不可覆盖改名；不可用直接拒 `E_CAPABILITY /publish`，不降级。提交前清本批证据，提交后不撤报告；`run` 成功前用读端复核并检查字节、链接数和暂存残留。离线覆盖提交点前后、中断、占位、暂存消失、候选被删/篡改、正式路径/派发/轮号/schema/type 损坏、晚轮被早轮字节覆盖，以及无关副本不影响正常签收。
- 行数：`review.py` 2102/2102、`review_channel.py` 1415/1415、`review_report.py` 400/400、`codes.py` 245（+30）、`submit.py` 712/800、`review_schema.py` 976/1016（余量 40）。`src_slack.py`、`git diff --check` 和 `arch check arch/ARCH-0001.md` 均退出 0，无 `E_ARCH_RATCHET*`；施工期 planned 等告警仍在。

## AC-23/24/25

- AC-23 正例：`check reviews/RV-0007 --blast` 不带 `--type` 输出 `review check: type=code root=. records=ok`，退出 0。独立复算 `changed − declared = {dispatch/DRW-9997/T01/sample.py}`，break 栏覆盖同一路径。`verify_bundle` 核对实际 694 字节，SHA-256 `19accbd94152348da8592396219f4820da8a1a927e8c8420d10e5948f8f5b1ed`。
- AC-23 负例：同束保持不变，只撤掉 break 栏的有效路径覆盖并重建作答/候选收据；真实 CLI 退出 2，首行为 `E_REVIEW_BLAST_UNREPORTED: dispatch/DRW-9997/T01/sample.py: 未声明的改动缺少指向该路径的 break finding`。
- AC-24：17 个 block 码保持 block 与可执行 fix；code 顶层和作答中的闭集外 `P2-JOINT-AC` 均被 `E_REVIEW_CODE_UNKNOWN` 拒绝；非 code 不应用该闭集。`PRD-0001.rev34.review.json` 原字节回放仍为 `pass`，保留 `P2-JOINT-AC`，SHA-256 `57442f4cc5871676fc42fc8fd3cce6ef1a98ec741e0d8c193085561f1d8d7142`。
- 旧 `reviews/RV-0007.json` → `tests/fixtures/arch-history/RV-0007.json`。与 HEAD 直接比对仍为同一 1610 字节，清单只迁路径，SHA-256 未变：`dd1734fa56b63380d1328bf240ad949e15cdef68b988e6edb6c91d9b4a39aadb`。新正例走现行完整收据，无冻结豁免。
- AC-25：两次 stdout 逐字节一致，stderr 均为空；`hashlib` 与 `certutil` 交叉一致。`--view` 的删除重生另由 C-03 验证。

| `check reviews/RV-0007 --blast` | 第一次 SHA-256 | 第二次 SHA-256 |
|---|---|---|
| 默认 | `25252b47577aea2e6f55189611db44102eda55dd1581a399c7d6fb49e70c6e57` | `25252b47577aea2e6f55189611db44102eda55dd1581a399c7d6fb49e70c6e57` |
| `--json` | `849be324e40a2ae6fabdd7f072433c9029e1c5ae289ee075144e8c08f89d7a00` | `849be324e40a2ae6fabdd7f072433c9029e1c5ae289ee075144e8c08f89d7a00` |
| `--view` | `06707e38be1da62eab962173ea6966f0aeed7c56da45b3b76131355ec047765e` | `06707e38be1da62eab962173ea6966f0aeed7c56da45b3b76131355ec047765e` |

## 回归、复审与未做项

`py -X utf8 -m unittest tests.test_review_report.ReviewReport tests.test_submit_review_report tests.test_review_model tests.test_review_channel tests.test_review_record tests.test_review_lenses tests.test_code_bundle tests.test_arch_rubric`：96 项 `OK`，exit 0。加以下 M6 全模块 66 项共 162 项，测试加载器独立计数一致。Linux ext4 发布边界实跑 6 项 `OK`，exit 0。

```text
py -X utf8 -m unittest tests.test_m6_review.ReviewEntry.test_c2
.
Ran 1 test in 0.057s
OK (exit 0)
py -X utf8 -m unittest tests.test_m6_review.ReviewEntry.test_c3
.
Ran 1 test in 0.444s
OK (exit 0)
py -X utf8 -m unittest tests.test_m6_review
..................................................................
Ran 66 tests in 4.255s
OK (exit 0)
```

R12–R17 发现的阻塞项逐轮补证，R18 落盘后核销最后一项：`review-r18.json` 为 `pass`，0 P0 / 0 P1 / 4 P2。四项 P2 保留：

1. 自定义名正式 JSON 损坏后，单查会拒，全扫可能漏识别；需共享不依赖正文的正式文件识别规则。
2. 提交前失败可保留轮锁与空目录；未回收可能正在被别的发布者使用的锁。需另定锁与空目录生命周期。
3. `tests/test_worker_contract.py:383` 仍要求旧 Markdown，扩展单测 `ReviewEntry.test_c5` 实跑退出 1；未迁移该消费者。
4. `tests/test_agents_config.py:146` 仍用闭集外 `fixture` 与旧 Markdown 轮次夹具；轮次上限扩展单测实跑退出 1，先被码表拦截，未迁移该夹具。

环境覆盖仅实测 Windows NTFS、Linux ext4，未实测 macOS APFS 或其他 Linux 文件系统。不支持网络共享、FAT/exFAT 或不满足原语探测的 overlay。若晚轮正式证据已被完全替换成旧轮副本且候选也丢失，按裁定无可区分证据；未新增第二发布权威。

STATUS: done
