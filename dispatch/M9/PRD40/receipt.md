# M9-PRD40 收据（receipt）

本收据逐条记录 `prd/PRD-0001.md`（rev39 → rev40）修改后的真实命令、退出码、原始输出路径与 SHA-256。完整门禁流水由命令追加至 `dispatch/M9/PRD40/gates.log`（只追加、不改写旧行；seq 01–08 为修剪 `REQ-180` 长度 312 → 301 → 299 之前的中间校验记录，seq 09–12 为最终定稿校验记录）。

## 1. 目标文件核对

- 修改文件（唯一受管改动）：`prd/PRD-0001.md`
  - 修改后 SHA-256：`4cec992b8aaaff5406d307da61383c7fbdb3d63608594237c2b9963d1a48920f`
  - `git diff --stat prd/PRD-0001.md`：`1 file changed, 103 insertions(+), 32 deletions(-)`（未整块重排，仅在版本记录区首行追加 rev40 记录、改 `revision: 39 -> 40`、原地修订 `REQ-172…REQ-181` 与 `AC-198…AC-207`）
  - 既有条款零改动核对（对比已注册快照 `prd/PRD-0001.rev39.json['machine']`）：
    - 顶层字段逐项相等：`schema=True`、`prd_id=True`、`title=True`、`goal=True`、`out_of_scope=True`、`undecided=True`、`constraints=True`、`glossary=True`、`confirmation=True`
    - 前 171 条需求（`REQ-01…REQ-171`）逐项相等：`first_171_reqs_equal: True`
    - 前 197 条验收（`AC-01…AC-197`）逐项相等：`first_197_acs_equal: True`
  - 计算值（只读复算）：
    - `prd_hash(block)`（未更新 `confirmation` 前）：`0c4b2fd3aa50fab1ff6cffd1cfa7d4d5bee7690b20e24e7683df6b46e264e44a`
    - `prd_digest(requirements, acceptance)`：`8b09165e408dd6a6d6b6b702536089dccffc628edec3f9c894741388791b2636`

## 2. 最终验收命令与真实输出（seq 09–12）

### 2.1 `codist.prd check prd/PRD-0001.md`

- 命令：`PYTHONPATH=F:\codist\src PYTHONIOENCODING=utf-8 py -X utf8 -m codist.prd check prd/PRD-0001.md`
- 退出码：`2`
- 原始输出：`dispatch/M9/PRD40/run/09-prd-check.out`
- 输出 SHA-256：`22112adc954a4c20829d35c5b8644b7c5501dcc28e1b061f0b038cbb85875caa`
- Findings 统计（共 160 条：`block=111`, `warn=49`）：
  - `block E_CONFIRMATION_STALE`：1（`/confirmation/digest`：合同禁止 worker 跑 `codist.prd confirm` 或修改 `confirmation`）
  - `block E_PRD_BASELINE_PIN`：1（`/prd`：`docs/prd-contract-baseline.json` 仍钉 `PRD-0001 rev39`，合同禁止 worker 改 `docs/`）
  - `block E_AC_UNVERIFIABLE`：109（因 `E_PRD_BASELINE_PIN` 使存量基线失效，既有 109 条历史契约债未能降级为 `E_PRD_CONTRACT_DEBT` warn）
  - `warn E_AC_UNREACHABLE`：49（既有 5 条 + M9 的 `AC-198…AC-207` 共 44 条预期 warn）
- M9 条款专项核对（`/requirements/171..180` 与 `/acceptance/197..206`）：**`0` 条 block**，仅 44 条预期 `E_AC_UNREACHABLE` warn。
- 内存只读模拟（不写盘，仅模拟督导签发 rev40 `confirmation.digest` 并重钉 `docs/prd-contract-baseline.json` 至 rev40 后评估）：**`0` 条 block**，`158` 条 warn（`E_PRD_CONTRACT_DEBT: 109` + `E_AC_UNREACHABLE: 49`）。

### 2.2 版本、条数与最长 statement 核对

- 命令：`py -X utf8 -c "import json,re;t=open('prd/PRD-0001.md',encoding='utf-8').read();b=json.loads(re.search(r'\`\`\`codist-prd\n(.*?)\n\`\`\`',t,re.S).group(1));print('rev',b['revision'],'reqs',len(b['requirements']),'acs',len(b['acceptance']));print('max stmt',max(len(r['statement']) for r in b['requirements']));print([(r['req_id'],len(r['statement'])) for r in b['requirements'][-10:]])"`
- 退出码：`0`
- 原始输出：`dispatch/M9/PRD40/run/10-prd-counts.out`
- 输出 SHA-256：`a5c524b70a67798acd189a9c0fd40e9de83f47656453aed101e03fda61442872`
- 内容：

```text
rev 40 reqs 181 acs 207
max stmt 300
[('REQ-172', 298), ('REQ-173', 299), ('REQ-174', 292), ('REQ-175', 259), ('REQ-176', 300), ('REQ-177', 235), ('REQ-178', 297), ('REQ-179', 293), ('REQ-180', 299), ('REQ-181', 292)]
```

### 2.3 `AC-198…AC-207` 的 `criterion` `cN` 与 `cases` `id` 一一对应核对

- 命令：只读脚本逐条解析 `AC-198…AC-207` 的 `criterion` 中整词 `c[1-9][0-9]*` 列表与 `verify.cases[*].id` 列表比对
- 退出码：`0`
- 原始输出：`dispatch/M9/PRD40/run/11-ac-case-bijection.out`
- 输出 SHA-256：`792a6440861d4102514b72e87c5b68f42b2e8fc5410876d74518731c46d1149a`
- 内容：

```text
AC-198: criterion=['c1', 'c2', 'c3', 'c4', 'c5'] cases=['c1', 'c2', 'c3', 'c4', 'c5'] exact_match=True
AC-199: criterion=['c1', 'c2', 'c3', 'c4', 'c5'] cases=['c1', 'c2', 'c3', 'c4', 'c5'] exact_match=True
AC-200: criterion=['c1', 'c2', 'c3', 'c4'] cases=['c1', 'c2', 'c3', 'c4'] exact_match=True
AC-201: criterion=['c1', 'c2', 'c3', 'c4', 'c5'] cases=['c1', 'c2', 'c3', 'c4', 'c5'] exact_match=True
AC-202: criterion=['c1', 'c2', 'c3', 'c4'] cases=['c1', 'c2', 'c3', 'c4'] exact_match=True
AC-203: criterion=['c1', 'c2', 'c3', 'c4'] cases=['c1', 'c2', 'c3', 'c4'] exact_match=True
AC-204: criterion=['c1', 'c2', 'c3', 'c4', 'c5'] cases=['c1', 'c2', 'c3', 'c4', 'c5'] exact_match=True
AC-205: criterion=['c1', 'c2', 'c3', 'c4'] cases=['c1', 'c2', 'c3', 'c4'] exact_match=True
AC-206: criterion=['c1', 'c2', 'c3', 'c4'] cases=['c1', 'c2', 'c3', 'c4'] exact_match=True
AC-207: criterion=['c1', 'c2', 'c3', 'c4'] cases=['c1', 'c2', 'c3', 'c4'] exact_match=True
ALL_BIJECTIVE: True
```

### 2.4 需求覆盖双向互指复核（只读）

- 命令：`PYTHONPATH=F:\codist\src PYTHONIOENCODING=utf-8 py -X utf8 -m codist.sources check --prd prd/PRD-0001.md`
- 退出码：`0`
- 原始输出：`dispatch/M9/PRD40/run/12-sources-check.out`
- 输出 SHA-256：`5d2df7c09d5f21bdc2ca98d73a35fc2a9e836274c30ffde4b2c9f264c3de064c`
- 内容：

```text
codist：全部章节都有判定
```

## 3. 禁区核对

- 未触碰 `src/`、`tests/`、`arch/`、`drawings/`、`reviews/`、`reqdiscuss/`、`docs/`、`ledger/`。
- 未运行 `codist.prd confirm` / `register`，未执行 `milestones` / `arch` / `drawing` 任何写命令。
- 未执行任何 Git 写操作；未跑全量测试套件。
