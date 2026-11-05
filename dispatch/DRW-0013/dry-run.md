# DRW-0013 干跑记录（rev1）

- 图纸：`dispatch/M3/B1c/DRW-0013.candidate.md`（`codist/drawing@6`，DRW-0013 rev1，M3）。
- 本稿标识：`rev1`，`drawing_hash` 前 8 位 `1c0887e6`（完整值见候选文件与报告）。
- 干跑方式：两轮。第一轮把候选交给没有出图上下文的只读复核者（子代理，未参与起草），只读不实现、
  不跑命令、不改任何文件，回报“任务边界 → 判据映射 → 缺口”；第二轮再交给另一个只读对抗复核者，
  逐条对着 `drawing.py` / `drawing_selfproof.py` / `entry_authority.py` / `prd_revision.py` /
  `checklist.py` 的**现有实现**核，专找会让注册或步骤跑不通的 P0/P1。
- 结论：骨架成立（7 个任务、6 个入口、19 条 wiring；8 条 machine 断言逐条绑到本任务真实
  `steps[].run.id` 且都在 `done_when.evidence` 里）。两轮共给出 13 条缺口，逐条处置见下；
  B1c-fix 轮又按 codex 的 9 条 P1/P2 补了 9 条缺口（第 14–22 条）。

## 1 复核者确认成立的部分

1. PRD pin（`PRD-0001` rev17 `fbf19548…`）与 ARCH pin（`ARCH-0001` rev3 `42e3bd4f…`）与 registry 一致；
   5 个模块的组件/层都在 ARCH rev3 里。
2. 第一轮干跑时 8 条 AC 的 verify 目标文件都不存在，`check --stage list` 只剩 8 条
   `E_AC_UNREACHABLE`；B5a 落盘八个测试文件后这些已消失。正式命令现在一律 **strict**
   （不带 `--no-strict`），该开关只用于诊断。
3. `docs/capability-baseline.json`、`src/codist/evaluate.py`、`reviews/PRD-0001.rev17.review.json`、
   `dispatch/DRW-0013/` 都还不存在，可以作 `created`。
4. T03 / T06 的边界与入口清楚；T07 的 14 步覆盖 6 个入口 e2e 与 8 条 AC。

## 2 缺口

1. W-01…W-07 的 negative 是用法错（`--stage bogus` / `--bogus`），断线也照样退同样的码，证明不了接线。
2. T02 的 authority 符号 `impact_report` / `scan_impact` 在现有 `prd_revision.py` 里不存在，图里没写
   “新增符号”还是“扩 `changed_refs`”，也没写既有三改动语义怎么保全。
3. T02 的 C-02 写“夹具根上 exit 0”，但夹具里放了 scope 命中的图时 `scan` 必然退 2，两处对不上。
4. T04 的坏记录路径不存在（声明了 `bad/`，negative 却写父目录的 `record-incomplete.json`）。
5. “注册被拒”的证据落在 `codist.evaluate` 上，而 REQ-68 明说评估器不是门禁；图里没写清两码事。
6. 能力基线与真实码表/子命令没有对账步骤，`inventory` 从哪来也没写，基线可被随手加条目洗掉。
7. 同图内多任务共写一个模块（`checklist` / `evaluate` / `arch_review` / `prd_duplicates`）的写权口径没写。
8. T07 的收据只有 `.json`，缺同批的人类可读 `.md` 与独立评审收据路径，X-07 无处可核。

第二轮（对抗复核，对着现有实现核）：

9. AC-85 要求改 `source_refs` / `glossary` / `out_of_scope` / acceptance 链接后 `changed_refs` 非空，
   而现图又写“`changed_refs` 原义一字不动”——两者互斥，AC-85 按现描述不可满足。
10. 阻断门要判 `(prd_id, rev)` 是否已注册，但 `checklist` 是 domain（`may_depend_on: []`），读账本
    会命中本图自己的 `forbidden_edges`（domain→io）。
11. 棘轮写“本图入口引入的开关必须被 REQ/AC 认领”会打中本图 EP-03…EP-06 的新开关（自指），
    而机器块没有“开关→REQ/AC”的字段可消费。
12. `blind_extraction.at` 要求“早于注册”，但 rev17 早已注册，M3 的记录只能晚于它。
13. 干跑文件 `dispatch/DRW-0013/dry-run.md` 没有任何任务声明（被质疑会报 `E_DRY_RUN_MISSING`）。

## 3 处置

| # | 处置 |
|---|---|
| 1 | 改图：W-01…W-07 换成语义负例（`capability-trace/bad` 未认领能力、`prd-revision-impact/bad` 命中图、`evaluate/bad` 缺必需输入），都期望 2；用法错不再当接线证据 |
| 2 | 改图：D-01 写明新增 `impact_report(old,new)` 与 `scan_impact`；七类进 `changed_refs`，既有三类判据不变；T02 增 C-03 跑 `tests.test_prd_revision` 作回归 |
| 3 | 改图：根夹具只放不命中/只改措辞的图（exit 0），命中图移进 `bad/` 子根并作为 W-03/W-04 的负例（exit 2） |
| 4 | 改图：坏记录统一放 `tests/fixtures/prd-review/bad/record.json`，EP-04 与 W-08…W-12 的 negative 全部改到该路径 |
| 5 | 改图：§2.1 与 §4 写明“记录形状坏 = 输入坏 = 2；评估器只报不改；注册拒绝的证据是 AC-97/98/99/100 直接调注册口同一函数”；W-08…W-19 的 negative 只声称证明 validator 会拒 |
| 6 | 改图：D-02/D-03/§4 写明 inventory 权威来源（`DRAWING_CODES` + `CODES` + 各 CLI 的 subparsers/开关只读枚举），C-01 增“基线集合 == 当前枚举集合”断言 |
| 7 | 改图：§1 增写权口径——`authority_of` 只作引用，写权按 `task_modules` 判；同图多任务共写一模块以各自声明的符号为界，`handover.to_task` 只表达收口后承接 |
| 8 | 改图：T07 增 `reviews/PRD-0001.rev17.review.md` 与 `dispatch/DRW-0013/T07/codex-review.md` 两个交付物与 `created`，X-07 点名这两个路径 |
| 9 | 改图：`changed_refs` 扩到七类（既有三类判据不变）；§4 与 D-01/X-03 同步改口径，不再写“原义一字不动” |
| 10 | 改图：编排与读盘移到 `prd_revision#review_gate`（service，由既有 `check_milestone` 调用），`checklist` / `prd_duplicates` / `arch_review` 只留纯函数；T04 增 D-08 与 `prd_revision#review_gate` 符号（W-20 在 B1c-fix 删除，见第 18 条） |
| 11 | 改图：图纸注册口只判 infrastructure 登记（基线不得再登记、owner ≤10、点名真实能力）；“未认领的新码/开关被拒”归仓库级 `tests.test_code_capability_trace`，§4 与 D-01 同步 |
| 12 | 改图：`at` 的判据改成“复核时点早于该 PRD 版本注册（从 `prd/REGISTRY.json` 取 `at` 并解析比较）”；门在“还没有任何已注册图钉它”时触发，rev17 已有已注册图覆盖，记录是回溯证据（B1c-fix 第 15 条再收紧） |
| 13 | 不改图：`_check_dry_run` 只判文件存在、是这一稿（`rev1` 或 hash 前 8 位）与缺口逐条处置，不要求任务声明；干跑记录是 B1 派工产物（与 B1a/B1b 同型）。已用临时根探针复跑 `_check_dry_run`，findings 为空 |

以上 13 条已全部处置（当前 `drawing_hash` 前 8 位 `1c0887e6`）。干跑之后复跑：

以下命令在 B5a + B1c-fix 之后实跑（`PYTHONPATH=src`）：

- `{python} -m codist.drawing check --stage list dispatch/M3/B1c/DRW-0013.candidate.md --root .` → exit 0 / pass（strict 也过，八个测试文件已落盘）
- `{python} -m unittest discover -s tests` → 全过（见 `dispatch/M3/B1c-fix/report.md`）
- `{python} -m codist.prd_revision scan --root .` → exit 0 / pass
- 候选机器块里的 19 条 wiring 按 B1c-fix 复审意见重新对齐：W-09…W-19 的 `from/to` 指向真实包装函数；W-20 删除（报告路径不再经过注册门 `review_gate`，两条路径共用的是 `evaluate` 的三个包装函数，已由 W-08/W-09/W-11/W-13/W-14/W-15/W-16/W-17/W-18/W-19 覆盖）

### 3.1 第二轮 5 条 P2 的核对结果（不成立或已被 check 覆盖）

| P2 | 核对结果 |
|---|---|
| 5 个模块是否都在 ARCH rev3 | 成立：`arch/ARCH-0001.md` 的机器块里 5 个模块与 2 层都在；`check` 没有 `E_ARCH_MODULE_UNKNOWN` / `E_ARCH_LAYER_UNKNOWN` |
| `capability_ref` 指向 `dispatch/M3/B1c/prompt.md#2` 是否存在 | 成立：文件由督导写，`## 2 图纸要求` 是模块白名单；`ownership` 只判非空字符串 |
| `milestone_confirmed(M3)` 与 M3 的 `after` 收口 | 成立：`docs/plan.milestones.json` 有 M3、`after:["M2"]`；M2 已收口，`check_milestone` 零 finding |
| 新建 fixtures 目录是否被别的图认领 | 不成立：`created` 只在评审/施工口判，且 DRW-0011/0012 没有声明这些路径；注册口不看 `created` 的归属 |
| X-07（manual）与 `touches:["output"]` 的闭集 | 成立：`expected` 只许 machine/manual，manual 不许绑 run；`touches:["output"]` 触发 `determinism` 声明，T03/T05 都已写全 |

## 4 B1c-fix 复核新增缺口（codex 复审 P1×8 + P2×1）

14. **评审门被注册态绕开**：旧实现只要 `(prd_id,rev)` 已注册就直接 return，正常“先注册 PRD 再出首图”的版本也能绕过。
15. **盲抽取“晚于注册”永远不执行**：`review_gate` 没传 `registration_at`，比较被短路。
16. **差异处置只判非空**：`pending` / `todo` 仍放行，而 `evaluate` 又把它们当未处置。
17. **能力基线可被“同步追加”洗白**：测试只断言“基线 == 当前枚举”，没有逐条可复核的认领。
18. **声明的符号不存在**：`evaluate#review_gate_atomicity` / `review_gate_capabilities` / `review_gate_architecture` 未实现；`fit_findings` / `extraction_diff` 没有生产调用方；W-12/W-16/W-20 与实际调用链不符。
19. **三个 `bad/` 根缺 `docs/capability-baseline.json`**：负例在读到评审记录前就退 2，删掉目标 validator 也一样。
20. **正式评审记录只评了 90 条 REQ 中的 8 条**，第 83 行把能力清单自身当生产者（自证）。
21. **`evaluate` 静默丢弃坏图**：坏图被跳过仍报 100%，空 `tasks` 也拿满分。
22. **P2 `minimal` 允许省略 `concurrency` / `deployments`**：无法证明“无并发、单部署”。

| # | 处置 |
|---|---|
| 14 | 改 `prd_revision.review_gate`：候选自己已注册（精确命中）→ 跳过；任一已注册图的 `prd{id,rev}` 等于候选钉的版本 → 历史覆盖，跳过；否则（含“PRD 已注册、首图”）必须有评审记录，缺失 `E_DECISION_MISSING`。`tests.test_review_record` 用“PRD 已注册、无已注册图”的临时根做可达反例 |
| 15 | `prd_registration_at` 从 `prd/REGISTRY.json`（或账本**事件顶层** `at`）取注册时刻；`prd_is_registered` 与时刻分开判：已注册但时刻读不到 → 拒，不伪装成未注册；`independent_extraction_issues` 解析两个带时区时间并比较。测试只改 `at`（2999 年）验证真门拒绝，另补账本回退、早于注册正例与“时刻不可读”三类 |
| 16 | 定义闭集 `EXTRACTION_DISPOSITIONS = fixed / merged / added / out_of_scope / kept`，注册门、`evaluate.review.pending[]` 共用；`pending`/`todo`/`open`/空串一律拒；补反例 |
| 17 | 基线每条加 `claimed_by`（REQ/AC 或 `infrastructure:DRW-xxxx/Txx`）；`capability_claim_issues` 真实解析到 PRD rev17 的 acceptance 链接或已注册图纸的 produces/infrastructure；`repo_capability_claims` 从真实 PRD/图纸建认领索引（带 `#` 的 CLI 能力只认具体子命令/开关 token，模块名不兜底），夹具只做反例；另有 `FROZEN_BASELINE_DIGEST` 冻结整份基线，任何条目增删改都必须同时改测试常量 |
| 18 | 在 `evaluate.py` 实现三个包装函数并由 `run_chain` + `prd_revision.review_gate` 调用；`fit_findings` 由 `review_gate_architecture` 调用并进报告 `architecture_warnings`；`extraction_diff` 由 `review_gate_capabilities` 复算并进报告 `extraction_diff`；W-09…W-19 改指向真实符号，W-20 删除（报告路径不再经过注册门，共用包装函数）。新增 `ProductionCallTest` 逐边证明：抽掉目标纯函数后，W-10/W-12/W-16 的测试会红 |
| 19 | 三个 `bad/` 根补 `docs/capability-baseline.json`；坏记录按目标缺陷拆成单缺陷（原子性结论/理由各一份、minimal 并发/部署各一份）；`tests.test_review_gate_roots` 断言具体码/路径，并抽掉**目标判据函数**（不是整个包装函数）验证该码消失 |
| 20 | 重写 `reviews/PRD-0001.rev17.review.json`：覆盖全部 90 条 REQ、86 条原子性候选、90 条架构 verdict；86 条理由逐条带 REQ id 与自身验收/锚点，REQ-69“六条各自独立判定”判 `split`；能力清单从已注册图纸 produces[] 派生（3 条），不拿记录自身当生产者；盲抽取 `extractions` 与 `diff` 方向一致（`missed` 指第二次漏抽）；`test_review_record` 对真实根 + 真实记录跑出 0 finding |
| 21 | `_read_drawings` 任何一份解析失败即 `InputError` 退 2 并点名文件；新增 `drawing.tasks` 机器项，空 `tasks` 进 fail；补“坏图 → 2”“空 tasks → 非 100%”反例 |
| 22 | `minimal_mode` 把 `concurrency` / `deployments` 改为必填并校验闭集与类型：无并发只能 `false`/`0`/`single`/`none`，单部署只能 `1`/`single`；补缺字段与类型反例 |

14–22 已全部处置；第二轮 codex 复审的 P0=0 / P1=4 / P2=3 也逐条处置：账本回退改读事件顶层 `at` 并区分“已注册但时刻不可读”；基线加冻结摘要、带 `#` 的 CLI 只认具体 token；W-10/W-12/W-16 增加逐边生产调用测试；正式记录的理由逐条带 REQ 自身验收/锚点并把 REQ-69 判 `split`；盲抽取方向与两次抽取一致；坏记录拆成单缺陷并对目标函数做对照；正式命令去掉 `--no-strict`；干跑 hash 同步为 `1c0887e6`。当前候选 `drawing_hash` 前 8 位 `1c0887e6`，`drawing check --stage list`（strict）exit 0。
