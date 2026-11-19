# 任务：三处「门比合同硬」的接线改对（不新增能力）

## 背景（操作员 2026-11-19 裁定，原话）

> 「真债真修，32+4 改错，46 条规模债豁免……增长仍拒是对的，但现有超规模的不要再视为违反规则要求即可。」

现状：`ARCH rev20 → rev21` 一注册，107 条限期例外同时到期并阻塞注册。查证结果：

- 49 条越层边里 **32 条不是债**：`arch/ARCH-0001.md` §3 第 342 行明写允许 `service → domain / io`，但机器块 `service.depends_on` 只写了 `["domain"]`。门按 `depends_on` 判，正常依赖被判违规。
- 12 条读钟里 **4 条不是债**：写事件/记录时间戳（`ledger_store.py:26/32`、`prd.py:641`、`dsh_bridge.py:81`），不是检查判据。
- 46 条规模债：400 行上限≈全仓中位数（386 行），46/100 文件超线，最小 403 行；R1 明文「禁止把全仓立即拆分当作恢复前置条件」，§3 第 372 行写的是「到期未还时该图/ARCH 注册**要说明**」，不是拒绝。

**你这一轮只做下面三件接线修正。** 17 条真债越层边、8 处判定读钟、ARCH 机器块（rev21）都**不是**本轮范围。

## 一、规模棘轮：存量不是违规，增长仍拒

- `src/codist/arch_review.py:check_ratchet`：删除 `E_ARCH_RATCHET_OVERDUE` 这条 finding（到期不再产生任何 finding）。`current_rev` 参数保留（调用方不变），可标注不再使用。
- 保留 `E_ARCH_RATCHET_GROWTH`（实际行数 > 登记 `lines` 且无足额 `approval`）与 `W_ARCH_RATCHET_APPROVED`。
- `src/codist/arch_ratchet.py:check_repository`：基线条目不再要求 `due`；合法形状改为 `{owner, lines}` 或 `{owner, lines, approval}`；保留 `lines > 400` 校验与 `E_ARCH_RATCHET_NEW`（**新文件**超线仍拒）。
- `arch/ratchet.json`：46 条各自删掉 `due` 字段，`owner`/`lines`/`approval` 原样不动。
- 全仓 grep `E_ARCH_RATCHET_OVERDUE`（含测试期望）并清干净。

## 二、时钟：区分「判定读钟＝债」与「记录时间戳＝永久合法」

- `src/codist/arch_clock.py:check`：条目 `due` 变为**可选**。
  - 有 `due`：到期判定行为完全不变；
  - 无 `due`：永久例外，不参与到期判定，合法形状 `{path, line, owner, reason}`（`reason` 仍必须非空）。
- `arch/clock-allowlist.json`：4 条改为永久（删 `due`，`reason` 原文保留）：
  `ledger_store.py:26`、`ledger_store.py:32`、`prd.py:641`、`dsh_bridge.py:81`。
  其余 8 条原样保留（它们是下一轮要还的真债）。
- 保留现有诊断：同一行多登记、登记了但没命中、未登记的新调用。

## 三、ARCH 评审范围：改 `layers`/`modules` 必须覆盖 REQ-94

- `src/codist/arch_register.py:_review_scope`：范围 = 本版**新增的组件 REQ** ∪ 本版**改动的设计面**所对应的 REQ。
  - 设计面映射只登记两条：`layers → REQ-94`、`modules → REQ-94`（REQ-94 原文：层集合由项目声明，模块必须落在声明的层里，依赖规则按声明判）。
  - 只在 `previous`（上一已注册版本）存在、且该面用 `canonical_bytes` 比较确实变了时才加。
  - **不要**预造其它面的映射（`adrs`/`gaps`/`technology`/`current_state`… 维持现状：需要组件级 REQ 增量）。
- 空范围的诊断要说清原因：「本版既没有新增组件 REQ，也没有改 `layers`/`modules`，算不出评审范围」。

## 硬规矩

1. 只许改这些文件（及其测试）：
   `src/codist/arch_review.py`、`src/codist/arch_ratchet.py`、`src/codist/arch_clock.py`、
   `src/codist/arch_register.py`、`arch/ratchet.json`、`arch/clock-allowlist.json`。
2. **不写 Git**（不 add / commit / checkout / stash / clean）；**不跑全量** `unittest discover`；不在自己里面再起 `codex`。
3. 不改：`arch/ARCH-0001.md`、`ledger/`、`prd/`、`reviews/`、`milestones/`、`drawings/`、`docs/PROGRESS.md`。
4. 行数只许减不许增（已登记棘轮）：`arch_review.py` 2054、`arch_register.py` 482（增长审批上限 493）、`arch_ratchet.py` 56、`arch_clock.py` 121。新增文件必须 < 400 行。
5. 不许为了让测试过而放宽别处门禁；不许删已有测试，只许改期望并写清为什么。
6. 认为某条修正会破坏既有契约时：**只 propose，不自裁**，在报告里写清。

## 要读的文件

- `src/codist/arch_review.py`（`LINE_LIMIT`、`check_ratchet`）
- `src/codist/arch_ratchet.py`（`check`、`check_repository`）
- `src/codist/arch_clock.py`（整份）
- `src/codist/arch_register.py`（`_review_scope`、`_component_reqs`、`_pin_only_proof`）
- `arch/ratchet.json`、`arch/clock-allowlist.json`
- `arch/ARCH-0001.md` §3（第 335–374 行）、§9（第 544–563 行）
- `tests/test_arch_v4_gates.py`、`tests/test_arch_clock_shape.py`、`tests/test_arch_register.py`、`tests/test_arch_review.py`

## 环境与证据命令（输出贴进报告）

**基线上下文**：派工前 `arch check arch/ARCH-0001.md` 退出码 2，**只有一条 error**：`E_ARCH_PRD_NOT_LATEST`（ARCH rev20 钉 PRD rev33，PRD 已 rev34）。这条是下一轮 ARCH rev21 的范围，**不要碰**；其余全是 warn。

**注意 `current_rev`**：`arch check` 用已注册的 revision（20）作当前版本，而所有例外 `due` 都是 20，所以「到期」在 CLI 上暂时不触发。要证明修正生效，除单测外还要给一份 `current_rev=21` 的对照证据（脚本放 `run/`，调用 `arch_ratchet.check` / `arch_clock.check` / `arch_review.check_ratchet` 直接用 21）：改前应看到成片的 `*_OVERDUE`，改后应只剩 8 条时钟条目。

解释器：`C:\Users\cui\AppData\Local\Programs\Python\Python312\python.exe`，`PYTHONPATH=.;src`（本仓不假定裸 `python`）。

```powershell
$py = "C:\Users\cui\AppData\Local\Programs\Python\Python312\python.exe"
$env:PYTHONPATH = ".;src"
& $py -m codist.arch check arch/ARCH-0001.md     # 改前 / 改后各一次，存 run/01-arch-check-before.out / run/02-arch-check-after.out
# 注意：`check` 的位置参数是 ARCH 文件，必须在仓库根目录跑
& $py -m unittest tests.test_arch_v4_gates tests.test_arch_clock_shape tests.test_arch_register -v  # run/03-tests.out
```

## 必须新增/修改的测试

- 棘轮到期**不再**报错：旧 `due` 远小于当前 revision、实际 > 400 行 → 无 finding。
- 增长仍拒：实际 > 登记 `lines` → `E_ARCH_RATCHET_GROWTH`。
- 新文件超线仍拒：不在基线且 > 400 → `E_ARCH_RATCHET_NEW`。
- 时钟永久条目（无 `due`）不产生到期 finding；有 `due` 且过期仍报。
- 范围：只有 `layers` 变 → `req_refs == ["REQ-94"]`；只有 `title` 变 → 空；空范围注册仍被拒，且诊断提到 `layers`/`modules`。

## 报告（`dispatch/C8-A/report.md`）

首行只能是 `STATUS: done` 或 `STATUS: blocked`。正文用表：

| 文件 | 改了什么 | 证据 |
|---|---|---|

再加两段：**行为差异表**（改前 finding / 改后 finding，逐码）、**没做的事与风险**（含你认为该 propose 的项）。
证据文件放 `dispatch/C8-A/run/`。不要引用不存在的评审文件。
