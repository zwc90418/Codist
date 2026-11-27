**T06 暂不能收口。** C-01…C-10 的十份日志均记录 `exit=0`，但图纸指定的 W-10、W-11 两条负例仍无法按原命令复核。

- **P0**　未发现。
- **P1 · W-10 测试入口缺失。** 图纸点名 `Regression.test_c1`，当前类只有描述性方法名。C-10 按整类发现并通过 5 项，掩盖了按名执行时的加载错误。恢复 `test_c1` 入口，并让它实际断言 `E_DOCTOR_MISSING`。[图纸第 648 行](F:/codist/drawings/DRW-0021.md:648) · [回归类第 3851 行](F:/codist/tests/test_worker_contract.py:3851)
- **P1 · W-11 缺少负例账本。** `tests/fixtures/m7/events-bad/` 不存在。图纸要求合法封套仅缺 `drawing.rev`，经 `ledger verify --schema` 退出 2 并报 `E_LEDGER_SCHEMA`。缺目录会先报 `E_LEDGER_MISSING`。C-10 覆盖的是追加入口。补齐夹具后，应同时核对 CLI 退出码和拒绝码。[图纸第 657 行](F:/codist/drawings/DRW-0021.md:657) · [账本读取第 82 行](F:/codist/src/codist/ledger_store.py:82) · [追加断言第 3919 行](F:/codist/tests/test_worker_contract.py:3919)
- **P1 · doctor 在整个 ARCH 文件缺失时仍可报绿。** 已有 ARCH 缺单个模块会报 `E_DOCTOR_MISSING`，但文件缺失时会跳过全部五项 ARCH 核对，回归甚至断言此时零发现。实际仓库丢失 ARCH 时也会走这条路径。应区分无 ARCH 的轻量夹具与应有 ARCH 的仓库根。[实现第 728 行](F:/codist/src/codist/doctor.py:728) · [回归第 3858 行](F:/codist/tests/test_worker_contract.py:3858)
- **P2 · 派工模板对干跑给出相反指令。** 阶段名和 AC 对照一致，但模板先规定干跑只读、`review=not_applicable`，随后又无条件要求写评审题目、评审文件和回执。照模板执行干跑会违反只读判据。应明确这些写入步骤仅适用于施工轮。[干跑合同第 27 行](F:/codist/docs/DISPATCH-TEMPLATE.md:27) · [自评审第 61 行](F:/codist/docs/DISPATCH-TEMPLATE.md:61) · [回执第 74 行](F:/codist/docs/DISPATCH-TEMPLATE.md:74)

其余重点已核对。`drawing.activated` 已入闭集，深校验限定 `{drawing:{id,rev}}`，worker 写入被拒并留痕。它与 `dispatch.deferred` 均只允许 supervisor。三个新增事件正例都经真实 `validate_payload`。C-08 输出五个模块名，C-07 的 M6 夹具记录缺口 0、退出 0。只读 Git 状态未见图纸、ARCH、根账本或注册表变更。本次退出码核验依据落盘日志，未复跑测试套件。[深校验第 312 行](F:/codist/src/codist/ledger_core.py:312) · [形状测试第 305 行](F:/codist/tests/test_event_payload_shapes.py:305) · [C-08 第 11 行](F:/codist/dispatch/DRW-0021/T06/run/C-08.out:11) · [C-07 第 3 行](F:/codist/dispatch/DRW-0021/T06/run/C-07.out:3)

REVIEW: block