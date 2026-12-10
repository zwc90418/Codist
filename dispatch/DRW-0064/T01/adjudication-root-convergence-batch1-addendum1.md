# DRW-0064/T01 Batch 1 补充裁决：动码前止损边界修正

> 时间：2026-12-10T03:16:58+08:00  
> 状态：批准按修正边界重派 Batch 1；不是 T01 受理，不是正式 HostReview。  
> 授权：`operator@2026-12-10T02:34:56+08:00:t01-root-convergence-implementation-and-supervision#DRW-0064/T01`

## 结论与分类

Batch 1 首次派工 `D-2ab0c387f6444ff08f5c2eceb3f0b544` / run `f2c1db9bed5347dcaf7d9657d569b331` 在动码前触发硬止损，零生产/测试改动。三项实证成立，属于本批裁决边界遗漏，不是新实现缺陷，也不构成“两次修复不收敛”。

督导独立复核：

- 5 份探针/审计输出 SHA-256 全部与收据一致。
- 16,635 个非忽略工作区文件中，仅收据追加、官方账本事件与受管督导运行态变化；预期 7 路径零改动。
- 1,109 个受保护对象除官方账本 HEAD/current 外零漂移；累计 bundle 31/31 不变。
- 基线 `tests.test_m10_grant` 的 3 项/5 子测失败与 `tests.test_ledger_time_view` 的 REQ-210 期望确实互斥；写集外两套 fixture 测试基线 60/60 通过。

因此采用 worker 建议的方案 A，一次性修齐边界后重派；不把它记作第二次修复，不启动调查。若重派后再触发同类止损，按高密度监督规则累计并升级。

## 1. ARCH 例外补充已落账

- 补充 `operator.override` seq **2161**，hash `c8b96172d7be7795739f711156f22a60cdf74858a3ea7cfca0e46118aed3c5e8`。
- scope kind=`root_convergence_arch_mapping_deferral@2`，`supplements_override_seq=2157`。
- 仅新增 `E_ARCH_LAYER_IMPORT_INPUT`，且只适用于“缺失模块恰为 `ledger_write_tx`、导入边涉及 `ledger_write_tx`”的未归层事实。
- 明确不绕过 `E_ARCH_LAYER_IMPORT`、`E_ARCH_LAYER_IMPORT_OVERDUE`、`E_ARCH_CLOCK_READ`、`E_ARCH_RATCHET_GROWTH`、`E_ARCH_RATCHET_NEW` 或任何行为/安全/并发/时间/权限门。
- `arch check` 仍须如实显示未映射/planned 与限定例外，不得改校验器或把红写绿。

## 2. 预期写集由 7 扩为 9

新增两份仅为迁移历史 fixture 的测试文件：

- `tests/test_arch_ratchet_anchor.py`
- `tests/test_ledger_view.py`

原 7 路径不变。新增生产模块仍只有 `src/codist/ledger_write_tx.py`；不得新增其它生产文件或事件类型。

## 3. 授权迁移 3 处旧倒序断言（5 子测）

只迁移 `tests/test_m10_grant.py` 中与 REQ-210 / r18 F-01 数学互斥的旧原始 at 期望，不得删除或弱化安全断言：

1. `test_decimal_revoke_cannot_precede_its_grant`
   - 保留“撤销时 grant 尚不可见，服务拒绝且零追加”的正例。
   - 原始倒序夹具写入后，按前缀最大有效时间在 grant 有效时刻变为可见并撤销；不得再期待它始终不撤销。
   - 随后再次服务撤销应走已可见重复撤销旧错，零追加。
2. `_assert_legacy_target_fixed_at_revoke` 供 `test_expiry_listed_and_allocation_invalid` 与 `test_revoke_targets_recorded_grant_id` 使用
   - 早期 cutoff：仅第一个 grant 可见，撤销不可见，first 未撤销，无历史歧义。
   - 后期 cutoff：first 与 future 均可见，撤销按前缀最大有效时间可见，形成两项历史歧义；不得把 future 定向撤销或误报为已解决。
   - 所有非倒序旧授权串、十进制、`cause_seq`、歧义与分配门断言保持。

迁移后必须与 `tests.test_ledger_time_view` 的 r16/r18 期望一致，并保留原测试意图的反例。

## 4. 旧调用拒写与 fixture 迁移

- `grant.revoked` 迁移后，公共 `Ledger.append` 必须拒绝生产裸写；中央事务是唯一生产入口。
- 测试历史种子只能调用私有原始提交接口（或等价显式测试缝），并必须断言当前根为隔离测试账本。
- 迁移 5 处写集外 fixture：`test_arch_ratchet_anchor.py` 3 处、`test_ledger_view.py` 2 处；写集内 `test_m10_grant.py` 与 `test_ledger_time_view.py` 的既有种子一并改用同一私有原始提交接口。
- AST 门必须证明生产代码中 `grant.revoked` 的原始提交调用只出现在中央写事务模块；测试目录不受此生产限制，但不得暴露生产可用后门。

## 5. grant.revoke 公开错误口径

| 中央结果 | `GrantCli.revoke` / CLI |
|---|---|
| `appended_visible` | 返回已提交事件，CLI 0 |
| `replayed_visible` | 保持既有 `E_GRANT_REVOKED`，CLI 1，零追加 |
| `deferred_hidden` | 抛 `E_GRANT_DEFERRED`，明确“隐藏同键、尚不可见”，CLI 1，零追加 |
| `conflict` | 抛 `E_GRANT_CONFLICT`，CLI 1，零追加 |
| `rejected` | 保持原有参数/能力/找不到可见 grant 错误语义 |

隐藏结果不得返回可见成功，不得伪造撤销事件；后续 tick/冷启动必须能按新的可见 cutoff 重放。

## 6. 重派准出

- 预期 9 路径；`ledger_store.py ≤423` 且净增≤0，`ledger_time_view.py ≤400`，新模块≤400，`grant.py ≤400`。
- 中央四场景、两个隐藏同写、同键异义、CAS、单次读钟、生效边界、旧链回放全部有真实红/绿证据。
- `tests.test_ledger_write_tx`、`tests.test_ledger_time_view`、`tests.test_m10_grant`、`tests.test_arch_ratchet_anchor`、`tests.test_ledger_view` 全绿；C-02–C-08 原命令全绿。
- `arch check` 如实记录 seq 2157/2161 限定例外；`arch_ratchet check`、`rules check`、`git diff --check` 实跑。
- 不跑全量 discover、不请求 HostReview、不写 Git、不推进 Batch 2/T02。
