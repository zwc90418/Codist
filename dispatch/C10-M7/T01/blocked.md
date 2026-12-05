# DRW-0020 / T01 兼容性阻塞

T01 的两组合同测试和八条 AC 用例全部通过。要收口既有 doctor 回归，需先补齐此轮允许清单之外的配置文件。

| 对象 | 冲突 |
|---|---|
| `tests/test_skills_inventory.py:90`、`tests/test_skills_inventory.py:116`、`tests/test_m6_review.py:640` | 既有断言要求仓库根的 skills 检查无 findings / CLI 退出 0。仓库根本轮只允许新增 `worker/code.md`。依 REQ-140 和 AC-165/c4，`arch`、`management`、`requirements` 缺配置会产生 `E_DOCTOR_MISSING`。 |
| `tests/test_skills_inventory.py:95`、`tests/test_skills_inventory.py:98`、`tests/test_skills_inventory.py:103` | 既有 `tests/fixtures/skills/` 用例期望完整夹具无 findings、缺片和超限夹具只报各自的原问题。这些旧夹具缺少 worker 配置和类型描述，会多出 `E_DOCTOR_MISSING`。 |

最小修法由督导单独授权，在仓库根补 `worker/requirements.md`、`worker/arch.md`、`worker/management.md`，并给旧 skills 夹具补齐四类配置及 PRD skill 类型描述，同时保留各自测试的原缺片、超限或命令漂移输入。补齐后由督导按原流程执行回归。上述冲突通过源码和文件清单定位，旧回归未运行。

STATUS: blocked
