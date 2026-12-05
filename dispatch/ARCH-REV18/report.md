STATUS: done

# ARCH-0001 rev18 回执（跟随 PRD rev32 重钉 + worker 运行时/通道/提交门）

- 任务：`dispatch/ARCH-REV18/prompt.md`
- 被改文件：`arch/ARCH-0001.md`（唯一被改的既有文件）
- 评审与前序证据：`dispatch/ARCH-REV18/codex-r1.md`、`codex-r2.md`、`review-task-r1.md`、`review-task-r2.md`
- 评审记录：`reviews/ARCH-0001.rev18.review.json`
- 没有 Git 操作；没有碰 `prd/`、`ledger/`、`drawings/`、`src/`、`tests/`、`docs/`、`reqdiscuss/`、`.git/`。

## 1. 结论

| 项 | 结果 |
|---|---|
| `py -m codist.arch check arch/ARCH-0001.md` | 修改前 exit 2（只有 `E_ARCH_PRD_NOT_LATEST`）；**修改后 exit 0** |
| `arch check` 的 warn | 14 条存量 `W_ARCH_REQ_UNCOVERED`（REQ-03/04/07/09/10/28/39/40/42/43/44/46/68/70）；warn 不改变退出码，已登记为债 D-M7-9 |
| 机器块 | `schema=codist/arch@3`，`revision=18`，13 → 16 个组件，89 → 97 个模块，16 → 17 条 ADR |
| 新 REQ 归属 | REQ-140…152 每条**恰好一个**组件；无新增重复 |
| `current_state` | **0 条新增**（新组件/新模块是目标态，不为它们编证据） |
| 评审 | r1：P0=0 P1=0 **P2=4** P3=0；r2：**P0=0 P1=0 P2=0 P3=0**（pass） |
| 全量套件 | 2895 tests / **33 failures**；只作参考，逐条按文件归属归因（§6），非本版引入 |

## 2. 机器块键级 diff

| 键 | rev17 | rev18 |
|---|---|---|
| `revision` | `17` | **`18`** |
| `title` | `codist 的系统架构（rev15：跟随 PRD rev29 重钉，7 条图纸静态判据的需求牵引）` | `codist 的系统架构（rev18：跟随 PRD rev32 重钉，登记 worker 运行时/通道配置/提交门）` |
| `prd` | `{id:PRD-0001, rev:31, hash:f90f4a5e…}` | `{id:PRD-0001, rev:32, hash:ce1a577a…}`（全哈希见 §3） |
| `components` | 13 个 | **+3**：`worker-runtime`、`agent-channels`、`submit-gate`，顺序在 `dispatch` 之后、`adapters` 之前；既有 13 个 id 与顺序不变 |
| `components.dispatch.req_refs` | REQ-08/11/32/35/36/37/38 | 追加 **REQ-141/144/146**（原 7 条一条不删） |
| `components.ownership.req_refs` | REQ-06/34/58/73/126 | 追加 **REQ-150** |
| `components.closure.req_refs` | REQ-56/57/69/73/116 | 追加 **REQ-152** |
| `components.worker-runtime.req_refs` | — | **REQ-140/147/148/149/151** |
| `components.agent-channels.req_refs` | — | **REQ-145** |
| `components.submit-gate.req_refs` | — | **REQ-142/143** |
| `modules` | 89 个 | **+8**：`worker_config`(worker-runtime/io)、`worker_receipt`(worker-runtime/domain)、`worker_runtime`(worker-runtime/service)、`channel_probe`(agent-channels/io)、`submit`(submit-gate/service)、`activation`(ownership/service)、`dry_run`(dispatch/service)、`teaching`(closure/domain)；既有 89 条一条不删、不改 |
| `adrs` | 16 条（ADR-001…016） | **+ADR-017**（gap/options/decision/owner/revisit 五段，见 §4）；前 16 条逐字未改 |
| `confirmation` | `by=supervisor`，`at=2026-11-12T22:22:00+08:00`，capability_ref 指向 PRD rev31 代签 | `by=supervisor`，`at=2026-11-16T01:21:00+08:00`，capability_ref 引用操作员本轮夜间授权（签各类文档包括 PRD、签图纸/里程碑/架构、按最优方式代决），`reason` = 跟随 PRD rev32 重钉 + 登记三个新组件与八个 M7 规划模块 |
| `layers` / `drivers` / `conflict_rule` / `technology` / `build_buy` / `current_state` | — | **逐字未改**（已用脚本与 `arch/ARCH-0001.rev17.md` 做值比较：四组均 `unchanged=True`） |

机器块外的正文只增不删：新 `## rev18 变更说明`；旧 `## rev8 变更说明（只跟 PRD pin 到 rev22）` 降一级保留；新增 §2.3、§7.1、§9.1、§12.2 的 S7 表、§13 的「rev18 没证」；既有 §1–§13 的文字未删改语义。

## 3. 与 PRD rev32 的 pin 值

- `prd.id = PRD-0001`
- `prd.rev = 32`
- `prd.hash = ce1a577a3623609536b749c899088957d0ac68cfba977a96a9d339e2cde0076a`
- 交叉核对：`prd/REGISTRY.json` 末条 `revision=32, prd_hash=ce1a577a…`；账本 `prd.registered` seq242；对当前 `prd/PRD-0001.md` 重算 `prd_hash` 也等于同一值（`py` 只读复核，未写 `prd/`）。

## 4. 八个规划模块为什么现在登记

`codist/drawing@6` 的 `architecture.modules[]` 只能引用 ARCH **已登记**的模块（`drawing_arch_pin` 的 `E_ARCH_MODULE_UNKNOWN`）。M7 出图时必须先有合法引用目标，否则图还没出就被自己的 ARCH 门拒。因此本版只把 8 个模块写进 `modules`，并在 §2.3 与 §9.1 明确：

- `src/codist/` 当前**不存在**这 8 个文件（逐个 `Test-Path=False` 已核）；
- `current_state` 不为它们加任何证据；
- 每条都登记为债（D-M7-1/2/4/5/6/7/10），有 owner 与「M7/M8 收口前」到期；
- 「已登记」不等于「已实现」。

## 5. 正文改动（要点）

- §2.1：补 3 行组件职责（各 0 现状模块）；说明合计行的 `67`/`5` 是 M3 口径。
- §2.3：新增 M7 计划模块表（模块/组件/层/为什么现在登记）。
- §7.1：dispatch 四事件的 payload 形状；版本口径（`started`/`deferred` 是新事件类型、不升信封 `v`；`requested`/`ended` 只加可选字段；`stage` 等必填是门规则、不是 payload 必填）；预算三层；以 rev32 为界的历史回放规则；`drawing.activated` 的 payload 与幂等键 `(id,rev)`；`codist/worker-receipt@1` 字段与 `dispatch/<图>/<任务>/receipt.md` 落盘位置。
- §9.1：10 条 rev18 新增债（8 模块未实现、提交门/激活/教学门/探针/干跑未接线、既有 9 对 REQ 双挂、14 条未承载 REQ、收据无校验器），均写「未还」。
- §12.2：S7-1…S7-6 六片；S7-3/4/5 的督导侧归 M8，代码三遍评审归 M9。
- §13：7 条「rev18 没证」（`@2` 报告接线只有测试证据、探针与 deferred 未实现、激活只声明形状、8 模块不存在、收据无校验器、类型 md 未实现、行数棘轮未重测）。

## 6. 全量套件：2895 tests / 33 failures 逐条归因

`run/05-unittest-all.out`（exit 1）。按**文件归属**分四类：

| 类 | 文件 / 用例 | 条数 | 事实 |
|---|---|---|---|
| A. ARCH rev18 **未注册**（本版重钉的必然中间态；督导 `arch register` 后消失） | `test_drawing_arch_pin`（3）、`test_decision_record`（2）、`test_audit_fixes`（2）、`test_change_dependency_e2e`（1）、`test_review_fixes`（1）、`test_cli_exit`（drawing 1）、`test_contract_e2e`（EP-01、first_line、DRW-0001/0002 共 4） | **14** | 全部是 `E_ARCH_PIN_HASH ... 正文是 rev18，与当前已注册的 rev17 不符`；账本只有 rev17，属注册前中间态 |
| B. PRD rev32 已注册、**下游未重钉**（MILESTONES/plan/drawings；另一条线） | `E_MS_REQ_ORPHAN`：`test_cli_exit` 3 + `test_m5_gates` 1；`E_PROGRESS_STALE`：`test_cli_exit` 1 + `test_contract_e2e` 1 + `test_install_clean_env` 2 + `test_m5_gates` 1 + `test_m5_progress` 1；`E_PRD_HASH_MISMATCH`：EP-02 1；`test_t12fix2` 1 | **12** | PRD rev32 新增 REQ 未进里程碑映射、PROGRESS 仍是 139 条、DRW-0001/0002 仍钉 PRD rev17；归 MILESTONES/plan 升版 |
| C. PRD rev32 的**评审/签署记录**（另一路 worker） | `test_artifact_review` 3 | **3** | `prd:PRD-0001 rev32` 无评审证据；`confirmation.by='agent' != 'operator'` |
| D. 代码/文档不同步（非本版） | `test_drawing_codes_have_fix` 1 | **1** | `docs/DRAWING-CODES.md` 缺 `E_DRY_RUN_OPEN` 的新 fix 文本 |
| E. 并发中间态（非本版） | `test_contract_e2e` EP-04 1；`test_portability` 1 | **2** | EP-04：`reviews/DRW-0004.rev5.review.json:114` 含绝对路径（既有记录）；portability：`git ls-files` 仍列 `reviews/DRW-0014.rev1.placeholder.json`，但该文件已被另一路 worker 删除（真实索引缺文件） |
| F. 里程碑推进使既有断言过期（非本版） | `test_next_stage` 1 | **1** | 真实根已推进到 `M7`，测试仍断言 `M6` |

**不属于 A–F 的真回归：0 条。** 本版只改 `arch/ARCH-0001.md` 文本；A 类是本版重钉的直接中间态，B/C/E/F 在修改前就由 PRD rev32 注册与并发改动决定，D 是代码先于文档的另一条债。

> ANNOTATION（补记于第 05 条命令之后）：首次 05 跑出 32 条失败时，EP-04 曾因 `run/01-arch-check.out` 是 PowerShell 重定向写出的 UTF-16 而报 `file is not valid UTF-8`；这是本 worker 的 `run/` 产物导致的可移植性失败。已把 `run/*.out` 统一为 UTF-8（见 §8），第二次 05 里该类失败消失。

## 7. 评审（必须，已落盘）

| 轮 | 文件 | sha256 | 结论 | 计数 |
|---|---|---|---|---|
| r1 | `dispatch/ARCH-REV18/codex-r1.md` | `768b6a46a4e10323895f2dc53c10cbb8f6b80fd83e36a8f2cc12c597546c967e` | fail | **P0=0 P1=0 P2=4 P3=0** |
| r2 | `dispatch/ARCH-REV18/codex-r2.md` | `11aa15a81c25196c7ca19eb25d850147609b33b499923110f2c3684bba7546be` | **pass** | **P0=0 P1=0 P2=0 P3=0** |

- 命令：`Get-Content <task> -Raw -Encoding UTF8 | codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C <repo> -o <out> -`，两次 `CODEX_EXIT=0`。
- r1 的 4 条 P2 全部**改文本**关掉，没有用「已知边界」绕过：① §7.1 事件版本口径；② `dispatch.ended` 是否已在闭集的错误陈述；③ D-M7-5 与 S7-2 的到期矛盾；④ 顶部提前宣称已验证/已写回执。
- r2 逐条复核后写 `计数：P0=0 P1=0 P2=0 P3=0`，并确认防回退项（13 条归属唯一、8 模块仍为目标态、`current_state` 与 rev17 一致、ADR-017 五段、PRD pin 全哈希）。

## 8. 评审记录与 sha256

- `reviews/ARCH-0001.rev18.review.json`：**文件 4145 字节，sha256=`1979ea50359fdef32f8bc7d6a9edb6605c14fd248b50968c7efab82beaf08cb0`**。
- 记录内 `input.artifact.sha256 = 246fc920e423f828b35f960ff5befc8cb8256fabe146032849de6165d217f1c6`，`bytes_len = 89193`。
- 实际 `arch/ARCH-0001.md` 当前字节：**sha256=`246fc920e423f828b35f960ff5befc8cb8256fabe146032849de6165d217f1c6`，89193 字节 → 与记录一致**（评审记录写完后重算，未再改文本）。
- `mode` / `stage` 未猜：`review_model.axes(".", "arch", "arch/ARCH-0001.md")` 实测 `{type:arch, mode:delta, stage:已完工}`，记录按实测填写。
- 自检：`py dispatch/ARCH-REV18/selfcheck.py` → exit 0（`run/07-review-selfcheck.out`）。它复核 `validate_report`、`check_release_basis`、三轴、制品字节、6 份材料哈希、PRD pin 内容哈希、两次序列化逐字节一致。
- 现行 `py -m codist.review check --type prd|arch` 只认 `@1` 顶层 `artifact{kind,id,rev,hash}`，对 `@2` 记录（包括既有的 `PRD-0001.rev32.review.json` 与本记录）报 `E_TYPE_MISMATCH`；这是另一路 worker 正在抽取的 `review_record_gate` 的改动面（`src/` 禁区，本 worker 不修）。等价自检见上一条。

## 9. 给督导的注册前阻塞点（必读）

1. **评审记录形状**：当前 `review_placeholder.validate_review_record` 仍要求顶层 `artifact{kind,id,rev,hash}`；本记录是 `codist/review@2` 的 `input.artifact` 形状。二者只有等 `dispatch/FIX-REVIEW-GATE-ALL` 的 `review_record_gate` 抽取落地后才兼容。`arch register` 前请先确认该改动已落盘；否则注册门会报 `E_REVIEW_RECORD_INCOMPLETE`。本 worker 无权改 `src/`，也没有写占位来绕过。
2. **ARCH rev18 未注册**：A 类 14 条 `E_ARCH_PIN_HASH` 不是代码回归，是「正文 rev18、账本 rev17」的中间态；`arch register` 后消失。注册后 13 张存量图 pin rev17 按生效点豁免（`E_ARCH_STALE` 不会被旧图触发）。
3. **B 类 12 条**要等 MILESTONES/plan 升版（REQ-140…152 进里程碑映射、PROGRESS 重生、DRW-0001/0002 重钉 PRD rev32）；不是本版 ARCH 的验收项。

## 10. run/ 产物与退出码

| 文件 | 命令 | exit |
|---|---|---|
| `run/01-arch-check.out` | `py -m codist.arch check arch/ARCH-0001.md` | **0** |
| `run/02-prd-check.out` | `py -m codist.prd check prd/PRD-0001.md` | **0** |
| `run/03-sources.out` | `py -m codist.sources check --prd prd/PRD-0001.md` | **0** |
| `run/04-claims.out` | `py -m codist.claims check --prd prd/PRD-0001.md` | **0**（无输出） |
| `run/05-unittest-all.out` | `py -m unittest discover -s tests -t .` | **1**（2895 tests / 33 failures，归因见 §6，只作参考） |
| `run/06-doctor.out` | `py -m codist.doctor --skills` | **0** |
| `run/07-review-selfcheck.out` | `py dispatch/ARCH-REV18/selfcheck.py` | **0** |
| `run/08-review-check.out` | `py -m codist.review check --type arch` | **2**（现行 `@1` 入口，见 §8；不是本版产物的失败） |

> ANNOTATION（补记于第 05 条命令之后）：`run/*.out` 统一规范成 UTF-8，并把 Windows 临时目录前缀/盘符替换为 `<TMP>` / `<PYTHON>` / `<REPO>` / `<ABS_PATH>`；断言、计数与判定文本逐字保留。原因：仓库规则禁止写入机器路径，且 `run/` 会被测试副本 `git add -A` 后过 `portability --all`，原始 Windows 输出里的临时目录前缀会把 EP-04 打红。替换后 8 个 `.out` 的 `E_PORT_PATH` 命中数都是 0。
> `codex-r1.md` / `codex-r2.md` 是第三方只读评审的原件，内含以 `/F:/...` 定位的链接；`dispatch/` 在 `codist.portability` 的 `EXCLUDED_PREFIXES` 内，且改写会破坏记录里的材料哈希，故**原样保留**。

## 11. 可验收事实（F1–F4，按 `docs/DISPATCH-TEMPLATE.md` 如实写）

| # | 事实 | 本轮回执的说法 |
|---|---|---|
| F1 | 每轮评审的完成时间（评审进程 exit） | 两次 `codex exec` 均返回 `CODEX_EXIT=0`；`codex-r1.md` / `codex-r2.md` 在报告写成之前已存在。没有第三方工具日志可复核「进程退出时刻」，故只写 exit code，不写精确时刻 |
| F2 | `report.md` 的写入次数与各次时间 | 本报告在本回合**写一次**；没有会话级文件写入事件可供第三方复核，因此**不声称**「只写一次 / 写在评审后」已被外部证明 |
| F3 | `gates.log` 非 `ANNOTATION` 行的调用 ID | 本轮**没有创建 `run/gates.log`**，无此类行；F3 不适用 |
| F4 | `gates.log` 是否由工具写入、之后只追加 | 同上，不适用；`run/*.out` 的 sha256 只能证明当前字节，不能证明来自哪次调用 |

## 12. 没碰的目录与「没 Git」

- 没写：`prd/`、`ledger/`、`drawings/`、`src/`、`tests/`、`docs/`、`reqdiscuss/`、`arch/REGISTRY.json`、`reviews/P2-DEBT.json`、`OWNERS.json`。
- 只写：`arch/ARCH-0001.md`、`dispatch/ARCH-REV18/**`、`reviews/ARCH-0001.rev18.review.json`，以及本轮验收命令要求的 `run/*.out`。
- **没 Git**：没有 `add` / `commit` / `checkout` / `reset` / `clean`，也没有 `arch register`；真实注册由督导执行。
