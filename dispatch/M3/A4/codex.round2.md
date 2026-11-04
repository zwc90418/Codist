P0=0 / P1=2 / P2=0

[P1] `arch/ARCH-0001.md:189,372,1221`：V12/`current_state` 引用 `arch_evidence.py:46`，该行只是行号错误的 finding，不支持“直接读盘” → 改引实际读取行 `arch_evidence.py:49` 或 registry 加载行 `:61`。

[P1] `arch/ARCH-0001.md:1162-1175`：以路线图行号证明 `flow_model/flow/dispatch/note/evaluate`“尚未实现”，路线图只能证明计划/缺口存在 → 将现状断言收窄为“已列入 B2–B5 计划并延期”，实现状态放在目标态/缺口段。

模块 67+5 覆盖、表格与机器块一致，组件/层及 allowlist、`arch@2`/PRD rev17 hash、驱动优先级与 ADR/棘轮均通过核对。`arch check` exit 0；25 个无临时目录依赖的 ARCH 测试通过，其他测试因环境无可用临时目录而无法运行。

存在阻断项：上述 2 个 P1，注册前需修复。