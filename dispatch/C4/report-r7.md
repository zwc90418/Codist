# C4-r7 交接：ARCH-0001 rev20

STATUS: blocked

时钟门两条 P1 已修复，真实入口回归通过；定向套件 32 个模块、315 项，313 通过、2 失败，退出 `1`。

- 真实 `arch check` 退出 `0`（0 阻塞、20 告警）；`--placeholder` 退出 `2`，唯一阻塞 `E_PLACEHOLDER_MISSING`。各跑两次，输出逐字节一致。见 `run/03-arch-check-after.out:36`、`run/03-arch-check-after.out:74`。
- `arch_hash`：`52c2ad29ab4b266c33c8744d15c0d5a08657b8c298b4e6c5b741df3871584b57`。候选 `105746` 字节，SHA-256 `c876cae7802f7c3a534740deac390718c5f0b5d3c27b621e50d71e43a5a08a65`，均不变。
- 闭包 `71` 个模块，允许清单原有 `11` 条未改，rev20 全放行、rev21 全部过期。49 个旧双入口负例、推进门三拒两放和时钟探针全部通过；双入口负例不落事件或快照。见 `run/02-gate-probes.out:54`、`run/02-gate-probes.out:78`、`run/05-clock-scan.out:14`。

| 调用数 / 登记数 | 退出码及定位 |
|---|---|
| 1 / 1 | `0`，无阻塞 |
| 1 / 2 | `2`，`E_ARCH_CLOCK_READ` 指向 `/clock-allowlist/1` |
| 0 / 2 | `2`，`E_ARCH_CLOCK_READ` 分别指向 `/clock-allowlist/0`、`/clock-allowlist/1` |
| 2 / 2 | `0`，无阻塞 |

2 / 1 仍退 `2`，指向 `src/codist/drawing_task.py:61`，报同一行第 2 次调用未登记。`scope-local` 退 `2`，准确指向 `src/codist/__init__.py:2`；`scope-control` 加入对应登记后退 `0`。见 `run/05-clock-scan.out:23`。`tests.test_arch_clock_closure` 单独运行 6 项全过，退出 `0`。

## 定向验收阻塞

- `tests/test_arch_v4_gates.py:212`：改用 `context['today']` 后，旧夹具仍留有一条已无调用可消费的登记，原断言仍期望退出 `0`。独立临时根复核：原样退 `2`，且只报 `E_ARCH_CLOCK_READ@/clock-allowlist/0`；清空夹具登记后退 `0`。需授权在该测试中清理登记，保留原断言。
- `tests/test_arch_impact_diff.py:58`：基准夹具含额外 8 个模块，测试构造的 head 也把它们移除了，但仍断言只移除 `review_placeholder`。独立复现确认未调用时钟门。需授权将 head 夹具改为保留其余模块，再复跑。完整失败见 `run/04-target-tests.out:5`。

未签字、未注册真实候选、未 rebuild、未跑全量套件、未启动外部评审或提交 Git。没有为通过验收而删除断言或放宽时钟门。
