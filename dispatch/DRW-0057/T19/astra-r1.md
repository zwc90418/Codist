verdict: pass

1. **修复位置正确。** `tests/test_m10_hygiene.py:549` 要判定的是仓根确实存在 `run/`。原先 staged 树把“目录存在但内容不参与收口”和“目录不存在”变成了同一种形状。`src/codist/closure.py:1167` 修的是这项失真，没有放宽 C-16 的目录、仓根残留或 Git 忽略规则断言。

2. **只镜像目录，不复制历史，也不掩盖缺失。** `src/codist/ledger_store.py:73` 在遍历子目录前剪掉 `run/`，所以历史文件数量不影响复制结果。`src/codist/closure.py:1167` 仅在源路径为非 symlink、非 junction 的真实目录时执行 `mkdir`。源路径缺失、是链接或是普通文件时均不建目录。普通文件有一点区别：它可以按原逻辑被复制为**文件**，但不会变成目录，C-16 的 `is_dir()` 仍为假。

3. **真实 `run/` 不影响身份或漂移。** `src/codist/waiver_snapshot.py:13` 的排除规则同时用于首次复制、`check_id()` 和最终复扫；在 staged 的 `run/` 写文件不会单独触发漂移，也不改变 `input_snapshot`。默认不区分大小写的 Windows 目录中，单个 `RUN/` 同样被排除，单个 `RUN` 普通文件不会触发建目录。混合大小写语义及建目录失败的例外见 P2。正常退出或异常展开均在 `TemporaryDirectory` 作用域内，未发现新增的清理泄漏。

4. **测试走真实执行路径；行数符合合同。** `tests/test_closure_evidence_boundary.py:198` 把探针设为图纸步骤，`:209` 的 spy 调用原 `_collect_fixed`，没有替代证据执行；子进程入口是 `src/codist/closure.py:704`。正例检查真实空目录、历史文件未复制、临时写入未污染正本，以及前后快照、差异和摘要；反例删除源目录后重新调用 `_collect`。按 UTF-8 行数与 T18 回执交叉核对：实现 **1499 → 1500（+1，余量 0）**，测试 **187 → 227（+40）**。新增方法及分隔空行解释了全部 40 行。T19 编辑日志只指向这两个源码／测试文件，未见改动既有三例或禁区的证据；工作区没有独立的 T19 提交，不能把整份 Git diff 当作本轮写集证明。本次评审未运行测试。

**P0**：无。  
**P1**：无。  
**P2**：`src/codist/closure.py:1167`（非阻断）——新增的 `mkdir` 位于 `OSError` 转译之外。静态复现路径：Windows 源目录启用大小写敏感，同时含真实目录 `run/` 和普通文件 `RUN`，而 staged 所在临时目录不区分大小写。快照先复制文件 `RUN`，随后 `mkdir("run", exist_ok=True)` 遇到同名文件，抛出未分类的 `FileExistsError`，而非既有的 `E_HEAD_MISMATCH`。这会中止收口，不会误放行。建议将目录判定和创建纳入相邻的暂存错误处理，保留失败原因，不覆盖文件或吞掉碰撞。