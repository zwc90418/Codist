# 任务：ARCH-0001 rev31 的 **三栏结构化作答**（第 7 轮；只读）

你已经审过 rev31 五轮，r6 判 `pass`（0 findings）。但 `arch register` 现在要求 **AC-184 的三栏结构化 lens 作答**
（`E_RUBRIC_ARCH_LENS`），你的 r6 输出没有这部分。这一轮**只补三栏**，不要重审内容。

## 你要产出的 `rubric.lenses`（严格按这个形状）

```json
"rubric": {
  "schema": "codist/review-rubric@1",
  "lenses": {
    "arch": {
      "guards": {
        "entry_smoke":    {"real_entry_e2e": <bool>, "offline_external_isolation": <bool>,
                           "evidence": [{"module": "<模块 id 或路径>", "observation": "<你实际读到的观察>"}]},
        "startup_config": {"centralized": <bool>, "startup_validated": <bool>, "evidence": [...]},
        "narrow_design":  {"narrow_flat": <bool>, "responsibility_sliced": <bool>, "io_separated": <bool>,
                           "speculative_framework": <bool>, "evidence": [...]},
        "simple_stack":   {"overlapping_libraries": <bool>, "unneeded_reimplementation": <bool>,
                           "unneeded_distributed_components": <bool>, "evidence": [...]},
        "shared_writes":  {"concurrent_shared_writes": <bool>, "protected": <bool>, "evidence": [...]}
      }
    },
    "biz":   {"conclusion": "support|concern|block", "evidence": [{"observation": "<观察>"}]},
    "break": {"conclusion": "support|concern|block", "evidence": [{"observation": "<观察>"}]}
  }
}
```

口径（这是 `src/codist/arch_rubric.py` 的实际判据，别自创）：

- `arch.guards` 五项**必须全给**，每项的布尔字段**必须是 JSON 真布尔**（不是字符串），
  每项 `evidence` 至少一条，且每条要有 `observation`（非空字符串）；写 `module` 或 `design_point` 之一更好。
- `narrow_design` 的 `speculative_framework` 是**反向**字段：本次只是重冻基线、没造框架 → `false`。
- `simple_stack` 三个字段是"**是否存在**重叠库/重复造轮/无必要分布式组件"，不存在 → `false`。
- 任何一项你判成"有问题"的，必须在 `findings` 里有**同一 observation** 的 P1/P0 finding，否则门禁照样拒。
- `biz`/`break` 各给 `conclusion` 与至少一条 `evidence`（`observation` 非空）。

## 你自己先核，再作答

- 本次变更只动：`revision`、`title`、`confirmation`、3 个模块 status、`target_state` 第 4 行 statement、
  棘轮的 `lines`/`approval`/`due`、`gaps` 五处。
- 请特别核 `entry_smoke`（本仓有没有真实入口到本地存储的自动冒烟）、`startup_config`
  （可变参数是否收敛到类型化配置且启动校验）、`shared_writes`（有没有并发共享写、有无保护）。
- 这几项若你没有把握，就写到 evidence 里说明"读了哪些文件、看到什么"，不要为了过门禁乱填 true。

## 硬约束

- **只读**：不许改文件、不许跑测试套件。允许 `PYTHONPATH=src python -m codist.arch check arch/ARCH-0001.md`。
- 输出**只有** JSON（保持你前几轮的顶层字段，把 `rubric` 加上）：

```json
{"conclusion": "pass", "brief": "80 字以内", "coverage_req_refs": ["REQ-94", "..."],
 "findings": [],
 "rubric": {"schema": "codist/review-rubric@1", "lenses": {"arch": {...}, "biz": {...}, "break": {...}}}}
```
