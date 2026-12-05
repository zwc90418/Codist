# DRW-0001 rev30 施工报告（A①-4b 事故修复轮）

**STATUS: done**

只做授权内的文本与证据修正：五处事实修正 + rev29 评审记录纠错 + rev30 干跑 + rev30 自评审。
**没注册、没 Git、没写账本、没跑 `plan --write`、没跑全量套件。**

## 0. 结论先行

- 五处修正全部落盘，`drawing check --stage list` **退出 0**（只剩两条已在正文 `:209` 说明的
  `W_ORDER_DECLARED_ONLY`）。
- rev29 评审记录已按 r1/r2 的真实结论改写为 **fail**（7 条 findings：1 P1 + 5 P2 + 1 P3，
  两次 exits，写盘时刻非未来）。
- rev30 自评审两轮：r1 fail（2 条 P2 都是打给**评审期间被并发会话改写的 rev29 记录**），
  恢复该记录后 r2 **pass-with-notes**，P0/P1/P2 全 0，只有非阻断 notes。
- `rev30` 的 `drawing_hash=058659a318d160753a85252a7223a092a75a43043545c26b4862aba8625e191f`；
  md SHA256=`db18e0b31de776f37f36dd10b5a420be2609833196b34c63d3f18a0d34a4f611`，195143 字节。
- 注册门在 `%TEMP%` 全仓副本里跑 `--stage full` **退出 0**。

## 1. 五处修正（逐条 before → after）

| # | 位置 | before | after | 依据 |
|---|---|---|---|---|
| 1 | `drawings/DRW-0001.md:54` | `PRD-0001 **rev33**（133accf1…）：61 REQ / 80 AC。` | `PRD-0001 **rev33**（133accf1…）：152 REQ / 178 AC。` | `py -c` 从 `prd/PRD-0001.md` 现算：rev33 / 152 requirements / 178 acceptance |
| 2a | `:3457` X-07 | `C-13 退出 0：里程碑提案与当前 PRD rev11 一致，6 个里程碑覆盖 61 条需求；…` | `C-13（{python} -m codist.milestones check docs/MILESTONES.draft.md）退出 0 且无 finding 输出：该文件钉 PRD rev33（133accf1…），validate 逐条判「每条 REQ 恰有一个里程碑归属」，docs/MILESTONES.draft.md 的 11 个里程碑覆盖 PRD rev33 的 152 条 REQ（正文里 rev20 的「六个里程碑 / 61 条」是标明保留的历史快照，不是现行计数）；…` | C-13 真跑输出为空、退 0；`milestones.validate` 逐条查 `E_MS_REQ_ORPHAN`/`E_MS_REQ_DUP`；草稿解析出 11 个里程碑、152 条需求 |
| 2b | `:3487` X-12 | `C-20 退出 0：输出同时含 rev11 与 61 条需求（两次包含断言）；…` | `C-20 退出 0：输出同时含 rev33 与 152 条需求（两次包含断言；版本号与条数由 tests/test_milestones_propose_prd.py 的 current_prd() 从 prd/PRD-0001.md 现算，不是写死）；…` | 测试模块的 `current_prd()` + C-20 真跑（4 tests OK） |
| 2c | `:3656` C-13 的 `expect` | `milestones check 退出 0：提案与当前 PRD rev33 一致（EP-09）` | `milestones check 退出 0 且无 finding 输出：docs/MILESTONES.draft.md 钉 PRD rev33（133accf1）一致，该文件 11 个里程碑覆盖 PRD rev33 的 152 条 REQ（EP-09）` | 同上 C-13 实跑 |
| 2d | `:3716` C-20 的 `expect` | `…输出含 rev33 与 61 条需求…` | `…输出含 rev33 与 152 条需求…` | C-20 实跑 |
| 3 | `:3812` C-28 的 `expect` | `milestones propose 退出 0 且 docs/plan.milestones.json 的 sha256 不变，AC-29` | ``milestones propose 退出 0：首行 `PRD PRD-0001 rev33：152 条需求`，且 docs/plan.milestones.json 的 sha256 不变，AC-29`` | C-28 实跑首行；跑前跑后计划文件哈希不变 |
| 4 | `:4009-4014` `handover` | 一条 `{"module":"ledger","to_drawing":"DRW-0014","to_task":"T08","capability_ref":"dispatch/M4/A4/prompt.md#3"}` | **删除**（`handover` 只剩 plan_model / milestones / plan / ledger_store 四条） | 见 §2：派工单只要求 T08 集成复跑、DRW-0014 的 `handover[]` 无 ledger、`owner_of` 仍解析到 DRW-0002/T09 |
| 5 | `:4010-4015` `confirmation` | `at=2026-11-17T23:30:00+08:00`（未来）、`capability_ref=…A1-continue-DRW-0001#milestone-override`、`drawing_hash=82aad9cf…` | `at=2026-11-17T20:41:03+08:00`（实际写盘，晚于 dry-run mtime `20:40:53`）、`capability_ref=operator@2026-11-17T20:35+08:00:A1-DRW-0001-rev30#milestone-override`（账本 seq262）、`drawing_hash=058659a3…`（重算） | 账本 seq262 的 payload；重算见 §3 |

同轮只另外改了 `revision` 29 → 30（rev30 的必要字段）。**没有加删任务/步骤/交付物/断言。**

## 2. 为什么删掉 `ledger → DRW-0014/T08`（fact check，不靠猜）

1. `dispatch/M4/A4/prompt.md` §3 的 T08 行只写「集成门禁与离线复跑」，关键命令里含
   `ledger verify --full`，交付物是 `dispatch/DRW-0014/T08/receipt.md`；**没有任何一句把
   `ledger` 模块的所有权移交给 T08**。
2. `drawings/DRW-0014.md` 的 `handover[]` 共 17 条（`prd`→T06、`ledger_core`→T07、
   `claims`/`sources`→T08 等），**没有 `ledger`**；它的 T08 只是 `authority_of` 引用
   `ledger#main`（引用不等于移交记录）。
3. 只读复算：`ownership.owner_of('DRW-0001','src/codist/ledger.py')`、`owner_of('DRW-0014', …)`
   都返回 **DRW-0002/T09**（DRW-0002 的 `handover[]` 才是生效条目）。rev29 加的这条移交
   在生效表里是 no-op，且 `capability_ref` 指的文件并不支持它。

→ 判定「没有真发生过」，按授权删除。删除后 `check_registration` 无 `E_OWNER_DUPLICATE`
（`ledger` 仍由 DRW-0002 的条目覆盖），副本 `--stage full` 退 0 也复证了这一点。

## 3. rev30 的制品哈希与时间

| 项 | 值 |
|---|---|
| `drawing_hash` | `058659a318d160753a85252a7223a092a75a43043545c26b4862aba8625e191f`（前 8 位 `058659a3`） |
| md SHA256 | `db18e0b31de776f37f36dd10b5a420be2609833196b34c63d3f18a0d34a4f611` |
| md 字节数 | `195143`（rev29 是 194714） |
| `confirmation.at` | `2026-11-17T20:41:03+08:00`（dry-run mtime `2026-11-17T20:40:53+08:00`，晚于它） |
| pin | PRD-0001 rev33（`133accf1…`）、ARCH-0001 rev19（`9377c816…`） |
| 评审记录 | `reviews/DRW-0001.rev30.review.json`（`pass-with-notes`，0 findings，2 exits） |

## 4. rev30 干跑（只跑受影响的步骤）

追加在 `dispatch/DRW-0001/dry-run.md` 的 `## rev30 干跑`，原始输出在
`dispatch/A1-DRW-0001/run/rev30/*.out`：

| 步骤 | cmd | exit | 摘要 |
|---|---|---:|---|
| T03 C-13 | `py -m codist.milestones check docs/MILESTONES.draft.md` | 0 | 无 stdout/stderr（零 finding） |
| T03 C-20 | `py -m unittest tests.test_milestones_propose_prd` | 0 | `Ran 4 tests … OK` |
| T03 C-28 | `py -m codist.milestones propose --prd prd/PRD-0001.md` | 0 | 首行 `PRD PRD-0001 rev33：152 条需求` |
| T04 C-04 / T03 C-05 | `py -m codist.plan --check` | 2 | `E_PROGRESS_STALE`：派生读工作树图纸，rev30 未注册；改前同一命令退 0。**按授权不跑 `plan --write`**，注册后由督导一次写完 |
| T04 C-02 / T03 C-04 | `py -m codist.plan --write` | 未跑 | 授权明令不跑；等价判据是上一条 `--check`（为 0 时 `--write` 产物与现场派生逐字节相同） |

## 5. 评审轮数与最终 findings

| 轮 | 结论 | 内容 |
|---|---|---|
| rev30 r1 | fail | 2 条 P2，都指向**评审期间被并发 rev29 会话改写的** `reviews/DRW-0001.rev29.review.json`（当时 `at=2026-11-18T00:05`、9 findings、brief 混入 r3）；不是 rev30 图纸内容的问题 |
| rev30 r2 | **pass-with-notes** | P0/P1/P2 = 0；P3 notes：list 只剩约定排除项、删移交后无属主冲突、撤回五处修订后哈希可精确回到 rev29 的 `82aad9cf` |

评审者全程只读、未跑测试套件；`exits` 两次真实调用（r1/r2）记在 rev30 记录里。

## 6. rev29 评审记录的纠错

`reviews/DRW-0001.rev29.review.json` 改成：

- `conclusion: "fail"`（不是预填的 pass）；
- 7 条 findings：r1 的 2 条 P2（full-copy 收据不可复核、干跑 expect 与实际不符）+
  r2 的 1 P1（预填 pass）+ 3 P2（注册前提被推翻、材料哈希过期、61/152）+ 1 P3
  （新增 ledger→DRW-0014/T08 移交无说明）；**去掉**只在「记录未落」时成立的 r1 P1；
- `exits` 记两次 codex 调用（r1/r2）；
- `brief` 写明「rev29 由施工会话越权注册（账本 seq260）；记录曾预填 pass（r2 抓到），
  本轮据实改写为 fail，是纠错不是新评审」；
- `at=2026-11-17T20:54:30+08:00`（实际写盘，非未来）。

## 7. 并发事故（必须知道）

本轮施工期间，**另一个并发的 rev29 施工会话**仍在同一工作区活动（20:39–20:51）：

- 它追加了 `codex-r3/r4/r5`、把 `reviews/DRW-0001.rev29.review.json` 改写成 9 条 findings、
  `at=2026-11-17T21:30:00`（未来）且 `conclusion=pass` 的版本（r5 只核了 materials，材料收口版
  SHA256 `a32aaffd…`，7560 字节）；
- 它在 20:45 重新写过 `drawings/DRW-0001.md`（字节未变，仍是 rev30 的 `db18e0b3…`）；
- 它写了自己的 `report.md` / `receipt.md` / `blocked.md`（rev29 口径）。

处置：把它的材料收口版留档到 `dispatch/A1-DRW-0001/rev29-review-r5-superseded.json`，
把它的报告/回执留档到 `report.rev29.md` / `receipt.rev29.md`，然后按本轮授权写回 r1/r2 纠错版。
**如果督导认为 rev29 应保留 r1–r5 的 9 条记录，请以留档版为准并另开一轮**——本轮授权只允许
按 r1/r2 纠错，且不允许未来时间。

## 8. 自检

- `py -m codist.drawing check --stage list drawings/DRW-0001.md` → **exit 0**，只剩两条
  `W_ORDER_DECLARED_ONLY`（评审记录落盘后 `E_PLACEHOLDER_MISSING` 已消失）。
- `py -m codist.review check --type drawing --root .` → **exit 0**（`records=ok`）。
- 整仓（含 `.git`）`robocopy` 到 `%TEMP%` 副本跑
  `py -m codist.drawing check --stage full drawings/DRW-0001.md` → **exit 0**，只剩两条
  `W_ORDER_DECLARED_ONLY`。命令/退出码/尾部见 `dispatch/A1-DRW-0001/run/rev30-full-copy.out`；
  副本已删除，真仓库的 `ledger/`、`drawings/REGISTRY.json` 未动。

## 9. 硬规矩对照

- **没注册**：真仓库 `ledger/current.jsonl` 末条仍是 seq262（`operator.override`），
  `drawings/REGISTRY.json` 的 DRW-0001 最新仍是 rev29，没有 `drawings/DRW-0001.rev30.json`。
- **没 Git**：没有执行任何 `git` 命令。
- **没碰账本**：只读；没有 append/rotate/recover。
- **没跑 `plan --write`**：`docs/PROGRESS.md` 未改。
- `--stage full` 只在 `%TEMP%` 副本跑。
- 报告在评审记录落盘之后写（本文件）。
