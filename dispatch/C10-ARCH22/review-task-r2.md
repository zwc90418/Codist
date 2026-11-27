# C10-ARCH22 只读评审（r2，增量）

仓库根 `F:\codist`。r1 判 block 的两条 P1：

1. `arch/impacts/PRD-0001.rev34__ARCH-0001.rev22.json` 缺失 → 已补：`impact record` 用
   `--base arch/ARCH-0001.rev21.md --head arch/ARCH-0001.md` 生成并写入，affected 为
   `gates/review/spec-sources` + 三个新模块 + `M3/M6/M7`，`impact record` 退 0。
2. `docs/TODO.md` 与 `docs/HANDOFF-C10.md` 仍写“5 个 service 模块仍直接读盘/M4 收口前” →
   已改：TODO 的 C8 段与文末 C10 进度、HANDOFF §0/§2/§3 均已标 ①④⑤⑥ 已清、② 随 rev22、
   ③ 留 rev23；`docs/TODO.md` 的 `D-C8-NAIVE-CLOCK-STR` 与 ⑤ 条目已标已清。

**只读**，不要改文件。请复核：

- 上述两处矛盾是否真的消除（给 grep/行号）：`docs/TODO.md` 的“仍留的债”、C8 段、
  TODO:240/262；`docs/HANDOFF-C10.md` 的 §0/§2 表/§3。
- `arch/ARCH-0001.md` 是否仍是 r1 已核对的那份（机器块只改 revision/confirmation/+3 模块；
  §2.1 106 行与机器块一致；§4 已清零；§2 计数 106/8）。
- 新影响面记录 `arch/impacts/PRD-0001.rev34__ARCH-0001.rev22.json` 的 `affected` 是否与
  `--base/--head` diff 一致（三个新模块、无组件/层删除），level minor 是否合理。
- 还有没有其它相反的“事实源”（例如 ARCH rev21 历史段里的 67 行是历史记录，不算矛盾）。

只输出 P0/P1/P2 或 `REVIEW: pass`；最后一行必须是 `REVIEW: pass` 或 `REVIEW: block`。
