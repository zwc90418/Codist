# DRW-0049 / T02 第六轮：四个旧用例按新规则重写（不是放宽）

反例 2 你已关掉，而且关得干净。现在只剩四个**旧用例**要求"无锚时信任工作副本"——它们编码的是被 AC-210 c7 取代的旧行为。rev10 已把两个测试文件给你。

## 裁定：重写夹具，不许删用例、不许放宽断言

1. **`tests/test_arch_ratchet_anchor.py:120` 的首锚夹具**：按你验证过的正确顺序重写——rev22 在 400 行时注册 → 超限后无锚必须阻断 → rev23 无授权被拒 → 授权后首锚成功，**保留四条 `W_ARCH_RATCHET_APPROVED` 与注册后复查的断言**。旧夹具"注册前就写 400+ 行"的写法删掉，因为它测的是一个已经不成立的前提。
2. **`tests/test_arch_v4_gates.py:244 / :262 / :284`**：三条都改成"**先有已注册锚**，再断言存量上限/审批结论"；并**新增**一条无锚对照，断言超限阻断。原来表达"无锚时工作副本可提供存量上限"的断言必须改成表达新规则，不许改成 `<=`、`in`、`assertTrue(any(...))` 这类弱化写法。

判据：这三个用例改完，仍要能各自证明它们**原本要证明的那件事**（存量上限从哪来、审批怎么记、warning 怎么出），只是"从哪来"变成了"从已注册锚来"。

## 其余不变

- 生产规则一行不改（`arch_ratchet.check_repository` 的无锚空基线保持）。
- 原写集不变：`agents_config.py`、`arch.py`、`arch_review.py`、`arch_headroom.py`、`ratchet_inputs.py`、`ledger_store.py`、`ledger_core.py`、`arch_ratchet.py`、`tests/test_m10_ratchet_config.py`、`tests/test_arch_cli_json.py`、`tests/test_m10_ratchet_engine.py`、`tests/test_arch_v4_gates.py`、`tests/test_arch_ratchet_anchor.py`、`dispatch/DRW-0049/T02/**`。
- 禁止集不变。8 笔旧额度断言保留。

## 证据（十组必须全绿，含之前红的两组）

```
py -X utf8 -m unittest tests.test_m10_ratchet_config
py -X utf8 -m unittest tests.test_m10_ratchet_engine
py -X utf8 -m unittest tests.test_arch_cli_json
py -X utf8 -m unittest tests.test_event_payload_shapes
py -X utf8 -m unittest tests.test_arch_schema_versions tests.test_ledger_core_closure
py -X utf8 -m unittest tests.test_m10_grant tests.test_arch_review tests.test_arch_v4_gates tests.test_arch_ratchet_anchor
py -X utf8 -m codist.arch check arch/ARCH-0001.md --json
```

回执 `dispatch/DRW-0049/T02/report-r6.md`：四个用例逐条"改前断言什么、改后断言什么、为什么仍是同一件事" + 十组证据。不要写账本、不要跑 `scripts/review.py`、不要开宿主 Goal。
