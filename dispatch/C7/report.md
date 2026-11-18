# C7 验收收据

STATUS = PASS

空 scope 的注册门现在逐条核对报告中非空的 `input.pins`，要求版本及内容哈希和已验证账本里的最新注册事实一致。里程碑 pin 须有确认事件记录的 `plan_digest`。通过时，注册门的 `scope_note` 记录「pin-only 评审：覆盖对象是 pin 差集，不是 REQ 差集」。非空 scope 继续逐项核对 coverage。

## 函数定位

- `src/codist/review_checks.py:239` `_check_pins` 复用注册事实核验，并检查 pin-only 评审中的里程碑摘要。
- `src/codist/review_checks.py:1428` `gates` 接受经核验的 pin 覆盖并在注册门结论中注明。
- `src/codist/review_checks.py:1672` `_check_claimed_binding` 判定空 scope 是否获得有效 pin 覆盖。
- `tests/test_review_record_gate.py:646` `PinOnlyRegistrationTest` 覆盖真实 ARCH 注册入口，另在 `tests/test_review_record_gate.py:840` 覆盖里程碑摘要的有无。

## 五格验收

| 场景 | 注册入口结果 | 单测进程退出码 |
| --- | --- | ---: |
| 纯重钉，评审 pin 指向最新 PRD | CLI `0`，`ok: true`，临时账本新增一条 `arch.registered` | 0 |
| 评审 pin 指向旧 PRD | CLI `2`，`E_REVIEW_RECORD_STALE` | 0 |
| 评审 pins 为空 | CLI `2`，`/artifact/scope` 报 `E_FIELD_MISSING` | 0 |
| 有 REQ 差集，coverage 为空 | CLI `2`，`/coverage/req_refs` 报 `E_FIELD_MISSING` | 0 |
| 现有图纸 @2 评审及里程碑确认夹具 | 图纸门改动前后均返回 `[]`，里程碑确认 CLI `0` | 0 |

定向组合验证 `python -B -m unittest -q tests.test_review_record_gate tests.test_review_gate_roots tests.test_prd_register_review_gate` 共 43 项通过，退出 `0`。

## 变更范围

`git diff --stat -- src/codist/review_checks.py src/codist/arch_register.py tests/test_review_record_gate.py dispatch/C7` 的已跟踪差异如下。

```text
 src/codist/review_checks.py      |  78 ++++++++++++++++-------
 tests/test_review_record_gate.py | 132 ++++++++++++++++++++++++++++++++++++++-
 2 files changed, 184 insertions(+), 26 deletions(-)
```

本轮新增收据 `dispatch/C7/report.md`。四格 ARCH 注册均在临时根执行。实际工作区 `arch check` 的已知阻塞 `E_ARCH_PRD_NOT_LATEST` 归后续 ARCH rev21 重钉。
