# A6b 报告：三图升 `@6` + ARCH pin + ref rev28 + T03/expected

## 0 结论

A6b 施工侧完成，三份候选已产出并**已由督导在施工会话进行期间完成注册**：

- `DRW-0001` rev28 → seq153 `operator.override` / seq154 `drawing.validated`，
  `drawing_hash=a7f24df236422f44…`；
- `DRW-0002` rev25 → seq155 override / seq157 validated，
  `drawing_hash=db8a0d294ded62e9…`；
- `DRW-0003` rev16 → seq156 override / seq158 validated，
  `drawing_hash=f8293f35c46babb8…`。

三份注册块与 `dispatch/M3/A6b/` 里的候选逐字段相同（差异只有督导加的 `confirmation`），
注册后三图 `check --stage list` **全部 pass / exit 0**。督导随后完成 M1/M2 重收口
（seq159 `milestone.closed` M1、seq160 M2，`gaps:[]`、`event_digest_matches:true`），
全量 **1423 tests OK**，并以 **`e92f21a`** 提交（06:11:56）；A6b 产物都已在该提交里。

本会话**未写 Git、未写账本、未改 `drawings/**`、`prd/**`、`reqdiscuss/**`、`arch/**`**；
所有写盘都在 `dispatch/M3/A6b/**` 与三份 `dry-run.md` 的追加段。提交 `e92f21a` 里的
`drawings/**`、`ledger/current.jsonl`、`T03/receipt.md` 是督导 05:50–05:51 的注册动作；
`docs/PROGRESS.md`、5 个 `tests/*.py` 与 `tests/fixtures/close-cycle/ledger/*` 是督导
05:57–06:11 的重收口 / `@6` 测试适配 / 测试夹具重置，也都不是本会话产生的（见 §2.1 与 §5）。

## 1 候选与改动

| 图 | 候选 | 版本 | 本轮改动 |
|---|---|---|---|
| DRW-0001 | `dispatch/M3/A6b/DRW-0001.rev28.candidate.md` | rev28 | `@6` + `arch{ARCH-0001,3,42e3bd4f…}`；模块 id `ledger_recover`→`_ledger_recover`（W-10/W-25/T02 `authority_of` 同步）；T03/D-05 收据覆盖 rev24/26/27/28；T03/X-10 绑 C-17 的命令与退出码 |
| DRW-0002 | `dispatch/M3/A6b/DRW-0002.rev25.candidate.md` | rev25 | `@6` + pin；EP-09/EP-10 的 ref 升 rev28；EP-11 的 ref 升 DRW-0004 rev5；T11 `created[0].reason` 改为 REQ-61/AC-78 语义 |
| DRW-0003 | `dispatch/M3/A6b/DRW-0003.rev16.candidate.md` | rev16 | `@6` + pin；EP-03 的 ref 升 rev28 |

三份候选都删掉了 `confirmation`；督导注册时按新 `drawing_hash` 以 `supervisor` /
`operator@2026-11-05T02:40+08:00:authorize-M3-A6b#delegated-sign` 签。

### 1.1 `ledger_recover` 修法

`ARCH-0001` rev3 §2.1 第 1 行登记的是 `_ledger_recover`；原图模块 id 是历史名 `ledger_recover`。
rev28 只改 id（`path_prefix` 仍 `src/codist/_ledger_recover.py`），并把所有按模块 id 解析的
合同引用同步改指 `_ledger_recover#_recover`：W-10 `from`、W-25 `to`、T02 `authority_of[0]`、
T01/D-17 的 shape 文字；不新增模块、不改层、不改能力归属。`ARCH-0001.md` 未改（硬边界）。

### 1.2 EP-11 选 rev5 的理由

`DRW-0004` rev4 与 rev5 的 EP-05 逐字相同（`{python} -m codist.milestones check`，
`created_by:"T04"`），两版都已注册；取**最新已注册**的 rev5，与本轮“消掉 ref 落后”的目标一致，
解析链与 e2e 不变。rev4 仍是可选值，但没有理由把同类欠账留到下一轮。

### 1.3 T03/expected 的实际处置（与派工文字有出入，如实报告）

派工文字说“把一条只写 prose 的收据改成 `kind:"machine"` + `run`”。核对 rev27 机器块后：
T03 的 14 条 `expected` **全部**已经是 `kind:"machine"`，且 `run` 都指向本任务真实存在的
C-xx 并都在 `done_when.evidence` 里；没有 `kind:"manual"`、没有缺 `run` 的条目。
`docs/TODO.md:17` 的“仍有只写 prose 的收据”描述的是更早的版本，已过时。

因此按“不改步骤、不伪造 run”的约束，只收紧了唯一一条**断言面无命令/退出码**的 X-10：
补 `C-17 退出 0：{python} -m unittest tests.test_scope_reverse`，`run` 仍是 C-17，
其余 13 条、步骤与 `done_when.evidence` 一字未动。没有删任何 prose 证据。

### 1.4 T03/D-05 与 rev28 收据

D-05 的 `shape` 改为覆盖 rev24/26/27/28；rev28 段的命令与退出码已实际复跑并写入
`dispatch/M3/A6b/T03-receipt-rev28.md`（unit 测试 + 隔离账本副本上的 C-24/25/26/27/28）。
督导已在 05:50 注册时把该节并入 `dispatch/DRW-0001/T03/receipt.md`（`git diff` 显示 +44 行），
A6b 文件保留为来源记录。按硬边界，本会话没有直接改 `receipt.md`。

## 2 `drawing check --stage list` 结果

### 2.1 注册后（当前工作区，督导 05:50 完成）

| 对象 | 命令 | 结果 |
|---|---|---|
| 0001 rev28 | `py -m codist.drawing check --stage list drawings/DRW-0001.md --root <仓库根>` | `pass`，exit 0 |
| 0002 rev25 | 同上 | `pass`，exit 0 |
| 0003 rev16 | 同上 | `pass`，exit 0 |

注册块与候选的 `drawing_hash` 逐字相等：`a7f24df236422f44…` / `db8a0d294ded62e9…` /
`f8293f35c46babb8…`；`drawings/DRW-000{1,2,3}.rev{28,25,16}.json` 均已落盘。
`drawings/REGISTRY.json`、三个产物快照与账本 seq154/157/158 的 `drawing_hash` 三方一致
（只读核对）；`py -m codist.drawing audit DRW-000{1,2,3} --json` 三图 `findings: []`、exit 0。

### 2.2 注册前（候选自检，05:40 之前）

| 对象 | 结果 |
|---|---|
| 0001 rev28 候选 | `pass`，exit 0 |
| 0002 rev25 候选 | exit 2：`E_ENTRY_REF_UNKNOWN_REVISION` ×2（EP-09/EP-10 指向尚未注册的 DRW-0001 rev28）+ 派生 `E_STEP_CMD_UNRESOLVED` ×3（预期） |
| 0003 rev16 候选 | exit 2：`E_ENTRY_REF_UNKNOWN_REVISION` ×1（EP-03）+ 派生 `E_STEP_CMD_UNRESOLVED` ×1（预期） |
| `ref.revision=25` 临时副本 | 0002/0003 均 `pass`，exit 0 |
| `%TEMP%\a6b\regroot3` 注册模拟 | 先注册 0001 rev28（full `--require-checks` pass），再跑 0002/0003 list，两图均 pass |

结论：注册前 0002/0003 的 exit 2 只由注册顺序引起；督导按“先 0001、再 0002/0003”执行后，
三图均通过（§2.1 实测）。

### 2.3 干跑门禁（注册形态）

在临时根把候选落成 `drawings/<id>.md` 后：0001 rev28 pass；0002/0003 用 `ref.revision=25`
副本 pass（`E_DRY_RUN_*` 无 finding）。dry-run 段编号接续且处置表可被
`drawing_relations._check_dry_run` 解析。

## 3 干跑段

已追加到：

- `dispatch/DRW-0001/dry-run.md`：rev28 缺口 14–16 + 处置表 + 结论；
- `dispatch/DRW-0002/dry-run.md`：rev25 缺口 54–56 + 处置表 + 结论；
- `dispatch/DRW-0003/dry-run.md`：rev16 缺口 36–37 + 处置表 + 结论。

编号接续各文件已有最大号（13 / 53 / 35），无重复；每条的“处置”列都非空且不含
`未处置/待定/TODO/open`，`rev28`/`rev25`/`rev16` 稿次标记可在文件内被干跑门禁搜到。

## 4 codex 只读评审

- **round 1**（`dispatch/M3/A6b/codex.round1.md`，05:44–05:53）：
  `P0=1 / P1=0 / P2=0`。P0 是**评审期间工作区被督导注册**（seq153–158、`drawings/**`、
  `ledger/current.jsonl`、`T03/receipt.md`、`tests/fixtures/close-cycle/ledger/*`），与
  当时报告里“未写 drawings/ledger”的表述冲突。P0 的处置：
  - 不执行 codex 建议的“回滚”：本会话禁写 Git/账本，注册是督导的合法动作，worker 不回滚；
  - 报告改为按事实归因（本会话未写，督导已注册），并给出 seq/hash 对照（§0/§2.1/§5）；
  - 候选与注册块逐字段比对，`drawing_hash` 相等，候选本身无缺陷；
  - 用同一组候选跑 round2，确认 P0 是否只是评审时点的环境归因问题。
- **round 2**（`dispatch/M3/A6b/codex.round2.md`）：`P0=1 / P1=0 / P2=0`。P0 仍是报告归因：
  评审期间督导又改了 `docs/PROGRESS.md` 与 5 个 `tests/*.py`，而报告 §5 只列到注册产物。
  处置：`report.md` §0/§5/§6 逐项补上 `PROGRESS`、5 个 tests、`close-cycle` fixture 的 owner、
  时间与用途；其余候选内容全部通过（候选=注册块、hash/registry/seq 一致、pin/ref/T03/范围无缺陷）。
- **round 3**（`dispatch/M3/A6b/codex.round3.md`）：`P0=0 / P1=2 / P2=0`。两条 P1 都是报告
  未跟上督导的 06:11 提交：§6 还写“M1/M2 收口待完成”（实际 seq159/160 已完成）、§5 还写
  `close-cycle` fixture 待恢复（实际督导有意重置并提交）。处置：§0/§5/§6 全部改为
  `e92f21a` 提交后的最终状态；候选内容无 finding。
- **round 4**（`dispatch/M3/A6b/codex.md`，最终）：`P0=0 / P1=0 / P2=0`。确认三候选与注册块
  去 `confirmation` 后逐字段一致，hash / 确认签名 / JSON 产物 / REGISTRY / seq153–158 一致；
  `@6`/pin、`_ledger_recover`、ref 链、T03 14 条 `expected` 与 X-10 绑定均无 finding；
  seq159/160、closure 文件与 `close-cycle` fixture 的归因一致。结论“未发现未处置 P0/P1”。
- **督导短评审**（`dispatch/M3/A6b/codex.short.md`，从 `codex-run.log` 提取；执行者是督导会话）：
  `P0=0 / P1=0 / P2=0`，5 条 P2 都是“保持/按顺序注册”的建议，结论“未发现未处置 P0/P1”。
  它验证了 `@6`/pin、ref rev28、EP-11 rev5、T03/D-05 与 X-10 绑定、未删 scope/交付物。

## 5 `git status` 与提交

督导在 2026-11-05T06:11:56+08:00 提交 **`e92f21a`**
（`M3 前置 A6b: 0001 rev28/0002 rev25/0003 rev16 @6 + ARCH pin + ref rev28，M1/M2 重收口 seq159/160`），
把本任务的全部产物与注册/重收口/测试适配收进 Git；随后又以 **`f45f071`**
（`A6b 记录收尾：round3 两条记录型 P1 关闭`）收进本报告与 codex 记录。
两个提交的内容分工：

| 路径 | 谁写的 | 说明 |
|---|---|---|
| `dispatch/M3/A6b/**` | 本会话 | 派工书、本报告、三候选、codex 记录、`T03-receipt-rev28.md` |
| `dispatch/DRW-000{1,2,3}/dry-run.md` | 本会话 | 仅追加 rev28/25/16 段 |
| `drawings/DRW-000{1,2,3}.md`、`drawings/REGISTRY.json`、`drawings/*.rev*.json` | **督导** | 05:50 注册 seq153–158 |
| `ledger/current.jsonl` | **督导** | seq153–160（三图 + M1/M2 重收口） |
| `dispatch/DRW-0001/T03/receipt.md` | **督导** | 并入本会话产出的 rev28 收据段（+44 行） |
| `docs/PROGRESS.md`、`docs/closure/M1.json`、`docs/closure/M2.json` | **督导** | 按注册后 revision 与 seq159/160 重生成 |
| `tests/test_cli_exit.py`、`tests/test_contract_checklist.py`、`tests/test_declaration_at2.py`、`tests/test_drawing_arch_pin.py`、`tests/test_review_fixes.py` | **督导** | 05:58 的 `@6` 适配（干净副本补 `arch/`、旧块降回 `@5` 去掉 pin、schema 期望改 `@6`）；不是候选交付物 |
| `tests/fixtures/close-cycle/ledger/*` | **督导** | 06:06 后**有意重置**为初始 `drawing.validated` + 两次 close/reopen 状态并随 `e92f21a` 提交（`supervisor-verify.md` §4）；不是待恢复的副作用 |

`f45f071` 已把 `report.md`、`codex-task.md`、`codex.md`、`codex.round3.md` 收进 Git。
本报告 §4 的 round 4 结果行、`codex.md` 的 round 4 输出与 `codex-task.md` 的收尾说明是在
`f45f071` 之后补写的（工作树 ` M`），需督导随 B1 一起补提交；
除这些 A6b 记录外，当前工作树只剩下一轮的未跟踪文件（`dispatch/DRW-0011/`、
`dispatch/M3/B1a/`、`dispatch/M3/B2a/` 与 `src/codist/flow*.py`、`tests/test_flow_*.py`），
与本轮 A6b 无关。
本会话在 05:32 的 `git status` 只有三份 dry-run 的 `M` 与 `?? dispatch/M3/A6b/`；两个提交里的
非 A6b/dry-run 改动均不是本会话命令产生的。本会话没有执行任何 Git 写操作，也没有向
真账本 append。督导的全量测试记录见 `dispatch/M3/A6b/fullsuite.supervisor.log`：
**1423 tests OK**（06:01）。

## 6 最终状态（督导已全部执行）

三图注册已由督导完成（05:50–05:51，顺序正确：先 0001 rev28，再 0002/0003），M1/M2 重收口也已完成：

| 对象 | rev | override | validated / closed | hash / digest |
|---|---|---|---|---|
| DRW-0001 | 28 | seq153 | seq154 | `a7f24df236422f44…` |
| DRW-0002 | 25 | seq155 | seq157 | `db8a0d294ded62e9…` |
| DRW-0003 | 16 | seq156 | seq158 | `f8293f35c46babb8…` |
| ARCH-0001 | 3 | — | seq152 | `42e3bd4f…` |
| M1 | — | — | seq159 `milestone.closed` | `6a6bd54b…` |
| M2 | — | — | seq160 `milestone.closed` | `7ffa18cd…` |

- 账本 152 → **160**：三图 6 条（153–158）+ M1/M2 重收口 2 条（159/160），正好用满 A6b 授权。
- `closure check M1/M2` 复跑 `ok:true`、`gaps:[]`、`event_digest_matches:true`；
  `docs/closure/M1.json` / `M2.json` 的 `ledger_seq` 分别为 159 / 160。
- `docs/PROGRESS.md` 已按 rev28/rev25/rev16 与 seq154/157/158 重生成；`docs/TODO.md` 已关闭
  A6b 的两条欠账；`tests/fixtures/close-cycle/ledger/*` 已重置并经全量测试确认。
- 全量 **1423 tests OK**；9 图 `audit` 全 0；`plan --check` 一致；`ledger verify --full` 0。
- 提交：**`e92f21a`**（06:11:56，主产物）+ **`f45f071`**（记录收尾，round3 两条 P1 关闭）；
  之后只剩本报告 round 4 结果行待随 B1 补提交，A6b 已收口。

督导复核记录见 `dispatch/M3/A6b/supervisor-verify.md`；下一轮是 **B1（M3 三张 `@6` 图纸）**。
