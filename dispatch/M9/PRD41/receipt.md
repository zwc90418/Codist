# M9-PRD41 收据（receipt）

本收据逐条记录 `prd/PRD-0001.md`（rev40 → rev41）修改后的真实命令、退出码、原始输出路径与 SHA-256。完整门禁流水由命令追加至 `dispatch/M9/PRD41/gates.log`（只追加、不改写旧行；seq 01–04 为修剪 `REQ-172` 长度 301 → 300 之前的校验记录，seq 05–08 为最终定稿校验记录）。

## 1. 目标文件核对

- 修改文件（唯一受管改动）：`prd/PRD-0001.md`
  - 修改前（rev40）SHA-256：`4cec992b8aaaff5406d307da61383c7fbdb3d63608594237c2b9963d1a48920f`
  - 修改后（rev41）SHA-256：`975ec6df6ffb248296d6e9b22384f329139b45a9c1aafa452e9c2177d7e812d3`
  - `git diff --stat prd/PRD-0001.md`（相对 HEAD 即 rev39）：`1 file changed, 115 insertions(+), 33 deletions(-)`（未整块重排，仅在版本记录区首行追加 rev41 记录、改 `revision: 40 -> 41`、原地修订 `REQ-172` / `REQ-179` 与 `AC-198` / `AC-200` / `AC-204` / `AC-205` / `AC-206`）
  - 既有条款零改动核对（对比已注册快照 `prd/PRD-0001.rev39.json['machine']`）：
    - 顶层字段逐项相等：`schema=True`、`prd_id=True`、`title=True`、`goal=True`、`out_of_scope=True`、`undecided=True`、`constraints=True`、`glossary=True`、`confirmation=True`
    - 前 171 条需求（`REQ-01…REQ-171`）逐项相等：`first_171_reqs_equal: True`
    - 前 197 条验收（`AC-01…AC-197`）逐项相等：`first_197_acs_equal: True`
  - 计算值（只读复算）：
    - `prd_hash(block)`（未更新 `confirmation` 前）：`ee882f6c669ed5413402167ce3be55f963d229ed4bc72ac1d3707a8d6d95943f`
    - `prd_digest(requirements, acceptance)`：`bcbbcc0156856dc7c426dd364902b18bf5b96b4664d72108c14c2fd3828b124b`

## 2. 最终验收命令与真实输出（seq 05–08）

### 2.1 `codist.prd check prd/PRD-0001.md`

- 命令：`PYTHONPATH=F:\codist\src PYTHONIOENCODING=utf-8 py -X utf8 -m codist.prd check prd/PRD-0001.md`
- 退出码：`2`
- 原始输出：`dispatch/M9/PRD41/run/05-prd-check.out`
- 输出 SHA-256：`fe1a144d1a49e9e823d3b0b3e1dc3d3f87c70aafe1920efa4d38a1422db02d72`
- Findings 统计（共 163 条：`block=112`, `warn=51`）：
  - `block E_REVISION_NOT_MONOTONIC`：1（`/revision`：`revision 必须是 40（已知最大版本 39）`，见 `src/codist/prd_registration.py:514-520`；因 rev40 被 astra r2 判 fail 未注册，直接升 41 跳过 40；worker 按合同严守 `40 → 41` 不自裁，详见 `report.md` 提请督导裁定）
  - `block E_CONFIRMATION_STALE`：1（`/confirmation/digest`：合同禁止 worker 跑 `codist.prd confirm`）
  - `block E_PRD_BASELINE_PIN`：1（`/prd`：`docs/prd-contract-baseline.json` 仍钉 `PRD-0001 rev39`，合同禁止 worker 改 `docs/`）
  - `block E_AC_UNVERIFIABLE`：109（因 `E_PRD_BASELINE_PIN` 使存量基线失效，既有 109 条历史契约债未能降级为 `E_PRD_CONTRACT_DEBT` warn）
  - `warn E_AC_UNREACHABLE`：51（既有 5 条 + M9 的 `AC-198…AC-207` 共 46 条预期 warn）
- M9 条款专项核对（`/requirements/171..180` 与 `/acceptance/197..206`）：**`0` 条 block**，仅 46 条预期 `E_AC_UNREACHABLE` warn。
- 内存只读模拟（不写盘，仅模拟督导签发 `confirmation.digest` 并重钉 `docs/prd-contract-baseline.json` 至 rev41 后评估）：仅余 `1` 条 `block`（即上述 `/revision` 的 `E_REVISION_NOT_MONOTONIC`），其余为 `160` 条 warn（`E_PRD_CONTRACT_DEBT: 109` + `E_AC_UNREACHABLE: 51`），内容级 block 为 **`0`**。

### 2.2 版本、条数与最长 statement 核对

- 命令：`py -X utf8 -c <rev/reqs/acs/max-stmt + zero-change + sim check>`
- 退出码：`0`
- 原始输出：`dispatch/M9/PRD41/run/06-prd-counts.out`
- 输出 SHA-256：`ab6b74db592953da9d02e97f3cfcc3fde7a9f97875a9cbc95b9c90a9157254d1`
- 核心输出：

```text
rev 41 reqs 181 acs 207 max 300
M9_REQ_LENS: [('REQ-172', 300), ('REQ-173', 299), ('REQ-174', 292), ('REQ-175', 259), ('REQ-176', 300), ('REQ-177', 235), ('REQ-178', 297), ('REQ-179', 300), ('REQ-180', 299), ('REQ-181', 292)]
prd_hash_raw: ee882f6c669ed5413402167ce3be55f963d229ed4bc72ac1d3707a8d6d95943f
prd_digest: bcbbcc0156856dc7c426dd364902b18bf5b96b4664d72108c14c2fd3828b124b
top_keys_equal: {'confirmation': True, 'constraints': True, 'glossary': True, 'goal': True, 'out_of_scope': True, 'prd_id': True, 'schema': True, 'title': True, 'undecided': True}
first_171_reqs_equal: True
first_197_acs_equal: True
raw_counts: {('block', 'E_REVISION_NOT_MONOTONIC'): 1, ('block', 'E_AC_UNVERIFIABLE'): 109, ('block', 'E_CONFIRMATION_STALE'): 1, ('warn', 'E_AC_UNREACHABLE'): 51, ('block', 'E_PRD_BASELINE_PIN'): 1}
m9_counts: {('warn', 'E_AC_UNREACHABLE'): 46}
unexpected_blocks: [{'code': 'E_REVISION_NOT_MONOTONIC', 'severity': 'block', 'path': '/revision', 'message': 'revision 必须是 40（已知最大版本 39）'}]
sim_counts: {('block', 'E_REVISION_NOT_MONOTONIC'): 1, ('warn', 'E_PRD_CONTRACT_DEBT'): 109, ('warn', 'E_AC_UNREACHABLE'): 51}
```

### 2.3 `AC-198…AC-207` 的 `criterion` `cN` 与 `cases` `id` 一一对应核对

- 命令：只读脚本逐条解析 `AC-198…AC-207` 的 `criterion` 中整词 `c[1-9][0-9]*` 列表与 `verify.cases[*].id` 列表比对
- 退出码：`0`
- 原始输出：`dispatch/M9/PRD41/run/07-ac-case-bijection.out`
- 输出 SHA-256：`3d1b1a213f19a5e460e0b503a10b5c120b7a0cd1bc9cca8e8ea1cb0b14b90bcd`
- 内容：

```text
AC-198: criterion=['c1', 'c2', 'c3', 'c4', 'c5', 'c6'] cases=['c1', 'c2', 'c3', 'c4', 'c5', 'c6'] exact_match=True
AC-199: criterion=['c1', 'c2', 'c3', 'c4', 'c5'] cases=['c1', 'c2', 'c3', 'c4', 'c5'] exact_match=True
AC-200: criterion=['c1', 'c2', 'c3', 'c4'] cases=['c1', 'c2', 'c3', 'c4'] exact_match=True
AC-201: criterion=['c1', 'c2', 'c3', 'c4', 'c5'] cases=['c1', 'c2', 'c3', 'c4', 'c5'] exact_match=True
AC-202: criterion=['c1', 'c2', 'c3', 'c4'] cases=['c1', 'c2', 'c3', 'c4'] exact_match=True
AC-203: criterion=['c1', 'c2', 'c3', 'c4'] cases=['c1', 'c2', 'c3', 'c4'] exact_match=True
AC-204: criterion=['c1', 'c2', 'c3', 'c4', 'c5'] cases=['c1', 'c2', 'c3', 'c4', 'c5'] exact_match=True
AC-205: criterion=['c1', 'c2', 'c3', 'c4', 'c5'] cases=['c1', 'c2', 'c3', 'c4', 'c5'] exact_match=True
AC-206: criterion=['c1', 'c2', 'c3', 'c4'] cases=['c1', 'c2', 'c3', 'c4'] exact_match=True
AC-207: criterion=['c1', 'c2', 'c3', 'c4'] cases=['c1', 'c2', 'c3', 'c4'] exact_match=True
TOTAL_M9_CASES: 46
ALL_BIJECTIVE: True
```

### 2.4 需求覆盖双向互指复核（只读）

- 命令：`PYTHONPATH=F:\codist\src PYTHONIOENCODING=utf-8 py -X utf8 -m codist.sources check --prd prd/PRD-0001.md`
- 退出码：`0`
- 原始输出：`dispatch/M9/PRD41/run/08-sources-check.out`
- 输出 SHA-256：`5d2df7c09d5f21bdc2ca98d73a35fc2a9e836274c30ffde4b2c9f264c3de064c`
- 内容：

```text
codist：全部章节都有判定
```

## 3. 禁区核对

- 未触碰 `src/`、`tests/`、`arch/`、`drawings/`、`reviews/`、`reqdiscuss/`、`docs/`、`ledger/`。
- 未运行 `codist.prd confirm` / `register`，未执行 `milestones` / `arch` / `drawing` 任何写命令。
- 未执行任何 Git 写操作；未跑全量测试套件。
