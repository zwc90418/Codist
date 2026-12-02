verdict: fail

P0=0 / P1=2 / P2=2 / P3=0

**P1**

- `src/codist/ledger_core.py:427`、`src/codist/ledger_core.py:435`：生产者拒绝非法 `milestone.closed` 时错误码不是合同要求的 `E_FIELD_OUT_OF_RANGE`。`milestone.closed` 未被纳入写入期字段错误映射，深校验失败后沿用 `E_SEGMENT_TAMPERED`。例如 `validator` 角色、合法 `object`，但 `evidence_digest="not-hex"`，`Ledger.append()` 会抛错误但码不符合 W-04。`tests/test_m10_hygiene.py:416` 只断言异常类型，没有断言错误码，因此现有 5/5 不能覆盖该缺陷。修复：将写入侧 `milestone.closed` 的字段/负载错误统一映射为 `E_FIELD_OUT_OF_RANGE`，并补充生产者错误码断言。

- `src/codist/ratchet_inputs.py:113`、`src/codist/plan_model.py:469`：PROGRESS 收口判定没有真正验证前序事件链。`plan_inputs.load_events()` 使用的 `events()` 只检查 JSON 对象和 `seq` 连续性，不检查封套哈希；`closed_milestones()` 在前一事件缺少 `hash` 时把 `expected_prev_hash` 设为 `None`，随后 `src/codist/plan_model.py:483` 允许任意 64 位 `prev_hash` 通过。反例：构造一个 `seq=1`、缺失 `hash` 的前序事件，再构造自洽哈希的 `seq=2 milestone.closed`；`plan --write` 仍可能显示“已收口”。修复：收口投影应消费 `verified_events()`/完整 `verify_chain()`，或至少要求前序事件存在合法 `hash` 且其封套哈希可复算；同时补充“前序事件缺 hash/哈希不匹配”的隔离夹具。

**P2**

- `tests/test_m10_hygiene.py:242`、`tests/test_m10_hygiene.py:616`：Q6 测试只验证 `q6_max_seq < reg_seq`，没有锁定合同中明确的 `11ced7f9` 最大账本序号 `1297` 与 `DRW-0048 rev1` 注册序号 `1308`。因此 `_verify_q6()` 对合成输入 `q6_max_seq=1296`、`reg_seq=1307` 仍会通过，无法证明具体序号事实。修复：增加 `self.assertEqual(q6_max_seq, 1297)`、`self.assertEqual(first_reg_event["seq"], 1308)`，同时保留现有严格小于断言。

- `docs/TODO.md:1144`：在当前评审日期 **2026-12-01**，文档却把 `dispatch/M10/status.md（2026-12-02T06:40）` 写成已完成的“实测”证据；该时间是未来日期。相邻 `docs/TODO.md:1145` 的 ARCH rev66 也依赖同一未来状态链。这与 T04 要求“如实记录、不伪造”冲突，并使 `docs/teaching/M10A.json` 对该 TODO 增量的教学引用不可审计。修复：改为截至 2026-12-01 已存在的证据，或保留为计划/待执行状态；未来状态产生后再补入教学增量。

**已核对无额外缺陷**

- `LICENSE` 为 MIT 文本，未发现仓内既有正式许可声明。
- `README.md` 的 Python ≥3.12、可编辑安装和 `doctor --preflight` 快速上手存在，原设计索引仍保留。
- `plan_model.py` 为 547 行、`plan_render.py` 为 356 行；未见新增墙钟调用或明显循环导入。
- 无事件、仅 `task.accepted`、以及手写 `status: "已收口"` 的主要反例均有覆盖；渲染器/CLI 侧错误码路径正确。
- 仓根卫生、C-40 的 81/51 精确基线、C-41 本轮新增分类以及教学材料的 `not_run` 冷启动记录总体符合合同。