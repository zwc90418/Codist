# M9-D1 收据（receipt）

本收据逐条记录迁移前基线、干跑、首次落盘、落盘后复检、二次幂等复跑与离线定向测试的真实命令、退出码与关键输出。完整退出码流水由命令直接追加到 `dispatch/M9/CLAIMS-MIGRATION/gates.log`。

> 注：本仓 `codist` 位于 `src/codist`（未安装进 site-packages），执行 `py -X utf8 -m codist.claims ...` 时设置 `PYTHONPATH=src`；`scripts/claims_migrate.py` 与 `tests/__init__.py` 均自带 `src` 路径注入，无需额外环境变量。

## 1. 迁移前基线

### 1.1 strict 检查（迁移前）

- 命令：`PYTHONPATH=src py -X utf8 -m codist.claims check --prd prd/PRD-0001.md --strict`
- 退出码：`2`
- 输出行数：`730`（对应 `365` 条 finding：`E_CLAIM_SHAPE 117` + `E_CLAIM_STALE 234` + `E_REQ_NO_CLAIM 14`）
- 末尾输出：

```text
E_REQ_NO_CLAIM REQ-169: REQ-169 没有被任何 prd 条款认领；strict 不接受原子节豁免 （source_refs=['codist/2026-11-23-m8-worker-review-channels#08', 'codist/2026-11-23-m8-worker-review-channels#17']）
  fix: 该 REQ 没有被任何条款认领：给它的来源条款写 prd 判定，或把该节登记为原子节
E_REQ_NO_CLAIM REQ-170: REQ-170 没有被任何 prd 条款认领；strict 不接受原子节豁免 （source_refs=['codist/2026-11-24-m8c-convergence#01']）
  fix: 该 REQ 没有被任何条款认领：给它的来源条款写 prd 判定，或把该节登记为原子节
E_REQ_NO_CLAIM REQ-171: REQ-171 没有被任何 prd 条款认领；strict 不接受原子节豁免 （source_refs=['codist/2026-11-24-m8c-convergence#02']）
  fix: 该 REQ 没有被任何条款认领：给它的来源条款写 prd 判定，或把该节登记为原子节
```

### 1.2 非 strict 检查（迁移前）

- 命令：`PYTHONPATH=src py -X utf8 -m codist.claims check --prd prd/PRD-0001.md`
- 退出码：`0`
- 输出：`0` 行（零 finding）

## 2. 干跑（默认无 `--apply`，零写盘）

- 命令：`py -X utf8 scripts/claims_migrate.py`
- 退出码：`0`
- 关键输出：

```text
[dry-run] changed=117 backfilled=117 unchanged=1359 missing_entry=0 digest_drift=0
sha256_before=4b5efdef74a60e3462ebb9594033d1f0fb52cae19e1667fe33f769aa37325d0b
sha256_after=4b5efdef74a60e3462ebb9594033d1f0fb52cae19e1667fe33f769aa37325d0b
```

- 零写盘验证：
  - `git status --porcelain reqdiscuss/codist/claims.json dispatch/M9/CLAIMS-MIGRATION/migrate-report.json` → 空输出（`''`）
  - `Test-Path dispatch/M9/CLAIMS-MIGRATION/migrate-report.json` → `False`

## 3. 落盘迁移（首次 `--apply`）

- 命令：`py -X utf8 scripts/claims_migrate.py --apply`
- 退出码：`0`
- 关键输出：

```text
[apply] changed=117 backfilled=117 unchanged=1359 missing_entry=0 digest_drift=0
sha256_before=4b5efdef74a60e3462ebb9594033d1f0fb52cae19e1667fe33f769aa37325d0b
sha256_after=2b953c1e6e70824b5be1e3736deb33ae21d6317342b248da98b19c66320c78f4
```

- 落盘报告：`dispatch/M9/CLAIMS-MIGRATION/migrate-report.json`（`schema=codist/claims-migrate-report@1`，`backfilled=117`，`unchanged=1359`，`missing_entry=0`，`digest_drift=0`，`items=[]`）

## 4. 迁移后门禁复检

### 4.1 strict 检查（迁移后）

- 命令：`PYTHONPATH=src py -X utf8 -m codist.claims check --prd prd/PRD-0001.md --strict`
- 退出码：`0`
- 输出：`0` 行（零 finding，365 → 0）

### 4.2 非 strict 检查（迁移后）

- 命令：`PYTHONPATH=src py -X utf8 -m codist.claims check --prd prd/PRD-0001.md`
- 退出码：`0`
- 输出：`0` 行（零 finding，无回退）

## 5. 幂等验证（第二次 `--apply` 与 `--json`）

### 5.1 第二次 `--apply`

- 命令：`py -X utf8 scripts/claims_migrate.py --apply`
- 退出码：`0`
- 关键输出：

```text
[apply] changed=0 backfilled=0 unchanged=1476 missing_entry=0 digest_drift=0
sha256_before=2b953c1e6e70824b5be1e3736deb33ae21d6317342b248da98b19c66320c78f4
sha256_after=2b953c1e6e70824b5be1e3736deb33ae21d6317342b248da98b19c66320c78f4
```

### 5.2 `--json` 模式检查

- 命令：`py -X utf8 scripts/claims_migrate.py --json`
- 退出码：`0`
- 关键输出：`changed=0`、`counts={backfilled: 0, digest_drift: 0, missing_entry: 0, unchanged: 1476}`、`items=[]`、`claims_sha256_before == claims_sha256_after`

## 6. 离线定向测试与改动核对

### 6.1 新增测试 `tests/test_claims_migrate.py`

- 命令：`py -X utf8 -m unittest tests.test_claims_migrate -v`
- 退出码：`0`
- 关键输出：

```text
test_backfill_only_when_digest_matches (tests.test_claims_migrate.ClaimsMigrateTest.test_backfill_only_when_digest_matches) ... ok
test_digest_drift_is_reported_not_touched (tests.test_claims_migrate.ClaimsMigrateTest.test_digest_drift_is_reported_not_touched) ... ok
test_idempotent (tests.test_claims_migrate.ClaimsMigrateTest.test_idempotent) ... ok
test_real_repo_no_skeleton_entries_missing_kind_or_full_digest (tests.test_claims_migrate.RealRepoClaimsStrictTest.test_real_repo_no_skeleton_entries_missing_kind_or_full_digest) ... ok
test_real_repo_strict_is_green (tests.test_claims_migrate.RealRepoClaimsStrictTest.test_real_repo_strict_is_green) ... ok
----------------------------------------------------------------------
Ran 5 tests in 0.136s
OK
```

### 6.2 相关存量 claims 测试（回归核对）

- 命令：`py -X utf8 -m unittest tests.test_claims_backfill tests.test_claims_strict -v`
- 退出码：`0`
- 关键输出：`Ran 58 tests in 0.797s` / `OK`

### 6.3 差异规模与判定字段完整性

- `git diff --stat`：`reqdiscuss/codist/claims.json | 468 +`（117 条骨架 × 4 个补齐字段 `kind`/`text`/`full_digest`/`section_digest` = 468 行插入，0 行删除）
- 全量 1476 条 `verdict/target/reason/atomic/owner/note/line/empty/basis` 对比 `HEAD:reqdiscuss/codist/claims.json`：`total_entries=1476 changed_entries=117 verdict_diffs=0`
