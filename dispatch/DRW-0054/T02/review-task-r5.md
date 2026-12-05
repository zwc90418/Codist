# 独立复审（T02 第五轮，收口确认）：DRW-0054 / T02 / revision 1

你是只读复审者。不要改任何文件、不要跑完整测试套件。只读源码、测试与回执。

## 背景

四轮评审的收敛轨迹：r1 reject(2P1+2P2) → r2 reject(1P1+1P2) → r3 reject(1P2) → r4 reject(1P2，同一条加强版)。r4 的收口条件写得明确：**"用不受传入对象字段或子类属性控制的创建时记录核对轮次"**。r5 照做（`dispatch/DRW-0054/T02/report-r5.md`）。

我另起过独立调查（`dispatch/M10/investigation-t02-prefix.md`），结论是：这条判据**不在 AC-218 原文**里，是评审提出、被我写进 r3/r4 合同的；但我不撤回，改为用严格实现满足它。所以本轮只判"严格实现是否真的成立"，不再讨论该不该有这条判据。

## r5 声称的实现

- `channel_adapter.py:29` 定义模块级活动表；`:59` 在 `yield` 前以 `id(scope)` 保存**原对象强引用**与创建时 `(kind, 固定前缀)`；`:61` 在 `finally` 按键撤销。
- `:265` 在项目路径解析前查表：要求记录存在、`is` 同一对象、当前两字段与快照一致；`:289` **只用快照里的前缀**创建 spool。普通请求仍 `codist-spool-`。
- 新用例 `tests/test_channel_adapter.py:174`：真实 probe 对象把 `kind`+`prefix` 一起改成合法 dispatch 配对 → `(False,'rejected','E_FIELD_OUT_OF_RANGE',0,0)`；仅把比较换回"两个当前字段"时该例单独变红。

## 你要判的四件事

1. **严格实现是否成立**：`id()` 键 + 强引用 + `finally` 撤销，能否被下列任一方式绕过——`id` 复用、生成器提前关闭、异常路径、多线程（`worker.py` 把执行提交到线程池，创建与消费可能不同线程）、子类覆盖、同一对象被复用两次（轮次结束后再传入）。活动表会不会泄漏或在并发下串台（两个轮次同时活跃时 `id` 不同，但表是全局的，请确认查询不会串）。
2. **旁路**：不经 `execute` 的路径（例如 `_invoke_transport`、`channel_probe`、`review_once` 里的其它分支）是否也能创建 spool？若某条路径复用了 `:289` 的前缀来源却没有查表，请指出。
3. **有没有把前几轮 pass 的东西改坏**：仓内父路径拒绝与零创建（`tests/test_m10_dispatch_wiring.py:1239`）、两个固定前缀与父层级（`tests/test_m10_preflight.py:507/540`）、`xb` 补建日志、内存/文件限界等价、三个 TEMP 指向实际 spool、C-06 真 `def`。
4. **容量与断言**：adapter **475/475**、adapter 测试 829、接缝测试 1259/1264。有没有为装下删既有断言或降级错误码。

## 已知既有失败（不要算成本轮缺陷）

`test_offline_adapter_contract_custom_cli_and_process_tree`（Windows 进程树超时）在 r1/r2/r4/r5 偶发得到 `process_launch_failed`，隔离复跑即绿；它不随本次改动出现或消失。若你认为它与 T02 改动有关，请给因果证据。

## 输出

结论先行：**accept / accept-with-notes / reject**；四件事逐条 `pass|fail` + 文件:行 + 反例；列 P0/P1/P2，没有就写"P0/P1/P2 全清零"。不要修改任何文件。
