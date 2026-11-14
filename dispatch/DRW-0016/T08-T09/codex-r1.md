P0=0 P1=6 P2=3

本轮仅做只读审查与证据文件哈希核对，未运行测试套件、未修改文件。

## P0

- 0。

## P1

- [review_model.py:142](/F:/codist/src/codist/review_model.py:142) — **ARCH 注册表不可读时会误算 baseline。** `arch_snapshot.load_registry` 在读盘、解析失败时返回空投影（`arch_snapshot.py:241`），外层异常捕获无法拦住；即使账本已有注册事件，也会得到“没有上一版”。**判据：** REQ-128、问题 1 的 fail-closed 要求。**修法：** 从已验证账本恢复注册事实；无法确证时返回 `AxisError`，不能把读取失败当作零版本。

- [review_model.py:264](/F:/codist/src/codist/review_model.py:264) — **无归属事件被当成本图纸的进度。** 任意缺 `drawing_id` 的任务事件都会使被评图纸成为“已开工”；随后 `_completed` 在找不到所属里程碑时，还会接受任意 `milestone.closed`（289 行）。**判据：** REQ-128，stage 必须对应被评对象的账本事实。**修法：** 先解析任务与图纸、里程碑的关联；关联无法确定时拒绝，不能把缺关联解释成匹配全部。补跨图纸事件反例。

- [review_store.py:153](/F:/codist/src/codist/review_store.py:153) — **文件名符合快照格式就被视为“已注册”。** `read_registered` 只校验标识、拼路径、读取字节，不核对该版本是否存在注册记录；孤立的 `.rev999.json` 同样能返回成功。**判据：** 问题 3 要求绑定已注册产物。**修法：** 读取前核实 `(kind,id,rev)` 的注册事实及对应快照完整性；未登记、事实不可读或不一致均拒绝，不能只凭文件存在认定注册。

- [review_checks.py:131](/F:/codist/src/codist/review_checks.py:131) — **删除上游 pin 即可绕过上游 stale 检查。** 校验只遍历报告提供的 `pins`；设为 `[]` 合法，也不会从制品推导必需的 PRD/ARCH pin，因此上游变更后仍可能 `ok=True`。**判据：** REQ-129、T09 D-01 的上游绑定要求。**修法：** 从权威制品取得应绑定的 pin 集合，先核完整性，再逐项核版本与哈希；增加删除单条及清空 pins 的拒绝断言。

- [review_checks.py:184](/F:/codist/src/codist/review_checks.py:184) — **材料与 rubric 存在只信声明的入口。** 不像路径的材料标签直接跳过，例如 `{"channel": "0"*64}`；`rubric` 也仅在 schema 中检查非空，绑定阶段没有复核当前版本。因此这些输入变化不会使结论 stale。**判据：** REQ-129、T09 D-01 要求完整输入绑定及哈希变动失效。**修法：** 为材料标签提供可复核的字节来源或外部可信摘要，并核对预期 rubric 版本；无法解析或比较时拒绝。

- [review_schema.py:749](/F:/codist/src/codist/review_schema.py:749) — **`is_release_bearing` 可接受缺三轴、缺 brief 或超限的 `@2`。** 它只检查部分字段，不调用 `validate_report`；删除合法报告的 `mode/stage/brief` 后仍可能返回 `True`，与 `check_release_basis` 相矛盾。**判据：** REQ-128/130，缺轴、超限报告不得进入放行路径。**修法：** 让该布尔入口复用 `check_release_basis`，避免第二套放行条件；补两个入口结果一致的反例。

## P2

- [review_store.py:194](/F:/codist/src/codist/review_store.py:194) — **里程碑版本口径不一致。** `latest_revision` 只要计划文件存在就返回 `1`，而 `review_model.target_revision` 使用确认事件数量；两次确认后，模型给出的 rev2 pin 会被绑定检查误判 stale。**判据：** REQ-128/129 的注册版本推导与输入绑定。**修法：** 统一从 `milestones.confirmed.object.rev` 解析版本，并核对请求版本对应的制品；不以文件存在或事件数量代替版本事实。

- [review_schema.py:746](/F:/codist/src/codist/review_schema.py:746) — **序列化结果可超过 64 KB。** 校验允许 canonical 内容恰好 65536 字节，序列化随后追加换行，实际输出成为 65537 字节。**判据：** REQ-130“单份 ≤64 KB”。**修法：** 对最终输出字节统一检查长度，增加含换行的边界断言。

- [T08/receipt.md:57](/F:/codist/dispatch/DRW-0016/T08/receipt.md:57) — **“`test_review_channel` 28 条全绿”缺可复核证据。** 指定的三个证据目录及 gates.log 中没有对应命令、退出码和输出文件。**判据：** M1 的可复核收据要求。**修法：** 补入已有运行的完整证据及哈希；若没有，撤回该通过声明，标为尚未提供运行证据。

## 逐项结论

1. **三轴：不能完全通过。** `axes(root,type,artifact)` 不接收报告声明，正常路径会拒绝无上一版的 delta（`review_model.py:304、394`）；六档均有事件分支，但注册表错误降级、事件归属和里程碑版本存在上述问题。

2. **报告契约：部分通过。** 三个上限只在 `review_schema.py:293` 定义；新增测试确有超限拒绝、不截断及字节相等断言（`tests/test_m6_review.py:943、1003`）。`@1` 可解析，三个放行相关入口均拒绝它。仍需修复布尔放行入口及最终字节上限。

3. **输入绑定：不能完全通过。** 已比较的制品、pin、路径材料确实核 SHA-256；stale 恒为 `block`，`ok=False`。coverage 按外部 scope 逐项检查，缺 scope 会拒绝（`review_checks.py:210、245`）。但注册身份、pin 完整性、非路径材料与 rubric 未闭合。

4. **两条红探针：0。** 均先调用真实入口，捕获调用异常后仍执行无条件 `self.fail`；消息正文与图纸 expect 的 `AssertionError:` 后内容逐字一致（`axes/probe.py:44、63`；`bind_inputs/probe.py:58、68`）。

5. **既有测试及通道兼容：0。** Git diff 确认 `ReviewEntry` 四个 case 未改，`test_review_channel.py` 无改动，无删测试、放宽断言或新增 skip。第一段 JSON 围栏仍是 channel，兼容 `_report_channel` 的首段解析（`review.py:1000`、`tests/test_review_channel.py:91`）。

额外检查：

- 新拒绝码：**0**；新增子命令：**0**。
- 判定路径新增墙钟：**0**；`unspecified` 被当成放行时点：**0**。
- `run` 绕过 `validate_report`：**0**，写报告前在 `review.py:971` 调用。
- 空断言、临时夹具未清理：**0**。新增用例检查实际返回值、拒绝码、字节及 stale；临时目录注册 cleanup。
- 已列 8 份输出的 SHA-256、退出码与两份收据：**不一致 0**；“28 条全绿”缺证据另计上述 P2。

P0=0 P1=6 P2=3