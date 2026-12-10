# DRW-0065 第二十一轮 Carbon 分块 stdin 评审宿主

你是 code worker，模型固定 `gpt-6.2-sol`，reasoning effort `high`。本班职责：修复 r20 Carbon 宿主的真实 stream 兼容缺陷，并把 PRD rev54 合法化 baseline 与 DRW-0065 首钉迁移到同一 Carbon 会话的 160 KB 分块 stream-json stdin。保持全部语义门、零写入、原始证据重放和作者独立性不降。不派工、不验收、不签字、不注册、不激活、不写 Git、不运行真实模型。

## 已确认的真实探针事实

1. r20 审计在 900 秒内顺序读取 39 段、261,069 字节，仍在持续进步但无终态；不能当审查通过。
2. agy 单条工具输出超过约 6.5 KiB 会从中间截断，因此 helper 的 8192 原始字节上限不得放宽。
3. agy 单条 stdin 提示词在约 187,649 字节处被 harness 截断；2,664,326 字节探针被模型检出 `PROMPT_TRUNCATED`。
4. `--input-format stream-json --output-format stream-json` 的 NDJSON 格式已实测可用：
   `{"event":"user","message":{"content":"..."}}`
   同一进程连续处理多行，所有轮次共享同一 `conversation_id`，上下文保留。
5. 58 份 PRD 材料（2,651,646 原始字节）按 UTF-8 安全边界分成 17 个不超过 160,038 字节的消息，加最终指令共 18 轮：634.672 秒完成，18 个 SUCCESS result，零工具调用，最终完整返回 `{"ok":true,"materials":58,"bytes":2651646}`。
6. r20 并行探针暴露两个宿主缺陷：真实终态 stream 含 `agent_response` 的 `text_delta` ACTIVE 事件及 `finish` step，r20 `tool_calls` 会拒绝；`result.response` 可能重复破损，而 `result.structured_output` 才是 schema 校验后的完整对象。

## 当前基线

- r20 候选 67,694 字节，SHA-256 `d7b194366ba73dd0c5bfd9892204a5f7998998f2689a1eadffe81ea5a368ceea`，`drawing_hash=354ae91f6aae438453c67cb57043775501826bbd153dc9a2244cb08e73425781`。
- 77 个批准材料路径唯一，缺件仍为合法化报告与 binding；117 条 forbidden；十二份作者日志。
- 真实 override、PRD baseline、上游证据/干跑提示词构建、官方干跑、首钉、注册、impact r2、bootstrap、督导派工和 Git 写入均未执行。
- 不得回退 r18/r19 的定义区间、模板理由拒绝、运行时源码闭包、receipt 单次读取、Windows 清理和 F-02。

## 必做

### 1. 修复 Carbon stream 终态兼容

- 允许一条 init、与输入消息数一致的多个 result、同一 conversation；允许 `user_input`、带 `text_delta` 的 `agent_response` ACTIVE/DONE、`finish` step。
- 仍拒绝重复 init/result、会话混用、错误模型/cwd/plan/always-proceed、非 SUCCESS 终态。
- 以最终 `result.structured_output` 作为模型答卷，绑定最终 `request_hash`；保存原始 `response` 与全部 terminal result 作为诊断和重放证据。不得再要求 `response` 与答卷逐字相等。
- JSON Schema 必须声明答卷实际顶层字段，确保 `structured_output` 保留完整评审对象；动态 `requirements`/`acceptance` 可为 object。chunk 轮只需 request_hash，最终轮必须含完整字段。

### 2. 实现分块 stream-json stdin 共享宿主

- 新宿主统一服务合法化 baseline 与首钉：`--input-format stream-json --output-format stream-json --model gemini-4-carbon-high --mode plan --sandbox --dangerously-skip-permissions`，不传 `--effort`。
- 将完整批准材料按 UTF-8 安全边界分块，每块内容不超过 160,000 字节；每行 NDJSON 精确为 `{"event":"user","message":{"content":"..."}}`。材料原始字节、顺序、路径、长度和 SHA-256 必须可从保存的 `input.ndjson` 完整重建。
- 每个 chunk 消息只要求确认接收、不做分析；最终消息放完整审查指令与 request_hash。最终答卷的 `materials_read` 必须列全部批准路径，宿主按 input.ndjson 的原始字节覆盖核验，不得把 chunk 确认当审查结论。
- 正式分块评审零工具调用：任何 tool step 均 fail closed。探针已证明全材料嵌入后 Carbon 不需工具。
- Windows Job 在恢复 CLI 前接管进程树；外层预算覆盖全部分块与最终轮。合法化 1800 秒；首钉改为 1800 秒（实测 2.65 MB/18 轮为 634 秒，4.25 MB 首钉需留足最终长答卷时间）。官方 neon 干跑仍 3600 秒、helper 8192，不改。
- 模型运行前后快照真实仓、官方排除的 dispatch/DRW-0065 与 ledger、临时工作区；宿主自身只在模型退出后写 attempt/正式产物。

### 3. 原始 attempt 与 binding

- attempt 至少保存：`input.ndjson`、`stream.jsonl`、`cli.log`、`stderr.log`、`execution.json`、`terminal.jsonl`、`answer.json`、可装配的 `report.json`。
- execution 保存完整 argv、stdin NDJSON SHA-256/bytes、消息数、退出码、预算、实测耗时与前后快照。stream-json 模式 CLI 的 `promptLength=0` 是正常值，不得伪造非零；改以 input.ndjson 摘要和逐消息摘要绑定。
- binding 升版，记录 `coverage_mode=stream-json-stdin`、input 摘要、消息数、逐消息 SHA-256、终态 result 摘要、最终 request_hash、零工具调用和审批材料覆盖。
- 注册时从密封原件重放 input/stream/terminal/answer/report，重建 binding；不得只信已发布 JSON。

### 4. 迁移合法化与首钉

- PRD baseline 保留 58 份材料、214 REQ/240 AC 定义区间、六问真实引用、零发现、官方报告校验和一次性 override 绑定。
- 首钉保留 drawing-four、AC-238、214/240 coverage、作者互异、Windows 报告密封和官方 `codist.review check`；干跑补充输入仍可嵌入最终消息或材料块，但须保持原字节和摘要。
- 移除 active path 中已失效的 Codex session adapter / `scripts/review.py` 运行时依赖；历史文件不得作为当前证据来源。
- 更新提示词构建器，明确分块 stdin、structured_output、零工具和最终 request_hash。

### 5. 候选、配置、作者链与测试

- 候选正文把 Carbon 合法化/首钉改为分块 stream-json stdin、160 KB、零工具、structured_output、1800 秒；官方干跑仍写 agy neon + helper 8192。
- 本班修改候选，必须把 `dispatch/M10/REMEDIATION-V3/drw0065-carbon-stream-r21.log` 作为第十三份作者日志加入 `AUTHOR_LOGS` 末尾、图级 forbidden、评审绑定和注册封装；重算正文 drawing_hash、全文 SHA、材料和 forbidden 数量。
- `.codist/agents.json` 的 review.code/review.prd 保持 agy/google/gemini-4-carbon-high/high；worker sol/neon 不改。
- 离线测试覆盖：多 result/text_delta/finish、structured_output 与破损 response、UTF-8 分块、160 KB 上限、NDJSON 逐消息绑定、零工具拒绝、CLI promptLength=0、input 覆盖、1800 秒 Job、零写入、失败原件保留、注册重放、材料/源码哈希、配置无 Astra。
- 运行五套现有测试及新增测试全量 `-v`、Python AST、候选解析、正文/机器 drawing_hash 一致、forbidden 唯一、十三份真实日志会话互异且命中 forbidden、材料路径唯一、批准 bootstrap 哈希不变、`codist.rules check`。
- 同步 `dispatch/M10/REMEDIATION-V3/status.md`，写 `dispatch/M10/REMEDIATION-V3/drw0065-carbon-stream-r21.md`，列真实探针依据、实现、测试、候选/材料摘要和未执行项。

## 硬边界

- 不修改批准 bootstrap 字节；SHA-256 必须仍为 `e574551f16fc280b76cf405144583ec9cf06f78925bca04db9fb9db2ab3b870c`。
- 不手改账本、注册表、历史评审报告；不伪造 Carbon 评审、binding 或结论。
- 不降低 P0/P1/P2、证据强度、修复范围、任务边界或验收标准。
- 除 Carbon 分块宿主、必要提示词/材料同步和第十三份作者日志自纳入外，不扩大 scope。
