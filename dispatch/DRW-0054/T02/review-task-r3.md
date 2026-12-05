# 独立复审（T02 第三轮）：DRW-0054 / T02 / revision 1

你是只读复审者。不要改任何文件、不要跑完整测试套件（会挂死）。只读源码、测试与回执，给结论。

## 背景

你上一轮（`dispatch/DRW-0054/T02/astra-r2.md`）判 **reject**，剩 1 P1 + 1 P2；另有一条我复核发现的**图纸级不匹配**（C-06 的 `def` 名与图纸写法不一致，`drawing check` 报 AST 找不到方法）。本轮 r3 三条都修，回执 `dispatch/DRW-0054/T02/report-r3.md`。上一轮已 pass 的**启动早败日志**与**反证独立性**要保持 pass。

## 本轮声称的修法

1. **P1 固定前缀**：`channel_adapter.py:28` 两个固定前缀常量，`:56`/`:291` 在创建前把输入解析成**常量成员**，创建只用解析后的固定值；保留轮次环境调用接缝与原目录层级。新用例 `tests/test_channel_adapter.py:155`：从真实 `round_temp_env` 取两种轮次对象，执行前把 `prefix` 改成仓内绝对路径 → 断言 `E_FIELD_OUT_OF_RANGE`、`mkdtemp` 与 runner 零调用。
2. **P2 限界统一**：`:384` 打开文件前拒负限、`:414` 候选读取前拒负限；`:417`/`:464` 在空白判定前识别超限哨兵，不因哨兵全空白就回退 stdout；内存与文件都最多交付 `max_bytes + 1` 字节并保留 `output_file` 来源。用例 `tests/test_channel_adapter.py:184` 覆盖 0/32/恰好上限/-1/-2/空白哨兵前缀后有正文/正常回退；`:207` 断言负限不开文件。
3. **C-06 名称**：`tests/test_m10_dispatch_wiring.py:1191` 的真 `def` 改成 `test_dispatch_scan_denies_unreadable_non_runtime`，删除赋值别名，保留全部拒绝与对照断言。

我的复核：`wiring 39 + preflight 28 + channel_adapter 16 = 83 项 exit 0`；`codist.drawing check drawings/DRW-0054.md` → `pass`；adapter 473、worker 464、接缝测试 1259、adapter 测试 792。

## 你要判的五件事

1. **P1 真关了吗**：调用方还能不能通过任何入口（改 `scope.prefix`、传自定义对象、子类化、`round_temp_env` 返回值以外的东西）把 `TemporaryDirectory` 的实际创建位置挪进仓内？`:291` 的解析是否在**创建之前**、且**只用常量**？篡改后是否真的零创建、零 runner、原码 `E_FIELD_OUT_OF_RANGE`？正常 probe/dispatch 的**命名前缀与父目录层级**是否真的没变（`tests/test_m10_preflight.py:507`、`:540` 依赖）？
2. **P2 真等价了吗**：用 `max_bytes` = `0` / `32` / `-1` / `-2` / 恰好上限 / 哨兵前 max_bytes+1 字节全空白但后面有正文，逐个比对**内存来源与文件来源的 (source, bytes)** 是否一致；负限是否都在**打开文件之前**被拒；超限是否永远不回退 stdout；未超限的空白输出是否仍按原语义回退。
3. **C-06 修对了吗**：`def` 名与图纸一致、别名确实删除、原断言一条不少；`drawing check` 是否真 exit 0（我这侧已复跑）。
4. **有没有回归**：r2 已 pass 的启动早败日志（`xb` 补建、不覆盖、不吞原码）与两入口独立反证，在 r3 改写后是否仍然成立？r3 动过 `:384`/`:414`/`:417`/`:464`，会不会把 1 MiB 超限语义、备用候选、运行中 drain 带跑？
5. **容量与新伤**：adapter 473/475、接缝测试 1259/1264。有没有为了省行而合并出可被误用的接口、有没有删既有断言、错误码有没有降级。

## 出界

`supervisor_*`、`plan_model`、`ledger_*`、`submit`、`doctor`、`review_channel`、`process_tree`、`tests/test_m10_preflight.py` 不在 T02 写集；`arch check` 的两条已知棘轮红由督导结算。

## 输出

结论先行：**accept / accept-with-notes / reject**；按 1–5 逐条 `pass|fail` + 文件:行 + 反例；最后列 P0/P1/P2。不要修改任何文件。
