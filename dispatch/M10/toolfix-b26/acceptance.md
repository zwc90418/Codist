# B26 督导受理

STATUS: accepted

- 独立评审：`astra-r3.md` = PASS，P0/P1/P2/P3 均无新增 finding；r1 的 3 条 P1 + 1 条 P2、r2 的 1 条 P2 全部关闭。
- 督导最终复跑：`run/35-supervisor-rerun-p2.out`，14 tests，OK。
- 真实 T02 baseline：`run/36-real-baseline-t02.out`，13,285 文件，3.266 秒，`.tmp` 条目 0。
- ARCH check：无 finding；仅有既知的 planned 模块与预算未校准警告。
- 源文件行数：400；`git diff --check` 通过。
- 产品化口径：Git 模式按目标项目 ignore 规则枚举 tracked + untracked；codist 元数据与当前任务 review-runs 在 Git pathspec 与运行时双重排除；非 Git 回退保持原行为；范围内 stderr、候选消失、候选超限继续 fail-closed。

本受理只覆盖 B26 扫描修复，不代表 DRW-0059/T02 已派工或受理。
