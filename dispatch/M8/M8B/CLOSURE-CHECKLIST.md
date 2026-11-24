# M8 收口清单（2026-11-24T04:20 立，随进展勾）

> 这不是"想法清单"，是**收口前必须逐项为真**的判据。每项都写可现在复核的凭据。
> 任何一项没有凭据，M8 不许 `milestone.closed`。

## A. M8b 图纸交付（DRW-0024）

| # | 项 | 凭据 |
|---|---|---|
| A1 | T01 验收 | `task.accepted` seq 385，提交 `e9e0d1f` |
| A2 | T02 验收 | `task.accepted` seq 396，提交 `c8e5558`；`ReviewLenses` 6 例 + 233 回归 |
| A3 | T03 验收 | 待：`ArchRubric` 六步 + 45/47 清单 + 搬迁净额 |
| A4 | T04 验收 | 待：`check reviews/RV-0007 --blast` **不给 `--type`** 退出 0 + 7 方法 |
| A5 | T05 验收 | 待：骨架最小填充过校验 + 四张卡 ≤60 行 + c2 五类违规被拒 |
| A6 | 关图 | 待：`drawing.closed` DRW-0024 |

## B. 图纸债务（`M8B-DRW0024-REV2`）

> **2026-11-24T09:10 修订**：原计划 rev2=align / rev3=repair 拆两次，实测后合并成**一次 `--reason repair`**。
> 依据（`dispatch/M8/tools/probe_amend.py` 实跑）：① `alignment.pending` **不含** DRW-0024（`PRD37×ARCH30`
> 的 impact@2 是 `level=none`），`--reason align` 反而被 `E_ALIGNMENT_REQUIRED` 拒（"须引入实质 align 变更"）；
> ② `accepted_freeze` 的冻结字段只有 `traces` / `expected` / `done_when.evidence`，**`declarations` 不冻结**；
> ③ rev31 会再改 ARCH 头，先重钉到 rev30 就得再钉一次 → 重钉排到 rev31 之后。

| # | 项 | 判据 |
|---|---|---|
| B1 | rev2 一次升版做完四件事 | 重钉 ARCH rev31；回登 T01–T05 实际写集（`drawing_decl_audit.py` 输出 0 UNDECLARED）；删 `T02/D-01`、`D-02` 假消费边并把 `code_bundle#CodeBundle` 挂到 `EP-02.consumes`（挂 EP-06 会被判 `E_STEP_CONSUMES_BEFORE_PRODUCE`：同任务自证）；`codist/discipline@1` 写进 T02/D-01 的 shape |
| B2 | 删掉不实声明 | rev1 把 `src/codist/review_schema.py` 登记成 `modified`，实测逐字节未改 → rev2 删除该条 |
| B3 | 受理事实 rebase | 升版后逐条重写 `task.completed`/`task.accepted`（带新 `object.rev`），块字节变了的**不许复制旧断言** |
| B4 | 门禁 | rev2 过 `drawing check --stage full` + 12 道门禁 + 干跑（带 `drawing_hash:` 行）|

## C. 工具修补（REPAIR-01 五件）

| # | 项 | 现可执行 | 判据 |
|---|---|---|---|
| C1 | F05 派工前置 | 是 | `codist.next preflight`（`next.py` 余量 144），`run_worker.py` 非 0 不启动；`worker.py` 一个字都不改 |
| C2 | F02 amend 时钟 | 是 | `drawing.py` 上限 1533（+60）；list 分支不再假红；丢受理必须显式报告 |
| C3 | F03 解 hold 死锁 | 是 | 豁免判定进 `alignment.py`，`impact_points.py` **净 ≤ 0**（400 硬限） |
| C4 | F01 干跑门禁 | 是 | 缺口解析搬 `drawing_audit.py`，`drawing_relations.py` **净 ≤ 0**（400 硬限） |
| C5 | F04 消费边层方向 | 是 | domain→service 的 consumes 报 `E_LAYER_VIOLATION`，成对用例；修完 DRW-0024 rev1 会红，rev2 修好 |

## D. 架构收口

| # | 项 | 判据 |
|---|---|---|
| D1 | ARCH rev31 | 剩余 3 模块（`arch_rubric`/`review_report`/`teaching_cards`）转正 |
| D2 | 整份基线按实测重冻 | 不只清 5 条例外：`arch_impact` 1768→1565、`next` 658→514 等旧余量一并降到实测 |
| D3 | 删掉全部 `approval` | `arch/ratchet.json` 里不再有 `approval`；`due` 相关例外清零 |

## E. 遗留债务与全量门禁

| # | 项 | 判据 |
|---|---|---|
| E1 | T02 两项 P2 | ① 大文件重复行的 delta 扫描二次时间；② Markdown 落盘与回滚登记之间还有可失败检查 |
| E2 | `M8-DRAWING-LIST-BLOCK` | `drawing.py` list 分支（已由 C2 覆盖，验证后关掉） |
| E3 | `M8-NEXT-ALIGN` + `plan.active` | headline 仍指向 M1 的旧债 |
| E4 | 17 条全量套件红 | 逐条归类（A 施工期真实仓状态 / B 需修 / C 历史快照）后清零或记债 |
| E5 | 正式图纸评审 | DRW-0023/DRW-0024 的 placeholder → 真实评审（due 2026-12-31） |
| E6 | 全量套件 | `unittest discover` 0 红；`ledger verify --full` 绿；12 道门禁全 0 |
