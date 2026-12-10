# DRW-0065 第十八轮合法化审计修复 worker 提示词

你是 code worker，模型固定 `gpt-6.2-sol`，reasoning effort `high`。本班职责：修复督导独立审计发现的合法化证据 P0/P1/P2，保持一次性授权语义和 F-02 已闭合边界；不派工、不验收、不签字、不注册、不激活、不写 Git。操作员要求“流程合规上面的事情都豁免，但影响修复方案的事情不能退让”，因此下列证据强度和实现问题必须修复，不得降低门禁。

## 当前状态

- r17 已交付一次性 override 写入器、PRD rev54 baseline 合法化宿主和 F-02 修复；四套离线测试已由督导复跑通过（110 项，109 通过、1 项 Windows symlink 权限跳过）。
- 独立审计发现 1 个 P0、4 个 P1、2 个 P2。真实 override 和真实 baseline 尚未执行，候选仍未签字。
- 当前候选 65,526 字节，SHA-256 `c1e0818dc2a7c6db0bf73fb2f4919078cfa284dd807d6a75ac39dcf46bd9ed2b`，`drawing_hash=e632a63d24ac221cc6ff6d0acb4bdacc6e02955441be30baa4f82a908584ee45`；68 份批准材料，唯一缺件为合法化报告；九份作者日志；114 条 forbidden。
- 督导已修正 `build_drw0065_upstream_evidence.py` 的九份作者链描述，并让 `build_drw0065_review_prompt_supplement.py` 从 `MATERIAL_PATHS` 派生数量；已清理旧空临时目录。

## 必做修复

### P0：逐项证据必须真实对应 REQ/AC，六问引用必须存在

- 修改 `.tmp/register_drw0065.py` 的 `checked_review_coverage` 或新增专用校验，令 baseline 合法化宿主对 214 REQ / 240 AC 的每项 evidence 至少包含一个直接 PRD 证据区间，且该区间实际包含对应 `req_id` / `ac_id`。不得再接受空白行、无关行、全项同一占位行。
- 保持首钉评审原有通用 evidence 规则；如新增参数，只对 PRD baseline 合法化启用直接 ID 绑定，避免无意改变 DRW 首钉契约。
- 六问 evidence 中的 REQ 必须存在于注册 snapshot 的 214 键集合；anchor 必须存在于实际 coverage/claims 锚点集合。不得接受 `REQ-999` 或不存在锚点。
- 检查每条 reason 非空且不能以统一占位文本冒充 454 项独立判断；至少拒绝完全相同的 reason/evidence 组合覆盖全部项目。不要用机械关键词替代语义审查，但宿主须能拦住审计给出的占位夹具。
- 新增离线负例：`REQ-999`、空白行、错误 ID 行、全项同线/同 reason、缺直接 PRD 证据；正例使用真实 PRD 中含对应 ID 的区间。

### P1-1：拒绝批准 helper 之外的 exec

- `.tmp/run_prd_rev54_baseline_legalization.py` 的 `reconstruct_receipts` 不得静默忽略非 helper 的 `exec/custom_tool_call`。
- 对评审会话建立显式工具 allowlist；任何非批准 helper 命令、隐藏输出包装或额外 exec 都必须失败。允许模型在 helper 参数失败后重试同一批准 helper，但重试也须可追踪。
- 补“合法完整回执 + 越界 exec”负例，证明投影不能洗掉越界读取。

### P1-2：绑定并重放原始 prompt、CLI、session 与终答

- baseline attempt 保存原始 prompt、完整 Codex CLI stdout、executor 诊断、原始 session JSONL、原始 helper 回执日志、答卷和装配报告。Windows 临时目录清理失败不得丢失证据或推翻已成功评审。
- binding 纳入上述原始文件的 SHA-256/bytes_len，以及合法化宿主实现文件哈希；至少包含 `append_prd_rev54_legalization_override.py`、`read_prd_rev54_material.py`、`run_prd_rev54_baseline_legalization.py`。
- 验证 `answer.json` 与原始 session 中模型最终答复原文逐字节/规范化后精确一致，不能只记录两个互不相关的哈希。先读取历史真实 Codex session 结构，按实际 `response_item` 字段实现，并补替换终答负例。
- 注册时从 attempt 密封重放原始 CLI/session/prompt，重新提取回执并重建报告；不能只信任宿主投影文件。完整 CLI 身份与原始 session 的 session id 必须一致。
- 使用 `ignore_cleanup_errors=True`，并在临时目录退出前复制完整 CLI/executor 日志；补清理异常不吞成功结果的测试。

### P1-3：合法化实现纳入批准材料和哈希绑定

- 将以下四份脚本加入 `.tmp/register_drw0065.py` 的 `MATERIAL_PATHS`：
  - `.tmp/append_prd_rev54_legalization_override.py`
  - `.tmp/read_prd_rev54_material.py`
  - `.tmp/run_prd_rev54_baseline_legalization.py`
  - `.tmp/test_prd_rev54_legalization.py`
- 材料总数从 68 改为 72；同步候选正文“强制通读材料”数量、所有当前生成提示词/证据中的动态数量。历史 r17 报告不要改写。
- 合法化 binding 的宿主实现哈希必须与上述批准材料字节一致；注册入口在密封材料后使用，不得让 live import 绕过字节绑定。若需要延迟导入，保持官方锁序和现有 fail-closed 语义。

### P2-1：注册恢复只读取一次 receipt

- `.tmp/register_drw0065.py` 恢复路径必须密封 receipt，并只用同一次读取的原始 bytes 做 JSON 校验和 SHA-256；删除校验后重新读取的 TOCTOU。
- 补篡改/替换负例，确保记录哈希与校验对象始终相同。

### P2-2：Git 可复现性交接

- 本班不写 Git。报告明确列出新增/修改的受跟踪候选文件和必须精确 force-add 的 `.tmp` 脚本、`.log` 原始作者日志，供督导在 PR 前处理。
- 不要把含机器路径的原始模型日志直接批量加入提交；只列清单和风险，督导决定精确入库策略。不得修改原始日志字节。

## F-02 与作者链

- 保持 T01 `task_boundaries`/`criteria_map` 只从机器块派生，阶段门不得写入 T01。
- 本班会修改候选，因此把本班原始日志 `dispatch/M10/REMEDIATION-V3/drw0065-legalization-audit-r18.log` 作为第十份作者日志加入 `AUTHOR_LOGS` 末尾、候选图级 forbidden、评审绑定与注册封装。候选正文作者链改为十份，所有当前数量表述同步。
- 作者夹具改为十个互异 workspace-write 会话，注册封装测试逐个覆盖全部 `AUTHOR_LOGS`。本班日志首部必须是真实 workspace-write 会话；不得伪造或改写日志。

## 测试与记录

- 更新 `.tmp/test_prd_rev54_legalization.py` 及必要夹具，覆盖全部审计问题；现有四套测试必须保持通过。
- 运行四套离线测试全量 `-v`、全部本轮 Python AST、候选解析、正文/机器 drawing_hash 一致、forbidden 数量/唯一性、十份真实日志会话互异且命中 forbidden、72 份材料路径唯一、批准 bootstrap 哈希不变。
- 不要运行上游证据/干跑提示词构建器；合法化报告尚不存在，由督导完成真实 baseline 后再构建。
- 同步 `dispatch/M10/REMEDIATION-V3/status.md`，记录审计发现、修复、十份作者链和待督导事项。
- 写入 `dispatch/M10/REMEDIATION-V3/drw0065-legalization-audit-r18.md`，列逐项修复、测试结果、候选/材料摘要、Git 入库清单和未执行项。

## 硬边界

- 不修改批准 bootstrap 字节；SHA-256 必须仍为 `e574551f16fc280b76cf405144583ec9cf06f78925bca04db9fb9db2ab3b870c`。
- 不运行 override 写入、真实 PRD baseline、官方干跑、真实首钉、注册、impact r2、bootstrap、督导派工或 Git 写操作。
- 不手改账本、注册表、历史评审报告；不伪造 baseline 或评审结论。
- 除本审计修复、F-02 保持和第十份作者日志自纳入外，不扩大 scope。
