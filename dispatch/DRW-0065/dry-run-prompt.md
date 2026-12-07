你是独立只读代码 worker。请对 drawings/DRW-0065.md 做注册前干跑：核对真实 PRD/ARCH pin、上游注册事实、scope、任务/步骤、AC-238 c1-c5 覆盖、红绿配对与收据形状、写集与禁写集、依赖、自移交、首钉评审字节绑定和关图停点。不得修改任何文件，不得运行测试，不得注册或派工。

当前工作目录就是仓库根。下列材料是强制通读文件及授权、交接、冻结裁决、上游证据和官方契约。禁止写入、重定向、格式化、测试、注册、派工或 Git 写操作。若某项无法读取，在 gaps 中明确报告。
必须用 `.tmp/read_drw0065_material.py` 通读清单，宿主只认工具输出回执。
小文件用 `python -B -X utf8 .tmp/read_drw0065_material.py --batch <path1> <path2>`，每批原始字节合计至多 8192。
大文件用 `python -B -X utf8 .tmp/read_drw0065_material.py --path <path> --offset 0 --limit 8192`。
单段原始字节的硬上限为 8192，helper 拒绝更大的 `--limit`。下一段以实际回执的 end 为 offset，读到 end=total 为止。
不要在回答中生成回执，不要将命令输出重定向。若可用 `py`，用 `py -B -X utf8` 替换解释器。


本次官方干跑使用 agy `gemini-4-neon-high`、3600 秒预算和上文 8192 原始字节上限的只读 helper。8 KiB 只读探针的首段回执已通过宿主校验，正式调用须覆盖全部材料，并保留官方零写入检查和候选绑定。agy 进程退出失败、终态、CLI 模式、答卷或实读回执校验失败时，宿主以唯一文件名在仓外 OS TEMP 保留当次原始 stream-json，向 stderr 输出保存路径和字节数。日志仅由宿主保留，仓库内无失败日志落盘。

授权文件原有的单处损坏字节已恢复为 `effort high`。宿主先按原材料字节校验回执 JSON、区间、总长度和 SHA-256，并要求区间完整覆盖原材料。比对 agy 工具输出正文时，按既有 CRLF 换行处理，对两侧每行先移除完整的 ESC 起始 ANSI 序列（含 CSI、OSC、DCS、PM、APC 和 `ESC f` 等两字节序列），再移除剩余的 C0 控制字符（保留 TAB、LF、CR）和 DEL。规范化后每行须完全相等，任意可见文字增删或行变化均拒绝。Codex 正文比对沿用原规则。请原样调用 helper，直接使用其原始回执。

保护扫描必须区分身份：官方 worker 的 _protected/_snapshot 由宿主督导 Python 在启动模型前执行。请完整阅读 dispatch/DRW-0065/protected-scan-host.json、worker.py 与图纸“保护扫描身份”段，核对宿主证据、调用顺序和 bootstrap 前复核要求。历史 Codex 只读沙箱的 DACL 差异另有记录。快照包装器须保持批准 bootstrap 字节不变，并在锁内固定 DRW-0064 rev3 原活动 pin；override 重试只允许物理头窄窗口。

核对宿主扫描的原始字节、显式零错误、路径集合与指纹映射，以及 override 后跨进程重试的锁内复核。核对候选全文、材料清单、答卷与正式干跑记录的绑定逻辑。候选绑定 sidecar 由宿主在本次官方干跑成功返回且 gaps=[] 后落盘，本轮只读执行期间不应产生该文件。

核对第九轮 F1–F3 的修复及第二十三轮 Carbon 协议。PRD 合法化 baseline 和首钉均由共享宿主以 agy `gemini-4-carbon-high` 启动。
PRD baseline 外层 5400 秒，首钉外层 5400 秒，覆盖材料轮、5 个评审部分和宿主重放。Windows Job 在恢复执行器前覆盖进程树，超时终止与收尾有界且不会发布报告或绑定。
批准材料原字节写入 input.ndjson 分块 stdin，每条消息内容上限 160,000 UTF-8 字节。每次会话有唯一 init，每条 stdin 消息对应唯一 SUCCESS result，全程零工具调用。
核对同一 conversation、完整 argv、CLI promptLength=0、逐条 stdin 发送记录、plan/terminal sandbox/always-proceed、各块 request_hash 以及绑定全部前序消息摘要的逐部分 request_hash。各部分严格限定注册 PRD 派生的键集、part_index、materials_read 与字段，最终元数据只在第 5 部分。宿主按部分顺序确定性合并 answer.json。
九件 attempt 原件依次为 input.ndjson, stream.jsonl, cli.log, stderr.log, execution.json, terminal.jsonl, review-parts.jsonl, answer.json, report.json。重放核对 terminal.jsonl、review-parts.jsonl、各 structured_output 摘要及正式合并答卷摘要。
重放时逐字节核对 stdin 及宿主生成的行号补充视图 `host/material-line-counts.json`、`host/prd-definition-lines.json`，并核对三个干跑补充文件原字节和摘要。
首钉答卷须有 rev54 全量逐项判断、独立四问和 AC-238 判级，宿主从原始 stream 取得会话独立性证据。
V3 执行基线 §3 所记的首钉预算属于历史进度。现行预算与协议见候选 §2。

核对第十轮 F1/F2、第十三轮宿主修复、第十四至十五轮终端可见文本比对、第十八至十九轮合法化审计修复与本轮作者链。批准材料须包含合法化报告、合法化 binding、Carbon 原始 stream 证据宿主与运行时源码。按以下顺序核对 15 份原始作者日志，其顺序须与评审绑定、注册封装和图级禁写集一致。各 workspace-write 会话均须非空、彼此互异且与只读评审不同。当前候选仍待正式干跑结果和候选绑定。

- `dispatch/M10/REMEDIATION-V3/drw0065-route-a-repair-r1.log`
- `dispatch/M10/REMEDIATION-V3/drw0065-review-r1-repair.log`
- `dispatch/M10/REMEDIATION-V3/drw0065-dry-run-r9-repair.log`
- `dispatch/M10/REMEDIATION-V3/drw0065-r9-followup.log`
- `dispatch/M10/REMEDIATION-V3/drw0065-dry-run-r10-repair.log`
- `dispatch/M10/REMEDIATION-V3/drw0065-author-chain-r11.log`
- `dispatch/M10/REMEDIATION-V3/drw0065-author-chain-r12.log`
- `dispatch/M10/REMEDIATION-V3/drw0065-dry-run-r13.log`
- `dispatch/M10/REMEDIATION-V3/drw0065-legalization-r17.log`
- `dispatch/M10/REMEDIATION-V3/drw0065-legalization-audit-r18.log`
- `dispatch/M10/REMEDIATION-V3/drw0065-legalization-evidence-r19.log`
- `dispatch/M10/REMEDIATION-V3/drw0065-carbon-review-r20.log`
- `dispatch/M10/REMEDIATION-V3/drw0065-carbon-stream-r21.log`
- `dispatch/M10/REMEDIATION-V3/drw0065-carbon-line-map-r22.log`
- `dispatch/M10/REMEDIATION-V3/drw0065-carbon-multipart-r23.log`

首钉报告按实际路径和 reviews 父目录密封，从锁外官方 CLI 读取一直覆盖到锁内输入复核和绑定发布。核对释封后身份与原字节复核，以及失败清理在封装范围之外执行。

bootstrap 窄窗口须分别核对官方 HEAD 的 segment/last_seq/last_hash 与物理尾，以及首次扫描 `ledger/current.jsonl` 的原始指纹与唯一授权 override 规范单行追加的字节证明。检查物理段均有保护指纹，轮转新增的唯一归档由保护路径差集与官方 `_segments()` 清单交集识别，按官方段序将该归档与 current 交给 `matches_append_bytes`。核对其余保护路径和指纹逐项相等，最多允许新增该归档与必要目录。核对离线证据中扫描前已有归档时的三例：一次轮转通过，两次轮转拒绝，两份指纹表都漏掉既有归档时拒绝。锁外验链、采集身份、运行官方评审检查，锁内复核 HEAD/物理尾和绑定。核对 D-09、W-02、C-06/C-10/C-17 的两种真实 CLI 提前拒绝子例及退出码、stderr 首行和既有 stdout。核对 X-07/X-08/X-09 各自的收据边界。修复 V3 合法化基线向 main 创建 GitHub PR 后即停，未来 T01 施工仍待独立推进。

T01 的 task_boundaries 与 criteria_map 只取自候选机器块。逐字段沿用下方机器派生值。基线 PR、PRD 合法化与首钉评审及密封、宿主保护扫描、bootstrap 及重试、督导派发或关图均为阶段门，禁止写入 T01 边界或判据。阶段门有问题时只在 gaps 中报告，并注明对应阶段。

仅输出一个合法 JSON 对象，不要 Markdown 围栏：
{
  "gaps": [],
  "task_boundaries": [
    {
      "task_id": "T01",
      "title": "普通 claims target 归一化与非法形态拒绝",
      "depends_on": [],
      "must_not": [
        "不修改 check_strict、_strict_targets 或 tests/test_claims_strict.py；strict 行为不变。",
        "不修改 DRW-0064/T01 在制源码、测试、helper、活动图或验收事实；图级 forbidden 已包含其声明写集全路径，实际写集还须与督导冻结快照逐项核对。",
        "不修改 ledger/**、prd/**、arch/**、drawings/**、reviews/**、docs/claude/**、.git/**、.codist/**；除官方协议精确路径 dispatch/DRW-0065/T01/review-request-*.json、report.md、blocked.md、run/*.out、run/gates.log、run/workers/<run_id>/gate-results.json、command-output/**、terminal.json 外，不写 dispatch/** 或 run/**。review-result、task_guidance、receipt、code-bundle/task.diff、adjudication/repair 记录与 run 目录 denylist/status/inbox/通道日志只读。",
        "不改 portability 行为，不改 PRD/ARCH/账本/图纸机器块，不注册或激活本图。",
        "不写 Git，不删既有断言，不以改判据或加豁免换绿。"
      ]
    }
  ],
  "criteria_map": [
    {
      "task_id": "T01",
      "ac_refs": [
        "AC-238"
      ],
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-04",
          "assert": "普通 prd 单元素列表与字符串等价，真实 REQ 被认领。"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-05",
          "assert": "普通 to_prd 单元素列表合法但不计入 claimed。"
        },
        {
          "id": "X-03",
          "kind": "machine",
          "run": "C-06",
          "assert": "非法 target 形态统一 E_CLAIM_SHAPE，CLI stderr 首行含码与 fix，且不抛 TypeError。 真实 CLI 的缺失/不可解析分支同时满足 W-02。"
        },
        {
          "id": "X-04",
          "kind": "machine",
          "run": "C-07",
          "assert": "strict 行为与既有测试文件字节不变。"
        },
        {
          "id": "X-05",
          "kind": "machine",
          "run": "C-08",
          "assert": "claims 注册门、CLI、回填与锚点只读消费者全部通过。"
        },
        {
          "id": "X-06",
          "kind": "machine",
          "run": "C-10",
          "assert": "普通 prd/to_prd 各自的字符串与单元素列表归一化后形态合法但编号未知时仍报 E_CLAIM_TARGET_UNKNOWN，且 claims CLI 的 stderr 首行保留该拒绝码与 fix。 同方法覆盖 W-02 两种提前拒绝。"
        },
        {
          "id": "X-07",
          "kind": "machine",
          "run": "C-16",
          "assert": "W-01 永久负例证明普通 check 对非法 target 返回 E_CLAIM_SHAPE。"
        },
        {
          "id": "X-08",
          "kind": "machine",
          "run": "C-17",
          "assert": "W-02 永久负例证明非法 target、claims 文件缺失及不可解析时真实 CLI 退出 2，stderr 首行含对应码和分类 fix，普通与 --json stdout 保留既有响应。"
        },
        {
          "id": "X-09",
          "kind": "machine",
          "run": "C-15",
          "assert": "EP-01 整模块按逐字 e2e 命令独立复跑通过。"
        }
      ]
    }
  ],
  "materials_read": [
    "AGENTS.md",
    "docs/roles/WORKER.md",
    "docs/roles/SUPERVISOR.md",
    "docs/roles/REVIEWER.md",
    "docs/REMEDIATION-PLAN-V2.md",
    "docs/REMEDIATION-EXECUTION-V3.md",
    "reqdiscuss/codist/2026-12-06-remediation-v3.md",
    "reqdiscuss/codist/coverage.json",
    "reqdiscuss/codist/claims.json",
    "prd/PRD-0001.md",
    "arch/ARCH-0001.md",
    "docs/plan.milestones.json",
    "drawings/DRW-0064.md",
    "drawings/DRW-0065.md",
    "dispatch/M10/operator-authorizations.md",
    "dispatch/M10/defect-log.md",
    "dispatch/M10/HANDOFF-SUPERVISOR-r5.md",
    "dispatch/M10/status.md",
    "dispatch/M10/REMEDIATION-V3/status.md",
    "dispatch/M10/design-m10c-foundation.md",
    "dispatch/M10/investigation-t01-repair-recurrence.md",
    "dispatch/DRW-0064/T01/adjudication-r2.md",
    "dispatch/DRW-0065/dry-run-gap-closure.md",
    "dispatch/DRW-0065/upstream-evidence.json",
    ".tmp/remediation_v3_bootstrap.py",
    ".tmp/run_drw0065_bootstrap_with_snapshot.py",
    ".tmp/test_drw0065_bootstrap_snapshot.py",
    ".tmp/drw0065_host_identity.py",
    ".tmp/drw0065_protected_snapshot.py",
    "dispatch/DRW-0065/protected-scan-host.json",
    ".tmp/check_drw0065_host_scan.py",
    ".tmp/test_drw0065_registration_review.py",
    ".tmp/test_agy_review_evidence.py",
    ".tmp/drw0065_test_scratch.py",
    ".tmp/run_drw0065_dry_run.py",
    ".tmp/build_drw0065_dry_run_prompt.py",
    ".tmp/build_drw0065_review_prompt.py",
    ".tmp/build_drw0065_review_prompt_supplement.py",
    ".tmp/build_drw0065_upstream_evidence.py",
    ".tmp/remediation_v3_impact_record.py",
    "tests/test_claims_strict.py",
    "src/codist/gate_pairing.py",
    "src/codist/supervisor_queue.py",
    "src/codist/supervisor_lease.py",
    "src/codist/supervisor_wake.py",
    "src/codist/arch_impact.py",
    "src/codist/impact_cone.py",
    "src/codist/impact_points.py",
    "src/codist/worker_prompt.py",
    "src/codist/worker_receipt.py",
    "src/codist/worker.py",
    "src/codist/supervisor_preview.py",
    "src/codist/supervisor_adhoc.py",
    "src/codist/deferred_resume.py",
    "src/codist/drawing_rituals.py",
    "src/codist/dry_run.py",
    "src/codist/drawing_schema.py",
    "src/codist/review_checks.py",
    "src/codist/review_record_gate.py",
    "src/codist/worker_runtime.py",
    "reviews/PRD-0001.rev54.review.json",
    "reviews/PRD-0001.rev54.legalization-baseline.json",
    "dispatch/M10/REMEDIATION-V3/prd-rev54-legalization-binding.json",
    ".tmp/register_drw0065.py",
    ".tmp/read_drw0065_material.py",
    ".tmp/append_prd_rev54_legalization_override.py",
    ".tmp/read_prd_rev54_material.py",
    ".tmp/run_agy_review_evidence.py",
    ".tmp/run_prd_rev54_baseline_legalization.py",
    ".tmp/test_prd_rev54_legalization.py",
    ".tmp/run_drw0065_review.py",
    ".codist/agents.json",
    "docs/TODO.md",
    "docs/M2-INPUT-GAPS.md",
    "docs/M2-EXECUTABILITY-DESIGN.md",
    "docs/M2-DESIGN-REVIEW.md",
    "docs/HANDOFF_TWO_MACHINES.md"
  ]
}
materials_read 必须与下方清单的 path 值逐路径精确一致。沿用上面的完整路径数组，每份恰一次，保留原拼写、大小写和斜杠，不加别名、绝对路径或额外路径。原始字节区间及哈希由宿主核验。gaps 必须列出所有未解决缺口；没有则为空数组。未来步骤按图纸顺序审查，指出无法按顺序成立的缺口。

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
