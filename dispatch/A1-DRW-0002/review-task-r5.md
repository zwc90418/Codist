只读终审 `F:\codist\drawings\DRW-0002.md` rev26（`codist/drawing@7`）与 `dispatch/DRW-0002/dry-run.md`。不要跑测试、不要写盘。
上一轮 `dispatch/A1-DRW-0002/codex-r4.md` 的 P2×1 + P3×1 已处置：

1. `test_contract_e2e` 的 EP-04 白名单改为解析完整路径
   （`line.split()[1].rsplit(":", 1)[0]`）并**集合精确等于**三个已知评审记录：
   `reviews/DRW-0001.rev29.review.json`、`reviews/DRW-0001.rev30.review.json`、
   `reviews/DRW-0003.rev17.review.json`；码集合仍精确 `{E_PORT_PATH}`。`.bak` 子串
   或新增文件会失败。
2. `dispatch/DRW-0002/dry-run.md` 结尾括号内的前 8 位已改成 `89c02af6`；
   `confirmation.at = 2026-11-17T22:59:10+08:00`，晚于 dry-run mtime `22:58:38` 与本稿
   mtime，`drawing_hash` 重算仍是 `89c02af6…`。

请核对这 2 条是否闭合，并确认是否还有 P0–P2。首行输出
`VERDICT: pass|pass-with-notes|changes-requested; P0=n P1=n P2=n P3=n`，随后按
`文件:行号` 列 finding；没有就写 `P0/P1/P2/P3: none`。
