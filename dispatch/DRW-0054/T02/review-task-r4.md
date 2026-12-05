# 独立复审（T02 第四轮，收敛确认）：DRW-0054 / T02 / revision 1

你是只读复审者。不要改任何文件、不要跑完整测试套件。只读源码、测试与回执。

## 背景

前三轮你依次判：r1 reject（2 P1 + 2 P2）→ r2 reject（1 P1 + 1 P2）→ r3 reject（**仅剩 1 条 P2**：前缀只查"属于允许集合"，把 probe 的 `prefix` 改成 `codist-dispatch-` 仍能建目录、调 runner）。r3 已判 **pass** 的项：启动早败日志、反证独立性、C-06 真 `def`、限界等价、1 MiB/备用答案/drain、容量。本轮只修那 1 条 P2（回执 `dispatch/DRW-0054/T02/report-r4.md`）。

## 本轮声称的修法

- `channel_adapter.py:49`：轮次创建时从固定前缀表**反查内部 `kind`**，通过只读属性暴露；`:288` 用 `kind` 取固定前缀，`:289` 要求对象当前 `prefix` **等于本轮原值**，`:294` 把无效 `kind` 的查表异常归为原拒绝码。
- 新增三个用例（`tests/test_channel_adapter.py:168/171/174`）：probe→dispatch 互换、dispatch→probe 互换、未知 `kind`；每例断言 `E_FIELD_OUT_OF_RANGE`、`mkdtemp` 零调用、runner 零调用、父目录为空。
- 反证：仅移除 `:289` 等值守卫时两个互换用例各自变红，实际 `(True,'succeeded','',1,1)`。

我的复核：`test_channel_adapter 19 项 OK`、`wiring 39 + preflight 28 = 67 项 OK`、`drawing check` pass、adapter 475/475（我这侧 474）。

## 你要判的三件事

1. **这条 P2 真关了吗**：还有没有别的"合法但非本轮原值"的输入能让创建发生？例如：改 `kind` 属性（若可写）、构造同形状对象绕过反查、子类覆盖只读属性、把 `prefix` 换成另一轮的 `kind` 对应值；`unknown kind` 的拒绝是否在创建前、且错误码与原码一致。删 `:289` 时两个互换用例是否**各自独立**变红。
2. **有没有把 r3 已 pass 的东西改坏**：正常 probe/dispatch 的固定前缀、父目录层级、`TemporaryDirectory` 只在仓外、失败路径 `xb` 补建日志、内存/文件限界等价、C-06 真 `def` 是否仍在。
3. **新伤与容量**：adapter 475/475（零余量）、adapter 测试 826、接缝测试 1259/1264。这一轮有没有为装下而删既有断言或降级错误码。

## 输出

结论先行：**accept / accept-with-notes / reject**；三件事逐条 `pass|fail` + 文件:行 + 反例；有 P0/P1/P2 就列，没有就写"P0/P1/P2 全清零"。不要修改任何文件。
