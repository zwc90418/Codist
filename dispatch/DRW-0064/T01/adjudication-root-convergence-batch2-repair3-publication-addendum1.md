# DRW-0064/T01 Batch 2 第三次修复包一附加裁决：旧测契约对齐

> 时间：2026-12-10T15:37:14+08:00  
> 状态：R-25 生产行为已由督导独立复验；本附加裁决只授权一项旧测契约对齐，不是包一或 T01 受理。  
> 授权：`operator@2026-12-10T14:26:45+08:00:t01-batch2-publication-record-b#DRW-0064/T01`  
> 写集自主权：`operator@2026-12-10T07:34:03+08:00:t01-file-and-writeset-autonomy#DRW-0064/T01`

## 结论

采用 worker 提案 **A**。保留 R-25 的错链 fail-closed 生产行为，不允许“删除整个 `ledger/` 后静默重置旧链发布记录”。该旧磁盘状态与跨链复制发布记录不可区分，静默覆盖会直接削弱本次修复的核心防线。

督导复验结果见 `run/t01-supervisor-verify-batch2-repair3-20261210/final-verification.json` 与 `supervisor-findings.md`：9 项发布测试、36 项注册事务测试、S-07、Batch 1、C-02–C-08、架构精确例外、棘轮、规则、账本与 1,161 保护对象均通过；20 套件 328 项中唯一错误即本裁决对象。

## 唯一允许的施工写集

- 仅修改 `tests/test_prd_register.py` 的 `RegisterTest.test_missing_ledger_event_is_rebuilt`及为其直接服务的最小夹具/导入。
- 更新 `dispatch/DRW-0064/T01/receipt.md`，追加本次测试契约对齐的实际写集、命令、退出码与 SHA-256。
- 在当前 worker 运行目录写证据、`blocked.md` 与 `terminal.json`。

禁止修改任何生产代码、其它测试、ARCH/PRD/图纸/事件类型/历史账本与不可变快照；禁止弱化或删除其它断言；禁止 Git、HostReview、canonical 报告/评审请求、T02。

## 必须实现的测试契约

1. 保留原场景：注册链 A 后删除整个 `ledger/`，保留链 A 的发布记录与投影，再建链 B。
2. 断言 `prd.register_file` 对残留链 A 发布记录 fail-closed（抛出 `LedgerError` 或返回明确非零拒绝，按现有 API 实际形态选择），错误码/信息能识别错链或端点不符。
3. 断言拒绝后链 B 未被伪装成链 A 发布成功，旧发布记录与可疑投影字节保留，不产生静默覆盖。
4. 增加同一测试内的合法重建正例：显式清理旧链发布记录和旧投影后，从空库重新注册成功，账本只有 1 条新事件且 `prd.check_file` 通过。
5. 不得通过清空生产侧记录、放宽 `load_and_verify_record` 或特判 `seq=1` 求绿。

## 必须证据

- `py -X utf8 -B -m unittest tests.test_prd_register -v` 全绿。
- 包一 20 套件全量重跑并全绿（328 项或新增正例后的实际数量）。
- `tests.test_projection_publication` 与 `tests.test_registration_write_tx` 重跑全绿。
- `git diff --check`、账本全量校验、实际写集/行数/LF/零新增分号/保护对象审计。
- 完成后回 idle 并发布 `propose_pending`，交督导复核与独立只读复审。

本附加裁决不处理 R-26，不改变 R-25 生产语义，不接受 T01，不更新 PR #6，不启动 T02。
