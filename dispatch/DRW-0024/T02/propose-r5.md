**T02 提交 `propose(repair)`，未交付 AC-18 / AC-19。** 回执见 `dispatch/DRW-0024/T02/report.md:1`。

临时根实测：补齐 `arch/discipline.json` 后，`review run --type code` 仍只调用 `reuse` 和 `probe`，报告没有 `rubric.lenses`，旧 `check` 却返回 0。裁定四只授权补确认件，不能让三个既有成功夹具返回结构化作答；但 AC-18/c2 明确要求缺栏即拒收。

请督导授权这三处夹具在 CLI 通道边界提供一次完整作答，并指定生产通道的作答来源。原断言、报告组装和 `check` 均保留。

基线回归运行 227 例，跳过 1 例，无失败；架构检查退出 0。未运行 C-01、验收或自评审；仅更新回执，未改代码、测试、Git 或账本。

STATUS: propose