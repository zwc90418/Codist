b9-r11 已完成。8 个目标模块共 102 例全部通过，所有指定判据通过。A–F 的变异均使目标用例失败，恢复后复跑通过。

全仓扫描确认，裸写注册历史的调用剩余 0 处。额外复跑发现 `test_close_projection_no_self_waiver` 在当前工作区和 `git archive HEAD` 基线均因 M8 preflight 读取 `arch/ratchet.json` 失败，本轮未改动该逻辑。

扫描命令、测试输出和变异证据已写入 [report-r11.md](F:/codist/dispatch/M10/toolfix-b9/report-r11.md)，结尾为 `STATUS: done`。