# codex 只读评审：B1c DRW-0013 治理/评估/评审判据

你是独立评审者。仓库 `<仓库根>`（`<仓库根>`）。只读：不修改文件、不写账本、不写 Git。

## 背景

- 候选：`dispatch/M3/B1c/DRW-0013.candidate.md`（`codist/drawing@6`，DRW-0013 rev1，M3，PRD-0001 rev17，
  ARCH-0001 rev3 pin），覆盖 REQ-63/66/68/78/79/80/81/89 与 AC-82/85/87/97/98/99/100/108。
- 必看：候选全文（含 §1 边界表、§2 评审记录临时形态、§2.1 入口与阻断路径、§3 判据到码的复用表、
  §4 判据细节）、`prd/PRD-0001.md` rev17 的这 8 条 REQ/AC、`arch/ARCH-0001.md` rev3 的 modules/layers、
  `drawings/DRW-0011.md`/`DRW-0012.md`（`@6` 写法）、`dispatch/M3/B1c/prompt.md`（派工边界）、
  `src/codist/drawing_selfproof.py`（`E_AC_NOT_EXECUTED` / `E_WIRING_UNWALKED` / 入口签名）、
  `src/codist/entry_authority.py`、`src/codist/drawing_relations.py`（`E_STEP_USES_LATER_ENTRYPOINT`、
  干跑门、模块可达）、`src/codist/ownership.py`（handover / 模块重复声明）、`docs/DRAWING-CODES.md`。
- 已跑：`check --stage list --no-strict` → pass；`--stage list`（strict）→ **现在 exit 0**
  （B5a 已把八个测试与 `src/codist/evaluate.py` 落盘，8 条 `E_AC_UNREACHABLE` 全消）；
  `audit` 候选路径 → `findings: []`；`--stage full` → 只剩 `E_CONFIRMATION_MISSING`
  （签名留给督导）。这些是候选阶段的已知状态，不要当缺陷记 P0。
- **B5a 已实现**（本图 T01–T07 的代码面）：`src/codist/evaluate.py`、`docs/capability-baseline.json`、
  `reviews/PRD-0001.rev17.review.json`、八个 AC 测试与七个 fixtures；`prd_revision.changed_refs`
  已扩七类、`review_gate` 已 fail-closed；全量 1594 tests OK。评审时请连同实现一起判：
  测试是否真的断言 AC 判据（而不是占位/自证）、有没有放宽既有检查、`evaluate` 是否真只读且确定性、
  `review_gate` 是否对未注册版本无逃逸口、能力基线是否会把未认领的新码/开关洗掉。
  实现报告在 `dispatch/M3/B5a/report.md`。

## 重点（逐条判）

1. **scope/AC 覆盖**：8 条 REQ 与 8 条 AC 是否一一落进任务与 `traces`；有没有把 M4（REQ-72/14/15/17/57）
   或 M5 的东西塞进来；有没有把未实现写成已实现。
2. **任务边界**：T01 能力棘轮 / T02 影响面七类 / T03 评估器 / T04 原子性+架构契合 / T05 中间能力+盲抽取 /
   T06 非专家问答 / T07 集成，各自是否有独立、可验收的交付物；有没有一个任务塞两个变更理由，或两个任务抢
   同一符号。
3. **评审判据**：§2 的临时记录字段是否足以支撑 AC-97/98/99/100 的四条判据；§3 的“复用既有码、不新增
   图纸码”的理由是否成立（`drawing_codes` 的写权在 DRW-0012 的 B4）；§2.1 把阻断路径放在
   `checklist.check`、报告路径放在 `codist.evaluate` 是否自洽（REQ-68 说评估器不是门禁）。
4. **expected 绑 run**：每个 machine 断言的 `run` 是否是本任务真实存在的 `steps[].run.id` 且进了
   `done_when.evidence`；manual 断言是否既没绑 run、又确有可核对的落点；有没有伪造 run 或把测试写成已通过。
5. **entrypoint/wiring**：6 个入口是否可解析、`e2e` 与 `invoke` 是否同签名；19 条 wiring 的正/负例是否真的
   能区分；`E_MODULE_UNREACHABLE`/`E_ORPHAN_AUTHORITY`/`E_WIRING_UNWALKED`/`E_ENTRY_RELABELED` 是否
   会被触发（含 `codist.drawing check` 复用入口会不会被判“换属主”）。
6. **`@6`/ARCH pin 与归属**：schema、`arch` 三元组、5 个模块的组件/层是否都在 ARCH rev3；`handover[]`
   收归 `checklist`/`prd_revision`/`evaluate`/`prd_duplicates`/`arch_review` 是否会造成已注册图的写权冲突；
   `confirmation` 是否确实留空。
7. **可注册性**：除缺签名外，还有没有会让你拒绝注册的 finding；`dispatch/DRW-0013/dry-run.md`
   的缺口与处置是否成立。
8. **B5a 实现与图纸是否一致**：T01–T07 声明的交付物/符号/测试是否都真实存在且语义对得上；
   `evaluate` 的退出码 0/2/3 与只读、确定性 JSON 是否成立；`changed_refs` 七类是否保留原三类语义；
   `review_gate` 是否 fail-closed（`reviews/` 缺失不得放行未注册版本）；能力基线 219 条是否
   等于当前枚举、新增未认领能力是否真会被拒；`reviews/PRD-0001.rev17.review.json` 是否足以支撑
   AC-97/98/99/100（而不是自证）。

## 输出

第一行 `P0=n / P1=n / P2=n`；逐条 `[P0/P1/P2] 文件:行 问题 → 建议`；最后写“未发现未处置 P0/P1”或列出阻断。
不要复述背景，不要给实现建议之外的泛泛评论。
