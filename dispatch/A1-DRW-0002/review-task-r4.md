只读终审 `F:\codist\drawings\DRW-0002.md` rev26（`codist/drawing@7`）与 `dispatch/DRW-0002/dry-run.md`。不要跑测试、不要写盘。
上一轮 `dispatch/A1-DRW-0002/codex-r3.md` 的 P1×1 + P2×1 + P3×1 已处置：

1. 重签已落盘：`confirmation.at = 2026-11-17T22:56:45+08:00`，晚于 dry-run 的 mtime
   `2026-11-17T22:56:15+08:00` 与本稿 mtime `22:56:19`；`drawing_hash` 重算一致
   `89c02af6…`。86 步收据表在 `dispatch/DRW-0002/dry-run.md`。
2. `test_cli_exit` 不再“含 E_OWNER_DUPLICATE 就放行”：解析所有 `E_*` 行，集合必须恰好是
   `{E_OWNER_DUPLICATE}`；`test_contract_e2e` 的 EP-04 退 2 只允许
   `reviews/DRW-0001.rev29/rev30` 与 `reviews/DRW-0003.rev17` 三个已知文件，且码集合恰好
   `{E_PORT_PATH}`；新增文件/码一律失败，例外 owner/到期写在注释里。
3. 测试模块 docstring 与交付物 D-09 的 `shape` 已写明：多数 stdout 首行、portability 任意行、
   W-23/W-24 stderr 首行。

请核对这 3 条是否闭合，并确认是否还有 P0–P2。首行输出
`VERDICT: pass|pass-with-notes|changes-requested; P0=n P1=n P2=n P3=n`，随后按
`文件:行号` 列 finding；没有就写 `P0/P1/P2/P3: none`。
