CONCLUSION: fail
FINDINGS: 1

| severity | id | path:line | 证据 | 为什么 | 怎么修 |
|---|---|---|---|---|---|
| P2 | F-12 | [ac92_probe.py:491](F:/codist/dispatch/A1-DRW-0004/tools/ac92_probe.py:491)、同文件第 500 行 | 两个 `created` 用例只断言返回码包含 `E_OWNER_DUPLICATE`。其新增文件也会经过 `_global_owner_drift`，独立产生相同错误码。 | 即使 `_check_created_global` 的文件、目录两处异常转换恢复为吞错，这两个用例仍会通过。消费者入口已覆盖，但上轮要求的三处分支回归证据尚未补齐。 | 保留完整 findings：文件用例断言目标文件的 `line=0` 冲突；目录用例断言 baseline 中 `src/codist/demo.py` 的 `line=0` 冲突。或增加空 diff 的声明检查用例，排除逐文件检查兜底，再补复跑收据。 |

NOTES:

- 五个用例均真实调用 `scope_drift.check`；普通修改反例及正常移交的 `E_SCOPE_DRIFT` 对照有效。
- 对照 rev5，未发现原命令、断言、交付物、禁区或 scope 被删除、弱化；`@7` 的 21 个步骤保留。
- 图纸哈希复算为指定的 `888d0774…59c9393`；PRD rev33、ARCH rev19 的哈希与 pin、账本 seq244/245 一致。
- 21 份步骤输出（含 C-02）均记录 exit 0；C-16 记录 15 项通过。签认时间 `01:27:00+08:00` 晚于干跑记录及输出 mtime。
- 全程只读，未运行测试、未写文件、未使用 Git。