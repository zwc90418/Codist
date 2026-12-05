复审发现 **1 条 P1、2 条 P2**。图纸绑定与 CRLF 修复可接受；ARCH 上一版事实、pin 类型校验仍有缺口。以下为静态审查，未跑测试、未使用 Git、未改文件。

P1（必须修）

- [src/codist/arch_register.py:310](F:/codist/src/codist/arch_register.py:310) — 注册投影仍能制造“上一版”，缩小必审差集。  
  evidence: `review_store.registered_revisions()` 第 991 行取投影与账本版本的并集；`registered_content_hash()` 第 598–602 行在没有对应账本事件时，回落到投影哈希与快照互证。反例：账本仅有 rev1，范围 `{REQ-01}`；本次提交 rev3，范围 `{REQ-01,REQ-02,REQ-03}`。向投影加入无事件的 rev2，并配套范围 `{REQ-01,REQ-02}` 的快照及哈希，便会选中这个伪上一版，只要求覆盖 `REQ-03`。现有 t1c 仅改快照，未覆盖此路径。  
  fix: ARCH 差集的上一版及其内容哈希必须来自已验证的 `arch.registered` 事件；投影只能交叉核对，不能补造注册事实。补“投影＋快照一致、账本无该版本”的拒绝测试，断言无新事件、无本版快照。

P2（应修）

- [src/codist/review_checks.py:301](F:/codist/src/codist/review_checks.py:301) — 显式 pin 的 `kind` 容器值仍会抛 `TypeError`。  
  evidence: `_explicit_pin_problem()` 在检查 `kind` 类型之前执行 `pin["kind"] not in _PIN_KINDS`；其余字段合法、`kind=[]` 或 `{}` 时，直接触发不可哈希异常，无法返回承诺的 `E_TYPE_MISMATCH /input/pins`。t4b 没有覆盖容器 `kind`。  
  fix: 先检查 `kind` 为字符串，再做闭集查找；补上述两种输入的结构化拒绝断言。

- [src/codist/review_checks.py:270](F:/codist/src/codist/review_checks.py:270) — 报告侧坏 pin 仍会在必需 pin 匹配时导致崩溃。  
  evidence: `_required_pin_missing()` 直接把报告 `input.pins` 的字段组成集合。保持显式必需 pin 合法，仅将报告对应 pin 的 `hash` 改成 `[]`：`_check_pins()` 会记录哈希不匹配，但调用链继续，随后集合构造抛 `TypeError`。完整报告形状检查在 `gates()` 第 1359 行，晚于第 1321 行的绑定检查，无法提前拦截。  
  fix: 在集合构造前完成报告侧 pin 形状校验，坏项返回 findings；补报告侧容器字段用例。有效必需 pin 被删除时仍须拒绝，不能通过过滤坏项静默放行。

其余复核结论：

1. **P1-1 可关闭。** `drawing_hash` 覆盖机器块除 `confirmation` 外的全部内容；`artifact_document()` 不写入 `confirmation`。因此 A、B 同哈希时，注册 JSON 内容等价；非机器块正文也不进入产物。未发现这条链上仍能“核 A、注册不同内容 B”的路径，可接受不修改 `drawing.check_file` 的方案。t8b 仍是门级测试，不是完整注册测试。
2. **P1-2 部分修复。** 已有账本版本的机器块篡改会被拒绝；二次读取后重新比较内容哈希，足以防止换快照缩小 `req_refs` 差集。但上述投影回落仍须修复。另外，该 helper 的 ARCH 分支核的是机器块内容哈希，并未核事件的原始 `snapshot.sha256`，不能描述为完整字节核验。
3. **P2-1 可关闭。** ARCH、里程碑传原始 bytes；PRD 的 UTF-8 decode/encode 保留 CRLF；图纸直接使用 raw。`arch_snapshot.write_snapshot()` 编码后以 `wb` 写入，字节口径一致。
4. **P2-2 尚未关闭。** 显式 `rev=True`、`hash=[]`、缺键已被拦截，但还有上述两条异常路径。注册侧 `_content_pin()` 保证字段可哈希并排除 bool revision，却未保证非空 id、正 revision；它不等同于完整形状校验。未发现这些值能绕过后续身份检查而成功放行。
5. **其余合同接线成立。** `@2` 仍统一进入 `review_checks.gates`；四处显式提供本次机器块 pins；legacy 在求值 `snapshot/pins/scope` 前返回。空 scope、有效 pin 删除、P0/P1、P2 owner/due 的拒绝逻辑保留；里程碑未确认版本跳过计划绑定的取舍可接受。
6. **验证边界。** 静态未见 PRD 字节绑定回归；没有比较基线，无法证明 t1–t7 或禁止修改的制品此前未被修改，也不宣称测试通过。

总判：`fail`；**P0=0，P1=1，P2=2**。