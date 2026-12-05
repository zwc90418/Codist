# 施工：DRW-0058 rev2 / T04「收口豁免输入清单、红证绑定与配对权威 repair」

你是施工 worker（agy `gemini-4-neon-high`，high，工作区 `F:\codist`）。图纸 **DRW-0058 rev2**，T04 是新增 repair，T01 已受理；T02 已重绑 rev2 但**必须等 T04 受理后**才继续。

## 先读（按顺序）

1. `drawings/DRW-0058.md` 的 T04 块（D-15…D-31、C-09…C-11、`must_not`、`done_when`）。
2. `dispatch/M10/investigation-0058-t02-scope-result.md`（独立调查的逐项裁决与 rev2 最小方案）。
3. `dispatch/DRW-0058/T02/astra-r2.md`（R2-01…R2-16 原文）与 `blocked.md`。
4. 当前 WIP：`src/codist/{gate_pairing,gate_pairing_core,closure,closure_model,drawing_checks,plan_inputs,closure_policy,ledger_store,evidence_waiver,waiver_receipt_model}.py`、`tests/test_m10_gate_consistency.py`、`tests/test_closure_replay_basis.py`、`tests/test_milestone_close.py`、`tests/test_m10_waiver.py`。先 `git show --stat 93d35d70` 与 `git diff`，复述哪些是上轮 WIP、哪些要保留/重写。

## 目标

关闭 R2-01…R2-16，其中 **R2-10 是 T04 的主修复**；R2-12 公开策略同判；其余按调查裁决落入 T04 的写集。不要重跑 T02 的 `prompt.md`；T02 的 C-03…C-05 只作为回归。

## 关键要求

1. **R2-10（主）**：统一豁免签发/落账/正式 `_collect`/`confirm` 的输入树规则。含 `docs/closure/replay-basis/` 的合法豁免必须在签发、落账、消费、确认之间一致；保留摘要/时序核验强度；旧 `@3` 收据可读，新口径用 `@4` 并锁 fixture。改动限 `ledger_store._waiver_tree`、`evidence_waiver.py`、`closure.py`、`waiver_receipt_model.py`。
2. **R2-01…R2-09、R2-11…R2-16**：按调查裁决逐条修。重点：显式红步复跑不能被 `actual == expect` 跳过；无 basis 的已受理与从未受理必须区分；无 basis 红证要绑定受理截点、`kind=worker`、正式 `DoneEnvelope`（`ready_to_accept` 等终态）；code artifact 的 `rev` 按 code 合同核验，图纸 revision 单独从账本绑定；加载错误/收集错误不得当断言失败；pytest 参数化/unittest 多用例汇总不得算单例；路径别名消费键规范化；pytest 节点路径与 `unittest.__main__` 分类；C-05 必须在正式 `_collect` 暂存树执行；mtime 竞争纳入锁内复核；公开 `closure_policy` 委托同一配对权威；红/绿执行 ID 不能交叉复用；畸形 JSON 深度/数组不得中断整轮；`run.id` 非字符串先结构化拒绝；pytest 依赖隔离。
3. **新模块**：`gate_pairing_core.py`（domain ≤360）承载单例 runner/配对/消费内核；`closure_red_receipt.py`（service ≤240）承载受理截点、正式信封、有限读取、规范路径、锁前/锁内事实；`gate_pairing.py` 保留门面 ≤400，不得与 `closure_policy` 形成环。
4. **测试**：C-09 `tests.test_m10_waiver_archive.WaiverArchive.test_archive_manifest_through_closure`、C-10 `tests.test_m10_gate_hardening.Hardening.test_formal_staging_runs_c05`、C-11 `...test_public_policy_same_judgement` 必须新建并真实覆盖；另在 `tests/test_m10_gate_consistency.py` 补 R2-01…R2-15 回归；`tests/test_milestone_close.py` 拆空账本/已受理无基夹具；`tests/requirements-gate-pytest.txt` 只锁原生 pytest 测试依赖，标准库 C-03 不得 import pytest。
5. **行数**：`ledger_store ≤423`、`closure ≤1520`、`evidence_waiver ≤310`、`waiver_receipt_model` 净增 ≤0、`gate_pairing ≤400`、`gate_pairing_core ≤360`、`closure_red_receipt ≤240`、`closure_policy ≤400`、`closure_model ≤925`、`drawing_checks ≤2362`、`plan_inputs ≤172`、`test_m10_gate_consistency ≤2150`、`test_closure_replay_basis ≤300`、`test_milestone_close ≤400`、`test_m10_waiver_archive ≤300`、`test_m10_gate_hardening ≤400`。
6. **禁改**：`review*.py`、`worker.py`、`channel_adapter.py`、`process_tree.py`、`supervisor*.py`、`drawing*.py`；不新增事件类型/队列 schema；不改 `docs/closure/replay-basis/` 字节；不放宽 `evidence_waiver` 摘要。
7. 当前同树还有 0056/T02 的 `review_checks.py`/`doc_review.py`/`review_model.py` WIP，**不是你的写集**；`arch check` 的 `review_checks.py` 红是它的，不要修。

## 自证

- C-09/C-10/C-11 逐条 exit 0；T02 的 C-03/C-04/C-05 复跑 exit 0。
- `test_m10_gate_consistency`、`test_closure_replay_basis`、`test_closure_idempotent`、`test_m10_debt`、`test_gate_decoupling`、`test_milestone_close`、`test_m10_waiver` 全绿。
- `DRW-0054/0057/0058` `drawing check --stage full --now <实际>` pass；`arch check` 只允许既知 `review_checks.py` 红 + planned 告警；`git diff --check`=0；行数/净额逐项贴。
- 自评审：`python -X utf8 scripts/review.py --prompt-file dispatch/DRW-0058/T04/review-task-r1.md --out dispatch/DRW-0058/T04/astra-r1.md --model gpt-6.2-astra --effort high --timeout 2400`。
- `pass` 前只写 `blocked.md`；`pass` 后写 `report.md`（`STATUS: done`），逐条列 R2-01…16 关闭位置、C-09..C-11、行数、遗留。
- 不 commit、不改图纸/账本/PRD/ARCH/reviews；改动留工作树。
