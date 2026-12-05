# 交接确认（HANDOFF-ACK，2026-11-04）

> 本轮只做交接确认：未派工、未改图纸、未写账本、未写 Git、未起 subagent。
> 复核时间 2026-11-04 22:22–22:38（Asia/Shanghai），全部命令在 `<仓库根>` 实跑。

## 1 我理解到的现状

一句话：M1/M2 的机器判据都已收口（seq148 / seq149，`event_digest_matches:true`、`gaps:[]`），9 张图按 `@5` 口径 `audit` 全 0，账本 149 条、1270 测试 OK；剩下的是 §5 的存量欠账，不是"补窟窿"。

| 对象 | 实跑结果 |
|---|---|
| 账本 | `ledger/current.jsonl` **149** 条；`ledger verify --full` exit 0（成功时不打印内容） |
| M1 收口 | `milestone.closed` **seq148**，`evidence_digest=c0b1c0c4…`，`event_digest_matches:true`、`gaps:[]`、`ok:true`；counts 32 REQ / 41 AC / 166 任务证据 / 41 AC 证据；deferred：AC-02→M5、AC-61→M3 |
| M2 收口 | **seq149**，`92467fcc…`，`true`、`gaps:[]`、`ok:true`；counts 24 REQ / 24 AC / 78 任务证据；deferred 空 |
| 图纸/契约 | 9 张 `audit` 0：`0001@5 r27`、`0002@5 r24`、`0003@5 r15`、`0004@5 r4`、`0007@5 r3`、`0008@5 r4`、`0010@5 r3`；`0005@4 r5`、`0009@4 r2`（`@4` 只读兼容） |
| 测试 | `Ran 1270 tests in 101.180s / OK`，exit 0，0 skip |
| 工作区 | **不干净**：`?? dispatch/HANDOFF-2026-11-04.md`（唯一未跟踪文件，就是本文档） |
| HEAD | `52a3235 M1 第 13 轮报告与 codex 复核: P0=0/P1=0，M1 在 @5 下收口`（其父 `5a7a2e5` 是本轮主提交） |

## 2 复核结果（exit code + 关键数字）

| 命令 | 实际结果 |
|---|---|
| `ledger verify --full` | exit 0，无 stdout；JSONL 单独数 149 行 |
| `plan --check` | exit 0，`docs\PROGRESS.md 与派生结果一致` |
| `claims check` | exit 0，无输出 |
| `sources check --prd prd/PRD-0001.md` | exit 0，`codist：全部章节都有判定` |
| `closure check --milestone M1 --json` | exit 0；seq148 / `true` / `gaps:[]`；findings **8** 条 = 2 条 deferred + 6 条 `red_control_flipped`（`gap:false`，pair C-03） |
| `closure check --milestone M2 --json` | exit 0；seq149 / `true` / `gaps:[]`；findings `[]` |
| `drawing audit` ×9 | 全 exit 0 / `0 findings`（逐张 rev/schema 见上表） |
| `unittest discover -s tests -t .` | exit 0，`Ran 1270 tests … OK`（99–101 s） |
| `git log --oneline -8` | HEAD `52a3235`；`5a7a2e5`、`232f769`、`90a966b`、`0ebd9a0`… |
| `git status --porcelain` | ``?? dispatch/HANDOFF-2026-11-04.md``（**与"工作区干净"预期不符**） |
| 额外 `portability check --all` / `doctor` | exit 0：清理 0、冻结 69；interpreter/package/repository/host ok，`credentials: set`（不打印值） |
| 额外 9 张 `drawing check --stage list` | 全 exit 0 / `pass` |

**与预期不符的只有 1 条**：工作区不干净（1 个未跟踪文件，即交接文档本身）。其余 4 条（149 条 / seq148+149 / 9 图 0 / 1270 OK）全部对上。

## 3 与交接文档的差异（本轮最重要）

1. **PRD REQ 数写错**：`HANDOFF-2026-11-04.md` §2 写 `rev17（89 REQ / 109 AC）`；实读 `PRD-0001.rev17.json` 是 **90 REQ / 109 AC**（`prd_hash=fbf19548…` 正确；`HANDOFF_TWO_MACHINES.md` §1 也写 90）。差的正是 rev17 新增的 REQ-90。
2. **"工作区干净"不成立**：§2 写 `git status` 空；实际有 `?? dispatch/HANDOFF-2026-11-04.md`。就是这份交接文档本身没入库——下一棒要决定"补提交"还是"登记为未跟踪"。
3. **§6 的 audit 循环命令对第 9 张图是错的**：`("DRW-000" + $d)` 在 `$d=10` 时拼成 `DRW-00010`，实测 `E_INPUT … drawings\DRW-00010.md`、exit 3；改 `DRW-0010` 才是 0 findings。§2 的"9 张全 0"结论成立，但用 §6 原命令复核会漏掉 0010（或误判失败）。
4. **§7-1 的 `claims check --strict` 目前不存在**：`py -m codist.claims check --help` 只有 `--prd/--claims/--json`。是计划新增的开关，还是笔误？
5. **§5 欠账清单漏了 2 条**（`docs/TODO.md` 有 owner/到期，§5 没列）：TODO:111 引用链 cap（32 view / 16 跳，超限按 `E_ENTRY_REF_*` 拒，owner=supervisor，到期=下一张链式引用图注册前）；TODO:112 引用依赖边取"被引用图当前已注册 md 的 handover"（owner=supervisor，到期=下一个引用既有入口的图注册前）。
6. **§5-3 与 §7-3 的时机自相矛盾**：§5-3 说 `DRW-0002/0003` 的 `ref` 升到 rev27 是"两图下次升版"时做；§7-3 又把它排成现在第 3 步（两图各一版 + 各一条 override）。M1/M2 已冻结，现在做要烧 2 条 override，而 audit 已靠 `archive/DRW-0001.rev25.md` 为 0——建议按 §5-3，留到各自下一次真实变更。
7. **§2 只写 M1 `gaps:[]`，实际还返回 6 条 `red_control_flipped`**：`DRW-0001/T01,T02,T04,T05,T06,T07/C-01`（expect=1、实际 0，pair C-03，`gap:false`）。不阻断收口，但"彻底收口"的摘要应说明这批信息项，否则下一棒会误以为 M1 findings 为 0。
8. **文档里还有过期数字/条目**：TODO:135 "M1 `event_digest_matches` 仍为 false"（实际 seq148 已 true）；TODO:108 "DRW-0002 `capability_ref` 仍是 REQ-62"（实际 rev24 已是 `#REQ-70`，机器块实读）；TODO:49 "`ledger verify` 未实现"、TODO:27 "`codist.milestones` 未实现"（两者都已可用）；TODO 记 claims 1107 条，`claims.json` 实测 1129 条。另外 `HANDOFF_TWO_MACHINES.md` 的 §6 目录表仍写 `DRW-0002` rev15 `@2` / `DRW-0001` rev24、§9 仍写 847 tests（只有 §0/§1 是最新）。
9. **`plan.milestones.json` 已钉 PRD rev17，但最后一条 `milestones.confirmed` 是 seq85/rev16**：17 条确认事件里没有 rev17 的，`milestones check` exit 0。与 §7-8"没写 milestones.confirmed"一致，但需确认这是"投影可先行、M3 前补确认"还是遗漏。

## 4 我理解的欠账与优先顺序（§5 / §7 复述 + 我的意见）

§5 的 12 条按类复述：**门禁可信度**（1 claims 条款级、10 M1 deferred AC、12 discover 保守误拒）；**契约/判定边界**（2 `E_ENTRY_RELABELED` 的 CLI 家族，operator）；**图纸证据形态**（3 两图 ref 钉 rev25、4 `DRW-0001` expected/收据、5 `DRW-0002` T11 历史文字、8 REQ-74 三条实现缺口、9 `--help` 弱证据）；**工具/文档**（6 `check_registration` 时序、7 ARCH 机器块、11 L1.5 四条）。

§7 顺序（1 claims → 2 CLI 家族 → 3 ref rev27 → 4 DRW-0001 收据 → 5 ARCH → 6 REQ-74/--help → 7 deferred AC → 8 M3）我基本同意，但有三处保留：

- **第 1 步排最前，同意**；开工前先修两个前提：把"约 500 条"改成真实口径（`claims.json` 实测 1129 条），并确认 `--strict` 是新增开关。
- **第 2 步是 operator 决策，不该占 supervisor 的顺序位**；可先准备"扩/不扩"两份影响清单，与第 1 步并行。
- **第 3 步建议撤下或并到"下次真实升版"**（理由见 §3-6）；若坚持现在做，应先向 operator 要 2 条 M1 override 预算。
- 另建议把 §3-5 的两条引用链欠账补进 §5，并排在"M3 第一张引用既有入口的图"之前——M3 图纸大概率会引用 M1/M2 入口，触发概率比"按需"高。

## 5 我还没搞懂的问题

1. §5-1 的"约 500 条"指什么？`claims.json` 实测 1129 条（TODO:99 记 1107），以哪个数为准？
2. §7-1 的 `claims check --strict` 是"计划新增的开关"还是笔误？若新增，判据草案（怎么切条款、digest 怎么绑）现在在哪？
3. M1 那 6 条 `red_control_flipped`（pair C-03）要处理吗，还是永久作为"修好后红灯自然转绿"的信息项？
4. `plan.milestones.json` 已钉 rev17、但 `milestones.confirmed` 最新只到 seq85/rev16：`milestones check` 只查结构吗？M3 开工前是否必须补一条 rev17 的 confirm？
5. §5-6 的 `check_registration` 候选稿时序，是"下一轮只要多图并行就会踩"，还是可以等到真要多图并行时再修？
6. `E_ENTRY_RELABELED` 的 CLI 家族边界必须在 M3 第一张图之前由 operator 定，还是可以带欠账开 M3（等第一张登记此类入口的图再定）？
7. `DRW-0006` 是计划中未建的"治理与生成器"图（`docs/M2-DRAWING-PLAN.md`），编号是永久空缺还是将来复用？要不要在图纸索引里加一句说明？
