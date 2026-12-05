# M2-2 督导开工对照表（G-1…G-11）

> 写于 2026-11-02。依据：`docs/HANDOFF-M2-2.md` §5/§6、`docs/M2-INPUT-GAPS.md`、`AGENTS.md`。
> 结论先行：**本棒计划做 3 条（G-4、G-7、G-9 的一部分），实际完成对照表、`DRW-0004` rev1 草稿与干跑、M2 覆盖账；
> G-4 的代码与 `DRW-0004` 的注册被 B-1 挡住（M1 未事件级收口）。**
> 开工前自检发现交接书自身的 3 条红已修（commit `099905a`），基线恢复 862 OK。

## 0. 实际交付与阻塞

| 项 | 状态 | 证据 / 原因 |
|---|---|---|
| 四条自检 | 3/4 一致；第 4 条红 | 交接书正文写了机器路径，被 `portability check --all` 抓到；已修，`099905a`，862 OK |
| 11 条缺口对照表 | 完成 | 本文件 |
| `DRW-0004` rev1 草稿 | 完成，**未注册** | `dispatch/DRW-0004/draft-rev1.md`；`--stage list` 只剩 `E_MILESTONE_NOT_READY` |
| 干跑记录 | 完成 | `dispatch/DRW-0004/dry-run.md`（9 条缺口逐条处置） |
| M3 任务终态代码 | **未写** | 新模块 `task_state.py` 在图纸注册前属主是 `E_OWNER_UNKNOWN`；先写代码等于制造无主文件 |
| M2 覆盖账 / DRW-0005 范围 | 完成 | `docs/M2-DRAWING-PLAN.md` |
| 本棒新缺口 | 已登记 | `docs/M2-INPUT-GAPS.md` 的 G-12、G-13 |

**B-1（硬阻塞）**：`codist.drawing check --stage list` 对 `DRW-0004` 报
`E_MILESTONE_NOT_READY /milestone: M2 的前置里程碑 M1 尚未收口`。
`prd_revision.check_milestone` 要求 M2 的 `after:[M1]` 已收口；M1 在账本里没有 `milestone.closed` 事件
（`DRW-0003` 只是合同，`src/codist/closure.py` 不存在）；DEC-10 的引导期豁免只对 `DRW-0003` 一张。
**B-2**：`docs/DRAWING-CODES.md` 属主是已收口的 `DRW-0002/T01`，本棒不能新增码，所以 REQ-36/AC-53 移出。
**B-3**：`plan_model` 只认裸任务号，真实 `task.*` 不会进 `PROGRESS`（G-12，属主 `DRW-0001/T04`）。


## 1. 11 条缺口的处置

| # | 缺口 | 本棒 | 说明 / 去向 |
|---|---|---|---|
| G-1 | M2–M6 无图纸 | **部分** | 本棒注册 `DRW-0004` rev1（M2 第二张）；`DRW-0005` 只写范围，不出图；M3–M6 其余图不在本棒 |
| G-2 | 两张 M1 图重叠 | **不做** | 要改已收口 `DRW-0001/0002` 的 traces 与 scope；归 M4 追溯面，需 operator 另批，不在 M2 关键路径 |
| G-3 | 没有收口器图纸 | **已完成** | `DRW-0003` rev3 已注册（seq 74），不重复 |
| G-4 | 账本没有 `task.*` | **做（被 B-1 挡住）** | 合同已写进 `DRW-0004/T01`（三事件 + fold + CLI + 收据）；代码未写，因新模块在注册前无属主。注册解冻后第一件施工它 |
| G-5 | `docs/closure/**`、收据无属主 | **不重做** | 已由 `DRW-0003` 派生（`docs/closure/M1.json → T02`、`dispatch/DRW-0003/receipt.md → T07`）；本棒只补新文件属主 |
| G-6 | 两个测试文件无属主 | **不做** | 本棒新测试按模块前缀自动派生（`tests/test_task_state.py → task_state`）；旧文件顺延 M4 的「收据必须可派生属主」 |
| G-7 | 移交生效偏早 | **做（合同）** | 写进 `DRW-0004` T02/T03：收口任务完成前不得移交、收口后冻结、重开才解冻；本棒不动 `ownership.py`（它属 DRW-0003，收口后按新规则接管） |
| G-8 | 码表文档属主在已收口任务 | **不做（约束）** | 本棒**不新增错误码**；REQ-36/AC-53（要 `E_DEPEND_UNKNOWN_DRAWING`）因此移出 `DRW-0004`，顺延 `DRW-0005` 前先解文档属主 |
| G-9 | REQ-73 图级 / 74 / 75 无图 | **部分（合同）** | `AC-92/93/94` 写进 `DRW-0004` scope；`AC-74/75` 与 REQ-58/59、62–71 仍无图，写进 `docs/M2-DRAWING-PLAN.md` 覆盖账，不静默吞掉 |
| G-10 | 夹具「完全自足 root」 | **不做** | 顺延 `DRW-0005`（产物闭包可顺带做） |
| G-11 | 属主索引读 REGISTRY 而非账本 | **不做** | 改 `ownership` 的已注册集合要等 DRW-0003 收口后接管；顺延 `DRW-0005` |

## 2. 本棒必须让 operator 知道的四个偏差

1. **事件名**：交接书写 `task.started`，但账本闭集、能力表与 `FLOW.draft` 的既名是 **`task.activated`**。本棒沿用既名，不新增事件类型（新增会动 31 类闭集与能力表）。
2. **能力归属**：交接书写「能力只给 worker / reviewer / validator」，现行能力表把全部 `task.*` 给 supervisor。改能力表是 REQ-03 的合同面、属 M3；本棒不改，先按 supervisor 写，能力迁移记入 M3。
3. **写权窗口（G-7 的后果）**：`ledger_core / drawing / ownership / closure*` 已被**尚未施工**的 `DRW-0003` 接管。`DRW-0004` 只声明自己拥有的新模块或原本无主模块；对上述模块只写 `authority_of` **引用**与 `depends_on`，写权等 `DRW-0003` 的收口任务按 REQ-73 移交后生效。因此 `DRW-0004` 的共享模块任务**在 DRW-0003 施工并收口前不得派工**。
4. **M2 覆盖账**：M2 共 21 条 REQ。`DRW-0003` 1 条（REQ-56）+ `DRW-0004` 4 条（REQ-73/74/75/36）= 5 条；**剩 16 条无图**（REQ-34/35/38/39/58/59/62–71）。交接书列的 `DRW-0005` 范围只覆盖其中一部分；本棒把完整覆盖表写进 `docs/M2-DRAWING-PLAN.md`，缺的图由 operator/下一棒决定是扩 `DRW-0005` 还是加 `DRW-0006`。

## 3. 开工顺序（与交接书 §6 的差异及理由）

交接书写 6.1（M3）先于 6.2（DRW-0004）。本棒把两件事合并：**先注册 `DRW-0004`（含 T01 任务终态），再施工 T01**。
理由：新模块 `src/codist/task_state.py` 必须先有注册图纸认领，否则属主派生是 `E_OWNER_UNKNOWN`；先写代码等于制造无主文件。这是 `AGENTS.md`「一个事实一个权威」的直接后果，不是顺序偏好。

1. （已完成）修交接书机器路径，基线恢复 862 OK。
2. （已完成）写本表。
3. （已完成）草稿 `dispatch/DRW-0004/draft-rev1.md` → `--stage list` → 干跑记录 `dispatch/DRW-0004/dry-run.md`。
4. （**挡住**）两路评审 → 逐条处置 → 签名 → 注册：卡在 B-1，见 §0。草稿是结构完整的，只差这一道门。
5. （**挡住**）施工 `DRW-0004/T01`：没有注册图就没有属主，代码不先写。
6. （已完成）写 `docs/M2-DRAWING-PLAN.md`（DRW-0005 范围 + M2 21 条 REQ 的图级覆盖账）。
7. （已完成）全量测试 + 只暂存本任务文件提交（`31221c3`）。

