# 第 9 轮 blocked（`fix-round-2026-11-04b`）：只剩 operator 能定的三件事

> **结论先行**：P0–P2 已落地并提交，P3 完成 3/5 张图；**M2 重收口本轮没做**，因为它同时卡在
> 两个 operator 决定上（下面 B-1/B-2）。本轮没有越界：`DRW-0003`、`DRW-0002` 一张都没动，
> 账本只写了授权内的 override/validated 与 P1 必需的 `prd.registered`。

## B-1：`DRW-0002` 的 scope/T11 处理是否在“完整升版”授权内

**缺什么授权**：`DRW-0002` 是 M1 图（`milestone=M1`），新 revision 的 `scope ⊆ M1`（`E_TRACE_OUT_OF_SCOPE`）；
而它现在 `scope.req_refs` 含 **REQ-73**（M2）、`T11.traces` 含 **REQ-73/AC-92**。要升 `@5`，必须把这两条移出
（`T11` 会失去全部 traces/AC，触发 `E_TRACE_EMPTY`/`E_TRACE_AC_UNCOVERED`），即**缩范围**。
第 8 轮 B-2 的选项①原文是“完整升版（同时处理 scope、AC 覆盖、T11 真实职责与 `@4`）”，本轮 operator 写的是
“`DRW-0002`（完整 `@5` 升版，含 handover `capability_ref` 修正）”。按红线“从 traces 删 AC 是缩范围，要 operator
同意”，本轮**没有**把它解释成已授权。

**改哪些文件**：`drawings/DRW-0002.md`（rev21→rev22：`@2→@5`、scope 去掉 REQ-73、T11 traces 去掉
REQ-73/AC-92、全任务钉 PRD rev17、handover `prd_checks` 的 `capability_ref` 改 REQ-70、126 条 audit 全消）、
`dispatch/DRW-0002/dry-run.md`、`reviews/DRW-0002.rev22.md`、`drawings/DRW-0002.rev22.json`、`REGISTRY.json`、
一条 `operator.override` + 一条 `drawing.validated`。

**验收判据**：`drawing audit DRW-0002` = 0；`check --stage list` = `[]`；`full --require-checks` = `[]` 且幂等；
`prd_revision scan` 不报 `E_TRACE_OUT_OF_SCOPE`；REQ-73/AC-92 的职责在 M2 侧有明确落点（写进评审记录）。

**请选**：① 确认“完整升版”已包含上述缩范围（按选项①执行）；② 另给一次只改 handover 的窄授权（接受它仍
`@2`、audit 仍非 0，M2 收口继续顺延）；③ 保留欠账、本轮不动。

## B-2：`DRW-0008` 的入口步骤实测退出 1，要不要用第 6 条 override 修

**事实**：`DRW-0008/T03/C-02` 是 round9 新增的“真走入口”步骤，命令 `{python} -m codist.arch check ARCH-0001.md`
实测 exit 1：`ARCH-0001.md` 既不在仓库根，`arch/ARCH-0001.md` 里也没有 `codist-arch` 机器块（`E_ARCH_BLOCK_MISSING`）。
这是**既有缺陷**（rev2 的 EP-01 本就不可执行），注册门不执行步骤所以看不到，`closure check` 的 L1 才暴露：
`gap = {"code":"E_MILESTONE_NOT_READY","subject":"DRW-0008/T03/C-02","detail":"实际退出 1，期望 0"}`。
`DRW-0010/T01/C-02` 与 `DRW-0007/T07/C-02` 均实测 exit 0。

**缺什么授权**：修 `DRW-0008` 要再升一版（rev4）并写**第 6 条 override**；本轮已用 3 条，`DRW-0003`、`DRW-0002`
各还需 1 条，正好用满 6 条。第 6 条给 `DRW-0008 rev4` 还是留给 `DRW-0002`（若 B-1 选②还要额外一条）——
只有 operator 能定。

**改哪些文件**：`drawings/DRW-0008.md`（rev4：EP-01 invoke/e2e 与 T03/C-02 改成真实可过命令；推荐先给
`arch/ARCH-0001.md` 补 `codist-arch` 机器块，再让 `codist.arch check arch/ARCH-0001.md` 退 0）、
`dispatch/DRW-0008/dry-run.md`、`reviews/DRW-0008.rev4.md`、产物/`REGISTRY.json`、override+validated。

**验收判据**：`closure check --milestone M2` 不再有 `DRW-0008/T03/C-02` 的 L1 gap；该命令在仓库根实测 exit 0；
`drawing audit DRW-0008` 仍 0；全量测试绿。

**请选**：① 用第 6 条 override 做 `DRW-0008 rev4`（推荐，先把证据修真）；② 把该步改成 `--help` 这类真实但弱的
收据（不改事件预算，但要在报告里登记为弱证据）；③ 保留 gap，M2 收口顺延。

## B-3：codex 复审若 403 / 超时

本轮已按 §8 发起 `round9`（只读、`-m gpt-6-astra-high`、输出 `round9-codex.md`），**超时未回**：14:59 发起，
15:12 轮末仍无 `round9-codex.md`，进程已终止；`.err`（636,856 B）只是它自己的探测输出，不是评审结论。
本轮报告按“拿不到 + 原因”写，**不把 .err 当评审结论、不声称已复评**；请下一轮重跑（`round9b-*`）并在结论上追加。

## 本轮没越界的证据（可复核）

| 项 | 事实 |
|---|---|
| 未动的图 | `DRW-0001`、`DRW-0002`、`DRW-0003`、`DRW-0004`、`DRW-0005`、`DRW-0009` 的机器块与账本事件未改 |
| 账本 | 120 → 127：seq121 `prd.registered`（P1 指令要求）、122/123、124/125、126/127；seq108 未动 |
| 事件预算 | 6 override 用 3；余 3（`DRW-0003` 1、`DRW-0002` 1、余 1 由 B-2 决定） |
| 测试 | 全量 1234 OK；六道门禁 exit 0 |
