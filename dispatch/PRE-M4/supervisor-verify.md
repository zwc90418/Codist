# PRE-M4 督导复核（2026-11-05）

## 0 结论

**接受交付。** worker 的三份文档改动与 `dispatch/PRE-M4/**` 在边界内，逐条抽检未发现假勾选；
codex 三轮 `P0=0 / P1=0 / P2=0` 与 `DONE.md` 一致。督导随后补了 `milestones.confirmed` **seq166**
（plan rev7 / prd_rev17），复跑 M3 收口 `ok:true` / `gaps:[]` / `event_digest_matches:true`，
**未重收口**；本轮账本净增 **1 条**。

## 1 边界与工作树

- 交付时 `git status --porcelain` 只有 `M docs/{TODO,HANDOFF_TWO_MACHINES,M2-EXECUTABILITY-DESIGN}.md`
  与 `?? dispatch/PRE-M4/`；`tests/fixtures` 干净；无 `src/**`、`tests/**`、`drawings/**`、`prd/**`、
  `arch/**`、`reqdiscuss/**`、`ledger/**`、`docs/closure/**`、历史 `dispatch/**`、`reviews/**` 改动。
- 与派工边界一致；未跑全量测试与 closure（正确——本轮若跑 closure 会写脏夹具，实际由督导在收口复跑时验证）。

## 2 抽检（独立复核，不采信报告）

| 抽检 | 结果 |
|---|---|
| `E_TERM_UNDEFINED` 等 7 码 / 5 个 amend 码 / 3 个 reopen 码 / `BLOCK_AMEND_BUDGET` / `E_ENTRY_RELABELED` | 全部命中 `src/codist/{codes,drawing_codes,drawing,drawing_checks,flow_model}.py` |
| 测试文件与类名（`NewRevisionPinsLatestTest`、`CrossDependencyTest/CrossCycleTest/DependencyOrderTest`、`SkipFoldTest` 等 5 类、`EntryFamilyRelabelTest`、`ReopenBoundaryTest`） | 全部存在；用例数 `test_drawing_amend` 20、`test_claims_strict` 47、`test_skip_resume` 31，与报告一致 |
| 账本 seq153/154 = `DRW-0001` rev28 override/validated | 一致 |
| 图纸哈希 `a7f24df2…`(0001r28)、`db8a0d29…`(0002r25)、`f8293f35…`(0003r16)、`713236ae…`(0004r5) | 与 `drawings/REGISTRY.json` 及账本 `payload.drawing_hash` 逐字一致 |
| `EVENT_TYPES` = 36 | 一致 |
| `milestones.confirmed` = 17 条（交付时），最新 seq85/rev6 | 一致 |
| claims = 1129 条，`basis` clause 738 / section 391 | 一致 |
| `REQ-25` / `REQ-52` 文本 | 均为“闭集规模由代码常量决定、PRD 不写字面量”，`46→51` 的字面量债确已不存在 |
| TODO 计数 | 交付后 `- [ ]` 31 / `- [x]` 69（开工 56/44，勾 25）与报告一致 |
| `plan --check` / `claims check --strict` / `sources check` / `milestones check` | 全部 exit 0 |

## 3 发现与处置

1. **派工文的错误（我写的）**：`reviews/DRW-0004.rev5.md` 实际不存在，A3 的评审记录在
   `dispatch/M3/A3/report.md`。worker 没有伪造收据，只在 `prompt.md` 与 triage #54 注明——处置正确。
   *遗留观察*：`DRW-0004` rev5 注册时没有独立的 `reviews/<id>.rev5.md`（rev3/rev4 都有），
   属 M2/M3 交界处的记录习惯断点；本轮不新开债务，已在 triage #54 留痕，M4 若再动该图时补。
2. **`dispatch/PRE-M4/tools/apply-todo.py`（15 KB 一次性脚本）**：保留作“改了什么”的可复核留痕，
   header 已写 one-shot；不进入 `src/` 与测试发现路径，无运行时影响。
3. **#39「校验器缺两条码」未勾**：前半（`E_RED_*`）已落地、后半（`machine` 的 run 必须断言内容）
   未落地。worker 在 codex round1 P1 后改回 `- [ ]` 并写清 owner/到期（M4）——处置正确。
4. **测试数 1808**：worker 只做了静态计数（`def test_` = 1808）且无代码改动。督导在收尾时补跑全量：
   `py -m unittest discover -s tests -t .` → **Ran 1808 tests / OK / exit 0**（195.4s），跑完工作树干净。
   与文档口径一致，不再有“只有静态计数”的保留。

## 4 督导账本动作（本轮唯一 1 条）

| seq | 事件 | 内容 | 验证 |
|---|---|---|---|
| 166 | `milestones.confirmed` | plan rev7，`prd_rev=17`，6 里程碑 / 90 REQ | `milestones check` 0、`plan --check` 0、`docs/plan.milestones.json` 字节未变 |

- `closure check --milestone M3 --json`：`ok:true` / `gaps:[]` / `event_digest_matches:true`
  （digest `eb628d84…` 未变）→ **不重收口**。收据：`dispatch/PRE-M4/closure-check-m3.txt`。
- 复跑确实写脏三个一次性夹具，已按 `design-notes.md` §1 复位；`git status` 回到只有预期文件。
- 全量：`py -m unittest discover -s tests -t .` → **1808 tests / OK / exit 0**（195.4s），跑完工作树干净。

## 5 未关闭（留 M4，不在本轮）

- 夹具隔离（图纸步骤改“先复制再跑”）、B3 四档语义、review 机器化、`#39` 后半、PRD rev18 相关、
  `arch` G-1/G-2 实现——逐条 owner/到期见 `docs/TODO.md` 的 pre-M4 triage 表。
