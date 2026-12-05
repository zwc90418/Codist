**复审结论：r3 的 `ledger_seq` 拒写问题已修复，真实 pair 检查退出码为 `0`；但脚本入口仍能写入 CLI 会拒绝的非法记录，不能通过。**

**P0**
- 无。

**P1**
- **脚本与 CLI 共用写入函数，但不共用完整校验。** `src/codist/impact_cone.py:282` 的 CLI 会执行 `validate_v2_record_common`；`src/codist/impact_cone.py:166` 的 `write_record` 不执行它，而 T0 脚本在 `dispatch/M7B/scripts/write_impact36b.py:36` 直接调用该函数。用真实 r2 的内存副本分别设置 `revision=0`、`level="invalid"`：公共校验分别报 `E_IMPACT_SHAPE`、`E_IMPACT_LEVEL`，直接入口却都调用了原子写探针 **1 次**。最小修法：抽出一份完整写前校验，供 CLI 预检和 `write_record` 共用；这两个反例均应断言原子写调用 **0 次**。

**P2**
- **测试没有直接守住本轮修复的入口。** `tests/test_impact_cone.py:944` 对缺省序号断言的是字段校验和 `verify_record`；`tests/test_impact_cone.py:1253` 对回退序号手工组合校验，也未调用 `write_record`。此外，`tests/test_impact_cone.py:358` 用 unchecked 写入后预期 `check` 成功的记录，因此它并非只用于造坏数据。最小修法：对缺省、早于账本头、低于前序 `@2` 三种情况直接调用 `write_record`，断言拒绝且原子写未调用；正常写入场景走公开入口，只有坏记录或历史回放夹具保留 unchecked。

**P3**
- **行数收据已过时，硬上限仍通过。** `dispatch/M7B/T3-FIX3/report.md:16` 记录 `285/198/345`，当前实测为 **292/198/345**，均未超 `300/200/350`。`dispatch/M7B/T3-FIX3/report.md:19` 记录 `arch_impact` 净减 203 行；当前为 **1567 − 1768 = −201**，与 Git 的 **115 − 316 = −201** 一致。最小修法：更新收据，无需为旧数字删代码。
- **r3 的写集归属备注仍未关闭。** `dispatch/M7B/T3-FIX3/review/codex-r3.md:15` 要求独立收据；`dispatch/M7B/T3-FIX3/report.md:21` 是施工方自报，不能据此认定 T3 越界，也不能证明旧记录由谁处置。最小修法：督导附轮次起止路径及哈希差分，T0 单独确认旧记录处置。

**已核实**
- `src/codist/impact_cone.py:166` 先校验、后写入；`src/codist/impact_cone_inputs.py:97` 同时检查前序下界与当前账本头。真实 `r2@306` 的内存探针结果：缺省序号、`r3@304`、`r3@305` 均拒绝，原子写调用 **0 次**；合法 `r3@306` 调用 **1 次**。CLI 与两份 T0 脚本均进入公开写口：`src/codist/impact_cone.py:288`、`dispatch/M7B/scripts/write_impact36.py:37`、`dispatch/M7B/scripts/write_impact36b.py:36`。
- 实跑 `impact_cone check --pair PRD-0001.rev36__ARCH-0001.rev27`：输出 `impact@2 校验通过（PRD-0001.rev36__ARCH-0001.rev27）`，退出码 **0**。本次未写文件、未改 Git、未跑全量套件。

P0=0 P1=1 P2=1 P3=2  
CONCLUSION: fail