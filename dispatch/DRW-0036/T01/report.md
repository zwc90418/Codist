# DRW-0036/T01 第 1 轮施工报告：delta 复审契约可执行，七门与架构门全绿，baseline 评审 `pass-with-notes`，`READY_TO_ACCEPT`（Dispatch `D-5c37a92c782c45a59156fc9f9cdc1874` / Run `cf87aed5d35247a294047992835ccff2`）

## 1. 结论摘要与收尾状态

- **收尾状态**：**`READY_TO_ACCEPT`**（无阻断；未写入 `terminal.json`）。
- **本轮改动范围**：仅修改本图写集 `src/codist/review_lenses.py` 与 `tests/test_review_lenses.py`，零新增模块，未放宽七字段逐字比对，未改既有用例断言，未触碰任何禁改文件或 Git 写操作。
- **本轮评审结论**：**`pass-with-notes`**（`mode=baseline`，P0=0、P1=0、开放 P2=2、P3=1；按任务指引不另开第二轮，开放 P2 由督导验收链落账）。

---

## 2. 两处实现改动与实测行数

| 文件 | 实测行数 | 约束 | 改动位置与内容 |
|---|---:|---|---|
| `src/codist/review_lenses.py` | **398** | `<= 400`（原 398 行，净增 0 行） | **① 第 329–330 行（`_delta`）**：先按固定顺序 `("lens", "path", "line", "end_line", "code", "message", "rule")` 计算 `drifted = [key for key in (...) if item.get(key) != previous.get(key)]`，校验强度不变，拒收信息改为 `旧未结 finding 被替换而不是核对：{identity}（失配字段：{', '.join(drifted)}）`。<br>**② 第 378 行（`ReviewLenses.prompt`）**：在 delta 提示词原地补写「`delta 下旧未结项沿用 id，其 lens、path、line、end_line、code、message、rule 七个字段必须逐字保留（不得改写或增删），只许新增 recheck 并按实情改 status（status:resolved 须说明核销依据）`」。 |
| `tests/test_review_lenses.py` | **794** | 只追加，不改既有断言 | **第 705–794 行**：新增 `DeltaRound` 类，含反例 `test_delta_refusal_names_the_drifted_field`（只改 `message` 必被拒收且点名 `失配字段：message）`，并覆盖其余六个单字段及 `code, message` 多字段失配与提示词七字段契约）与正例 `test_delta_accepts_verbatim_seven_fields_with_recheck_and_resolved`（七字段逐字保留 + `recheck` + `status:resolved` 通过）。 |

---

## 3. 七条注册门禁与 `codist.arch check` 实测汇总

> `run/workers/cf87aed5d35247a294047992835ccff2/gate-results.json` 已登记全部 7 条注册门并通过 `worker_receipt.gate_receipts` 校验（7/7）。红证 `dispatch/DRW-0036/T01/run/01-C-01.out` 在修改 `src/codist/review_lenses.py` 之前产出（mtime 严格早于实现文件），并已原样复制到运行目录 `run/workers/cf87aed5d35247a294047992835ccff2/01-C-01.out`。

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---:|---|---|
| C-01 | red | `{python} -m unittest tests.test_review_lenses` | 1 | run/01-C-01.out | 353e37738535ebc2719547587584f6decceeaf580ed21f0a16744a2605777a95 |
| C-02 | green | `{python} -m unittest tests.test_review_lenses` | 0 | run/02-C-02.out | 1402de49ad2af617d6b52687f39457309fdf06d3d2eeaf6608d9b2fb2095acc5 |
| C-03 | green | `{python} -m unittest tests.test_supervisor_wake.DirectDispatch.test_one_action_per_tick_reviewing_chain_zero_new_review_and_supervisor` | 0 | run/03-C-03.out | 8e3504abc442581fef7d374353ef5ad4f44a5d241ad9cbc503504d513e275ec4 |
| C-04 | green | `{python} -m unittest tests.test_supervisor_wake.WakePacket.test_three_triggers_and_risk_note_with_unrelated_control` | 0 | run/04-C-04.out | 509ec01f555e976bcfc75f82147bb2178ec6bdf77649b369093efe2f64fe2630 |
| C-05 | green | `{python} -m unittest tests.test_supervisor_wake.PushDelivery.test_dsh_push_success_fallback_and_non_dsh_skip` | 0 | run/05-C-05.out | 62d4e1081602399ae46afd4288aceea76e22ceb7d56db3e2134572fd616d8051 |
| C-06 | green | `{python} -m unittest tests.test_supervisor_wake.Stall.test_channel_switch` | 0 | run/06-C-06.out | aeac1ff302ff72cb7955d0a5dcf58660f3db52eba625452934a4f432d11e29d5 |
| C-07 | green | `{python} -m unittest tests.test_review_report tests.test_review_channel tests.test_review_schema tests.test_review_lenses` | 0 | run/07-C-07.out | 5a4ab301f93f0caa5eb1be69422861aec90ae0cd71a67def2bbb379479f0ff6e |

- **运行目录证据副本**：`run/workers/cf87aed5d35247a294047992835ccff2/{01-C-01.out..07-C-07.out,08-arch-check.out,gate-results.json}`（各文件与 `dispatch/DRW-0036/T01/run/` 逐字节同 SHA-256）。
- **用例明细**：`C-01` 红证为 `DeltaRound.test_delta_refusal_names_the_drifted_field` 抛 `AssertionError: 'message' not found in '旧未结 finding 被替换而不是核对：F-01'`（13 例中 1 失败、12 通过含正例）；`C-02` 13 例全绿；`C-07` 73 例全绿。
- **`codist.arch check arch/ARCH-0001.md --root . --json`**（`run/08-arch-check.out`）：退出码 **`0`**，`findings: []`（SHA-256 `4f8d548e6cd517bd7680169bab70cb74b862e5a5eeecffcfd59d3966779a01d2`）。
- **受审代码束与差量绑定**：
  - `dispatch/DRW-0036/T01/task.diff`（8644 字节，SHA-256 `3149723ce9b1adde1902b30bf8766d95e0e2273f6f365f7c217381cdafcc0e3e`）
  - `dispatch/DRW-0036/T01/code-bundle.json`（3183 字节，SHA-256 `99d0575cc208c16fc911dd23a50c2a8766442755d43e3c79c6303af490d7d3bb`）

---

## 4. 本轮代码评审汇总

- **记录路径**：`reviews/D-5c37a92c782c45a59156fc9f9cdc1874.json`（12683 字节，SHA-256 `11d08389f1eae3518fe9ef4783e17ea5731564ed98795ba36a1b697ce2112f65`）
- **透镜原答**：`dispatch/DRW-0036/T01/review-runs/D-5c37a92c782c45a59156fc9f9cdc1874/1/lens-answer.json`（7706 字节，SHA-256 `545dc2f5717df44c193c41f3b9d214f75d86a92b2d0bedeb0e9899cea8023b9d`）
- **参数**：`--type code --task DRW-0036/T01 --dispatch-id D-5c37a92c782c45a59156fc9f9cdc1874 --self-review-round 1 --at 2026-11-28T00:14:26+08:00`
- **模式（`mode`）**：`baseline`
- **计数**：**P0 = 0、P1 = 0、开放 P2 = 2（`F-01`、`F-02`）、P3 = 1（`F-03`）**
- **结论（`conclusion`）**：**`pass-with-notes`**（三透镜 `arch / biz / break` 均为 `accepted`，`reviewer.independence_declared = true`，`custom/gpt-6.2-astra`，`review check --blast` 退出 0）
- **开放 P2 明细（交由督导验收链落 `reviews/P2-DEBT.json`）**：
  - `F-01`（P2，`open`，`biz`，`src/codist/review_lenses.py:329`）：两侧用 `get(key)` 比较时，缺少 `rule` 与显式 `rule:null` 会被视为相同；建议后续补键存在性比较及双向用例。
  - `F-02`（P2，`open`，`biz`，`tests/test_review_lenses.py:785`）：提示词断言在包含 `pending` 快照的完整文本上查找七字段名，未单独切出指令段锁定字段列表。
  - `F-03`（P3，`open`，`arch`，`tests/test_review_lenses.py:773`）：测试夹具使用了生产白名单外的 `ARCH_OTHER` 码。
- **阻断项**：无（`READY_TO_ACCEPT`）。
