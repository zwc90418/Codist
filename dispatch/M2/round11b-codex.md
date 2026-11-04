**结论：原 P1-②、原 P2 的直接缺陷已修复，但新增划分表读取器存在一个 P2 绕过。当前 P0＝0、P1＝1、P2＝1。** `DRW-0002` EP-11 继续计为 P1 残留；audit 为 0 不代表该人工判定已关闭。

| 上轮问题 | 判定 | 依据 |
|---|---|---|
| P1-②：`ref.reason` 未限制里程碑先后 | 已修；读取层另有新 P2 | [drawing_selfproof.py:938](/src/codist/drawing_selfproof.py:938)。实测 `None`/空 ranks 均拒绝；直接目标更晚、最终入口更晚分别拒绝 |
| P2：纯消费引用填写非法 `resolution_by` 免检 | 已修 | [drawing_selfproof.py:1191](/src/codist/drawing_selfproof.py:1191)。`42`、未知任务、重复任务及凑数任务均被拒绝 |

**新发现：P2——重复里程碑 ID 可使 audit 错放更晚入口。**

位置：[drawing.py:289](/src/codist/drawing.py:289)，尤其第 309 行。读取器未拒绝重复 ID，重复赋值 `ranks[mid] = len(ranks)` 会造成不同里程碑 rank 相等。

最小输入：

```json
{"milestones":[
  {"id":"M1","after":["M2"]},
  {"id":"M2","after":[]},
  {"id":"M2","after":[]}
]}
```

实际返回 `{"M2":1,"M1":1}`，虽然 `M1` 明确晚于 `M2`。通过内存 mock 替换划分表读取结果，未修改文件，实测：

- 无重复项：`DRW-0003`（M2 引用 M1）audit 报 `E_ENTRY_REF_NO_DEPENDENCY`。
- 加入重复 M2：同一图 audit 返回 `[]`。
- 既有严格读取器 `_load_plan` 会拒绝重复 ID，因此**尚未证明可绕过正式注册门禁**，本项计 P2。
- 同一读取器还会把 `after:42` 当成空依赖，存在相同的“非法输入被解释成有效顺序”问题。

建议复用统一的严格划分表校验；重复 ID、非法条目或非法 `after` 一律返回空表，再执行拓扑排序，并补读取器负例。

**其余复核与实跑结果：**

- `DRW-0002` rev23、`DRW-0003` rev15：audit 均为 **0**，两个 `check --stage list` 均通过。前者 EP-09/10 是 **M1→M1**，后者 EP-03 是 **M2→M1**，均符合范围。
- `DRW-0001`：audit **101**；文件与 `HEAD` **逐字节相同**。其余八张现存注册图 audit 全部为 **0**。
- `@4` 正常校验保留旧规则：不接受 `reason`，仍要求依赖边及解析归属。audit 按最新版本体检是既有行为。
- `E_ENTRY_RELABELED` 仍比较既有 `command_key` 的精确签名，没有扩展到“同模块不同子命令”。这里的签名包含既有归一化，并非原始字符串逐字节比较。
- `load_registered_entrypoints` 仍经过账本哈希真实性核验；内存反例确认，无事件或目标 md/产物均不可信时不收录。
- `tests.test_entry_relabel`：**19 条通过**，确有更晚里程碑、不可证、非法解析归属等负例。另筛选两个回归模块中不写盘的测试，**38 条通过**。
- 现有专项测试未覆盖读取器非法结构、实际传入 `ranks=None`、直接目标与最终入口不一致；后两项本次用内存探针补验通过，读取器缺口复现了上述 P2。

**没跑的检查：**完整的 `unittest tests.test_entrypoint_reference tests.test_drawing_audit`、全量测试及 `closure check`。前两个测试模块包含创建临时目录、写夹具的用例；其余检查涉及写盘，未在只读要求下执行。未修改文件、未写账本、未联网取凭据。