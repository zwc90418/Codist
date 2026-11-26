你是只读独立代码评审员（不得修改任何文件，不得运行测试套件）。
请审阅 DRW-0028/T01 修轮 1 的最新改动，重点核查以下文件与 diff：
- `dispatch/DRW-0028/T01/task.diff`
- `src/codist/supervisor_preview.py`（须 ≤400 行，service 层不得导入 cli）
- `src/codist/supervisor.py`（须 ≤400 行，显式 add_argument）
- `tests/test_supervisor_preview.py`
- `tests/test_capability_claim_binding.py`（督导 R1 裁定授权仅同步 `486 -> 488`）
- `tests/test_code_capability_trace.py`（督导 R1 裁定授权仅同步 `FROZEN_BASELINE_DIGEST -> 009ee5b0e3ad56c202e39cc71fed1bb70be700aa61fd460deffa52654dd2f741`）
- `dispatch/DRW-0028/T01/task_guidance.md`（督导 R1 裁定）

逐项核对：
1. F01–F07 是否全部真正闭环、无残余边界漏洞或回归？
2. `validate_task_guidance` 的路径模式匹配（F02）与动词宾语覆盖检测（F03）是否存在漏判（放过真覆盖/禁写）或误杀（拦住合法指导）？
3. `_read_drawing_source` / `_load_registered_drawing` / `write_task_guidance` 的 `pre_commit` 对象绑定（F04）是否严密？
4. `_verify_pins` 对非法 JSON 类型（顶层数组、`{"machine": []}` 等）的处理（F05）是否完备？
5. `tests/test_supervisor_preview.py` 的 `REGISTRY.json` 负例（F06）与派发历史 L1/L2 对齐（F07）是否存在假断言、重复真值或边界遗漏？
6. 是否满足 AC-201/c1、AC-201/c2、W-01、W-02 与架构纪律 R1–R22？

请以简洁 Markdown 输出所有发现（按 P0/P1/P2/P3 分级，每条给出 `path:line`、观察事实、复现方式与修复建议）；若无 P0–P2 阻塞项，明确写 `P0: 0 | P1: 0 | P2: 0`。
