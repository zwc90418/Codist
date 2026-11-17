VERDICT: changes-requested; P0=0 P1=1 P2=1 P3=1

- **P1 — 重签尚未闭合。** [drawings/DRW-0002.md:5561](/F:/codist/drawings/DRW-0002.md:5561)：`confirmation.at` 仍为 `2026-11-17T23:59:00+08:00`，晚于本次复核时刻（约 22:49）。86 步收据已补齐，命令及退出码与机器步骤一致；但“会重签”尚不是落盘事实。须在收据完成后按实际时刻签署。

- **P2 — 新增放行条件会掩盖额外错误。** [tests/test_cli_exit.py:96](/F:/codist/tests/test_cli_exit.py:96)、[tests/test_contract_e2e.py:246](/F:/codist/tests/test_contract_e2e.py:246)：前者只要输出含 `E_OWNER_DUPLICATE` 就跳过，即使同时存在其他阻断；后者接受 portability 退 2，却未限定命中的文件和错误集合，新增路径或凭据泄漏也能通过。应精确限定已知缺陷，额外 finding 必须失败，并登记例外 owner/到期日。

- **P3 — 首行说明仅部分修正。** [tests/test_negative_cli.py:1](/F:/codist/tests/test_negative_cli.py:1)、[drawings/DRW-0002.md:1589](/F:/codist/drawings/DRW-0002.md:1589)：正文已补 portability 例外，但模块 docstring 和交付物 `shape` 仍统称“stdout 首行”。应同步写明 portability 检查任意行，W-23/W-24 检查 stderr 首行。

上一轮闭合情况：接线 P1 已闭合；干跑/重签 P1 部分闭合；C-16 P2 已闭合（`expected failure` 不再通过）；说明 P3 部分闭合。未发现 P0。

全程只读，未运行测试、未写盘。