**P0=0，P1=0，P2=0，P3=1（沿用 r2）。结论：新增测试覆盖了原回退点，r2 唯一 P2 可关闭，本次复审范围内未发现新增 P0/P1/P2。**

[test_arch_unblock.py:316](/F:/codist/tests/test_arch_unblock.py:316) 调用真实 `impact.main`，仅替换时钟；三种场景同时约束退出码、取钟次数和过期诊断。若回退为 `check(root)`，授权因缺少时钟产生 `E_IMPACT_GRANT_SHAPE`，默认场景的退出码断言就会失败；显式场景使用相反的模拟时间，也能识别误用系统时钟。

| 文件:行 | 问题 | 修法 |
|---|---|---|
| [review-task-r2.md:22](/F:/codist/dispatch/PRE-M6/2026-11-12/G1-grant/review-task-r2.md:22) | P3：`record --write` 过程收据仍待补，仅记录、不阻塞 | 补完整命令、`at` 和退出码 |

本次仅静态核对，未运行测试、修改文件或提交；红绿验证未自行重跑。