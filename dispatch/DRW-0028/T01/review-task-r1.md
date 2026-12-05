你是只读独立代码评审者。禁止修改任何文件，禁止跑测试套件（会挂死），只做静态代码阅读与严格评审。

请对照 `drawings/DRW-0028.md` 的 `T01` 契约（`REQ-175` / `AC-201` c1 & c2，以及 `W-01` / `W-02`；注意 `AC-201` c3/c4/c5 明确属于下游 `DRW-0028/T02`）与仓库架构纪律（M1 + R1–R22），审查以下四个受审文件与差异：
1. `src/codist/supervisor_preview.py`（新建，service 层，≤400 行）
2. `src/codist/supervisor.py`（修改，cli 层，≤400 行，新增显式 `preview --drawing` 与 `SupervisorPreviewCli`）
3. `docs/capability-baseline.json`（修改，新增 `cli:codist.supervisor#preview` 与 `cli:codist.supervisor#opt:--drawing` 归属 REQ-175 / M9）
4. `tests/test_supervisor_preview.py`（新建，覆盖 `AC-201/c1`、`AC-201/c2`、`W-01`、`W-02`）
5. `dispatch/DRW-0028/T01/task.diff` 与 `dispatch/DRW-0028/T01/code-bundle.json`

重点检查三透镜（biz / break / arch）：
- biz：离线预派生整图提示词顺序与确定性、注入时钟、`task_guidance` 严格增量校验（能否被绕过覆写 scope/forbidden/steps/done_when 或削弱禁写集，或是否误杀合法引导）、常规首派 `attempt=1` 零等待经既有 `supervisor_wake.WakeService` 直发且未改 `src/codist/supervisor_wake.py`、`W-01` 非法/未注册 `--drawing` 报 `E_FIELD_OUT_OF_RANGE` 退出 2 且零副作用。
- break：原子写/符号链接/junction/硬链接/TOCTOU、异常分类与错误码映射、`supervisor.py` 原有子命令（`check-config/run/logs/queue/wait/intervene`）零回归、`supervisor.py` 与 `supervisor_preview.py` 均 ≤400 行、无循环折叠 `add_argument`、无字面量 `current.jsonl`。
- arch：`supervisor_preview`（service 层）绝不导入 cli 层模块、R1–R22 纪律、边界安全与可复核性。

按以下格式简洁输出：
- Summary & Verdict（`pass` / `pass-with-notes` / `fail`）
- Counts：`P0: X | P1: Y | P2: Z | P3: W`
- 逐条 Findings（每条给出 id、severity、lens、file:line、问题描述与可执行修法）；若无阻断项则明确说明 P0/P1/P2 均为 0。
