# C4-r9 定向验收

STATUS: done

- 真仓 `arch check arch/ARCH-0001.md` 退 `0`，0 阻塞，20 告警（14 未承载需求、5 项批准增长、1 项预算未校准）；`--placeholder` 退 `2`，仅 `E_PLACEHOLDER_MISSING`。两种调用各复跑两次，输出字节一致。见 `run/03-arch-check-after.out:36`。
- 候选 `arch_hash`：`52c2ad29ab4b266c33c8744d15c0d5a08657b8c298b4e6c5b741df3871584b57`；`105746` 字节；SHA-256：`c876cae7802f7c3a534740deac390718c5f0b5d3c27b621e50d71e43a5a08a65`，与修改前一致。允许清单 SHA-256 仍为 `112af6e5c4bb95c03419d8e8125062d85eab2a6fcb5e69d8675e82af2e1e3fd3`。
- 静态闭包 `71` 个模块，包含根包初始化文件；rev20 的 `11` 次命中与 `11` 条登记按 `(path, line)` 逐次相等，rev21 为 `11` 条过期。见 `run/05-clock-scan.out:1`。
- `run/02-gate-probes.out`、`run/03-arch-check-after.out`、`run/04-target-tests.out`、`run/05-clock-scan.out` 均已复跑。r8 同一组 32 模块，319 项 `OK`，退 `0`，见 `run/04-target-tests.out:2`。

四类负例均走真实 `arch check`，均退 `2`，且各只报一条 `E_ARCH_CLOCK_READ`（`run/05-clock-scan.out:31`）：

| 负例 | `src/codist/__init__.py` 中的调用行 | 实际原因 |
|---|---:|---|
| 模块先调用后重绑 | 2 | `datetime.date.today` 未列入允许清单 |
| 函数先调用后重绑 | 3 | `datetime.date.today` 未列入允许清单 |
| 类体的条件导入 | 5 | `day` 绑定到多个目标 |
| 两分支绑定不同目标 | 5 | `date` 绑定到多个目标 |

歧义阻塞适用于含已知时钟候选的绑定；该名字的每次歧义调用都拒绝，不能按行登记放行。全部候选均非时钟的别名不阻塞；类体的绑定不传入方法。动态导入仍在既定边界外。未改候选和清单，未在真仓注册、签字或重建，未跑全量套件或调用 Codex 评审。
