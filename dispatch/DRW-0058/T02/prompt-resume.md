# DRW-0058/T02 续跑说明（当前树含未受理 WIP）

先完整读 `dispatch/DRW-0058/T02/prompt.md`（合同本体）。本文件只补换机后的现场事实，不改变合同。

## 现场

- `HEAD` 已含 `93d35d70`「WIP（未受理）：三条施工线停机快照」：其中的 `gate_pairing.py`、`closure.py`、`closure_model.py`、`drawing_checks.py`、`plan_inputs.py`、`tests/test_m10_gate_consistency.py`、`tests/test_closure_replay_basis.py` 是 **0058/T02 第 1 轮未受理 WIP**，不是已验收起点。
- 同一提交里还有 **0056/T02** 的 WIP：`doc_review.py`、`review_checks.py`、`review_model.py`。**不在你的写集**，一行都不要改；`arch check` 的 `review_checks.py 1817→1893` 红是这条线的，不是你的。
- `src/codist/supervisor_bundle_state.py` 属已受理的 `DRW-0059/T04`，不要改。
- 当前工作树干净；WIP 已固化在 HEAD 里，不能靠 `git status` 看。先 `git show --stat 93d35d70`，再逐文件读现状，向报告复述“哪些已存在、哪些是半成品、你准备复用/重写什么”。

## 执行

1. 先跑 `python -X utf8 -m unittest tests.test_m10_gate_consistency` 和 `tests.test_closure_replay_basis`，把现有红/绿记下来；不要假设从零开始。
2. 按 `prompt.md` 的 A3/A4/A6 判据补齐/修正；保留已有可用实现，删掉与调查结论冲突的运行时 test-id 采集、`-c` 包装、模块名猜包含。
3. 自证：C-03/C-04/C-05 逐条 exit 0；全量 `test_m10_gate_consistency`、`test_closure_replay_basis`、`test_closure_idempotent`、`test_m10_debt`、`test_gate_decoupling`；`drawing check` 三张图（0054/0057/0058）`--stage full`；`arch check` 只允许 `review_checks.py` 既知红 + planned 告警；行数按合同；`git diff --check`=0。
4. 自评审：`python -X utf8 scripts/review.py --prompt-file dispatch/DRW-0058/T02/review-task-r1.md --out dispatch/DRW-0058/T02/astra-r1.md --model gpt-6.2-astra --effort high --timeout 2400`。
5. `pass` 前只写 `blocked.md`；`pass` 后写 `report.md`（首行 `STATUS: done`），逐条列 C-03..C-05、A3 配对键、A4 不追溯、A6 删除清单、三张图 check、行数、剩余风险。
6. 不 commit、不改图纸/账本/PRD/ARCH/reviews；改动留工作树。
