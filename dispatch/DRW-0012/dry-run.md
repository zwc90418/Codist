# DRW-0012 rev1 干跑记录

- 候选：`dispatch/M3/B1b/DRW-0012.candidate.md`
- 稿别：`rev1`；`drawing_hash` 前缀 `db3f36fd`（全量 `db3f36fd819e438da8aca9ddc9ccc49e74a37a0b685703de2bb86dab424d3f4b`）
- 依据：PRD-0001 rev17；ARCH-0001 rev3；`codist/drawing@6`
- 结论：候选 `check --stage list` pass，`audit` 0；`--stage full` 仅剩 `E_CONFIRMATION_MISSING`（签名留给督导）

## 缺口

1. scope 覆盖是否只落在 REQ-34/35/36/38/40 与 AC-44/50/51/52/53/56，且每条 scope 条目都有任务 traces 覆盖。
2. `@6` 的 PRD/ARCH pin、模块/层与 ARCH rev3 是否一致，`confirmation` 是否确实未写。
3. 已受理/已派发任务的冻结差集是否在写 rev n+1 之前发生，拒绝时是否三处都不写。
4. `scope` 缩减的 `removed_refs[]` 四段是否可表达，旧任务是否还能认领已移出条目。
5. 跨图依赖 `DRW-xxxx/Txx` 的未知图/未知任务拒绝、全局环与排序是否都有机器入口。
6. `amend --reason repair` 与 `--reason scope` 的边界是否分开，`--of` 是否绑定上一版，失败是否不落盘。
7. skip/resume 的 superseded/deferred 语义、授权留痕、自动改指与 skipped 依赖拒绝是否都有判据。
8. 五个入口的 e2e 是否与 invoke 同签名，wiring 正/负例与集成任务是否覆盖全部入口。

## 处置

| 缺口 | 处置 |
|---|---|
| 1 | scope 五条 REQ、六条 AC 全部有任务 traces 覆盖；T06 收据再逐条复核。 |
| 2 | PRD 钉 rev17，ARCH pin 钉 ARCH-0001 rev3；模块/层均来自 ARCH rev3；`confirmation` 留给督导。 |
| 3 | T01 在 full 提交前比较上一版可信块与台账冻结集合；拒绝路径由 `NoArtifactOnRejectTest` 断言无 artifact/registry/事件。 |
| 4 | T02 在顶层新增可选 `scope_change{removed_refs[]}`，每项强制 ref/to/approved_by/at；`scope` 仍只含 req_refs/ac_refs；范围记录写入 `drawing.validated.payload.scope_change`，旧任务继续引用即拒。 |
| 5 | T03 解析 Txx 与 DRW-xxxx/Txx，查已注册图与目标任务，未知即 `E_DEPEND_UNKNOWN_DRAWING`；全局环与按依赖排序由 `DependencyOrderTest` 锁定。 |
| 6 | T04 的 amend 把 repair 与 scope 分流；`--of` 的 n-1/n/n+1 三种拒绝由 `CommitAtomicityTest` 锁定；差集门在提交前跑，事件/产物/REGISTRY 三点故障注入均不留下半写产物。 |
| 7 | T05 用 `task.skipped{kind,superseded_by,capability_ref,reason,at}` 与 `task.resumed` 的 fold 锁定 superseded 不可复活、deferred 回 pending、自动改指与 `E_DEPEND_SKIPPED`；`ledger_core` 同步事件闭集。 |
| 8 | 五个入口 e2e 与 invoke 逐字同签名；21 条 wiring 都有 e2e 和 negative；T06 的 C-02..C-06 覆盖全部入口。 |

## 复核命令

```powershell
$env:PYTHONPATH="<仓库根>\src"
py -m codist.drawing check --stage list dispatch/M3/B1b/DRW-0012.candidate.md --root <仓库根>
py -m codist.drawing audit dispatch/M3/B1b/DRW-0012.candidate.md --root <仓库根> --json
```
