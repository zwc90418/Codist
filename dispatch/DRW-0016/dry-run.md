# DRW-0016 干跑记录（rev1，钉 PRD rev28 / ARCH rev13）

## 这份记录是什么

出图注册前的**静态干跑**：把图上声明的每条入口、每个步骤命令走一遍解析与可移植性判定，并列出「此刻执行会得到什么」。它不是施工验收——验收要等 T01…T06 落地后由收口按 case 逐条跑（REQ-116）。**不执行任何写操作**，也不跑那 41 条施工前刻意为红的验收方法。

## 干跑口径

1. **入口可解析**：图里 7 条入口命令全部写成点号模块形态 `{python} -m codist.<module>`，逐个跑 `--help`；解析不到即记录。
2. **命令可移植**：所有 `steps[].run` 与 `done_when.evidence[].run` 必须 `{python}` 开头、不含盘符/绝对路径/`~`；`portability check --all` 已覆盖仓库侧，图内命令由 `drawing check` 静态检查。
3. **AC 夹具落点存在**：AC-132…AC-140 的 41 条 case 指向 `tests/test_audit_fixes.py` 里的方法；干跑只确认「文件存在、方法名存在、当前抛 NotImplementedError」——即**该红的红**，不把它当通过。
4. **覆盖闭合**：REQ-108…REQ-116 各恰好一个任务；AC-132…AC-140 各恰好一条整条认领（T06 借用 REQ-110/AC-134 作复跑前提，不改变 T03 的认领关系）。

## 干跑结果

| 项 | 结果 | 说明 |
|---|---|---|
| 入口命令解析 | 通过 | `codist.closure` / `review_placeholder` / `ledger` / `prd` / `drawing` / `milestones` / `arch_impact` 均存在 |
| 命令可移植性 | 通过 | 无盘符、无绝对路径、无裸 `python` |
| 验收方法存在性 | 通过（刻意红） | 41 个方法都在，当前 `NotImplementedError`；T01…T06 逐组变绿 |
| REQ 覆盖 | 通过 | 9 条 REQ → 5 个承载任务，无孤儿 |
| AC 覆盖 | 通过 | AC-132…AC-140 → 5 个任务整条认领 |
| 依赖可达 | 通过 | 入口 T01，其余 `depends_on: ["T01"]` |
| 实际执行 | **未做** | 施工前不该跑绿；跑绿会是假的 |

## 已知的施工前缺口（带进施工轮）

- `W_ARTIFACT_UNUSED_EXEMPT` 未使用：本图不写 `produces`/`consumes`，代价是产物闭包证据弱于 DRW-0015；要恢复得给三个模块补 `produces` + `not_consumed`，代价是 3 条 warning + 3 条 `W_ORDER_DECLARED_ONLY`。
- T06 与 T03 在 `traces` 上共享 REQ-110/AC-134：这是校验器「零 REQ 任务」限制造成的，认领关系仍只有 T03，T06 只是复跑前提。
