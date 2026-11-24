# M9-PRD42 收据（receipt）

本收据逐条记录 `prd/PRD-0001.md`（rev41 → rev42）修改后的真实命令、退出码、原始输出路径与 SHA-256。完整门禁流水由命令追加至 `dispatch/M9/PRD42/gates.log`（只追加、不改写旧行）。

## 1. 目标文件核对

- 修改文件（唯一受管改动）：`prd/PRD-0001.md`
  - 修改前（rev41）SHA-256：`975ec6df6ffb248296d6e9b22384f329139b45a9c1aafa452e9c2177d7e812d3`
  - 修改后（rev42）SHA-256：`e45bb1bfaac8b7fbc68324b59191773cb077f4878c49ba8fd7bae3705189c727`
  - 改动落点（原地微调，未整块重排）：
    1. L3：版本记录区首行追加 rev42 记录；
    2. L105：`"revision": 41` → `42`；
    3. L2207：`REQ-179` statement（长度 `300`，补 `dispatch_id` 轮键与 `dispatch.requested/dispatch.started` 启动映射 `run_id` 去重规则）；
    4. L5869 / L5895：`AC-205` `c5` criterion 与 `cmd`（`tests.test_supervisor_converge.Ladder.test_round_key_dedup_and_reset`）。
  - 计算值（只读复算）：
    - `prd_hash(block)`（未更新 `confirmation` 前）：`c9e6b72dfb38c62dd02ffebf986246454f7eddc727ff123a2e065520ff374d8d`
    - `prd_digest(requirements, acceptance)`：`5f84903d087f3b129c9464bacb5e5865799d2e678de95fe534418bbf980b3f3b`
    - M9 十条 REQ 长度：`[('REQ-172', 300), ('REQ-173', 299), ('REQ-174', 292), ('REQ-175', 259), ('REQ-176', 300), ('REQ-177', 235), ('REQ-178', 297), ('REQ-179', 300), ('REQ-180', 299), ('REQ-181', 292)]`

## 2. 验收命令与真实输出

### 2.1 `dispatch/M9/verify_prd.py prd/PRD-0001.rev39.json`

- 命令：`PYTHONPATH=F:\codist\src PYTHONIOENCODING=utf-8 py -X utf8 dispatch/M9/verify_prd.py prd/PRD-0001.rev39.json`
- 退出码：`0`
- 原始输出：`dispatch/M9/PRD42/run/01-verify-prd.out`
- 输出 SHA-256：`6787255bacb123ac2ff337607bbcc75afdf1d0a4774b84cb29992ef50960964c`
- 内容：

```text
rev=42 reqs=181 acs=207 max_stmt=300
criterion/cases bijective: True []
baseline rev: 39
changed REQ: ['REQ-172', 'REQ-173', 'REQ-174', 'REQ-175', 'REQ-176', 'REQ-177', 'REQ-178', 'REQ-179', 'REQ-180', 'REQ-181']
changed AC: ['AC-198', 'AC-199', 'AC-200', 'AC-201', 'AC-202', 'AC-203', 'AC-204', 'AC-205', 'AC-206', 'AC-207']
top-level fields otherwise same
```

### 2.2 `codist.prd check prd/PRD-0001.md`（只读复核）

- 命令：`PYTHONPATH=F:\codist\src PYTHONIOENCODING=utf-8 py -X utf8 -m codist.prd check prd/PRD-0001.md`
- 退出码：`2`
- 原始输出：`dispatch/M9/PRD42/run/02-prd-check.out`
- 输出 SHA-256：`865c35d9ac860f1562ada6866124c65f84661a7dca6826c69fc3f2a00fc7ae9a`
- Findings 统计（共 163 条：`block=112`, `warn=51`）：
  - `block E_REVISION_NOT_MONOTONIC`：1（`/revision`：草稿已推进至 42，账本最高已注册仍为 39，待督导统一注册流程处理）
  - `block E_CONFIRMATION_STALE`：1（`/confirmation/digest`：未执行 `codist.prd confirm`）
  - `block E_PRD_BASELINE_PIN`：1（`/prd`：`docs/prd-contract-baseline.json` 仍钉 rev39）
  - `block E_AC_UNVERIFIABLE`：109（因 `E_PRD_BASELINE_PIN` 连带触发的既有存量契约债）
  - `warn E_AC_UNREACHABLE`：51（既有 5 条 + M9 的 `AC-198…AC-207` 共 46 条预期 warn）
- M9 条款专项核对（`/requirements/171..180` 与 `/acceptance/197..206`）：**`0` 条 block**，仅 46 条预期 `E_AC_UNREACHABLE` warn。

### 2.3 `codist.sources check --prd prd/PRD-0001.md`（只读复核）

- 命令：`PYTHONPATH=F:\codist\src PYTHONIOENCODING=utf-8 py -X utf8 -m codist.sources check --prd prd/PRD-0001.md`
- 退出码：`0`
- 原始输出：`dispatch/M9/PRD42/run/03-sources-check.out`
- 输出 SHA-256：`d09659b8d4e53ac535ec2c4046483cc7344e33a706a5cb79ea499206c912fe49`
- 内容：

```text
codist：全部章节都有判定
```

## 3. 禁区核对

- 未触碰 `src/`、`tests/`、`arch/`、`drawings/`、`reviews/`、`reqdiscuss/`、`docs/`、`ledger/`。
- 未执行任何 Git 写操作；未跑全量测试套件；未运行 `codist.prd confirm` / `register`。
