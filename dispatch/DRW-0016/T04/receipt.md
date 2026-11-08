# DRW-0016 / T04 收据：AC 可解析门 fail-closed + 入口生产者

> 施工者：worker（本轮 T04）。合同：`drawings/DRW-0016.md` T04（REQ-112 / REQ-113，AC-136 / AC-137）。
> 本文件是**施工者自留证据**，不是验收结论；通过与否由督导与独立评审判。

## 1 逐条命令与退出码

命令一律在仓库根、`PYTHONPATH=src` 下执行（下表省略 `$env:PYTHONPATH='...\src'`）。

| # | 命令 | 期望 | 实际 | 原始输出 |
|---|---|---|---|---|
| C-01 | `py -3 -m unittest tests.test_audit_fixes.AcResolvability` | 0 | **0** | `step-C01.txt` |
| C-02 | `py -3 -m unittest tests.test_audit_fixes.EntryProducer` | 0 | **0** | `step-C02.txt` |
| C-03 | `py -3 -m codist.drawing check tests/fixtures/audit/no-src/DRW-0001.md --stage list` | 2 | **2** | `step-C03.txt` |
| C-04 | `py -3 -m codist.drawing check tests/fixtures/audit/ghost-entry/DRW-0001.md --stage list` | 2 | **2** | `step-C04.txt` |
| C-03′ | 同 C-03 加 `--root tests/fixtures/audit/no-src` | 2（点名 E_AC_UNREACHABLE） | **2** | `step-C03-root.txt` |
| C-04′ | 同 C-04 加 `--root tests/fixtures/audit/ghost-entry` | 2（点名 E_ARTIFACT_UNPRODUCED） | **2** | `step-C04-root.txt` |
| S-01 | `py -3 -m unittest tests.test_drawing_contract tests.test_strict_gate tests.test_ownership tests.test_entrypoint_reference` | 0 | **0**（134 tests） | `out-suites.txt` |
| S-02 | `py -3 -m codist.drawing check drawings/DRW-0016.md --stage list` | 0 | **0**（`pass`） | `out-drawing.txt` |
| S-03 | `py -3 -m codist.prd check prd/PRD-0001.md` | 0（只允许既有 `E_AC_UNREACHABLE` warn） | **0**（10 条 warn / 0 条 block，全为 `E_AC_UNREACHABLE`） | `out-prd.txt` |

**C-03/C-04 的已知偏差（如实记）**：图纸里这两条步骤命令**没有 `--root`**，于是 CLI 按合同用当前目录
（= 真实仓库）当项目根，读不到夹具自己的 `prd/PRD-900{1,2}.md`，先以 `E_TRACE_UNKNOWN /prd` 退 2
（`step-C03.txt` / `step-C04.txt` 首行），**没有走到**本轮的判定面。判定面本身的证据是 C-03′/C-04′：
`--root` 指到夹具根后，缺源码树的根上按声明判可解析性、判不了就拒，拒绝码与点名位置见 §2。
这与 `dispatch/AUDIT-2026-11-08/reviewer` 对 AC-136 c2 的核稿意见一致（“命令缺 `--root`，在仓库根执行
仍看到真实 src”）；修这两条命令要改 `drawings/`，不在本图写权内。

## 2 两份夹具的拒绝码与点名位置

夹具是**自带 PRD 的独立根**（`tests/fixtures/audit/{no-src,ghost-entry}/`），由 `make_fixtures.py` 生成，
都**没有** `src/`；`--root` 指到夹具目录时只读夹具自己的 PRD，不读真实 src / 账本 / 注册表。

### 2.1 `tests/fixtures/audit/no-src/`（AC-136 c2 的输入）

```
E_AC_UNREACHABLE  /acceptance/0/verify/cmd
  AC-01 的 `-m codist.no_src_fixture_missing` 解析不到 src/codist/no_src_fixture_missing.py，本图也没有声明该模块
```

- 点名位置：AC 的具体命令字段 `/acceptance/0/verify/cmd`；点名对象 `AC-01`。
- 同根下的反向：把同一份 AC 的模块补进声明（`declared=["src/codist/no_src_fixture_missing.py"]`），
  `prd_consistency.unreachable_acs` 立刻返回空（`tests.test_audit_fixes.AcResolvability.test_c2...` 断言）；
  反过来，AC-136 c1 在**同样没有 `src/` 的根**上靠 `modules[].path_prefix` 声明放行，抽掉声明就报。
- 夹具根上另有 `E_MILESTONE_UNKNOWN` / `E_PRD_HASH_MISMATCH` 三条噪声：夹具没有账本与
  `prd/REGISTRY.json`/产物，属夹具自身不完整，与本轮判定无关（它们不影响 C-03′ 的退 2）。

### 2.2 `tests/fixtures/audit/ghost-entry/`（AC-137 c2/c3 的输入）

| 夹具 | 形态 | 拒绝码 | 点名位置 |
|---|---|---|---|
| `DRW-0001.md` | **有任务覆盖**（T01 `authority_of:["ghost_entry#run"]`）但 `modules` 里没有 `ghost_entry` | `E_ARTIFACT_UNPRODUCED` | `/architecture/entrypoints/0/invoke`，点名 `EP-01` + `codist.ghost_entry` |
| `DRW-0002.md` | `modules` 声明了 `src/codist/ghost_entry.py`，但**没有任何任务覆盖** | `E_ARTIFACT_UNPRODUCED` | 同上；文案为“声明不等于有人交付” |

两条都点名到**具体入口的 invoke 字段**，不是只报“图有问题”。同一目录的噪声码（`E_MILESTONE_UNKNOWN`、
`E_ARCH_PIN_UNKNOWN`、`E_WIRING_DANGLING`、`E_ORPHAN_AUTHORITY`、`E_PRD_HASH_MISMATCH`）来自夹具没有
账本/ARCH 注册/注册表，与本轮判定无关；测试只断言目标码存在且只出现一次。

## 3 判据实现与判定路径

### 3.1 AC 可解析门（REQ-112，`drawing.py` + `prd_consistency.py`）

- **删掉了短路**：`_unreachable_ac_findings` 里已无 `if not (root/"src").is_dir(): return []`。
  缺源码树不再等于通过。
- **判定面**：`drawing._declared_source_paths(block)` 汇总图纸自己写下的三类路径——
  `architecture.modules[].path_prefix`、`tasks[].deliverables[].name`、`tasks[].declarations.created[].path`；
  `prd_consistency.unreachable_acs(..., declared=...)` 对 `-m codist.<module>` 与 `-m unittest tests.*`
  一律按“**磁盘上存在 或 被本图声明**”判，两者都不成立就报。
- **不传 `declared` 的调用方语义不变**：注册口（`prd check`）没有图纸可读，仍只看磁盘；因此
  `prd check prd/PRD-0001.md` 的 warn 集合与口径没变（只有文案在传了声明时多一句“本图也没有声明”）。
- 声明匹配口径复用既有模块名映射（`src` 前缀剥离 + `.py` 后缀剥离），目录前缀覆盖其下文件
  （`src/codist/demo` 覆盖 `src/codist/demo.py` 与 `src/codist/demo/**`），不另立一套。

### 3.2 入口生产者（REQ-113，`drawing_selfproof.check_entry_producers`，`@6` 起）

两个方向都判，缺任一半即拒（引用形式 `ref` 不判：它没有自己的 `invoke`，生产者从被引用图读，见
RV-16 的边界）：

1. **本图声明**：入口的模块必须能落到 `architecture.modules`（`path_prefix` 映射到它或其子模块）；
2. **任务覆盖**：某个任务的 `declarations.created`（`src/` 下的路径映射成模块）或
   `declarations.authority_of`（`模块id#符号` 经 `path_prefix` 映射）必须覆盖该模块。

**CLI 薄壳的承载模块（本轮的解释，需评审确认）**：真实图纸的 `invoke` 常常点名一个瘦 CLI 壳
（`codist.ledger` 包着 `ledger_core`、`codist.impact` 包着 `arch_impact`），壳本身不在 `modules` 里，
实现模块才是。所以入口模块候选是「`-m` 模块」+「该入口 `wiring.to` 落点符号的模块 id 映射出的模块」，
候选里**必须有一个在本图 `modules` 里**，且覆盖判定打在**被选中的那个模块**上。这样：

- `DRW-0016` 的 EP-05（`codist.ledger`）走 W-13 → `ledger_core#validate_payload`（T03 的 authority）；
  EP-07（`codist.impact`）走 W-15 → `arch_impact#grant_allows`（T06 的 authority）；
  其余 5 条入口的 `-m` 模块本身就在 `modules` 里。7 条全部有声明 + 有覆盖，`out-drawing.txt` 为 `pass`。
- 两个反向不依赖这条解释：ghost 夹具的 `-m` 模块与 `wiring.to` 模块**是同一个**，所以 c2 缺声明、
  c3 缺覆盖与承载模块无关。

**变异证据**（`EntryProducer.test_c1` 内）：把 T03 的 `ledger_core#validate_payload` 从 authority 里删掉，
`check_entry_producers` 立刻只报 EP-05 一条——证明 c1 的“放行”不是空断言，也不是“invoke 在
entrypoints 里找得到自己就算交付”。

### 3.3 `is_new` 不再免检（REQ-113 最后一句，`ownership.judge_file`）

- 结构：把原来的“`is_new` → 只查基线/prd/全局属主 → `return None`”改成：`is_new` 只省掉
  “基线里已存在不能当新增”“`prd/` 下新增不得放行”两条检查，**之后照走完整属主派生**
  （模块 → 模块测试 → 本任务 `created` → `generated` → `OWNERS` 表 → `materialized` → `modified` → 兜底）。
- 兜底：确实没有任何判据指得到属主的新路径，给了 `repo` 就是 `E_OWNER_UNKNOWN`，没给就是
  `E_SCOPE_DRIFT`——**不再有“新建一律放行”的分支**。
- 判定路径证据（`EntryProducer.test_c4`）：① 非属主任务新建别人模块下的文件 → `E_SCOPE_DRIFT`；
  ② 同一个新文件由模块属主写 → 放行；③ 无主新路径 + `repo` → `E_OWNER_UNKNOWN`；
  ④ 本任务 `created` 声明过的新建路径 → 放行。
- 一并更新的三处旧口径测试（都写着“新文件直接放行”，正是 B2 点名的缺陷）：
  `tests/test_ownership.py::test_new_file_without_any_owner_is_allowed` →
  `test_new_file_without_any_owner_is_refused`（+ 合法属主正例）；
  `tests/test_scope_drift.py::test_new_files_are_allowed_except_prd_and_forbidden` →
  `test_new_files_still_go_through_owner_derivation`；
  `tests/test_scope_drift_rev22.py::test_empty_new_file_outside_prd_is_allowed` →
  `test_empty_new_file_outside_prd_is_refused`（+ `created` 正例）。

## 4 改动清单

| 文件 | 改了什么 |
|---|---|
| `src/codist/drawing.py` | 删掉 `root/src` 短路；新增 `_declared_source_paths`；严格门按声明判可解析性 |
| `src/codist/prd_consistency.py` | `unreachable_acs(..., declared=)`；`_declared_paths` / `_covered_by_declared` / `_test_target_resolved` |
| `src/codist/drawing_selfproof.py` | 新增 `check_entry_producers` 与声明/覆盖索引；在 `check_selfproof` 结尾调用（`@6` 起） |
| `src/codist/ownership.py` | `judge_file` 的 `is_new` 分支改为照走属主派生（抽出 `_claimed_issue`） |
| `tests/test_audit_fixes.py` | `AcResolvability`（c1…c2）与 `EntryProducer`（c1…c4）换成真断言 |
| `tests/fixtures/audit/no-src/`、`ghost-entry/` | 两份自带 PRD 的夹具根（生成器 `make_fixtures.py`） |
| `tests/test_ownership.py`、`tests/test_scope_drift.py`、`tests/test_scope_drift_rev22.py` | 旧“新文件放行”口径改为 REQ-113 口径（见 §3.3） |
| `tests/test_artifact_closure.py`、`tests/test_review_fixes.py`、`tests/test_declaration_at2.py` | 夹具根补齐 AC 解析目标（`tests/test_demo.py` 或 `src`+`tests` 副本），因为缺目录不再整段放行 |

`make_fixtures.py` 是一次性器具脚本，夹具已入库；重跑它只会重写这两份夹具（哈希随 PRD 内容重算）。

## 5 已知边界

1. **代码码复用**：REQ-113 的拒绝用既有 `E_ARTIFACT_UNPRODUCED`（入口是图纸产物的一种，`drawing_artifact`
   里每个入口隐式生产 `{kind:"entrypoint"}`），没有新增码——新增码要同步 `docs/DRAWING-CODES.md`，
   而 `docs/` 不在本图写权内。
2. **`@6` 起生效**：入口生产者判定只看 `schema == codist/drawing@6`；旧图不回溯（与仓库既有版本口径一致，
   也避免把 `@1`–`@5` 的夹具全判红）。
3. **C-03/C-04 缺 `--root`**：见 §1 末；建议督导在图纸下一版给这两条步骤补 `--root <夹具>` 或补一条
   `--root` 变体，否则“拒绝原因”只能由 `--root` 复跑与测试证明。
4. 本轮没改 `closure.py` 的同类短路（`has_source`）：它属于 T01 的收口面，且 `CasesExecution` 的临时根
   依赖该口径；REQ-112 点名的是出图侧的 REQ-64 严格门。
