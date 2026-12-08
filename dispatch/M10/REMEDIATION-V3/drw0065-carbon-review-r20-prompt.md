# DRW-0065 第二十轮评审通道切换至 agy carbon worker 提示词

你是 code worker，模型固定 `gpt-6.2-sol`，reasoning effort `high`。本班职责：把后续 PRD rev54 合法化 baseline 与 DRW-0065 首钉评审从 Codex GPT Astra 切换到操作员最新指定的 agy carbon/high，并保持证据强度、预算和门禁不降。不派工、不验收、不签字、不注册、不激活、不写 Git。

## 操作员最新指令

“后续的审查交给agy carbon，不再是gpt astra了”。此指令覆盖此前首钉和合法化使用 Codex `gpt-6.2-astra/high` 的安排。施工 worker 仍用 sol；官方干跑仍用 agy neon。

督导已做真实只读探针：

- 精确模型 `gemini-4-carbon-high` 可调用，`--mode plan --sandbox --dangerously-skip-permissions --output-format stream-json` 退出 0。
- stream 以单一 `init` 开始、单一 `result` 结束，init/result 带同一 `conversation_id`；init 含 `model`、`cwd`、`permission_mode=always-proceed`、`expanded_commands` 含 plan。
- CLI log 含 `promptLength=<n>`、model、terminal sandbox 与 plan 生效标记。
- 探针即使只被要求返回 JSON，仍调用了未批准的 `read_file`。因此 carbon 宿主必须拒绝任何非批准 helper 工具，不能静默忽略。

## 当前状态

- r19 已修复第二轮审计的 P0/P1：REQ/AC 定义区间、模板理由拒绝、九路径运行时源码闭包、合法化 binding 进入首钉材料。
- 当前候选 67,487 字节，SHA-256 `4b045ace40a42e3d71e674e621684dacc03ac3e4e0f6d3006469072e2608446c`，`drawing_hash=9e5ea9d6fbb70ac927c1b298a8a459c73edf7ff0dbcc3d21df09802063dfdeb0`；75 份材料，十一份作者日志，116 条 forbidden。
- 真实 override、baseline、干跑、首钉、注册均未执行。合法化报告和 binding 尚不存在。
- 不得回退 r18/r19 已闭合的证据校验、receipt 单次读取、Windows 清理和 F-02。

## 必做

### 1. 建立 carbon 原始 stream 证据宿主

- 可新增共享模块（例如 `.tmp/run_agy_review_evidence.py`），统一合法化 baseline 与首钉的 carbon 执行和原始证据校验；避免复制两套弱实现。
- 固定模型 `gemini-4-carbon-high`，不传 `--effort`；使用 plan、terminal sandbox、`--dangerously-skip-permissions`、stream-json、CLI log、仓外 OS TEMP。合法化外层预算 1800 秒，首钉外层预算 900 秒，Windows Job 在恢复进程前覆盖整树。
- 保留原始 `prompt.md`、`stream.jsonl`、`cli.log`、宿主执行记录、答卷、原始 helper 回执日志和装配报告。失败 attempt 也保留真实原件；成功才发布正式报告/binding。
- 绑定 prompt：提示词包含由宿主计算的 `request_hash`，使用 agy `--json-schema` 要求终态 JSON 必含该常量；宿主校验终态答案中的值。CLI log 的 `promptLength` 必须等于原提示词字节数；宿主执行记录保存完整 argv（含原提示词）与退出码并纳入 binding。
- stream 校验：唯一 init/result、同一 conversation、模型精确 carbon-high、cwd 为仓库、plan 与 always-proceed 标记齐备、终态 SUCCESS、response 与 answer 规范化后精确一致。
- 工具边界：只允许批准的只读 material helper 的 `run_command`。任何 `read_file`、其它工具、额外 exec、隐藏输出包装、未批准路径或超 8192 字节段都必须失败。失败 helper 可按 call/step 追踪后重试，但最终仍须 100% 覆盖。
- 实读回执继续核验原始区间、SHA-256、总长度、UTF-8 与完整覆盖；agy 终端可见文本规范化沿用现有规则。模型文本中的回执不算证据。
- 模型运行期间做零写入快照；至少覆盖官方 guard 排除的 dispatch 评审目录与 ledger，并保留官方 dry-run 双工作区检查语义。评审宿主自己只能在模型结束后写 attempt/报告。

### 2. 迁移 PRD rev54 合法化 baseline

- 将 `.tmp/run_prd_rev54_baseline_legalization.py` 的执行、身份和原始证据校验切换到 carbon stream；不再依赖 Codex session JSONL、`scripts/review.py` 或 Astra 身份。
- 保留 r19 的 214 REQ/240 AC 定义区间、六问真实引用、零发现、58 份 PRD 材料实读、1800 秒预算和官方报告校验。
- binding 升到能记录 carbon attempt 原件与 runtime 源码哈希的版本；注册时从密封原件重放 stream、回执、终答和报告。
- 失败不发布 pass；真实 baseline 仍须督导在 override 后执行。

### 3. 迁移 DRW-0065 首钉评审

- 将 `.tmp/run_drw0065_review.py` 的模型执行与原始证据适配切换到 carbon stream；报告装配、drawing-four、AC-238 判级、214/240 coverage、作者独立性、900 秒预算、Windows 密封和官方 review check 保持不变。
- 首钉答卷同样绑定 `request_hash`；宿主从原始 stream 验证 conversation、模型、plan/sandbox、工具边界、实读覆盖和终答。
- 移除 active path 中已失效的 Codex session adapter / `scripts/review.py` 运行时依赖；若保留历史文件，不能继续作为当前评审证据来源。
- 更新 `.tmp/build_drw0065_review_prompt.py` 和 supplement，明确 carbon 身份、request_hash、原始 stream 证据和合法化 binding 核验。

### 4. 材料、源码闭包与配置

- 更新 `MATERIAL_PATHS` 与 `LEGALIZATION_SOURCES`：移除不再使用的 Codex adapter/执行器，加入实际 carbon 共享宿主；所有当前评审运行时依赖都必须哈希绑定、密封并从已核对字节加载。
- 合法化 binding 继续作为固定首钉材料。材料总数由最终清单计算并同步候选正文、提示词和证据，不得保留旧数量。
- 更新 `.codist/agents.json` 的 `review.code` 与 `review.prd` 为 agy/google/carbon/high，确保官方督导后续评审不再走 Astra。不要改 worker sol/neon 配置。
- 候选正文和状态中所有“当前首钉/合法化使用 Codex Astra”的描述改为 carbon；历史轮次记录不要改写。

### 5. 作者链与测试

- 本班修改候选，必须把本班原始日志 `dispatch/M10/REMEDIATION-V3/drw0065-carbon-review-r20.log` 作为第十二份作者日志加入 `AUTHOR_LOGS` 末尾、图级 forbidden、评审绑定和注册封装；候选正文作者链改为十二份。
- 作者夹具改为十二份互异 workspace-write 会话，注册封装测试逐个覆盖。
- 离线测试覆盖：carbon init/result 身份、request_hash/promptLength/argv 绑定、非 helper 工具拒绝、失败重试、回执覆盖、终答替换、零写入、1800/900 预算、注册原件重放、材料/源码哈希、配置无 Astra。
- 可读取督导 carbon 探针的 OS TEMP 文件理解真实格式，但不得把探针当正式评审；测试不得调用真实模型。
- 运行四套现有测试及新增测试全量 `-v`、Python AST、候选解析、正文/机器 drawing_hash 一致、forbidden 数量/唯一性、十二份真实日志会话互异且命中 forbidden、材料路径唯一、批准 bootstrap 哈希不变、`codist.rules check`。
- 不要运行真实 override、baseline、上游证据/干跑提示词构建器、首钉、注册或 Git 写操作。
- 同步 `dispatch/M10/REMEDIATION-V3/status.md`，写入 `dispatch/M10/REMEDIATION-V3/drw0065-carbon-review-r20.md`，列迁移、测试、候选/材料摘要和未执行项。

## 硬边界

- 不修改批准 bootstrap 字节；SHA-256 必须仍为 `e574551f16fc280b76cf405144583ec9cf06f78925bca04db9fb9db2ab3b870c`。
- 不手改账本、注册表、历史评审报告；不伪造 carbon 评审、binding 或结论。
- 不降低 P0/P1/P2、证据强度、修复范围、任务边界或验收标准。
- 除 carbon 评审迁移、必要材料/配置同步和第十二份作者日志自纳入外，不扩大 scope。
