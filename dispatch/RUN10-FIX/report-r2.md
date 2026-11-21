STATUS: done

- P1：教学门要求恰好一份绑定的 `gates.log`，用同一份验过 SHA-256 的字节按 `run_id` 复算总调用数与非零数；忽略注记与其它轮次，拒绝空流水、畸形调用及计数不符。夹具独立复核为 10 次调用、3 次非零。
- P3：补了记录路径指向根外真实文件的符号链接反例，断言 `/rerun/record/path` + `E_FIELD_OUT_OF_RANGE`；当前 Windows 无法创建符号链接，仅跳过该子用例。
- 验证：Teaching 8 项、worker contract 178 项，均退出 0，各含同一个符号链接跳过。命令、输出和哈希见 `receipt-r2.md`。
- 正式 M7 仍缺 `record`，按设计拒绝收口。未改正式材料、未跑正式实验或全量测试、未嵌套评审、未写 Git，待督导复审。
