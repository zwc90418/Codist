STATUS: fail
P0: 0
P1: 1
P2: 5

- **P1 `src/codist/prd_revision.py:845`** — 快照只校验自身 `prd_hash`，注册查询只匹配 id/rev。删掉快照中的部分 REQ/AC 并重算同文件哈希后，缩减的 coverage 仍可能通过，未证明范围来自实际注册内容。**修法：**将机器块重算哈希与 registry／已验证注册事件的哈希核对；增加“快照自洽但与注册哈希不同”的拒绝测试。

- **P2 `src/codist/prd_revision.py:883`** — `coverage.req_refs=1` 等合法 JSON 坏类型会直接触发 `TypeError`；此处位于异常保护之外，无法返回要求的 block finding。**修法：**先验证 coverage 字段为字符串数组，坏类型返回 `E_DECISION_INCOMPLETE`，并覆盖 REQ/AC 两种字段。

- **P2 `src/codist/prd_revision.py:981`** — `gates` 返回值仅校验了外层对象。`registration.verdict=[]` 或失败结果的 `findings=1` 会在异常保护之外崩溃。**修法：**验证 verdict 为字符串、findings 为数组，再进行集合查询和遍历；坏形状统一返回非空 `E_DECISION_INCOMPLETE`。

- **P2 `src/codist/prd_revision.py:989`** — 删除所有 `/coverage*` finding 过宽。coverage 数组含非字符串但同时包含全部正确引用时，本地缺项检查为空，中央门的类型错误被过滤，最后只剩没有具体原因的通用拒绝。**修法：**仅去重本地已经报告的具体缺项，保留 coverage 类型、格式和其他校验错误。

- **P2 `src/codist/prd_revision.py:919`** — 注册读取异常会被 `prd_is_registered` 吞掉并归为“没有已注册事实”；快照损坏也归为 `E_DECISION_MISSING`。附带的“补评审报告”不能修复这些原因。**修法：**区分未注册、事实读取失败和快照损坏；后两者使用 `E_DECISION_INCOMPLETE`，指出实际故障文件及恢复注册事实／快照的步骤，同时保留两条评审补法。

- **P2 `tests/test_prd_first_picture_gate.py:258`** — 工作稿和注册快照始终相同，测试不能发现范围误读工作稿；也缺少 AC 缺项、id/rev、bytes_len、坏类型、门异常／坏返回／全部过滤的覆盖。**修法：**增加上述独立案例，断言具体 code、path、缺失引用及修复提示。现有 t2–t5 有原因断言，并非仅断言非空，但尚不足以证明完整合同。

静态审查；未运行测试或执行写操作。另：`PASSING_CONCLUSIONS` 明确包含 `pass-with-notes`，因此其满足中央门条件时放行符合指定合同。