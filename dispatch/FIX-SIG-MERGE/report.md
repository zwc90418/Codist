STATUS: done

- 签名剥掉 `{python}`、`-m` 和 `[...]`，其余 token（含旗标和参数）按原顺序逐字比较。
- 两条新测试通过：`follow` 与 `follow --json` 不匹配；两边均为 `follow --json` 时仍报错。原可选段和不同子命令测试也通过。
- 四条 `-m unittest <模块> -v` 退出码：`tests.test_drawing_relations` 0、`tests.test_drawing_selfproof` 0、`tests.test_contract_e2e` 1、`tests.test_negative_cli` 0。
- 契约 E2E 的入口判定用例通过。唯一失败是 EP-04 对 `docs/TODO.md:1070` 报 `E_PORT_PATH`，独立可移植性扫描复现，未越界修改。
- 只影响 `E_STEP_USES_LATER_ENTRYPOINT`，不回溯已注册图。未跑冷启动或全量套件、未写本仓 Git、未发起评审；等待 astra 复审。证据见 `receipt.md`。
