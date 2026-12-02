# DRW-0049 / T01 第七轮回执

**修 1/3/4 已实现，前三组 129 项测试通过；第 4 组生产 ARCH 检查仍红，不能按“四组全绿”收口。**

## 修复对照

| 项 | 实现与实测 |
| --- | --- |
| 修 1（AC-210 c2/c3） | `Ledger.append` 在持锁、轮转和写事件之前，走与 `arch_ratchet` 相同的源码读取边和 `splitlines()`。缺文件或 `from` 不等于实测则拒写；不等时报告两个数。只有账本可写 `measured_from`；旧事件可核链读取，但缺实测凭据不能授额。回放保留 `min(from, measured)`。 |
| 修 3（反例 C） | 追加和回放用同一批准判据，要求分配信封恰为 `arch/ARCH-0001` 加正整数 `rev`。夹具中的 `ARCH-0002`、错 kind、缺 rev、布尔或零 rev 都不能消除 finding。 |
| 修 4（反例 D） | 追加和回放共用 `first_ratchet_allocation`：仅身份、实测、批准顶、授权意图和前序均成立的最低 `seq` 占用。夹具首笔 `400→900` 超特批硬顶 800，不占用；缺实测、错 ARCH、早于授权的记录也不占用。实测起点变为 500 后，真实追加 `500→900` 成功，长到 900 时回放绿。 |
| 修 2（移交 T02） | **反例 B（改配置追认）由 T02 的 `limit == 生效行限` 追加校验关闭。** 本轮不改 `agents_config.py`，不在 `ledger_store` 解析配置；回放保留 `min(payload.limit, 注入行限)`。 |

## 第二次回放

- **合法 `450→650`：绿。** 读取源码时，第二个账本实例不能取得追加锁，且原账本尚无分配记录。追加后核链确认 `measured_from=450`；在 450 行和增长到 650 行时均绿，增长没有追加事件。强塞目标 651 的记录后增长到 651，回放仍按批准起点算出 `allowed_to=650` 并报 `E_ARCH_RATCHET_GROWTH`。
- **反例 A：拒写，增长后仍红。** 历史锚 700，实测 450 时申请 `from=700, to=900, limit=400`，追加报 `from=700` 与 `measured_from=450` 不符，账本无新增事件。夹具强塞原 payload，再塞一笔带真实量测 450 的同型记录，随后仅增长源码到 900；第二次回放不选任何一笔，生产棘轮报 `E_ARCH_RATCHET_GROWTH`。

## 验证与阻塞

- `py -X utf8 -m unittest tests.test_m10_ratchet_engine`：30 项通过，退出 0。
- `py -X utf8 -m unittest tests.test_event_payload_shapes tests.test_arch_schema_versions tests.test_ledger_core_closure`：45 项通过，退出 0。
- `py -X utf8 -m unittest tests.test_m10_grant tests.test_arch_review tests.test_arch_v4_gates tests.test_arch_ratchet_anchor`：54 项通过，退出 0。
- `py -X utf8 -m codist.arch check arch/ARCH-0001.md --json`：退出 2。`ledger_core`（979→1039）、`ledger_shapes`（540→578）、`ledger_store`（499→520）各有一条 `E_ARCH_RATCHET_GROWTH`。

生产账本对应旧分配 `seq 1415/1416/1417`（授权 `seq 1403`）均无 `limit` 和 `measured_from`。回放不能以增长后行数补认旧批准。请操作员先为旧额度提供可复核的原批准依据并决定迁移方式，或按既有机制授权结算到新基线，再复跑第 4 组；本轮不回填、不加绕过。

## 行数与边界

`arch_headroom` 191/400、`ledger_core` 1039/1040（+10）、`ledger_shapes` 578/580、`ledger_store` 520/520、`arch_ratchet` 328/400。Python `splitlines()` 与 PowerShell 复算一致，无需追加额度。

验证会话内 `py` 指向已安装的 Python 3.12.9，`PYTHONPATH=src`。未写生产账本、未改 `arch/`，未动 `agents_config.py` 或 `tests/test_m10_grant.py`，未跑 `scripts/review.py`，未启用宿主 Goal，未暂存或提交。
