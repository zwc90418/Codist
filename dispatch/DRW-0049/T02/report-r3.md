# DRW-0049 / T02 第三轮施工回执（rev7）

**`propose(continue)`：** 两条裁定均已落实；反例 B 红转绿，十组回归共 151 项通过，实仓架构检查无阻断。

## 裁定落实

1. **追加门不查基线下界。** `src/codist/ledger_store.py:25` 先保留原审批校验（包括缺 `limit` 时的拒绝），再读项目配置，用 `arch_review.resolve_line_limit(section, non_exempt_max=0)` 取值，缺省为 400；不等时以 `E_LEDGER_SCHEMA` 在落盘前拒绝。新增用例证明同一临时仓的配置 399 低于启动下界 400：启动拒绝，等值追加通过。未改注册核验链路、额度算法或回放判据。
2. **薄委派。** `src/codist/arch_headroom.py:21` 签名不变，函数体只转发给 `arch_review.resolve_line_limit`。共享原 `HeadroomError` 实现，保留两端既有异常入口、`fix` 属性和文案。额度算术与回放未改。

## 反例 B 与旧额度

- **改前红：** 单跑 `tests.test_m10_ratchet_config.Config.test_appending_with_limit_different_from_configuration_is_rejected`，退出 1：`AssertionError: PayloadSchemaError not raised`（配置 400，提交 401）。
- **改后绿：** 同一用例未经修改，单跑退出 0；确认抛出包含 401 和 400 的 `PayloadSchemaError`，且临时账本内容不变。
- **实仓旧额度：** 保留并单跑 `test_real_pre_switch_approvals_keep_their_effective_limit`，退出 0。只读核验 seq 1418–1421、1424–1427 的 8 笔均为 400；以默认行限及临时配置启用合法显式行限，两种口径在各笔记录时刻回放均有效。独立读取账本 JSONL 复核了笔数和记录值。

## 回归证据

本机 `py -0p` 未找到解释器，直接调用同一 Python 3.12.9，使用 `-X utf8`，设置 `PYTHONPATH=src`、`PYTHONDONTWRITEBYTECODE=1`。下列模块均分别通过 `-m unittest <模块>` 执行，均退出 0。

| 模块 | 通过 |
|---|---:|
| `tests.test_m10_ratchet_config` | 10 |
| `tests.test_m10_ratchet_engine` | 31 |
| `tests.test_arch_cli_json` | 10 |
| `tests.test_event_payload_shapes` | 22 |
| `tests.test_arch_schema_versions` | 18 |
| `tests.test_ledger_core_closure` | 6 |
| `tests.test_m10_grant` | 20 |
| `tests.test_arch_review` | 4 |
| `tests.test_arch_v4_gates` | 11 |
| `tests.test_arch_ratchet_anchor` | 19 |

`-m codist.arch check arch/ARCH-0001.md --json` 退出 0，输出如下（压缩空白）：

```json
{"findings":[],"warnings":[{"code":"W_ARCH_BUDGET_UNCALIBRATED","severity":"warn","path":"/drivers/7/calibrated","message":"预算尚未校准"}],"arch.line_limit":400}
```

行数（实测/上限）：`agents_config` 408/410、`arch` 191/400、`arch_review` 345/400、`arch_headroom` 176/400、`ledger_store` 532/534、`ledger_core` 1046/1052。改动范围内 `git diff --check` 通过。未写实仓账本、配置、注册产物或 Git；未运行评审或开启宿主 Goal。
