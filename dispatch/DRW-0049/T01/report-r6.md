# DRW-0049 / T01 第六轮回执

**结论：两项必补完成，r5 七项回归通过，四组指定验证退出码均为 0。** 新特批只能用于操作员批准的文件和目标行数；回放按 `min(payload.limit, 当前生效行限)` 算上限，缺 `limit` 的旧分配仍沿用当前行限。

## 六条判据自检

下列勾表示已逐项核对；注明的既有缺口没有在 r6 扩写。

- [x] **1 · 身份与前序。** 保留形状、角色、授权种类及 ARCH 身份校验；生产回放校验 `grant.seq < allocation.seq` 和 `grant.at ≤ allocation.at ≤ now`。追加继续用锁内同一时间戳校验前序；到期、撤销、收口仍由回放把关，未新增批准端生命周期门禁。
- [x] **2 · 批准依据。** r5 维持 `basis=min(from, measured)`、`from ≤ measured` 和 `from ≤ anchor`，历史默认锚为 400。`payload.limit` 只能压低、不能抬高本次上限；没有引入可信的批准前量测快照，不能把检查时的 `measured` 当成已冻结的 `S`。
- [x] **3 · 金额与特批。** 常设上限为 `max(basis,L)+floor(L/2)`，意图匹配才可到 `max(basis,L)+L`。只批 A 到 700：先写 B 到 700、A 到 701 或 A 到 600 均不授额、不占位；随后 A 到 700 成立，第二笔匹配申请锁内拒绝，回放也不会让更高 `seq` 的重复分配替换首笔。`from=400, to=1200, payload.limit=100000, 当前行限=400` 被拒；常设上限 600，匹配特批硬顶也只有 800。
- [x] **4 · 归属与生命周期。** 分配里程碑显式匹配或从授权继承；到期、撤销、收口按注入时刻失效。未增加消费上下文的里程碑或基线结算期绑定，r5 说明的未收口跨段借用缺口仍在。
- [x] **5 · 实际覆盖。** 保留逐文件按 `seq` 选最新有效分配，跳过错绑、超限和不覆盖锚点的记录；选中更窄的有效记录后不回退。仅在 `from ≤ anchor < measured ≤ to` 时消除增长 finding。公开判据与生产回放共用意图匹配和上限计算；未引入新的结算期判据。
- [x] **6 · 债与结算（核对缺口，未实施）。** 当前只在检查时回放额度并筛除相应增长 finding，不记录实际用额。仍缺按分配 `seq` 可追溯且幂等的拆分债（owner、到期里程碑），也未新增收口对增长已归还或由注册基线接管的证明。这些留给收口面；本轮不写账本。

## 历史布尔降级

新 `grant.recorded` 的 `single_grant` 如出现，只接受恰好含 `file` 和 `to` 的对象：`file` 为 `src/codist/<module>.py`，`to` 为正整数（布尔不是整数）。历史 `true`、`false` 保留原字节并允许核链读取，均按无批准意图降级；普通额度上限内仍可判断，超出普通上限一律不给额度，不推断文件或目标，也不回填历史。

## 验证收据

| 命令 | 结果 |
| --- | --- |
| `py -X utf8 -m unittest tests.test_m10_ratchet_engine` | 26 项通过，退出码 0 |
| `py -X utf8 -m unittest tests.test_event_payload_shapes tests.test_arch_schema_versions tests.test_ledger_core_closure` | 44 项通过，退出码 0 |
| `py -X utf8 -m unittest tests.test_m10_grant tests.test_arch_review tests.test_arch_v4_gates tests.test_arch_ratchet_anchor` | 54 项通过，退出码 0 |
| `py -X utf8 -m codist.arch check arch/ARCH-0001.md --json` | `findings: []`，退出码 0；保留 `W_ARCH_PLANNED_MATERIALIZED`、`W_ARCH_BUDGET_UNCALIBRATED` |

仅在验证会话内将 `py` 转发到 Python 3.12.9，`PYTHONPATH` 指向工作区 `src`。文本行数与字节换行复算一致：`arch_headroom` 197/400、`ledger_core` 1029/1040、`ledger_shapes` 565/580、`ledger_store` 501/520、`arch_ratchet` 328/400。

`tests/test_m10_grant.py` 的 SHA-256 前后一致：`6c33d4cb57c8b814adbccc82ca0d19ce092e53e277bb5e9011287f04e733725f`。未写生产账本、未改 `arch/`、未执行 `scripts/review.py`、未启用宿主 Goal。Git 元数据目录只读，未暂存或提交。
