STATUS: done

# DRW-0020 rev1 回执（M7 第一张图：worker 运行时基础）

- 图纸：`drawings/DRW-0020.md`，rev1，`codist/drawing@7`，milestone **M7**
- `drawing_hash`：`89312655a8ec83e87ac7ca6f78237b317adc780155d8a91daafcf444c7d0c5dc`
- 上游 pin：PRD-0001 **rev33** `133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5`；
  ARCH-0001 **rev19** `9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d`
- 验收命令（真跑，输出在 `dispatch/DRW-0020/run/01…04-*.out`）：

  | 命令 | 退出码 |
  |---|---|
  | `py -m codist.drawing check drawings/DRW-0020.md`（full） | **0**（`pass`） |
  | `py -m codist.drawing check drawings/DRW-0020.md --stage list` | **0**（`pass`） |
  | `py -m codist.arch check arch/ARCH-0001.md` | **0** |
  | `py -m codist.doctor --skills` | **0** |

## 1. 六个任务与覆盖

| 任务 | kind | 标题 | 覆盖 REQ → AC（case） |
|---|---|---|---|
| T01 | build | 四类 worker 类型闭集、{artifact_kind, 写权} 映射与类型 md 加载口径 | REQ-140 → AC-165（c1–c4）、REQ-147 → AC-172（c1–c4） |
| T02 | build | 三轴派发与 stage 来源：stage 只能由工具给，不符即 `BLOCK_ROUTE_MISMATCH` 且不写 started | REQ-141 → AC-166（c1–c4） |
| T03 | build | dispatch 三事件生命周期与三层预算：started 为锚点、无 started 的 ended 拒 | REQ-146 → AC-171（c1–c5） |
| T04 | build | 收据契约 `codist/worker-receipt@1`：字段闭集、配置摘要一致、逐字节可复现 | REQ-148 → AC-173（c1–c5） |
| T05 | build | worker 权限边界与自评审边界：只做三件事、不改已注册制品与报告、不 waive | REQ-149 → AC-174（c1–c5）、REQ-151 → AC-176（c1–c4） |
| T06 | integration | 集成收口：八个业务类逐条复跑、五处跨图改动核对、`docs/WORKER.md` 教学 | 交叉（复跑 AC-171，不新认领） |

- **7 条 REQ / 7 条 AC / 31 个 case** 全部被某个任务整条认领，每个 `AC-xx/cN` 都在该任务的步骤 `expect` 里逐条点名（脚本核对：31/31，无缺）。
- **没有**把 DRW-0021 的 REQ-142/143/144/145/150/152 带进来（边界写在正文 §1 与 §5.1，模块集合不重叠：
  本图 `worker_config` / `worker_receipt` / `worker_runtime`，DRW-0021 `submit` / `activation` / `dry_run` /
  `channel_probe` / `teaching`）。
- 模块三层合法（io / domain / service，均在 ARCH rev19 内）；7 个入口、15 条 wiring 全部接在本图
  `authority_of` 符号上；`handover` 三个模块分别指名 T01 / T04 / T02。

## 2. `drawing check` 前后退出码与修掉的 finding

| 轮 | 退出码 | finding（按码） | 处置 |
|---|---|---|---|
| 首次 | 2 | `E_DRY_RUN_MISSING` 1、`E_DECISION_*` 8、`E_ARCH_DECL_MISSING` 11、`E_IMPACT_HOLD` 1、`E_PLACEHOLDER_MISSING` 1 | 见下 |
| 中途 | 2 | `E_FIELD_OUT_OF_RANGE`（`must_not` >5 条）1、随后 `E_ARCH_STALE` 1、`E_FIELD_OUT_OF_RANGE`（`deliverable.shape` >300 字）1、`E_ORPHAN_AUTHORITY` 1 | 全部改图纸/生成器 |
| 终态 | **0** | 无 | `pass` |

修掉的具体项：

1. `E_DRY_RUN_MISSING` → 落 `dispatch/DRW-0020/dry-run.md`（出图静态记录；按督导 `msg-record.txt` §3，
   REQ-144 的真干跑由督导另派只读 runner 覆盖，本 worker 不再动它）。
2. `E_ARCH_DECL_MISSING` ×11 → 按 `drawing_arch.DECL_TRIGGERS` 补齐 `config` / `contracts` / `states` /
   `new_types` / `time` / `determinism` / `idempotency` 七类声明（列表型每条带全字段）。
3. `E_DECISION_INCOMPLETE` ×1 + `E_DECISION_MISSING` ×7 → **不是本图的错**：`prd_revision` 的 PRD 评审门
   当时还按 legacy 形状读 `reviews/PRD-0001.rev3x.review.json`（`@2` 形状缺 atomicity/architecture/
   capabilities/blind_extraction）。本轮中途另一路把该门改成认 `@2`（评审 r5 也观察到 `prd_revision.py`
   已加 `review@2` 分支），这 8 条随之消失；本图没有写 `prd/` 或 `reviews/` 来绕它。
4. `E_FIELD_OUT_OF_RANGE /tasks/1/must_not` → T02 的 6 条 `must_not` 合并为 5 条（同类两条合一）。
5. `E_ARCH_STALE` → 见 §3 的换 pin。
6. `E_FIELD_OUT_OF_RANGE /tasks/0/deliverables/1/shape` → T01/D-02 的 `shape` 压到 300 字内。
7. `E_IMPACT_HOLD` → 另一路建出 `arch/impacts/PRD-0001.rev33__ARCH-0001.rev19.json`（`level=none`）后消失；
   本图没有写 `arch/`。
8. `E_ORPHAN_AUTHORITY` → 新增 `worker_receipt#require_receipt_for_submit` 时补 W-15（EP-05 → 该符号）。
9. `E_PLACEHOLDER_MISSING` → 按督导 `msg-record.txt` §2 的**新增交付**，落
   `reviews/DRW-0020.rev1.review.json`（`codist/review@2`，见 §4）。

## 3. 上游 pin：为什么是 rev33 / rev19（与派工给的不同，已按现场改）

派工给的是 PRD rev32 / ARCH rev18。本轮中途督导在 `dispatch/DRW-0020/msg-record.txt` 说 PRD 已升 **rev33**
（内容与 rev32 逐字相同），并要求用 rev33；同一分钟（2026-11-16T02:41:56+08:00，`arch.registered` **seq245**）
ARCH 也升到 **rev19**（只跟 PRD rev33 重钉，自述“组件、模块、层、ADR 与 rev18 逐字相同”）。
钉 rev18 会直接报 `E_ARCH_STALE`，所以按督导“以运行时打印为准”的口径钉 **rev19**。
换 pin 前的核对（可复核）：`prd/PRD-0001.rev32.json` 与 `rev33.json` 的 `requirements` / `acceptance`
**逐条相同**（152 REQ / 178 AC，差异只有 `revision` 与 `confirmation`）。证据与理由写在图纸正文 §2。
**这是本回执唯一偏离派工参数的地方**，请督导确认；若要回 rev18，rev2 改一个字段即可（但会再次 `E_ARCH_STALE`）。

> 事后核对：督导在 `dispatch/DRW-0020/msg-arch19.txt`（02:41:59 落盘）里已把最终 pin 定成
> **PRD rev33 + ARCH rev19**，给的 `arch_hash=9377c816…` 与本图机器块、评审记录 `input.pins` 逐字一致；
> 我用 `review_store.latest_revision`（=19）与 `registered_content_hash(…,19)` 复核过，以打印为准。

## 4. 自评审：7 轮，`codex-r1…r7.md`

题面：`dispatch/DRW-0020/review-task-r{1..7}.md`；评审者 `codex exec -m gpt-6-astra`（只读，`high`）。

| 轮 | 结论 | 主要 finding | 处置 |
|---|---|---|---|
| r1 | changes-requested | 4×P0（W-04 把“不追溯”写成拒绝旧派发；改写上游错误合同；跨图改动无可执行依赖且漏 `dispatch` 入口；T02 把禁令扩到 `requested`）+ 3×P1 + 2×P2 | 全部改图纸 |
| r2 | changes-requested | 1×P0（两种负例仍是同一种输入）+ 5×P1 + 2×P2 | 全部改图纸 |
| r3 | changes-requested | 3×P1（`once` 顺序倒置；AC-173/c4 用接口测试冒充整条 case；T06 写权与 Docs 冲突）+ 3×P2 | 全部改图纸 |
| r4 | changes-requested | 2×P1（c4 判定仍不在本图、T06 contracts 仍写“不新增断言”）+ 1×P2（§5.2 五项后的交叉引用） | 全部改图纸 |
| r5 | changes-requested | 2×P2（新接口未同步到 §5.3/D-01/`authority_of`；W-11 方法名不一致）+ P3 | 全部改图纸 |
| r6 | changes-requested | 1×P2（§5.3 仍写 c4 被 `check_receipt` 拒） | 改图纸 |
| r7 | **pass** | 无 P0/P1/P2；仅 1×P3（§2 的 hash 复核示例参数 18） | P3 也已改成 19 |

最终评审记录：`reviews/DRW-0020.rev1.review.json`（`schema=codist/review@2`、`type=drawing`、
`mode=baseline`、`stage=已出图未开工`、`conclusion=pass`、`findings=[]`、`coverage` 四项全覆盖
= 7 anchors / 7 REQ / 7 AC / 6 tasks、`input.artifact.sha256` = 图纸当前字节 `7ac6a3a6…`（`bytes_len=108915`）、
`input.pins` = §3 的两个 pin、`reviewer={by:"codex-gpt-6-astra", role:"独立评审", independence_declared:true}`、
`exits` 记 r7 的 codex 调用、`brief` 370 字。落盘后 `review_schema.validate_report` 返回 `[]`。
`mode` 取 `baseline` 的理由：rev1 没有前任版本（这是评审当时的 `axes` 实际值）；rev1 注册后
`axes` 改为报告 `revision=2 / mode=delta`（那是下一版的事），记录里仍描述 rev1。

## 5. 没碰的目录 / 没做的事

- 写入范围：`drawings/DRW-0020.md`、`dispatch/DRW-0020/**`，外加督导 `msg-record.txt` §2 明确要求的
  **一个**文件 `reviews/DRW-0020.rev1.review.json`（该指令晚于“不碰 reviews/”的硬规矩，且只针对本图 rev1 的评审记录）。
- **没有**改 `prd/`、`arch/`、`ledger/`、`src/`、`tests/`、`docs/`、`reqdiscuss/`、`skills/`；没有改校验器、
  没有加豁免、没有写实现代码、没有注册、没有发起干跑。
- `dispatch/DRW-0020/dry-run.md` 是出图静态记录（不是 REQ-144 干跑），按督导指令**未再改动**；
  它最后一段写的“仍剩 1 条 block”是当时的现场，现已被 `reviews/DRW-0020.rev1.review.json` 与
  `check=0` 取代。
- **没有 Git 操作**（没有 add / commit / stash / checkout / reset）。
- 现场观察留痕：本轮期间 `dispatch/DRW-0020/` 出现了两个不是我写的文件
  （`msg-record.txt`、`msg-arch19.txt`，02:41 落盘），我按其中的指令继续，未改动它们。
- **DRW-0020 rev1 在本轮末尾已被督导注册**：账本 `drawing.validated` seq **246**
  （2026-11-15T19:02:26Z = 2026-11-16T03:02:26+08:00），`revision=1`、
  `drawing_hash=89312655a8ec…`、`milestone=M7`，与图纸当前机器块**逐字一致**；
  `drawings/REGISTRY.json` 也有 `(1, 89312655a8ec…)`。此后 `review_model.axes` 会报告
  `revision=2 / mode=delta`（下一版的口径），本回执与评审记录仍描述 rev1。
