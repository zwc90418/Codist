r5 P1 可关闭；静态复审未发现新增 P0/P1/P2。

P0（阻断）| P1（必须修）| P2（应修）| P3（可选）：无新增。

修复核对：

- [review_checks.py:1731](/F:/codist/src/codist/review_checks.py:1731)：仅 `required_pins is not None` 启用 `require_events=True`，包括 PRD 的 `[]`。`bind_inputs`、未传显式 pins 的 `gates`、`prd_registration.write_confirmation` 保留原口径。
- [review_checks.py:281](/F:/codist/src/codist/review_checks.py:281)：该 id 有事件时，以事件版本和哈希核验；该 id 无事件时，第 317 行在“同类有事件”和“整类无事件但要求事件”两种情况下均拒绝。纯投影不能补造上游注册事实。
- [test_review_record_gate.py:458](/F:/codist/tests/test_review_record_gate.py:458)：t4g 的根只有 ARCH 注册事件，没有 `prd.registered`；第 487 行直接调用 `arch_register.register_file`，随后断言 stale、事件不变、无 rev2 快照，符合要求。

总合同的接线未见新增问题：`@2` 仍统一交给 `gates`；必需 pins 来自本次机器块；legacy 提前返回，新增读盘函数延迟求值；空 scope、显式 pin 删除及 P2 owner/due 检查仍在。里程碑仅对未确认版本跳过计划绑定。

观察（白名单外）

- [review_model.py:185](/F:/codist/src/codist/review_model.py:185) — 评审轴仍可能把纯投影版本当作上一版。  
  evidence: `review_store.registered_revisions()` 第 991 行仍取投影与事件并集；纯投影 rev1 可令 rev2 得到 `previous_revisions=[1]`，进而选择 `delta`。r5 的观察项结论成立。  
  fix: 单独授权评审轴读取面修复，并补纯投影上一版反例。本轮维持范围外遗留，不计 P1。

全程只读，未跑测试、未使用 Git、未改文件。未比较历史基线，因此不能证明 t1–t7 断言及 worker 写入范围此前未变；未将所述操作员并发变更归责于 worker。

总判：`pass-with-notes`；**P0=0，P1=0，P2=0**。