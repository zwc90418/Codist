**T06 暂不能收口。** 七个入口和八类同轮复跑均有通过记录，阻塞点在两处无法复核的文件版本。

- **P1｜跨图清单第 3、4 行用了错误时点的摘要。** 两行都把 `47bb81b5…` 作为 `dispatch.py` 的交接值，但 T02 在记录该值后，又于 r3 修改了 `once` 的入口校验。T03 收据也明确说明无法核对交接字节。需要从 T02 r3 完工或 T03 开工快照计算 SHA-256，分别填回第 3 行的改后值和第 4 行的改前值。第 5 行的 doctor 接线、属主和 `Types` 验收记录均对得上。[跨图清单](F:/codist/dispatch/DRW-0020/T06/cross-drawing.md:9) · [T02 r3](F:/codist/dispatch/C10-M7/T02/receipt.md:74) · [T03 基线说明](F:/codist/dispatch/C10-M7/T03/receipt.md:44)
- **P2｜C-08 缺少测试文件的输入摘要。** 图纸要求记录契约文件 SHA-256 和八类同轮退出码。日志记录了命令、71 项通过和退出码 0，收据也声明追加 `Docs` 前做过字节校验，但两处均未给出当时的摘要。需要补入可追溯的运行时摘要，才能独立复核既有断言保持原样。[图纸](F:/codist/drawings/DRW-0020.md:2089) · [C-08 日志](F:/codist/dispatch/C10-M7/T06/run/C-08.out:2) · [收据](F:/codist/dispatch/C10-M7/T06/receipt.md:22)

其余核查通过。C-01 至 C-07 逐入口单跑，C-08 显式列出本图八类，C-09 仅跑 `Docs` 两项。指南七节各有复跑命令、对应 AC 和操作说明。`Docs` 只检查结构与命令。现有 Git 记录未见可归于 T06 的越权提交或注册图纸、账本改动。[指南](F:/codist/docs/WORKER.md:5) · [Docs 断言](F:/codist/tests/test_worker_contract.py:1632)

本次仅做只读核查，未跑套件。只读权限下，结论通过本回复交付，未写入 `dispatch/C10-M7/T06/codex-review.md`。

REVIEW: block