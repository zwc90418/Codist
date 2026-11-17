# DRW-0003 rev17 独立评审（只读）

仓库根 `F:\codist`。只读，不跑测试，不改文件，不用 Git。

评审对象：`drawings/DRW-0003.md`（`codist/drawing@7`，rev17，pin PRD rev33 / ARCH rev19）。上一轮 fail 记录在 `reviews/DRW-0003.rev16.review.json`（F-01…F-08）。干跑与证据在 `dispatch/DRW-0003/dry-run.md`、`dispatch/A1-DRW-0003/run/dryrun/summary.json`、`dispatch/A1-DRW-0003/tools/`。对照 `arch/ARCH-0001.md` 的 modules/layers 与 `prd/PRD-0001.md` 的 REQ-56/AC-72。

请判：
1. F-01…F-08 是否逐条真修（F-01 真实测试、F-02 真拒绝+首行码/fix、F-03 整仓 discover、F-04 账本前后比较、F-05 页首与 scope 一致、F-06 must_not 收窄、F-07 真实业务缺口、F-08 layer 与 ARCH 一致且无 service→cli 假边）。
2. `@7` 迁移是否真实：24 步 do/intent/expect；22 交付物 infrastructure；14 wiring error_code；created 覆盖；EP-03 W-14；未删弱断言/交付物/scope。
3. pin/hash 与 ARCH 模块/层是否一致。
4. 干跑是否诚实（含 C-06/C-07 在 %TEMP% 副本、T05 C-01 与 T07 C-04 的外部漂移 red）。
5. 有无新 P0/P1/P2。

已知外部漂移：`DRW-0001` 工作树是 rev29 草稿（未注册，账本 rev28），archive 缺 rev28 快照；EP-03 因此重钉 rev25。T05 C-01 的 `tests.test_contract_checklist` 因 rev29 的 `do` 字段而红；T07 C-04 全量套件 3018 条 62F/5E，集中在 OWNERS/handover 与其它图纸。判断该处置是否足够。

输出第一行 `CONCLUSION: pass|pass-with-notes|fail`，第二行 `FINDINGS: N`，然后每条 `severity | id | path:line | 证据 | 为什么 | 怎么修`；无 finding 写 `FINDINGS: 0`；可加 `NOTES:`。
