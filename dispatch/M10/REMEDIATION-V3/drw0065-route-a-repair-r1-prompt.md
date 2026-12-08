# DRW-0065 路线 A 设计链修复 worker 提示词

你是 code worker，模型固定 `gpt-6.2-sol`，reasoning effort `high`。本班职责：按 agy 独立调查报告实施路线 A，消除多轮未收敛的结构性根因；不派工、不验收、不签字、不注册、不激活、不写 Git。

## 先读

1. 完整阅读 `AGENTS.md`、`docs/roles/WORKER.md`。
2. 完整阅读 `dispatch/M10/REMEDIATION-V3/drw0065-agy-investigation-r1.md`，尤其 §4–§7 的文件级计划与测试矩阵。
3. 完整阅读 `dispatch/DRW-0065/dry-run-prompt.md` 当前 66 份材料，以及 `.tmp/recovered_drw0065_dry_run_answer_r8.json`。
4. 完整阅读所有将修改的脚本、测试、图纸与官方契约；不得只凭本提示词改文件。

## 实施范围：严格按路线 A

### A1. 消除模型手抄 SHA-256 的随机失败

新增纯只读 `.tmp/read_drw0065_material.py`：
- 支持小文件批读与大文件按字节偏移分段读。
- 每段首行输出 `DRW0065_READ_RECEIPT {path,start,end,total,sha256}`，随后输出对应 UTF-8 文本。
- 不写任何文件，不运行测试，不调用网络。

修改 `.tmp/run_drw0065_dry_run.py`：
- 将 `scripts/review.py --out` 放在 OS `%TEMP%` 临时目录，绝不在干跑期间写仓内文件。
- 模型答卷的 `materials_read` 改为纯相对路径字符串数组；不再要求模型输出 64 位哈希。
- 宿主从临时 `.attempt1.log` 解析 `DRW0065_READ_RECEIPT`，逐份校验字节区间并集精确覆盖 `[0, bytes_len)`，每段 SHA-256 与宿主锁定材料字节匹配；漏读、空洞、伪造路径、哈希不符即拒绝。
- 宿主确定性把实读摘要与 66 份 `{path,bytes_len,sha256}` 写入 `dry-run-candidate-binding.json`。
- 保持官方 `dry_run.run` 成功返回后才写 sidecar/答卷，任何模型运行期间仓内写入仍零容忍。

修改 `.tmp/build_drw0065_dry_run_prompt.py`：
- 明确要求模型调用只读 helper 分段读完所有材料。
- JSON 示例与校验改为 `materials_read: ["AGENTS.md", ...]`，不再印 66×64 哈希让模型回抄。
- 仍要求 gaps/task_boundaries/criteria_map 完整。

### A2. 修复首钉评审 3 处雷区并闭合 G1

修改 `.tmp/build_drw0065_review_prompt.py` 与 `.tmp/run_drw0065_review.py`：
- 评审临时输出放 OS `%TEMP%`，不得在 `reviews/` 下生成 `.attempt*.log`。
- 启动前清理旧正式报告与旧绑定收据；失败不得留下可被误用的旧报告。
- 模型输出结构化 `dispatch/DRW-0065/review-answer.json`：包含 findings、conclusion、brief、rubric 图纸四问 `drawing-four#1–#4`、`ac_verdicts`（AC-238）、`materials_read` 纯路径数组、`full_prd_checked`；不手抄 64 位哈希与 214/240 个编号数组。
- 宿主校验实读收据 100% 覆盖、候选/prompt/sidecar/材料零漂移、模型结论合法后，确定性装配 `input.artifact`、`input.pins`、`input.materials` 与 PRD rev54 的全部 coverage，原子生成正式 `reviews/DRW-0065.rev1.review.json`。
- 正式报告必须通过 `review_schema`、`review_rubric.drawing_four` 与 `codist.review check --type drawing`。
- 原子生成 `dispatch/DRW-0065/review-binding-receipt.json`，绑定候选全文、drawing_hash、dry-run sidecar SHA、dry-run.md SHA、review prompt/answer/report SHA、bytes_len 与单调时间序 `dry_run_at <= started_at <= completed_at`。

修改 `.tmp/register_drw0065.py`：
- 新增并密封 `review-binding-receipt.json`；核验其所有哈希、bytes_len、时间序与当前 dry_facts/report/candidate 一致。
- `matching_prior_receipt()` 与 registration receipt 同步绑定 `dry_run_binding_sha256` 和 `review_binding_receipt_sha256`，恢复分支不得绕过。
- `validate_review_snapshot()` 增加官方 `review_rubric.drawing_four` 校验。
- `MATERIAL_PATHS` 纳入新的只读 helper；保持单一清单。

### A3. 闭合 G2：impact r2 → 宿主扫描

修改 `.tmp/check_drw0065_host_scan.py`：
- 新增 `--require-impact-r2`；bootstrap 正式扫描必须使用该参数，历史自测可不带。
- 单次读取 r2 原始字节作为绑定源，通过官方 `validate_v2_record_common`、`impact_cone.verify_record(require_head=True)`、`impact_cone.verify_content`。
- 要求 DRW-0065 rev1 已注册，且其 pin 已进入 `impact.cone.inputs`，`affected.drawings` 含 DRW-0065。
- 扫描前后复核账本头与 r2 字节零漂移。
- @3 记录写入 `impact_r2:{path,sha256,bytes_len,revision,cone_sha256,drawings}`。

修改 `.tmp/run_drw0065_bootstrap_with_snapshot.py`：
- 锁内单次读取 r2，核对扫描 `impact_r2` 与实时 r2 的结构化字段完全相等，并复核 cone.inputs 含 DRW-0065 rev1。
- 将 r2 的 bytes_len/cone_sha256 纳入稳定 preconditions，首跑与跨进程窄窗口重试共用。
- 保持批准 `.tmp/remediation_v3_bootstrap.py` 字节不变。

### A4. 打断循环哈希并更新图纸

修改 `drawings/DRW-0065.md`：
- 删除正文中 `.tmp/run_drw0065_bootstrap_with_snapshot.py` 与 `.tmp/register_drw0065.py` 的可变 SHA-256 字面量；保留批准 bootstrap SHA-256。
- 更正首图评审门中“旧版缺可重放 prior report”的口误：真实原因是官方 `doc_scope` 窄范围限制与未配置 `review.drawing` 通道。
- 同步 G1 收据、宿主实读装配、drawing-four 校验与 G2 的 r2→scan 绑定。
- 机器 forbidden 补入 `dispatch/DRW-0065/review-binding-receipt.json`、`dispatch/DRW-0065/review-answer.json`、`dispatch/DRW-0065/review-prompt.md`、`dispatch/DRW-0065/dry-run-candidate-binding.json`。

### A5. 测试与证据

按 agy 报告 §7.3 补齐离线测试，至少覆盖：
- 同字节旧报告早于最新干跑被拒；
- 缺失/篡改/时间倒置的 review binding 被拒；
- 注册恢复分支拒绝错误 dry-run/review binding；
- 实读回据漏文件、字节空洞、哈希错误被拒；纯路径答卷 + 完整实读收据可通过；
- 扫描缺 impact_r2、旧 r2、cone.inputs 未含 DRW-0065 被拒；
- 窄窗口重试篡改 r2/扫描被拒；
- 批准 bootstrap 哈希恒定。

更新 `dispatch/DRW-0065/dry-run-gap-closure.md`、`dispatch/M10/REMEDIATION-V3/status.md`、`docs/TODO.md`。最终重建 `dispatch/DRW-0065/upstream-evidence.json` 与 `dispatch/DRW-0065/dry-run-prompt.md`。

## 硬禁止

- 不修改 `src/**`、`scripts/**`、`tests/**`、`ledger/**`、`prd/**`、`arch/**`、`reviews/**`、`drawings/REGISTRY.json`、`drawings/DRW-0064.md`。
- 不修改 `.tmp/remediation_v3_bootstrap.py` 字节。
- 不运行官方干跑、首钉评审、注册、激活、派工或宿主全量扫描自测。
- 不写 Git。
- 不得手工伪造评审报告；正式报告只能由宿主确定性装配。

## 验证

至少执行：
1. 两份离线测试脚本全量 `-v`。
2. 所有修改 Python 文件 `ast.parse`。
3. 候选机器块解析、forbidden 无重复、新增路径命中。
4. 批准 bootstrap SHA-256 不变。
5. 最终材料清单、dry-run prompt、upstream evidence 文件事实逐项一致。
6. 检查未来评审/干跑临时输出路径均指向 OS `%TEMP%`，不会污染 `reviews/` 或在干跑期间写仓内。

## 最终报告

写入 `dispatch/M10/REMEDIATION-V3/drw0065-route-a-repair-r1.md`，包含逐项处置、实际文件、测试命令与结果、候选哈希、材料数量、尚未执行项。不得声称官方干跑或评审已通过。
