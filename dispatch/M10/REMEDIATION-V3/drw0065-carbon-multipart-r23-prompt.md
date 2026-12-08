# DRW-0065 第二十三轮 Carbon 多部分终审

你是 code worker，模型固定 `gpt-6.2-sol`，reasoning effort `high`。本班职责：修复正式 PRD baseline 暴露的 Carbon 单轮 65,536 输出/思考 token 上限问题，把同一会话的 214 REQ/240 AC 终审拆成受控多部分，并由宿主确定性合并正式答卷。保持 r18–r22 全部证据门、原始材料、零工具、行号视图、作者独立性和修复范围不降。不派工、不验收、不签字、不注册、不激活、不写 Git、不运行真实模型。

## 已发生的真实失败

- 一次性 override 已存在：seq 2024，hash `5faa64aada022843faf2b4d3853033acb829faee4850a07aabb8ccccde404304`。不要重复追加。
- 正式 baseline attempt：`dispatch/M10/REMEDIATION-V3/prd-rev54-legalization-13a6a9a0671a451fa1fd4af86a8017ba/`。
- 17 个材料 chunk 全部成功，零工具；最终审查轮 `step_index=55` 单独运行 1,074.9528676 秒，usage 为 input 8,053、output 65,536、thinking 63,857、cache_read 486,407，随后 `error_message`，无最终 result/answer。
- 外层 1800 秒到期，未发布 `reviews/PRD-0001.rev54.legalization-baseline.json` 或 `dispatch/M10/REMEDIATION-V3/prd-rev54-legalization-binding.json`；override 未被消费。
- 这是单轮输出/思考上限，不是材料覆盖或工具门失败。不得伪造终态、不得把失败 attempt 当 baseline、不得删除原件。

## 必做

### 1. 同一会话多部分终审

- 保留 160,000 UTF-8 字节材料分块、唯一 init、逐消息 SUCCESS result、同一 conversation、零工具、input.ndjson/terminal.jsonl 和行号补充视图。
- 材料轮之后，把终审拆成 5 个受控 review part 消息；每条消息单独成轮，由模型只输出该轮分配项。
-  deterministic 分配全部 214 REQ 与 240 AC，建议 requirements 3 段、acceptance 2 段；每段不超过约 120 项。宿主必须从注册 PRD 键集派生并绑定每段精确键集。
- 每个 review part 的 structured_output 字段恰为：`request_hash`、`part_index`、`materials_read`、`requirements`、`acceptance`；最后一个 part 额外包含 `findings`、`conclusion`、`brief`、`rubric`。chunk 轮仍只含 `request_hash`。
- `part_index` 必须纳入共享 JSON Schema；正式答卷由宿主移除 `part_index` 后装配为原八字段对象。宿主按 part 顺序合并 requirements/acceptance，拒绝跨段重复、缺段、越界键、materials_read 不一致和早段混入最终元数据。
- 每个 part 的 request_hash 绑定该部分指令与全部前序消息摘要；最终正式答卷 request_hash 使用最后一部分的值。binding 记录全部 part 消息与 structured_output 摘要、正式合并答卷摘要和 part 数。
- 新增 `review-parts.jsonl` 原始 attempt 原件；`answer.json` 保存宿主确定性合并后的正式答卷。replay 必须从密封 input/stream/terminal/review-parts 重建同样合并结果。

### 2. 迁移 baseline 与首钉

- PRD baseline 使用 5 部分终审；保留 58 份材料、214/240 定义区间、六问真实引用、零发现、官方报告校验和 override 绑定。
- 首钉使用同一多部分机制；保留 drawing-four、AC-238 判级、214/240 coverage、作者互异、Windows 报告密封和官方 `codist.review check`。最终 part 产出 drawing-four/AC-238 rubric，前面的 part 只产出分配的逐项判断。
- 三个干跑补充文件与两份行号视图继续作为 supplements；materials_read 仍只列批准材料。
- 更新提示词构建器，明确 5 部分、每段键集、最终元数据只在最后部分、宿主合并和禁止工具。

### 3. 预算与 attempt 合同

- PRD baseline 外层预算改为 3600 秒；首钉外层预算改为 5400 秒，覆盖材料轮、5 个审查轮和宿主重放。官方 neon 干跑仍为 3600 秒和 8192 helper。
- ATTEMPT_FILES 增加 `review-parts.jsonl`，当前应为九件：input.ndjson、stream.jsonl、cli.log、stderr.log、execution.json、terminal.jsonl、review-parts.jsonl、answer.json、report.json。
- binding 升版并记录多部分合同；注册从密封原件重放全部部分并重建 binding。

### 4. 候选、配置、作者链与测试

- 候选 §2/§3/§5 更新为 5 部分同会话终审、宿主确定性合并、baseline 3600 秒、首钉 5400 秒、九件 attempt 原件；官方干跑合同不变。
- 本班修改候选，必须把 `dispatch/M10/REMEDIATION-V3/drw0065-carbon-multipart-r23.log` 作为第十五份作者日志加入 `AUTHOR_LOGS` 末尾、图级 forbidden、评审绑定和注册封装；重算正文 drawing_hash、全文 SHA、forbidden 数量。
- `.codist/agents.json` review.code/review.prd 保持 agy/google/gemini-4-carbon-high/high；worker sol/neon 不改。
- 离线测试覆盖：5 部分键集分配、每段字段精确、part_index、request_hash 链、重复/越界/缺段拒绝、最终元数据隔离、宿主合并、review-parts 原件、binding/注册重放、3600/5400 Job、零工具、零写入、行号视图和候选当前口径。
- 运行五套现有测试及新增测试全量 `-v`、Python AST、候选解析、正文/机器 drawing_hash 一致、forbidden 唯一、十五份真实日志会话互异且命中 forbidden、材料路径唯一、批准 bootstrap 哈希不变、`codist.rules check`、`codist.ledger verify --full`。
- 同步 `dispatch/M10/REMEDIATION-V3/status.md`，写 `dispatch/M10/REMEDIATION-V3/drw0065-carbon-multipart-r23.md`，列真实失败证据、多部分实现、测试、候选/材料摘要和未执行项。

## 硬边界

- 不修改批准 bootstrap 字节；SHA-256 必须仍为 `e574551f16fc280b76cf405144583ec9cf06f78925bca04db9fb9db2ab3b870c`。
- 不重复追加 override，不手改账本、注册表、历史评审报告；不伪造 Carbon 评审、binding 或结论。
- 不降低 P0/P1/P2、证据强度、修复范围、任务边界或验收标准。
- 除多部分终审、必要预算/提示词/材料同步和第十五份作者日志自纳入外，不扩大 scope。
