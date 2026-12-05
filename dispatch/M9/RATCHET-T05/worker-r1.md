**结论：本单已按规则停手并落盘 [blocked.md](file:///F:/codist/dispatch/M9/RATCHET-T05/blocked.md)（`STATUS: blocked`），发起 `propose(repair)`。**

- **卡在哪个对象的哪条规则**：[prompt.md](file:///F:/codist/dispatch/M9/RATCHET-T05/prompt.md) 的 preflight 写权白名单（仅 3 文件，不含 `tests/test_code_capability_trace.py`）、§1（「别改 `frozen_at`/`ratchet`」）、§2（「只许改这个数字」）与验收判据 1（「除这三处外零改动」），同验收判据 2（三个测试模块全绿）**直接互斥**。按 [AGENTS.md](file:///F:/codist/AGENTS.md) 硬规矩 2（「worker 只申请，不自裁」）与越权拒绝规则，本轮**未改任何仓库文件、未创建 `report.md`、未写 Git**。
- **`worker.py` 只读核实结论（通过）**：已逐行核查 [worker.py](file:///F:/codist/src/codist/worker.py#L125-L148)、[worker_receipt.py](file:///F:/codist/src/codist/worker_receipt.py#L73-L97)（`verify_ledger_append`）与 [ledger_store.py](file:///F:/codist/src/codist/ledger_store.py#L73-L209)，全部为纯只读校验，无写入/追加/改名/建 `.lock`，不违反单一权威。（注：`verify_ledger_append` 实际核验 `note.recorded` 与 `proposal.raised`，并非 `dispatch.ended`。）

### 实测发现的 4 处合同缺口

| # | 对象与位置 | 现行派工限制 | 真实代码断言 / 实测事实 |
|---|---|---|---|
| 1 | [test_code_capability_trace.py](file:///F:/codist/tests/test_code_capability_trace.py#L49) / [L91-L96](file:///F:/codist/tests/test_code_capability_trace.py#L91-L96) | 不在 `write=` 白名单内 | `test_baseline_is_frozen_snapshot` 双锁校验 `FROZEN_BASELINE_DIGEST`；加 2 条后必改此常量（内存预算新值 `f12c6f3b90c20c8ac11134e629a86f763f922511dbe9794ac9d3e3b194171530`）。 |
| 2 | [capability-baseline.json](file:///F:/codist/docs/capability-baseline.json#L3309-L3311) | §1 禁改 `ratchet` | [test_code_capability_trace.py](file:///F:/codist/tests/test_code_capability_trace.py#L84) 断言 `data["ratchet"]["total"] == len(data["items"])`，`472` 必须同步改为 `474`。 |
| 3 | [test_capability_claim_binding.py](file:///F:/codist/tests/test_capability_claim_binding.py#L61-L62) | §2 仅提第 61 行且「只许改这个数字」 | 第 62 行 `assertEqual(len(baseline), 472)` 同样需改为 `474`。 |
| 4 | [test_plan_segments.py](file:///F:/codist/tests/test_plan_segments.py#L25-L75) 与 [test_supervisor_wake.py](file:///F:/codist/tests/test_supervisor_wake.py#L301) | §3 称 4 条全在 `worker.py`，只列 `DIRECT_ACCESS_ALLOWLIST` | 实测仅 3 条在 [worker.py](file:///F:/codist/src/codist/worker.py#L131-L137)；第 4 条在 [test_supervisor_wake.py](file:///F:/codist/tests/test_supervisor_wake.py#L301)（仅检查 `denylist-before.json` 键名），需登记进 `DISPLAY_REFERENCES`。 |

### 可执行的下一步（`propose(repair)`）

1. 将本单 `write=` 放宽至 4 文件（同 [T04-RATCHETS/prompt.md](file:///F:/codist/dispatch/M9/T04-RATCHETS/prompt.md#L1)）：`docs/capability-baseline.json`、`tests/test_code_capability_trace.py`、`tests/test_capability_claim_binding.py`、`tests/test_plan_segments.py`（并确认允许 `gates.py` 刷新 `dispatch/M9/gates-latest.log`）。
2. 允许同步更新 `ratchet.total`（`472 → 474`）、`FROZEN_BASELINE_DIGEST`、`test_capability_claim_binding.py` 第 61–62 行及 `DISPLAY_REFERENCES` 中 `tests/test_supervisor_wake.py:301`。
3. 修订放行后，即可直接落改、跑 3 组测试 + 12 门禁 + `scripts/review.py` 自评审并交 `report.md`。
