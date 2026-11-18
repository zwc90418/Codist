# C4-r15 收据：14 条历史未承载 REQ 归位

STATUS: done

`ARCH-0001` rev20 的 14 条 REQ 各有且仅有一个新增归属。按已注册 rev19 的账本与快照实算，评审范围从空集变为下列 14 条 REQ；锚点、AC、任务范围仍为空。这是归属补录，不代表这些能力本轮新增实现。

## 归属与取舍

依据：`prd/PRD-0001.md` 各条原文和 `arch/ARCH-0001.md` §2 的组件职责、§2.1–2.3 的模块归属。下表按 REQ 编号排列。

| REQ → 组件 | 归属依据（引 ARCH 组件职责） | 不选另一个候选的原因 |
| --- | --- | --- |
| REQ-03 → `ledger` | 「事件真值、哈希链、能力表、存储、CLI」直接承载事件类别与角色闭集、缺省拒绝及拒绝留痕。 | `worker-runtime` 的「权限边界」只细化 worker 类型，不定义全局事件权限或审计真值。 |
| REQ-04 → `ledger` | 「事件真值、哈希链、能力表、存储、CLI」中的「哈希链、存储」承载追加时高水位切段、按 seq 续链与 HEAD/snapshot 冷启动恢复。 | `plan` 从账本 fold 出视图，不决定物理切段或恢复事件。 |
| REQ-07 → `dispatch` | 「任务状态、inbox、租约、派工事件」下的 `flow_model` 定义「六态状态机、合法出口、依赖门（accepted）的纯判定」；失败四档和只有第四档可阻塞是状态出口规则。 | `agent-channels` 管通道探针及全失败延后，换道只是其中一档的手段，不定义哪些档能停轮。 |
| REQ-09 → `dispatch` | 「派工事件」直接对应一次启动的 requested/started/ended 生命周期、单轮预算起点与两事件历史兼容。 | `ledger` 管事件封套验证与持久化，不界定一次派工何时启动或开始计时。 |
| REQ-10 → `dispatch` | 「任务状态、inbox、租约、派工事件」的 `inbox` 承载 `note` 与 `affects_current` 唤醒规则，§2.2 明列 mtime/size 轮询。 | `review` 管评审记录与裁决；note 是非阻塞反馈，不是评审或申请。 |
| REQ-28 → `spec-sources` | 「锚点、覆盖、claims、重复判定」定义机械切锚、双向认领和未决集合相等的覆盖判定。 | `gates` 只把覆盖结果用于 PRD 注册拒绝，不定义如何切锚或判定覆盖完结。 |
| REQ-39 → `gates` | 「五类产物（PRD/图纸/ARCH/里程碑/收口）的注册/校验编排」对应任务数、repair 轮次和新 revision 预算三项跨阶段准入；§2.1 的 `drawing` 承载图纸变更门，AC-55 验收的是第四次改图被拒及签署调整后放行。 | `dispatch` 的 `flow_model` 定义到顶结果如何映射为 `BLOCK_AMEND_BUDGET`，不决定图纸变更是否,以及在哪个上限下获准。 |
| REQ-40 → `plan` | 「fold、进度、里程碑模型」下的领域模块 `plan_model` 定义 `fold_skips` 和 `resolve_dependency`，承载 deferred 可恢复、superseded 不可复活及下游改指。 | `spec-drawing` 对最终依赖边做校验；是否可恢复和改指到谁由 fold 规则决定，不由图纸检查重新定义。 |
| REQ-42 → `spec-drawing` | 「图纸 schema/解析/图/关系/架构/任务/码表/严判/体检」对应必填字段的 REQ 认领、red/green 收据和前置谓词的制品语义。 | `gates` 的 `checklist` 检查字段认领并编排门禁；整个 REQ 还定义步骤与谓词合同，权威归图纸规格。 |
| REQ-43 → `spec-drawing` | 「图纸 schema/解析/图/关系/架构/任务/码表/严判/体检」中的「图、关系」承载入口创建唯一性、依赖闭包、wiring 可达及 authority 覆盖。 | `gates` 调用图纸检查；不定义入口、模块与 authority 声明之间的关系。 |
| REQ-44 → `spec-drawing` | 「图纸 schema/解析/图/关系/架构/任务/码表/严判/体检」下的 `drawing_relations` 核对外置干跑记录、签署先后与缺口处置。 | `dispatch` 的 `dry_run` 负责执行只读 runner 和产出记录（REQ-144）；是否满足图纸签署条件归图纸关系判定。 |
| REQ-46 → `plan` | 「fold、进度、里程碑模型」承载里程碑的起点、目标与 `after` 依赖。 | `spec-drawing` 消费里程碑关系，禁止图纸抢跑，但不定义里程碑条目合同。 |
| REQ-68 → `review` | 「评审记录、findings、裁决、评估」下的 `evaluate` 在 §2.2 明列「REQ-68 确定性 JSON：机器通过率 + `review.pending[]`」。 | `gates` 作制品准入判定；本 REQ 只读既有产物、度量差距和列出待评审项，不作准入决策。 |
| REQ-70 → `spec-sources` | 「锚点、覆盖、claims、重复判定」下的 `sources` / `sources_model` 承载摘要、行区间基线及正文漂移使旧判定作废。 | `spec-prd` 消费来源回指，`gates` 执行注册拒绝；两者都不定义讨论正文的漂移判定。 |

## 验证与制品指纹

- 新 `arch_hash`：`77086050a68b881f74882ce34d0a94bc33c2c6adfd41a24aa1b0bbfb29287ddc`；`106301` 字节；文件 SHA-256：`9c8ff01382a847d0d37a18c9b745c50edc85ba56a3aae85906368ddf36abe8c2`。逆向移除本轮 14 个引用与一条说明后，文件 SHA-256 和机器块哈希均等于 r14；既有引用和其余内容未改。
- 真仓 `arch check` 两次输出逐字节一致，退出 `0`、0 阻断、6 告警：`W_ARCH_REQ_UNCOVERED` 从 14 条降到 **0**，`W_ARCH_RATCHET_APPROVED` 5 条、`W_ARCH_BUDGET_UNCALIBRATED` 1 条不变。见 `run/03-arch-check-after.out:8`；范围差集见 `run/03-arch-check-after.out:60`。
- `--placeholder` 两次输出一致，退出 `2`：既有 rev20 评审记录不再匹配当前制品及测试证据（6 条 `E_REVIEW_RECORD_STALE`），且旧记录未覆盖新增范围（14 条 `E_FIELD_MISSING /coverage/req_refs`）；不再报 `/artifact/scope` 空范围。见 `run/03-arch-check-after.out:56`。督导须为最终待注册字节取得覆盖这 14 条的有效评审记录并完成签署；本轮未改旧评审记录。
- Python 3.12.9，`PYTHONPATH=src;.`。沿 `run/probe_r12.py` 的 `main()` 重跑，退出 `0`；仅在内存更新旧候选指纹、精确告警计数、`--placeholder` 的逐路径断言，未修改探针文件或测试夹具。`run/02-gate-probes.out:84` 的 49 个临时根负例无事件或快照。
- `run/04-target-tests.out:1`：32 模块、327 项，326 通过、1 跳过，退出 `0`；聚焦组 39 项、38 通过、同一项跳过，退出 `0`。跳过项需 Windows 创建目录符号链接权限（WinError 1314），真实 junction 测试通过。
- `run/05-clock-scan.out:1`：真仓扫描 100 个 Python 文件，0 阻断，12 次命中与 12 条允许记录的位置、次数完全一致，允许清单 SHA-256 未变。未改 `src/`、未签署、未在真仓注册或重建、未跑全量套件或发起 Codex 评审。
