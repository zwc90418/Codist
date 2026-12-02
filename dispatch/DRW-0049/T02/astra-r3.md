## 结论
accepted。按 AC-210 c1–c7 复核，r2 唯一未关项已关闭，四个旧用例均未弱化。本轮只读核对源码与改写前后的断言，未跑测试、未改文件。

## 生产侧
通过。无锚时 `_select_baseline` 返回空基线；`check_repository` 不读 `arch/ratchet.json`，直接以空条目判增长。有锚时仍读取工作副本并核验 SHA-256，缺失或不符即阻断。见 `src/codist/arch_ratchet.py:184`、`src/codist/arch_ratchet.py:272`、`src/codist/arch_ratchet.py:300`。

没有过度收紧：rev22 在 400 行可注册；增长后，无锚复查阻断；rev23 首锚无授权被拒，取得授权后可注册。见 `tests/test_arch_ratchet_anchor.py:132`。

## 四个用例
- 首锚：**同一件事**。首锚注册和注册后复查都要求恰好四条 `W_ARCH_RATCHET_APPROVED`，逐条按顺序比较代码、`warn` 级别、路径和完整文案。移除的是“无锚也能凭工作副本产生审批警告”的旧预期。`tests/test_arch_ratchet_anchor.py:139`、`tests/test_arch_ratchet_anchor.py:148`
- 存量上限：**同一件事**。已列入的 401 行及回落至 400 行均无发现；未列入的 401 行、已列入但涨至 402 行均阻断。rev23 后两者同码，但精确断言以路径和完整文案区分原因。`tests/test_arch_v4_gates.py:259`
- 审批上限：**同一件事**。实测 402 行时，上限 402、403 各得一条精确警告，上限 401 则阻断且无警告。空白引用改在候选锚入口验证：即使有注册授权，仍精确报基线条目无效，且不新增注册事件。`tests/test_arch_v4_gates.py:293`、`tests/test_arch_v4_gates.py:307`
- 旧 due：**同一件事**。同一条带未来 `due` 的 401 行记录注册后，401 行精确返回 `[]`，402 行只报该路径的 `E_ARCH_RATCHET_GROWTH`。`tests/test_arch_v4_gates.py:331`
- 新增无锚对照：**确实断言阻断**。先确认注册锚为 `None`；即使工作副本写了 401 行上限，实测 401 行仍精确报该路径唯一的 `E_ARCH_RATCHET_NEW`，且无警告。缺省 400→450 的 CLI 对照还断言手填基线前后退出码均为 `2`、发现完全一致。`tests/test_arch_v4_gates.py:276`、`tests/test_m10_ratchet_config.py:137`

## 必须继续修的清单
- **AC-210 文本依据：** 无。c7 要求的“只有已登记历史基线可豁免，缺省 400 仍有效”已有正反对照。`prd/PRD-0001.md:6280`
- **超出文本：** 无必修项。