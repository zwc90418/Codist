# C3E：修 `arch/REGISTRY.json` 陈旧投影（2 条 → 17 条）+ 防再犯测试

你是施工 worker，走 codex 通道。仓库根 `<repo>`（当前工作目录），Python 用 `python`（不是 `py`），
模块入口 `python -m codist.<模块>`，`PYTHONPATH=src`。stderr 噪音可忽略，判断以退出码与证据为准。

## 背景（已核实的事实）

- 账本有 **17 条** `arch.registered`（ARCH-0001 rev3 … rev19）。
- `arch/REGISTRY.json` 只有 **2 条**（rev3 legacy + rev4），最后一次更新在 M4.2 提交，之后从未重建。
- 这个陈旧投影一直没人发现，因为注册门与里程碑门都读账本，不读 registry。
- 它是**派生投影**：`python -m codist.arch rebuild --dry-run` 从「事件 + 快照」重算；
  不带 `--dry-run` 时默认根 `.`，会**替换** `arch/REGISTRY.json`（`src/codist/arch_snapshot.py:237`）。

DRW-0014 rev3 因此只主张「可重建」，不主张「现存索引一致」。本轮把这笔账清掉。

## 要做的事

1. **只读核对**：先跑 `python -m codist.arch rebuild --dry-run`，读输出，确认它报的「可重建条数」是 17、
   现有 2 条，以及它打算新增/删除什么。把输出留到 `dispatch/C3E/run/01-dry-run-before.out`。
2. **写回**：跑 `python -m codist.arch rebuild`（真实根），把输出留到 `dispatch/C3E/run/02-rebuild.out`。
   - **若它打算删除 `legacy` 条目（rev3/rev4）或任何现存条目**：停下来写 `dispatch/C3E/blocked.md`，
     不要执行写入，把「会删什么、为什么」写清楚。
3. **写后复核**：
   - `arch/REGISTRY.json` 应为 17 条，逐条 revision 3…19；
   - 再跑 `python -m codist.arch rebuild --dry-run`，应显示**无差异**（0 新增 0 删除）；输出留
     `dispatch/C3E/run/03-dry-run-after.out`；
   - `python -m codist.plan --check` 仍 exit 0；`python -m codist.ledger verify --full` 仍 exit 0。
4. **防再犯测试**：新增 `tests/test_arch_registry_complete.py`，只读、快：
   - 从真实根账本的事件 + 快照按生产函数派生投影（用 `codist.arch_snapshot` 里 `arch rebuild` 用的那个入口，
     不要自己再写一套推导），与 `arch/REGISTRY.json` 的 `archs` **逐条相等**：`arch_id`/`revision`/`arch_hash`/
     `seq`/`snapshot{path,sha256}`/`legacy` 全部比对；
   - 断言两边的条数相等（防「只多不少」地漏删）；
   - docstring 写清：**这个测试会在「注册了 ARCH 却没重建投影」时变红**，这是它的目的，不是偶发失败；
     修复方式是跑 `python -m codist.arch rebuild` 并提交 registry。
   - 不许把它写成「有差异就 skip」或「只比条数」。
5. `dispatch/C3E/receipt.md`：改前/改后条数、写回命令与退出码、新测试的输出、以及「为什么这个投影此前会陈旧」。
   `dispatch/C3E/report.md`：`STATUS: done` 或 `blocked` + 各命令退出码 + 文件清单。
6. `docs/TODO.md` 末尾追加一小节 `**C3E 闭环**`：一句话结论 + 重建命令 + 新测试路径。

## 硬规矩

- 只许写：`arch/REGISTRY.json`、`tests/test_arch_registry_complete.py`（及必要时 `tests/` 里该测试的辅助）、
  `dispatch/C3E/**`、`docs/TODO.md`。
- 不许写：`ledger/`、`prd/`、`arch/*.md`（快照正文）、`reviews/`、`drawings/`、`docs/PROGRESS.md`、其它 dispatch 目录。
- 不许 Git 写命令；不许跑全量套件（只跑本节列的目标模块）；不许自己起 codex 评审。
- 不许为了变绿而放宽断言、删判据、把未验写成已验。
- 目标测试：`python -m unittest tests.test_arch_registry_complete tests.test_arch_snapshot tests.test_arch_register tests.test_plan_segments`
