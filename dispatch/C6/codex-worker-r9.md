C6-r9 三处修复已完成，`arch_layers.py` 为 400 行。

- 普通包删除 `__cached__` 或 `__builtins__` 后，若存在同名子模块，门禁以 `E_ARCH_LAYER_IMPORT_INPUT` 拒绝。没有同名子模块时保留父包边。
- 类内私有导入按最内层类名改写，保留源码位置。跨层正确报告 `arch_schema → _C__tools`，同层正常通过。
- 裸 `import codist` 在命名空间根记录 `arch_schema → __init__`。实测旧实现也会为普通根记录这条边，本轮按 r9 对照要求将普通根排除。

75 项定向测试通过。真仓 `arch check` 退出 0，阻塞 0、stale 0。49 条基线逐条核对一致，两份 ARCH 逐字节相同，棘轮和允许清单通过原始哈希比对。

[验证回执](F:/codist/dispatch/C6/report-r9.md:1) · [新增 10 个回归用例](F:/codist/dispatch/C6/run/03-negatives.out:83)，历史前 82 行逐字节保留。