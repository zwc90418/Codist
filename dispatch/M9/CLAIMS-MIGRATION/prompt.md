# M9-D1：`claims.json` 机械迁移（把 365 条 strict 红清零，零判定、零猜测）

你是本仓施工 worker。这一轮**只做 `claims.json` 的机械字段迁移 + 一条迁移脚本 + 它的离线测试**，
不碰 `prd/ arch/ drawings/ ledger/ reviews/ src/ reqdiscuss/**/*.md`，不 Git，不跑全量套件。

## 事实（我已用命令核过，可复核）

1. `reqdiscuss/codist/claims.json`：`schema=codist/source-claims@2`，**1476 条**判定；当前切分器从 `reqdiscuss/codist/*.md` 也切出 **1476 条**，**id 一一对应、零缺条目、零多余条目**（`dispatch/M9/CLAIMS-MIGRATION/analysis.py` 的输出）。
2. `py -X utf8 -m codist.claims check --prd prd/PRD-0001.md --strict` 红 **365** 条：
   `E_CLAIM_SHAPE 117` + `E_CLAIM_STALE 234` + `E_REQ_NO_CLAIM 14`。
3. 365 条的**唯一成因**：有 **117 条判定是骨架**（`claims_store.skeleton()` 只写 `verdict/digest/anchor`），
   缺 `kind`、`text`、`full_digest`、`section_digest`（`body_digest` 视条款形态）。
   分布：`codist/2026-11-23-m8-worker-review-channels` 103 条 + `codist/2026-11-24-m8c-convergence` 14 条。
   - 117 条骨架缺 `kind` → 117 条 `E_CLAIM_SHAPE`；
   - 每条各缺 `full_digest` 与 `section_digest` → 117 × 2 = 234 条 `E_CLAIM_STALE`；
   - 这 117 条里有 14 条是 `verdict=prd` 的 REQ-158…REQ-170 来源条款；`claims_check.check_strict` 只在 **stale=False** 时把 target 计入 `claimed`，所以它们陈旧连带 14 条 `E_REQ_NO_CLAIM`。
4. **残差为 0**：1476 条判定的 `digest` **全部**等于当前切分器给出的 `digest`（`text` 逐字相同，或该条根本没有 `text`）。
   因此**不需要冻结基线、不需要逐条重判、不允许按相似度猜 `target`**——这不是"判定"问题，是"字段没写全"问题。
5. 判定内容（`verdict/target/reason/atomic/owner/note`）**一律不许改**，只许补齐缺失的机械字段。

## 要做的事

### 1. 新脚本 `scripts/claims_migrate.py`（默认只报不改）

- 入口：`py -X utf8 scripts/claims_migrate.py`（只报）与 `... --apply`（落盘）；`--project reqdiscuss/codist`、`--claims reqdiscuss/codist/claims.json`、`--json`。
- 判据（**唯一**合法判据，不许加启发式）：
  - `document = claims_store.document_claims(project)`；`entry = claims[id]`；
  - 若 `entry is None` → 记 `missing-entry`，**不创建**；
  - 若 `entry["digest"] != document["digest"]` → 记 `digest-drift`，**一个字节都不许改**；
  - 否则 → 用 `document` 的 `kind`、`basis`、`digest`、`body_digest`（有才写）、`full_digest`、`section_digest`、`text`、`anchor` 覆盖同名键，**保留其它所有键**（`verdict/target/reason/atomic/owner/note/line/empty` 及未知键）。
- 输出：逐类计数 + 未匹配清单（条款 id + 原因），并在 `--apply` 时写
  `dispatch/M9/CLAIMS-MIGRATION/migrate-report.json`（`{schema, at, project, claims_sha256_before, claims_sha256_after, counts:{backfilled, missing_entry, digest_drift, unchanged}, items:[...]}`）。
- 写盘必须走 `claims_store.save()`（已有原子写），不许自己 `open(...,'w')`。
- **幂等**：第二次 `--apply` 的 `changed` 必须是 0，`backfilled` 必须为 0。

### 2. 落盘

`py -X utf8 scripts/claims_migrate.py --apply`，然后：

```
py -X utf8 -m codist.claims check --prd prd/PRD-0001.md --strict   # 期望 exit 0，零 finding
py -X utf8 -m codist.claims check --prd prd/PRD-0001.md            # 期望 exit 0（非 strict 也不许回退）
```

再跑一次 `--apply` 证明幂等（`changed=0`）。

### 3. 新测试 `tests/test_claims_migrate.py`（离线、不依赖真实仓库状态的四条）

1. `test_backfill_only_when_digest_matches`：临时目录造一份带骨架条目的 claims.json + 一份文档，`digest` 相同 → 迁移后 `kind/text/full_digest/section_digest` 与切分器一致，`verdict/target/reason` 原样。
2. `test_digest_drift_is_reported_not_touched`：`digest` 不同 → 条目**逐字节不变**，报告里出现该 id。
3. `test_idempotent`：连续两次 `--apply`，第二次 `changed=0`。
4. `test_real_repo_strict_is_green`：对真实仓库跑 `claims_check.check_strict(claims, document_claims('reqdiscuss/codist'), requirements)` 断言返回 `[]`（读真实文件即可，别调 subprocess）。

外加一条**形状回归**（同一文件）：真实仓库里**不存在**缺 `kind` 或 `full_digest` 的条目（把这次债务钉死，新骨架条目必须自己补字段或走同一脚本）。

## 写集（只许改这些）

- `scripts/claims_migrate.py`（新建）
- `reqdiscuss/codist/claims.json`（只补字段，不动判定）
- `tests/test_claims_migrate.py`（新建）
- `dispatch/M9/CLAIMS-MIGRATION/migrate-report.json`、`receipt.md`、`report.md`、`gates.log`

## 禁写集（碰到就作废）

`prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、`src/`、`reqdiscuss/codist/*.md`（含 `coverage.json`）、
`docs/plan.milestones.json`、`docs/MILESTONES.draft.md`、`.git`。**不许 `git add/commit`**。

## 自评审方式（本轮不拉 codex）

按操作员 2026-11-24 的收束期纪律（`dispatch/M8/OPS-LOG.md` §33）：**M9 前的欠账清理轮不逐轮拉 codex/astra**，
改为自查清单 + 定向测试，最后统一一次 astra 复核。所以本轮：

- **不要**运行 `codex exec`，**不要**跑全量套件（22 分钟，督导自己跑）。
- `report.md` 里必须逐条打勾自查清单（下面 6 条），并贴真实命令与真实输出摘要（不许编）。

## 自查清单（`report.md` 逐条打勾）

1. `claims_migrate.py` 无 `--apply` 时零写盘（`git status --porcelain` 证明 claims.json 未变，提交前状态）。
2. `--apply` 只改字段、不改判定：随机抽 5 条（含至少 1 条 `out_of_scope`、1 条 `prd`）贴 before/after 关键字段。
3. 365 → 0：贴 `--strict` 与 非 strict 两条命令的 exit code 与最后一行输出。
4. 幂等：第二次 `--apply` 输出 `changed=0`。
5. `tests/test_claims_migrate.py` 定向跑绿：`py -X utf8 -m unittest tests.test_claims_migrate -v`。
6. 未碰禁写集：贴 `git status --porcelain` 全量输出（应只有写集里的 5 个路径）。

## 收据与报告格式

- `receipt.md`：逐条命令 + 退出码 + 关键输出（第一次运行与 `--apply` 后的各一次）。
- `gates.log`：**只许命令追加**，格式 `<命令> | exit=<n>`；人工补记必须带 `ANNOTATION` 且不写精确时刻。
- `report.md` 首行 `STATUS: done`（或 `blocked` 时改为写 `blocked.md`，不要写 `report.md`）。
  报告必须含：迁移前后 strict 计数、backfilled/missing-entry/digest-drift 三个计数、测试结果、自查清单打勾、`claims.json` 前后 sha256。

## 一条不许做的事

不许为了过门而**删条目、删测试、改判定、把 stale 改成"忽略"、或加豁免清单**。
如果出现任何一条 `digest-drift` 或 `missing-entry`，**停下来写 `blocked.md` 报给我**——那说明我的分析漏了东西，需要我重新裁定。
