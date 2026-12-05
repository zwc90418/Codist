已完成 M9-D1 `claims.json` 机械迁移：**365 条 `--strict` 红已清零为 0**，零判定改动、零 `missing-entry`、零 `digest-drift`，二次 `--apply` 幂等（`changed=0`），新增离线与回归测试全部通过。

### 关键结果

| 项 | 结果 |
|---|---|
| `codist.claims check --strict` | `365` findings (`exit=2`) → **`0` findings (`exit=0`)** |
| `codist.claims check`（非 strict） | `0` findings (`exit=0`) → **`0` findings (`exit=0`)** |
| 迁移计数（`backfilled / missing_entry / digest_drift / unchanged`） | `117 / 0 / 0 / 1359` |
| 二次 `--apply` 幂等验证 | `changed=0`（`backfilled=0`, `unchanged=1476`, `exit=0`） |
| `claims.json` SHA-256 | before `4b5efdef74a60e3462ebb9594033d1f0fb52cae19e1667fe33f769aa37325d0b` → after `2b953c1e6e70824b5be1e3736deb33ae21d6317342b248da98b19c66320c78f4` |
| 差异核对 | `git diff --stat`：`468 insertions(+), 0 deletions(-)`；全量 1476 条判定字段 `verdict_diffs=0` |
| 定向测试 | `py -X utf8 -m unittest tests.test_claims_migrate -v`：**5/5 OK**；存量回归 `tests.test_claims_backfill` + `tests.test_claims_strict`：**58/58 OK** |

### 交付物

- 迁移脚本（默认零写盘、`claims_store.save()` 原子写盘）：[claims_migrate.py](file:///F:/codist/scripts/claims_migrate.py)
- 已补齐字段的判定账本：[claims.json](file:///F:/codist/reqdiscuss/codist/claims.json)
- 离线与真实仓库 strict/形状回归测试：[test_claims_migrate.py](file:///F:/codist/tests/test_claims_migrate.py)
- 迁移报告、收据、门禁流水与完工报告：[migrate-report.json](file:///F:/codist/dispatch/M9/CLAIMS-MIGRATION/migrate-report.json)、[receipt.md](file:///F:/codist/dispatch/M9/CLAIMS-MIGRATION/receipt.md)、[gates.log](file:///F:/codist/dispatch/M9/CLAIMS-MIGRATION/gates.log)、[report.md](file:///F:/codist/dispatch/M9/CLAIMS-MIGRATION/report.md)（首行 `STATUS: done`，含 6/6 自查清单）

未触碰任何禁写集，未执行 `git add/commit`，未调用 `codex exec`，未跑全量测试套件。
