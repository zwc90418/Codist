# DRW-0016 rev4 干跑报告

## 1 结论

- **rev4 不能按现在这 7 条直接签。** 第 4 条没有去掉自指：`closure` 是按“命令身份”跳过的，`closure check --milestone M5C` 与 `--milestone M6` 在证据里都会 `self_skipped`（实测 `_run_command` 两者返回值相同），M6 收口仍会永久留一条缺口。
- **第 3 条会被 `E_CREATED_COVERAGE` 挡住。** `tests/test_m5b_checks.py` 已存在但不在 DRW-0016 的 `modules` / `deliverables` / `created` 里；类级引用不触发方法 AST，却触发文件级“已存在但未声明”的 created 覆盖判据。
- **T02 的 c5/c6 还没有测试方法。** `ReviewRecord` 目前只有 c1…c4 四条（跑 4 条退 0）；若只把 `expect` 改成 c1…c6，C-01 会 false-green，M6 收口按 PRD 逐 case 跑时才暴露 c5/c6 缺失。
- **12 个任务的骨架仍然成立，但 T01/T02 的边界与判据必须同步扩。** T01 要把 command/manual 与 `tests/test_m5b_checks.py` 写进交付物；T02 要把 c1…c6 的断言、fail 与测试方法补齐。修掉这四项后可签；否则不建议签。

## 2 任务边界

| 任务 | 做什么 | 不做什么 | rev4 边界判断 |
|---|---|---|---|
| T01 | cases 契约、逐条执行、收据；rev4 还要承接 REQ-115 的 command/manual 边界（AC-141） | 不在出图时执行 case；不签评审记录；不代做 T02 的身份 | 需求归属不越界；**交付物/文件归属需要扩**（见下） |
| T02 | 评审记录四项可核 + 签名身份绑定 | 不做 review 入口/type（T07）、不做豁免授权（T03） | 边界清楚；判据面要从 c1…c5 扩到 c1…c6 |
| T03 | 豁免/授权各写一条事件 + 升版重签 | 不做评审门/argue（T12）、不做通道④（T06） | 清楚，仅 pin |
| T04 | AC 可解析门 fail-closed + 入口生产者 | 不执行 cases（T01）、不核上游 pin（T05） | 清楚，仅 pin |
| T05 | 上游只认已注册版本 + PRD/ARCH/计划三方 pin | 不做通道④（T06）、不做评审题面 | 清楚，仅 pin |
| T06 | 影响面通道④在 `milestone_confirm` 可达（基础设施） | 不是第二条 AC-134 认领；不替代 T03 | 清楚；traces 的 REQ-110/AC-134 是复跑前提，已有说明 |
| T07 | `codist.review` 唯一入口、type 闭集、能力表 | 不做三轴与报告契约（T08）、不做 P0–P3 门（T12） | 边界清楚；REQ-127 rev31 的“评审者只读/worker 只 propose/督导写账本”文字要补 |
| T08 | 三轴由机器算 + `codist/review@2` 契约 | 不做输入绑定/coverage（T09）、不做四类题面（T10/T11） | 清楚；确定性措辞要对齐 rev31 |
| T09 | 报告输入绑定、coverage、stale | 不做门（T12）、不做题面内容 | 清楚，仅 pin |
| T10 | PRD baseline 六问 + delta 档位与出口 | 不做 ARCH/里程碑/图纸题面（T11） | 清楚，仅 pin |
| T11 | ARCH 双线 + 里程碑四反模式 + 图纸四问 | 不做 PRD baseline（T10） | 清楚，仅 pin |
| T12 | P0–P3 门/收口债、argue、争议三段、历史只读、四个消费面 | 不做 M7 裁决；不伪造 dispatch CLI | 清楚，仅 pin |

**AC-141 放进 T01 是否越界：**

- **需求归属不越界。** REQ-115 本来就由 T01 认领，AC-141 是它的第二条 AC；不放进 T01，REQ-115 就只认领一半，scope 里也会留下一条无任务覆盖的 AC。
- **交付物/文件归属按现方案越界。** T01 的标题（`:38`、`:1138`）、`prd_schema` / `closure_model` 的职责（`:176`、`:183`）、`authority_of`（`:1345-1350`）、D-01…D-07（`:1230-1323`）全都只写 cases；`tests/test_m5b_checks.py` 又是 DRW-0017 / DRW-0018 已声明的 M5B 文件。只加 `scope.ac_refs`、`traces.ac_refs` 和 C-05，会变成“测试写在别人的文件里、实现没有归属”。
- **结论：** 放 T01 可以，但必须同时扩 T01 的边界：标题/表格加 command/manual；新增 D-08 `tests/test_m5b_checks.py`（`infrastructure.owner: T01`）；把 `prd_schema`（或 `closure_model`）的职责与 `authority_of` 加上 command/manual 判定；补 X-03 与 `must_not`。若不愿扩 T01，只能另开 T13，但会把 REQ-115 拆到两个任务，评审成本更高，不推荐。

**T02：** 边界本身没变（仍是评审记录 + 签名身份），变的是 AC-132 的证据面：rev31 把 c5 改成“缺 type/mode/stage 任一轴的 @1 报告被拒”，把 rev25 的 pass-with-notes 正向 case 挪到 c6。T02 必须把 c5/c6 的真实测试方法与判据补齐，否则“做什么”清楚、“证明什么”不清楚。

## 3 判据与可执行性

### 3.1 现状实跑

- `py -m unittest tests.test_m5b_checks.ManualPolicy` → **失败，exit 1**：
  `AttributeError: module 'tests.test_m5b_checks' has no attribute 'ManualPolicy'`（`Ran 1 test`，`FAILED (errors=1)`）。
- `tests/test_m5b_checks.py` 里**没有 `ManualPolicy` 这个类**：现有 8 个类是 `StepIntent`（`:240`）、`ComponentReqRefs`（`:411`）、`DeliverableIndex`（`:501`）、`CreatedCoverage`（`:1041`）、`TechSubset`（`:1264`）、`WiringReachability`（`:1422`）、`Triggers`（`:1511`）、`Legacy`（`:1546`）。所以 AC-141 的 c1…c5 目前全红。
- `py -m unittest tests.test_audit_fixes.ReviewRecord` → **4 条通过，exit 0**；`ReviewRecord` 从 `:170` 到 `:263` 只有 c1…c4（`:189`、`:198`、`:211`、`:227`），没有 c5/c6。T02 的 C-01 若只改 `expect`，这条会退 0 但只跑了 4 条。
- `py -m codist.closure check --milestone M5C` → exit 0，`M5C 判据：L0 3 REQ / 3 AC；L1 14 任务证据 / 3 AC 证据`，`缺口 0`，已收口 `seq 229`。
- `py -m codist.prd check prd/PRD-0001.md --stage list` → exit 0，**没有对 AC-141 报 `E_AC_UNREACHABLE`**：它只解析到 `tests/test_m5b_checks.py` 这个文件，不看 `ManualPolicy` 类是否存在。这是下面“缺口只靠运行才暴露”的原因。

### 3.2 `E_CREATED_COVERAGE` 到底怎么判

读 `src/codist/drawing_checks.py` 的实现，结论分两层：

1. **方法级 AST 不会挡住“在已存在文件里新写一个类”。** `_test_module_target`（`:1027-1044`）把 `tests.test_m5b_checks.ManualPolicy` 解成 `(tests/test_m5b_checks.py, "ManualPolicy", None)`；`check_created_coverage` 在 `method is None` 时直接 `continue`（`:1162-1163`），不会调用 `_ast_has_method`（`:1047-1069`、`:1193-1201`）。所以 C-05 用类级目标时，方法级 AST 不是阻塞点。
2. **文件级 created 覆盖会挡住。** `tests/test_m5b_checks.py` 虽然存在，但不在 DRW-0016 的 `modules[].path_prefix` 或任何 `deliverables[].name` 里，`_existing_declared`（`:1072-1086`）返回 False，于是 `E_CREATED_COVERAGE` 会对 C-05 的 `run/cmd` 和 `expect` 各报一条。用内存探针（不改文件）对假想 rev4 跑 `check_created_coverage`，结果正是两条 `E_CREATED_COVERAGE`，路径是 `/tasks/0/steps/4/run/cmd` 与 `/tasks/0/steps/4/expect`。
3. **修法：** 在 T01 加一条 D-08，`name: tests/test_m5b_checks.py`、`kind: artifact`、`infrastructure.owner: T01`（DRW-0018 的 D-09/D-10 已用过同样做法）。加完后探针 `check_created_coverage` 为 `[]`。不要用 `created`：那是“本图新增”，而文件是既有的。
4. **若引用完整方法**（如 `tests.test_m5b_checks.ManualPolicy.test_two_criteria_rejected`），AST 才会在文件存在时要求方法存在（`:1193-1201`）。C-05 现在是类级，所以不触发；但这也意味着**类本身不存在时 drawing check 不会拦**，只能靠 unittest 运行或 M6 逐 case 收口。

### 3.3 判据映射：T01/T02 要跟着改的字段

`check_task_contracts` 只要求 `expected[].run` 在 `done_when.evidence` 里，不要求每个 step 都有 `expected`；对假想 rev4 跑 `check_task_contracts` 返回 `[]`。所以下面这些不改**不会**被机器门拦住，但会留下“判据没覆盖新步”的洞，属于评审必须挡的项。

| 任务 | 字段 | 现有行 | 必须怎么改 |
|---|---|---|---|
| T01 | `done_when.evidence` | `:1196-1202` | 加 `C-05`；若 C-01 改成包装测试，保留/替换对应 run id |
| T01 | `expected` | `:1210-1222` | 新增 X-03：`run: C-05`，assert 覆盖 AC-141/c1…c5（c1 两判据被拒并点名；c2 缺 why 被拒；c3 缺判定者/到期被拒；c4 单条只读 command 通过；c5 完整 manual 通过）。另外 C-01 目前没有 expected，改指 M5C/沙箱后要补一条 X-04，否则闭包回归没有机器断言 |
| T01 | `done_when.fail` | `:1203-1208` | 加一条 AC-141 反例（“把正反两判据塞进一条 command，或 manual 缺 why/judge/due 仍通过”）；再加一条 C-01 替代反例（“用 M5C 的 3 条 AC 冒充 AC-140 的 8 条 case”） |
| T01 | `must_not` | `:1224-1229` | 加“不得让一条 command 承载两个判据；不得让 manual 缺 why/judge/due”（当前 4 条，上限 5 条） |
| T02 | C-01 `action` / `do` / `expect` | `:1387` / `:1393` / `:1395` | 三处统一为 c1…c6；`do` 点明 c5=缺三轴 @1 拒绝、c6=合法 @2 带 pass-with-notes 可注册 |
| T02 | `expected` X-01 | `:1461-1466` | assert 明确写 c5/c6：缺 type/mode/stage 任一轴的 @1 报告被拒；合法 @2（三轴、input 绑定、coverage 齐全、未 stale）的 pass-with-notes 可注册且 P2 findings 转收口债 |
| T02 | `done_when.fail` | `:1454-1459` | 加 c5/c6 反例（缺轴 @1 仍放行；pass-with-notes 无 P2 债仍注册） |
| T02 | D-04 `shape` | `:1525` | `ReviewRecord（c1…c5）` → `c1…c6`，并点名两个新方法 |
| T02 | 测试方法 | `tests/test_audit_fixes.py:170-263` | 补 `test_c5_incomplete_axes_rejected`、`test_c6_pass_with_notes_registrable`；否则 C-01 类级命令仍只跑 4 条并退 0 |

## 4 缺口与风险

### 4.1 缺口（文件:行号）

| # | 位置 | 现状 / 与 rev31、rev17 的差 |
|---|---|---|
| 1 | `drawings/DRW-0016.md:6,29,106-107,1328-1329,1579-1580,1796-1797,2032-2033,2216-2217,2404-2405,2590-2591,2776-2777,2951-2952,3155-3156,3366-3367,3697-3698` | 图级 + 12 个任务的 `prd` 全是 rev30 / `c2b9b9bb…`；rev31 是 `f90f4a5e…`。注意 `check_traces` 要求 12 个 `traces.prd` 与顶层 `prd` **逐字段相等**（`src/codist/drawing_graph.py:277-289`），漏一个就 `E_PRD_HASH_MISMATCH` |
| 2 | `drawings/DRW-0016.md:6,30,111-113` | `architecture.arch` 是 rev16 / `68dbb623…`；rev17 是 `aa524085…`（`ledger/current.jsonl` seq 234、`docs/plan.milestones.json:2-6`） |
| 3 | `drawings/DRW-0016.md:1143,1381,1637,1860,2085,2263,2454,2651,2841,3028,3222,3437` | 12 个任务的 `prerequisite` 仍是 `prd_registered(PRD-0001,30)`；rev4 钉 rev31 后应统一到 31（否则“前提”和“pin”两处事实不一致） |
| 4 | `drawings/DRW-0016.md:1,10,11,15,17-18,92` | 标题/正文仍写 22 REQ / 22 AC。加 AC-141 后是 **22 REQ / 23 AC**；§1 的 `ac_refs = AC-132…AC-140（9）+ AC-152…AC-164（13）` 要改成 `AC-132…AC-141（10）+ AC-152…AC-164（13），共 23` |
| 5 | `drawings/DRW-0016.md:1033-1056`（`scope.ac_refs`）、`:1335-1338`（T01 `traces.ac_refs`） | 没有 AC-141；只加 scope 不加 T01 会 `E_TRACE_AC_UNCOVERED`，两处必须一起加 |
| 6 | `drawings/DRW-0016.md:38,1138`（T01 标题/表格）、`:176,183`（模块职责）、`:1345-1350`（`authority_of`）、`:1230-1323`（D-01…D-07） | 仍只写 cases；没有 command/manual 的实现归属，也没有 `tests/test_m5b_checks.py` 的交付物。C-05 因此没有“生产者” |
| 7 | `drawings/DRW-0016.md:1149,1155,1157` | C-01 的 `action` / `do` / `expect` 仍写“M6 收口、AC-140/c1…c8”；第 4 条只改 `run.cmd` 会留下“命令跑 M5C、判据说 M6”的自相矛盾 |
| 8 | `drawings/DRW-0016.md:1196-1202,1210-1222,1203-1208,1224-1229` | T01 的 evidence / expected / fail / must_not 都没有 C-05 或 AC-141；C-01 本身也没有 expected 断言（X-01/X-02 只绑 C-03/C-04） |
| 9 | `drawings/DRW-0016.md:1387,1393,1395,1466,1454-1459,1525` | T02 的 action 是 c1…c4、do 是 c1…c5、expect 是 c1…c5；X-01、fail、D-04 也没覆盖 rev31 的 c5/c6 |
| 10 | `drawings/DRW-0016.md:1436` | T02 C-05 的 `do` 仍写“读已注册 PRD rev30 的机器块”；rev4 后应为 rev31 |
| 11 | `tests/test_m5b_checks.py:240,411,501,1041,1264,1422,1511,1546` | 没有 `ManualPolicy` 类；AC-141 的 c1…c5 今天全部 `AttributeError` |
| 12 | `tests/test_audit_fixes.py:170-263` | `ReviewRecord` 只有 c1…c4；没有 `test_c5_incomplete_axes_rejected` / `test_c6_pass_with_notes_registrable` |
| 13 | `drawings/DRW-0016.md:82-90` | §5 仍说“T01–T06 的 expected/done_when/traces 语义未改”（第 82 行），并把 AC-132/c5 的方法写成 `test_c5_pass_with_notes_registrable`、把 c5 criterion 冲突说成“PRD rev30 的文本债”（第 87-90 行）。rev31 已把 c5 改成缺轴拒绝、把 pass-with-notes 挪到 c6；rev4 又确实改 T01/T02，整段都要重写，不能只删债段 |
| 14 | `drawings/DRW-0016.md:370,376,580,595,1152` | 这些 `closure check --milestone M6` 中，第 4 条只改 `:1152`；EP-03 的 `invoke`/`e2e`（`:370,376`）与 W-07/W-08 的 negative（`:580,595`）仍是 M6 自指。`negative` 通常不作为收口证据执行，但 EP-03 的 `e2e.expect_exit: 0` 在 M6 收口时同样不可自证 |
| 15 | `drawings/DRW-0016.md:2681,2684,2764` | T08 仍写泛化的“逐字节可复现”；REQ-130 rev31 已限定为“同一输入快照下报告本身的校验与序列化”，不承诺重新评审或跨快照。应加限定词，否则文字比 PRD 强 |
| 16 | `drawings/DRW-0016.md:2511,2581-2585` | T07 的 D-01 / must_not 只写“评审路径只读”；REQ-127 rev31 新增的主体边界（评审者只读、worker 不直接写账本只能 propose/argue、request/tick/argue/waive 由督导经 `codist.review` 落账）没有落成文字 |
| 17 | `docs/MILESTONES.draft.md:14,35` | 外部文档仍写“M6 15 条”“全表 107 条”；机器块（`:238-269`）已是 30 条 REQ、PRD rev31 是 139 条。不是 DRW-0016 的签名阻塞，但会让 scope 评审误判 |

### 4.2 风险与建议

1. **P0：第 4 条是无效修复，C-01 仍会 `self_skipped`。** `src/codist/closure.py:241-246` 的 `_is_closure_run` 只认 argv 里是否出现 `-m codist.closure`，不区分 `--milestone`；`:438-447` 对命中命令直接返回 `{"actual_exit": None, "self_skipped": True}`。实测 `_run_command` 对 `closure check --milestone M5C` 与 `--milestone M6` 都返回 `self_skipped=True`。因此第 4 条只是把“M6 的自指”换成“M5C 的自指”，M6 收口仍有一条缺口。
   - **建议：** 不要把裸 `closure check` 放在 evidence 里。把 C-01 改成顶层为 `{python} -m unittest tests.<...>.ClosureRegression` 的包装测试，让测试内部用 `subprocess` 跑 `closure check --milestone M5C --root .`（或跑沙箱夹具）并断言 exit 0、缺口 0、收据逐条。顶层命令不是 `codist.closure`，所以不会被 self-skip；内部 closure 真正执行。
   - **沙箱 vs M5C：** 推荐造一个最小沙箱里程碑夹具（独立 `--root`，自带 PRD/ARCH/plan/ledger 或最小 cases），由上面的 unittest 包装调用。理由：(a) 不把 M6 收口绑在 M5C 的历史收口记录上；(b) M5C 若被 REQ-74 重开或迁移，M6 证据不跟着失效；(c) 可重复、可离线、边界清楚。若本轮时间不够，包装 M5C 是可接受的临时替代，但要在 §5 写明“依赖 M5C 历史收口”的耦合与到期。
   - **注意：** 即使造了沙箱，若直接写成 `closure check --root <fixture>` 的 step，仍会被同一个 `_is_closure_run` 跳过；**沙箱必须由 unittest 包装**，这是关键。

2. **P1：C-05 的 `E_CREATED_COVERAGE`。** `src/codist/drawing_checks.py:1072-1086` 要求“已存在文件必须由本图 module/deliverable 声明”；`tests/test_m5b_checks.py` 不满足。内存探针已复现两条 `E_CREATED_COVERAGE`。**建议：** 加 T01 D-08（`tests/test_m5b_checks.py`，`infrastructure.owner: T01`），并在 §5 说明这是对 DRW-0017/DRW-0018 已声明文件的增量、不改既有 8 个类。方法级 AST 不是问题（`:1162-1163`），不要用 `created` 假装“新建”。

3. **P1：T02 的 false-green。** `tests/test_audit_fixes.py:170-263` 目前只有 4 条；`python -m unittest tests.test_audit_fixes.ReviewRecord` 退 0。第 5 条只改 `expect` 到 c1…c6，C-01 仍会退 0，评审看到“c1…c6”会误以为 c6 已存在。**建议：** 先补 c5/c6 两个方法，再改 C-01 的 action/do/expect；D-04 写明两个方法名。M6 收口会按 PRD 的 6 条 case 逐条跑，缺方法会退 1，但那时已经是收口轮，成本更高。

4. **P2：pin 与 scope 的机械同步。** 13 个 `prd` 对象（图级 + 12 任务）必须全部换成 rev31，12 个 `prerequisite` 换成 31，`scope.ac_refs` 与 T01 `traces.ac_refs` 同时加 AC-141，计数从 22 AC 改 23。`check_traces` 只做逐字段相等（`src/codist/drawing_graph.py:277-289`），漏一处就拒；这不是“文字债”，是注册阻塞。

5. **P2：`tests/test_m5b_checks.py` 的跨里程碑归属。** 该文件已被 `drawings/DRW-0017.md:679,764` 与 `drawings/DRW-0018.md:326,467` 声明为交付物；T01 再声明一次是增量，不是首建。加 `ManualPolicy` 类不会改变既有 8 个类的 `unittest` 输出，理论上不影响 M5B/M5C 的 per-command 收据；但施工轮结束前应重跑 M5B/M5C 的收口判据或至少 `tests.test_m5b_checks` 的既有类，确认没有因为新 import/副作用改变输出。

6. **P2：第 7 条（12 条横切 AC 不并入）本身合理，但必须留痕。** `drawings/DRW-0016.md:20-23` 只写了 8 条横切 REQ，没有写这 12 条 AC；`drawings/DRW-0019.md` 目前不存在。**建议：** 在 §1 或 §5 明确写“AC-22/26/27/28/40/41/42/43/46/47/48/73 由 DRW-0019 承接，本图不认领”，并给出 DRW-0019 的 owner/到期；否则下一轮会把它们当成漏认领。若这 12 条属于 M6 收口范围，DRW-0019 必须在 M6 收口前注册，否则 M6 会出现无任务认领的 AC。

7. **P3：REQ-127 / REQ-130 的 rev31 文字。** T07（`:2511`、`:2581-2585`）补“评审者只读、worker 只 propose/argue、督导写账本、request/tick/argue/waive 同一能力表”；T08（`:2681`、`:2684`、`:2764`）把“逐字节可复现”限定到“同一输入快照下报告校验与序列化”。这两处不改不会让 drawing check 变红，但会让 rev4 的文字比它钉的 rev31 弱/强。

8. **P3：EP-03 与 W-07/W-08 的残余自指。** `:370,376`（EP-03 e2e）与 `:580,595`（W-07/W-08 negative）仍是 `closure check --milestone M6`。negative 通常不在收口证据里执行，优先级低于 C-01；但 EP-03 的 e2e `expect_exit: 0` 若被当作 M6 收口证据，会遇到与 C-01 相同的 `self_skipped`。建议在 §5 明确“EP-03 只作为入口登记，不作为 M6 收口证据”，或一并改成包装测试。
