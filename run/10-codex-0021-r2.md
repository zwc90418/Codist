P0=0 P1=0 P2=0 P3=0

三条修正均正确，本轮复核未发现新问题。

- [干跑记录](F:/codist/dispatch/DRW-0021/dry-run.md:145) 无所列旧表述残留；原始结果确认：6 条 red、13 条 green，共 19 条均退 1，失败为 `AttributeError`。缺口 2 已明确由缺口 13 更新。
- `py` 不可用；改用已安装 Python 3.12 加 `-B` 执行同一门禁，退出 **0**，`records=ok`。三轴仍为 `delta / 已出图未开工 / revision=2`。
- artifact SHA `3261620b…`、96345 字节、确认哈希 `d253d48a…`、coverage、pins 均与当前图纸一致。
- 干跑时间晚于评审时间 **26 秒**；账本末条为 seq249，最后一次里程碑确认是 seq248，无 rev2 注册事件。
- 缺口 13 定义及处置行各一处，处置行无指定未决词。

全程只读，未运行完整测试套件或 `drawing check --stage full`。

VERDICT: pass