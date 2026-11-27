T03 复审阻塞。`activate` 的同键重放和按 revision 查询成立，但派工入口仍能用其他图纸的激活记录放行当前任务。

**P0**　未发现。

**P1**

- **派工目标与激活图号可以不一致。** `once` 按 `target` 判断目标图是否已收口，却按独立传入的 `drawing_id`、`drawing_revision` 判激活。目标为 `DRW-0022/T03` 时，填入已激活的 `DRW-0021@1` 即可通过激活门。AC-175/c1 要求核验实际施工图，拒绝后只留 `requested`，runner 调用次数为 0。[dispatch.py:499](F:/codist/src/codist/dispatch.py:499) · [dispatch.py:636](F:/codist/src/codist/dispatch.py:636)
- **未注册的 revision 可以提前激活。** `activate` 在锁内只查同键激活事件，查不到便追加。现有 CLI 收据甚至显示 `drawing.activated` 是空账本的第 1 条事件。REQ-150 和图纸 §5 要求先注册该 revision，再由督导激活。[activation.py:72](F:/codist/src/codist/activation.py:72) · [CLI-smoke.out:6](F:/codist/dispatch/DRW-0021/T03/run/CLI-smoke.out:6) · [DRW-0021.md:95](F:/codist/drawings/DRW-0021.md:95)
- **手工入口把调用者直接记为督导。** `main` 无条件传入固定的 supervisor actor。能调用该入口的 worker 也会被记成督导，因而不会触发 `capability.denied`。c4 只覆盖直接向 `activate` 传入 worker actor，未覆盖手工入口的发起者判定。[dispatch.py:46](F:/codist/src/codist/dispatch.py:46) · [dispatch.py:689](F:/codist/src/codist/dispatch.py:689) · [test_worker_contract.py:1200](F:/codist/tests/test_worker_contract.py:1200)
- **旧格式仍能启动新的施工派工。** 三轴和 `expected_stage` 均缺失时，`once` 跳过三轴检查，也跳过仅对 `artifact_kind == "code"` 生效的激活门。现有测试明确断言该路径会调用 runner 并写 `started`。REQ-150 的干跑豁免不能覆盖缺少分类的新施工请求。[dispatch.py:598](F:/codist/src/codist/dispatch.py:598) · [dispatch.py:637](F:/codist/src/codist/dispatch.py:637) · [test_worker_contract.py:2055](F:/codist/tests/test_worker_contract.py:2055)

**P2**

- **W-06 的错误码不符。** 图纸要求缺 `--revision` 时退出 2 并报告 `E_FIELD_MISSING`。当前 `argparse` 在进入激活逻辑前返回 `E_USAGE`。收据中的 CLI 负例检查的是时间缺少时区，没有覆盖 W-06。[DRW-0021.md:582](F:/codist/drawings/DRW-0021.md:582) · [dispatch.py:673](F:/codist/src/codist/dispatch.py:673) · [CLI-smoke.out:1](F:/codist/dispatch/DRW-0021/T03/run/CLI-smoke.out:1)
- **W-14 收据没有证明拒绝发生在激活读取处。** 探针先损坏账本，随后断言 `once` 返回 `E_LEDGER_SCHEMA` 且账本字节不变。`once` 在写 `requested` 前就查既有派工，因此该断言不能证明它调用过后面的 `require_active`。直接调用 `require_active` 的断言只覆盖函数本身。[probe.py:34](F:/codist/tests/activation/require_active/probe.py:34) · [probe.py:50](F:/codist/tests/activation/require_active/probe.py:50) · [dispatch.py:608](F:/codist/src/codist/dispatch.py:608)

其余重点经只读核对：事件已进闭集，能力表只允许 supervisor，payload 深校验覆盖额外键、图号和正整数 revision。经 `activate` 写入时，同键查找与追加共用账本锁，已有归档重放和不同 revision 独立的证据。干跑在 `require_active` 读取账本前返回。c5 证明固定 UUID 和相同前态下，手工入口与模拟 tick 的事件只差 `at`、`hash`，实际 tick 接线按图纸归 M8。本次未运行测试套件。[ledger_core.py:73](F:/codist/src/codist/ledger_core.py:73) · [ledger_core.py:121](F:/codist/src/codist/ledger_core.py:121) · [ledger_core.py:312](F:/codist/src/codist/ledger_core.py:312) · [activation.py:41](F:/codist/src/codist/activation.py:41) · [test_worker_contract.py:1165](F:/codist/tests/test_worker_contract.py:1165) · [test_worker_contract.py:1221](F:/codist/tests/test_worker_contract.py:1221)

REVIEW: block