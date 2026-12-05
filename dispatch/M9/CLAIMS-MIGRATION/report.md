STATUS: done

# M9-D1 完工报告：`claims.json` 机械迁移

## 结论摘要

已完成 `reqdiscuss/codist/claims.json` 117 条骨架条目的机械字段补齐，新增迁移脚本 `scripts/claims_migrate.py` 与离线测试 `tests/test_claims_migrate.py`，并生成迁移报告与收据。**零判定改动、零启发式猜测、零 `missing-entry`、零 `digest-drift`**，`codist.claims check --strict` 由 **365 红清零为 0**。

| 指标 | 迁移前 | 迁移后 |
|---|---:|---:|
| `codist.claims check --strict` findings | 365（`exit=2`） | **0**（`exit=0`） |
| `codist.claims check`（非 strict）findings | 0（`exit=0`） | **0**（`exit=0`） |
| `backfilled` / `missing_entry` / `digest_drift` / `unchanged` | — | `117` / `0` / `0` / `1359` |
| 二次 `--apply`（幂等） | — | `changed=0`（`backfilled=0`, `unchanged=1476`） |
| `tests.test_claims_migrate` | — | **5/5 OK**（`0.136s`, `exit=0`） |
| 存量回归 `tests.test_claims_backfill` + `tests.test_claims_strict` | — | **58/58 OK**（`0.797s`, `exit=0`） |
| `reqdiscuss/codist/claims.json` SHA-256（before） | `4b5efdef74a60e3462ebb9594033d1f0fb52cae19e1667fe33f769aa37325d0b` | — |
| `reqdiscuss/codist/claims.json` SHA-256（after） | — | `2b953c1e6e70824b5be1e3736deb33ae21d6317342b248da98b19c66320c78f4` |

## 交付文件（全部在写集内）

- `scripts/claims_migrate.py`：默认只报不改（零写盘）；唯一判据 `entry["digest"] == document["digest"]`；写盘仅走 `claims_store.save()`；`--apply` 时落盘 `dispatch/M9/CLAIMS-MIGRATION/migrate-report.json`（纯幂等空跑时不覆盖既有迁移报告）。
- `reqdiscuss/codist/claims.json`：`git diff --stat` 为 `468 insertions(+)`、`0 deletions(-)`（117 条骨架各补齐 `kind`、`text`、`full_digest`、`section_digest` 共 468 行），全量 1476 条判定字段零改动（`verdict_diffs=0`）。
- `tests/test_claims_migrate.py`：含 3 条临时目录离线测试（`test_backfill_only_when_digest_matches`、`test_digest_drift_is_reported_not_touched`、`test_idempotent`）+ 2 条真实仓库回归（`test_real_repo_strict_is_green`、`test_real_repo_no_skeleton_entries_missing_kind_or_full_digest`）。
- `dispatch/M9/CLAIMS-MIGRATION/migrate-report.json`、`receipt.md`、`gates.log`、`report.md`。

## 自查清单（6/6 通过）

- [x] **1. `claims_migrate.py` 无 `--apply` 时零写盘**
  - 命令：`py -X utf8 scripts/claims_migrate.py`（`exit=0`）
  - 输出：`[dry-run] changed=117 backfilled=117 unchanged=1359 missing_entry=0 digest_drift=0`，`sha256_before == sha256_after == 4b5efdef74a60e3462ebb9594033d1f0fb52cae19e1667fe33f769aa37325d0b`
  - 核对：`git status --porcelain reqdiscuss/codist/claims.json dispatch/M9/CLAIMS-MIGRATION/migrate-report.json` 为空，`Test-Path dispatch/M9/CLAIMS-MIGRATION/migrate-report.json` 为 `False`。

- [x] **2. `--apply` 只改字段、不改判定（抽样 5 条，含 2 条 `out_of_scope` + 3 条 `prd`）**
  - 全量 1476 条对比 `HEAD:reqdiscuss/codist/claims.json`：`total_entries=1476 changed_entries=117 verdict_diffs=0`，`git diff --stat` 为 `468 insertions(+), 0 deletions(-)`。
  - 5 条抽样 before / after 关键字段对比：

| 条款 id | Before（骨架原值） | After（补齐后新增字段；原字段逐字不变） |
|---|---|---|
| `codist/2026-11-23-m8-worker-review-channels#01#c01` | `verdict="out_of_scope"`, `reason="里程碑置换由 plan.milestones.json 承担，不是 PRD 需求条目。"`, `digest="9bff9cced51bdcfa"`, `anchor="...#01"` | 原字段不变；新增 `kind="bullet"`, `full_digest="9bff9cced51bdcfa"`, `section_digest="80f8a18ffe2e588d"`, `text="**里程碑重排决定**：..."` |
| `codist/2026-11-23-m8-worker-review-channels#11#c08` | `verdict="out_of_scope"`, `reason="约束性声明：AC-17 属 REQ-11 不得退役/改写，AC-22/23 随 REQ-16 保留；无新增。"`, `digest="738fd6ff6e252fa8"`, `anchor="...#11"` | 原字段不变；新增 `kind="bullet"`, `full_digest="738fd6ff6e252fa8"`, `section_digest="777033015bb9ee2b"`, `text="**必须不退役**：..."` |
| `codist/2026-11-23-m8-worker-review-channels#02#c01` | `verdict="prd"`, `target="REQ-158"`, `digest="71c66f3c5c13bade"`, `anchor="...#02"` | 原字段不变；新增 `kind="sentence"`, `full_digest="71c66f3c5c13bade"`, `section_digest="a396a15887b94c98"`, `text="面向编程与架构设计经验薄弱的目标用户，..."` |
| `codist/2026-11-23-m8-worker-review-channels#08#c02` | `verdict="prd"`, `target="REQ-165"`, `digest="0f548d76bcca16f0"`, `anchor="...#08"` | 原字段不变；新增 `kind="bullet"`, `full_digest="0f548d76bcca16f0"`, `section_digest="a3c8af216c87eb47"`, `text="**第二层（L2 滚动特殊提示，活跃时自动附带、结案即滚出）**：..."` |
| `codist/2026-11-24-m8c-convergence#02#c05` | `verdict="prd"`, `target="REQ-171"`, `digest="fac1ade3d6c5f38f"`, `anchor="...#02"` | 原字段不变；新增 `kind="bullet"`, `full_digest="fac1ade3d6c5f38f"`, `section_digest="9b671a38b46be51a"`, `text="首次注册必须把注册时读到的原始字节逐字节归档到 ..."` |

- [x] **3. 365 → 0（strict 与非 strict）**
  - 迁移前 `PYTHONPATH=src py -X utf8 -m codist.claims check --prd prd/PRD-0001.md --strict`：`exit=2`，730 行（365 条 finding），末行 `fix: 该 REQ 没有被任何条款认领：给它的来源条款写 prd 判定，或把该节登记为原子节`
  - 迁移后 `PYTHONPATH=src py -X utf8 -m codist.claims check --prd prd/PRD-0001.md --strict`：`exit=0`，0 行（零 finding）
  - 迁移后 `PYTHONPATH=src py -X utf8 -m codist.claims check --prd prd/PRD-0001.md`：`exit=0`，0 行（零 finding，无回退）

- [x] **4. 幂等（第二次 `--apply` 输出 `changed=0`）**
  - 命令：`py -X utf8 scripts/claims_migrate.py --apply`（`exit=0`）
  - 输出：`[apply] changed=0 backfilled=0 unchanged=1476 missing_entry=0 digest_drift=0`
  - `sha256_before == sha256_after == 2b953c1e6e70824b5be1e3736deb33ae21d6317342b248da98b19c66320c78f4`

- [x] **5. `tests/test_claims_migrate.py` 定向跑绿**
  - 命令：`py -X utf8 -m unittest tests.test_claims_migrate -v`（`exit=0`）
  - 输出：`Ran 5 tests in 0.136s` / `OK`

- [x] **6. 未碰禁写集与未写 Git**
  - 本轮仅修改/新建了写集内的路径：`reqdiscuss/codist/claims.json`、`scripts/claims_migrate.py`、`tests/test_claims_migrate.py` 与 `dispatch/M9/CLAIMS-MIGRATION/{migrate-report.json,receipt.md,gates.log,report.md}`。
  - 未碰 `prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、`src/`、`reqdiscuss/codist/*.md`、`reqdiscuss/codist/coverage.json`、`docs/`、`.git`；未执行任何 `git add/commit`；按 `dispatch/M8/OPS-LOG.md` §33 未拉 `codex exec`，未跑全量套件。
  - `git status --porcelain` 全量输出（其余 `?? dispatch/...` 为本轮开工前工作区既有/督导侧未跟踪文件，本轮未触碰）：

```text
 M reqdiscuss/codist/claims.json
?? dispatch/C10-A1/
?? dispatch/C10-ARCH22/
?? dispatch/C10-ARCH23/
?? dispatch/C10-B1/
?? dispatch/C10-D4/
?? dispatch/C10-D5/
?? dispatch/C10-DESIGN/
?? dispatch/C10-KICKOFF/
?? dispatch/C10-M7/ARCH-0001.rev24.baseline.json
?? dispatch/C10-M7/ARCH-0001.rev24.draft.md
?? dispatch/C10-M7/DRW-0021-T01/
?? dispatch/C10-M7/DRW-0021-task-specs.txt
?? dispatch/C10-M7/DRW-0021/
?? dispatch/C10-M7/T02/
?? dispatch/C10-M7/T03/
?? dispatch/C10-M7/T04/
?? dispatch/C10-M7/T05/
?? dispatch/C10-M7/T06/
?? dispatch/C10-M7/apply_rev24.py
?? dispatch/C10-M7/build_rev24.py
?? dispatch/C10-M7/codex-review-rev24.md
?? dispatch/C10-M7/codex-review-rev24b.md
?? dispatch/C10-M7/full-suite-final.out
?? dispatch/C10-M7/full-suite-final2.out
?? dispatch/C10-M7/full-suite-final3.out
?? dispatch/C10-M7/group_failures.py
?? dispatch/C10-M7/make_review_rev24.py
?? dispatch/C10-M7/rev24-meta.json
?? dispatch/C10-M7/review-task-rev24.md
?? dispatch/C10-M7/review-task-rev24b.md
?? dispatch/DRW-0019/T03/run/inspect_arch.py
?? dispatch/DRW-0019/T03/run/inspect_parsers.py
?? dispatch/DRW-0019/T03/run/list_cli.py
?? dispatch/DRW-0019/T03/run/list_codes.py
?? dispatch/DRW-0019/T03/run/make_fixtures.py
?? dispatch/DRW-0019/T03/run/new_surface_block.py.txt
?? dispatch/DRW-0019/T03/run/patch_lexer.py
?? dispatch/DRW-0019/T03/run/patch_lexer10.py
?? dispatch/DRW-0019/T03/run/patch_lexer11.py
?? dispatch/DRW-0019/T03/run/patch_lexer12.py
?? dispatch/DRW-0019/T03/run/patch_lexer2.py
?? dispatch/DRW-0019/T03/run/patch_lexer3.py
?? dispatch/DRW-0019/T03/run/patch_lexer4.py
?? dispatch/DRW-0019/T03/run/patch_lexer5.py
?? dispatch/DRW-0019/T03/run/patch_lexer6.py
?? dispatch/DRW-0019/T03/run/patch_lexer7.py
?? dispatch/DRW-0019/T03/run/patch_lexer8.py
?? dispatch/DRW-0019/T03/run/patch_lexer9.py
?? dispatch/DRW-0019/T03/run/patch_real_parser.py
?? dispatch/DRW-0019/T03/run/patch_real_parser2.py
?? dispatch/DRW-0019/T03/run/patch_surface.py
?? dispatch/DRW-0019/T03/run/patch_surface10.py
?? dispatch/DRW-0019/T03/run/patch_surface2.py
?? dispatch/DRW-0019/T03/run/patch_surface3.py
?? dispatch/DRW-0019/T03/run/patch_surface4.py
?? dispatch/DRW-0019/T03/run/patch_surface5.py
?? dispatch/DRW-0019/T03/run/patch_surface6.py
?? dispatch/DRW-0019/T03/run/patch_surface7.py
?? dispatch/DRW-0019/T03/run/patch_surface8.py
?? dispatch/DRW-0019/T03/run/patch_surface9.py
?? dispatch/DRW-0019/T03/run/patch_tests.py
?? dispatch/DRW-0019/T03/run/patch_tests2.py
?? dispatch/DRW-0019/T03/run/patch_tests3.py
?? dispatch/DRW-0019/T03/run/probe_real_parser.py
?? dispatch/DRW-0019/T03/run/probe_surface.py
?? dispatch/DRW-0019/T03/run/receipt_facts.py
?? dispatch/DRW-0019/T03/run/run_gates.py
?? dispatch/DRW-0019/T03/run/run_steps.py
?? dispatch/DRW-0023/T07/r2-red.out
?? dispatch/DRW-0023/T07/r2-targeted.out
?? dispatch/DRW-0023/T07/r2-worker-final.out
?? dispatch/DRW-0023/T07/review-task-r2.md
?? dispatch/FIX-REVIEW-ENTRY/run/08-full-suite.out
?? dispatch/FIX-REVIEW-ENTRY/run/11-full-suite-final.out
?? dispatch/FIX-SIG-MERGE/run/08-full-suite.out
?? dispatch/M8/ac-shape.txt
?? dispatch/M8/amend-rev10.out
?? dispatch/M8/close-drw0023.out
?? dispatch/M8/commit-msg.txt
?? dispatch/M8/commit-msg2.txt
?? dispatch/M8/commit-msg3.txt
?? dispatch/M8/commit-msg4.txt
?? dispatch/M8/commit-msg5.txt
?? dispatch/M8/failures.txt
?? dispatch/M8/failures2.txt
?? dispatch/M8/full-suite-1.out
?? dispatch/M8/full-suite-2.out
?? dispatch/M8/g12.out
?? dispatch/M8/g12b.out
?? dispatch/M8/head-fails.txt
?? dispatch/M8/m8b-cases.txt
?? dispatch/M8/m8b-reqs.txt
?? dispatch/M8/suite2-fails.txt
?? dispatch/M8/t-channel.out
?? dispatch/M8/t-fail-a.out
?? dispatch/M8/t-fail-b.out
?? dispatch/M8/t-head-realrepo.out
?? dispatch/M8/tests-head-taskstate.out
?? dispatch/M8/tests-m8a-2.out
?? dispatch/M8/tests-m8a.out
?? dispatch/M8/tests-plan.out
?? dispatch/M8/v-arch.out
?? dispatch/M8/v-next-preflight.json
?? dispatch/M8/v-seg.out
?? dispatch/M8/v-segref.out
?? dispatch/M8/v-t01a.out
?? dispatch/M8/v-t01b.out
?? dispatch/M8/v-t01c.out
?? dispatch/M8/v-targeted.out
?? dispatch/M8/v-worker-help.out
?? dispatch/M8/v-worker.out
?? dispatch/M8/waivers/operator-signature-rev38.md
?? dispatch/M9/CLAIMS-MIGRATION/
?? dispatch/M9/R06-GREEN/
?? dispatch/M9/SUPERVISOR-STATE.md
?? scripts/claims_migrate.py
?? tests/test_claims_migrate.py
```

## 证据索引

- 迁移报告：`dispatch/M9/CLAIMS-MIGRATION/migrate-report.json`
- 门禁退出码流水：`dispatch/M9/CLAIMS-MIGRATION/gates.log`
- 命令收据：`dispatch/M9/CLAIMS-MIGRATION/receipt.md`
