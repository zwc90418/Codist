DRW-0048/T01 run5 已按 rev3 修复，待督导发起 astra-r4。

- 分配门严格校验 ARCH 对象、整数版本和 headroom scope；旧撤销在发生时锁定目标，未来同串授权生效也不会让已撤授权复活。
- 旧注册门恢复逐候选判据，仅新增十进制 seq 识别；无关历史异常不再误拒当前 ARCH 授权。W-10 分别验证布尔 `False` 和注册错误 `E_ARCH_RATCHET_GROWTH`。
- 指定 14 条证据命令均退出 0，Q5 合跑 **56/56**。逐项证据已写入 `dispatch/DRW-0048/T01/draft.md:70`，保留 run2–run4。

正本重算与账本 seq 1316 一致，rev3 的 `drawing_hash` 为 `fbfb0ce2…`，不是派工中写的 `938c3685…`。未改图纸或账本，未写 Git，未生成 `report.md`。