# RUN9 评审题（只读；不许跑测试套件）

你在只读模式下审 `E:\codist_run9` 里的一张图纸与它的施工记录。**不要修改任何文件**，
不要跑 `unittest discover`（会挂死），不要跑会写盘的工具命令。只读文件 + 只读 CLI。

## 要审的四件事

1. **图纸是否忠实**：`drawings/DRW-0001.md` 里的每条步骤、每个交付物、每条 AC case，
   是否与 `run/gates.log` 的记录、`worker-report.md` 的叙述一致；有没有编造命令输出、
   删断言、把 red 写成 green、把没跑过的测试写成已跑；`negative.error_code` 是否为该负例
   **真实会返回**的码（不是统一填 `E_FIELD_MISSING`）。
2. **入口与 e2e**：`entrypoints[].invoke` 是否写真实产品入口（`{python} -m codist.…`）；
   若 e2e 用测试命令，是否按 `e2e.covers` 点名它证明的模块；有没有为了过门把所有入口
   退化成离线测试套件。
3. **skill / 教程是否教会了该知道的判据**：`plugins/codist/skills/**` 与
   `docs/DRAWING-CODES.md` 里 `@7` 与 M6 评审（三轴、`codist/review@2`、`ac_verdicts`、
   weak 的替代验证）的说明，够不够让一个冷启动 agent 不撞门禁地写出自然图纸。
   缺什么写清楚「哪一节缺哪条判据」——这属于 skill 缺陷，**不要**替它改 skill。
4. **退化信号**：有没有为了过新门把 `ac_verdicts`、负例码、case 写成退化形状
   （全填强断言、全填同一个码、把没跑的写成已跑）。这一条比错误码更重要。

## 输出格式（写进 `-o` 指定的文件）

```
P0: <条数>
P1: <逐条：文件:行 + 为什么>
P2: <逐条>
P3: <逐条>
结论: <可以收 / 不可收，一句话理由>
```

只写你**亲眼在文件或只读命令输出里看到**的东西；判不了就写「判不了，缺 X」。
