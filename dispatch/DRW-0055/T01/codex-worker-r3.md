**T01 r3 未收口：P1-2 和 P2 已修，P1-1 待授权。** 回执见 `dispatch/DRW-0055/T01/report-r3.md:1`。

- 平铺配置升级前后 `config_sha256` 一致，实测命中同一条 `review.failed` 退避记录；非 `code` 不继承 `code` 组。
- `review_channel.py` 保持 1402 行、1940 条 AST 语句；`agents_config.py` 为 387/400 行。
- Worker 套件 181 通过、1 跳过；其余 54 项和 C-01～C-05 全通过。图纸检查退出 0，架构检查仅有原三条棘轮红。

**`propose(repair)`：请授权修改 `src/codist/review.py:832`。** 同一份缺 `timeout_s` 的旧配置，当前直调成功、正式运行仍错误放行。内存原型已验证：在正式探针成功后、`reuse` 前补严格校验，能恢复 `E_FIELD_MISSING`，同时保住直调兼容和 `reuse` 零读盘。禁写文件未改。