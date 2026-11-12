STATUS: done

# G1 报告：通道④可用 + 影响面记录加宽

- **通道④真能用**：`closure check --milestone M5C` 缺口 0、无 `E_IMPACT_HOLD`；
  `impact status` 显示 1 条未过期授权（`GRANT-M5C-M6-2026-11-12`，到期 `2026-11-30`）。
  `closure check/confirm` 与 `drawing check` 都支持 `--now`，缺省系统时钟；时钟只在 CLI
  入口取一次，沿 domain 判定链注入。过期、坏形状、无 `arch/grants/` 三种情况仍挡住；
  非法 `--now` 退 3。
- **`impact check` = 0**：记录已重写为 `PRD-0001.rev30__ARCH-0001.rev16.r2.json`，
  `affected` = 旧集合 ∪ PRD 候选集（components 9→10，modules 7→21，drawings 0→2），
  `level` 仍 `minor`，`revision=2`，`evidence` 由工具重算。
- **全量**：`py -m unittest discover -s tests -t .` → **2513 tests OK，0 失败**（基线 2497，
  本轮新增测试 +16）。
- **自评审**：r1 0/0/3/1 → r2 0/0/1/1 → r3 **0/0/0/1**；P3 仅“record 历史输出未逐字落盘”，
  已在收据记录命令、`at`、退出码与可复核证据。
- **边界**：未跑 `closure confirm`；未改 `prd/`、`ledger/`、`drawings/`、`ARCH-0001.md`、
  `skills/`、`reqdiscuss/` 与授权原文。
