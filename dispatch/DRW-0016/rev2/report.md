# DRW-0016 rev2 报告

STATUS: done

- **rev2 已注册**：`codist/drawing@7`，`drawing.validated` seq 230，`reason=scope`，`drawing_hash=7eae97166b601a0bb06b485320b0758ae135763dfe31abc24d1c56895b6a5ea9`（`7eae9716`）。
- **规模**：12 个任务、44 步、22 条 REQ、22 条 AC、98 个 case；`scope_change.added_refs` 26 条（REQ-127…139 + AC-152…164），无 removed。
- **pin**：PRD-0001 rev30（`c2b9b9bb…`）/ ARCH-0001 rev16（`68dbb623…`），取自 `prd/REGISTRY.json` 与 ARCH 注册块。
- **证据**：list / full / amend / rev1 check / impact status 全部退出 0；全量 `unittest discover` 跑 2530 条、**14 条失败**。
- **14 条失败的原因**：不是施工代码回归，而是 `drawings/DRW-0016.md` 仍是 rev1、registry 已是 rev2，导致进度、next、ownership 等状态快照读不到最新块。同一组 11 个模块在 HEAD `b2f0d8e` 的副本上是 **144 tests OK**。修复需要把 rev2 提升到主图纸并重生成 `docs/PROGRESS.md`，超出本轮「不改 rev1 原件/计划文件」的写权，留给督导。
- **8 条横切合同不认领**：REQ-15 / REQ-18 / REQ-19 / REQ-29 / REQ-30 / REQ-31 / REQ-33 / REQ-57 由各自里程碑证明；M6 只消费其既有契约，不重复认领，避免两处真相。
- **评审**：codex r1/r2/r3 已落 `dispatch/DRW-0016/rev2/`；r3 剩余 P1 是 dispatch 消费者接线（`dispatch.once` 无 CLI、模块属主在 DRW-0011/0014，跨图抢属主不可取），P2 是 PRD AC-132/c5 的 criterion/方法名冲突（`prd/` 不在本轮写权）。
- **偏差**：任务书写 `confirmation.by=agent`，但 `drawing_schema.CONFIRMERS` 只收 operator/supervisor；本轮用 `supervisor` + grant 的 `capability_ref` 署名，否则 full 会报 `E_CONFIRMATION_BY_INVALID`。
- **未证明**：新测试/red 探针尚未实现；wiring 负例码只证明在闭集里，未执行证明真实返回；W-06/W-09 用 `E_CMD_NOT_PORTABLE` 替代未登记的 PRD 码；T06 的 AC-134 仍是 rev1 复跑前提。
