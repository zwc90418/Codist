STATUS: fail
P0: 0
P1: 0
P2: 3

- **P2 [src/codist/prd_revision.py:859](/F:/codist/src/codist/prd_revision.py:859)** — 注册读取仍有异常逃逸窗口：`registered_content_hash()` 内部通过 `registered_revisions()` 后，`_registry_entry()` 会再次读取注册表；此时若发生读取失败或文件损坏，原始 `OSError`／`RuntimeError` 不会转成 `StoreError`，这里无法捕获，首图门直接异常退出。**修法：**在存储层统一转换后续读取异常，保留故障路径；增加“前次读取成功、后次读取失败”的回归案例，断言返回 `E_DECISION_INCOMPLETE`。

- **P2 [src/codist/prd_revision.py:979](/F:/codist/src/codist/prd_revision.py:979)** — r1 要求的故障恢复提示仍未补齐。快照损坏、注册事实读取失败虽然已改为 `E_DECISION_INCOMPLETE`，但附带的修法仍只有“补 @2／legacy 报告”；补报告无法恢复注册事实或损坏快照。**修法：**按故障对象提示恢复可读注册表／账本、从可信注册内容恢复快照并复核哈希，再重试门禁；同时保留两条评审补法。

- **P2 [tests/test_prd_first_picture_gate.py:458](/F:/codist/tests/test_prd_first_picture_gate.py:458)** — `test_t2e` 只覆盖“数组内混入数字”，未覆盖 r1 实际崩溃输入 `coverage.req_refs=1`，也未覆盖 `ac_refs` 非数组。删除新增的非数组防御分支后，该测试仍无法发现原问题回归。**修法：**对两个字段分别加入非数组输入，断言不抛异常，并返回对应 `/review/coverage/<field>` 的 `E_DECISION_INCOMPLETE`。

静态复核；未修改文件、运行测试套件或执行 Git 写操作。