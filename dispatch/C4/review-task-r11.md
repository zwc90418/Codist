# 评审 r11：14 条 REQ 的组件归属是否成立

你是独立评审（只读 / astra / high）。仓库根 `<repo>`，Python 用 `python`，`PYTHONPATH=src`。

## 背景

ARCH rev20 因「评审范围为空」无法注册：注册门的 scope = 本版组件 `req_refs` 并集 − 上一已注册版并集，
而 rev20 没动组件。同时 `arch check` 一直有 14 条 `W_ARCH_REQ_UNCOVERED`——这些 REQ 从 rev19 起
就没有组件认领。worker（C4-r15）把它们的归属按真实职责补进了 `components[].req_refs`，
使差集变成这 14 条 REQ，既消掉告警，也让评审有真实范围。

## 你要判的

1. **逐条归属**：对 REQ-03 / 04 / 07 / 09 / 10 / 28 / 39 / 40 / 42 / 43 / 44 / 46 / 68 / 70，
   判「这个组件是否真的拥有这条职责」：
   - 依据取自 `<repo>/prd/PRD-0001.md` 的 REQ 原文 + `arch/ARCH-0001.md` 里该组件自己的职责文字；
   - 结论三选一：**成立** / **更强候选**（给出另一个组件与理由）/ **不该由任何组件承载**（给理由）。
   - 不接受「名字像」这种依据；必须引用组件文字里的职责短语。
2. **没有夹带**：这次改动是否只加了这 14 条 `req_refs` 与顶部 prose 一句？用 `git diff arch/ARCH-0001.md`
   逐处核对——`components` 的其它字段、`layers`/`modules`/`gaps`/`migrations`/`target_state`/`drivers`/
   `current_state` 有没有被顺手改过。
3. **告警归零**：`arch check arch/ARCH-0001.md` 的 `W_ARCH_REQ_UNCOVERED` 是否从 14 变 0，
   其余告警仍是 5 条获批增长 + 1 条预算未校准；0 阻塞。
4. **没有放宽测试**：若 `tests/test_arch_register.py` 等夹具因告警条数变化被改，核对是否只改期望事实、
   没有放宽断言。
5. 结论：**能否以这份内容进入签字与注册**（前提：scope 非空、报告覆盖能对上）。

## 硬规矩

- 只读；可跑只读命令与单模块测试，不许全量套件、不许注册/rebuild、不许起 codex。

## 输出格式

```
## 总结
<P0/P1/P2 数；能不能签字：能/不能 + 一句话>

## 逐条归属
| REQ | 组件 | 依据（组件文字 + REQ 原文短语） | 判定 |

## 夹带检查
<逐字段>

## 告警与门禁
<计数>

## 没有放宽
<证据>
```
