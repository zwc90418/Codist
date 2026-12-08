# DRW-0065 第十七轮合法化与任务边界修复 worker 提示词

你是 code worker，模型固定 `gpt-6.2-sol`，reasoning effort `high`。本班职责：实现操作员已批准的 PRD rev54 一次性合法化宿主工具，修复首钉评审 F-02 任务边界混淆，并把本班日志纳入作者链；不派工、不验收、不签字、不注册、不激活、不写 Git。

## 操作员授权

操作员已明确选择 A 方案，并原话授权：“流程合规上面的事情都豁免，但影响修复方案的事情不能退让”。授权已记入 `dispatch/M10/operator-authorizations.md`，capability_ref 固定为 `operator@2026-12-06T19:36-05:00:v3-process-compliance-legalization#PRD-0001.rev54`。不得豁免任何 P0/P1/P2，不得降低证据强度。

## 已证实发现

- F-01（流程合规）：PRD rev54 已注册，但 r4/r5 与正式报告均为 delta，仓库没有同字节 baseline。操作员允许一条精确 scope 的一次性 `operator.override`，并在 DRW-0065 注册前补做已注册 rev54 原字节的全量 baseline 合法化评审。
- F-02（影响修复方案，必须修）：正式干跑把基线 PR、首钉密封、宿主扫描和 bootstrap 重试写入 T01 边界/判据，混淆 worker 与督导/宿主职责。候选机器块本身没有这些问题，但正文和干跑提示词需要更明确地隔离阶段门。

## 必做

### 1. 一次性 override 写入器

新建 `.tmp/append_prd_rev54_legalization_override.py`：

- 核对授权文件包含上述 capability_ref 和操作员原话。
- 核对 PRD rev54 已注册，工作稿 `prd/PRD-0001.md` 的 SHA-256/bytes_len 与注册快照一致。
- 若同 capability_ref/scope 的 override 已存在，幂等返回原事件，不重复追加。
- 通过官方 `Ledger.append` 追加 `operator.override`，actor 为 supervisor，object 为 `{kind:"prd", id:"PRD-0001", rev:54}`，payload 固定：
  - `capability_ref`: 上述授权串；
  - `reason`: 明确承认历史 delta 模式/顺序偏差、不修改 PRD 内容、不豁免任何发现、要求补做同字节全量 baseline 后才可继续 DRW-0065 注册；
  - `scope`: `{kind:"prd_review_legalization@1", prd_id:"PRD-0001", revision:54, drawing_id:"DRW-0065", drawing_revision:1, purpose:"one-time-post-registration-baseline-review"}`。
- 使用锁内 expected_head 精确提交，输出事件 seq/hash。不要手写账本。

### 2. PRD rev54 baseline 合法化评审宿主

新建 `.tmp/read_prd_rev54_material.py` 与 `.tmp/run_prd_rev54_baseline_legalization.py`：

- helper 使用独立前缀 `PRD54_READ_RECEIPT`，只读批准材料，单段和 batch 原始字节上限 8192，输出原始回执和正文。
- 批准材料至少包含：`prd/PRD-0001.md`、`prd/PRD-0001.rev54.json`、`reqdiscuss/codist/2026-12-06-remediation-v3.md`、`reqdiscuss/codist/coverage.json`、`reqdiscuss/codist/claims.json`、`docs/REMEDIATION-PLAN-V2.md`、`docs/REMEDIATION-EXECUTION-V3.md`、`dispatch/M10/operator-authorizations.md`、`arch/ARCH-0001.md`、`docs/plan.milestones.json`、`drawings/DRW-0065.md`、`dispatch/M10/REMEDIATION-V3/prd-review-r4.json`、`dispatch/M10/REMEDIATION-V3/prd-review-r5.json`、`reviews/PRD-0001.rev54.review.json`。允许按全量基线需要补充其它批准材料，但必须固定清单并绑定哈希。
- 提示词要求 Codex `gpt-6.2-astra/high` 对已注册 rev54 原字节做全量 baseline，覆盖 214 REQ/240 AC 和 PRD 六问；允许 JS `tools.exec_command`，但每个 helper 必须直接返回原始 `.output`，禁止 `load/store` 隐藏输出。
- 从 Codex session JSONL 的 `custom_tool_call_output` 提取原始 helper stdout，重建回执日志并验证 100% 覆盖；可参考 `.tmp/run_drw0065_review_session.py`，但 helper 路径和前缀独立。
- 模型答卷字段：`findings`、`conclusion`、`brief`、`rubric.questions`（六个 `prd-baseline#1`～`#6`）、`materials_read`、`requirements`、`acceptance`。逐项键必须精确等于 214/240；每项有 clear/conflict、非空 reason、批准材料内有效 path:line 证据。
- 宿主装配 `codist/review@2` 报告：`type=prd`、`mode=baseline`、`stage=已完工`，artifact 绑定 `prd/PRD-0001.md` 的 SHA-256/bytes_len，materials 绑定批准清单，coverage 含全部 214 REQ/240 AC，reviewer 记录真实 Codex session/read-only，rubric 含六问。
- 用 `review_schema.validate_report` 与 `review_rubric.prd_baseline` 校验；任何 finding 或覆盖/六问缺口都不得 pass。合法化预算设为 1800 秒，Windows Job 硬截止；不改变 DRW-0065 首钉的 900 秒预算。
- 发布到新路径 `reviews/PRD-0001.rev54.legalization-baseline.json`，不覆盖 r5；另存答卷与绑定收据到 `dispatch/M10/REMEDIATION-V3/`。失败也保留真实答卷/报告，不准伪造 pass。

### 3. 注册入口消费合法化证据

修改 `.tmp/register_drw0065.py`：

- 增加合法化 override capability_ref、scope 和报告路径常量。
- 将 `reviews/PRD-0001.rev54.legalization-baseline.json` 加入 `MATERIAL_PATHS`，材料总数从 67 改为 68，并同步候选正文。
- 注册前验证：override 事件精确存在且未被消费；合法化报告为 baseline、绑定已注册 rev54 原字节、覆盖 214/240、六问齐全、findings 为空、reviewer 独立；报告哈希进入批准清单。
- 不降低现有 DRW-0065 干跑、首钉、封装或注册门。

### 4. 修复 F-02 任务边界

- 在 `drawings/DRW-0065.md` 正文明确：T01 的 task_boundaries/criteria_map 只能从机器块派生；基线 PR、首钉评审、宿主保护扫描、bootstrap、督导派发/关图均为注册或激活阶段门，不属于 T01 worker 交付。
- 修改 `.tmp/build_drw0065_dry_run_prompt.py`：从机器块生成 `task_boundaries`/`criteria_map` 示例，并明确禁止把阶段门写入 T01 边界或判据。
- 将本班日志 `dispatch/M10/REMEDIATION-V3/drw0065-legalization-r17.log` 作为第九份作者日志加入 `AUTHOR_LOGS` 和图级 `forbidden`；候选正文作者链改为九份，所有数量表述同步。
- 候选保持未签字；先定稿机器块，再更新正文 drawing_hash。

### 5. 测试与记录

- 更新作者夹具为九个互异 workspace-write 会话，注册封装测试覆盖全部 `AUTHOR_LOGS`。
- 为 override 写入器、合法化报告校验、F-02 提示词派生和 session JSONL 回执提取补离线测试。
- 同步 `dispatch/M10/REMEDIATION-V3/status.md`，记录授权、F-01/F-02 处置和九份作者链。
- 运行两份现有离线测试全量 `-v`、新增测试、AST、候选解析、正文/机器哈希一致、forbidden 唯一性、九份真实日志会话互异和批准 bootstrap 哈希检查。
- 合法化报告尚不存在，暂不运行上游证据/干跑提示词构建器；由督导生成真实报告后再构建。

## 硬边界

- 不修改批准 bootstrap 字节；SHA-256 必须仍为 `e574551f16fc280b76cf405144583ec9cf06f78925bca04db9fb9db2ab3b870c`。
- 不运行 override 写入、真实 PRD 合法化评审、官方干跑、真实首钉评审、注册、impact r2、bootstrap、督导派工或 Git 写操作。
- 不手改账本、注册表、评审报告或历史报告；不得伪造合法化 baseline。
- 除上述合法化工具、F-02 修复和本班作者日志自纳入外，不扩大 scope。

## 报告

写入 `dispatch/M10/REMEDIATION-V3/drw0065-legalization-r17.md`，列出授权、F-01/F-02 处置、新增工具与测试、九份作者链、候选/材料摘要和未执行项。
