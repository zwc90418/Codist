# 施工：DRW-0058 / T01「门禁一致性 A1+A2：受理钉 basis + 收口两栏」

你是施工 worker（agy `gemini-4-neon-high`，high，工作区 `F:\codist`）。图纸 **DRW-0058 rev1 已注册**（`drawing_hash e69a3119…`），本任务已激活（见 `dispatch/DRW-0058/T01/prompt.md` 生成后账本 seq）。

## 要做的事（一句话）

新建 domain 纯函数模块 `src/codist/closure_policy.py`，把「受理时钉规则版本（`task.accepted.basis`）」与「收口按 `policy_id` 选纯判定函数、输出历史/当前两栏」做成单一权威，并薄接线到 `ledger_shapes`/`ledger_core`/`submit`/`closure_model`/`closure`。

## 先读（只读）

1. `drawings/DRW-0058.md` 的 **T01** 块：`D-01…D-07`、2 个 step（C-01、C-02）与 `must_not`、`done_when`。逐字按它做。
2. 散文 `dispatch/DRW-0058/DRW-0058.rev1.md` §T01 与 §回填与退役计划。
3. `prd/PRD-0001.md` 里 `REQ-195` 与 `AC-221` 原文（c1/c2 是本任务；c3/c4/c5 属 T02）。
4. 现状：`src/codist/closure.py`、`closure_model.py`、`submit.py`、`ledger_shapes.py`、`ledger_core.py`；`tests/test_closure_replay_basis.py`。

## 关键约束（违反就退工）

1. **纯函数**：`closure_policy.py` 不读盘、不写事件、不 import `service`/`cli`/`io`（domain 层）；只做规则版本闭集、`basis` 形状校验、两栏判定。
2. **加性**：`task.accepted` 只**新增可选** `basis=dict`，既有必填/可选键与历史无 `basis` 事件的可读性不变；`basis` 结构固定 `{policy_id, drawing_rev, drawing_hash, dispatch_id, receipt_sha256, red_refs[]}`；未知 `policy_id` fail-closed。
3. **不改语义**：不改 code 三栏（verified / 性质豁免 / R1 限期例外）、不改 `exits[]`、不改历史 `legacy_evidence_digest`；两栏是**并列新增**输出，不是替换。
4. **行数硬顶**（rev67 基线 = 实测，净增已登记额度）：`closure.py` ≤1513、`closure_model.py` ≤936、`ledger_core.py` ≤1106、`submit.py` ≤726、`ledger_shapes.py` ≤605、`closure_policy.py` 新建 ≤400。超了停手报数，不要压行。
5. 不新增事件类型、不写账本、不写 `arch/**`/`prd/**`/`drawings/**`/`reviews/**`/`dispatch/**`、不动并行图写集（`src/codist/review*.py`、`src/codist/supervisor_*.py`）。

## 要新建的测试

`tests/test_m10_gate_consistency.py`，类 `GateConsistency`，本任务两个方法名**逐字**：

- `test_acceptance_pins_basis`：受理构造钉入 `basis`（六个键、64 位十六进制、已知 policy/code 闭集），畸形/未知策略以 `E_LEDGER_SCHEMA` 拒绝；历史无 `basis` 事件仍可读。
- `test_closure_two_columns`：同一棵树按 `policy_id` 输出「历史（受理时钉的版本）」与「当前（`CURRENT_POLICY_ID`）」两栏，两栏都出现在 JSON 与文本报告；旧三栏与旧摘要保留。

离线、临时根、注入时钟；不要 mock 掉判定本身。

## 写集

`src/codist/closure_policy.py`（新）、`src/codist/closure.py`、`src/codist/closure_model.py`、`src/codist/ledger_shapes.py`、`src/codist/ledger_core.py`、`src/codist/submit.py`、`tests/test_m10_gate_consistency.py`（新）、`dispatch/DRW-0058/T01/**`。

## 必须自证（命令 + 退出码 + 输出贴进 report）

```
py -X utf8 -m unittest tests.test_m10_gate_consistency.GateConsistency.test_acceptance_pins_basis   # C-01 -> 0
py -X utf8 -m unittest tests.test_m10_gate_consistency.GateConsistency.test_closure_two_columns       # C-02 -> 0
py -X utf8 -m unittest tests.test_closure_replay_basis                                                 # 回归 -> 0
py -X utf8 -m unittest tests.test_closure_idempotent                                                   # 回归 -> 0
py -X utf8 -m unittest tests.test_event_payload_shapes                                                 # 回归 -> 0
py -X utf8 -m unittest tests.test_submit_review_report                                                 # 回归 -> 0
py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .                                             # -> 0
(Get-Content src/codist/closure.py).Count; (Get-Content src/codist/closure_model.py).Count; (Get-Content src/codist/closure_policy.py).Count
git diff --check
```

## 停止线

- 写集外文件 → 停手。
- 行数超顶 → 停手报数。
- 需要改既有 AC-221 断言或删旧三栏才能绿 → 停手（那是收窄验收）。

## 评审与回执

- 自评审（只读、不跑测试套件）：
  `py -X utf8 scripts/review.py --prompt-file dispatch/DRW-0058/T01/review-task-r1.md --out dispatch/DRW-0058/T01/astra-r1.md --model gpt-6.2-astra --effort high --timeout 2400`
- `verdict: pass` 之前只写 `dispatch/DRW-0058/T01/blocked.md`（首行 `STATUS: blocked`）。
- 回执 `dispatch/DRW-0058/T01/report.md`：首行 `STATUS: done`；①结论 ②`basis` 六键与两栏的输出样例 ③C-01/C-02 与四组回归的退出码 ④六个文件实测行数 ⑤剩余风险。
- 不要写账本、不要改图纸、不要 git commit。
