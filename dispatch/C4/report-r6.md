# C4-r6 交接：ARCH-0001 rev20

STATUS: done

- 时钟闭包扫描 71 个模块（含根包初始化），11 条现有允许清单条目不变。根初始化未登记退 2、登记后退 0；`drawing_task.py:61` 单次退 0，同一行第二次退 2，报 `E_ARCH_CLOCK_READ`。详见 `dispatch/C4/run/05-clock-scan.out:21`。
- 真实 `arch check` 退 0（0 阻塞、20 告警）；`--placeholder` 退 2，唯一阻塞 `E_PLACEHOLDER_MISSING`。两种调用各跑两次，输出逐字节一致。见 `dispatch/C4/run/03-arch-check-after.out:36`。
- 49 个既有 ARCH 双入口负例、推进门和本轮时钟探针全部复跑通过；25 个定向模块、231 项通过，探针脚本与定向套件均退 0。见 `dispatch/C4/run/02-gate-probes.out:54`、`dispatch/C4/run/04-target-tests.out:4`。
- 本轮复算 `arch_hash`（未变）：`52c2ad29ab4b266c33c8744d15c0d5a08657b8c298b4e6c5b741df3871584b57`。
- 候选大小：105746 bytes；SHA-256：`c876cae7802f7c3a534740deac390718c5f0b5d3c27b621e50d71e43a5a08a65`，与 r5 一致。
- `review-task-r3` 的 gaps 20 是督导笔误，实际 21，机器块未改。

未签字、未注册真实候选、未 rebuild、未跑全量套件，未启动外部评审。复跑入口：`dispatch/C4/run/probe_r6.py`。
