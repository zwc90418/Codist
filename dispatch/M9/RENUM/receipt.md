# M9-RENUM 收据（receipt）

本收据逐条记录 `prd/PRD-0001.md`（rev42 → rev40 单调重编号与版本记录合并）修改后的真实命令、退出码、原始输出路径与 SHA-256。完整门禁流水由命令追加至 `dispatch/M9/RENUM/gates.log`（只追加、不改写旧行）。

## 1. 目标文件核对

- 修改文件（唯一受管改动）：`prd/PRD-0001.md`
  - 修改前（rev42，含已有 confirmation）SHA-256：`edf929fded11da941cee9f95ec4a8a29702c92f7a020bfeb974c4a0adfc8f8e6`
  - 修改后（rev40）SHA-256：`730dea6e12dc0005b92db572d1dc30827873230f8d0192efab229c2f5daa82b8`
  - 改动落点（仅两处，未触碰任何其它字段或正文）：
    1. L3–L5 → L3（`+1/-3` 行）：将原 rev42 / rev41 / rev40 三行版本记录合并为一行 `> 版本记录：**rev40**（2026-11-25）M9 立项定稿…`，并在该行末尾浓缩保留三轮独立评审的全部关键修法（r1 冲突消除与 criterion/cases 一一对应；r2 `REQ-172` 新事件 `dispatch.reconciled` 不碰 `dispatch.ended`、`AC-200` 零次口径与风险 note、`AC-206` 旧消费者读同一事件、`AC-204` 分 stage 验 L4、`REQ-179` 计数去重；r3 `REQ-179` 修轮去重键 `dispatch_id ↔ run_id` 映射与 `AC-205` c5 判据）。原 L6 的 `rev39` 及更早版本记录保持原样。
    2. 原 L105 → 现 L103（`+1/-1` 行）：机器块 `"revision": 42` → `"revision": 40`；JSON 块其余所有字段（含 `requirements`、`acceptance`、`confirmation`）逐字节未动。
  - 计算值（只读复算）：
    - `prd_hash(block)`：`54fae0aff72f32e36cdd1bfa88491ec106980b3c5c6408368ec4cfddf70284cd`
    - `confirmation.digest`（未改动，与 `requirements + acceptance` 一致）：`5f84903d087f3b129c9464bacb5e5865799d2e678de95fe534418bbf980b3f3b`
    - 既有 `confirmation` 原值（供督导后续决定是否以 rev40 名义重签）：`by=operator`, `at=2026-11-25T04:22:48+08:00`, `authorization=operator@2026-11-25:supervisor-handover#PRD42`

## 2. 验收命令与真实输出

### 2.1 `dispatch/M9/verify_prd.py prd/PRD-0001.rev39.json`

- 命令：`PYTHONPATH=F:\codist\src PYTHONIOENCODING=utf-8 py -X utf8 dispatch/M9/verify_prd.py prd/PRD-0001.rev39.json`
- 退出码：`0`
- 原始输出：`dispatch/M9/RENUM/run/01-verify-prd.out`
- 输出 SHA-256：`4378bce9b2653798324c1b0605ab5d9df297aa9cf5c7b61ad759a2812ca059dd`
- 真实内容：

```text
rev=40 reqs=181 acs=207 max_stmt=300
criterion/cases bijective: True []
baseline rev: 39
changed REQ: ['REQ-172', 'REQ-173', 'REQ-174', 'REQ-175', 'REQ-176', 'REQ-177', 'REQ-178', 'REQ-179', 'REQ-180', 'REQ-181']
changed AC: ['AC-198', 'AC-199', 'AC-200', 'AC-201', 'AC-202', 'AC-203', 'AC-204', 'AC-205', 'AC-206', 'AC-207']
top-level fields otherwise same
```

### 2.2 `codist.prd check prd/PRD-0001.md`

- 命令：`PYTHONPATH=F:\codist\src PYTHONIOENCODING=utf-8 py -X utf8 -m codist.prd check prd/PRD-0001.md`
- 退出码：`2`
- 原始输出：`dispatch/M9/RENUM/run/02-prd-check.out`
- 输出 SHA-256：`b7cf69ac0637e0dc0c8b71606f5ee0a455db4e37453453ff46747e40bf5d6c0c`
- Findings 统计（共 161 条：`block=110`, `warn=51`）：
  - `E_REVISION_NOT_MONOTONIC`：**0**（已消除）
  - `E_CONFIRMATION_STALE`：**0**（说明：文件内既有 `confirmation.digest` 已是 `5f84903d…`，仅改 `revision` 不改变 `requirements+acceptance` 摘要；但 `confirmation.authorization` 仍写 `#PRD42`，留待督导按需重签）
  - `block E_PRD_BASELINE_PIN`：**1**（`/prd`：`被检查的 PRD 不是基线冻结的版本（基线 PRD-0001 rev42 c9e6b72dfb38…，当前 PRD-0001 rev40 54fae0aff72f…）；PRD 升版后必须重新冻结 docs/prd-contract-baseline.json，不能复用旧 pin 继续降级`）
  - `block E_AC_UNVERIFIABLE`：**109**（因 `E_PRD_BASELINE_PIN` 未命中基线而暂未降级为 `E_PRD_CONTRACT_DEBT` warn 的既有存量契约债）
  - `warn E_AC_UNREACHABLE`：**51**（既有 5 条 + M9 的 `AC-198…AC-207` 共 46 条预期 warn）
- M9 条款专项核对（`/requirements/171..180` 与 `/acceptance/197..206`）：**`0` 条 block**，仅 46 条预期 `E_AC_UNREACHABLE` warn。

### 2.3 `codist.sources check --prd prd/PRD-0001.md`（只读附加复核）

- 命令：`PYTHONPATH=F:\codist\src PYTHONIOENCODING=utf-8 py -X utf8 -m codist.sources check --prd prd/PRD-0001.md`
- 退出码：`0`
- 原始输出：`dispatch/M9/RENUM/run/03-sources-check.out`
- 输出 SHA-256：`d09659b8d4e53ac535ec2c4046483cc7344e33a706a5cb79ea499206c912fe49`
- 真实内容：

```text
codist：全部章节都有判定
```

## 3. 禁区核对

- 未触碰 `src/`、`tests/`、`arch/`、`drawings/`、`reviews/`、`reqdiscuss/`、`docs/`、`ledger/`。
- 未执行任何 Git 写操作；未跑全量测试套件；未运行 `codist.prd confirm` / `register` 或重冻基线。
