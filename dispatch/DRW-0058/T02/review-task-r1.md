# 代码评审：DRW-0058 rev1 / T02「红绿断言配对、编写期负例阻断与 replay-basis 退役」

你是独立只读代码评审者（`gpt-6.2-astra`，read-only，**不要运行测试套件、不要写盘**）。只读代码、图纸、调查、PRD 与测试，输出可复核结论。

## 权威对照

- `drawings/DRW-0058.md` 的 T02 块：C-03…C-05、D-08…D-14、`must_not`、`done_when`。
- `dispatch/M10/investigation-gate-consistency.md`：A3 判据以此为准（**不许退回运行时 test-id 采集 / `-c` 包装 / 模块名猜包含**）。
- `prd/PRD-0001.md` 的 REQ-195 / AC-221 c3/c4/c5。
- 写集：`src/codist/gate_pairing.py`（新）、`closure_model.py`、`drawing_checks.py`、`plan_inputs.py`、`closure.py`、`tests/test_m10_gate_consistency.py`、`tests/test_closure_replay_basis.py`。行数：`gate_pairing ≤400`、`closure_model ≤936`、`drawing_checks ≤2362`、`closure ≤1512`、`plan_inputs ≤172`。
- `review*.py`、`supervisor*.py`、`ledger_shapes.py`、`ledger_store.py` 禁改；不新增事件类型/队列 schema。

## 重点核查

1. **C-03 配对单位**：`pair_red_green` 是否只接受“同任务 + 同一窄断言 + 一次修前红 + 一次修后绿”；修前红是否由既有派发收据/`_verify_red_evidence` 证明，而不是 `red_refs` 或修后复跑倒推；跨任务、宽套件/模块集合、`discover`、多目标、过滤器、同红证据重复消费是否拒绝；`expect_code` 永久负例是否不会翻绿。
2. **C-04 编写期阻断**：`drawing_checks.run_checks`/`drawing.validate_machine` 是否对 @7 候选阻断：孤立 `intent=red` 无同任务同断言窄绿、宽套件冒充、`wiring[].negative` 指向修前红探针或未修整套件；合法红绿对/永久负例放行；@1–@6 历史图只读兼容；错误码是否为 `E_STEP_INTENT`。
3. **C-05 退役**：`plan_inputs.py` 的 `REPLAY_BASIS_*`/`read_replay_basis`/`_basis_str`/`apply_replay_basis` 是否真的删除（不是留死代码）；`closure._l1_inputs` 是否不再调用；`docs/closure/replay-basis/` 历史文件是否逐字节未动；收口是否只靠 `task.accepted.basis` + 两栏判定，失配是否 `E_MILESTONE_NOT_READY`。
4. **测试真实性**：C-03/C-04/C-05 是否走真实 `drawing_checks`/`closure_model`/`closure`，有没有用 mock 替代关键判定；是否保留 T01 的 AC-221 c1/c2 断言。
5. **写集/禁改/行数**：是否只改写集；`review_checks.py`/`doc_review.py`/`review_model.py` 是否零改动（那是 0056/T02 WIP）；行数是否在限内；`git diff --check`。
6. **A3 与历史**：A3 是否只服务于当前/未来受理，不追溯打红已注册 `DRW-0054/0055/0056/0057/0058/0059/0060` 的既有判定。

## 输出

1. 首行 `verdict: pass` 或 `verdict: fail`；有 P0/P1/P2 即 fail（P2 也请列出）。
2. `P0=N P1=N P2=N P3=N`。
3. Findings：`id | severity | file:line | 问题 | 可执行修法`；无则 0。
4. 单列“测试证据范围”，说明每条 C 的测试证明了什么、没证明什么。
5. 静态不可证的，明确写「静态不可证」，不要用代码形状冒充已证。
