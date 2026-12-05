## 总结

**P0：0；P1：1；P2：0。不能签字注册。** r4 的两个原始反例都已修复：多余登记会被拒，未调用函数里的局部导入也不再污染模块。但仍有一条合同内 P1：**同一作用域里，后面的导入会遮住前面已经发生的时钟调用**。真实 `arch check` 入口对这个未登记调用返回 `0`，而不是 `E_ARCH_CLOCK_READ`。根因在 `src/codist/arch_clock.py:60`。

## 逐项复核

以下探针均走 `arch.main(["check", …])`，只在内存替换源码和清单的读取内容，不替换扫描器或判定逻辑。清单保留原有 11 条，故新增登记的下标从 `11` 起。入口见 `tests/test_arch_v4_gates.py:22`。

| 项 | 关掉了？ | 实测 | 残留 |
|---|---|---|---|
| 1. 双向计数 | 是 | `1/1`、`2/2` 均退 `0`；`1/2` 退 `2`，指向 `/clock-allowlist/12`；`0/2` 退 `2`，同时点名下标 `11`、`12`；`2/1` 退 `2`，指向 `src/codist/__init__.py:2`。 | 已识别的调用未见同址去重或登记预支。`src/codist/arch_clock.py:163`、`src/codist/arch_clock.py:174` |
| 2. 内层别名外溢 | 原反例已关 | 模块第 2 行调用 `date.today()`，未调用函数内导入 `timedelta as date`：退 `2`，唯一阻塞为 `E_ARCH_CLOCK_READ@src/codist/__init__.py:2`。与 `dispatch/C4/run/05-clock-scan.out:29` 一致。 | 同一作用域内的遮蔽见第 6 项。 |
| 3. r8 两处夹具 | 是 | 时钟夹具仅在改用注入日期后清空清单，过期拒绝和最终退出码 `0` 的断言保留。模块差异夹具仅删除 `review_placeholder`、调整 `core_rule` 归属，精确集合断言不变。`tests/test_arch_v4_gates.py:209`、`tests/test_arch_v4_gates.py:212`、`tests/test_arch_impact_diff.py:54`、`tests/test_arch_impact_diff.py:61` | 未见放宽断言或期望值；时钟夹具旧断言另见 `dispatch/C4/report-r8.md:9`。 |
| 4. 候选与清单 | 是 | 独立复算 **105746 字节**，SHA-256 `c876cae7802f7c3a534740deac390718c5f0b5d3c27b621e50d71e43a5a08a65`，`arch_hash` `52c2ad29ab4b266c33c8744d15c0d5a08657b8c298b4e6c5b741df3871584b57`。71 个闭包文件扫描无错；11 条登记与 11 次命中逐位置相符，无新增。 | 与 `dispatch/C4/run/03-arch-check-after.out:75`、`dispatch/C4/run/05-clock-scan.out:3` 一致。 |
| 5. 回归收据 | 自洽 | 独立运行原候选：普通检查退 `0`；`--placeholder` 退 `2`，唯一阻塞为 `E_PLACEHOLDER_MISSING`。02/05 的探针、10 的五项批准增长、11 的时钟拒绝码与 03 相符；04 记录 32 模块、315 项、`OK`、退 `0`。 | 315 项是既有收据，不是本轮重跑。两次单模块运行均因只读环境不能创建临时夹具而未全绿。证据：`dispatch/C4/run/02-gate-probes.out:68`、`dispatch/C4/run/03-arch-check-after.out:74`、`dispatch/C4/run/04-target-tests.out:2`、`dispatch/C4/run/10-ratchet-baseline.out:49`、`dispatch/C4/run/11-code-registry.out:2`。 |
| 6. 合同内残留 | **否，P1** | 模块和函数中，先调用、后重新导入同名别名，均错误返回 `0`；类体中，未执行分支内的导入也能遮住实际调用。 | 三个现象是同一个根因，只计一条 P1。`src/codist/arch_clock.py:26`、`src/codist/arch_clock.py:60` |

## 合同边界（动态导入）判定

**接受为已披露边界，不计 P1。** 本轮合同明确排除 `importlib.import_module` 和 `__import__`，r4 也已记录静态与动态导入的对照结果。准确地说，G-3 机器块登记的是 `CheckContext`／时钟注入迁移，owner 为 `supervisor`、到期 `M3`，**没有逐字列出动态导入**；该边界的直接依据是 `dispatch/C4/review-task-r5.md:17` 和 `dispatch/C4/review-r4.md:18`，不是 `arch/ARCH-0001.md:2414`。

## 新发现（合同内）

**P1：后面的绑定被用于判定前面的调用。** 最小反例是闭包内模块的三行静态源码，不涉及动态导入：

```python
from datetime import date
date.today()
from datetime import timedelta as date
```

第 2 行执行时，`date` 仍是 `datetime.date`。无登记时应退 `2` 并指向第 2 行；实测退 `0`、`findings=[]`。`_calls` 先收集整个作用域的导入，再用同一张最终别名表解析每个调用，因此第 3 行覆盖了第 2 行应使用的绑定。`src/codist/arch_clock.py:37`、`src/codist/arch_clock.py:60`、`src/codist/arch_clock.py:68`

## 最小修复面

只改别名解析和定向测试：按**调用点可达的绑定**判定，后续导入不得回溯覆盖先前调用，条件分支中的导入不得无条件覆盖另一条路径。将模块、函数的“先调用后重绑”及类体未执行分支加入真实入口回归，断言退 `2` 且指向源码行；保留现有五组计数用例。无需改候选、增加清单登记或扩展动态导入扫描。`src/codist/arch_clock.py:57`、`tests/test_arch_clock_closure.py:105`