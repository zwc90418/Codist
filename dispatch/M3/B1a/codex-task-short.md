# codex review (short)：B1a DRW-0011 候选

只读评审，不修改文件、不写账本、不写 Git。已知：`src/codist/flow.py` / `flow_model.py` 尚未实现，`check --stage list` 的 2 条 `E_AC_UNREACHABLE`（AC-10/AC-12）是 B2a 之前的预期环境阻塞，不作为候选缺陷；请评审其余部分。

必读：`dispatch/M3/B1a/DRW-0011.candidate.md`、`prd/PRD-0001.md`（REQ-06/07/09/10、AC-10…AC-15）、`arch/ARCH-0001.md` rev3、`drawings/DRW-0004.md`、`src/codist/drawing_schema.py`、`dispatch/M3/B1a/report.md`。

只回答 5 个问题，每条 1–3 句：
1. scope/AC 是否覆盖 REQ-06/07/09/10 与 AC-10…AC-15；有没有把 M4/M5 需求塞进来。
2. 任务 T01–T05 的边界/依赖/顺序是否合理；交付物是否回指 REQ；`expected` 的 machine 是否绑真实 `run`、有没有伪造。
3. entrypoint/wiring 是否可解析、e2e 与 invoke 同签名、正负例是否齐全；`@6`/ARCH pin 是否正确。
4. 有没有删/缩 scope、交付物、步骤，或把计划态模块写成已实现。
5. 除已知的 2 条 `E_AC_UNREACHABLE` 外，有没有 P0/P1 级不可注册风险。

输出：第一行 `P0=n / P1=n / P2=n`；逐条 `[P0/P1/P2] 文件:行 问题 → 建议`；最后写“未发现未处置 P0/P1”或列出阻断项。不要复述背景。
