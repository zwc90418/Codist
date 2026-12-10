STATUS: blocked

# DRW-0064/T01 rev3 第三轮有界结构修复（官方复核段）报告

- **派工**：`D-8aace9bf4b3446e7b2d712757c0791d1`
- **运行**：`306c41169b8e432bbe0917db50e55c89`（attempt 21）
- **目标**：`DRW-0064/T01`（DRW-0064 rev3，PRD-0001 rev53 / REQ-210 / AC-236，ARCH-0001 rev75，plan rev42）
- **授权**：`operator@2026-12-09T21:54:07+08:00:t01-third-bounded-structural-repair#DRW-0064/T01`
- **证据复用来源**：`reused_from=run/workers/764e4702cc474a2eaa1f7a1906863a29`（经逐项 SHA-256 验真后逐字节复制，非本段重跑）
- **结论**：本段零改动核对、精确 30 路径累计包与 0 行上下文 `task.diff` 核对、官方提示词字符数核对（priority 1 `codex/gpt-6.2-sol` 实际 stdin `1,001,741 < 1,048,576` 字符）及复用门禁核对均通过；唯一一次官方 HostReview 已在活动派工内完成（耗时 13m08s），正式报告 `reviews/D-8aace9bf4b3446e7b2d712757c0791d1.json` 经 `codist.review check` 退出 `0`，结论为 **`fail`（P0=0、P1=2、P2=3、P3=1）**。上一轮五项技术 finding（F-01/F-02/F-03/F-04/F-06）全部关闭且未复发，但出现 4 条新代码 finding（2 P1 + 2 P2），F-05（C-01 历史红证缺件，P2）仍 open，并记录 F-06（P3，`scope_drift.py` 操作员授权未声明扩张）。按本段指引第 7–8 条与操作员第三轮授权，本段零改码、不请求第 2 轮评审、不盲开下一轮修复，已发布 `run/workers/306c41169b8e432bbe0917db50e55c89/terminal.json`（`propose_pending`）与 `run/workers/306c41169b8e432bbe0917db50e55c89/blocked.md`，交督导判断是否超出 codex astra 调查的事实/方案边界并向操作员说明怀疑方向。

---

## 一、零改动边界、30 路径累计包与提示词长度核验

- HostReview 前核验日志：[01-precheck-and-zero-drift-verify.out](../../../run/workers/306c41169b8e432bbe0917db50e55c89/01-precheck-and-zero-drift-verify.out)（4,518 B，SHA-256 `91dfeccc03e6d1f852b37bebc52aef2542bd121f37cf7c31b32c7a72e6734486`，`PRECHECK_ERRORS=0, PRECHECK_OVERALL_OK=True`）。
- 官方提示词字符数核验：[01b-prompt-length-check.json](../../../run/workers/306c41169b8e432bbe0917db50e55c89/01b-prompt-length-check.json)（2,558 B，SHA-256 `6233510e226842a962cd5d258f9750eb006f3ec15462250c138098a07802ae2d`）。
- 复用清单：[02-reused-evidence-manifest.json](../../../run/workers/306c41169b8e432bbe0917db50e55c89/02-reused-evidence-manifest.json)（6,885 B，SHA-256 `aa090e98acd2f9cc42e1208078b76e702a83c7046001dec575c6b83adc3eaa6c`）。
- HostReview 后核验日志：[03-post-hostreview-verify.out](../../../run/workers/306c41169b8e432bbe0917db50e55c89/03-post-hostreview-verify.out)（2,183 B，SHA-256 `5fca58a78ad3693508bf6a398e9767beabe7b9d227f0592420fe22819e9080e3`，`POSTCHECK_ERRORS=0, POSTCHECK_OVERALL_OK=True`）。

1. **实施段收据第十一节与全部冻结输出**：`dispatch/DRW-0064/T01/receipt.md`（HostReview 前与追加第十二节前均为 55,819 B，SHA-256 `8897ce5cf67242ad3ebd7f093c31cc1b839f0bae3a1c1a078b8e89615089a09e`）、`run/workers/764e4702cc474a2eaa1f7a1906863a29/` 下 `blocked.md`、`terminal.json`、`gate-results.json`、`r3-structural-audit.out`（5,321 B，SHA-256 `fb184fd5d92fb5510c517e543c2e54ee45bc75bb0ffdbd65d0ce55bba7c50ccd`）所列 39/39 证据文件、七项红测原件（均命中目标 `AssertionError` 且零导入/夹具错误）、七项绿测原件（均 `Ran 1 test OK`）及督导独立复核摘要 `run/t01-supervisor-verify-r3-20261209/summary.json`（11/11 `ok=true, exit=0`）全部逐项验真一致。
2. **精确 30 路径累计包与 0 行上下文 `task.diff`**：
   - `code-bundle.json`（7,123 B，SHA-256 `16d25989625675b05ffdba8d23f13684d36a632c41f9bbd8c0d3ea856b3fb599`）与暂存记录 `run/t01-bundle-cumulative-r3-30-20261209.json` 逐字节一致；`changed=30`（旧 27 路径 ∪ `src/codist/review.py`、`src/codist/supervisor_lease.py`、`src/codist/scope_drift.py`）；`files=31`（30 路径 + `dispatch/DRW-0064/T01/task.diff`）；`undeclared=["src/codist/scope_drift.py"]`（操作员第三轮授权的实际写集扩张，非声明内路径），其余 29 路径均落于 T01 53 项声明写集内；`code_bundle.verify_bundle` 在 HostReview 前后均通过且 31 项记录与工作区零失配。
   - `task.diff`（957,343 B，SHA-256 `96a7aa40aef7ba9752ff9ebc40fd7f8b1b7c35c6ff2cfbe5bab195f867c2a890`，`diff_context=0`）相对基线提交 `2246982d25847e6772893d561e75bcba52f85963` 精确覆盖 30/30 路径（全部有真实非空差异，含精确 30 个 `+++ b/` 头），与重算 U=0 统一 diff 逐字节一致，且与 U=1 diff 的 11,991 增行 / 1,184 删行完全等价（`u0_hunks=446`, `u1_hunks=310`）。
3. **官方提示词字符数核验（低于 1,048,576 上限）**：
   - 按官方构建路径（`review_lenses.ReviewLenses` → `review_report.code_prompt` → `review_channel._readonly_prompt` → `channel_adapter.ChannelAdapter` 内存捕获，零调用模型、零改仓）实测：priority 1 `codex/openai/gpt-6.2-sol` `readonly_chars=1,001,558`，实际 stdin 为 `1,001,741` 字符 / `1,005,809` B（`< 1,048,576`，余量 `46,835` 字符）；priority 2 `agy/google/gemini-4-neon-xhigh` `readonly_chars=1,001,429`，逻辑消息正文 `1,001,588` 字符（`< 1,048,576`，余量 `46,988` 字符；stream-json 转义行 `1,069,026` 字符 / `1,073,058` B）；与督导预检 `run/t01-review-prompt-length-r3-20261209.json` 一致。
4. **受保护对象零漂移**：对比 `denylist-before.json`，1,109 个受保护对象在 HostReview 前与完成后均 `errors=0, unexpected_diffs=0`。

---

## 二、上一轮六项（`D-074999d4…`）与七项收敛测试状态

| 上一轮 Finding | 级别 | 实施段对应实现 `file:line` | 实施前红测原件（run `764e4702…`） | 实施后绿测原件（`reused_from=764e4702…`） | 本次官方复审（`D-8aace9bf…`） |
|---|---|---|---|---|---|
| 上轮 F-01 | P1 | `src/codist/closure.py:1114–1220,1404–1435`（净增 -3） | `r3-red-f01.out`（exit 1，`a3ecb756…d7c`，3 subtests 失败） | `r3-green-f01.out`（exit 0，`30f32be7…633`） | **已关闭 / 未复发** |
| 上轮 F-02 | P1 | `src/codist/supervisor_adhoc.py:345–399`（净增 0，消除 `append_planned`） | `r3-red-f02.out`（exit 1，`a2082ad3…bfe`，3 subtests 失败） | `r3-green-f02.out`（exit 0，`f4919f00…82d`） | **已关闭 / 未复发** |
| 上轮 F-03 | P1 | `src/codist/submit.py:642–720`、`src/codist/supervisor_wake.py:320–340`（净增 0） | `r3-red-f03.out`（exit 1，`b7cbc2bc…d9f`，2 subtests 失败） | `r3-green-f03.out`（exit 0，`93cb649b…a8a`） | **已关闭 / 未复发** |
| 上轮 F-04 | P2 | `src/codist/review.py:714,1649,1658`（净增 0） | `r3-red-f04.out`（exit 1，`e214b36e…3cf`，8 subtests 失败） | `r3-green-f04.out`（exit 0，`e69e6762…491`） | **已关闭 / 未复发** |
| 上轮 F-05 | P2 | `tests/test_ledger_time_view.py:6154`（仅增鉴别器，未改生产/不伪造红证） | `r3-red-f05-current-pkg.out`（exit 1，`c00fae79…ec8`，实证现行包缺 C-01 历史红证） | `r3-green-f05.out`（exit 0，`919bf448…117`，仅证鉴别门有效） | **仍 open（新 F-05，P2，如实单列）** |
| 上轮 F-06 | P2 | `src/codist/activation.py`（-66）、`src/codist/scope_drift.py:286–398`（+118，授权扩张）、`src/codist/supervisor_lease.py`、`src/codist/supervisor_loop.py` | `r3-red-f06.out`（exit 1，`ee1eae46…be0`） | `r3-green-f06.out`（exit 0，`4d5ac9e4…432`） | **R16 已关闭 / 未复发**（未声明写集扩张记为 P3 F-06） |
| 第 7 项入口收敛门 | — | `tests/test_ledger_time_view.py:6280–6487`（写点 59/65、时间源 98/99） | `r3-red-f07.out`（exit 1，`46f16c99…89d`，检出全部 7 条违规） | `r3-green-f07.out`（exit 0，`b9ebbae6…c9c`） | 绿灯通过（但新 F-01/F-02/F-03/F-04 暴露该门尚未覆盖的其余接线） |

---

## 三、证据表（复用证据均标注 `reused_from=run/workers/764e4702cc474a2eaa1f7a1906863a29`，非本段重跑）

运行目录：`run/workers/306c41169b8e432bbe0917db50e55c89/`；门禁清单 `gate-results.json`（1,367 B，SHA-256 `4b5f803ef9e16b7d98905ae68b8397df6d67090f26dde4122971ac35ff19f97e`，`reused_from=run/workers/764e4702cc474a2eaa1f7a1906863a29/gate-results.json`，经 `worker_receipt.gate_receipts` 8/8 校验通过）。

> **C-01 / F-05 诚信说明**：C-01 首次实施前历史红证原件（SHA `af4ed40f8e7000eb6ecfd2cddf5b735b6a50ffcfe875a038089cdb4e91166406`）跨机未传输，仍缺失；本段不伪造退出码 `1`，`gate-results.json` 首行如实记录冻结实现退出码 `0`（`C-01-current-green.out`），F-05 按真实状态保持 **open**。实施段定向回归中的既有基线红（`test_supervisor_adhoc`、`test_m10_dispatch_wiring`、`test_worker_contract`、`test_m10_waiver`）均已在 `receipt.md` 第十一节第 3 条逐项披露，不把基线红说成本轮新增，也不把红说成绿。

| 门禁 / 检查 | red / green / 来源 | 命令 | 退出码 | 摘要 | 原始输出（相对本轮运行目录） | SHA-256 |
|---|---|---|---:|---|---|---|
| C-01 | red（历史原件仍缺，如实记现行绿；`reused_from=764e4702`） | `{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_writer_stamps_monotonic_time` | 0 | Ran 1 test OK（冻结实现如实退出 0，未伪造红） | `C-01-current-green.out` | `69e41c867f3e62bb090d23aa788a442c6133f207f6b256da99b055e12c38e00c` |
| C-02 | green（`reused_from=764e4702`） | `{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_writer_stamps_monotonic_time` | 0 | Ran 1 test OK | `C-02.out` | `79a8962adf6679895a61cb57544c6b310ab8b510e71870bb134a6cdab2a302a1` |
| C-03 | green（`reused_from=764e4702`） | `{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_historical_inversions_use_prefix_max` | 0 | Ran 1 test OK | `C-03.out` | `6a5a7e2dc3e21716b6b4ae726a52072edd61509771a2534541fb24f77c0d31ed` |
| C-04 | green（`reused_from=764e4702`） | `{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_single_time_comparison_owner` | 0 | Ran 1 test OK | `C-04.out` | `399c33cb8c9ff256cda91ebd435e1eba3b5c24ec89de14b085f63af13b56255f` |
| C-05 | green（`reused_from=764e4702`） | `{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_all_recovery_paths_share_visible_prefix` | 0 | Ran 1 test OK | `C-05.out` | `797ce9bc90fb49544265c912fb45119ba98b8b71862ab8d93ad2085b1dfc165e` |
| C-06 | green（`reused_from=764e4702`） | `{python} -m unittest tests.test_supervisor_recovery_projection tests.test_supervisor_recovery_boundaries tests.test_supervisor_resume` | 0 | Ran 96 tests OK（0 skip / 0 xfail） | `C-06.out` | `87e3e65c575dd31ad570c1782ea0c1dd3396701120e8479ebeee1e7302a4f988` |
| C-07 | green（`reused_from=764e4702`） | `{python} -m unittest tests.test_ledger_time_view` | 0 | Ran 110 tests OK（含新增 7 项，0 skip / 0 xfail） | `C-07.out` | `fb484a85c85fb0fcb1ed9b89e95d59c2638bcaed1598f912ee84cbb90619c0d7` |
| C-08 | green（`reused_from=764e4702`） | `{python} -m unittest tests.test_m10_rituals tests.test_ledger_time_view` | 0 | Ran 124 tests OK（0 skip / 0 xfail） | `C-08.out` | `b744aef7b0585dd1219336dc15cb3e6033be5278a413ec869a4b97d97d04439d` |
| 七项收敛绿测 | green（`reused_from=764e4702`） | `r3-green-f01.out`–`r3-green-f07.out`（及督导独立复核 `new7.out`） | 0 | 7/7 全部 `Ran 1 test OK` | `r3-green-f01.out`–`r3-green-f07.out` | 详见 `02-reused-evidence-manifest.json` |
| 架构检查 | green（`reused_from=764e4702`） | `{python} -m codist.arch check arch/ARCH-0001.md --root .` | 0 | `arch.line_limit: 400`（仅既有 warning） | `arch-check.out` | `98ad2c601f9ca8b7d55a5e612e2d063668a3a9977de2c83661f5c1df2b0e5a74` |
| 棘轮检查 | green（`reused_from=764e4702`） | `{python} -m codist.arch_ratchet check --root .` | 0 | exit 0 | `arch-ratchet.out` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| 规则检查 | green（`reused_from=764e4702`） | `{python} -m codist.rules check` | 0 | 版本 2 / digest OK | `rules-check.out` | `ce311617849727a732b46fb879d5aa5aff687825b1a09f33b55d8d514d5374ff` |
| 结构与禁写审计 | green（`reused_from=764e4702`） | 实施段结构与禁写核对 | 0 | 9 生产文件守预算、单函数 ≤148、LF、零新增分号、1,109 保护对象零漂移 | `r3-structural-audit.out` | `fb184fd5d92fb5510c517e543c2e54ee45bc75bb0ffdbd65d0ce55bba7c50ccd` |
| **本段正式评审报告校验** | **green（本段实跑）** | `{python} -m codist.review check reviews/D-8aace9bf4b3446e7b2d712757c0791d1.json` | 0 | `review check: type=code root=. records=ok` | `review-check.out` | `586acb54c9586f46f9f2ba6f23ba923a4af8175e86bedc1ffa3840af64de011c` |

---

## 四、官方 HostReview 轮次、Findings 核对与提案

- **轮次**：第 1 轮（`mode=baseline`），未触发第 2 轮。
- **请求**：`dispatch/DRW-0064/T01/review-request-1.json`（164 B，SHA-256 `eec802c3a22e674b34df8b5a61675864e04e1748888515cff930796d106991dd`）
- **回执**：`dispatch/DRW-0064/T01/review-result-1.json`（946 B，SHA-256 `85235346565fb6f4f8298c606ab1979e0ba78a2edbc0105fde2c2d7ed000ff05`），`status=completed`、`ok=true`、`exit_code=0`、`bound_dispatch_id=D-8aace9bf4b3446e7b2d712757c0791d1`、`bound_run_id=306c41169b8e432bbe0917db50e55c89`、`round=1`。
- **正式报告**：`reviews/D-8aace9bf4b3446e7b2d712757c0791d1.json`（20,743 B，SHA-256 `18b38317d08cfe8e2157540f4e24602e01cb6d6160442a193518b9c3cc8e44df`），评审通道 `openai/gpt-6.2-sol`（`effort=xhigh`），`independence_declared=true`，结论 **`fail`**，计数 **P0=0 / P1=2 / P2=3 / P3=1**（全部 `open`）：
  1. **F-01（P1，`biz`，`BIZ_WIRING_MISSING`，`open`）** `src/codist/dispatch.py:533`：派工影响面门使用物理全链，隐藏注册可以改变请求时点的放行结果（`dispatch.py:525` 已算锁内可见前缀，第 533 行仅传 `now` 给 `impact_gate`，后者第 477 行重读全链）。
  2. **F-02（P1，`biz`，`BIZ_AC_MISMATCH`，`open`）** `src/codist/supervisor_wake.py:238`：常驻回收在终态仍不可见时（生效前历史屏障场景）清空 `active` 并结算预算，静默分支更新冷却计数、kill 分支停止循环。
  3. **F-03（P2，`arch`，`ARCH_DUPLICATE_TRUTH` / `R17`，`open`）** `src/codist/review.py:1311`：`review tick` 的锁外退避判定（`review_channel.py:743` 读 `review-clock.json`）与锁内 `review.requested` 盖章使用两个独立时点。
  4. **F-04（P2，`break`，`BREAK_API_CHANGED`，`open`）** `src/codist/grant.py:186`：生效前的历史屏障使相同授权撤销在同一截止点重试时重复落账（丢弃物理历史仅用可见 `revoked` 去重）。
  5. **F-05（P2，`biz`，`BIZ_AC_MISMATCH`，`open`）** `drawings/DRW-0064.md:105`：当前证据包缺少 C-01 实施前退出 1 的可复核原件（**仍 open，单列**）。
  6. **F-06（P3，`break`，`BREAK_UNDECLARED_FILE`，`open`）** `src/codist/scope_drift.py:286`：工作区审计职责迁移扩大了本轮实际写集（操作员第三轮授权扩张，图纸声明写集仍未包含该路径）。
- **提案**：`propose(repair)` / `terminal_state="propose_pending"`。依据操作员授权 `operator@2026-12-09T21:54:07+08:00:t01-third-bounded-structural-repair#DRW-0064/T01` 与本段指引第 7 条，第三轮有界结构修复后正式评审仍出现新问题未收敛，立即停止，交督导判断是否超出 codex astra 调查的事实/方案边界并向操作员说明怀疑方向（同时交督导处置 F-05 证据义务）；不得盲开下一轮修复。

---

## 五、本段实际写集、未碰路径与合规声明

- **本段仅写入**：
  - `run/workers/306c41169b8e432bbe0917db50e55c89/` 下核验日志（`01-precheck-and-zero-drift-verify.out`、`01b-prompt-length-check.json`、`02-reused-evidence-manifest.json`、`03-post-hostreview-verify.out`、`review-check.out`）、28 份逐字节复用的实施段输出及 `gate-results.json`、`blocked.md`、`terminal.json`
  - `dispatch/DRW-0064/T01/review-request-1.json`（宿主桥回写 `dispatch/DRW-0064/T01/review-result-1.json`、`.bridge-state.json`、`reviews/D-8aace9bf4b3446e7b2d712757c0791d1.json` 与 `review-runs/D-8aace9bf4b3446e7b2d712757c0791d1/`）
  - HostReview 完成后的 `dispatch/DRW-0064/T01/report.md`（本文件）与 `dispatch/DRW-0064/T01/receipt.md` 第十二节（仅追加复核节，原第一至十一节零改动）
- **明确未碰目录与对象**：`src/**`、`tests/**`、`scripts/**`、`dispatch/DRW-0064/T01/code-bundle.json`、`dispatch/DRW-0064/T01/task.diff`、`dispatch/DRW-0064/T01/blocked.md`、`ledger/**`、`prd/**`、`arch/**`、`drawings/**`、`reviews/**`（只读）、`.codist/**`、`.git/**`、`docs/**`、`src/codist/clock.py`、`src/codist/arch_clock.py`、`src/codist/arch_cas.py`、`src/codist/channel_adapter.py`、`src/codist/process_tree.py`。
- **合规声明**：未改码、未重跑实施段完整套件（严格验哈希后逐字节复用并标注 `reused_from`）、未把 `scope_drift.py` 描述为声明内路径、未伪造 C-01 历史红证、未把基线红说成绿、未消费 seq 2078–2100 的 DRW-0066 override、未注册或激活 DRW-0066、未追加 early-handover、未跑全量 `unittest discover`、未另起手工/嵌套评审、未重复请求第 2 轮评审、未推进 T02/M10B，**没 Git**。
