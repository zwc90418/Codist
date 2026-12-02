# 只读代码自评审：DRW-0056 / T01（抽取共享只读传输）

你是独立只读代码评审者。请对 `F:\codist` 工作区中 DRW-0056 / T01 的实现与测试做严格的静态代码与契约评审。

## 硬约束（必须遵守）

1. **只读**：严禁修改任何文件、账本、图纸、ARCH 或执行任何 Git 写操作。
2. **禁止运行测试套件**：严禁运行 `unittest` / `pytest` / `codist.arch` 或任何会启动子进程跑测试的命令（评审环境运行测试会挂死）。仅可读取文件与运行只读 `git diff` / `git status` 检查改动。
3. **只审 T01 范围**：不要求 T02（`doc_review.py`）或 T03（`review.py` CLI 接线与注册门）的内容在 T01 出现；区分「T01 应解决的缺陷」与「明确归属 T02/T03 的后续工作」。

## 必读材料

1. `drawings/DRW-0056.md`（T01 块：D-01…D-03、C-01…C-04、X-01…X-04、`done_when`、`must_not`、`declarations`）
2. `dispatch/DRW-0056/T01/prompt.md` 与 `dispatch/DRW-0056/T01/prompt-continue.md`
3. 写集产物：
   - `src/codist/review_transport.py`（新建，244 行）
   - `src/codist/review_channel.py`（修改，1402→1361 行，净减 41 行；请结合 `git diff -- src/codist/review_channel.py` 对照原实现）
   - `tests/test_doc_review_run.py`（新建，392 行）
4. 只读对照接缝：
   - `src/codist/review.py`（核对零改动及 `review_once` 调用面）
   - `src/codist/channel_adapter.py`、`src/codist/review_lenses.py`（对照 `execute`、`ExecRequest`、`read_channel_outputs`、`read_bounded_file`、`readonly_group` 等接缝）
   - `arch/ARCH-0001.md`（核对 `review_transport` 归属 `io` 层、依赖方向无越层无环）

## 现场已跑通的门禁摘要（供核对上下文，勿重跑）

- `py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .` → 退出码 0（ARCH rev68 已注册 `review_transport` 为 `io`/`existing`）
- `py -X utf8 -m codist.arch headroom --root .` → 退出码 0（`review_channel.py: 1361 remaining: 0`，`review_transport.py: 244`，`review.py: 2090 remaining: 0`）
- C-01…C-04（`tests.test_doc_review_run.DocReviewRun.*`）→ 4/4 退出码 0
- 回归 1（`tests.test_review_channel tests.test_review_run_path`）→ 48 项全过，退出码 0
- 回归 2（`tests.test_review_bridge`）→ 28 项全过，退出码 0
- 回归 3（`tests.test_m10_dispatch_wiring tests.test_review_debt_dispute_atomic`）→ 50 项全过，退出码 0

## 评审维度

1. **共享循环与行为等价（code 路径无回归）**：
   - `review_channel.py` 是否真正迁出选组/只读执行/回退/限量读取循环到 `review_transport.py`，不存在两套并行执行循环？
   - `review_once` 的返回值、异常类型/错误码/路径（`LensError(E_FIELD_MISSING, "/lenses", ...)`）、`probe_result` 原地更新（`initial_group_index`、`initial_group`、`actual_group_index`、`actual_group`、`fallback`、`fallback_probes`）、`pure_fixture` 截断、回退探针、`stderr` 日志与 `_readonly_proof` 导出是否与改动前完全等价？
   - `review.py` 是否零改动，顶层 `exits[]` 业务语义、code 三栏契约与既有 rubric 是否未受影响？
2. **中性只读传输契约（REQ-207 / AC-233 / D-01）**：
   - `review_transport.py` 是否与代码三栏/文档判据解耦，仅接收 `prompt`（`str | Callable[[str, str], str]`）与 `decode` 回调？
   - 是否严格校验只读凭据（`readonly_proof`）并在每次执行构造 `read_only=True` 的请求？
   - 限量读取（`max_bytes`）是否在通道读取与进 `decode` 回调之前均严格兜底？
   - 每次真实执行是否按顺序记录 `TransportAttempt`（含 `attempt`、`group_index`、`channel`、`provider`、`model`、`effort`、`read_only`、`request_hash`、`receipt_hash`、`terminal`、`exit_code`、`ok`、`answer_sha256`、`reason`），且无退出码（如启动失败/超时/非 int）时严格记 `None`/`null` 绝不补 0？
   - 探针与真实执行是否分离（仅探针不会产生执行尝试或答卷证据；回退探针失败不伪造执行记录）？
   - 边界与异常场景是否有隐患（例如非法入参、`execute` 行为、超限字节、候选顺序、`bool` 混入 `exit_code`、路径穿越等）？
3. **架构纪律（M1 + R1–R22）与写集预算**：
   - `review_transport.py` 归属 `io` 层，是否不 import `service`/`cli`/`adapter`/`agent`，不反向 import `review_channel`，无环？
   - 行数与预算：`review_channel.py` 1402→1361（净减 41，落在目标 1352–1377）；`review_transport.py` 244 行（≤400 硬顶）；`review.py` 0 改动。
   - `declarations.authority_of`（`review_channel#readonly_transport`）是否已提供中性共享入口？
4. **测试质量与诚实性（D-03 / C-01…C-04）**：
   - `tests/test_doc_review_run.py` 四个方法名是否与图纸逐字一致？
   - 是否只通过原生 `ChannelAdapter(runner=...)` 接缝离线验证且禁 socket？
   - 断言是否扎实、有无假绿、是否诚实标注「传输前置，端到端由 T03 验证」而非冒充四类端到端已审？

## 输出格式要求

请严格包含以下结构（供后续收口核对）：

1. 首段给出明确结论行：`verdict: pass` 或 `verdict: fail`（存在任何 P0 或 P1 必须判 `fail`；无 P0/P1 且 P2 可接受或为 0 时按严重度说明并给出明确 verdict）。
2. 按 **P0 / P1 / P2 / P3** 分级逐条列出 finding，每条写明：`file:line`、问题事实与影响、最小修法（对应级别无问题写「无」）。
3. 逐条核对 C-01…C-04、D-01…D-03 与 `must_not` 的符合情况。
4. 末尾给出计数汇总行：`P0=<n>, P1=<n>, P2=<n>, P3=<n>` 以及 `verdict: pass` 或 `verdict: fail`。
