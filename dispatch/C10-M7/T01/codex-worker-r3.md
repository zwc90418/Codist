已修复 r2 的两条 P1 和一条 P2。

- `doctor.check_skills` 对已声明 worker 配置的项目，在缺少 `worker/` 或 PRD skill 时报告 `E_DOCTOR_MISSING`，并指向缺失路径。旧 skills 夹具仍通过。
- 生产入口 `dispatch.request` 将可选三轴和 `worker_md` 写入账本并计入指纹。`fields=None` 保持旧 payload 键集。
- AC-172/c2 在第二次派发后，从旧提示词的内联字节重算 SHA-256，确认它匹配第一条事件且不同于第二次。两次实测哈希已写入 [T01 收据](F:/codist/dispatch/C10-M7/T01/receipt.md:91)。

14 条合同测试、129 条既有回归和 8 条单独运行的 AC 用例全部通过。同一红探针在隔离基线退出 `1`，在实现工作区退出 `0`。

STATUS: done