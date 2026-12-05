三处原 P1 已在施工契约中修正，删除 W-08 也成立。**仍有一项 P1：T02 迁出并清理 `output.json`，却没有迁移仍在读取它的消费者。** 正文机器块与 JSON 镜像一致，复算哈希与指定值相同。本次只读，未运行测试、未写账本。

**P0：无。**

**P1：T02 / W-05 的 spool 迁移会丢失合法通道输出。** `dispatch/DRW-0054/draft/DRAW-0054.md:17` 要求仓内只留两个日志，仓外 spool 在返回时清理。但 `src/codist/channel_adapter.py:439` 仍从 `stdout.log` 的同级目录读取 `custom-cli` 的 `output.json`；`src/codist/review_channel.py:708` 在适配器返回后才消费结果。若通道只向 `{output_file}` 写答案，W-05 的日志和清理断言可以全过，消费者却拿不到答案。`tests/test_channel_adapter.py:157` 和 `tests/test_channel_adapter.py:350` 也直接读取这个旧位置，不在 T02 写集内。**修法：**清理前有界读取输出，通过适配器结果交给消费者；给 W-05 增加“答案只写 `{output_file}`、stdout 不含答案、spool 已删、真实消费者仍读到原答案”的断言。将 `tests/test_channel_adapter.py` 纳入精确写集，迁移两处旧路径断言；`tests/test_m10_preflight.py` 继续只读。

**P2：无。** 原日志布局问题已修：相对 `request.log_dir` 固定为 `channel-<轮次标识>/stdout.log` 和 `channel-<轮次标识>/stderr.log`，与既有 glob 一致。上述 P1 是结果文件的消费问题，不是日志布局问题。

**P3：修订回执仍指向旧候选。** `dispatch/DRW-0054/report.md:8` 仍称有 W-08，`:12` 仍记旧哈希 `e325587f…`。**修法：**保留旧记录，追加绑定 `9a775775…` 的更正，写明现为七条边、扫描证据在 T02/C-06；不要把旧结构门结果算到新哈希上。

**原 P1 与接线复核**
- **重派可达性：通过。** 候选在取得本 tick 的 facts 后、`close`／非 dispatch 提前返回前识别目标；纯选择器归 `supervisor_judge`，`supervisor_wake` 只改分流和传参。T01/C-01 对 `next=done` 和已进下一里程碑分别要求：匹配时跨重复 tick 只启动精确目标一次；无匹配时不派后继普通任务。见 `dispatch/DRW-0054/draft/DRAW-0054.md:69`。
- **扫描时点与 W-08：通过。** T02/C-06 从 CLI 和常驻 tick 进入同一 `_prepare`，在预检通过后、选组和探针前，于同一枚举边界注入错误；两路分别断言原码、路径、零探针、零子进程、零新增 `dispatch.*`。`BLOCK_WORKER_DENYLIST` 在 `src/codist/codes.py:99` 的 `WORKER_CODES` 中，不在 `src/codist/code_registry.py:48` 的 wiring 拒绝码并集中。这是同一模块内的扫描，不是漏掉的跨模块边；C-06 已列入收口必需证据，不必恢复 W-08，也不应用外层 wake 码替代。
- **七条边的端点与码：通过。** W-01 是 tick 的无绑定包拒绝（`E_SUPERVISOR_WAKE_INVALID`）；W-02 是包装器拒绝提示词偏离；W-03 是 CLI `_prepare` 拒绝互斥参数；W-04 是预检拒绝，不冒充扫描拒绝。W-05 用非 fake 适配器和假 runner 到达真实 spool 创建点，反例在父路径校验处拒绝；W-06 从 EP-04 经真实包装器、注入的 `worker.prepare` 到既有 judge，由 judge 拒绝版本漂移；W-07 由分流前的纯选择器拒绝畸形清单。W-02 至 W-07 所绑均为 `E_FIELD_OUT_OF_RANGE`，来源与各自反例一致。W-05 缺的是清理后的消费断言，不是端点或码。

**暂不受理（阻塞项：T02/W-05 未保证仓外 spool 清理后，既有消费者仍能取得仅写入 `output.json` 的结果）**