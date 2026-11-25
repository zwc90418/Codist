**结论：`fail`。** 队列文件的原子写入、常规顺序调度和缩写拒绝均有实现；阻断验收的是：未注册图仍有入队路径，阶段确认既可被绕过，也可能在合法委派下无法推进。本次仅静态审阅，未改文件、未写账本、未运行测试或门禁。

**P1（4 项）**
- **未注册图可以入队。** `src/codist/supervisor.py:108` 只用 `REGISTRY.json` 选图，未核对账本中的 `drawing.validated`。若注册中断，留下索引条目和匹配的图纸正文，却没有注册事件，`queue add` 会改写队列；直到激活时才被 `src/codist/activation.py:88` 拒绝。依据：T04 X-02「未注册图入队时被当场拒收（E_DEPENDS_CYCLE）」（`drawings/DRW-0025.md:1279`）。**建议：**入队写盘前核对已验证注册事件的 ID、revision、hash，并断言孤儿索引被拒后队列字节不变。
- **存在队列文件即可绕过阶段确认。** `src/codist/supervisor.py:333` 仅在 `queue.json` 不存在时调用 `design_confirmation`。尚无激活图时，若已注册图先被加入 pending，下一 tick 会在 `src/codist/supervisor_queue.py:300` 直接激活，即使没有该阶段委派；若先 add 再 drop 留下空队列，则走待命而非报告确认阻塞。依据：AC-199/c4「缺少该阶段委派时在确认门前停于 BLOCK_CONFIRM_REQUIRED」（`prd/PRD-0001.md:5678`）。**建议：**按账本所处阶段决定是否检查确认门，而非按队列文件是否存在决定。
- **同一对象的其他授权会被当成阶段代签。** `src/codist/supervisor_queue.py:149` 按对象和有效期匹配 `grant.recorded`，不区分授权用途。仓库已有实际反例：`src/codist/arch_ratchet.py:165` 对同一 ARCH revision 使用专门授权批准规模额度变更；该授权也会被 `signed_arch` 用来签整份架构。依据：AC-199/c4「有范围匹配的阶段代签委派」（`prd/PRD-0001.md:5678`）。**建议：**匹配阶段确认这一授权动作，并用“同对象、同版本、不同用途”的授权验证仍停在确认门。
- **合法图纸委派不能推进未注册的候选图。** `src/codist/supervisor.py:201` 已找到匹配委派，却要求 `facts["drawing"]` 预先存在，否则仍返回 `BLOCK_CONFIRM_REQUIRED`。`tests/test_supervisor_queue.py:240` 在这一阶段由夹具先写注册索引和 `drawing.validated`，因此目标 stage 的变化是真的，但注册这一步不是督导推进的。依据：AC-199/c4「有范围匹配的阶段代签委派时从已注册 PRD 自动推进至施工」（`prd/PRD-0001.md:5678`）。**建议：**让有效候选图通过正式校验注册入口后再激活；测试只提供候选正文、必要评审材料和委派，不预写注册事实。

**P2（2 项）**
- **收口包中的 `l4` 不是需求指定的 L4 投影。** 覆全与未覆全确实走不同分支，也确实写了唤醒包；但 `src/codist/supervisor.py:213` 调用的是 `build_tier(..., 2)`，再由 CLI 自组 `tier: 4` 字典。`tests/test_supervisor_queue.py:284` 只核对包内标签和部分字段，不能证明交付了同一份 L4。依据：REQ-173「交REQ-169产L4唤收口」（`prd/PRD-0001.md:2139`）。**建议：**让收口包消费 REQ-169 的 L4 生成入口；若该入口尚未交付，应明确记录依赖缺口，而非以包内标签代替。
- **repair 测试证明了切回主图，没有证明恢复原未完任务。** `tests/test_supervisor_queue.py:189` 断言主图 ID 后直接调用 `self.close(FIRST)`；该夹具在 `tests/test_supervisor_queue.py:68` 自行追加完成、验收和关图事件。即使恢复后没有选中原 `T01`，这些断言也不能发现。依据：T04 step 4「自动弹回主图继续未完任务」（`drawings/DRW-0025.md:1225`）。**建议：**在夹具追加任何完成事件前，从正式任务投影断言当前任务仍是原主图的 `T01`，再让假 worker 继续它。

**P3（1 项）**
- **队列时间戳未按声明的时区落盘。** 时钟已注入，但 `src/codist/supervisor.py:94` 注入 UTC，`src/codist/supervisor_queue.py:227` 和 `src/codist/supervisor_queue.py:248` 直接取 `isoformat()`，因此生产写出的两个时间字段是 `+00:00`。依据：T04 `declarations.time`「`"tz": "Asia/Shanghai"`」（`drawings/DRW-0025.md:1386`）。**建议：**保留注入时刻，在序列化边界统一转为声明时区，并同时断言 `updated_at` 与 `enqueued_at`。

**其余核对**
- **P0：无。** `queue.json` 使用 `codist/supervisor-queue@1`、同目录临时文件和 `os.replace`；普通 add/drop 不写队列账本事件。倒置或成环在写盘前报 `E_DEPENDS_CYCLE`；重复和截断分别以 `conflict`、`input_error` 报 `E_SUPERVISOR_QUEUE_INVALID`。
- `queue add|drop|list` 各级解析器均禁用缩写，解析错误映射到 `E_FIELD_OUT_OF_RANGE`。序列化使用稳定键序。`supervisor_queue.py` 为 305 行，`supervisor.py` 为 400 行，所审类均未超过 24 个成员。
- 错误码实现与文档 §9.9 一致；`M9_SUPERVISOR_CODES` 保持 5 个，`M9_PRE_DOCUMENTED_CODES` 只从 `OTHER_CODES` 存量比较中扣除，未放宽全仓新增码断言。

**Advisory（不计入 verdict）**
- `"scope": "advisory"`：位置参数若不是图号格式，add 会按“未注册”拒绝，drop 会按“非 pending”拒绝，而不是统一报 `E_FIELD_OUT_OF_RANGE`。指定权威条款没有明确格式错误与业务拒绝的优先级，故不判违约。建议补一对 CLI 契约用例固定口径。

```json
{"verdict":"fail","p0":0,"p1":4,"p2":2,"p3":1}
```