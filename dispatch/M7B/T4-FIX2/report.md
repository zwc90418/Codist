# M7B T4-FIX2 回执

**STATUS: pass**

> **结论先行**：
> - `codex-r4.md` 全部 **10 项待修（F1、F2、Q1、F3、F4、F5、F6、F7、F8、Q3）已闭环**并逐条补齐可复现回归用例；**Q2** 按派工单第 2 节裁定为 `rejected-overengineering` 并获 `gpt-6.2-astra` 确认不计缺陷。
> - 有界静态自审 2 轮收敛至 **`P0=0 P1=0 P2=0 P3=0`（`CONCLUSION: pass`，无新增 advisory）**，已落盘至 `dispatch/M7B/T4-FIX2/review/codex-r2.md`。
> - 规模红线全部满足（`alignment.py` **333/340**、`impact_points.py` **400/400**、`arch_impact.py` **1565/1567**、`closure.py` **1439/1440**、`drawing_prd.py` **364/400**），`arch check` 退出 0。
> - 定向 8 组测试 **134/134 全绿**；全量 **3,446 项测试**仅 1 处允许的已知红（`test_m6_check_adds_no_prd_resigned_to_copy_ledger` 因 `arch/ARCH-0001.md` 中 `alignment.py` 仍 `planned`），无第二个失败。
> - 已单次提交全部写集改动至 **`9052ecb`**（`9052ecbac4275a49fee1ef9240cbaa873408cc74`），工作树仅剩他人既有未提交文件与未跟踪旧 `dispatch/**`。

---

## 一、11 项逐条闭环与回归证据

> 证据命令：`PYTHONPATH=src python -m unittest tests.test_alignment_flow tests.test_impact_cone tests.test_arch_impact_gate tests.test_arch_unblock tests.test_milestone_hold tests.test_drawing_amend tests.test_layers tests.test_code_capability_trace`（全部退出码 **`0`**，134/134 通过）。

| 编号 | 位置 | 修法摘要 | 回归用例名（`tests/test_alignment_flow.py`） | 退出码 |
|---|---|---|---|---:|
| **F1** | `alignment.py` L85-99 | `_task_retire_targets` 仅解析 `pmap` 已声明模块；表外模块名记 `unresolved`、不再合成 `src/codist/{m}.py` 且阻止单模块回退；旧文档显式具体文件单独入 `files` | `test_r4_f1_f2_q1_f5_retire_target_precision` | `0` |
| **F2** | `alignment.py` L100-101 | `_path_matches_target` 删除末段无 `.` 猜目录逻辑；非 `/` 结尾具体文件（如 `bin/worker`）只做精确匹配 `p == tp` | `test_r4_f1_f2_q1_f5_retire_target_precision` | `0` |
| **Q1** | `alignment.py` L100-101 | 显式目录前缀 `tp.endswith("/")` 改为 `p == tp[:-1] or p.startswith(tp)`，同时接受目录本身与边界内后代、拒绝同名前缀兄弟 | `test_r4_f1_f2_q1_f5_retire_target_precision` | `0` |
| **F3** | `alignment.py` L43-69、`impact_points.py` L349/356/385、`arch_impact.py` L20/1337 | `has_new_align_work` 核对普通任务收缩的 `drop_r`/`drop_a` 均由候选 `align` 承接，或由经账本哈希核验的 `prd_block` 证明条款已删、已从 `block` 移除且有合格 `align` 对旧目标声明退役谓词 | `test_r4_f3_non_align_shrink_requires_takeover_or_verified_retire` | `0` |
| **F4** | `alignment.py` L159-163 | `pending` 遍历 `revs_seq` 时先构本版完整 align 表 `cur_sub`，对比 `prev_sub` 更新 `changed_at`，再整体替换 `prev_sub = cur_sub`，剔除消失或非 align ID | `test_r4_f4_f7_f8_recreated_align_mixed_cone_and_bool_exit` | `0` |
| **F5** | `alignment.py` L85-107 | `_task_retire_targets` 与 `_retire_matches_target` 绑定旧侧具体 `symbol`/`literal`/`file` 目标三元组，同文件无关不存在名字不得清账 | `test_r4_f1_f2_q1_f5_retire_target_precision` | `0` |
| **F6** | `drawing_prd.py` L108-130 | `previous_prd_block` 先不过滤 pin 选最近前图，再仅对该图判 pin/回退/拒证；显式提供非字符串或空白 `hash`（含整数 `7`、`""`、`None`）一律返回 `None` | `test_r4_f6_prior_drawing_without_pin_does_not_skip_to_older_rev` | `0` |
| **F7** | `alignment.py` L187-191 | 统一按 `rem_m = (cone_m - al_m) | (cone_m & rm_m)` 释放模块（缺文档或无剩余图有剩余任务时 fail-closed），无归属模块不随最后一张图清零 | `test_r4_f4_f7_f8_recreated_align_mixed_cone_and_bool_exit` | `0` |
| **F8** | `closure.py` L915-922 | `_ac_passed` 用 `isinstance(x, int) and not isinstance(x, bool)` 校验 `actual_exit`/`expect_exit`，`command` 与 `cases` 均拒布尔值冒充 `0`/`1` | `test_r4_f4_f7_f8_recreated_align_mixed_cone_and_bool_exit` | `0` |
| **Q3** | `tests/test_alignment_flow.py` L1602-1608 | 使用同一带实质新增 `align`（`T03`）的候选，仅改 `revision` 成对断言当前头 `rev2` 拒、`rev3` 放行 | `test_r3_p1_and_p2_full_regression` | `0` |
| **Q2** | `arch_impact.py` L1296-1297,1337 | **`rejected-overengineering`（不采纳，见第二节）** | — | — |

---

## 二、`rejected-overengineering`（Q2 驳回记录）

- **条目**：`Q2`（`src/codist/arch_impact.py:1296-1297,1337` 锥内历史版本 O(E×R) 事件重扫与预加载）。
- **裁定依据**（派工单第 2 节）：
  1. 零实测耗时证据：当前账本约 300 条事件、锥内图版本个位数，单次判门为毫秒级；
  2. 风险大于收益：按「先建索引 + 按需加载」重写会改动 `arch_impact.py`（1565/1567 行）核心加载路径，且无真实反例；
  3. **Owner / 到期**：`supervisor`；M7B 收口后若出现可测延迟再评估。
- **复审确认**：`gpt-6.2-astra` 在 r1（“Q2 按 `rejected-overengineering` 不计缺陷”）与 r2（“其余 9 项沿用 r1 闭环结论，Q2 不计缺陷，无新增 advisory”）均明确接受本裁定。

---

## 三、有界自审逐轮记录（2/2 轮）

| 轮次 | 模型 | 任务文件（大小） | 评审文件 | 计数 | 结论 |
|---|---|---|---|---|---|
| r1 | `gpt-6.2-astra` | `dispatch/M7B/T4-FIX2/review-task-r1.md`（33.5 KB） | `dispatch/M7B/T4-FIX2/review/codex-r1.md` | `P0=0 P1=1 P2=0 P3=0` | `fail`（9 项闭环，仅 F6 显式非法 `hash` 如 `7` 未拒） |
| r2 | `gpt-6.2-astra` | `dispatch/M7B/T4-FIX2/review-task-r2.md`（8.5 KB） | `dispatch/M7B/T4-FIX2/review/codex-r2.md` | `P0=0 P1=0 P2=0 P3=0` | **`pass`**（F6 闭环，无回归，0 advisory） |

- **P2 advisory 清单**：无（0 条）。

---

## 四、门禁命令与结果

Python：`C:\Users\cui\AppData\Local\Programs\Python\Python312\python.exe`，`PYTHONPATH=src`：

| 命令 | 退出码 | 汇总输出与说明 |
|---|---:|---|
| `python -m codist.arch check arch/ARCH-0001.md` | `0` | 仅既有施工期告警 `W_ARCH_PLANNED_MATERIALIZED`（`alignment.py`）与既有 ratchet 审批告警；全部文件满足硬上限 |
| `python -m unittest tests.test_alignment_flow tests.test_impact_cone tests.test_arch_impact_gate tests.test_arch_unblock tests.test_milestone_hold tests.test_drawing_amend tests.test_layers tests.test_code_capability_trace` | `0` | `Ran 134 tests in 56.104s` / `OK` |
| `python -m unittest discover -s tests -t .` | `1` | **汇总行**：`Ran 3446 tests in 1159.944s` / `FAILED (failures=1, skipped=3)`；**唯一失败**：`tests/test_t12fix2_write_isolation.py:460::test_m6_check_adds_no_prd_resigned_to_copy_ledger`，唯一 gap 为 `E_ARCH_MODULE_UNMAPPED: src/codist/alignment.py 未映射为 existing`（禁区 `arch/ARCH-0001.md` 仍标 `planned` 所致），其余 **3,445 项全绿**、无第二个失败 |

---

## 五、规模对照（改前 / 改后 / 硬上限）

| 文件 | 改前行数 | 改后行数 | 硬上限 | 状态 |
|---|---:|---:|---:|---|
| `src/codist/alignment.py` | 339 | **333** | 340 | PASS（-6） |
| `src/codist/impact_points.py` | 400 | **400** | 400 | PASS（0） |
| `src/codist/arch_impact.py` | 1564 | **1565** | 1567 | PASS（+1） |
| `src/codist/closure.py` | 1438 | **1439** | 1440 | PASS（+1） |
| `src/codist/drawing_prd.py` | 357 | **364** | 400 | PASS（+7） |
| `src/codist/declarations.py` | 397 | **397** | 400 | PASS（未改动） |

---

## 六、提交信息与工作树核对

- **提交哈希**：`9052ecbac4275a49fee1ef9240cbaa873408cc74`（短哈希 `9052ecb`）
- **`git log -1 --stat`**：

```text
commit 9052ecbac4275a49fee1ef9240cbaa873408cc74
Author: Codex <codex@local>
Date:   Sun Nov 22 17:20:09 2026 +0800

    M7B T4：对齐/退役/收口门禁收口（astra r2 P0=0 P1=0；定向全绿）

 dispatch/M7B/T4-FIX2/prompt.md          |   84 ++
 dispatch/M7B/T4-FIX2/review-task-r1.md  |  335 ++++++
 dispatch/M7B/T4-FIX2/review-task-r2.md  |  126 +++
 dispatch/M7B/T4-FIX2/review/codex-r1.md |   12 +
 dispatch/M7B/T4-FIX2/review/codex-r2.md |    8 +
 docs/DRAWING-CODES.md                   |    4 +-
 src/codist/alignment.py                 |  333 ++++++
 src/codist/arch_impact.py               |  222 ++--
 src/codist/closure.py                   |  121 +-
 src/codist/declarations.py              |    6 +-
 src/codist/drawing.py                   |   22 +-
 src/codist/drawing_prd.py               |  103 +-
 src/codist/drawing_schema.py            |    4 +-
 src/codist/impact_points.py             |   69 +-
 tests/test_alignment_flow.py            | 1846 +++++++++++++++++++++++++++++++
 tests/test_impact_cone.py               |    9 +-
 16 files changed, 3160 insertions(+), 144 deletions(-)
```

- **`git status` 核对**：提交后已跟踪改动仅剩禁区/他人文件 `dispatch/M7B/OPS-LOG.md`、`docs/TODO.md`、`drawings/DRW-0016.md`，其余均为旧未跟踪 `dispatch/**` 与本回执 `dispatch/M7B/T4-FIX2/report.md`；零禁区改动进入提交。

---

## 七、未决项

1. **T6 转正依赖**：待 M7B T6 将 `arch/ARCH-0001.md` 中的 `src/codist/alignment.py` 从 `planned` 转正为 `existing` 后，`test_m6_check_adds_no_prd_resigned_to_copy_ledger` 即可自动恢复全绿（3,446/3,446）。
2. **`Q2`（`rejected-overengineering`）**：若 M7B 收口后账本规模增长出现可测判门延迟，再评估为 `_cone_drawing_docs` 建立单次事件索引（owner：`supervisor`）。
3. **既有 P3（`C1`）**：`src/codist/drawing.py:811` 为兼容旧事件契约将 `reason="align"` 折叠为 `"scope"`/`None`，后续扩展事件 schema 时可独立记录。
