# DRW-0013 干跑记录（rev1）

- 图纸：`dispatch/M3/B1c/DRW-0013.candidate.md`（`codist/drawing@6`，DRW-0013 rev1，M3）。
- 本稿标识：`rev1`，`drawing_hash` 前 8 位 `81a2e28f`（完整值见候选文件与报告）。
- 干跑方式：两轮。第一轮把候选交给没有出图上下文的只读复核者（子代理，未参与起草），只读不实现、
  不跑命令、不改任何文件，回报“任务边界 → 判据映射 → 缺口”；第二轮再交给另一个只读对抗复核者，
  逐条对着 `drawing.py` / `drawing_selfproof.py` / `entry_authority.py` / `prd_revision.py` /
  `checklist.py` 的**现有实现**核，专找会让注册或步骤跑不通的 P0/P1。
- 结论：骨架成立（7 个任务、6 个入口、20 条 wiring；8 条 machine 断言逐条绑到本任务真实
  `steps[].run.id` 且都在 `done_when.evidence` 里）。两轮共给出 13 条缺口，逐条处置见下。

## 1 复核者确认成立的部分

1. PRD pin（`PRD-0001` rev17 `fbf19548…`）与 ARCH pin（`ARCH-0001` rev3 `42e3bd4f…`）与 registry 一致；
   5 个模块的组件/层都在 ARCH rev3 里。
2. 8 条 AC 的 verify 目标文件都不存在，所以 `check --stage list` 只剩 8 条 `E_AC_UNREACHABLE`；
   `--no-strict` 只跳过这一段（`src/codist/drawing.py` 的严格门），与图首说明一致。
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
| 10 | 改图：编排与读盘移到 `prd_revision#review_gate`（service，由既有 `check_milestone` 调用），`checklist` / `prd_duplicates` / `arch_review` 只留纯函数；T04 增 D-08 与 `prd_revision#review_gate` 符号、W-20 接线 |
| 11 | 改图：图纸注册口只判 infrastructure 登记（基线不得再登记、owner ≤10、点名真实能力）；“未认领的新码/开关被拒”归仓库级 `tests.test_code_capability_trace`，§4 与 D-01 同步 |
| 12 | 改图：`at` 的判据限定在“未注册版本的首张图注册”；rev17 的记录是回溯证据，门对该版本不触发（§2 新增一段说明） |
| 13 | 不改图：`_check_dry_run` 只判文件存在、是这一稿（`rev1` 或 hash 前 8 位）与缺口逐条处置，不要求任务声明；干跑记录是 B1 派工产物（与 B1a/B1b 同型）。已用临时根探针复跑 `_check_dry_run`，findings 为空 |

以上 13 条已全部处置（当前 `drawing_hash` 前 8 位 `81a2e28f`）。干跑之后复跑：

- `{python} -m codist.drawing check --stage list dispatch/M3/B1c/DRW-0013.candidate.md --root . --no-strict` → exit 0 / pass
- 同命令去掉 `--no-strict` → 只剩 8 条 `E_AC_UNREACHABLE`（八个测试文件要等 B5）
- `{python} -m codist.drawing audit …` → 同样只有这 8 条（注册态门不在体检范围）
- 把候选临时复制进一个空根、带上本文件的 `_check_dry_run` 探针 → `findings: []`

### 3.1 第二轮 5 条 P2 的核对结果（不成立或已被 check 覆盖）

| P2 | 核对结果 |
|---|---|
| 5 个模块是否都在 ARCH rev3 | 成立：`arch/ARCH-0001.md` 的机器块里 5 个模块与 2 层都在；`check` 没有 `E_ARCH_MODULE_UNKNOWN` / `E_ARCH_LAYER_UNKNOWN` |
| `capability_ref` 指向 `dispatch/M3/B1c/prompt.md#2` 是否存在 | 成立：文件由督导写，`## 2 图纸要求` 是模块白名单；`ownership` 只判非空字符串 |
| `milestone_confirmed(M3)` 与 M3 的 `after` 收口 | 成立：`docs/plan.milestones.json` 有 M3、`after:["M2"]`；M2 已收口，`check_milestone` 零 finding |
| 新建 fixtures 目录是否被别的图认领 | 不成立：`created` 只在评审/施工口判，且 DRW-0011/0012 没有声明这些路径；注册口不看 `created` 的归属 |
| X-07（manual）与 `touches:["output"]` 的闭集 | 成立：`expected` 只许 machine/manual，manual 不许绑 run；`touches:["output"]` 触发 `determinism` 声明，T03/T05 都已写全 |
