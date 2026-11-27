# DRW-0031/T01 第 8 轮施工报告：基线评审 `pass-with-notes`（P0=0、P1=0、开放 P2=1 `F-01`），七门与架构门全绿，`READY_TO_ACCEPT`（Dispatch `D-c8f3d1067bc7422bb700642fd66487e1` / Run `341eae2133034e7c8757c1d6daa0d9ba`）

## 1. 结论摘要与收尾状态（`READY_TO_ACCEPT`）

- **收尾状态**：**`READY_TO_ACCEPT`**（无阻断；未写入 `terminal.json`）。
- **本轮代码变更**：**无代码改动**（第 6 轮与第 7 轮基线评审开出的两条 P1 修复均已完整落地在写集内；本轮评审仅开出 1 条 P2，未触动任何代码或测试文件）。
- **本轮第 1 轮 `baseline` 评审结果**：
  - 记录路径：`reviews/D-c8f3d1067bc7422bb700642fd66487e1.json`（SHA-256 `f28d627a98c814c881eb25c013e8a870eeb030308792824a491b4d40dd2898dd`，11132 字节）
  - `mode`：`baseline`
  - 计数：**P0 = 0、P1 = 0、开放 P2 = 1（`F-01`）、P3 = 0**
  - 结论：**`pass-with-notes`**（`reviewer.independence_declared = true`，`codex/custom/gpt-6.2-astra`，三透镜 `arch / biz / break` 均为 `accepted`，coverage 覆盖 4/4 面）
- **开放 P2 明细（交由督导验收链按派发前缀自动落 `reviews/P2-DEBT.json`）**：
  - `F-01`（P2，`open`，`biz`，`BIZ_AC_MISMATCH`，`tests/test_p2_debt_gate.py:383`）：大小写别名修复没有被回归用例锁住：即使移除 `casefold` 回退，现有大小写用例的结果也不会改变（`test_case_distinct_finding_disputes_stay_separate` 同时含 `F-01` 与 `f-01`，事件均为精确命中，未覆盖仅通过 `casefold` 命中单项或歧义多项）。
  - 处置：按任务指引 §0 与 §1.3，`tests/test_p2_debt_gate.py` 已满 `400/400` 行，不加行、不新建未声明测试文件；本条 P2 由 worker 回执 `receipt.review.handoff` 完整交接（`["F-01"]`），交督导验收链以 `D-c8f3d1067bc7422bb700642fd66487e1:F-01` 幂等落入 `reviews/P2-DEBT.json`。
- **禁改核验**：未改动任何禁改路径（`review_debt.py`、`review.py`、`review_lenses.py`、`review_report.py`、`channel_adapter.py`、`submit.py`、`supervisor_preview.py`、`ledger_view.py`、`worker_prompt.py`、图纸、账本、注册表、既往评审记录、既有测试断言、`dispatch/DRW-0031/T01/run/01-C-01.out`），未执行 Git 写操作。

---

## 2. 源文件实测行数与禁改核验

| 文件 | 实测行数 | 约束 | 状态 |
|---|---:|---|---|
| `src/codist/supervisor_wake.py` | **`398`** | `<= 400` | 达标（未改动，余量 2） |
| `src/codist/review_schema.py` | **`974`** | `<= 976` | 达标（未改动，余量 2） |
| `tests/test_p2_debt_gate.py` | **`400`** | `<= 400` | 达标（已满、未改动，余量 0） |
| `tests/test_review_schema.py` | `446` | — | 未改动 |
| `src/codist/review_debt.py` | `1988` | 禁改 | 未改动 |
| `src/codist/submit.py` | `712` | 禁改 | 未改动 |
| `src/codist/review.py` | `2073` | 禁改 | 未改动 |

---

## 3. 七条注册门禁与 `codist.arch check` 实测汇总

> `run/workers/341eae2133034e7c8757c1d6daa0d9ba/gate-results.json` 已如实登记全部 7 条注册门并通过 `worker_receipt.gate_receipts` 校验（7/7）。`dispatch/DRW-0031/T01/run/01-C-01.out`（7783 字节、原始 mtime 未动）字节与修改时间均未触动，已原样复制到本次运行目录 `run/workers/341eae2133034e7c8757c1d6daa0d9ba/01-C-01.out` 并通过 `worker_receipt._verify_red_evidence` 核验。

| 门禁 | 证据路径 | 退出码 | SHA-256 |
|---|---|---:|---|
| C-01 | `run/01-C-01.out` | 1（预期） | `ec411c0c7ab43ed313fdd01f197db6e2a57923a03d6a2ca21dcd603c18b80521` |
| C-02 | `run/02-C-02.out` | 0 | `50300e87250023f64b35345a65e8d5301bf1ab2a4eb2fb838625271d9d0b9ab7` |
| C-03 | `run/03-C-03.out` | 0 | `9159e598300af84fff6995d97068bd7525c9b87ed031b4fe378b2c45d8189943` |
| C-04 | `run/04-C-04.out` | 0 | `fd41398f71b78ba5b714f3a57067e76968b22dd6e2f8747ec1aa098478bc6017` |
| C-05 | `run/05-C-05.out` | 0 | `18e15d1e4577b985c7a4bd52db7aa3904f58bcab28744bb3cbdc38cc75b85a5f` |
| C-06 | `run/06-C-06.out` | 0 | `9030bb688086b3f26406f7948ea514203e28e3d14bc6e9193a1db661eb5c2baf` |
| C-07 | `run/07-C-07.out` | 0 | `c8a660c8a6caf50accd376aec33e92318e775a6d3d07eb29c07e5450eab1f08f` |

- **本次运行目录证据副本**：`run/workers/341eae2133034e7c8757c1d6daa0d9ba/{01-C-01.out..07-C-07.out,08-arch-check.out,gate-results.json}`（各文件与上表逐字节同 SHA-256）。
- **专项离线回归 `C-07`（12 模块）**：退出码 **`0`**，共运行 **`379`** 例：**`378` 通过、`0` 失败、`1` 条 Windows 既有 skip**（耗时 `95.707s`）。
  - **单读回归用例**：`tests.test_supervisor_preview.Preview.test_r22_f02_preview_shares_single_p2_debt_snapshot_and_propagates_errors`（`tests/test_supervisor_preview.py:2776`）— **通过**（包含于 `C-07` 379 例全绿中）。
  - **争议匹配相关用例**：`tests.test_p2_debt_gate.P2Debt.test_case_distinct_finding_disputes_stay_separate`（`tests/test_p2_debt_gate.py:383`）、`tests.test_p2_debt_gate.ConclusionGrading.test_argued_p2_still_fails`（`tests/test_p2_debt_gate.py:90`）、`tests.test_p2_debt_gate.P2Debt.test_unresolved_p1_still_pauses_repair`（`tests/test_p2_debt_gate.py:279`）— **全部通过**（`C-02` 20 例与 `C-07` 379 例均全绿；其中非精确 `casefold` 回退与歧义多命中分支的补充单测已由评审登记为 P2 债 `F-01`）。
- **`codist.arch check arch/ARCH-0001.md --root . --json`**（`run/08-arch-check.out` / `run/workers/341eae2133034e7c8757c1d6daa0d9ba/08-arch-check.out`）：退出码 **`0`**，**`findings: []`（为空）**（SHA-256 `4f8d548e6cd517bd7680169bab70cb74b862e5a5eeecffcfd59d3966779a01d2`）。
- **受审代码束与差量绑定**：
  - `dispatch/DRW-0031/T01/task.diff`（35633 字节，SHA-256 `5ab7b79100430e1233b51cd16e35b9d14c99cd1ffd678fdb4e5061c8022a8a42`）
  - `dispatch/DRW-0031/T01/code-bundle.json`（4749 字节，SHA-256 `32ec9e1721e92310b7b31bc361f75ef7711e13cdee9d38dd7102a49340c21269`，已通过 `code_bundle.verify_bundle` 与本轮评审报告输入绑定核验）

---

## 4. 本轮代码评审汇总

- **记录路径**：`reviews/D-c8f3d1067bc7422bb700642fd66487e1.json`
- **透镜原答**：`dispatch/DRW-0031/T01/review-runs/D-c8f3d1067bc7422bb700642fd66487e1/1/lens-answer.json`（SHA-256 `0553872f01522b2f4d7385938a138daeb7b87ae1af31b324a88eeebeb87e2112`）
- **参数**：`--type code --task DRW-0031/T01 --dispatch-id D-c8f3d1067bc7422bb700642fd66487e1 --self-review-round 1 --at 2026-11-27T23:54:45+08:00`
- **模式（`mode`）**：`baseline`
- **计数**：**P0 = 0、P1 = 0、开放 P2 = 1（`F-01`）、P3 = 0**
- **结论（`conclusion`）**：**`pass-with-notes`**
- **阻断项**：无（`READY_TO_ACCEPT`）。
