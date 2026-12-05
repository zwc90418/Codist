# M9-D3 收据（receipt）

本收据逐条记录 `prd/PRD-0001.md`（rev38 → rev39）修改后的真实命令、退出码、原始输出路径与 SHA-256。完整门禁流水由命令直接追加到 `dispatch/M9/PRD39/gates.log`。

## 1. 目标文件核对

- 修改文件（唯一受管改动）：`prd/PRD-0001.md`
  - 修改后 SHA-256：`974f2193d04852bcf4fd57cad93e57ec5446397a50e7058b56f663f76f96cd34`
  - `git diff --stat prd/PRD-0001.md`：`1 file changed, 352 insertions(+), 1 deletion(-)`（未整块重排，仅追加升版记录、改 `revision: 38 -> 39`、在 `requirements` 与 `acceptance` 末尾追加 10+10 条）
  - 既有条款完整性复核：前 171 条 `requirements`、前 197 条 `acceptance`，以及 `schema` / `prd_id` / `title` / `goal` / `out_of_scope` / `undecided` / `constraints` / `glossary` / `confirmation` 与 `HEAD:prd/PRD-0001.md` 逐项相等（零改动）。
  - 计算值（只读复算）：
    - `prd_hash(block)`（未更新 `confirmation` 前）：`35fdee149a2f34a0ed4dcf5a24304a11c84e0f8be1a88ea739973743eb84f1b5`
    - `prd_digest(requirements, acceptance)`：`e4c9f1cd38718b8a1c97c61ccd9ba45e7edf6cf217e21fad76a7190ec45f972e`

## 2. 验收命令与真实输出

### 2.1 `codist.prd check prd/PRD-0001.md`

- 命令：`PYTHONPATH=F:\codist\src PYTHONIOENCODING=utf-8 py -X utf8 -m codist.prd check prd/PRD-0001.md`
- 退出码：`2`
- 原始输出：`dispatch/M9/PRD39/run/01-prd-check.out`
- 输出 SHA-256：`a58df50e1e33d6aacaa1f35651b097bba6df56179d88070bafe3b4453e22fe14`
- Findings 统计（共 146 条：`block=111`, `warn=35`）：
  - `block E_CONFIRMATION_STALE`：1（`/confirmation/digest`：未执行 `codist.prd confirm`，合同禁止 worker 签发）
  - `block E_PRD_BASELINE_PIN`：1（`/prd`：`docs/prd-contract-baseline.json` 仍钉 `PRD-0001 rev38 5bf82bfa91d9…`，合同禁止改 `docs/`）
  - `block E_AC_UNVERIFIABLE`：109（因 `E_PRD_BASELINE_PIN` 使存量基线失效，既有 109 条历史契约债未能降级为 `E_PRD_CONTRACT_DEBT` warn）
  - `warn E_AC_UNREACHABLE`：35（既有 5 条 + 本轮新增 AC-198…AC-207 共 30 条预期 warn）
- 新增条目专项核对（`/requirements/171..180` 与 `/acceptance/197..206`）：**0 条 block**，仅 30 条预期 `E_AC_UNREACHABLE` warn。
- 内存模拟（不落盘，仅将 `confirmation.digest` 置为 rev39 摘要且将 `prd-contract-baseline.json` 临时重钉至 rev39）：**0 条 block**，`144` 条 warn（`E_PRD_CONTRACT_DEBT: 109` + `E_AC_UNREACHABLE: 35`）。

### 2.2 版本与条数核对

- 命令：`py -X utf8 -c "import json,re;t=open('prd/PRD-0001.md',encoding='utf-8').read();b=json.loads(re.search(r'\`\`\`codist-prd\n(.*?)\n\`\`\`',t,re.S).group(1));print('rev',b['revision'],'reqs',len(b['requirements']),'acs',len(b['acceptance']));print([r['req_id'] for r in b['requirements'][-10:]])"`
- 退出码：`0`
- 原始输出：`dispatch/M9/PRD39/run/02-prd-counts.out`
- 输出 SHA-256：`30bdfd1cf5b226e34bd82fc74bee21d3eeaa2a0b8256c79e769b9ab52f6a62c3`
- 内容：

```text
rev 39 reqs 181 acs 207
['REQ-172', 'REQ-173', 'REQ-174', 'REQ-175', 'REQ-176', 'REQ-177', 'REQ-178', 'REQ-179', 'REQ-180', 'REQ-181']
```

### 2.3 最长 statement 长度核对

- 命令：`py -X utf8 -c "import json,re;t=open('prd/PRD-0001.md',encoding='utf-8').read();b=json.loads(re.search(r'\`\`\`codist-prd\n(.*?)\n\`\`\`',t,re.S).group(1));print(max(len(r['statement']) for r in b['requirements']))"`
- 退出码：`0`
- 原始输出：`dispatch/M9/PRD39/run/03-max-stmt-len.out`
- 输出 SHA-256：`2d024d48a12df008a761966f8d5ad3b6176a5beb86df04ceb65ad97e11da2744`
- 内容：

```text
300
```

### 2.4 需求覆盖双向互指复核（只读）

- 命令：`PYTHONPATH=F:\codist\src PYTHONIOENCODING=utf-8 py -X utf8 -m codist.sources check --prd prd/PRD-0001.md`
- 退出码：`0`
- 原始输出：`dispatch/M9/PRD39/run/04-sources-check.out`
- 输出 SHA-256：`5d2df7c09d5f21bdc2ca98d73a35fc2a9e836274c30ffde4b2c9f264c3de064c`
- 内容：

```text
codist：全部章节都有判定
```

## 3. 禁区核对

- 未执行 `codist.prd confirm` / `register` / `milestones confirm`。
- 未改动 `docs/prd-contract-baseline.json`、`reqdiscuss/codist/coverage.json`、`reqdiscuss/codist/claims.json`、`docs/plan.milestones.json`、`arch/`、`reviews/`、`src/`、`tests/`。
- 未执行任何 Git 写操作；未跑全量测试套件。
