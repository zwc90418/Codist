# C7-r2 验证收据

**STATUS** — P1/P2 修复已通过五组回归。指定组合验收有一条基线失败。

## 判定方法

`_pin_only_proof` 从已验证账本选择同一 ARCH 的上一已注册修订版，复用 scope 的注册投影与快照哈希复核。它要求 PRD pin 发生变化，并剔除两版机器块的 `revision`、`confirmation`、`prd` 后用 `canonical_bytes` 逐字节比较。缺少上一版、复核失败或设计内容有差异时，证明返回 `False`。

ARCH 注册与 `check --placeholder` 走同一处接线。`review_record_gate.gate` 将证明传给 `review_checks.gates`。四面为空的 scope 需要显式证明、非空 pins 和逐条复核通过。非空 scope 继续按本版与上一已注册版的 REQ 差集核对 coverage。

## 五组回归

所有注册用例均在临时根调用 `arch.main(["register", ...])`。拒绝用例同时检查账本未追加且无新快照。

| 组 | 注册退出码与核验 | unittest 退出码 |
|---|---|---|
| 纯重钉 | `0`，追加一条 `arch.registered` | `0` |
| 重钉同时删除独占 REQ 的组件并归并模块 | `2`，`E_FIELD_MISSING /artifact/scope` | `0` |
| 原 pin 下修改组件或仅升修订版 | 均为 `2`，`E_FIELD_MISSING /artifact/scope` | `0` |
| 旧 pin、空 pins、未知 kind、未注册 ID、错误 hash | 均为 `2`，分别断言对应的 `/input/pins` 诊断 | `0` |
| 非空 REQ 差集缺 coverage | `2`，`E_FIELD_MISSING /coverage/req_refs` | `0` |

坏 pin 的直接诊断依次为 `E_REVIEW_RECORD_STALE /input/pins/0`、`E_FIELD_MISSING /input/pins`、`E_TYPE_MISMATCH /input/pins/1`、`E_REVIEW_RECORD_STALE /input/pins/1`、`E_REVIEW_RECORD_STALE /input/pins/1`。

## 组合验证

`python -B -m unittest tests.test_review_record_gate tests.test_review_gate_roots tests.test_drawing_arch_pin tests.test_prd_register_review_gate`

`Ran 66 tests`，65 项通过，退出 `1`。唯一失败是 `test_drawing_arch_pin.IntegrationTest.test_registered_drawings_stay_clean` 的 `DRW-0008` 子例，实际为 `codist/drawing@7`，断言仍预期 `codist/drawing@5`。将本轮涉及的三个生产模块换成 `HEAD` 版本后单跑该用例，同一失败复现。

`arch check arch/ARCH-0001.md --root . --placeholder --json` 退出 `2`。ARCH rev21 及其评审 pin 仍指向 PRD rev33，当前最新已注册版本为 rev34，对应 `E_ARCH_PRD_NOT_LATEST` 和 `E_REVIEW_RECORD_STALE`。

## Git 证据

`git diff --check` 通过。以下 `git diff --stat` 限定相关的四个已跟踪文件，相对 `HEAD`，包含先前 C7 的工作区改动。

```text
 src/codist/arch_register.py      | 131 +++++++++++++++-----------------
 src/codist/review_checks.py      | 142 +++++++++++++++++------------------
 src/codist/review_record_gate.py |   3 +
 tests/test_review_record_gate.py | 158 ++++++++++++++++++++++++++++++++++++++-
 4 files changed, 290 insertions(+), 144 deletions(-)
```
