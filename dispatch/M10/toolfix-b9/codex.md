toolfix-b9 三项修复已落地。ARCH 在生效后拒绝 `--no-placeholder`，生效前的夹具调用会留下警告。PRD 和图纸在没有 `codist/arch@3` 时也会执行已生效的收据门。PRD 判门与入账使用同一个锁内时点。

101 项直接相关测试通过，临时放宽判据后四个目标断言均按预期失败。C-4 仍退出 1，49 个 M10 派发失败均在未修改的 HEAD 复现，`tests.test_prd` 模块缺失。其余验收通过，禁写集命中为零。

图纸写入口仍接收调用方时钟。统一图纸判门与入账时点需要另行授权修改 `drawing.py`。详见 [报告](F:/codist/dispatch/M10/toolfix-b9/report.md) 和 [验收证据](F:/codist/run/toolfix-b9)。