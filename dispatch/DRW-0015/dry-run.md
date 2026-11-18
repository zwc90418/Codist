# DRW-0015 干跑记录（rev1）

- 图纸：`dispatch/M5/D1/DRW-0015.candidate.md`（`codist/drawing@6`，DRW-0015 rev1，M5）。
- 本稿标识：`rev1`；本文件按 `rev1` 绑定。本文件**不预填成功 seq**；副本实际跑出的
  `drawing_hash`、失败 finding 与阻塞结果记在 `dispatch/M5/D1/report.md`。
- 干跑方式：只在 `%TEMP%` 副本里把候选复制为 `drawings/DRW-0015.md`，补本图的
  `reviews/DRW-0015.rev1.placeholder.json`，再跑 `codist.drawing check --stage list`
  与 `--stage full`；真实仓库的 `ledger/` 不写、不注册、不提交 Git。
- 本图是**施工合同**：7 条 AC 的验收命令逐字进 step，但本图不执行它们，也不把
  “施工轮要跑”写成“本轮已跑”。

## 1 缺口

1. 5 个新模块与对应测试尚未交付：`src/codist/{next,next_model,bootstrap,impact_prd,__main__}.py`
   以及 `tests/test_next*.py`、`tests/test_bootstrap.py`、`tests/test_init_idempotent.py`、
   `tests/test_cli_*.py`、`tests/test_prd_confirm*.py`、`tests/test_claims_init_*.py`、
   `tests/test_impact_prd_*.py`、`tests/test_m5_*.py`。
2. 既有模块 `prd`、`claims`、`claims_store`、`impact`、`drawing_registry` 在既有已注册图里已有
   属主，本图通过 `handover[]` 承接，但承接后的新行为尚未实现。
3. AC-49 的 `{python} -m codist.next` 在 `src/codist/next.py` 交付前被严格门判为
   `E_AC_UNREACHABLE`；本图不写 stub，也不改 AC。
4. PRD-0001 rev21 还没有任何已注册图钉它，首图需要
   `reviews/PRD-0001.rev21.review.json`；当前只有 `PRD-0001.rev21.placeholder.json`，
   严格门会报 `E_DECISION_MISSING`。本图不伪造评审记录。
5. 本图尚未注册：候选**不写 `confirmation`**（待督导签名；`drawing_hash` 前 8 位
   `2b5041d9`），`reviews/DRW-0015.rev1.placeholder.json` 与账本动作由督导做；
   本图不写真实 `ledger/`。
6. codex r1 P1=7、r2 P1=5、r3 P1=2、r4 P1=1；r4 唯一 P1 是 T01/T02 职责合同，待督导裁决；
   r4 的 W-15 同步 P2 已在 r4 后修正。
7. T08 的七个入口 e2e、全量离线、门禁与 `plan --write` 再生一致性只在施工轮执行；
   本图不执行、不注册为已交付。
8. `--stage full` 的副本演练需要本图占位与 PRD rev21 评审记录同时齐全；缺一项即停，
   不靠调低 stage 或 `--no-strict` 绕过。

## 2 处置

| # | 缺口 | 处置 |
|---|---|---|
| 1 | 新模块与测试未交付 | 随施工轮 T01–T07 交付；本图不执行、不注册为已交付 |
| 2 | 既有模块的 M5 承接 | 随 T05/T06/T07 按 `handover[]` 接续；新行为由施工轮收据证明 |
| 3 | AC-49 严格门不可达 | 随 T01 交付 `src/codist/next.py` 后消除；本图不写 stub、不改 AC |
| 4 | PRD rev21 首图评审记录缺失 | 登记为阻塞项交督导裁决：补正式评审记录或调整注册路径；本图不伪造记录 |
| 5 | 本图未注册、候选无签名 | 由督导复核候选、签名并注册；`E_CONFIRMATION_MISSING` 是签名前 full 的预期 |
| 6 | codex r1 P1=7 / r2 P1=5 / r3 P1=2 / r4 P1=1 | r4 唯一 P1 待督导；W-15 P2 已在 r4 后修正 |
| 7 | T08 集成命令未执行 | 随 T08 在临时副本执行并生成收据；本图不把计划写成已跑 |
| 8 | full 演练的前置缺口 | 与第 3、4 项一并交督导；本图只在临时副本做结构演练，不注册 |

## 3 rev2 复核

- 本稿 `revision 2`，`drawing_hash` 前 8 位 `3a2117ba`；相对 rev1 只加了 7 条 `handover[]`（见 §2 第 2 条），任务、AC、范围、缺口 1–8 的处置一律不变。
- 缺口 1–8 的处置仍成立：全部随施工轮 T01–T08 交付；rev2 不新增缺口，也没有把任何缺口写成「已执行」。

## rev3 干跑

- 本稿 `revision 3` / `codist/drawing@7`；`drawing_hash` 前 8 位 `58b5ecee`（完整值见 `receipt.md` 与评审记录）。
- 干跑口径：**38/38 步全跑**。真实仓库只跑只读命令；`codist init` 在空临时目录跑；依赖 rev3 注册事实的步骤（T07/C-01、C-04、C-06，T08/C-07、C-09、C-10）与 T05/T06 的写盘步骤在 `%TEMP%` 的注册副本里跑（该副本先跑 `--stage full` 注册 rev3，再用 `plan --write` 再生 PROGRESS）。逐命令输出在 `dispatch/A1-DRW-0015/run/dryrun/`。
- 命令映射：步骤里的 `{python}` 在干跑中一律解析为当前解释器；写盘步骤的 `cwd` 按上一条映射到空目录/注册副本，图纸里的命令文本未改。
- 缺口处置见文末 `### rev3 缺口处置`。

### T01 next 阶段判定与唯一建议动作

| # | run | cmd | expect | exit | 执行位置 | 输出摘要 | 证据 |
|---|---|---|---|---|---|---|---|
| 1 | C-01 | `{python} -m codist.next` | 0 | **0** | registered-temp-copy | 阶段: dispatch / 建议动作: 派工 DRW-0021/T01「通道配置与串行探针：按 worker_type 的组、优先级探针、全失败落 dispatch.deferred」 | `run/dryrun/T01-01-C-01.out` |
| 2 | C-02 | `{python} -m unittest tests.test_next` | 0 | **0** | registered-temp-copy | Ran 7 tests in 1.652s / OK | `run/dryrun/T01-02-C-02.out` |
| 3 | C-03 | `{python} -m unittest tests.test_next_stage` | 0 | **0** | registered-temp-copy | Ran 13 tests in 0.128s / OK | `run/dryrun/T01-03-C-03.out` |

### T02 next --preflight 阶段缺口预检

| # | run | cmd | expect | exit | 执行位置 | 输出摘要 | 证据 |
|---|---|---|---|---|---|---|---|
| 1 | C-01 | `{python} -m codist next --preflight --json` | 0 | **0** | registered-temp-copy | { / "action": "派工 DRW-0021/T01「通道配置与串行探针：按 worker_type 的组、优先级探针、全失败落 dispatch.deferred」", | `run/dryrun/T02-01-C-01.out` |
| 2 | C-02 | `{python} -m unittest tests.test_next_model_preflight` | 0 | **0** | registered-temp-copy | Ran 8 tests in 0.015s / OK | `run/dryrun/T02-02-C-02.out` |
| 3 | C-03 | `{python} -m unittest tests.test_next_model_preflight_readonly` | 0 | **0** | registered-temp-copy | Ran 2 tests in 0.028s / OK | `run/dryrun/T02-03-C-03.out` |

### T03 init 空目录骨架与幂等

| # | run | cmd | expect | exit | 执行位置 | 输出摘要 | 证据 |
|---|---|---|---|---|---|---|---|
| 1 | C-01 | `{python} -m codist init demo` | 0 | **0** | empty-temp-dir | 已创建 demo 骨架：prd, arch, drawings, docs, reviews, dispatch, ledger, reqdiscuss/demo / OWNERS.json: 已创建 | `run/dryrun/T03-01-C-01.out` |
| 2 | C-02 | `{python} -m unittest tests.test_bootstrap` | 0 | **0** | registered-temp-copy | Ran 4 tests in 0.023s / OK | `run/dryrun/T03-02-C-02.out` |
| 3 | C-03 | `{python} -m unittest tests.test_init_idempotent` | 0 | **0** | registered-temp-copy | 已创建 demo 骨架：prd, arch, drawings, docs, reviews, dispatch, ledger, reqdiscuss/demo / OWNERS.json: 已创建 / Ran 4 tests in 0.041s / OK | `run/dryrun/T03-03-C-03.out` |

### T04 统一入口与 --help 可发现性

| # | run | cmd | expect | exit | 执行位置 | 输出摘要 | 证据 |
|---|---|---|---|---|---|---|---|
| 1 | C-01 | `{python} -m codist --help` | 0 | **0** | registered-temp-copy | usage: codist [-h] / {init,next,prd,claims,impact,drawing,arch,milestones,plan,ledger,sources,prd_revision,review_debt,review,findings,portability,doctor} / {init,next,prd,claims,impact,drawing,arch,milestones,plan,ledger,sources,prd_revision,review_debt,review,findings,portability,doctor} | `run/dryrun/T04-01-C-01.out` |
| 2 | C-02 | `{python} -m unittest tests.test_cli_entry` | 0 | **0** | registered-temp-copy | Ran 7 tests in 2.925s / OK | `run/dryrun/T04-02-C-02.out` |
| 3 | C-03 | `{python} -m unittest tests.test_cli_help` | 0 | **0** | registered-temp-copy | Ran 3 tests in 0.309s / OK | `run/dryrun/T04-03-C-03.out` |
| 4 | C-04 | `{python} -m unittest tests.test_cli_install` | 0 | **0** | registered-temp-copy | Ran 2 tests in 18.025s / OK | `run/dryrun/T04-04-C-04.out` |
| 5 | C-05 | `{python} -m unittest tests.test_cli_errors` | 0 | **0** | registered-temp-copy | Ran 9 tests in 2.637s / OK | `run/dryrun/T04-05-C-05.out` |

### T05 prd confirm 摘要重算与拒收

| # | run | cmd | expect | exit | 执行位置 | 输出摘要 | 证据 |
|---|---|---|---|---|---|---|---|
| 1 | C-01 | `{python} -m codist prd confirm prd/PRD-0001.md` | 0 | **0** | registered-temp-copy | PRD-0001 rev33 已确认（未改动）：digest=aec1957b3b33f3356aa10b2ff5c40578e099c460d7b8596cc7080b8ae8432fc8 prd_hash=133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5 | `run/dryrun/T05-01-C-01.out` |
| 2 | C-02 | `{python} -m unittest tests.test_prd_confirm` | 0 | **0** | registered-temp-copy | Ran 5 tests in 0.325s / OK | `run/dryrun/T05-02-C-02.out` |
| 3 | C-03 | `{python} -m unittest tests.test_prd_confirm_mismatch` | 0 | **0** | registered-temp-copy | Ran 3 tests in 0.156s / OK | `run/dryrun/T05-03-C-03.out` |
| 4 | C-04 | `{python} -m unittest tests.test_prd_confirm_idempotent` | 0 | **0** | registered-temp-copy | Ran 2 tests in 0.438s / OK | `run/dryrun/T05-04-C-04.out` |

### T06 claims init --write 增量合并

| # | run | cmd | expect | exit | 执行位置 | 输出摘要 | 证据 |
|---|---|---|---|---|---|---|---|
| 1 | C-01 | `{python} -m codist.claims init --write` | 0 | **0** | registered-temp-copy | reqdiscuss/codist/claims.json：未改动（新增 0 条，保留 1335 条，共 1335 条） | `run/dryrun/T06-01-C-01.out` |
| 2 | C-02 | `{python} -m unittest tests.test_claims_init_merge` | 0 | **0** | registered-temp-copy | Ran 4 tests in 0.266s / OK | `run/dryrun/T06-02-C-02.out` |
| 3 | C-03 | `{python} -m unittest tests.test_claims_init_reset_gate` | 0 | **0** | registered-temp-copy | Ran 6 tests in 0.432s / OK | `run/dryrun/T06-03-C-03.out` |
| 4 | C-04 | `{python} -m unittest tests.test_claims_init_idempotent` | 0 | **0** | registered-temp-copy | Ran 3 tests in 0.026s / OK | `run/dryrun/T06-04-C-04.out` |

### T07 impact prd-candidates 差异与 scope 映射

| # | run | cmd | expect | exit | 执行位置 | 输出摘要 | 证据 |
|---|---|---|---|---|---|---|---|
| 1 | C-01 | `{python} -m codist.impact prd-candidates prd/PRD-0001.md` | 0 | **0** | registered-temp-copy | PRD 候选集：requirements=0 acceptance=0 / requirements: added=[] removed=[] changed=[] | `run/dryrun/T07-01-C-01.out` |
| 2 | C-02 | `{python} -m unittest tests.test_impact_prd_candidates` | 0 | **0** | registered-temp-copy | Ran 9 tests in 0.002s / OK | `run/dryrun/T07-02-C-02.out` |
| 3 | C-03 | `{python} -m unittest tests.test_impact_prd_no_mapping` | 0 | **0** | registered-temp-copy | Ran 4 tests in 0.515s / OK | `run/dryrun/T07-03-C-03.out` |
| 4 | C-04 | `{python} -m unittest tests.test_impact_prd_readonly` | 0 | **0** | registered-temp-copy | Ran 1 test in 0.153s / OK | `run/dryrun/T07-04-C-04.out` |
| 5 | C-05 | `{python} -m unittest tests.test_impact_affected_lower_bound` | 0 | **0** | registered-temp-copy | Ran 8 tests in 1.281s / OK | `run/dryrun/T07-05-C-05.out` |
| 6 | C-06 | `{python} -m codist.impact check` | 0 | **0** | registered-temp-copy | 记录可用：arch/impacts/PRD-0001.rev33__ARCH-0001.rev19.json（等级 none） | `run/dryrun/T07-06-C-06.out` |

### T08 M5 集成验证与计划再生一致性

| # | run | cmd | expect | exit | 执行位置 | 输出摘要 | 证据 |
|---|---|---|---|---|---|---|---|
| 1 | C-01 | `{python} -m codist.next` | 0 | **0** | registered-temp-copy | 阶段: dispatch / 建议动作: 派工 DRW-0021/T01「通道配置与串行探针：按 worker_type 的组、优先级探针、全失败落 dispatch.deferred」 | `run/dryrun/T08-01-C-01.out` |
| 2 | C-02 | `{python} -m codist next --preflight --json` | 0 | **0** | registered-temp-copy | { / "action": "派工 DRW-0021/T01「通道配置与串行探针：按 worker_type 的组、优先级探针、全失败落 dispatch.deferred」", | `run/dryrun/T08-02-C-02.out` |
| 3 | C-03 | `{python} -m codist init demo` | 0 | **0** | empty-temp-dir | 已创建 demo 骨架：prd, arch, drawings, docs, reviews, dispatch, ledger, reqdiscuss/demo / OWNERS.json: 已创建 | `run/dryrun/T08-03-C-03.out` |
| 4 | C-04 | `{python} -m codist --help` | 0 | **0** | registered-temp-copy | usage: codist [-h] / {init,next,prd,claims,impact,drawing,arch,milestones,plan,ledger,sources,prd_revision,review_debt,review,findings,portability,doctor} / {init,next,prd,claims,impact,drawing,arch,milestones,plan,ledger,sources,prd_revision,review_debt,review,findings,portability,doctor} | `run/dryrun/T08-04-C-04.out` |
| 5 | C-05 | `{python} -m codist prd confirm prd/PRD-0001.md` | 0 | **0** | registered-temp-copy | PRD-0001 rev33 已确认（未改动）：digest=aec1957b3b33f3356aa10b2ff5c40578e099c460d7b8596cc7080b8ae8432fc8 prd_hash=133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5 | `run/dryrun/T08-05-C-05.out` |
| 6 | C-06 | `{python} -m codist.claims init --write` | 0 | **0** | registered-temp-copy | reqdiscuss/codist/claims.json：未改动（新增 0 条，保留 1335 条，共 1335 条） | `run/dryrun/T08-06-C-06.out` |
| 7 | C-07 | `{python} -m codist.impact prd-candidates prd/PRD-0001.md` | 0 | **0** | registered-temp-copy | PRD 候选集：requirements=0 acceptance=0 / requirements: added=[] removed=[] changed=[] | `run/dryrun/T08-07-C-07.out` |
| 8 | C-08 | `{python} -m unittest tests.test_next tests.test_next_stage tests.test_next_model_preflight tests.test_next_model_preflight_readonly tests.test_bootstrap tests.test_init_idempotent tests.test_cli_entry tests.test_cli_help tests.test_cli_install tests.test_cli_errors tests.test_prd_confirm tests.test_prd_confirm_mismatch tests.test_prd_confirm_idempotent tests.test_claims_init_merge tests.test_claims_init_reset_gate tests.test_claims_init_idempotent tests.test_impact_prd_candidates tests.test_impact_prd_no_mapping tests.test_impact_prd_readonly tests.test_impact_affected_lower_bound tests.test_m5_integration tests.test_m5_gates tests.test_m5_progress` | 0 | **0** | registered-temp-copy | 已创建 demo 骨架：prd, arch, drawings, docs, reviews, dispatch, ledger, reqdiscuss/demo / OWNERS.json: 已创建 / Ran 117 tests in 31.765s / OK | `run/dryrun/T08-08-C-08.out` |
| 9 | C-09 | `{python} -m unittest tests.test_m5_gates` | 0 | **0** | registered-temp-copy | Ran 5 tests in 1.012s / OK | `run/dryrun/T08-09-C-09.out` |
| 10 | C-10 | `{python} -m unittest tests.test_m5_progress` | 0 | **0** | registered-temp-copy | Ran 1 test in 0.803s / OK | `run/dryrun/T08-10-C-10.out` |

### rev3 缺口处置

| # | 缺口 | 处置 |
|---|---|---|
| G-1 | 真实仓库尚未注册 rev3：`impact`/`plan` 读到图纸正文 rev3 与 registry rev2 漂移，6 步在真实仓库会退 2 | 在 `%TEMP%` 注册副本先跑 `--stage full` 注册 rev3、`plan --write` 再生 PROGRESS，再跑这 6 步；6/6 退 0，真实仓库账本一字未改 |
| G-2 | 全量 `unittest discover` 不在 worker 轮内（会卡在 `scope_drift` 的 CLI 子命令上，且未注册仓库里 `plan --check` 必然红） | T08/C-08 按 DRW-0014 先例复跑 23 个目标模块（`run/dryrun/T08-08-C-08.out`）；全量套件由督导注册后跑 |
| G-3 | 7 条 wiring 负例的真实拒绝码（`E_INPUT`、`E_CONFIRM_REQUIRED`、`E_CONFIRMATION_MISMATCH`、`E_IMPACT_PRD_DRAWING`、`E_IMPACT_PRD_FLOOR`）未登记在 `KNOWN_REJECT_CODES` | 负例一律改用已登记同族码并在 `negative_case` 写明真实码；未登记清单逐条列在 `receipt.md`，不伪造登记 |
| G-4 | F1 的 ROUTE_MISMATCH「不一致」分支没有可执行测试（本轮不改 `src/**`） | 已在 T01 钉成拒收判据与归属：`expected.X-03` + `D-01/D-02` 形状 + `must_not` + `done_when.fail`；C-03 证明一致分支，不一致分支的实现归 T01 |
| G-5 | F2 的记录侧「缺无映射声明退 2」需要改 `impact_prd`/`impact` 才能让真实消费者拒收，本轮写权（`src/**` 不许动、只许改 `tests/test_impact_prd_no_mapping.py`）之外 | 候选侧 `no_drawing_mapping`/文案由加强后的 C-03 机器收据断言；记录侧降为 T07/X-05 的 **manual** 检查点（不绑 C-05），`D-07` 承接下一施工轮，不在本文件里伪造成已由机器证明 |
