# DRW-0049 / T02 第六轮施工回执（rev10）

**`propose(continue)`**：四个旧用例均保留并按 AC-210 c7 重写，另增一条无锚对照。指定十组 156 项全绿；实仓 ARCH 检查无阻断，8 笔旧额度断言原样通过。生产代码未改。

## 四个用例逐条对照

1. **首锚保留四条旧警告**（`tests/test_arch_ratchet_anchor.py:120`）。改前：五个文件注册 rev22 前已超限，要求无锚时用工作副本放行并出四条警告，随后检查 rev23 注册和复查的警告。改后：五个文件均为 400 行时注册 rev22，且无警告；增长后每个文件都报 `E_ARCH_RATCHET_NEW`。rev23 无授权时在 `/ratchet/grant` 被拒，且事件和快照不变；授权后首锚成功，注册与复查仍各精确匹配原四条 `W_ARCH_RATCHET_APPROVED` 的代码、级别、路径和文案，保留锚身份和 dry-run 重建断言。同一件事：首锚保留既有的四条审批警告，只是不再要求它们在无锚时提前出现。
2. **存量上限与还债**（`tests/test_arch_v4_gates.py:259`）。改前：用工作副本判断列入 401 行上限、未列入、涨到 402 行、还到 400 行四种情形。改后：先注册并核验锚；列入且实测 401 行、还到 400 行均无 findings 或 warnings，空锚下实测 401 行精确报告「不在基线」，401 行锚下实测 402 行精确报告「无足额增长审批」（两者在 rev23 都是 `E_ARCH_RATCHET_GROWTH`）。同一件事：仍区分已列入、未列入、存量增长与还债，只把存量上限的来源换成了已注册锚。
3. **审批上限与警告**（`tests/test_arch_v4_gates.py:293`）。改前：工作副本的 401 行存量实测 402 行时，审批到 402/403 行出警告，到 401 行或引用为空白则阻断。改后：已注册锚下，审批到 402/403 行各精确出一条 `W_ARCH_RATCHET_APPROVED`（校验级别、路径及包含审批上限的完整文案），到 401 行仍精确阻断且无警告。空白引用在已注册父锚之后单独验证：父锚上 402 行报增长阻断；即使给候选锚有效的注册授权，空白引用也在 `/ratchet/baseline` 被拒，无警告且无新增注册事件。同一件事：只有引用有效且额度足够的审批才能把增长阻断变成警告。
4. **旧到期字段不替代存量上限**（`tests/test_arch_v4_gates.py:331`）。改前：从工作副本读带旧 `due` 的 401 行条目，实测 401 行通过，402 行报增长阻断。改后：先把相同条目注册进锚，仍断言 401 行无发现、402 行仅报该文件的 `E_ARCH_RATCHET_GROWTH`。同一件事：未到期条目保护存量，不授权增长。

**新增无锚对照**（`tests/test_arch_v4_gates.py:276`）：rev22 在 400 行时注册，核验无锚；即使工作副本已列 401 行，实测涨至 401 行仍精确报该文件的 `E_ARCH_RATCHET_NEW`，无警告。

## 十组证据

`py -0p` 未找到已登记解释器；使用本机 Python 3.12.9、`-X utf8`、`PYTHONPATH=src` 和 `PYTHONDONTWRITEBYTECODE=1`。按指令的六条 `-m unittest` 模块组合执行，均退出 0；用 unittest 的发现计数独立核对分项及总数。

| 测试模块 | 通过 / 总计 |
| --- | ---: |
| `tests.test_m10_ratchet_config` | 14/14 |
| `tests.test_m10_ratchet_engine` | 31/31 |
| `tests.test_arch_cli_json` | 10/10 |
| `tests.test_event_payload_shapes` | 22/22 |
| `tests.test_arch_schema_versions` | 18/18 |
| `tests.test_ledger_core_closure` | 6/6 |
| `tests.test_m10_grant` | 20/20 |
| `tests.test_arch_review` | 4/4 |
| `tests.test_arch_v4_gates` | 12/12 |
| `tests.test_arch_ratchet_anchor` | 19/19 |

- 实仓 `-m codist.arch check arch/ARCH-0001.md --json` 退出 0：`findings=[]`，`arch.line_limit=400`，仅 `W_ARCH_BUDGET_UNCALIBRATED`。
- `tests/test_m10_ratchet_config.py:320` 的旧额度用例未改并单独复跑通过：seq 1418–1421、1424–1427 共 8 笔 `limit=400` 的旧额度在缺省和合法显式行限下均可回放。
- 未写实仓账本或注册产物，未运行 `scripts/review.py`，未启用宿主 Goal。测试中的注册和授权均在临时仓内完成。
