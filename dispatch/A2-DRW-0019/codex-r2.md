VERDICT: pass
P0=0 P1=0 P2=0 P3=0

## Findings

none

## r1 三条复核

1. **P1 已修复。** 每轮通过调用前后报告集合差定位唯一新增文件，核对 type，并断言两份路径不同后比较三项摘要；原先按哈希排序误取同一报告的问题已消除。
2. **P2 已修复。** 与 `git show HEAD:drawings/DRW-0019.md` 的 rev4 对比，T02、T03 各 5 条 `must_not` 均逐字相同。新增约束已落入 `done_when.fail` 与 `expected`，未挤掉原约束。
3. **P2 已修复。** 逐行统计确为 **9 条 red exit 1 / 23 条 green exit 0 / 1 条 green exit 2**，共 33 条；唯一不一致为 T03 C-07。汇总明确 red 符合预期不代表能力已实现。rev5 重算哈希为 `9deb2cf71b5fceed452bc1ea7c5e9a0d28b15dcb32cca132517376aae1bccebf`，与 confirmation、干跑绑定一致。

附核：PRD rev33、ARCH rev19 的 pin 与重算及注册事实一致；confirmation 有效。F1–F5 的约束和证据映射未被本轮破坏；F3 wall 预算仍明确为待转绿合同。

本轮仅做静态只读核对，未运行测试套件，未修改文件或账本。