STATUS: done

# T-FIX 报告：DRW-0016 rev2 后三条测试预期更新

- 4 条红测全部按事实更新预期，未放宽判据：EP-02 改判 exit 0 / 首行 `pass`；`Legacy` 跳过真正的
  @7 图、只对 @7 之前的最新图断言不回扫；`ReadOnly` 改为在副本里自造 stale。
- 定向：`py -m unittest tests.test_contract_e2e tests.test_m5b_checks tests.test_prd_revision`
  → exit 0，119 tests OK。
- 全量：`py -m unittest discover -s tests -t .` → exit 0，2530 tests OK。
- 第 3 条的关键事实：scan 的 stale 判据按 `prd.rev` 求交、不读 `prd.hash`；只改 hash 不会触发。
  副本里把 DRW-0018 的 pin 回退到 rev28（其 scope 命中 rev28→rev30 变更）并写错 hash，scan
  必然报 `E_PRD_HASH_MISMATCH`；`before == after` 仍成立。
- `dispatch/M5B/waivers/DRW-0016-stale.md` 末尾已追加 resolved 行。
- codex r1 只读评审：PASS，P0/P1/P2/P3 均无，无需 r2。

交付：`receipt.md`（逐条命令/退出码与证明力对照）、`codex-r1.md`、`targeted-suite.log`、
`full-suite.log`。本轮未 commit，未改 `src/`、`drawings/`、`prd/`、`ledger/`、`plan`、其它测试。
