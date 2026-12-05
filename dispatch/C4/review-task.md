# 评审任务：ARCH-0001 rev20（`codist/arch@4`）与 AC-101/102/103/104 的机器门

你是独立评审（只读 / astra / high）。仓库根 `<repo>`，Python 用 `python`，`PYTHONPATH=src`。
本轮要评的是**一次契约升级 + 五道新门**，不是文档润色。结论会直接决定 ARCH rev20 能否注册。

## 背景（已发生的事实，可自行核对）

A② 迁移 `DRW-0008` 时审计出 AC-101/102/103/104 多条分句**没有机器门**，
`dispatch/A2-DRW-0008/audit.md` + `audit-review-r1.md` 记录了 6 条成立、4 条探针构造错。
operator 裁决「连 ARCH schema 一起大修」。本轮 worker（C4 + r2 + r3）已把 `arch@3 → @4`
并接线驱动/证据/完整性/棘轮/时钟门，产物：

- `arch/ARCH-0001.md`：rev20 草稿（`@4`，未签字、未注册）
- 新文件：`src/codist/arch_contract.py`、`src/codist/arch_clock.py`、`arch/ratchet.json`、`arch/clock-allowlist.json`
- 改动：`src/codist/arch{,_schema,_register,_model,_layers,_evidence,_drivers,_ratchet}.py`
- 测试：`tests/test_arch_v4_gates.py`、`tests/test_arch_models_declared.py`、`tests/test_arch_cli_json.py`（新）+ 5 个既有模块改夹具
- 证据：`dispatch/C4/run/01-…09-*.out`、`dispatch/C4/receipt.md`、`report.md`、`report-r2.md`

## 必须逐条判定的问题

### A. 每条 AC 分句是否真的有机器门（这条最重要）

对 AC-101/102/103/104 的**每个分句**（PRD rev33 原文，见 `prd/PRD-0001.md` 的 `acceptance`），
填一行：`分句 → 门（代码 file:line）→ 触发它的坏输入 → 实测退出码/拒绝码 → 证据路径`。

特别核这四条是不是「真的拒」而不是「记录一下」：

1. AC-102.1「缺差距 / 缺退役日期各自拒」：`arch_contract._check_transition` 是否只在 `@4` 生效？
   空 `gaps`、缺 `retire_at`、`retire_at` 非法，是否都退 2？
2. AC-103.2「无优先级 / 无冲突规则拒」：`arch_drivers.check` 是否进了 `check_block`？
   `arch check` 与 `arch register` 是否同码（`dispatch/C4/run/07-pair-through-entry.out`）？
3. AC-103.3「预算只告警」：`calibrated=false` 是否只进 `warnings`、退出 0？`arch check --json`
   的两个键是否分开？文本输出是否也不把它当 block？
4. AC-104.1「42/42 映射」：现在的判据是「`src/codist/*.py` 文件集 ↔ `existing` 映射集」双向差集。
   核：① 是否**不依赖 42 或 97 这种常数**；② 删掉一条仍有同组件兄弟的映射是否拒；
   ③ 映射到不存在文件是否拒；④ 8 条 `planned` 是否都有 `target_state` 背书。

### B. 新门是否可被绕过 / 自证

1. `arch/ratchet.json` 是本轮 worker 自己生成的 46 条基线。核：这 46 条是否等于「当前 >400 行的
   真实文件集」？有没有把本该被拦的文件写成基线？`E_ARCH_RATCHET_NEW/GROWTH/OVERDUE` 三个码
   的触发条件是否与 receipt 说的一致？
2. `arch/clock-allowlist.json` 只有 3 条（`checklist.py` 两处、`portability.py` 一处）。核：
   ① 扫描范围是什么（`CHECK_MODULES` + portability）；② 有没有别的检查器仍在读墙钟却被漏掉；
   ③ `due` 到期是否真的会拒（`dispatch/C4/run/05-clock-scan.out`）。
3. `arch_model.check_completeness` 用 `Path(root)/"src/codist"` 扫文件。核：空目录/缺目录时
   是否 fail-closed（不能「扫不到就是全绿」）。
4. `arch_evidence` 的 `kind` 与 `docs/` 拦截：核「计划/文档不能当现状证据」是否会误伤
   合法引用（例如 ADR 引用 `docs/` 的 artifact）。

### C. `ARCH-0001` rev20 的内容是否诚实

1. 与 `arch/ARCH-0001.rev19.md` 逐字段比：`components/layers/modules/technology/build_buy/adrs/
   forbidden_edges/ceilings/conflict_rule` 有没有被悄悄改动（除了新增 `rejects`/`status`/`calibrated`）？
2. `gaps[]` 是否逐条对上 rev19 正文的 §3（V1–V12）与 §12（G-2）？`owner`、`retire_at` 是否是
   **正文里已经写过的**里程碑，而不是新造日期？
3. `migrations[]` 是否是正文 §5 的 T1–T5 切片，`step` 连续、`retire_at` 单调？
4. 8 条 `planned` 模块与 9 个新补映射（`code_registry`/`drawing_arch_pin`/`findings`/`ledger_shapes`/
   `prd_contract_baseline`/`review_record_gate`/`rules`/`run_debt` 等）的组件与层归属是否与正文职责相符？
   有没有把「读盘模块」写进 domain 之类的位置错误？
5. `current_state[].evidence[].kind` 是否按真实类型填（源码 = `code`，registry = `artifact`）；
   行号是否指向真实行（抽 5 条核对内容）。

### D. 有没有削弱既有判据

1. `git diff tests/` 逐处看：`arch_support.py` / `design_chain_support.py` / `test_arch_*.py`
   的改动是「升夹具到 `@4`」还是「放宽断言」？有没有删除既有断言、把 expected 改成更松的集合？
2. `arch_schema.validate` 的版本分支：`@3` 是否仍被**禁止新注册**（只能 `allow_legacy` 读）？
   `@5` 是否仍拒？`DECLARED_SCHEMAS` 的用法有没有让 `@3` 偷偷变成「可注册」？
3. `arch_register.check_file` 现在返回 `findings + warnings` 混合列表。核所有调用方
   （`arch.py`、测试、`prd_revision`、`drawing_arch_pin` 等）是否都按 `severity` 过滤，
   有没有把 warning 当 block 或反之的地方。

### E. 两个已知设计选择，判它成立与否

1. **事件封套 schema 仍是 `codist/arch@3`，而内容 schema 是 `@4`**（`arch_register` 写
   `SNAPSHOT_EVENT_SCHEMA`）。判：这是合理的「封套版本 vs 内容版本」区分，还是
   ledger 里的标记与实际内容不符（会让读者/消费者误判）？给出你的结论与理由。
2. **`@4` 把 `CheckContext` 全量迁移列成 `gaps`（owner=supervisor, retire_at=M3）而不是本轮实现**。
   判：这是如实记录欠账，还是把 AC-104.3 的分句偷换成了「记一笔」？

## 硬规矩

- **只读**：不许写任何文件、不许改 `src/`/`tests/`/`arch/`/`drawings/`；可跑只读命令
  （`python -m codist.arch check ...`、`python -m unittest <单个模块>`），**不许跑全量套件**、
  不许 `arch register`/`arch rebuild`、不许起 codex、不许 Git 写。
- 每条结论必须带 `file:line` 或证据文件路径；空白结论按「未核」计，直接判 P1。

## 输出格式（stdout，Markdown）

```
## 总结
<P0/P1/P2 各几条；一句话：能不能注册>

## A. 逐分句机器门
| AC 分句 | 门（file:line） | 坏输入 | 实测 exit/码 | 证据 | 判定（有门/记一笔/缺） |

## B. 新门可绕过性
<逐条，带证据>

## C. ARCH rev20 内容诚实性
<逐条>

## D. 既有判据是否被削弱
<逐条，引用 diff>

## E. 两个设计选择
<结论 + 理由>

## 建议的最小修复面
<P0/P1 每条一句话说怎么修>
```
