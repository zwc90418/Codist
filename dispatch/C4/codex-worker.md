**STATUS: blocked。** `ARCH-0001` rev20 已迁移至 `codist/arch@4`，驱动、证据、模块映射、规模棘轮和时钟门已接入检查入口。默认 `arch check` 退出 0；加 `--placeholder` 后，唯一阻塞码是 `E_PLACEHOLDER_MISSING`。

176 个定向测试通过。缺优先级和缺冲突规则的探针在检查、注册入口均返回同码，且未写事件或快照。未签字、未注册、未重钉图纸。

**剩余阻塞：** API 已分开返回 `findings` 和 `warnings`，但生产 `arch check --json` 仍输出原数组。下一步需授权修改 `src/codist/arch.py:73`。退出码、哈希和逐门证据已落盘，见 `dispatch/C4/report.md:1`、`dispatch/C4/receipt.md:1` 和 `dispatch/C4/blocked.md:1`。