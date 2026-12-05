# M7B T4 独立只读复审 r2

仓库 `F:\codist`。只审工作树相对 `HEAD e672b80` 的 T4 改动，不要读整个设计文档、不要跑测试、不要改文件或写 Git。

改动文件（只看这些）：

- 新增 `src/codist/alignment.py`、`tests/test_alignment_flow.py`
- 修改 `src/codist/{impact_points,arch_impact,closure,drawing_prd,drawing,drawing_schema,declarations}.py`、`docs/DRAWING-CODES.md`

设计 T4 的硬要求（`docs/M7B-IMPACT-ALIGNMENT-DESIGN.md` §3 T4）：

1. `alignment.pending(cone, events)`：锥内一阶∪二阶的图纸/任务里未被已受理 `align` 覆盖的部分；纯 domain、零 I/O、全排序。
2. `impact_points` 在 `drawing_register` / `dispatch_request` 的 fail-closed：记录缺失/校验不过/`status != complete` 全冻结 `E_ALIGNMENT_REQUIRED`；`complete` 只冻结与 pending 有交集者；收敛动作（`impact_cone record`、`arch register`、`milestones confirm`、`drawing amend --reason align`、`kind:align` 派工/评审）永远放行。
3. 记录之后注册的图：锥内图新版本只许 `--reason align`；新 `drawing_id` 可认领被改 REQ 但依赖待对齐集合要被拒；既有图新版本不得借新版本豁免锥覆盖条款的新增/修改，锥外新 REQ 可放行。
4. `TASK_KINDS` 加 `align`；`declarations.retires` 非空对象数组，四谓词 `absent_symbol{path,symbol}` / `absent_literal{path,literal≥3}` / `absent_file{path}` / `additive_only`；注册时 `drawing_prd._unreachable_ac_findings` 对 align 认领 AC 豁免、伪造 `additive_only` 报 `E_ALIGN_RETIRE_REQUIRED`；收口时 `closure.py` 要求目标 AC 通过且全部 retires 成立。
5. `drawing.py` 的 `amend --reason` 接受 `align`；码表文档同步。

只采纳能在当前仓库对象上复现、与本任务直接因果的缺陷；不要建议新增抽象/缓存/索引/后台扫描；`declarations.py` 加 `retires` 键是设计原文，不属越界。

末尾输出两行：`P0=n P1=n P2=n P3=n` 与 `CONCLUSION: pass|fail`。
