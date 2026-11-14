# DRW-0016 / T08 回执：三轴由机器算 + `codist/review@2` 契约

任务：T08（AC-153 / REQ-128；AC-155 / REQ-130）。
依赖：T07 已交付（`codist.review` 七子命令、能力表）。
证据目录：`dispatch/DRW-0016/T08/run/`；`gates.log` 每行带 `out=` 与 64 位 sha256（由
`run/_gate.py` 按落盘字节重算，不从命令输出抄）。

## 1. 逐条命令 → 退出码 → AC case

`01`…`05`、`01f`…`05f`、`01g`…`05g`、`01h`…`05h`、`01i`…`05i`、`01j`…`05j` 是 r1…r6 自评审**之前**的捕获（代码随后按 P0/P1/P2 修过），最终证据以
`01k`…`05k` 为准；多批 `.out` 与日志行都保留，`gates.log` 有 `ANNOTATION` 说明关系。

| # | 命令 | 退出 | 证据 | 对应 case |
|---|---|---|---|---|
| 01k | `py -m unittest tests.review_model.axes.probe` | **1（期望）** | `run/01k-axes-probe.out` | AC-153/c1 的**红色收据**：失败在 `probe.py:63 self.fail(RECEIPT)`，文案逐字 `AssertionError: test_c1 期待无上一版时拒绝 delta，review_model#axes 尚未实现，AC-153/c1` |
| 02k | `py -m unittest tests.test_m6_review.ReviewAxes -v` | 0 | `run/02k-review-axes.out` | AC-153/c1（无上一版声明 delta 被拒）、c2（stage 与账本不符被拒）、c3（三轴一致放行）、c4（缺 mode/stage 被拒） |
| 03k | `py -m unittest tests.test_m6_review.ReviewReport -v` | 0 | `run/03k-review-report.out` | AC-155/c1（41 条 findings 或 >64 KB 被拒）、c2（缺 brief / brief 超 600 字被拒）、c3（同一输入两次生成逐字节相同）、c4（`@1` 不作放行依据） |
| 04k | `py -m unittest tests.test_m6_review.ReviewEntry -v` | 0 | `run/04k-review-entry.out` | T07 回归：`ReviewEntry` 的 c1…c4 继续绿，既有测试未改 |
| 05k | `py dispatch/DRW-0016/T08/run/_repro.py` | 0 | `run/05k-report-repro.out` | AC-155/c3 的写盘路径收据：同一输入快照两次生成 `bytes=944 sha256=afdceacd737516efed4e2e9d520a6697af0295bac21fef58326b0a5b98934ccb identical=True` |
| 98k | `py -m unittest tests.test_review_channel` | 0 | `T08-T09/run/98k-review-channel.out` | T02 兼容：`_report_channel` 仍从第一段 ```json 围栏解析通道 JSON（28 条全绿） |

`run/01-axes-probe.out` 是**永久红**收据：本轮已实现三轴，但探针仍按图纸 `expect_exit=1`
退 1（先真实调用 `review_model.axes` 与 `review_model.check_axes`，再无条件 `self.fail`）；
回归由 02 承担。

## 2. 三轴推导依据（读的是哪几个注册表/事件）

判据入口：`review_model.axes(root, type, artifact)` / `review_model.check_axes(root, type, artifact, declared)`。
函数**不接收报告**，也不读墙钟；`declared` 只被比较，从不被采纳。

| 轴 | 机器判据 | 读取面（既有入口） |
|---|---|---|
| `type` | `review_schema.TYPES` 闭集 | `review_schema.check_type`（T07 的同一张表） |
| `mode` | 该制品**有已注册上一版** → `delta`；否则 `baseline` | `prd/REGISTRY.json`（`prd_registry.load_registry`）、`arch/REGISTRY.json`（`arch_snapshot.load_registry`）、`drawings/REGISTRY.json`（`drawing_registry.load_registry`）；`type=milestones` 用账本 `milestones.confirmed` 条数（第 2 条起才有上一版） |
| `stage` | 依次看账本既有事件：`arch.registered` → `milestones.confirmed` → `drawing.validated` → 任一 `task.*` → `milestone.closed` / `drawing.closed`（其后没有 `drawing.reopened`） | `ledger_store.Ledger.verified_events`（**不新增事件类型**）；`docs/plan.milestones.json` 的 `milestones[].id` 顺序只作推导证据 |

- `mode` 的“上一版”：快照路径（`...rev<n>.json`）只看 `< n` 的已注册版本；工作稿
  （无 `.rev`）目标是“最新已注册 + 1”，已注册版本都算上一版。认不出 `<ID>-<digits>`
  时**不允许** delta（回落 baseline，更严的一侧，不猜目录顺序）。
- `stage` 的图纸范围：`type=drawing` 只按被评图纸 id 过滤任务/收口事件；其它 type
  看全部已出图。计划文件缺失/坏掉只影响 `evidence.plan_milestones`，不回退成“猜阶段”。
- 注册表或账本读不了 → `AxisError`（`E_FIELD_MISSING` / `E_SEGMENT_TAMPERED`），
  `check_axes` 原样转成 finding，**不降级成默认 baseline**。
- 拒绝码只用已登记码：`E_FIELD_MISSING` / `E_FIELD_OUT_OF_RANGE` / `E_TYPE_MISMATCH` /
  `E_SEGMENT_TAMPERED`（`review_schema.CODES` 导入时对码表断言，未新造码）。

## 3. `codist/review@2` 契约（`src/codist/review_schema.py`）

- 字段闭集 `REPORT_FIELDS`：`schema/type/mode/stage/input/coverage/findings/exits/conclusion/reviewer/at/brief`。
- 上限（**只在这一处**定义，`review.py` 不复制）：`MAX_REPORT_BYTES=65536`、
  `MAX_FINDINGS=40`、`MAX_BRIEF_CHARS=600`；超限即拒，返回的 `canonical_bytes=b""`，
  输入对象不被删条目/截断。
- 稳定序列化：`normalize_report` 对 findings（按分级/路径/码/文案）、coverage 四个面、
  pins、exits、materials 键做稳定排序；`validate_report` 返回 `(findings, canonical_bytes)`；
  `serialize_report` 再加行尾换行。同一内容两次调用字节相同（02/03/05 都断言）。
- `@1`：`parse_report` 能读；`validate_report` / `check_release_basis` 一律拒，且
  `is_release_bearing` 对 `@1` 恒 False（真实文件 `reviews/DRW-0017.rev1.review.r1.json` 在
  `ReviewReport.test_c4` 里被读入验证）。
- `review.py` 写报告路径：`_run_report` 用 `review_model.axes` 得到三轴，构造 @2 文档，
  交给 `review_schema.validate_report`；`_render_report` 的机器面是同一份文档。人读面
  的 ```json 围栏仍是 T02 消费者解析的通道 JSON（位置不变，`test_review_channel` 28 条全绿）。
  `run` 记录**不是放行依据**：`coverage` 为空、`reviewer.independence_declared=False`，
  未注入时钟时 `at=unspecified`；`check_release_basis` 会拒它。

## 4. 已知边界

- `run` 只落“运行记录”，不产生真实评审结论；`pass-with-notes` 描述的是 run 本身，
  由 `is_release_bearing/check_release_basis` 挡住放行。真实结论归后续 rubric 任务。
- 三轴对 `type=milestones` 的 `mode` 用“确认过几版计划”近似“上一版”，因为计划文件
  没有 `rev<n>` 产物；`stage` 对非图纸 type 是全局推进档位。
- `at=unspecified` 是显式的“未注入时钟”标记，不是带时区时点；它只出现在没有 `--at`
  的 run 记录里，且一定不可放行。
- 注册投影（`arch/REGISTRY.json`）存在但坏掉时直接拒（`E_FIELD_MISSING`），不拿
  `arch_snapshot.load_registry` 的“读不到返回空投影”来当成“没有上一版”。

## 5. r1 复审的修复（P0/P1/P2）

| r1 项 | 修复 |
|---|---|
| P1 ARCH 注册表不可读误算 baseline | `review_store.registered_revisions` 严格解析 `arch/REGISTRY.json`（同一 schema 常量），坏掉抛 `StoreError`；`review_model` 转 `AxisError`，`check_axes` 返回 `E_FIELD_MISSING`；03f 的 `ReviewAxes.test_c1` 有坏注册表负例 |
| P1 无归属任务事件/收口事件 | `stage` 对 `type=drawing` 只认 `drawing_id` 归属得上的任务事件与 `drawing.validated.milestone` 里的收口；归属不上按更严的一侧（未开工/未完工），02f 的 `test_c2` 有无归属负例 |
| P1 文件名像快照就算已注册 | `read_registered` 先核 `registered_revisions`；孤立 `.rev9.json` 抛 `E_FIELD_MISSING`，02f 的 `ReviewInput.test_c1` 有负例 |
| P1 删 pin 绕过上游 stale | 从**已注册制品字节**（drawing json 的 `prd` / arch 机器块的 `prd`）取权威 pin，要求报告 `pins` 里有同一条；02f 的 `test_c2` 有清空 pin / 删 PRD pin 负例 |
| P1 材料/ rubric 只信声明 | 材料 label 必须是可复核的仓库相对路径并重算 sha256；rubric 必须等于 `review_schema.RUBRIC`；02f 的 `test_c1` 有逻辑名材料与错 rubric 负例 |
| P1 `is_release_bearing` 与 `check_release_basis` 两套条件 | `is_release_bearing = not check_release_basis(...)`，只保留一套放行条件 |
| P2 里程碑版本口径不一致 | `registered_revisions("milestones")` 与 `target_revision` 都取 `milestones.confirmed` 条数；`latest_revision` 复用同一份事实 |
| P2 64 KB 边界（含换行） | 上限按最终字节（canonical + 换行）判，`len(data)+1 > MAX_REPORT_BYTES` 即拒 |
| P2 `test_review_channel` 无证据 | 新增 batch gate `98k`（`run/98k-review-channel.out`，退出 0，28 条 OK） |

### r2 复审的修复（P1=4 / P2=2）

| r2 项 | 修复 |
|---|---|
| P1 ARCH 注册表坏条目被静默过滤 | `review_store._arch_revisions` 逐条校验 `arch_id` / `revision` / `arch_hash`，坏条目抛 `StoreError`；`ReviewAxes.test_c1` 增加“revision 类型坏了”的负例 |
| P1 无 `task.*` 事件屏蔽已有收口 | `review_model.stage` 先判 `_completed`（归属得上的 `milestone.closed` / `drawing.closed` 即已完工），再看 task 事件；`ReviewAxes.test_c2` 增加“无 task 事件但 M1 已收口 → 已完工”的断言。真实账本 DRW-0018/DRW-0017 现在判 `已完工` |
| P1 必需 pin 集合不完整 | `review_store.registered_upstream_pins` 从已注册内容取完整集合：图纸 `prd` + `architecture.arch`、ARCH `prd`、里程碑计划 `prd` + `arch`；`ReviewInput.test_c2` 增加删 ARCH pin 负例，`test_c4` 增加计划 pin 提取断言 |
| P1 pin 内容哈希与文件字节哈希混用 | 新增 `review_store.registered_content_hash`：pin 的 `hash` 是 `prd_hash` / `arch_hash` / `drawing_hash`（从已注册字节重算并与注册表交叉核对），`input.artifact.sha256` 仍是文件字节哈希；`ReviewInput.test_c4` 用真实 `ARCH-0001` / `PRD-0001` 产物验证两者各自成立 |
| P2 里程碑三套版本 | `review_store._milestone_revisions` 改用 `milestones.confirmed.object.rev`（与 `milestones.next_rev` 同口径），`latest_revision` / `previous_revisions` / `target_revision` 复用同一份事实；`ReviewAxes.test_c4` 断言 `[1,2]` / latest=2 / previous=[1] / mode=delta |
| P2 排序键不完整 | `review_schema._finding_key` / `_exit_key` / pins 排序都以整条 canonical 文本兜底，`exits` 用类型标签区分 `"{}"` 与 `{}`；`ReviewReport.test_c3` 增加“核心字段相同 extra 不同 / exits 类型不同”的反序同字节断言 |

### r3 复审的修复（P1=3 / P2=1）

| r3 项 | 修复 |
|---|---|
| P1 非法注册版本（bool/0/负数/坏哈希）仍算上一版 | `review_store._strict_entries` 统一校验 prd/drawing 条目的 id 形状、`revision` 正整数（排除 bool）与 64 位哈希；`_arch_revisions` 同口径校验 `arch_id`；`ReviewAxes.test_c1` 增加 `revision=0` 负例 |
| P1 源 pin 缺失/损坏被当成“无上游” | `_pin_or_error`（`prd` 必填；坏形状拒）与 `_drawing_arch_pin`（`architecture.arch` 可选但坏了拒，真实形状 `{arch_id,revision,hash}`）；计划 @2 必须带 `arch`；`ReviewInput.test_c1` 增加“已注册图纸缺 prd pin”负例 |
| P1 drawing pin 由文件自证 | `registered_content_hash` 的 drawing 分支核对账本 `drawing.validated.json_hash`（快照字节）与 `drawing_hash`（内容）；`ReviewInput.test_c1` 增加“改内容保留 drawing_hash → 拒”负例 |
| 复审发现：注册投影不完整 | 真实 `arch/REGISTRY.json` 只到 rev4、账本到 rev17：`registered_revisions` 取**账本注册事实 ∪ 注册投影**；`registered_content_hash` 以账本事件为准并与投影交叉核对（不一致即拒）。真实 ARCH rev17 / PRD rev31 / DRW-0016 rev4 的 pin 在 `ReviewInput.test_c4` 验证 |
| P2 最终全量证据 | `90j`（最终代码上的 `discover`）与 `91j`…`98k` |

### r4 复审的修复（P1=3 / P2=1）

| r4 项 | 修复 |
|---|---|
| P1 被评制品用当前文件自证（改快照 + 重绑字节哈希 + 删 ARCH pin 可绕过） | `review_checks._check_artifact_content` 在取必需 pin 之前先调用 `review_store.registered_content_hash`，把当前文件钉回注册内容；`ReviewInput.test_c2` 增加“改快照 + 重绑字节哈希 + 删 ARCH pin → stale”负例 |
| P1 里程碑账本非法 revision 被静默过滤 | `_milestone_revisions` 对缺 object / 非法 `object.rev` 抛 `StoreError`；`ReviewAxes.test_c4` 的 `rev=0` 负例断言 `E_FIELD_MISSING` |
| P1 收口后重开仍判“已完工” | `review_model._closure` 折叠 `closed_seq` / `reopened_seq`：最后一次归属得上的收口晚于重开才算已完工；`ReviewAxes.test_c2` 增加“收口 → 重开 → 再收口”断言 |
| P2 收据 `cmd=` 与实际执行不一致 | `_gate.py` 非 module 分支按实际 argv 记录；`05k` / `03k` 不再出现 `py py`（旧行与旧 `.out` 保留，`gates.log` 有 `ANNOTATION`） |

### r5 复审的修复（P1=3 / P2=1）

| r5 项 | 修复 |
|---|---|
| P1 合法里程碑报告必被判 stale | `registered_content_hash` 增加 `milestones` 分支：`_milestone_content_hash` 用计划正文 + `milestones.confirmed` 的 `object.rev` / `prd` / `arch` pin 对账；`ReviewInput.test_c4` 增加计划完整绑定成功断言 |
| P1 收口后重开被降成“已出图未开工” | `review_model._closure` 返回 `(closed_seq, reopened_seq)`；`started = closed_seq >= 0`（重开撤销“完工”，但不抹掉“已开工”）；`ReviewAxes.test_c2` 改为“已完工 → 已开工 → 已完工”，并断言把档位写低被拒 |
| P1 ARCH 注册表路径是目录时静默通过 | `_arch_revisions` 只在路径**不存在**时返回 `[]`；存在但不是普通文件抛 `StoreError`；`ReviewAxes.test_c1` 增加目录负例 |
| P2 畸形 scope 项被静默删除 | `_scope_view` 校验四个面必须是字符串数组，坏项 → `E_TYPE_MISMATCH: /scope/<field>`；`ReviewInput.test_c3` 增加 `[None]` 负例 |

### r6 复审的修复（P1=1 / P2=1）

| r6 项 | 修复 |
|---|---|
| P1 里程碑正文可“修改 + 重绑哈希”自证 | `_milestone_content_hash` 增加计数对账：`milestones` / `requirement_milestone` 的长度必须等于确认事件的 `milestone_count` / `requirement_count`；`ReviewInput.test_c4` 增加“保持 prd/arch pin、改正文（多一个里程碑）、重绑字节哈希 → stale”的配对断言；夹具计数与正文对齐（0/0） |
| P2 scope 字段显式 `null` 被当成空范围 | `_scope_view` 区分“缺字段”与“显式 null”：null → `E_TYPE_MISMATCH: /scope/<field>`；`ReviewInput.test_c3` 对四个面各有一个 null 负例 |

**边界（如实记录）**：里程碑计划没有账本级正文摘要——`milestones.confirmed` 只记
`prd`/`arch` pin 与两个计数，`ledger_shapes` 不在本任务允许写入的文件内。因此计划正文
只能核到“pin + 计数”这一层；更强的 plan 正文摘要需要 T10+ 的账本 schema 变更（届时按
`propose.md` 流程走），本轮不伪造。

## 6. 已知边界（续）

- 真实账本当前**没有** `task.*` / `dispatch.*` 事件（`ledger_event_types` 只有 7 类），
  所以当前打开的 M6 图纸 stage 会判 `已出图未开工`；这与“没有 task 事件”的数据缺口
  一致，不是判定放宽。已有对应 `milestone.closed` 的图（如 DRW-0018/M5C）判 `已完工`。
- 注册投影可能落后于账本（真实 `arch/REGISTRY.json` 只到 rev4、账本到 rev17）：
  “已注册”以账本注册事实为准、投影只作交叉核对；投影坏掉直接拒（不静默当零版本）。

## 7. 自评审

见 `dispatch/DRW-0016/T08-T09/codex-r1.md` / `codex-r2.md` / `codex-r3.md` /
`codex-r4.md` / `codex-r5.md` / `codex-r6.md` / `codex-r7.md` 与两份 `report.md`
的“评审计数”段。

r7 的最终计数是 **P0=0 / P1=1 / P2=0**：唯一 P1 是“里程碑计划正文的不可变摘要”，
需要改账本事件形状（`milestones.confirmed` 增加与 revision 绑定的 plan digest），
而 `ledger_shapes.py` / `ledger_core.py` / `milestones.py` 不在本任务允许写入的文件内。
按 worker 规矩已写 `dispatch/DRW-0016/T08-T09/propose.md` 并停在该项，未越权改合同、
未把它伪装成已关闭；PRD / ARCH / 图纸的输入绑定不受影响。
