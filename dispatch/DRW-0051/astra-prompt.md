# DRW-0051 独立只读评审

只读 `dispatch/DRW-0051/` 中的候选正文与设计说明、`drawings/DRW-0049.md`、`src/codist/drawing.py` 和 PRD rev51 的 REQ-196 / AC-222 条目。不读其他文件，不运行测试、收口、登记或修改命令，不输出机器绝对路径、主机或凭据。

逐项核对：仅 REQ-196 ↔ AC-222；五任务切分、依赖与写集；四条逐字 PRD 命令和 expect；实际写权限、预计行数及剩余额度；每个任务的唯一权威均有消费，有序接线与可失败的证据；摘要排噪、隔离门、关图包双方状态、TLS 只诊断是否均可执行；D1–D12 与发布 P1 到收口台账而非伪造自动断言。区分未来施工证据与本轮图纸结构验证。已知预算：queue 367→最多400；wake 398→最多400；closure 1476、closure_model 906、doctor 1380 各最多增长200；不得碰 ledger_core、ledger_shapes、supervisor、supervisor_loop。回答结论及 P0/P1/P2（无发现时写明各为 0），每项问题附候选文件定位及建议；输出相对路径。
