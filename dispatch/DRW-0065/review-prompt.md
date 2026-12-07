你是 agy gemini-4-carbon-high 独立只读 drawing reviewer，运行于 plan 和 terminal sandbox。对 drawings/DRW-0065.md 未签字候选做首钉全量评审。禁止写仓、运行测试、注册、激活、派工。按每轮键集输出评审部分，宿主合并至 dispatch/DRW-0065/review-answer.json 并装配正式报告。

只读核对 dispatch/DRW-0065/dry-run-candidate-binding.json、正式 dry-run.md 及干跑答卷，确认绑定当前候选和材料清单。
dry_run_binding_sha256: bb6fa2c6549baa4efcfd690c3429264645c03699069b379b8d95dd36355ff3b4

同一个 Carbon 会话已通过 stream-json stdin 收到分块材料，每条消息的 UTF-8 内容上限为 160,000 字节。前序材料块只用于确认接收。现在通读全部 77 份批准材料和标明的原字节干跑补充输入。全程禁止工具调用。
材料轮结束后，在同一会话完成 5 个评审部分。每轮只判断本轮消息分配的精确键集，空键集输出 {}。每轮恰好输出 request_hash、part_index、materials_read、requirements、acceptance，并按本轮消息复制 request_hash 和整数 part_index。每轮 materials_read 按批准清单顺序列出相同路径，每份恰一次。仅第 5 部分额外输出 findings、conclusion、brief、rubric，汇总所有部分的审查结论及证据。宿主按 part 顺序合并正式答卷。全程禁止调用工具。
同一 stdin 已附宿主从批准原字节生成的 host/material-line-counts.json 和 host/prd-definition-lines.json。逐项证据须直接使用定义视图对应 REQ/AC 的 path:start_line-end_line 精确 1 起算区间，用行数视图核对所有逐项证据的文件尾界。禁止手数或猜测行号。这两份视图仅用于定位。逐项证据引用原材料路径，materials_read 只列批准材料。
将 `dispatch/M10/REMEDIATION-V3/prd-rev54-legalization-binding.json` 作为批准材料通读并列入 materials_read。逐项核对绑定中的 override seq/hash 与授权范围、九件原始 attempt 文件及 SHA-256、runtime 实现及 SHA-256、stdin 摘要和逐消息 SHA-256、终态 result 摘要、五个评审部分的键集、消息和 structured_output 摘要、宿主合并答卷摘要、最终 request_hash、零工具调用、批准材料覆盖及 supplemental_coverage 中的两份行号视图。核对 pass 结论和 `reviews/PRD-0001.rev54.legalization-baseline.json` 的 findings=[] 一致。批准的 Carbon 宿主与运行时源码须与绑定的实现摘要一致。宿主通过密封原件重放，重新生成行号视图并逐字节核验。三份干跑补充输入也排除在 materials_read 之外。
核对注册 PRD rev54 全部 214 REQ、240 AC 与 T01，逐条判断候选是否与该项冲突。深审 V3 首钉门、REQ-212/AC-238 c1-c5、红绿配对、收据、禁写集、自移交、bootstrap 锁和重试、扫描身份、同步和关图停点。
V3 执行基线 §3 所记的首钉预算属于历史进度。现行预算与协议见候选 §2。
逐项填本轮键集中分配的 requirements 与 acceptance。每项为 {"verdict":"clear|conflict","reason":"该项与候选的具体关系","evidence":["批准路径:起行-止行"]}。冲突须在第 5 部分的 findings 给出处。每个编号恰好出现一次。
仅第 5 部分答图纸四问、给出 AC-238 施工验收判级，并填写 findings、conclusion、brief、rubric。图纸四问分别核对里程碑与 ARCH、接线能否解决需求、AC 验证是否可靠、任务顺序与单任务预算。每题使用 verdict=clear 或 finding，并给出可解析的 Req/AC/任务/锚点证据与具体出处。有问题在 findings 中给相应官方码 (E_RUBRIC_DRAWING_ARCH、E_RUBRIC_DRAWING_SOLVES、E_RUBRIC_DRAWING_AC、E_RUBRIC_DRAWING_TASKS)。第二问的 wiring 写接线验证，第四问给任务顺序及预算依据。AC 判级可为 strong、weak 或 unverifiable。后两种须提供明确 alternative。按无实现沙箱的 N4 口径只查声明与可解析性。

按已配置 JSON Schema 输出该部分的 structured_output。brief 为不超过 600 字的结论与关键证据。以下仅示例第 5 部分 rubric 的形状，证据文本与判断必须基于材料。
{
    "questions": {
      "drawing-four#1": {"verdict":"clear","evidence":["REQ-212"]},
      "drawing-four#2": {"verdict":"clear","evidence":["AC-238"],"wiring":"真实接线验证"},
      "drawing-four#3": {"verdict":"clear","evidence":["AC-238"]},
      "drawing-four#4": {"verdict":"clear","evidence":["REQ-212"],"tasks":["T01"],"budget":"单任务预算依据"}
    },
    "ac_verdicts": {"AC-238":{"verdict":"strong","evidence":["AC-238"]}}
}
materials_read 只列实读的相对路径，每份恰一次。数字汇总不能代替逐项判断。宿主从已验键派生覆盖，并装配哈希。只有所有项均为 clear 且无 finding 才可 pass，否则 conclusion=fail，并按官方 review_schema 的 finding 形状输出。禁止 P2 豁免。

<!-- DRW0065_REVIEW_SUPPLEMENT_BEGIN -->
## 干跑补充输入（分块 stdin 的 supplement 原字节，排除在 MATERIAL_PATHS 之外）

通读下列三份文件的原字节。requirements/acceptance 的 evidence 使用批准材料。findings 可引用补充路径。

{"bytes_len": 22422, "path": "dispatch/DRW-0065/dry-run-candidate-binding.json", "sha256": "bb6fa2c6549baa4efcfd690c3429264645c03699069b379b8d95dd36355ff3b4"}
{"bytes_len": 2952, "path": "dispatch/DRW-0065/dry-run.md", "sha256": "de02416dd2a6aecb55999b20b6ba8a35658d8d6ee76d12d7461031612d278ccd"}
{"bytes_len": 5424, "path": "dispatch/DRW-0065/dry-run-answer.json", "sha256": "b6fb5f541ba2d9ddc6c5cf80765d06ff286950e5296701888362d2b6c2364a89"}
<!-- DRW0065_REVIEW_SUPPLEMENT_END -->

material_manifest_sha256: 406d6bae699df85ef08a333a5e7129c8c5e295f2573d29c93fa8a980b4bf6c65

## 材料清单
{"bytes_len": 14158, "path": "AGENTS.md"}
{"bytes_len": 5557, "path": "docs/roles/WORKER.md"}
{"bytes_len": 16780, "path": "docs/roles/SUPERVISOR.md"}
{"bytes_len": 5609, "path": "docs/roles/REVIEWER.md"}
{"bytes_len": 35253, "path": "docs/REMEDIATION-PLAN-V2.md"}
{"bytes_len": 6590, "path": "docs/REMEDIATION-EXECUTION-V3.md"}
{"bytes_len": 9362, "path": "reqdiscuss/codist/2026-12-06-remediation-v3.md"}
{"bytes_len": 88442, "path": "reqdiscuss/codist/coverage.json"}
{"bytes_len": 1026670, "path": "reqdiscuss/codist/claims.json"}
{"bytes_len": 388955, "path": "prd/PRD-0001.md"}
{"bytes_len": 198567, "path": "arch/ARCH-0001.md"}
{"bytes_len": 16071, "path": "docs/plan.milestones.json"}
{"bytes_len": 50154, "path": "drawings/DRW-0064.md"}
{"bytes_len": 70976, "path": "drawings/DRW-0065.md"}
{"bytes_len": 47453, "path": "dispatch/M10/operator-authorizations.md"}
{"bytes_len": 43183, "path": "dispatch/M10/defect-log.md"}
{"bytes_len": 12930, "path": "dispatch/M10/HANDOFF-SUPERVISOR-r5.md"}
{"bytes_len": 587135, "path": "dispatch/M10/status.md"}
{"bytes_len": 32692, "path": "dispatch/M10/REMEDIATION-V3/status.md"}
{"bytes_len": 12248, "path": "dispatch/M10/design-m10c-foundation.md"}
{"bytes_len": 43903, "path": "dispatch/M10/investigation-t01-repair-recurrence.md"}
{"bytes_len": 1392, "path": "dispatch/DRW-0064/T01/adjudication-r2.md"}
{"bytes_len": 18576, "path": "dispatch/DRW-0065/dry-run-gap-closure.md"}
{"bytes_len": 82232, "path": "dispatch/DRW-0065/upstream-evidence.json"}
{"bytes_len": 15490, "path": ".tmp/remediation_v3_bootstrap.py"}
{"bytes_len": 24980, "path": ".tmp/run_drw0065_bootstrap_with_snapshot.py"}
{"bytes_len": 31548, "path": ".tmp/test_drw0065_bootstrap_snapshot.py"}
{"bytes_len": 1879, "path": ".tmp/drw0065_host_identity.py"}
{"bytes_len": 2271, "path": ".tmp/drw0065_protected_snapshot.py"}
{"bytes_len": 3329, "path": "dispatch/DRW-0065/protected-scan-host.json"}
{"bytes_len": 6484, "path": ".tmp/check_drw0065_host_scan.py"}
{"bytes_len": 71429, "path": ".tmp/test_drw0065_registration_review.py"}
{"bytes_len": 42403, "path": ".tmp/test_agy_review_evidence.py"}
{"bytes_len": 366, "path": ".tmp/drw0065_test_scratch.py"}
{"bytes_len": 10789, "path": ".tmp/run_drw0065_dry_run.py"}
{"bytes_len": 8512, "path": ".tmp/build_drw0065_dry_run_prompt.py"}
{"bytes_len": 5255, "path": ".tmp/build_drw0065_review_prompt.py"}
{"bytes_len": 2433, "path": ".tmp/build_drw0065_review_prompt_supplement.py"}
{"bytes_len": 13419, "path": ".tmp/build_drw0065_upstream_evidence.py"}
{"bytes_len": 5205, "path": ".tmp/remediation_v3_impact_record.py"}
{"bytes_len": 26227, "path": "tests/test_claims_strict.py"}
{"bytes_len": 16450, "path": "src/codist/gate_pairing.py"}
{"bytes_len": 18895, "path": "src/codist/supervisor_queue.py"}
{"bytes_len": 33881, "path": "src/codist/supervisor_lease.py"}
{"bytes_len": 44737, "path": "src/codist/supervisor_wake.py"}
{"bytes_len": 75536, "path": "src/codist/arch_impact.py"}
{"bytes_len": 22844, "path": "src/codist/impact_cone.py"}
{"bytes_len": 30047, "path": "src/codist/impact_points.py"}
{"bytes_len": 26465, "path": "src/codist/worker_prompt.py"}
{"bytes_len": 21426, "path": "src/codist/worker_receipt.py"}
{"bytes_len": 29103, "path": "src/codist/worker.py"}
{"bytes_len": 54798, "path": "src/codist/supervisor_preview.py"}
{"bytes_len": 83545, "path": "src/codist/supervisor_adhoc.py"}
{"bytes_len": 10684, "path": "src/codist/deferred_resume.py"}
{"bytes_len": 17331, "path": "src/codist/drawing_rituals.py"}
{"bytes_len": 17491, "path": "src/codist/dry_run.py"}
{"bytes_len": 44511, "path": "src/codist/drawing_schema.py"}
{"bytes_len": 158457, "path": "src/codist/review_checks.py"}
{"bytes_len": 17802, "path": "src/codist/review_record_gate.py"}
{"bytes_len": 19897, "path": "src/codist/worker_runtime.py"}
{"bytes_len": 18988, "path": "reviews/PRD-0001.rev54.review.json"}
{"bytes_len": 12336, "path": "reviews/PRD-0001.rev54.legalization-baseline.json"}
{"bytes_len": 30119, "path": "dispatch/M10/REMEDIATION-V3/prd-rev54-legalization-binding.json"}
{"bytes_len": 69733, "path": ".tmp/register_drw0065.py"}
{"bytes_len": 3610, "path": ".tmp/read_drw0065_material.py"}
{"bytes_len": 6452, "path": ".tmp/append_prd_rev54_legalization_override.py"}
{"bytes_len": 4720, "path": ".tmp/read_prd_rev54_material.py"}
{"bytes_len": 45157, "path": ".tmp/run_agy_review_evidence.py"}
{"bytes_len": 20447, "path": ".tmp/run_prd_rev54_baseline_legalization.py"}
{"bytes_len": 29267, "path": ".tmp/test_prd_rev54_legalization.py"}
{"bytes_len": 14996, "path": ".tmp/run_drw0065_review.py"}
{"bytes_len": 1429, "path": ".codist/agents.json"}
{"bytes_len": 176656, "path": "docs/TODO.md"}
{"bytes_len": 15168, "path": "docs/M2-INPUT-GAPS.md"}
{"bytes_len": 56335, "path": "docs/M2-EXECUTABILITY-DESIGN.md"}
{"bytes_len": 14287, "path": "docs/M2-DESIGN-REVIEW.md"}
{"bytes_len": 48614, "path": "docs/HANDOFF_TWO_MACHINES.md"}
